import test from 'node:test';
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';

const require = createRequire(import.meta.url);
const S = require('../../main/assets/share.js');

const PLAN = {
  id: 7, name: '推日 · 胸肩', restSeconds: 120, position: 2,
  moves: [
    { key: 'ex_0025', name: '杠铃卧推', sets: [[11, 300, 10, 1, 'warmup'], [12, 600, 8, 1], [13, 600, 8, 0], [14, 600, 8, 0]] },
    { key: 'lyd_c_43f35b6243f35b6243f35b6243f35b62', name: '绳索单臂反向飞鸟', sets: [[15, 75, 15, 0], [16, 75, 12, 0, 'drop']] },
  ],
};
const MINE = { lyd_c_43f35b6243f35b6243f35b6243f35b62: { k: 'lyd_c_43f35b6243f35b6243f35b6243f35b62', n: '绳索单臂反向飞鸟', p: '肩部', e: '绳索' } };

test('new keys are independent of exercise names', () => {
  const first = S.newCustomKey(new Set());
  const next = S.newCustomKey(new Set([first]));
  assert.match(first,/^lyd_c_[0-9a-f]{32}$/);
  assert.notEqual(next,first);
});

test('a shared plan reads back as the same plan, with fresh rows and the custom exercise', () => {
  const text = S.encode(PLAN, key => MINE[key] || null);
  assert.match(text, /^【来硬的训练计划】推日 · 胸肩\n2 个动作 · 共 6 组 · 组间休息 120 秒\n/);
  assert.match(text, /· 杠铃卧推 {2}3×8 60kg（另 1 组热身）/);
  assert.match(text, /· 绳索单臂反向飞鸟 {2}7\.5kg×15 \/ 7\.5kg×12/);
  assert.ok(S.has(text));
  const plan = S.decode('朋友发来：\n' + text + '\n（来自微信）');
  assert.deepEqual(plan, {
    name: '推日 · 胸肩', restSeconds: 120,
    moves: [
      { key: 'ex_0025', name: '杠铃卧推', sets: [[0, 300, 10, 0, 'warmup'], [0, 600, 8, 0], [0, 600, 8, 0], [0, 600, 8, 0]] },
      { key: 'lyd_c_43f35b6243f35b6243f35b6243f35b62', name: '绳索单臂反向飞鸟', sets: [[0, 75, 15, 0], [0, 75, 12, 0, 'drop']] },
    ],
    custom: [{ k: 'lyd_c_43f35b6243f35b6243f35b6243f35b62', n: '绳索单臂反向飞鸟', p: '肩部', e: '绳索' }],
  });
});

test('damaged or out-of-range shares are refused', () => {
  const payload = data => S.MARK + Buffer.from(JSON.stringify(data)).toString('base64url');
  const good = { n: 'A', r: 90, m: [['ex_0025', '卧推', [[600, 8]]]] };
  assert.ok(S.decode(payload(good)));
  assert.equal(S.decode('没有计划的文字'), null);
  assert.equal(S.decode(S.MARK + 'not-base64-json!'), null);
  assert.equal(S.decode(payload({ ...good, r: 901 })), null);
  assert.equal(S.decode(payload({ ...good, n: '' })), null);
  assert.equal(S.decode(payload({ ...good, m: [] })), null);
  assert.equal(S.decode(payload({ ...good, m: [['BAD KEY', '卧推', [[600, 8]]]] })), null);
  assert.equal(S.decode(payload({ ...good, m: [['ex_0025', '卧推', [[5001, 8]]]] })), null);
  assert.equal(S.decode(payload({ ...good, m: [['ex_0025', '卧推', Array(31).fill([600, 8])]] })), null);
  // A custom exercise with an unknown part is dropped, the plan still imports.
  const plan = S.decode(payload({ ...good, c: [['lyd_c_00000000000000000000000000000000', '自创', '脖子', '其他']] }));
  assert.deepEqual(plan.custom, []);
});

test('an imported plan gets a free name', () => {
  assert.equal(S.freeName('推日', ['拉日']), '推日');
  assert.equal(S.freeName('推日', ['推日', '推日 2']), '推日 3');
  assert.equal(S.freeName('一二三四五六七八九十一二三四五六七八九十一二三四五六七八九十', ['一二三四五六七八九十一二三四五六七八九十一二三四五六七八九十']).length, 30);
});

test('shared plans preserve 64-char slugs, logging metadata, long durations and distances', () => {
  const mixed = {
    name: '核心与有氧', restSeconds: 60,
    moves: [
      { key: 'lever-incline-single-arm-chest-press', name: '上斜单臂器械推胸', sides: 'single', sets: [[1, 350, 10, 0]] },
      { key: 'treadmill-running-steady-state', name: '跑步机慢跑', log: 'distance_time', load: 'none', sets: [[2, 0, 1800, 0, '', 5000]] },
      { key: 'machine-assisted-pull-up', name: '器械辅助引体向上', log: 'assisted_reps', load: 'assist', sets: [[3, 200, 10, 0]] },
    ],
  };
  const text = S.encode(mixed);
  assert.match(text, /5km 30:00/);
  assert.match(text, /−20kg×10/);
  const back = S.decode(text);
  assert.deepEqual(back.moves, [
    { key: 'lever-incline-single-arm-chest-press', name: '上斜单臂器械推胸', sides: 'single', sets: [[0, 350, 10, 0]] },
    { key: 'treadmill-running-steady-state', name: '跑步机慢跑', log: 'distance_time', load: 'none', sets: [[0, 0, 1800, 0, '', 5000]] },
    { key: 'machine-assisted-pull-up', name: '器械辅助引体向上', log: 'assisted_reps', load: 'assist', sets: [[0, 200, 10, 0]] },
  ]);
});

test('split prescriptions use a distinct marker and retain unequal weights', () => {
  const sets = [[0,100,10,0,'',0,'L'], [0,120,8,0,'',0,'R']];
  const plan = {name:'左右',restSeconds:90,moves:[{key:'row',name:'划船',sides:'single',sets}]};
  const code = S.encode(plan);
  assert.match(code, /LAIYINGDE-PLAN-2:/);
  assert.deepEqual(S.decode(code).moves[0].sets, sets);
});

test('move rules and weekly RPE travel with a shared plan', () => {
  const plan = { name: '力量', restSeconds: 180, cycle: { since: 1, weeks: [{ name: '积累', load: 100, sets: 0, rpe: 7 }, { name: '减载', load: 60, sets: -1 }] },
    moves: [{ key: 'barbell-squat', name: '杠铃深蹲', rule: 'linear:2.5:3:10', sets: [[0, 1000, 5, 0]] },
      { key: 'barbell-bench-press', name: '杠铃卧推', rule: 'nonsense', sets: [[0, 600, 5, 0]] }] };
  const back = S.decode(S.encode(plan, () => null));
  assert.equal(back.moves[0].rule, 'linear:2.5:3:10');
  assert.equal(back.moves[1].rule, undefined);
  assert.deepEqual(back.cycle.weeks, [{ name: '积累', load: 100, sets: 0, rpe: 7 }, { name: '减载', load: 60, sets: -1 }]);
});
