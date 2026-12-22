import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';
import { createRequire } from 'node:module';

const require = createRequire(import.meta.url);
const assets = new URL('../../main/assets/', import.meta.url);
const box = { window: {} };
vm.runInNewContext(fs.readFileSync(new URL('i18n-en.js', assets), 'utf8'), box);
const catalog = { window: {} };
vm.runInNewContext(fs.readFileSync(new URL('catalog.js', assets), 'utf8'), catalog);
const { create } = require('../../main/assets/i18n.js');
const names = Object.fromEntries(catalog.window.EXERCISE_LIST.filter(x => x.en).map(x => [x.n, x.en]));
const { t } = create(box.window.LAIYINGDE_EN, names);

test('machine demos and equipment cues distinguish the two resistance types', () => {
  const guide = { window: {} };
  vm.runInNewContext(fs.readFileSync(new URL('gear-guide.js', assets), 'utf8'), guide);
  assert.match(t(guide.window.LaiyingdeGearGuide.twist), /only selectorized/i);
  assert.equal(t('切换演示机型'), 'Switch demo machine type');
  assert.match(t('该演示暂不可用，已显示挂片式演示'), /Plate-loaded/);
  assert.match(t('该演示暂不可用，已显示插片式演示'), /Selectorized/);
  assert.doesNotMatch(t('演示暂不可用，可查看下方动作要领'), /[㐀-鿿]/);
});

test('whole strings with numbers', () => {
  assert.equal(t('5 个动作 · 18 组 · 开练 ›'), '5 exercises · 18 sets · Start ›');
  assert.equal(t('休息 90 秒'), 'Rest 90 s');
  assert.equal(t('  保存  '), '  Save  ');
});

test('wildcards take names and translate Chinese inside them', () => {
  assert.equal(t('今天练「腿日」'), 'Today: "腿日"');
  assert.equal(t('已经 4 天没练了，下一练「推」'), '4 days without training; next: "Push"');
});

test('pieces around separators, and exercise names from the table', () => {
  assert.equal(t('杠铃卧推 · 第 2 组'), 'Barbell bench press · Set 2');
  assert.equal(t('上斜俯卧撑'), 'Incline Push Up');
  assert.equal(t('胸部：杠铃卧推'), 'Chest: Barbell bench press');
});

test('user text stays as it is', () => {
  assert.equal(t('我的周三计划'), '我的周三计划');
  assert.equal(t('Plan A'), 'Plan A');
});

test('every value fills the same number of # as its key has, or names them', () => {
  const bad = [];
  for (const [k, v] of Object.entries(box.window.LAIYINGDE_EN)) {
    const kn = (k.match(/#/g) || []).length;
    const vn = (v.replace(/#\d/g, '@').match(/#/g) || []).length + (v.match(/#\d/g) || []).length;
    if (vn > kn) bad.push(k);
  }
  assert.deepEqual(bad, []);
});
