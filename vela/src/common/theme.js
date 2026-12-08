export const DEFAULT_THEME = 'volt'

const PALETTES = {
  volt: {
    card: '#141820',
    cardBorder: '#2B3340',
    btn: '#1C212A',
    accent: '#C8FF2E',
    accentInk: '#080B08',
    rest: '#FF9F0A',
    restInk: '#0A0C0E',
    restBg: '#2B1F0B',
    restTrack: '#30220D',
    danger: '#FF9F9D'
  },
  titanium: {
    card: '#171A21',
    cardBorder: '#343A47',
    btn: '#21252F',
    accent: '#FF5E1A',
    accentInk: '#FFFFFF',
    rest: '#38BDF8',
    restInk: '#05131C',
    restBg: '#0B2433',
    restTrack: '#113042',
    danger: '#FF8A8A'
  },
  cobalt: {
    card: '#101626',
    cardBorder: '#283759',
    btn: '#182138',
    accent: '#4F9CFF',
    accentInk: '#040C18',
    rest: '#F59E0B',
    restInk: '#120C02',
    restBg: '#2B1E07',
    restTrack: '#33240B',
    danger: '#FF8FA3'
  },
  emerald: {
    card: '#0F1915',
    cardBorder: '#233D32',
    btn: '#162620',
    accent: '#34D399',
    accentInk: '#04120D',
    rest: '#FB923C',
    restInk: '#160B02',
    restBg: '#2C190B',
    restTrack: '#36200E',
    danger: '#FF9A9A'
  },
  crimson: {
    card: '#161113',
    cardBorder: '#3A252C',
    btn: '#22191D',
    accent: '#FF3B5C',
    accentInk: '#FFFFFF',
    rest: '#FFB020',
    restInk: '#140D02',
    restBg: '#2E2007',
    restTrack: '#38270A',
    danger: '#FFA8B6'
  },
  ceramic: {
    // Watch keeps pure black AMOLED background for power/bezel clarity while syncing Ceramic sapphire & orange hues.
    card: '#121722',
    cardBorder: '#2C3A56',
    btn: '#1B2232',
    accent: '#3B82F6',
    accentInk: '#FFFFFF',
    rest: '#FF7A1A',
    restInk: '#140A02',
    restBg: '#2E1807',
    restTrack: '#3A1F0A',
    danger: '#FF8A8A'
  }
}

export function normalizeWatchTheme(id) {
  return typeof id === 'string' && Object.prototype.hasOwnProperty.call(PALETTES, id) ? id : DEFAULT_THEME
}

export function resolveWatchTheme(id) {
  return PALETTES[normalizeWatchTheme(id)]
}
