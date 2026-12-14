import assert from 'node:assert/strict'
import { test } from 'node:test'
import { readFileSync } from 'node:fs'
import { runInNewContext } from 'node:vm'
import { archive, choices, elapsed, packets, pause, start } from '../src/common/standalone.js'
import { counter, StepMonitor } from '../src/common/steps.js'

test('all standalone presets match the phone catalog and every archive packet fits XMS', () => {
  const window = {}
  runInNewContext(readFileSync(new URL('../../android/src/main/assets/catalog.js', import.meta.url), 'utf8'), {window})
  for (const row of choices().filter(r => r.type === 'plan')) {
    const session = start('fixture', 1700000000000, row.id, row.estimate)
    for (const move of session.moves) {
      const entry = window.EXERCISE_LIST.find(a => a.k === move.key)
      assert.equal(move.name, entry.n)
      assert.equal(move.log, entry.lt || 'weight_reps')
      move.sets.forEach(s => { s[3] = 1 })
    }
    const item = archive(session, 1700000120000, 2)
    const parts = packets(item)
    for (const part of parts) assert.ok(Buffer.byteLength(JSON.stringify(part)) <= 1024)
    if (parts.length > 1) assert.deepEqual(JSON.parse(parts.map(p => p.data).join('')), item)
  }
})

test('active seconds exclude pauses, steps are attributed and optional, never reps or distance', () => {
  const session = start('fixture', 1000, 'run', true)
  const c = session.cardio
  pause(c, 6000)
  assert.equal(elapsed(c, 32000), 5000)
  c.running = 33000
  c.unavailable = true
  const noSamples = archive(session, 39000, 2)
  assert.deepEqual(noSamples.moves[0].sets, [[1,0,11,1]])
  assert.deepEqual(noSamples.notes, {})
  assert.equal(noSamples.pausedMs, 27000)
  c.manual = 120
  assert.equal(archive(session, 39000, 2).notes['trail-run'], '手填 120 步')
  assert.equal(archive(session, 999999999, 2).moves[0].sets[0][2], 86400)
})

test('synthetic baseline, one wrist gesture and periodic peaks in both sensor units', () => {
  for (const scale of [1, 9.81]) {
    const sample = counter()
    let count = 0
    for (let i=0;i<160;i++) {
      const cycle = i % 8
      const z = (i < 80 && i >= 8 ? 1 : cycle === 2 ? 1.23 : cycle === 1 ? 0.87 : 1) * scale
      count += sample({x:0,y:0,z}, 1000 + i*60)
      if (i<80) assert.equal(count, 0)
    }
    assert.equal(count,10)
  }
})

test('sensor denial, silence and late callbacks cannot corrupt a different session', () => {
  let callbacks, stops = 0
  const monitor = new StepMonitor(() => ({
    subscribeAccelerometer(options) { callbacks = options },
    unsubscribeAccelerometer() { stops++ }
  }))
  const c = start('fixture', 1000, 'walk', true).cardio
  monitor.tick(c, 1000)
  const first = callbacks
  monitor.stop()
  monitor.tick(c, 1500)
  first.fail()
  assert.equal(c.unavailable, undefined)
  monitor.tick(c, 5200)
  callbacks.success({x:1,y:0,z:0})
  assert.equal(c.sampled, undefined)
  assert.equal(stops, 2)
  assert.ok(c.unavailable)
  const next = start('fixture', 2000, 'walk', true).cardio
  new StepMonitor(() => { throw Error('unsupported') }).tick(next, 2000)
  assert.ok(next.unavailable)
})
