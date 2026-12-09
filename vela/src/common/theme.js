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
  "warm-latte": {
    card: "#1D1814",
    cardBorder: "#3B3027",
    btn: "#28211B",
    accent: "#DEC09A",
    accentInk: "#1A120A",
    rest: "#E6B26B",
    restInk: "#1C1204",
    restBg: "#2D2110",
    restTrack: "#3D2D16",
    success: "#8BC297",
    danger: "#F08C85"
  },
  "celadon-rain": {
    card: "#111E1C",
    cardBorder: "#253E3A",
    btn: "#192B28",
    accent: "#7EC9BA",
    accentInk: "#061A16",
    rest: "#84BED9",
    restInk: "#061822",
    restBg: "#112530",
    restTrack: "#183442",
    success: "#74CFA6",
    danger: "#F08C92"
  },
  "classic-navy": {
    card: "#121A26",
    cardBorder: "#283850",
    btn: "#1B2636",
    accent: "#82B5F0",
    accentInk: "#061326",
    rest: "#E6B468",
    restInk: "#1C1204",
    restBg: "#2D210F",
    restTrack: "#3D2D15",
    success: "#6EC99B",
    danger: "#F28B92"
  },
  "cloud-lilac": {
    card: "#191626",
    cardBorder: "#352E50",
    btn: "#231F36",
    accent: "#BCA8FF",
    accentInk: "#120A29",
    rest: "#E596BD",
    restInk: "#210815",
    restBg: "#2F1522",
    restTrack: "#3F1D2E",
    success: "#74CFA6",
    danger: "#F58CA0"
  },
  "darkroom": {
    card: "#18181B",
    cardBorder: "#323238",
    btn: "#232328",
    accent: "#F2F2F4",
    accentInk: "#111113",
    rest: "#FF6257",
    restInk: "#1A0504",
    restBg: "#301210",
    restTrack: "#421916",
    success: "#B8C0C8",
    danger: "#FF8C87"
  },
  "deep-lagoon": {
    card: "#0F2028",
    cardBorder: "#24414E",
    btn: "#162C36",
    accent: "#69CBCB",
    accentInk: "#061C1E",
    rest: "#8AC0F0",
    restInk: "#061726",
    restBg: "#112536",
    restTrack: "#19354D",
    success: "#68D1A8",
    danger: "#F796A0"
  },
  "sunset-glow": {
    card: "#1D171F",
    cardBorder: "#3E3042",
    btn: "#29202C",
    accent: "#F2A285",
    accentInk: "#1F0C06",
    rest: "#F0C47A",
    restInk: "#1E1404",
    restBg: "#2F2410",
    restTrack: "#403116",
    success: "#84CCA4",
    danger: "#FF99A5"
  },
  "cashmere": {
    card: "#1C1A18",
    cardBorder: "#3B3630",
    btn: "#272420",
    accent: "#D8BC8E",
    accentInk: "#1A1308",
    rest: "#DC9B78",
    restInk: "#1C0D05",
    restBg: "#2E1E15",
    restTrack: "#3E291D",
    success: "#83C79E",
    danger: "#F2948F"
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
