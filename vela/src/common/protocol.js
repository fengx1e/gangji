export const VERSION = 2
export const LIMIT = 48
const fields = { weight: 1, reps: 2, done: 3 }

export function active(state) { return !!state && !!state.session && state.endedAt === 0 }

export function rows(state) {
  const result = []
  for (const group of (state && state.moves) || []) {
    group.sets.forEach((row, index) => result.push({ group, row, index }))
  }
  return result
}

export function current(state) {
  let first
  for (const group of (state && state.moves) || []) {
    for (let index = 0; index < group.sets.length; index++) {
      const row = group.sets[index]
      if (row[3]) continue
      if (row[0] === state.selected) return { group, row, index }
      if (!first) first = { group, row, index }
    }
  }
  return first
}

export function readState(raw) {
  try {
    const frame = typeof raw === 'string' ? JSON.parse(raw) : raw
    if (!frame || frame.v !== VERSION || frame.type !== 'state' || !Number.isFinite(frame.at)) return null
    const state = frame.state
    if (!state || typeof state.epoch !== 'string' || !Number.isSafeInteger(state.rev) ||
        !Array.isArray(state.moves) || state.moves.length > 24) return null
    for (const group of state.moves) {
      if (!group || typeof group.name !== 'string' || !Array.isArray(group.sets) || group.sets.length > 30) return null
      for (const row of group.sets) if (!Array.isArray(row) || row.length !== 4 || !row.every(Number.isInteger)) return null
    }
    return frame
  } catch (error) { return null }
}

function clearRest(state) {
  state.restUntil = 0
  state.restSet = 0
  state.restToken = 0
  state.restStarted = 0
}

// Optional v2 metadata, keyed by stable row id. The four-value row shape remains unchanged.
function secondsFor(view, id) {
  const value = (view.rests || {})[id]
  return typeof value === 'number' ? value : view.restSeconds
}

function shouldRest(view, completed, next) {
  if (!next || !secondsFor(view, completed.row[0])) return false
  if (view.rounds && view.rounds[completed.row[0]] && view.rounds[completed.row[0]] === view.rounds[next.row[0]]) return false
  const hints = view.restHints || {}
  const before = String(hints[completed.row[0]] || '')
  const after = String(hints[next.row[0]] || '')
  return after.indexOf('D') < 0 &&
    !(completed.group === next.group && before[0] === 'L' && after[0] === 'R')
}

export function preview(base, pending) {
  if (!base) return null
  const view = Object.assign({}, base, { moves: base.moves.map(group =>
    Object.assign({}, group, { sets: group.sets.map(row => row.slice()) })) })
  const entries = rows(view)
  if (view.pausedAt) return view
  if (view.sequence) entries.sort((a,b)=>view.sequence.indexOf(a.row[0])-view.sequence.indexOf(b.row[0]))
  for (const op of pending) {
    if (!active(view) || op.v !== VERSION || op.epoch !== view.epoch || op.session !== view.session) continue
    if (op.op === 'select') {
      const target = entries.find(entry => entry.row[0] === op.i)
      if (target && !target.row[3]) view.selected = op.i
      continue
    }
    if (op.op === 'rest') {
      if (op.token !== view.restToken || view.restUntil <= op.at) continue
      const until = op.value === 0 ? 0 : view.restUntil + op.value * 1000
      if (until <= op.at) clearRest(view)
      else view.restUntil = until
      continue
    }
    const index = entries.findIndex(entry => entry.row[0] === op.i)
    const field = fields[op.op]
    if (index === -1 || field === undefined) continue
    const row = entries[index].row
    if (row[field] !== op.expected || row[field] === op.value) continue
    row[field] = op.value
    if (op.op === 'done' && op.value === 1 && (!view.restSet || op.at >= view.restStarted)) {
      const next = entries.slice(index + 1).find(entry => !entry.row[3]) || entries.find(entry => !entry.row[3])
      view.selected = next ? next.row[0] : 0
      if (shouldRest(view, entries[index], next)) {
        view.restSet = op.i
        view.restUntil = op.at + secondsFor(view, op.i) * 1000
        view.restStarted = op.at
        view.restToken = op.completionToken
      } else clearRest(view)
    } else if (op.op === 'done' && op.value === 0 && (view.restSet === op.i || !view.selected)) {
      view.selected = op.i
      if (view.restSet === op.i) clearRest(view)
    }
  }
  return view
}

export function eventFor(state, client, seq, op, value, now, rowId) {
  if (!active(state)) return null
  const frame = { v: VERSION, type: 'event', client, seq, epoch: state.epoch, session: state.session,
    op, at: now, value }
  if (op === 'finish') return state.finishSupported === true && (value === 0 || value === 1) ? frame : null
  if (op === 'rest') {
    if (state.restUntil <= now || ![-10, 0, 10].includes(value)) return null
    frame.token = state.restToken
    return frame
  }
  if (op === 'select') {
    const target = rows(state).find(item => item.row[0] === rowId)
    if (!target || target.row[3] || (current(state) || {}).row === target.row) return null
    frame.i = rowId
    frame.expected = state.selected
    frame.value = 1
    return frame
  }
  const entry = rowId ? rows(state).find(item => item.row[0] === rowId) : current(state)
  const field = fields[op]
  if (!entry || field === undefined || entry.row[field] === value) return null
  frame.i = entry.row[0]
  frame.expected = entry.row[field]
  if (op === 'done' && value === 1) frame.completionToken = now * 1000 + (seq % 1000)
  return frame
}

export class PartReceiver {
  constructor() { this.parts = {} }
  decode(raw) {
    let packet
    try { packet = typeof raw === 'string' ? JSON.parse(raw) : raw } catch (error) { return null }
    if (!packet || packet.type !== 'part') return readState(packet)
    const { id, index, total, data } = packet
    if (packet.v !== VERSION || !Number.isSafeInteger(id) || !Number.isInteger(index) ||
        !Number.isInteger(total) || total < 2 || total > 320 || index < 0 || index >= total ||
        typeof data !== 'string' || data.length > 220) return null
    const key = String(id)
    if (!this.parts[key]) {
      const keys = Object.keys(this.parts)
      // Allow interleaved replies, but bound memory retained by interrupted transfers.
      if (keys.length >= 2) delete this.parts[keys[0]]
      this.parts[key] = { chunks: [], count: 0, total }
    }
    const assembly = this.parts[key]
    if (assembly.total !== total || assembly.chunks[index] !== undefined) return null
    assembly.chunks[index] = data
    assembly.count++
    if (assembly.count !== total) return null
    delete this.parts[key]
    return readState(assembly.chunks.join(''))
  }
}
