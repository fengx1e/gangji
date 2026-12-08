import assert from 'node:assert/strict'
import { test } from 'node:test'
import { DEFAULT_THEME, normalizeWatchTheme, resolveWatchTheme } from '../src/common/theme.js'
import { readState, VERSION } from '../src/common/protocol.js'
import { targets } from '../targets/compose.mjs'

const IDS = ['volt', 'titanium', 'cobalt', 'emerald', 'crimson', 'ceramic']
const KEYS = ['card', 'cardBorder', 'btn', 'accent', 'accentInk', 'rest', 'restInk', 'restBg', 'restTrack', 'danger']

test('every theme resolves to a complete hex OLED palette and unknown ids fall back to volt', () => {
  for (const id of IDS) {
    assert.equal(normalizeWatchTheme(id), id)
    const palette = resolveWatchTheme(id)
    for (const key of KEYS) {
      assert.match(palette[key], /^#[0-9A-F]{6}$/i, id + '.' + key)
    }
  }
  assert.equal(normalizeWatchTheme(''), DEFAULT_THEME)
  assert.equal(normalizeWatchTheme(null), DEFAULT_THEME)
  assert.equal(normalizeWatchTheme('nonexistent'), DEFAULT_THEME)
  assert.deepEqual(resolveWatchTheme('nonexistent'), resolveWatchTheme(DEFAULT_THEME))
})

test('readState preserves optional top-level theme field on v2 state frames', () => {
  const frame = readState({
    v: VERSION,
    type: 'state',
    at: 1800000000000,
    theme: 'cobalt',
    state: { epoch: 'e1', rev: 1, moves: [] }
  })
  assert.ok(frame)
  assert.equal(frame.theme, 'cobalt')
})

test('active watch targets exclude paused band-9-pro and retain s4 and redmi-watch-6', () => {
  const ids = targets.map(t => t.id)
  assert.deepEqual(ids, ['s4', 'redmi-watch-6'])
})
