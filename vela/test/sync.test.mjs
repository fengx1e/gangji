import * as standalone from '../src/common/standalone.js'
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
    'open', 'send', 'disk', 'standalone', functionBody)(
    protocol.eventFor, protocol.LIMIT, protocol.PartReceiver, protocol.preview, protocol.VERSION,
    theme.paletteSignature, theme.sanitizeWatchPalette, open, (_channel, frame) => sent.push(frame), disk, standalone)
  sync.loaded = true
  sync.connect()
  return { sync, sent, receive: (frame) => incoming(frame), close: () => closed(1006), opens: () => opens }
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

test('independent recording survives concurrent phone state and clears only on matching archive receipt',()=>{
  const {sync,receive,sent}=fixture()
  sync.standalone()
  sync.mutate('weight',475,1)
  sync.mutate('done',1,1)
  const frame={v:protocol.VERSION,type:'state',at:Date.now(),state:{epoch:'phone',session:'another',rev:2,endedAt:0,moves:[]}}
  receive(frame)
  assert.equal(sync.state().moves[0].sets[0][1],475)
  sync.mutate('finish',1)
  assert.equal(sync.state().session,'another')
  const archive=sync.cache.archives[0]
  assert.equal(archive.moves.length,1)
  assert.deepEqual(archive.moves[0].sets,[[1,475,10,1]])
  receive({...frame,ack:{archive:'other'}})
  assert.equal(sync.cache.archives.length,1)
  receive({...frame,ack:{archive:archive.session}})
  assert.equal(sync.cache.archives.length,0)
})
