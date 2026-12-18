import * as standalone from './standalone.js'
import { eventFor, LIMIT, PartReceiver, preview, VERSION } from './protocol.js'
import { paletteSignature, sanitizeWatchPalette } from './theme.js'
import * as disk from './cache.js'
import { open, send } from './interconnect.js'

const HEARTBEAT_MS = 5000
const ACK_RETRY_MS = 2200
const ONLINE_MS = 16000

function emptyCache() {
  return { client: Date.now().toString(36) + '-' + Math.random().toString(36).slice(2, 13),
    seq: 0, state: null, pending: [], rejected: [], retired: [], offset: 0, theme: 'dark', watchTheme: null }
}

class Sync {
  constructor() {
    this.cache = emptyCache()
    this.loaded = false
    this.library = null
    this.lastPlansRequest = 0
    this.libraryTime = 0
    this.librarySaving = false
    this.libraryError = false
    this.loading = false
    this.diskError = false
    this.writing = false
    this.revision = 0
    this.saved = 0
    this.lastMessage = 0
    this.lastHello = 0
    this.nextEventAt = 0
    this.channelError = 0
    this.queueFull = false
    this.receiver = new PartReceiver()
    this.archiveAttempt = 0
    this.nextConnectAt = 0
  }

  show(render) {
    this.render = render
    if (!this.timer) this.timer = setInterval(() => this.pulse(), 300)
    this.lastHello = 0
    this.pulse()
  }

  hide() {
    if (this.timer) clearInterval(this.timer)
    this.timer = null
    this.render = null
  }

  pulse() {
    if (!this.loaded) {
      if (!this.loading) this.load()
      this.update()
      return
    }
    const now = Date.now()
    const cardio = this.cardio()
    if (cardio && cardio.running) {
      const at = this.phoneNow()
      if (standalone.elapsed(cardio, at) >= standalone.MAX_MS) this.toggleTimer()
      else if (cardio.estimate && at - cardio.checkpoint >= 15000) {
        cardio.checkpoint = at
        this.dirty()
      }
    }
    if (!this.channel && now >= this.nextConnectAt) this.connect()
    // Queued taps ask for the phone more often, so they land soon after it comes back.
    const offline = now - this.lastMessage >= ONLINE_MS
    const every = offline && this.cache.pending.length ? ACK_RETRY_MS : HEARTBEAT_MS
    if (this.channel && now - this.lastHello >= every) {
      this.lastHello = now
      this.hello(false)
    }
    this.write()
    this.sendPending()
    this.update()
  }

  load() {
    this.loading = true
    disk.loadLibrary(data => {
      if (!this.library && standalone.validLibrary(data) &&
          (!this.cache.state || this.cache.state.epoch === data.epoch)) {
        this.library = data
        this.update()
      }
    })
    disk.load(cache => {
      if (cache && (!Array.isArray(cache.pending) || !Array.isArray(cache.rejected) ||
          !Array.isArray(cache.retired) || typeof cache.client !== 'string')) {
        this.loadFailed()
        return
      }
      if (cache) this.cache = cache
      if (this.library && this.cache.state && this.library.epoch !== this.cache.state.epoch) this.library = null
      const cardio = this.cardio()
      // On a cold start never fill a sensor gap with unsampled time.
      if (cardio && cardio.estimate && cardio.running) {
        standalone.pause(cardio, cardio.checkpoint)
        this.revision++
      }
      this.loading = false
      this.loaded = true
      this.diskError = false
      this.pulse()
    }, () => this.loadFailed())
  }

  loadFailed() {
    this.loading = false
    this.diskError = true
    this.update()
  }

  connect() {
    try {
      const channel = open(raw => this.receive(raw), () => {
        this.nextEventAt = 0
        this.lastHello = 0
        setTimeout(() => this.pulse(), 0)
      }, code => {
        this.lost(channel, code)
      })
      this.channel = channel
    } catch (error) {
      this.channelError = 1000
      this.nextConnectAt = Date.now() + 1500
    }
  }

  lost(channel, code) {
    if (channel !== this.channel) return
    this.channel = null
    this.lastMessage = 0
    this.lastHello = 0
    this.nextConnectAt = Date.now() + 1500
    this.channelError = code
    this.update()
  }

  hello(receipt, request = 0) {
    const state = this.cache.state
    const frame = { v: VERSION, type: 'hello', epoch: state ? state.epoch : '',
      seen: state ? state.rev : -1, receipt, request, pending: this.cache.pending.length }
    if (!receipt && !this.cache.solo && !this.librarySaving && !this.cache.pending.length &&
        (!state || !state.session || state.endedAt) && Date.now() - this.lastPlansRequest >= 15000) {
      frame.plansTag = this.library ? this.library.tag : ''
      this.lastPlansRequest = Date.now()
    }
    this.transmit(frame)
  }

