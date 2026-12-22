// What the two value boxes show for one set. Timed and distance moves are recorded on the phone: it sends
// `metric` on the group and `amounts` {row id: [seconds, metres]} on the state. The watch shows them and can
// complete the set, but does not edit them. Older phones send neither and only mark the name.
const PHONE_ONLY = '（手机记）'

function pad2(value) { return value < 10 ? '0' + value : String(value) }

/** m:ss; from one hour h:mm, so the text still fits the box. */
export function timeValue(seconds) {
  const minutes = Math.floor(seconds / 60)
  return seconds >= 3600 ? { value: Math.floor(minutes / 60) + ':' + pad2(minutes % 60), unit: '小时' }
    : { value: minutes + ':' + pad2(seconds % 60), unit: '分秒' }
}

export function distanceValue(metres) {
  if (metres < 1000) return { value: String(metres), unit: 'm' }
  const km = metres / 1000
  return { value: String(Number(km.toFixed(km < 10 ? 2 : 1))), unit: 'km' }
}

function box(label, shown) { return { label, value: shown.value, unit: shown.unit } }

/** { locked, title, left, right, text }; left is null when the set has only one value. */
export function metricsFor(state, entry) {
  const { group, row } = entry
  const metric = group.metric || ''
  const amount = (state.amounts || {})[row[0]]
  const title = group.name.replace(PHONE_ONLY, '')
  const weight = box('重量', { value: String(row[1] / 10), unit: 'kg' })
  if (!metric && group.name.indexOf(PHONE_ONLY) === -1) {
    const right = box('次数', { value: String(row[2]), unit: '次' })
    return { locked: false, title, left: weight, right, text: weight.value + 'kg × ' + right.value + '次' }
  }
  if (!metric || !Array.isArray(amount)) {
    return { locked: true, title, left: null, right: box('数值', { value: '—', unit: '手机' }), text: '数值看手机' }
  }
  const time = box('时长', timeValue(amount[0]))
  const distance = box('距离', distanceValue(amount[1]))
  const right = metric === 'weight_distance' ? distance : time
  const left = metric === 'distance_time' ? (amount[1] > 0 ? distance : null) : (row[1] > 0 ? weight : null)
  const textOf = item => item === time ? time.value : item.value + item.unit
  return { locked: true, title, left, right, text: (left ? textOf(left) + ' · ' : '') + textOf(right) }
}
