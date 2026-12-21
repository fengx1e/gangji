import * as wheel from '../src/common/wheel.js'
import * as form from '../src/common/form.js'
import * as edge from '../src/common/edge.js'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { test } from 'node:test'
import * as protocol from '../src/common/protocol.js'
import * as theme from '../src/common/theme.js'

// Replace only the device adapters. The watch coordinator and wire format run unchanged.
const functionBody = readFileSync(new URL('../src/common/sync.js', import.meta.url), 'utf8')
  .replace(/^import .*$/gm, '')
  .replace('export default new Sync()', 'return new Sync()')

function fixture() {
  let incoming, closed, opens = 0
  const sent = []
  const open = (receive, _onOpen, fail) => {
    incoming = receive
    closed = fail
    opens++
    return {}
  }
  const disk = { save: (_cache, done) => done() }
  const sync = new Function('eventFor', 'LIMIT', 'PartReceiver', 'preview', 'VERSION', 'paletteSignature', 'sanitizeWatchPalette',
    'open', 'send', 'disk', functionBody)(
    protocol.eventFor, protocol.LIMIT, protocol.PartReceiver, protocol.preview, protocol.VERSION,
    theme.paletteSignature, theme.sanitizeWatchPalette, open, (_channel, frame, fail, done) => { sent.push(frame); if (done) done() }, disk)
  sync.loaded = true
  sync.connect()
  return { sync, sent, disk, receive: (frame) => incoming(frame), close: () => closed(1006), opens: () => opens }
}

test('a reconnect verifies an already-cached state by echoing the request id', () => {
  const { sync, sent, receive } = fixture()
  const state = { epoch: 'phone', rev: 18, session: 'workout', endedAt: 0, selected: 1,
    moves: [{ name: '卧推', sets: [[1, 425, 8, 0]] }] }
  sync.cache.state = state
  const frame = { v: 2, type: 'state', at: Date.now(), request: 731, state }
  receive(frame)
  assert.deepEqual(sent.at(-1), { v: 2, type: 'hello', epoch: 'phone', seen: 18, receipt: true, request: 731, pending: 0 })
  const count = sent.length
  receive({ ...frame, state: { ...state, rev: 17 } })
  assert.equal(sent.length, count)
  assert.equal(sync.state().rev, 18)
})

test('a closed channel is reopened and requests state again', () => {
  const { sync, sent, close, opens } = fixture()
  close()
  sync.pulse()
  assert.equal(opens(), 1)
  assert.equal(sync.channel, null)
  sync.nextConnectAt = 0
  sync.pulse()
  assert.equal(opens(), 2)
  assert.equal(sent.at(-1).type, 'hello')
  assert.equal(sent.at(-1).receipt, false)
})

test('finishing waits for phone authority and survives an offline request', () => {
  const { sync, sent, receive } = fixture()
  const state = { epoch: 'phone', rev: 18, session: 'workout', endedAt: 0, selected: 1, finishSupported: true,
    moves: [{ name: '卧推', sets: [[1, 425, 8, 0]] }] }
  sync.cache.state = state
  sync.mutate('finish', 1)
  sync.mutate('finish', 0)
  assert.equal(sync.cache.pending.length, 1)
  assert.equal(sync.finishPending(), true)
  assert.equal(protocol.active(sync.state()), true)
  assert.equal(sent.length, 0)

  const at = Date.now()
  receive({ v: 2, type: 'state', at, state })
  assert.equal(sent.at(-1).op, 'finish')
  assert.equal(sent.at(-1).value, 1)
  receive({ v: 2, type: 'state', at, state: { ...state, rev: 19, endedAt: at } })
  assert.equal(sync.cache.pending.length, 0)
  assert.equal(sync.finishPending(), false)
  assert.equal(protocol.active(sync.state()), false)
  assert.equal(sent.at(-1).receipt, true)
})

