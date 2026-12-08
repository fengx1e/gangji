import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { test } from 'node:test'
import { DEFAULT_THEME, normalizeWatchTheme, resolveWatchTheme } from '../src/common/theme.js'
import { readState, VERSION } from '../src/common/protocol.js'
import { targets } from '../targets/compose.mjs'

const IDS = ['volt', 'titanium', 'cobalt', 'emerald', 'crimson', 'ceramic']
const KEYS = ['card', 'cardBorder', 'btn', 'accent', 'accentInk', 'rest', 'restInk', 'restBg', 'restTrack', 'danger']

function luminance(hex) {
  const n = parseInt(hex.slice(1), 16)
  const channels = [(n >> 16) & 255, (n >> 8) & 255, n & 255].map(v => {
    const s = v / 255
    return s <= 0.03928 ? s / 12.92 : Math.pow((s + 0.055) / 1.055, 2.4)
  })
  return 0.2126 * channels[0] + 0.7152 * channels[1] + 0.0722 * channels[2]
}

function contrast(a, b) {
  const l1 = luminance(a)
  const l2 = luminance(b)
  return (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05)
}

function parseHexVars(css) {
  const vars = {}
  for (const [, name, value] of css.matchAll(/--([\w-]+)\s*:\s*(#[0-9a-fA-F]{6})\b/g)) vars[name] = value
  return vars
}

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

test('every phone and watch theme meets WCAG AA (>= 4.5:1) contrast on core text and buttons', () => {
  for (const id of IDS) {
    const w = resolveWatchTheme(id)
    assert.ok(contrast(w.accentInk, w.accent) >= 4.5, 'watch ' + id + ' accentInk/accent')
    assert.ok(contrast(w.restInk, w.rest) >= 4.5, 'watch ' + id + ' restInk/rest')
    assert.ok(contrast(w.accent, w.card) >= 4.5, 'watch ' + id + ' accent/card')
    assert.ok(contrast(w.rest, w.restBg) >= 4.5, 'watch ' + id + ' rest/restBg')
  }

  const phoneCss = readFileSync(new URL('../../android/src/main/assets/phone.css', import.meta.url), 'utf8')
  const themesCss = readFileSync(new URL('../../android/src/main/assets/themes.css', import.meta.url), 'utf8')
  const base = parseHexVars(phoneCss.slice(0, phoneCss.indexOf('}')))
  const blocks = { volt: base }
  for (const [, id, body] of themesCss.matchAll(/:root\[data-theme="(\w+)"\]\s*\{([^}]+)\}/g)) {
    blocks[id] = { ...base, ...parseHexVars(body) }
  }
  const pairs = [
    ['ink', 'bg'], ['ink', 'surface'],
    ['muted', 'bg'], ['muted', 'surface'],
    ['dim', 'bg'], ['dim', 'surface'],
    ['accent', 'bg'], ['accent', 'surface'], ['accent-ink', 'accent'],
    ['rest', 'bg'], ['rest', 'surface'], ['rest-ink', 'rest'],
    ['success', 'bg'], ['success', 'surface'], ['success-ink', 'success'],
    ['danger', 'bg'], ['danger', 'surface']
  ]
  for (const id of IDS) {
    const v = blocks[id]
    assert.ok(v, 'missing phone CSS block for ' + id)
    for (const [fg, bg] of pairs) {
      const ratio = contrast(v[fg], v[bg])
      assert.ok(ratio >= 4.5, `phone ${id} ${fg}/${bg} contrast ${ratio.toFixed(2)} < 4.5`)
    }
  }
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
