import assert from 'node:assert/strict'
import { test } from 'node:test'
import { NUDGE, ScrollTracker, nearestSlot, restPlan, rowsKey, snapSlot, wheelRows } from '../src/common/wheel.js'
import { readFileSync } from 'node:fs'

const slot = 104

test('nearestSlot picks the slot under the middle and clamps to the rows', () => {
  assert.equal(nearestSlot(0, slot, 5), 0)
  assert.equal(nearestSlot(51, slot, 5), 0)
  assert.equal(nearestSlot(53, slot, 5), 1)
  assert.equal(nearestSlot(9999, slot, 5), 4)
  assert.equal(nearestSlot(-40, slot, 5), 0)
  assert.equal(nearestSlot(100, slot, 0), 0)
})

test('snapSlot: a single crown notch moves one slot instead of springing back', () => {
  // ~24 px per notch, far less than half a slot.
  assert.equal(snapSlot(24, 0, slot, 5), 1)
  assert.equal(snapSlot(2 * slot - 24, 2 * slot, slot, 5), 1)
  // Jitter below the nudge threshold stays put.
  assert.equal(snapSlot(NUDGE - 1, 0, slot, 5), 0)
  assert.equal(snapSlot(slot + 5, slot, slot, 5), 1)
  // A fling settles on the next slot in its direction, never past the ends.
  assert.equal(snapSlot(3 * slot + 10, 0, slot, 5), 4)
  assert.equal(snapSlot(9999, 0, slot, 5), 4)
  assert.equal(snapSlot(-30, slot, slot, 5), 0)
  // Already aligned on a slot after a move: stays there.
  assert.equal(snapSlot(2 * slot, 0, slot, 5), 2)
  assert.equal(snapSlot(slot, 3 * slot, slot, 5), 1)
})

test('ScrollTracker reads offsets when values exceed one frame of movement', () => {
  const t = new ScrollTracker(slot)
  for (const y of [8, 20, 45, 90, 170, 230]) t.feed(y)
  assert.equal(t.mode, 'offset')
  assert.equal(t.y(), 230)
  assert.equal(t.sure, true)
})

test('ScrollTracker sums changes once a negative value shows they are deltas', () => {
  const t = new ScrollTracker(slot)
  for (const d of [10, 20, 30, 40]) t.feed(d)
  assert.equal(t.sure, false)
  t.feed(-5)
  assert.equal(t.mode, 'delta')
  assert.equal(t.y(), 95)
  t.moved(104)
  t.feed(3)
  assert.equal(t.y(), 107)
})

test('ScrollTracker does not snap before it knows which reading is right', () => {
  const t = new ScrollTracker(slot)
  t.feed(6); t.feed(14)
  assert.equal(t.sure, false)
})

const state = {
  finishSupported: true,
  moves: [
    { name: '深蹲', sets: [[1, 600, 5, 1], [2, 600, 5, 1]] },
    { name: '卧推', sets: [[3, 400, 8, 1], [4, 400, 8, 0]] },
    { name: '划船', sets: [[5, 300, 10, 0]] }
  ]
}

test('wheelRows: resume first, exercises with progress, then finish and discard', () => {
  const rows = wheelRows(state, true)
  assert.deepEqual(rows.map(r => r.type), ['resume', 'move', 'move', 'move', 'finish', 'discard'])
  assert.deepEqual(rows.slice(1, 4).map(r => [r.count, r.state, r.first]), [['2/2', 'done', 0], ['1/2', 'started', 4], ['0/1', 'todo', 5]])
  assert.deepEqual(wheelRows(state, false).map(r => r.type), ['move', 'move', 'move', 'finish', 'discard'])
  assert.deepEqual(wheelRows({ moves: [], finishSupported: false }, false).map(r => r.name), ['请在手机添加动作', '更新手机后可结束'])
})

test('rowsKey only changes when what the wheel shows changes (no re-render every paint)', () => {
  assert.equal(rowsKey(wheelRows(state, true)), rowsKey(wheelRows(JSON.parse(JSON.stringify(state)), true)))
  const next = JSON.parse(JSON.stringify(state))
  next.moves[2].sets[0][3] = 1
  assert.notEqual(rowsKey(wheelRows(state, true)), rowsKey(wheelRows(next, true)))
})

test('restPlan: glide to the slot first, enlarge it once there', () => {
  // Stopped between slots after a crown notch: glide to slot 1, highlight follows on arrival.
  assert.deepEqual(restPlan(24, 0, slot, 5, true), { index: 1, top: slot, scroll: true })
  // Arrived (or already aligned): no glide, just the highlight.
  assert.deepEqual(restPlan(slot + 1, slot, slot, 5, true), { index: 1, top: slot, scroll: false })
  // Unsure how to read scrollY: highlight the slot under the middle, never move the wheel.
  assert.deepEqual(restPlan(160, 0, slot, 5, false), { index: 2, top: 2 * slot, scroll: false })
})

test('scrolling only does bookkeeping: the highlight is set at rest, not per scroll event', () => {
  const ux = readFileSync(new URL('../src/pages/index/index.ux', import.meta.url), 'utf8')
  const handler = ux.match(/\n  wheelScroll\(evt\) \{([\s\S]*?)\n  \},/)[1]
  assert.doesNotMatch(handler, /setFocus|this\.focus/)
  const rest = ux.match(/\n  wheelRest\(\) \{([\s\S]*?)\n  \},/)[1]
  assert.match(rest, /setFocus\(plan\.index\)/)
})