test('watch only offers a finish event when the phone supports it', () => {
  const state = { epoch: 'phone', session: 'workout', endedAt: 0, moves: [] }
  const at = Date.now()
  assert.equal(protocol.eventFor(state, 'watch-test', 1, 'finish', 0, at), null)
  const compatible = { ...state, finishSupported: true }
  assert.equal(protocol.eventFor(compatible, 'watch-test', 1, 'finish', 0, at).value, 0)
  assert.equal(protocol.eventFor(compatible, 'watch-test', 1, 'finish', 2, at), null)
})

test('taps queued while offline reach the phone after reconnect with their original time', () => {
  const { sync, sent, receive } = fixture()
  const state = { epoch: 'phone', rev: 4, session: 'workout', endedAt: 0, selected: 1, restSeconds: 90,
    restUntil: 0, restSet: 0, restToken: 0, restStarted: 0,
    moves: [{ name: '卧推', sets: [[1, 425, 8, 0], [2, 425, 8, 0]] }] }
  sync.cache.state = state
  sync.lastMessage = 0
  const at = Date.now()
  sync.mutate('done', 1)
  assert.equal(sent.filter(frame => frame.type === 'event').length, 0)
  assert.equal(sync.state().restUntil > at, true)
  sync.lastHello = 0
  sync.pulse()
  assert.equal(sent.at(-1).type, 'hello')
  assert.equal(sent.at(-1).pending, 1)
  receive({ v: 2, type: 'state', at: Date.now(), state })
  const event = sent.filter(frame => frame.type === 'event').at(-1)
  assert.equal(event.op, 'done')
  assert.equal(event.i, 1)
  assert.equal(Math.abs(event.at - at) < 1000, true)
  receive({ v: 2, type: 'state', at: Date.now(), state: { ...state, rev: 5 },
    ack: { client: event.client, seq: event.seq, result: 'ok' } })
  assert.equal(sync.cache.pending.length, 0)
})


function phoneFrame() {
  return { v: 2, type: 'state', at: Date.now(), state: {
    epoch: 'phone', rev: 1, session: 'workout', endedAt: 0, startedAt: Date.now(), selected: 1,
    finishSupported: true, restSeconds: 90, name: '上肢', restUntil: 0,
    moves: [{ name: '卧推', sets: [[1, 425, 8, 0], [2, 425, 8, 0]] }]
  }}
}

test('idle watch requests no plans and cannot create a session', () => {
  const {sync, sent, receive} = fixture()
  const page = pageFor(sync)
  const frame = phoneFrame()
  frame.state.session = ''
  receive({...frame, library:{tag:'old', plans:[{}]}})
  page.refresh()
  assert.equal(page.view, 'idle')
  assert.equal(sync.library, undefined)
  assert.equal(sync.standalone, undefined)
  assert.ok(sent.some(f => !f.receipt && f.type === 'hello'))
  assert.ok(sent.every(f => !('plansTag' in f)))
})

test('unchanged ticks share the snapshot, pending view invalidates on edit and receipt', () => {
  const {sync, receive} = fixture()
  const frame = phoneFrame()
  receive(frame)
  for (let i = 0; i < 200; i++) assert.equal(sync.state(), sync.cache.state)
  sync.mutate('weight', 500)
  const projected = sync.state()
  assert.equal(projected.moves[0].sets[0][1], 500)
  assert.equal(sync.cache.state.moves[0].sets[0][1], 425)
  for (let i = 0; i < 200; i++) assert.equal(sync.state(), projected)
  receive({...frame, ack:{...sync.cache.pending[0], result:'conflict'}})
  assert.equal(sync.state(), sync.cache.state)
  assert.equal(sync.projected, null)
})

