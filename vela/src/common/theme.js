// Generated from themes/themes.json via scripts/sync-themes.mjs.
export const DEFAULT_THEME = "volt"
export const PALETTE_KEYS = ["card","cardBorder","btn","accent","accentInk","rest","restInk","restBg","restTrack","success","danger"]
const HEX6 = /^#[0-9A-Fa-f]{6}$/

const PALETTES = {
  "volt": {
    card: "#141820",
    cardBorder: "#2B3340",
    btn: "#1C212A",
    accent: "#C8FF2E",
    accentInk: "#080B08",
    rest: "#FF9F0A",
    restInk: "#0A0C0E",
    restBg: "#2B1F0B",
    restTrack: "#30220D",
    success: "#30D158",
    danger: "#FF9F9D"
  },
  "titanium": {
    card: "#171A21",
    cardBorder: "#343A47",
    btn: "#21252F",
    accent: "#FF5E1A",
    accentInk: "#0F0804",
    rest: "#38BDF8",
    restInk: "#05131C",
    restBg: "#0B2433",
    restTrack: "#113042",
    success: "#34D399",
    danger: "#FF8A8A"
  },
  "cobalt": {
    card: "#101626",
    cardBorder: "#283759",
    btn: "#182138",
    accent: "#4F9CFF",
    accentInk: "#040C18",
    rest: "#F59E0B",
    restInk: "#120C02",
    restBg: "#2B1E07",
    restTrack: "#33240B",
    success: "#34D399",
    danger: "#FF8FA3"
  },
  "emerald": {
    card: "#0F1915",
    cardBorder: "#233D32",
    btn: "#162620",
    accent: "#34D399",
    accentInk: "#04120D",
    rest: "#FB923C",
    restInk: "#160B02",
    restBg: "#2C190B",
    restTrack: "#36200E",
    success: "#4ADE80",
    danger: "#FF9A9A"
  },
  "crimson": {
    card: "#161113",
    cardBorder: "#3A252C",
    btn: "#22191D",
    accent: "#FF3B5C",
    accentInk: "#120407",
    rest: "#FFB020",
    restInk: "#140D02",
    restBg: "#2E2007",
    restTrack: "#38270A",
    success: "#34D399",
    danger: "#FFA8B6"
  },
  "ceramic": {
    card: "#121722",
    cardBorder: "#2C3A56",
    btn: "#1B2232",
    accent: "#5CA0FF",
    accentInk: "#061224",
    rest: "#FF7A1A",
    restInk: "#140A02",
    restBg: "#2E1807",
    restTrack: "#3A1F0A",
    success: "#34D399",
    danger: "#FF8A8A"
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
