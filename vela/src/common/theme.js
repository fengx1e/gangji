// Generated from themes/themes.json via scripts/sync-themes.mjs.
export const DEFAULT_THEME = "light"
export const PALETTE_KEYS = ["card","cardBorder","btn","accent","accentInk","accentSoft","accentText","rest","restInk","restBg","restText","restTrack","muted","success","danger"]
const HEX6 = /^#[0-9A-Fa-f]{6}$/

const PALETTES = {
  "light": {
    card: "#15171C",
    cardBorder: "#22252C",
    btn: "#1D2027",
    accent: "#7C9DFF",
    accentInk: "#0A1430",
    accentSoft: "#1C2643",
    accentText: "#BCCDFF",
    rest: "#A88BFF",
    restInk: "#180F33",
    restBg: "#211A38",
    restText: "#D2C4FF",
    restTrack: "#2C2349",
    muted: "#9A9DA5",
    success: "#4CC38A",
    danger: "#FF8A7E"
  },
  "dark": {
    card: "#15171C",
    cardBorder: "#22252C",
    btn: "#1D2027",
    accent: "#7C9DFF",
    accentInk: "#0A1430",
    accentSoft: "#1C2643",
    accentText: "#BCCDFF",
    rest: "#A88BFF",
    restInk: "#180F33",
    restBg: "#211A38",
    restText: "#D2C4FF",
    restTrack: "#2C2349",
    muted: "#9A9DA5",
    success: "#4CC38A",
    danger: "#FF8A7E"
  }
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
