import assert from 'node:assert/strict'
import { test } from 'node:test'
import { DEFAULT_HEIGHT, EDGE, EDGE_WIDTH, edgeDraw, edgeGeometry, screenHeight } from '../src/common/edge.js'

const s = EDGE.stroke
const i = EDGE.inset

test('screenHeight scales the real screen to designWidth 466', () => {
  assert.equal(screenHeight({ screenWidth: 432, screenHeight: 514 }, 'rect'), 554)
  assert.equal(screenHeight({ screenWidth: 336, screenHeight: 480 }, 'compact'), 666)
  assert.equal(screenHeight({ screenWidth: 192, screenHeight: 490 }, 'pill'), 1189)
  assert.equal(screenHeight({ screenWidth: 212, screenHeight: 520 }, 'pill'), 1143)
  assert.equal(screenHeight(null, 'pill'), DEFAULT_HEIGHT.pill)
})

for (const [form, H] of [['rect', 554], ['compact', 666], ['pill', 1189], ['pill', 1143]]) {
  test(`${form} ${H}: the edge is one closed loop inside the screen, walked clockwise from the top centre`, () => {
    const g = edgeGeometry(form, H)
    const kinds = g.pieces.map(p => p.kind + (p.corner || p.dir))
    if (form === 'pill') assert.deepEqual(kinds, ['arctr', 'bardown', 'arcbr', 'arcbl', 'barup', 'arctl'])
    else assert.deepEqual(kinds, ['barright', 'arctr', 'bardown', 'arcbr', 'barleft', 'arcbl', 'barup', 'arctl', 'barright'])
    for (const p of g.pieces) {
      const w = p.kind === 'arc' ? p.size : p.w
      const h = p.kind === 'arc' ? p.size : p.h
      assert.ok(p.x >= i - 0.01 && p.y >= i - 0.01, `${p.kind} starts outside the inset`)
      assert.ok(p.x + w <= EDGE_WIDTH - i + 0.01 && p.y + h <= H - i + 0.01, `${p.kind} ends outside the screen`)
    }
    // Bars are flush with the screen edge and as thick as the stroke.
    for (const p of g.pieces.filter(p => p.kind === 'bar')) {
      if (p.dir === 'right') assert.equal(p.y, i)
      if (p.dir === 'down') assert.equal(p.x + p.w, EDGE_WIDTH - i)
      if (p.dir === 'left') assert.equal(p.y + p.h, H - i)
      if (p.dir === 'up') assert.equal(p.x, i)
      assert.equal(Math.min(p.w, p.h), s)
    }
    // Arcs meet the bars: a corner's box touches both edges it joins.
    for (const a of g.pieces.filter(p => p.kind === 'arc')) {
      assert.ok(a.corner[0] === 't' ? a.y === i : Math.abs(a.y + a.size - (H - i)) < 0.01)
      assert.ok(a.corner[1] === 'l' ? a.x === i : Math.abs(a.x + a.size - (EDGE_WIDTH - i)) < 0.01)
    }
  })
}

test('edgeDraw: full, empty and half; the remaining part starts at the top centre', () => {
  const g = edgeGeometry('rect', 554)
  const full = edgeDraw(g, 1)
  assert.equal(full.fills.length, full.tracks.length)
  assert.ok(full.arcs.every(a => a.percent === 100))
  const empty = edgeDraw(g, 0)
  assert.equal(empty.fills.length, 0)
  assert.ok(empty.arcs.every(a => a.percent === 0))
  const half = edgeDraw(g, 0.5)
  const byCorner = Object.fromEntries(half.arcs.map(a => [a.corner, a.percent]))
  assert.equal(byCorner.tr, 100)
  assert.equal(byCorner.tl, 0)
  // First fill starts at the top centre and runs right.
  assert.equal(half.fills[0].x, EDGE_WIDTH / 2)
  assert.equal(half.fills[0].y, i)
  // Filled length adds up to half the loop.
  const arcLen = Math.PI / 2 * (g.radius - s / 2)
  const drawn = half.fills.reduce((sum, f) => sum + Math.max(f.w, f.h), 0) + half.arcs.reduce((sum, a) => sum + arcLen * a.percent / 100, 0)
  assert.ok(Math.abs(drawn - g.total / 2) < 3, `drawn ${drawn} vs ${g.total / 2}`)
  // The bottom bar empties from its left end: its fill is anchored at the right corner.
  const tracks = half.tracks
  const bottomTrack = tracks.find(t => t.y + t.h === 554 - i)
  const bottomFill = half.fills.find(f => f.y + f.h === 554 - i)
  if (bottomFill) assert.equal(bottomFill.x + bottomFill.w, bottomTrack.x + bottomTrack.w)
})
