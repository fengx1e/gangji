import * as wheel from '../src/common/wheel.js'
import * as form from '../src/common/form.js'
import * as edge from '../src/common/edge.js'
import * as metrics from '../src/common/metrics.js'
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

// The Android watch has the same test in wear/test/engine.test.mjs. Keep both watches in step.
test('taps of an earlier workout survive the next one, a reboot, and its end', () => {
  const { sync, sent, receive } = fixture()
  const state = { epoch: 'phone', rev: 4, session: 'first', startedAt: 1000, endedAt: 0, selected: 1, restUntil: 0,
    restSeconds: 90, finishSupported: true, moves: [{ name: '卧推', sets: [[1, 300, 8, 0], [2, 300, 8, 0]] }] }
  const frame = (changes, ack) => ({ v: 2, type: 'state', at: Date.now(), ack, state: { ...state, ...changes } })
  receive(frame({}))
  sync.lastMessage = 0
  sync.mutate('done', 1)
  sync.mutate('finish', 1)
  const [done, finish] = sync.cache.pending
  assert.deepEqual([done.op, finish.op], ['done', 'finish'])
  // The phone finished that workout out of reach and has started another.
  const next = { rev: 9, session: 'next', moves: [{ name: '卧推', sets: [[1, 500, 8, 0], [2, 500, 8, 0]] }] }
  receive(frame(next))
  assert.deepEqual(sync.cache.pending, [done, finish])
  assert.deepEqual(sync.cache.rejected, [])
  // The old finish neither hides nor ends the new workout, and old taps do not mark its sets.
  assert.equal(sync.finishPending(), false)
  assert.equal(protocol.active(sync.state()), true)
  assert.equal(sync.state().moves[0].sets[0][3], 0)
  // Restart from what was stored.
  const again = fixture()
  again.sync.cache = JSON.parse(JSON.stringify(sync.cache))
  const ended = { ...next, rev: 10, endedAt: Date.now() }
  again.receive(frame(ended))
  assert.deepEqual(again.sync.cache.pending, [done, finish])
  again.sync.nextEventAt = 0
  again.receive(frame(ended, { client: done.client, seq: done.seq, result: 'ok' }))
  assert.deepEqual(again.sent.at(-1), finish)
  // Phones that cannot add late sets answer "closed": the queue still drains and the loss is recorded.
  again.receive(frame(ended, { client: finish.client, seq: finish.seq, result: 'closed' }))
  assert.deepEqual(again.sync.cache.pending, [])
  assert.deepEqual(again.sync.cache.rejected.map(item => item.op), ['finish'])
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
  const bindings = { ...protocol, ...theme, ...form, ...edge, ...wheel, ...metrics,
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

test('a phone that saved the workout first can still collect every queued tap', () => {
  const { sync, sent, receive } = fixture()
  const frame = phoneFrame()
  receive(frame)
  const shown = frame.state.rev
  // Out of reach: the taps stay queued.
  sync.lastMessage = 0
  sync.mutate('weight', 500)
  sync.mutate('done', 1)
  assert.equal(sync.cache.pending.length, 2)
  // What LateSets.frame() sends: the revision the watch already has, so its queue survives.
  const held = { ...frame, at: Date.now(), state: { ...frame.state, rev: shown, endedAt: Date.now(), moves: [] } }
  sync.nextEventAt = 0
  receive(held)
  const got = []
  while (sync.cache.pending.length) {
    const event = sent.at(-1)
    assert.equal(event.type, 'event')
    got.push(event.op)
    receive({ ...held, ack: { client: event.client, seq: event.seq, result: 'ok' } })
    assert.ok(got.length < 5)
  }
  assert.deepEqual(got, ['weight', 'done'])
  assert.deepEqual(sync.cache.rejected, [])
  assert.equal(sync.state().endedAt, 0)
  // The next hello reports an empty queue and brings the finished state.
  sync.hello(false)
  assert.equal(sent.at(-1).pending, 0)
  receive({ ...frame, state: { ...frame.state, rev: shown + 3, endedAt: Date.now() } })
  assert.ok(sync.state().endedAt)
})

test('the phone\'s question after saving is answered at once with the number of queued taps', () => {
  const { sync, sent, receive } = fixture()
  const frame = phoneFrame()
  receive(frame)
  // LateSets.frame() with a request id, right after the last hello said the queue was empty.
  const held = request => ({ ...frame, at: Date.now(), request, state: { ...frame.state, endedAt: Date.now(), moves: [] } })
  receive(held(50))
  const answer = sent.at(-1)
  assert.deepEqual([answer.type, answer.receipt, answer.request, answer.pending], ['hello', true, 50, 0])

  // The way to the phone breaks: taps go out but never arrive, while the phone is still heard.
  sync.mutate('weight', 500)
  sync.mutate('done', 1)
  const from = sent.length
  receive(held(51))
  assert.equal(sent.slice(from).find(f => f.receipt).pending, 2)
  assert.equal(sync.cache.pending.length, 2)
  assert.deepEqual(sync.cache.rejected, [])
})

test('a workout paused on the phone can still be saved or discarded from the watch, nothing else', () => {
  for (const save of [true, false]) {
    const {sync, sent, receive} = fixture()
    const page = pageFor(sync)
    const frame = phoneFrame()
    frame.state.pausedAt = Date.now()
    receive(frame)
    page.complete()
    sync.mutate('weight', 500)
    assert.equal(sync.cache.pending.length, 0)
    page.overview()
    if (save) page.askFinish()
    else page.askDiscard()
    page.confirmFinish()
    assert.equal(page.view, 'ending')
    assert.equal(sent.at(-1).op, 'finish')
    assert.equal(sent.at(-1).value, save ? 1 : 0)
    receive({...frame, state:{...frame.state, rev:2, endedAt:Date.now()}})
    assert.equal(page.view, 'idle')
  }
})

test('timed and distance sets show the phone\'s values and are completed but not edited', () => {
  const {sync, receive} = fixture()
  const page = pageFor(sync)
  const frame = phoneFrame()
  frame.state.moves = [
    {name:'平板支撑（手机记）', metric:'time', sets:[[1,0,60,0]]},
    {name:'跑步（手机记）', metric:'distance_time', sets:[[2,0,999,0]]},
    {name:'农夫行走（手机记）', metric:'weight_distance', sets:[[3,240,0,0]]},
    {name:'负重平板（手机记）', metric:'weight_time', sets:[[4,100,45,0]]},
    {name:'卧推', sets:[[5,425,8,0]]}]
  frame.state.amounts = {1:[60,0], 2:[1800,5250], 3:[0,40], 4:[45,0]}
  const shown = () => (page.hasLeft ? [page.leftLabel, page.weight, page.leftUnit] : [])
    .concat(page.rightLabel, page.reps, page.rightUnit).join(' ')
  const expected = ['时长 1:00 分秒', '距离 5.25 km 时长 30:00 分秒', '重量 24 kg 距离 40 m', '重量 10 kg 时长 0:45 分秒']
  expected.forEach((text, i) => {
    receive({...frame, state:{...frame.state, rev:i + 2, selected:i + 1}})
    assert.equal(shown(), text)
    page.editWeight()
    page.editReps()
    assert.equal(page.view, 'group')
    assert.equal(sync.cache.pending.length, 0)
  })
  assert.equal(page.nextSet, '第 1 组 · 10kg · 0:45')
  assert.equal(page.title, '负重平板')
  assert.equal(page.setLabel, '第 1 / 1 组 · 手机记')
  page.complete()
  assert.equal(sync.cache.pending[0].op, 'done')
  receive({...frame, state:{...frame.state, rev:9, selected:5}, ack:{...sync.cache.pending[0], result:'ok'}})
  assert.equal(shown(), '重量 42.5 kg 次数 8 次')
  page.editReps()
  assert.equal(page.view, 'edit')
})

test('a released phone that only marks the name still locks the numbers it would reject', () => {
  const state = {moves:[]}
  const shown = metrics.metricsFor(state, {group:{name:'跑步（手机记）'}, row:[1,0,999,0], index:0})
  assert.deepEqual(shown, {locked:true, title:'跑步', left:null, right:{label:'数值', value:'—', unit:'手机'}, text:'数值看手机'})
  assert.deepEqual(metrics.timeValue(86399), {value:'23:59', unit:'小时'})
  assert.deepEqual(metrics.distanceValue(500000), {value:'500', unit:'km'})
  for (const n of [0, 59, 600, 3599, 3600, 86400]) assert.ok(metrics.timeValue(n).value.length <= 5)
  for (const n of [0, 999, 1234, 12345, 499999]) assert.ok(metrics.distanceValue(n).value.length <= 5)
})