  transmit(frame, success) {
    if (!this.channel) return
    const channel = this.channel
    try {
      send(channel, frame, code => {
        if (channel !== this.channel) return
        if (code === 1006) { this.lost(channel, code); return }
        this.channelError = code
        this.update()
      }, success)
    } catch (error) {
      this.channelError = 1000
      this.update()
    }
  }

  receive(raw) {
    const frame = this.receiver.decode(raw)
    if (!frame || !this.loaded || this.cache.retired.indexOf(frame.state.epoch) !== -1) return
    const before = this.cache.state
    const newEpoch = before && before.epoch !== frame.state.epoch
    const fresher = !before || newEpoch || before.rev < frame.state.rev
    let changed = false
    if (newEpoch) {
      this.library = null
      this.libraryTime = this.lastPlansRequest = 0
      this.cache.retired.push(before.epoch)
      this.cache.retired = this.cache.retired.slice(-4)
      for (const event of this.cache.pending) this.reject(event, 'closed')
      this.cache.pending = []
      this.queueFull = false
    }
    if (fresher) {
      this.cache.state = frame.state
      changed = true
    }
    if (frame.library && frame.at >= this.libraryTime && !this.librarySaving &&
        frame.state.rev >= this.cache.state.rev) {
      const library = Object.assign({}, frame.library, { epoch: frame.state.epoch })
      if (standalone.validLibrary(library)) {
        this.libraryTime = frame.at
        this.librarySaving = true
        disk.saveLibrary(library, () => {
          this.librarySaving = this.libraryError = false
          if (this.cache.state.epoch === library.epoch) this.library = library
          this.update()
        }, () => {
          this.librarySaving = false
          this.libraryError = true
          this.update()
        })
      }
    }
    // An older phone (no setting) always selects the neutral voice.
    if ((frame.banter === true) !== !!this.cache.banter && frame.state.rev >= this.cache.state.rev) {
      this.cache.banter = frame.banter === true
      changed = true
    }
    const prevTheme = this.cache.theme || 'dark'
    const prevPalette = this.cache.watchTheme || null
    const nextTheme = typeof frame.theme === 'string' && frame.theme ? frame.theme : prevTheme
    const hasRemotePalette = Object.prototype.hasOwnProperty.call(frame, 'watchTheme')
    const nextPalette = hasRemotePalette ? sanitizeWatchPalette(frame.watchTheme)
      : (nextTheme !== prevTheme ? null : prevPalette)
    if (nextTheme !== prevTheme || paletteSignature(prevTheme, prevPalette) !== paletteSignature(nextTheme, nextPalette)) {
      this.cache.theme = nextTheme
      this.cache.watchTheme = nextPalette
      changed = true
    }
    const now = Date.now()
    if (!before || newEpoch || frame.state.rev >= before.rev) {
      this.cache.offset = frame.at - now
    }
    this.lastMessage = now
    this.channelError = 0
    const head = this.cache.pending[0]
    const ack = frame.ack
    if (ack && ack.archive && this.cache.archives && this.cache.archives.length &&
        this.cache.archives[0].session === ack.archive) {
      this.cache.archives.shift()
      this.queueFull=false
      this.nextEventAt=0
      changed=true
    }
    if (head && ack && ack.client === head.client && ack.seq === head.seq) {
      if (ack.result !== 'ok' && ack.result !== 'duplicate') this.reject(head, ack.result)
      this.cache.pending.shift()
      this.queueFull = false
      this.nextEventAt = 0
      changed = true
    }
    // A heartbeat can deliver the finished snapshot before the event's own reply.
    if (fresher && frame.state.endedAt && this.cache.pending.length) {
      this.cache.pending = this.cache.pending.filter(event => {
        if (event.session !== frame.state.session) return true
        if (event.op !== 'finish') this.reject(event, 'closed')
        changed = true
        return false
      })
      if (changed) this.queueFull = false
    }
    if (changed) this.dirty()
    if (fresher || (frame.request && this.cache.state.rev === frame.state.rev)) this.hello(true, frame.request || 0)
    this.sendPending()
    this.update()
  }

  reject(event, result) {
    this.cache.rejected.push({ op: event.op, i: event.i, value: event.value, result })
    this.cache.rejected = this.cache.rejected.slice(-LIMIT)
  }

  // Independent sessions never replace the authoritative phone state or its queue.
  standalone(id, estimate, cached) {
    const c = this.cache
    if (!this.loaded || c.solo || c.pending.length || (c.state && c.state.session && !c.state.endedAt)) return
    if ((c.archives || []).length >= 5) { this.queueFull = true; this.update(); return }
    const now = this.phoneNow()
    c.solo = standalone.start(c.client, now, id, estimate, cached)
    c.solo.offset = c.offset
    this.dirty()
    this.update()
  }

  cardio() { return this.cache.solo && this.cache.solo.cardio }

  toggleTimer() {
    const c = this.cardio()
    if (!c) return
    const now = this.phoneNow()
    if (c.running) standalone.pause(c, now)
    else if (c.elapsed < standalone.MAX_MS) {
      c.running = c.checkpoint = now
      // A manually entered total replaces the estimate, never mix the two.
      if (c.manual) {
        c.estimate = c.sampled = c.unavailable = false
        c.steps = 0
      }
    }
    this.dirty()
    this.update()
  }

