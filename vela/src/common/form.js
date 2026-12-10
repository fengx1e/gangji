export const DEFAULT_FORM = 'round'
export const FORMS = ['round', 'rect', 'compact', 'pill']

/**
 * Classifies a Xiaomi Vela wearable screen into one of four layout tiers under designWidth 466:
 *   - 'round'   : circular watches (Watch S4 466x466, Watch S3 466x466, Watch S5 480x480)
 *   - 'rect'    : wide rectangular watches (Redmi Watch 6 432x514, ratio ~0.84)
 *   - 'compact' : mid-width rectangular bands (Band 9 Pro 336x480, ratio ~0.70)
 *   - 'pill'    : narrow pill/capsule bands (Band 9 192x490, Band 10 212x520, ratio < 0.50)
 */
export function detectForm(info) {
  if (!info || typeof info !== 'object') return DEFAULT_FORM
  const shape = typeof info.screenShape === 'string' ? info.screenShape.toLowerCase().trim() : ''
  const w = Number(info.screenWidth) || 0
  const h = Number(info.screenHeight) || 0
  const ratio = w > 0 && h > 0 ? w / h : 0

  if (shape === 'circle' || shape === 'round') return 'round'
  if (shape === 'pill-shaped' || shape === 'pill' || shape === 'capsule') return 'pill'
  if (ratio > 0) {
    if (ratio >= 0.95) return 'round'
    if (ratio < 0.5) return 'pill'
    if (ratio < 0.78) return 'compact'
    return 'rect'
  }
  if (shape === 'rect' || shape === 'rectangle') return 'rect'
  return DEFAULT_FORM
}
