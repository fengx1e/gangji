// Rest countdown drawn along the screen edge on rect, compact and pill screens (round uses one arc).
// The edge is a rounded rectangle: straight bars plus four quarter arcs at the corners, walked
// clockwise from the top centre. The remaining time is the part still drawn, like the round ring.

export const EDGE_WIDTH = 466
export const EDGE = {
  inset: 4,
  stroke: 14,
  // Outer radius of each corner arc, in design px. Pill bands have half-circle ends.
  corner: { rect: 116, compact: 116, pill: 229 }
}
// Logical screen height when device.getInfo() does not say.
export const DEFAULT_HEIGHT = { round: 466, rect: 554, compact: 665, pill: 1143 }

export function screenHeight(info, form) {
  const w = info && Number(info.screenWidth)
  const h = info && Number(info.screenHeight)
  if (w > 0 && h > 0) return Math.round(h * EDGE_WIDTH / w)
  return DEFAULT_HEIGHT[form] || DEFAULT_HEIGHT.round
}

// Corner order and Vela arc start angles (0deg = 12 o'clock, clockwise).
const ARC_START = { tr: 0, br: 90, bl: 180, tl: 270 }

/**
 * Pieces of the edge in drawing order. Bars carry their box and the direction they are walked;
 * arcs carry their box (a square of the outer radius) and corner.
 */
export function edgeGeometry(form, height) {
  const W = EDGE_WIDTH
  const H = height
  const i = EDGE.inset
  const s = EDGE.stroke
  const R = Math.min(EDGE.corner[form] || EDGE.corner.rect, W / 2 - i, H / 2 - i)
  const left = i + R
  const right = W - i - R
  const top = i + R
  const bottom = H - i - R
  const arcLen = Math.PI / 2 * (R - s / 2)
  const pieces = []
  const bar = (dir, x, y, len) => {
    if (len <= 0.5) return
    const across = dir === 'right' || dir === 'left'
    pieces.push({ kind: 'bar', dir, len,
      x: dir === 'left' ? x - len : x, y: dir === 'up' ? y - len : y,
      w: across ? len : s, h: across ? s : len })
  }
  const arc = (corner, cx, cy) => {
    pieces.push({ kind: 'arc', corner, len: arcLen, x: cx - R, y: cy - R, size: 2 * R, start: ARC_START[corner] })
  }
  bar('right', W / 2, i, right - W / 2)
  arc('tr', right, top)
  bar('down', W - i - s, top, bottom - top)
  arc('br', right, bottom)
  bar('left', right, H - i - s, right - left)
  arc('bl', left, bottom)
  bar('up', i, bottom, bottom - top)
  arc('tl', left, top)
  bar('right', left, i, W / 2 - left)
  const total = pieces.reduce((sum, p) => sum + p.len, 0)
  return { pieces, total, radius: R }
}

function round1(v) {
  return Math.round(v * 10) / 10
}

/**
 * What to draw for `ratio` (0..1) of the time left: the track bars (all bars, full length), the filled
 * part of each bar, and each arc with its percent. Lengths are walked in order from the top centre.
 */
export function edgeDraw(geometry, ratio) {
  let left = Math.max(0, Math.min(1, ratio)) * geometry.total
  const tracks = []
  const fills = []
  const arcs = []
  for (const p of geometry.pieces) {
    const used = Math.max(0, Math.min(p.len, left))
    left -= used
    if (p.kind === 'arc') {
      arcs.push({ corner: p.corner, x: round1(p.x), y: round1(p.y), size: p.size, start: p.start,
        percent: Math.round(100 * used / p.len) })
      continue
    }
    tracks.push({ x: round1(p.x), y: round1(p.y), w: round1(p.w), h: round1(p.h) })
    if (used <= 0.5) continue
    // The filled part starts where the walk enters the bar.
    const across = p.dir === 'right' || p.dir === 'left'
    const x = p.dir === 'left' ? p.x + p.len - used : p.x
    const y = p.dir === 'up' ? p.y + p.len - used : p.y
    fills.push({ x: round1(x), y: round1(y), w: round1(across ? used : p.w), h: round1(across ? p.h : used) })
  }
  return { tracks, fills, arcs }
}
