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
