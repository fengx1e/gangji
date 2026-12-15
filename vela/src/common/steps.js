// Foreground estimate only. Never persist raw accelerometer samples.
export function counter() {
  let gravity = 0, armed = false, previous = 0, peak = 0, interval = 0, streak = 0
  return (sample, now) => {
    if (!sample || ![sample.x, sample.y, sample.z].every(v => typeof v === 'number' && isFinite(v))) return null
    const { x, y, z } = sample
    const magnitude = Math.sqrt(x*x + y*y + z*z)
    if (!(magnitude > 0) || !isFinite(magnitude)) return null
    if (!gravity || now < previous || now - previous > 450) {
      gravity = magnitude
      peak = interval = streak = 0
      armed = false
    }
    previous = now
    // Normalize for sensors reporting g or m/s². Require a trough between peaks.
    const delta = magnitude / gravity - 1
    gravity += (magnitude - gravity) * 0.08
    if (delta < -0.04) armed = true
    if (!armed || delta < 0.12) return 0
    armed = false
    const gap = now - peak
    if (peak && gap < 250) return 0
    if (!peak || gap > 1250 || (interval && Math.abs(gap - interval) > interval * 0.4)) {
      streak = 1
      interval = 0
    } else {
      streak++
      interval = gap
    }
    peak = now
    // Suppress isolated wrist gestures. Credit the first two peaks after confirmation.
    return streak < 3 ? 0 : streak === 3 ? 3 : 1
  }
}

export class StepMonitor {
  constructor(open) { this.open = open }

  stop() {
    const device = this.device
    this.target = null
    this.device = null
    if (device) {
      try { device.unsubscribeAccelerometer() } catch (error) { /* optional API */ }
    }
  }

  tick(cardio, now) {
    if (this.target !== cardio) this.stop()
    if (!cardio || !cardio.running || !cardio.estimate || cardio.unavailable) {
      if (this.target) this.stop()
      return
    }
    if (this.target) {
      if (now - this.last > 3500) this.fail()
      return
    }
    this.target = cardio
    this.last = now
    const count = counter()
    const fail = () => {
      if (this.target !== cardio || this.fail !== fail) return
      cardio.unavailable = true
      this.stop()
    }
    this.fail = fail
    try {
      this.device = this.open()
      this.device.subscribeAccelerometer({
        interval: 'ui',
        success: sample => {
          if (this.target !== cardio || this.fail !== fail) return
          const at = Date.now()
          const steps = count(sample, at)
          if (steps === null) return
          this.last = at
          cardio.sampled = true
          cardio.steps += steps
        },
        fail
      })
    } catch (error) { fail() }
  }
}
