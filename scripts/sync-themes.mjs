// Generates phone CSS/JS, Android AppTheme.java, and Vela watch theme.js from themes/themes.json.
// Usage:
//   node scripts/sync-themes.mjs          # regenerate all theme files and validate WCAG AA contrast
//   node scripts/sync-themes.mjs --check  # verify generated files are in sync and pass contrast checks
import { readFileSync, writeFileSync } from 'node:fs'
import { join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const root = resolve(fileURLToPath(new URL('..', import.meta.url)))
const checkOnly = process.argv.includes('--check')

const WATCH_KEYS = ['card', 'cardBorder', 'btn', 'accent', 'accentInk', 'rest', 'restInk', 'restBg', 'restTrack', 'success', 'danger']
const HEX6 = /^#[0-9A-Fa-f]{6}$/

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

function javaHex(hex) {
  return '0xff' + hex.slice(1).toLowerCase()
}

function validateSpec(spec) {
  if (!spec || typeof spec.default !== 'string' || !Array.isArray(spec.themes) || !spec.themes.length) {
    throw new Error('themes/themes.json must define default and non-empty themes[]')
  }
  const seen = new Set()
  const base = spec.themes.find(t => t.id === spec.default)
  if (!base) throw new Error('default theme not found in themes[]: ' + spec.default)
  const errors = []

  for (const theme of spec.themes) {
    if (!/^[a-z0-9-]+$/.test(theme.id)) errors.push('invalid theme id: ' + theme.id)
    if (seen.has(theme.id)) errors.push('duplicate theme id: ' + theme.id)
    seen.add(theme.id)
    const p = { ...base.phone, ...theme.phone }
    const w = theme.watch || {}
    for (const key of WATCH_KEYS) {
      if (!HEX6.test(w[key] || '')) errors.push(`${theme.id}.watch.${key} must be #RRGGBB`)
    }
    const phoneChecks = [
      ['ink', 'bg'], ['ink', 'surface'],
      ['muted', 'bg'], ['muted', 'surface'],
      ['dim', 'bg'], ['dim', 'surface'], ['dim', 'surface-2'],
      ['accent', 'bg'], ['accent', 'surface'], ['accent-ink', 'accent'],
      ['rest', 'bg'], ['rest', 'surface'], ['rest-ink', 'rest'],
      ['success', 'bg'], ['success', 'surface'], ['success-ink', 'success'],
      ['danger', 'bg'], ['danger', 'surface']
    ]
    for (const [fg, bg] of phoneChecks) {
      if (!HEX6.test(p[fg] || '') || !HEX6.test(p[bg] || '')) {
        errors.push(`${theme.id}.phone.${fg}/${bg} missing #RRGGBB`)
        continue
      }
      const r = contrast(p[fg], p[bg])
      if (r < 4.5) errors.push(`phone ${theme.id} ${fg}/${bg} contrast ${r.toFixed(2)} < 4.5`)
    }
    const watchChecks = [
      ['accentInk', w.accentInk, w.accent],
      ['restInk', w.restInk, w.rest],
      ['accent/card', w.accent, w.card],
      ['rest/restBg', w.rest, w.restBg],
      ['success/card', w.success, w.card],
      ['danger/btn', w.danger, w.btn]
    ]
    for (const [label, fg, bg] of watchChecks) {
      if (!HEX6.test(fg || '') || !HEX6.test(bg || '')) continue
      const r = contrast(fg, bg)
      if (r < 4.5) errors.push(`watch ${theme.id} ${label} contrast ${r.toFixed(2)} < 4.5`)
    }
  }
  if (errors.length) throw new Error('Theme validation failed:\n  - ' + errors.join('\n  - '))
  return base
}

function buildPhoneCss(spec, base) {
  const path = join(root, 'android/src/main/assets/phone.css')
  const current = readFileSync(path, 'utf8')
  const end = current.indexOf('\n}\n')
  const endCrlf = current.indexOf('\r\n}\r\n')
  const closeAt = endCrlf >= 0 && (end < 0 || endCrlf < end) ? endCrlf + 3 : end + 2
  if (closeAt < 2) throw new Error('phone.css :root block not found')
  const lines = [
    ':root {',
    '  /* Core semantic palette (synced from themes/themes.json; shared contract for all pages) */',
    ...Object.entries(base.phone).map(([k, v]) => `  --${k}: ${v};`),
    '',
    '  /* Backwards-compatible aliases */',
    '  --lime: var(--accent);',
    '  --lime-ink: var(--accent-ink);',
    '  --green: var(--success);',
    '  --amber: var(--rest);',
    '  --red: var(--danger);',
    '}'
  ]
  const rest = current.slice(closeAt).replace(/^\r?\n/, '\n')
  return lines.join('\n') + rest
}

function buildThemesCss(spec) {
  const blocks = spec.themes.filter(t => t.id !== spec.default).map(t => {
    const vars = Object.entries(t.phone).map(([k, v]) => `  --${k}: ${v};`).join('\n')
    return `:root[data-theme="${t.id}"] {\n${vars}\n}`
  })
  return `/* Generated from themes/themes.json via scripts/sync-themes.mjs. Default "${spec.default}" values live in phone.css :root. */

${blocks.join('\n\n')}

/* Theme Picker Sheet */
.theme-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
}

.theme-card {
  appearance: none;
  text-align: left;
  border-radius: 16px;
  padding: 10px;
  background: var(--surface);
  border: 1.5px solid var(--border);
  color: var(--ink);
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.theme-card.active {
  border-color: var(--accent);
  box-shadow: 0 0 0 1px var(--accent-border);
}

.theme-card.is-full {
  grid-column: 1 / -1;
}

.theme-preview {
  height: 58px;
  border-radius: 11px;
  padding: 8px;
  border: 1px solid rgba(127, 127, 127, 0.18);
  display: flex;
  flex-direction: column;
  justify-content: space-between;
}

.theme-preview-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 6px;
}

.theme-preview-bar {
  height: 7px;
  width: 52%;
  border-radius: 999px;
  opacity: 0.88;
}

.theme-preview-pills {
  display: flex;
  align-items: center;
  gap: 6px;
}

.theme-pill-primary {
  height: 15px;
  flex: 1;
  border-radius: 999px;
}

.theme-pill-rest {
  height: 15px;
  width: 34%;
  border-radius: 999px;
}

.theme-meta {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 6px;
}

.theme-name {
  font-size: 13px;
  font-weight: 800;
  color: var(--ink-strong);
}

.theme-sub {
  font-size: 11px;
  color: var(--muted);
  margin-top: 1px;
}

.theme-check {
  width: 18px;
  height: 18px;
  border-radius: 50%;
  background: var(--accent);
  color: var(--accent-ink);
  font-size: 11px;
  font-weight: 900;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.theme-dot-pair {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  margin-right: 4px;
  vertical-align: middle;
}

.theme-dot-swatch {
  width: 10px;
  height: 10px;
  border-radius: 50%;
  display: inline-block;
  border: 1px solid var(--border-strong);
}
`
}

function buildThemesJs(spec, base) {
  const listEntries = spec.themes.map(t => {
    const p = { ...base.phone, ...t.phone }
    return `    {\n` +
      `      id: ${JSON.stringify(t.id)},\n` +
      `      name: ${JSON.stringify(t.name)},\n` +
      `      sub: ${JSON.stringify(t.sub)},\n` +
      `      bg: ${JSON.stringify(p.bg)},\n` +
      `      ambient: ${JSON.stringify(p['bg-ambient'] || 'none')},\n` +
      `      card: ${JSON.stringify(p.surface)},\n` +
      `      ink: ${JSON.stringify(p.ink)},\n` +
      `      accent: ${JSON.stringify(p.accent)},\n` +
      `      rest: ${JSON.stringify(p.rest)}\n` +
      `    }`
  }).join(',\n')

  return `'use strict';
// Generated from themes/themes.json via scripts/sync-themes.mjs.

(function () {
  const STORAGE_KEY = 'gangji.theme';
  const DEFAULT_ID = ${JSON.stringify(spec.default)};

  const LIST = [
${listEntries}
  ];

  const BY_ID = Object.create(null);
  for (let i = 0; i < LIST.length; i++) BY_ID[LIST[i].id] = LIST[i];

  function normalize(id) {
    return id && BY_ID[id] ? id : DEFAULT_ID;
  }

  function find(id) {
    return BY_ID[normalize(id)];
  }

  function apply(id) {
    const valid = normalize(id);
    if (valid === DEFAULT_ID) {
      document.documentElement.removeAttribute('data-theme');
    } else {
      document.documentElement.setAttribute('data-theme', valid);
    }
    try { localStorage.setItem(STORAGE_KEY, valid); } catch (ignored) {}
    return valid;
  }

  function label(id) {
    return find(id).name;
  }

  function swatchBadge(id) {
    const t = find(id);
    return '<span class="theme-dot-pair">' +
      '<span class="theme-dot-swatch" style="background:' + t.accent + ';"></span>' +
      '<span class="theme-dot-swatch" style="background:' + t.rest + ';"></span>' +
    '</span>' + t.name;
  }

  function sheetHtml(currentId) {
    const activeId = normalize(currentId);
    const cards = LIST.map((t, idx) => {
      const isCur = t.id === activeId;
      const isFull = LIST.length % 2 === 1 && idx === 0;
      const previewBg = t.ambient && t.ambient !== 'none' ? t.ambient + ', ' + t.bg : t.bg;
      return (
        '<button type="button" class="theme-card' + (isCur ? ' active' : '') + (isFull ? ' is-full' : '') + '" data-act="chooseTheme" data-theme="' + t.id + '" aria-pressed="' + isCur + '">' +
          '<div class="theme-preview" style="background:' + previewBg + ';">' +
            '<div class="theme-preview-top">' +
              '<span class="theme-preview-bar" style="background:' + t.ink + ';"></span>' +
              '<span style="width:14px;height:7px;border-radius:999px;background:' + t.card + ';border:1px solid rgba(127,127,127,0.3);"></span>' +
            '</div>' +
            '<div class="theme-preview-pills">' +
              '<span class="theme-pill-primary" style="background:' + t.accent + ';"></span>' +
              '<span class="theme-pill-rest" style="background:' + t.rest + ';"></span>' +
            '</div>' +
          '</div>' +
          '<div class="theme-meta">' +
            '<div><div class="theme-name">' + t.name + '</div><div class="theme-sub">' + t.sub + '</div></div>' +
            (isCur ? '<span class="theme-check">✓</span>' : '') +
          '</div>' +
        '</button>'
      );
    }).join('');
    return (
      '<div class="overlay-backdrop" data-act="closeOverlay"></div>' +
      '<div class="sheet">' +
        '<div class="sheet-handle"></div>' +
        '<div class="sheet-head">' +
          '<div><h3 class="sheet-title">界面主题</h3><div class="page-sub">手机界面、通知栏休息条与手表配色同步生效</div></div>' +
          '<button type="button" class="icon-btn" data-act="closeOverlay">✕</button>' +
        '</div>' +
        '<div class="sheet-body"><div class="theme-grid">' + cards + '</div></div>' +
      '</div>'
    );
  }

  // Fast boot paint from cached theme before native strengthUpdate arrives
  try {
    const cached = localStorage.getItem(STORAGE_KEY);
    if (cached && BY_ID[cached]) apply(cached);
  } catch (ignored) {}

  window.GangjiThemes = { LIST, DEFAULT_ID, normalize, find, apply, label, swatchBadge, sheetHtml };
})();
`
}

function buildAppThemeJava(spec, base) {
  const entries = spec.themes.map(t => {
    const p = { ...base.phone, ...t.phone }
    const w = t.watch
    const wArgs = WATCH_KEYS.map(k => JSON.stringify(w[k])).join(', ')
    return `            Map.entry(${JSON.stringify(t.id)}, new AppTheme(${JSON.stringify(t.id)}, ${javaHex(p.bg)}, ${javaHex(p.accent)}, ${javaHex(p.rest)}, ${Boolean(t.lightBars)},\n` +
      `                    watch(${wArgs})))`
  }).join(',\n')

  return `package com.strengthvela.training;

import org.json.JSONObject;

import java.util.List;
import java.util.Map;

/**
 * Generated from themes/themes.json via scripts/sync-themes.mjs.
 * Single source of truth for native Android colors and dynamic watch palettes.
 */
final class AppTheme {
    static final String DEFAULT_ID = ${JSON.stringify(spec.default)};

    final String id;
    final int bg;
    final int accent;
    final int rest;
    final boolean lightBars;
    private final Map<String, String> watch;

    private AppTheme(String id, int bg, int accent, int rest, boolean lightBars, Map<String, String> watch) {
        this.id = id;
        this.bg = bg;
        this.accent = accent;
        this.rest = rest;
        this.lightBars = lightBars;
        this.watch = watch;
    }

    private static Map<String, String> watch(
            String card, String cardBorder, String btn, String accent, String accentInk,
            String rest, String restInk, String restBg, String restTrack, String success, String danger) {
        return Map.ofEntries(
                Map.entry("card", card),
                Map.entry("cardBorder", cardBorder),
                Map.entry("btn", btn),
                Map.entry("accent", accent),
                Map.entry("accentInk", accentInk),
                Map.entry("rest", rest),
                Map.entry("restInk", restInk),
                Map.entry("restBg", restBg),
                Map.entry("restTrack", restTrack),
                Map.entry("success", success),
                Map.entry("danger", danger)
        );
    }

    private static final Map<String, AppTheme> THEMES = Map.ofEntries(
${entries}
    );

    static final List<String> ALL_IDS = List.of(${spec.themes.map(t => JSON.stringify(t.id)).join(', ')});

    static boolean isValid(String id) {
        return id != null && THEMES.containsKey(id);
    }

    static AppTheme of(String id) {
        AppTheme found = id == null ? null : THEMES.get(id);
        return found != null ? found : THEMES.get(DEFAULT_ID);
    }

    /** Compact OLED palette pushed to the watch so new phone themes work without reinstalling the RPK. */
    JSONObject watchPalette() {
        JSONObject out = new JSONObject();
        for (Map.Entry<String, String> entry : watch.entrySet()) {
            try { out.put(entry.getKey(), entry.getValue()); } catch (org.json.JSONException ignored) {}
        }
        return out;
    }
}
`
}

function buildVelaThemeJs(spec) {
  const entries = spec.themes.map(t => {
    const props = WATCH_KEYS.map(k => `    ${k}: ${JSON.stringify(t.watch[k])}`).join(',\n')
    return `  ${JSON.stringify(t.id)}: {\n${props}\n  }`
  }).join(',\n')

  return `// Generated from themes/themes.json via scripts/sync-themes.mjs.
export const DEFAULT_THEME = ${JSON.stringify(spec.default)}
export const PALETTE_KEYS = ${JSON.stringify(WATCH_KEYS)}
const HEX6 = /^#[0-9A-Fa-f]{6}$/

const PALETTES = {
${entries}
}

export function normalizeWatchTheme(id) {
  return typeof id === 'string' && Object.prototype.hasOwnProperty.call(PALETTES, id) ? id : DEFAULT_THEME
}

/** Keeps only valid #RRGGBB entries from a phone-pushed watchTheme payload; returns null if empty. */
export function sanitizeWatchPalette(raw) {
  if (!raw || typeof raw !== 'object') return null
  const out = {}
  let count = 0
  for (const key of PALETTE_KEYS) {
    const value = raw[key]
    if (typeof value === 'string' && HEX6.test(value)) {
      out[key] = value.toUpperCase()
      count++
    }
  }
  return count ? out : null
}

/** Deterministic key for change detection across theme id and dynamic phone-pushed palettes. */
export function paletteSignature(id, remotePalette) {
  const resolved = resolveWatchTheme(id, remotePalette)
  return (typeof id === 'string' && id ? id : DEFAULT_THEME) + '|' + PALETTE_KEYS.map(k => resolved[k]).join(',')
}

/** Resolves a complete OLED palette: phone-pushed colors override built-in fallback so new themes need no RPK update. */
export function resolveWatchTheme(id, remotePalette) {
  const base = PALETTES[normalizeWatchTheme(id)]
  const clean = sanitizeWatchPalette(remotePalette)
  return clean ? Object.assign({}, base, clean) : base
}
`
}

function normalizeEol(s) {
  return s.replace(/\r\n/g, '\n')
}

const spec = JSON.parse(readFileSync(join(root, 'themes/themes.json'), 'utf8'))
const base = validateSpec(spec)

const outputs = [
  ['android/src/main/assets/phone.css', buildPhoneCss(spec, base)],
  ['android/src/main/assets/themes.css', buildThemesCss(spec)],
  ['android/src/main/assets/themes.js', buildThemesJs(spec, base)],
  ['android/src/main/java/com/strengthvela/training/AppTheme.java', buildAppThemeJava(spec, base)],
  ['vela/src/common/theme.js', buildVelaThemeJs(spec)]
]

let drifted = []
for (const [rel, next] of outputs) {
  const full = join(root, rel)
  const prev = normalizeEol(readFileSync(full, 'utf8'))
  if (prev !== normalizeEol(next)) {
    if (checkOnly) drifted.push(rel)
    else writeFileSync(full, next, 'utf8')
  }
}

if (checkOnly) {
  if (drifted.length) {
    console.error('Generated theme files are out of sync with themes/themes.json:\n  - ' + drifted.join('\n  - '))
    process.exit(1)
  }
  console.log(`Themes OK (${spec.themes.length} themes, WCAG AA >= 4.5:1, all ${outputs.length} targets in sync).`)
} else {
  console.log(`Synced ${spec.themes.length} themes from themes/themes.json -> ${outputs.length} targets (WCAG AA >= 4.5:1 passed).`)
}