test('previously finished Vela records retry until a matching phone receipt', () => {
  const {sync, sent, receive} = fixture()
  const item = {v:2, type:'archive', session:'old', name:'测试'.repeat(500)}
  sync.cache.archives = [item]
  const frame = phoneFrame()
  receive(frame)
  const parts = sent.filter(p => p.type === 'archivePart')
  assert.ok(parts.length > 1)
  assert.deepEqual(JSON.parse(parts.map(p => p.data).join('')), item)
  receive({...frame, ack:{archive:'other'}})
  assert.equal(sync.cache.archives.length, 1)
  sync.nextEventAt = 0
  sync.sendPending()
  assert.equal(sent.filter(p => p.type === 'archivePart').length, parts.length * 2)
  receive({...frame, ack:{archive:'old'}})
  assert.equal(sync.cache.archives.length, 0)
})

// Exercise the page handlers together, with device-only adapters replaced.
function pageFor(sync) {
  const source = readFileSync(new URL('../src/pages/index/index.ux', import.meta.url), 'utf8')
    .split('<script>')[1].split('</script>')[0].replace(/^import .*$/gm, '').replace('export default {', 'return {')
  const bindings = { ...protocol, ...theme, ...form, ...edge, ...wheel,
    sync, brightness:{setKeepScreenOn() {}}, vibrator:{vibrate() {}} }
  const page = new Function(...Object.keys(bindings),source)(...Object.values(bindings))
  Object.assign(page,page.private,{shown:true})
  sync.render = (...args) => page.paint(...args)
  sync.update()
  return page
}

test('watch only uses banter after opt-in and keeps discard explicit', () => {
  const {sync,receive}=fixture()
  const page=pageFor(sync)
  const frame=phoneFrame()
  assert.equal(page.banter,false)
  receive({...frame,banter:true})
  assert.equal(page.banter,true)
  page.complete()
  assert.equal(page.restLabel,'挺能干啊')
  sync.cache.offset += 3000
  sync.update()
  assert.equal(page.restLabel,'喘口气')
  page.skipRest()
  page.overview()
  page.askDiscard()
  assert.equal(page.finishTitle,'放弃训练？')
  page.confirmFinish()
  assert.equal(page.view,'ending')
  receive({...frame,state:{...frame.state,rev:2,endedAt:Date.now()}})
  assert.equal(page.view,'idle')
  receive({...frame,banter:false})
  assert.equal(page.banter,false)
  receive({...frame,banter:true})
  receive(frame)
  assert.equal(page.banter,false)
})

test('720 sets: 200 unchanged paints reuse the overview, edits refresh it and leaving drops it', () => {
  const {sync, receive} = fixture()
  const page = pageFor(sync)
  const frame = phoneFrame()
  frame.state.moves = Array.from({length:24}, (_,g) => ({name:'动作'+g,
    sets:Array.from({length:30}, (_,i) => [g*30+i+1, 425, 8, 0])}))
  receive(frame)
  page.overview()
  const initial = page.wheelRows
  assert.equal(initial[1].count, '0/30')
  for (let i=0; i<200; i++) {
    sync.pulse()
    assert.equal(sync.state(), frame.state)
    assert.equal(page.wheelRows, initial)
  }
  sync.mutate('done',1)
  assert.equal(page.wheelRows[1].count, '1/30')
  page.resume()
  assert.equal(page.wheelRows.length, 0)
})

test('interrupted multipart transfers remain bounded and are released on disconnect', () => {
  const {sync, receive, close} = fixture()
  for (let id = 1; id <= 10; id++) {
    receive({v:2, type:'part', id, total:320, index:0, data:'x'.repeat(220)})
  }
  assert.equal(Object.keys(sync.receiver.parts).length, 2)
  close()
  assert.equal(Object.keys(sync.receiver.parts).length, 0)
})

test('storage errors do not reparse the journal on each 300 ms tick', () => {
  const {sync, disk} = fixture()
  sync.loaded = false
  let attempts = 0
  disk.load = (_, fail) => { attempts++; fail() }
  sync.pulse()
  sync.pulse()
  assert.equal(attempts, 1)
  sync.nextStorageAt = 0
  sync.pulse()
  assert.equal(attempts, 2)
})
