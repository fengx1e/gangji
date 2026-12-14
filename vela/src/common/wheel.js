// Plan overview "wheel": one slot per row, the slot nearest the middle is shown large and bright.
// The page scrolls natively (finger or crown), so this file only maps scroll offsets to slots.

// Slot height and visible wheel height per screen form, in design px (designWidth 466).
// index.ux styles .wheel/.wheelPad/.slot with the same numbers; form.test.mjs keeps them equal.
export const WHEEL = {
  round: { slot: 104, view: 304 },
  rect: { slot: 116, view: 378 },
  compact: { slot: 128, view: 456 },
  pill: { slot: 176, view: 760 }
}

export function wheelSize(form) {
  return WHEEL[form] || WHEEL.round
}

// Spacer above the first and below the last slot, so either end can sit in the middle.
export function wheelPad(form) {
  const w = wheelSize(form)
  return (w.view - w.slot) / 2
}

function clamp(value, low, high) {
  return Math.max(low, Math.min(high, value))
}

export function nearestSlot(y, slot, count) {
  if (count <= 0) return 0
  return clamp(Math.round(y / slot), 0, count - 1)
}

// Where a resting wheel should settle. Small moves (a crown notch is ~24 px) still advance one slot
// in the direction they went, so a slow crown turn never springs back.
export const NUDGE = 12
export function snapSlot(y, anchorY, slot, count) {
  if (count <= 0) return 0
  const moved = y - anchorY
  if (Math.abs(moved) < NUDGE) return nearestSlot(anchorY, slot, count)
  const index = moved > 0 ? Math.ceil(y / slot - 0.001) : Math.floor(y / slot + 0.001)
  return clamp(index, 0, count - 1)
}

/**
 * What a wheel that stopped should do. The middle slot is only enlarged once the wheel is at rest
 * (`index`), never while it moves: each change re-renders every slot, which can make scrolling stutter.
 * `scroll` asks to glide to `top` first; the highlight follows when it gets there.
 */
export function restPlan(y, anchorY, slot, count, sure) {
  if (!sure) {
    // Unsure how to read scrollY: highlight what is under the middle, but do not move the wheel.
    const index = nearestSlot(y, slot, count)
    return { index, top: index * slot, scroll: false }
  }
  const index = snapSlot(y, anchorY, slot, count)
  const top = index * slot
  return { index, top, scroll: Math.abs(top - y) > 2 }
}

/**
 * Turns `scroll` events into an offset. The Vela docs do not say whether scrollY is the offset or the
 * change since the last event, so both readings are kept until one is ruled out: a negative value is
 * only possible as a change, a value larger than any one frame's move only as an offset.
 */
export class ScrollTracker {
  constructor(slot) {
    this.slot = slot
    this.reset()
  }

  reset() {
    this.mode = ''
    this.raw = 0
    this.sum = 0
  }

  // Our own scrollTo: in "change" mode the sum must follow, in "offset" mode the next event carries it.
  moved(y) {
    this.sum = y
    this.raw = y
  }

  feed(value) {
    const v = Number(value) || 0
    this.raw = v
    this.sum += v
    if (!this.mode) {
      if (v < -1) this.mode = 'delta'
      else if (v > this.slot * 1.5) this.mode = 'offset'
    }
    return this.y()
  }

  y() {
    return this.mode === 'delta' ? this.sum : this.raw
  }

  // Snapping is only safe once we know which reading is right.
  get sure() {
    return this.mode !== ''
  }
}

// Rows of the wheel. Rebuilt only when what they show changes, so the list is not re-rendered while
// it scrolls (paint runs every 300 ms).
export function wheelRows(state, hasCurrent) {
  const rows = []
  if (hasCurrent) rows.push({ type: 'resume', name: '继续本组', count: '', first: 0, state: '' })
  for (const group of state.moves) {
    const done = group.sets.filter(row => row[3]).length
    const total = group.sets.length
    const open = group.sets.find(row => !row[3])
    rows.push({ type: 'move', name: group.name, count: done + '/' + total, first: open ? open[0] : 0,
      state: total && done === total ? 'done' : done ? 'started' : 'todo' })
  }
  if (!state.moves.length) rows.push({ type: 'hint', name: '请在手机添加动作', count: '', first: 0, state: '' })
  if (state.finishSupported === true) {
    rows.push({ type: 'finish', name: '完成训练', count: '', first: 0, state: '' })
    rows.push({ type: 'discard', name: '放弃训练', count: '', first: 0, state: '' })
  } else {
    rows.push({ type: 'hint', name: '更新手机后可结束', count: '', first: 0, state: '' })
  }
  return rows
}

export function rowsKey(rows) {
  let key = ''
  for (const r of rows) key += r.type + '|' + r.name + '|' + r.count + '|' + r.first + '|' + r.state + '\n'
  return key
}