  setSteps(value) {
    const c = this.cardio()
    if (!c || c.running || !c.canCount || !(value >= 0 && value <= 99999)) return
    c.manual = Math.floor(value)
    this.dirty()
    this.update()
  }

  soloEdit(op,value,rowId) {
    const c=this.cache, now=this.phoneNow()
    if (c.solo.cardio && op !== 'finish') return
    if (op === 'distance') {
      const marks = c.solo.marks
      if (!marks || !rowId || !Number.isInteger(value) || value < 0 || value > 500000) return
      if (!marks[rowId]) marks[rowId] = {}
      marks[rowId].d = value
      this.dirty()
      this.update()
      return
    }
    const event=eventFor(c.solo,c.client,++c.seq,op,value,now,rowId)
    if(!event)return
    if(op==='finish'){
      if(value){
        const item = standalone.archive(c.solo, now, VERSION)
        if(!item.moves.length)return
        c.archives=(c.archives||[]).concat([item])
      }
      c.solo=null
    }else{
      c.solo=preview(c.solo,[event])
      c.solo.rev++
    }
    this.dirty()
    this.update()
  }

  mutate(op, value, rowId) {
    if (!this.loaded || this.finishPending()) return
    if (this.cache.solo) { this.soloEdit(op,value,rowId); return }
    if (this.cache.state && this.cache.state.pausedAt) return
    if (this.cache.pending.length >= LIMIT) {
      this.queueFull = true
      this.update()
      return
    }
    const event = eventFor(this.state(), this.cache.client, this.cache.seq + 1, op, value, this.phoneNow(), rowId)
    if (!event) return
    this.cache.seq = event.seq
    this.cache.pending.push(event)
    this.dirty()
    this.update()
  }

  dirty() {
    this.revision++
    this.write()
  }

  write() {
    if (this.writing || this.revision === this.saved) return
    const saving = this.revision
    this.writing = true
    disk.save(this.cache, () => {
      this.saved = saving
      this.writing = false
      this.diskError = false
      this.write()
      this.sendPending()
      this.update()
    }, () => {
      this.writing = false
      this.diskError = true
      this.update()
    })
  }

  sendPending() {
    const archive=(this.cache.archives||[])[0]
    if (!this.channel || (!this.cache.pending.length && !archive) || this.saved !== this.revision ||
        Date.now() - this.lastMessage >= ONLINE_MS || Date.now() < this.nextEventAt) return
    this.nextEventAt = Date.now() + ACK_RETRY_MS
    if (this.cache.pending.length) { this.transmit(this.cache.pending[0]); return }
    const packets = standalone.packets(archive)
    const channel = this.channel
    const attempt = ++this.archiveAttempt
    const transmitPart = i => {
      if (i >= packets.length || this.cache.archives[0] !== archive || channel !== this.channel ||
          attempt !== this.archiveAttempt) return
      this.nextEventAt = Date.now() + ACK_RETRY_MS
      this.transmit(packets[i], () => transmitPart(i + 1))
    }
    transmitPart(0)
  }

  // Reconnection can change the phone offset while a local timer is running.
  phoneNow() {
    const solo = this.cache.solo
    return Date.now() + (solo && typeof solo.offset === 'number' ? solo.offset : this.cache.offset)
  }

  state() { return this.cache.solo || preview(this.cache.state, this.cache.pending) }

  theme() { return this.cache.theme || 'dark' }

  watchTheme() { return this.cache.watchTheme || null }

  finishPending() {
    const state = this.cache.state
    return !!state && this.cache.pending.some(event =>
      event.op === 'finish' && event.epoch === state.epoch && event.session === state.session)
  }

  status() {
    if (this.diskError) return '手表存储失败'
    if (this.queueFull) return '离线队列已满'
    if (this.saved !== this.revision) return '保存中'
    if (!this.loaded) return '读取记录…'
    const online = Date.now() - this.lastMessage < ONLINE_MS
    if (this.cache.pending.length) return (online ? '同步中 · ' : '离线已存 · ') + this.cache.pending.length
    if (this.cache.solo) return '独立训练 · 本机'
    if ((this.cache.archives||[]).length) return '待回传 '+this.cache.archives.length+' 次'
    if (this.cache.state && this.cache.state.pausedAt) return '手机已暂停'
    if (this.libraryError) return '模板缓存失败'
    if (this.librarySaving) return '正在缓存模板'
    if (this.library && this.library.total) return (online ? '已缓存模板 ' : '离线模板 ') +
      this.library.plans.length + '/' + this.library.total
    if (online) return '手机已同步'
    return this.channelError ? '断开 · ' + this.channelError : '等待手机'
  }

  update() {
    if (this.render) this.render(this.state(), this.status(), this.cache.rejected)
  }
}

export default new Sync()
