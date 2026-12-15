// Built-in fallback when a phone has never been connected.
const plans = [
  { id: 'bar', name: '杠铃全身', items: [
    ['barbell-bench-press','杠铃卧推'], ['barbell-squat','杠铃深蹲'], ['barbell-bent-over-row-overhand','杠铃俯身划船']
  ] },
  { id: 'body', name: '自重训练', log: 'bw_reps', load: 'added', items: [
    ['push-up','俯卧撑'], ['bodyweight-squat','自重深蹲'], ['crunches','卷腹']
  ] },
  { id: 'dumbbell', name: '哑铃全身', load: 'per_hand', items: [
    ['dumbbell-bench-press','哑铃卧推'], ['dumbbell-squat','哑铃深蹲'], ['dumbbell-upright-row','哑铃直立划船']
  ] },
  { id: 'walk', name: '健走', key: 'gj_0211', log: 'distance_time' },
  { id: 'run', name: '跑步', key: 'trail-run', log: 'distance_time' },
  { id: 'rope', name: '跳绳', key: 'jump-rope', log: 'time' }
]

export function choices(library) {
  const rows = library ? library.plans.map((plan, index) => ({
    type: 'move', name: plan.name, count: '手机', first: index, state: 'started'
  })) : []
  for (const p of plans) {
    rows.push({ type: 'plan', id: p.id, name: p.name + (p.key ? ' · 计时' : ''), estimate: false })
    if (p.log === 'distance_time') rows.push({ type: 'plan', id: p.id, name: p.name + ' · 估步', estimate: true })
  }
  rows.push({ type: 'back', name: '返回' })
  return rows
}

export function start(client, now, id = 'bar', estimate = false, cached) {
  const p = plans.find(plan => plan.id === id)
  const state = {
    epoch: client, session: 'manual_watch_' + now.toString(36) + '_' + Math.random().toString(36).slice(2,9),
    name: p.name, startedAt: now, endedAt: 0, selected: 1, rev: 1, restSeconds: 90, restUntil: 0,
    finishSupported: true, moves: []
  }
  if (cached) {
    // The active workout must be independent of future template updates.
    return Object.assign(state, JSON.parse(JSON.stringify(cached)))
  }
  if (p.key) {
    state.cardio = { running: now, elapsed: 0, checkpoint: now, steps: 0,
      estimate: estimate && p.log === 'distance_time', canCount: p.log === 'distance_time' }
    state.moves.push({ key: p.key, name: p.name, log: p.log, load: p.log === 'time' ? 'added' : 'none', sets: [] })
  } else {
    state.moves = p.items.map(([key, name], i) => ({
      key, name, log: p.log || 'weight_reps', load: p.load || 'total',
      sets: [1,2,3,4].map(j => [4*i+j, 0, 10, 0])
    }))
  }
  return state
}

export function validLibrary(data) {
  if (!data || typeof data.tag !== 'string' || typeof data.epoch !== 'string' ||
      !Array.isArray(data.plans) || data.plans.length > 8) return false
  return data.plans.every(p => p && typeof p.name === 'string' && p.name.length > 0 && p.name.length <= 30 &&
    Object.keys(p).every(k => ['name','restSeconds','moves','marks','selected','sequence','rounds','rests','restHints'].indexOf(k) >= 0) &&
    Number.isInteger(p.restSeconds) && p.restSeconds >= 0 && p.restSeconds <= 900 &&
    Array.isArray(p.moves) && p.moves.length > 0 && p.moves.length <= 24 &&
    p.moves.every(g => g && typeof g.name === 'string' && typeof g.key === 'string' &&
      Array.isArray(g.sets) && g.sets.length > 0 && g.sets.length <= 30 &&
      g.sets.every(s => Array.isArray(s) && s.length === 4 && s.every(Number.isInteger) && s[3] === 0)))
}

// A 220-code-unit slice still fits the 1024-byte XMS limit after escaping and UTF-8 encoding.
export function packets(item) {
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

export const MAX_MS = 86400000

export function elapsed(c, now) {
  return Math.min(MAX_MS, c.elapsed + (c.running ? Math.max(0, now - c.running) : 0))
}

export function pause(c, now) {
  c.elapsed = elapsed(c, now)
  c.running = 0
}

export function stepText(c) {
  if (c.manual) return '手填 ' + c.manual + ' 步'
  if (c.unavailable) return c.steps ? '部分估算 ' + c.steps + ' 步' : '估步不可用'
  if (!c.estimate) return ''
  return c.sampled ? '估算 ' + c.steps + ' 步' : '检测传感器…'
}

export function archive(solo, now, version) {
  const item = { v: version, type: 'archive', session: solo.session, startedAt: solo.startedAt,
    endedAt: Math.max(now, solo.startedAt + 1), name: solo.name, marks: {}, notes: {}, moves: [] }
  if (solo.cardio) {
    const c = solo.cardio, move = solo.moves[0]
    const ms = elapsed(c, now)
    if (ms < 1000) return item
    item.endedAt = Math.max(item.endedAt, solo.startedAt + ms)
    item.pausedMs = item.endedAt - solo.startedAt - ms
    item.moves.push(Object.assign({}, move, { sets: [[1, 0, Math.floor(ms / 1000), 1]] }))
    if (c.manual || (c.sampled && (!c.unavailable || c.steps))) item.notes[move.key] = stepText(c)
  } else {
    for (const group of solo.moves) {
      const sets = group.sets.filter(s => s[3])
      if (sets.length) item.moves.push(Object.assign({}, group, { sets }))
      if (solo.marks) for (const row of sets) {
        const mark = solo.marks[row[0]]
        if (mark) item.marks[row[0]] = mark
      }
    }
  }
  return item
}
