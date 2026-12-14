// Where the rest view's pieces land on each screen, and whether they stay clear of the rest ring.
// Mirrors the flex layout of index.ux: .screen = column, space-between (topMeta, panel, status);
// .panel = column, centred. Text counts by its estimated glyph width (ellipsized text by its box),
// buttons and badges by their whole box.
import { EDGE, edgeGeometry } from '../src/common/edge.js'

export const CLEARANCE = 8
const W = 466

export function glyphWidth(text, fontSize) {
  let em = 0
  for (const ch of text) {
    if (/[　-鿿＀-￯]/.test(ch)) em += 1
    else if (/[0-9]/.test(ch)) em += 0.58
    else if (/[:·. ]/.test(ch)) em += 0.32
    else em += 0.6
  }
  return em * fontSize * 1.05
}

export function makeRestLayout(css) {
  const get = (base, form, prop) => {
    const merged = Object.assign({}, css['.' + base], form !== 'round' ? css['.' + base + '-' + form] : null)
    const raw = merged[prop]
    return raw === undefined ? undefined : Number(String(raw).replace('px', ''))
  }
  const num = (base, form, prop) => get(base, form, prop) || 0

  return function restLayout(form, H, texts) {
    const boxes = []
    const padTop = num('screen', form, 'padding-top')
    const padBottom = num('screen', form, 'padding-bottom')
    const tmH = num('topMeta', form, 'height')
    const panelH = num('panel', form, 'height')
    const stH = num('status', form, 'height')
    const gap = (H - padTop - padBottom - tmH - panelH - stH) / 2
    const text = (name, base, y, h, str, ellipsis) => {
      const fs = num(base, form, 'font-size')
      const box = num(base, form, 'width')
      const w = ellipsis ? box : Math.min(box, glyphWidth(str, fs))
      boxes.push({ name, x: (W - w) / 2, y: y + (h - fs) / 2, w, h: fs })
    }
    const solid = (name, x, y, w, h) => boxes.push({ name, x, y, w, h })

    const clockH = num('clockText', form, 'height')
    text('clockText', 'clockText', padTop + (tmH - clockH) / 2, clockH, texts.meta)
    text('status', 'status', H - padBottom - stH, stH, texts.status, true)

    const panelTop = padTop + tmH + gap
    const items = ['restBadge', 'clock', 'next', 'subLabel', form === 'pill' ? 'restActionsPill' : 'restActions']
    const outer = b => num(b, form, 'height') + num(b, form, 'margin-top') + num(b, form, 'margin-bottom')
    let y = panelTop + (panelH - items.reduce((s, b) => s + outer(b), 0)) / 2
    for (const b of items) {
      const top = y + num(b, form, 'margin-top')
      const h = num(b, form, 'height')
      const w = num(b, form, 'width')
      const x = (W - w) / 2
      if (b === 'restBadge') solid('restBadge', x, top, w, h)
      else if (b === 'clock') text('clock', 'clock', top, h, texts.clock)
      else if (b === 'next') text('next', 'next', top, h, '', true)
      else if (b === 'subLabel') text('subLabel', 'subLabel', top, h, texts.next)
      else if (b === 'restActions') {
        const ws = [num('smallBtn', form, 'width'), num('smallBtn', form, 'width'), get('restPrimary', form, 'width') || num('smallBtn', form, 'width')]
        const bh = num('smallBtn', form, 'height')
        const free = (w - ws[0] - ws[1] - ws[2]) / 2
        const by = top + (h - bh) / 2
        solid('btn −10', x, by, ws[0], bh)
        solid('btn +10', x + ws[0] + free, by, ws[1], bh)
        solid('btn 跳过', x + w - ws[2], by, ws[2], bh)
      } else {
        const sh = num('pillSkipBtn', form, 'height')
        const sw = num('pillSkipBtn', form, 'width')
        solid('btn 跳过', (W - sw) / 2, top, sw, sh)
        const ah = num('pillAdjBtn', form, 'height')
        const aw = num('pillAdjBtn', form, 'width')
        const rw = num('pillAdjRow', form, 'width')
        const ry = top + h - num('pillAdjRow', form, 'height')
        solid('btn −10', (W - rw) / 2, ry, aw, ah)
        solid('btn +10', (W + rw) / 2 - aw, ry, aw, ah)
      }
      y += outer(b)
    }
    return boxes
  }
}

// How far inside the ring's inner edge a point is (negative = overlapping), worst case: the arc's
// radius is its outer edge and the stroke is drawn inward.
export function clearanceAt(form, H, x, y, roundRing) {
  if (form === 'round') {
    const cx = roundRing.left + roundRing.centerX
    const cy = roundRing.top + roundRing.centerY
    return roundRing.radius - roundRing.stroke - Math.hypot(x - cx, y - cy)
  }
  const R = edgeGeometry(form, H).radius
  const i = EDGE.inset
  const qx = Math.max(i + R, Math.min(W - i - R, x))
  const qy = Math.max(i + R, Math.min(H - i - R, y))
  return R - EDGE.stroke - Math.hypot(x - qx, y - qy)
}

export function collisions(form, H, boxes, roundRing) {
  const out = []
  for (const b of boxes) {
    const worst = Math.min(...[[b.x, b.y], [b.x + b.w, b.y], [b.x, b.y + b.h], [b.x + b.w, b.y + b.h]]
      .map(([x, y]) => clearanceAt(form, H, x, y, roundRing)))
    if (worst < CLEARANCE) out.push(b.name + ' ' + worst.toFixed(1))
  }
  return out
}
