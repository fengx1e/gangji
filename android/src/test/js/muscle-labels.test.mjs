import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { runInNewContext } from 'node:vm';
import { createRequire } from 'node:module';

const require = createRequire(import.meta.url);
const { rows, matches, html } = require('../../main/assets/muscle-labels.js');
const window = {};
runInNewContext(readFileSync(new URL('../../main/assets/catalog.js', import.meta.url), 'utf8'), { window });
const list = window.EXERCISE_LIST;
const byKey = key => list.find(ex => ex.k === key);

test('press and squat preserve the target and name lower-weight helpers in priority order', () => {
  const bench = byKey(window.LEGACY_EXERCISE_KEYS.ex_0025);
  assert.deepEqual(rows(bench), [['主练', ['胸大肌']], ['辅助', ['三角肌', '肱三头肌']]]);
  assert.ok(matches(bench, '肱三头肌'));
  assert.deepEqual(rows(byKey('barbell-squat')), [['主练', ['股四头肌']], ['辅助', ['臀肌', '腘绳肌']]]);
});

test('multiple main targets and specific regions survive unordered map keys', () => {
  assert.deepEqual(rows(byKey('close-grip-incline-push-up')),
    [['主练', ['胸大肌', '肱三头肌']], ['辅助', ['三角肌']]]);
  assert.deepEqual(rows({ t: '三角肌后束', m: { forearm: 0.5, deltoids: 1 } }),
    [['主练', ['三角肌后束']], ['辅助', ['前臂肌群']]]);
  assert.deepEqual(rows({ t: '背阔肌', m: { 'upper-back': 1 } }), [['主练', ['背阔肌']]]);
});

test('cardio, recovery and unclassified entries do not invent strength roles', () => {
  assert.deepEqual(rows(list.find(ex => ex.t === '心肺耐力')), [['目标', ['心肺耐力']]]);
  assert.deepEqual(rows({ t: '髋屈肌', m: { quadriceps: 1 }, rc: 1 }), [['涉及', ['髋屈肌']]]);
  for (const ex of [null, {}, { custom: true, t: '自定义动作' }]) {
    assert.equal(html(ex, String), '');
  }
});

test('the catalog and retired entries never show duplicate or empty labels', () => {
  for (const ex of [...list, ...window.RETIRED_EXERCISES]) {
    const labels = rows(ex);
    const names = labels.flatMap(([, muscles]) => muscles);
    assert.equal(names[0], ex.t, ex.k);
    assert.equal(new Set(names).size, names.length, ex.k);
    assert.ok(names.every(name => name && matches(ex, name)), ex.k);
    if (ex.rc || ex.p === '有氧') assert.ok(!labels.some(([role]) => role === '主练'), ex.k);
  }
});

test('chest emphasis follows the movement, including opposite push-up and bench angles', () => {
  for (const [upper, lower] of [
    ['barbell-incline-bench-press', 'decline-barbell-bench-press'],
    ['decline-push-up', 'incline-push-up'],
    ['cable-low-to-high-fly', 'cable-high-to-low-fly'],
    ['dumbbell-incline-chest-fly', 'dumbbell-decline-chest-fly']
  ]) {
    for (const [key, focus, opposite] of [[upper, '上胸', '下胸'], [lower, '下胸', '上胸']]) {
      const ex = byKey(key);
      assert.ok(html(ex, String).includes('偏' + focus), key);
      assert.ok(matches(ex, focus) && matches(ex, '胸大肌'), key);
      assert.ok(!matches(ex, opposite), key);
    }
  }
  assert.ok(matches(byKey(window.LEGACY_EXERCISE_KEYS.ex_0047), '胸大肌上部'));
  assert.ok(matches(byKey('decline-machine-chest-press'), '下胸肌'));
});

test('emphasis stays attached to the chest label without reclassifying the muscles', () => {
  const narrow = byKey('gj_0260');
  assert.deepEqual(rows(narrow), [['主练', ['肱三头肌']], ['辅助', ['胸大肌', '三角肌']]]);
  const text = html(narrow, String).replace(/<[^>]+>/g, '');
  assert.equal(text, '主练肱三头肌辅助胸大肌（偏上胸）、三角肌');
  for (const ex of [byKey('barbell-bench-press'), byKey('push-up'), byKey('cable-pec-fly'),
    { ...narrow, custom: true }, { ...narrow, rc: 1 }, { ...narrow, k: 'unknown', n: '上斜卧推' }]) {
    assert.ok(!html(ex, String).includes('muscle-focus'));
    assert.ok(!matches(ex, '上胸') && !matches(ex, '下胸'));
  }
});

test('custom muscle mapping uses explicit weights and skips unknown keys',()=>{
  const {weights}=require('../../main/assets/muscle-labels.js');
  const m=weights({chest:1,triceps:.5,unknown:1,neck:25});
  assert.deepEqual(m,{chest:1,triceps:.5});
  assert.deepEqual(rows({custom:true,assigned:true,m}),[['主练',['胸大肌']],['辅助',['肱三头肌']]]);
});

test('list labels: 主/辅, chest focus as 上/下; tiles stack the roles and carry short names', () => {
  const { line } = require('../../main/assets/muscle-labels.js');
  const strip = s => s.replace(/<[^>]+>/g, '');
  const pick = (s, cls) => [...s.matchAll(new RegExp('<span class="' + cls + '">([^<]*)</span>', 'g'))].map(m => m[1]);
  const incline = byKey('barbell-incline-bench-press');
  assert.equal(strip(line(incline, String)), '主胸大肌（上）辅三角肌、肱三头肌');
  assert.ok(!line(incline, String).includes('偏'));
  assert.ok(html(incline, String).includes('偏上胸'));
  const tile = line(incline, String, true);
  assert.deepEqual(pick(tile, 'm-full'), ['胸大肌（上）', '三角肌、肱三头肌']);
  assert.deepEqual(pick(tile, 'm-short'), ['上胸', '肩、三头']);
  assert.ok(tile.includes('fit-7'));
  assert.deepEqual(pick(line(byKey('decline-barbell-bench-press'), String, true), 'm-short'), ['下胸', '肩、三头']);
  assert.deepEqual(pick(line(byKey('gj_0260'), String, true), 'm-full'), ['肱三头肌', '胸大肌（上）、三角肌']);
  assert.deepEqual(pick(line(byKey('barbell-bench-press'), String, true), 'm-full'), ['胸大肌', '三角肌、肱三头肌']);
  assert.deepEqual(pick(line(list.find(ex => ex.t === '心肺耐力'), String, true), 'm-short'), ['心肺']);
  assert.equal(line(null, String), '');
  for (const ex of list) {
    const text = strip(line(ex, String, true));
    assert.ok(!/undefined|、、/.test(text), ex.k);
  }
});
