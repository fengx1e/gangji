import assert from 'node:assert/strict'
import { test } from 'node:test'
import { current, eventFor, PartReceiver, preview, readState, VERSION } from '../src/common/protocol.js'

const now = 1_800_000_000_000

function state() {
  return {
    epoch: 'phone', rev: 1, session: 'training', name: '推日分化',
    startedAt: now, endedAt: 0, selected: 1,
    restUntil: 0, restSet: 0, restToken: 0, restStarted: 0, restSeconds: 90,
    moves: [
      { key: 'ex_0025', name: '杠铃卧推', sets: [[1, 450, 10, 0], [2, 450, 10, 0], [3, 450, 10, 0], [4, 450, 10, 0]] },
      { key: 'ex_0314', name: '哑铃上斜卧推', sets: [[5, 160, 10, 0], [6, 160, 10, 0], [7, 160, 10, 0], [8, 160, 10, 0]] }
    ]
  }
}

test('offline weight, reps, and done advance focus and start rest timer', () => {
  const base = state()
  const w = eventFor(base, 'watch-test', 1, 'weight', 475, now)
  const r = eventFor(preview(base, [w]), 'watch-test', 2, 'reps', 8, now)
  const d = eventFor(preview(base, [w, r]), 'watch-test', 3, 'done', 1, now)
  const view = preview(base, [w, r, d])
  assert.deepEqual(view.moves[0].sets[0], [1, 475, 8, 1])
  assert.equal(view.selected, 2)
  assert.equal(view.restUntil, now + 90_000)
  assert.equal(current(view).row[0], 2)
  assert.deepEqual(base.moves[0].sets[0], [1, 450, 10, 0])
})

test('rest adjustments +10, -10, and skip respect restToken', () => {
  const base = state()
  const done = eventFor(base, 'watch-test', 1, 'done', 1, now)
  const resting = preview(base, [done])
  const plus = eventFor(resting, 'watch-test', 2, 'rest', 10, now + 2000)
  const afterPlus = preview(base, [done, plus])
  assert.equal(afterPlus.restUntil, now + 100_000)
  const skip = eventFor(afterPlus, 'watch-test', 3, 'rest', 0, now + 3000)
  assert.equal(preview(base, [done, plus, skip]).restUntil, 0)
})

test('conflicting weight preserves phone value while keeping independent reps edit', () => {
  const base = state()
  const w = eventFor(base, 'watch-test', 1, 'weight', 475, now)
  const r = eventFor(base, 'watch-test', 2, 'reps', 12, now)
  base.moves[0].sets[0][1] = 500
  const view = preview(base, [w, r])
  assert.deepEqual(view.moves[0].sets[0], [1, 500, 12, 0])
})

test('offline edits never apply across different session or phone epoch', () => {
  const base = state()
  const w = eventFor(base, 'watch-test', 1, 'weight', 475, now)
  assert.equal(preview({ ...base, session: 'other' }, [w]).moves[0].sets[0][1], 450)
  assert.equal(preview({ ...base, epoch: 'other' }, [w]).moves[0].sets[0][1], 450)
  assert.equal(eventFor({ ...base, endedAt: now }, 'watch-test', 2, 'reps', 9, now), null)
})

test('PartReceiver reassembles chunked v2 state frames', () => {
  const frame = { v: VERSION, type: 'state', at: now, state: state(), ack: null }
  const raw = JSON.stringify(frame)
  const chunks = []
  for (let i = 0; i < raw.length; i += 180) chunks.push(raw.slice(i, i + 180))
  const receiver = new PartReceiver()
  let decoded = null
  chunks.forEach((data, index) => {
    decoded = receiver.decode(JSON.stringify({ v: VERSION, type: 'part', id: 7, index, total: chunks.length, data }))
  })
  assert.deepEqual(decoded, frame)
  assert.deepEqual(readState(raw), frame)
})

test('select jumps to another unfinished exercise and keeps a running rest', () => {
  const base = state()
  const done = eventFor(base, 'watch-test', 1, 'done', 1, now)
  const pick = eventFor(preview(base, [done]), 'watch-test', 2, 'select', 1, now + 1000, 5)
  assert.equal(pick.i, 5)
  assert.equal(pick.expected, 2)
  const view = preview(base, [done, pick])
  assert.equal(current(view).row[0], 5)
  assert.equal(view.restUntil, now + 90_000)
  assert.equal(eventFor(view, 'watch-test', 3, 'select', 1, now, 5), null)
  assert.equal(eventFor(view, 'watch-test', 3, 'select', 1, now, 1), null)
})

test('offline preview honours side and drop hints but rests between independent exercises', () => {
  const base = state()
  base.restHints = {1: 'L', 2: 'R', 3: 'D', 4: 'L', 5: 'R'}
  let view = base
  for (let id = 1; id <= 4; id++) {
    const at = now + id * 1000
    const op = eventFor(view, 'watch-test', id, 'done', 1, at, id)
    view = preview(view, [op])
    assert.equal(view.selected, id + 1)
    assert.equal(view.restUntil, id < 3 ? 0 : at + 90000)
  }
})
