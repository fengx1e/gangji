import assert from 'node:assert/strict'
import { execFileSync } from 'node:child_process'
import { readFileSync } from 'node:fs'
import { test } from 'node:test'
import { fileURLToPath } from 'node:url'
import {
  DEFAULT_THEME,
  PALETTE_KEYS,
  normalizeWatchTheme,
  paletteSignature,
  resolveWatchTheme,
  sanitizeWatchPalette
} from '../src/common/theme.js'
import { readState, VERSION } from '../src/common/protocol.js'

const spec = JSON.parse(readFileSync(new URL('../../themes/themes.json', import.meta.url), 'utf8'))
const IDS = spec.themes.map(t => t.id)

test('generated phone/native/watch theme files stay in sync with themes/themes.json and pass WCAG AA', () => {
  const script = fileURLToPath(new URL('../../scripts/sync-themes.mjs', import.meta.url))
  const out = execFileSync(process.execPath, [script, '--check'], { encoding: 'utf8' })
  assert.match(out, /Themes OK/)
})

test('every theme resolves to a complete hex OLED palette and unknown ids fall back to default', () => {
  for (const id of IDS) {
    assert.equal(normalizeWatchTheme(id), id)
    const palette = resolveWatchTheme(id)
    for (const key of PALETTE_KEYS) {
      assert.match(palette[key], /^#[0-9A-F]{6}$/i, id + '.' + key)
    }
  }
  assert.equal(normalizeWatchTheme(''), DEFAULT_THEME)
  assert.equal(normalizeWatchTheme(null), DEFAULT_THEME)
  assert.equal(normalizeWatchTheme('nonexistent'), DEFAULT_THEME)
  assert.deepEqual(resolveWatchTheme('nonexistent'), resolveWatchTheme(DEFAULT_THEME))
})

test('phone-pushed watchTheme applies brand-new themes without RPK update and ignores invalid values', () => {
  const custom = {
    card: '#161324',
    cardBorder: '#342B52',
    btn: '#201B33',
    accent: '#C084FC',
    accentInk: '#12081F',
    rest: '#38BDF8',
    restInk: '#05131C',
    restBg: '#0B2433',
    restTrack: '#113042',
    success: '#4ADE80',
    danger: '#FB7185'
  }
  const resolved = resolveWatchTheme('future-violet', custom)
  // An older phone sends only the original keys; the newer tint keys keep the built-in dark values.
  assert.deepEqual(resolved, Object.assign({}, resolveWatchTheme(DEFAULT_THEME), custom))
  assert.notEqual(paletteSignature('future-violet', custom), paletteSignature('dark', null))

  // Malformed entries are ignored while valid entries still override the fallback.
  assert.equal(sanitizeWatchPalette({ accent: 'javascript:alert(1)', card: '#123' }), null)
  const partial = resolveWatchTheme('future-violet', { accent: '#c084fc', bad: 'red', rest: 'not-hex' })
  assert.equal(partial.accent, '#C084FC')
  assert.equal(partial.rest, resolveWatchTheme(DEFAULT_THEME).rest)
})

test('readState preserves optional theme and watchTheme fields on v2 state frames', () => {
  const frame = readState({
    v: VERSION,
    type: 'state',
    at: 1800000000000,
    theme: 'future-violet',
    watchTheme: { accent: '#C084FC', accentInk: '#12081F' },
    state: { epoch: 'e1', rev: 1, moves: [] }
  })
  assert.ok(frame)
  assert.equal(frame.theme, 'future-violet')
  assert.equal(frame.watchTheme.accent, '#C084FC')
})
