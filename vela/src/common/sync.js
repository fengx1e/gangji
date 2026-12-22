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

// Only drain finished workouts saved before the companion-only upgrade.
// A 220-code-unit slice still fits the 1024-byte XMS limit after escaping and UTF-8 encoding.
function archivePackets(item) {
  const data = JSON.stringify(item)
  let bytes = 0
  for (let i = 0; i < data.length && bytes <= 1024; i++) {
    const code = data.charCodeAt(i)
    if (code >= 0xd800 && code <= 0xdbff) { bytes += 4; i++ }
    else bytes += code < 128 ? 1 : code < 2048 ? 2 : 3
  }
  if (bytes <= 1024) return [item]
  const chunks = []
  for (let i = 0; i < data.length;) {
    let end = Math.min(i + 220, data.length)
    const last = data.charCodeAt(end - 1)
    if (last >= 0xd800 && last <= 0xdbff) end--
    chunks.push(data.slice(i, end))
    i = end
  }
  return chunks.map((data, index) => ({ v: item.v, type: 'archivePart', session: item.session,
    index, total: chunks.length, data }))
}

class Sync {
  constructor() {
    this.cache = emptyCache()
    this.loaded = false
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
    this.nextStorageAt = 0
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
    this.projected = null
  }

  pulse() {
    if (!this.loaded) {
      if (!this.loading && Date.now() >= this.nextStorageAt) this.load()
      this.update()
      return
    }
    const now = Date.now()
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
    disk.load(cache => {
      if (cache && (!Array.isArray(cache.pending) || !Array.isArray(cache.rejected) ||
          !Array.isArray(cache.retired) || typeof cache.client !== 'string')) {
        this.loadFailed()
        return
      }
      if (cache) this.cache = cache
      this.loading = false
      this.loaded = true
      this.diskError = false
      this.pulse()
    }, () => this.loadFailed())
  }

  loadFailed() {
    this.loading = false
    this.diskError = true
    this.nextStorageAt = Date.now() + HEARTBEAT_MS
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
    this.receiver = new PartReceiver()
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

  mutate(op, value, rowId) {
    if (!this.loaded || this.finishPending()) return
    // Like the phone: a paused workout can only be ended.
    if (op !== 'finish' && this.cache.state && this.cache.state.pausedAt) return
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
    this.projected = null
    this.revision++
    this.write()
  }

  write() {
    if (this.writing || this.revision === this.saved || Date.now() < this.nextStorageAt) return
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
      this.nextStorageAt = Date.now() + HEARTBEAT_MS
      this.update()
    })
  }

  sendPending() {
    const archive=(this.cache.archives||[])[0]
    if (!this.channel || (!this.cache.pending.length && !archive) || this.saved !== this.revision ||
        Date.now() - this.lastMessage >= ONLINE_MS || Date.now() < this.nextEventAt) return
    this.nextEventAt = Date.now() + ACK_RETRY_MS
    if (this.cache.pending.length) { this.transmit(this.cache.pending[0]); return }
    const packets = archivePackets(archive)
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

  theme() { return this.cache.theme || 'dark' }

  watchTheme() { return this.cache.watchTheme || null }

  phoneNow() { return Date.now() + this.cache.offset }

  // The page only reads snapshots. Edits and incoming changes invalidate the projection in dirty().
  state() {
    if (!this.cache.pending.length) return this.cache.state
    if (!this.projected) this.projected = preview(this.cache.state, this.cache.pending)
    return this.projected
  }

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
    if ((this.cache.archives||[]).length) return '待回传 '+this.cache.archives.length+' 次'
    if (this.cache.state && this.cache.state.pausedAt) return '手机已暂停'
    if (online) return '手机已同步'
    return this.channelError ? '断开 · ' + this.channelError : '等待手机'
  }

  update() {
    if (this.render) this.render(this.state(), this.status(), this.cache.rejected)
  }
}

export default new Sync()
