import test from 'node:test';
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import { readFileSync } from 'node:fs';
import { runInNewContext } from 'node:vm';

const require = createRequire(import.meta.url);
// legacy.js loads before share.js, as in phone.html.
const L = require('../../main/assets/legacy.js');
const S = require('../../main/assets/share.js');
const { default: parse } = await import('../../main/assets/plan-import.js');

const plan = { name: '推日', restSeconds: 90, moves: [{ key: 'lyd_0060', name: '杠铃卧推', sets: [[1, 600, 8, 0]] }] };
const old = text => text.replace(/LAIYINGDE-(PLAN|PACK)/, L.codePrefix + '-$1');

test('plan and folder codes copied by versions before the rename still import, and new codes use the new name', () => {
  const code = S.encode(plan);
  assert.match(code, /LAIYINGDE-PLAN-1:/);
  assert.deepEqual(S.decode(old(code)), S.decode(code));
  assert.ok(S.has(old(code)));
  const pack = S.encodePack('一周', [plan]);
  assert.ok(S.hasPack(old(pack)));
  assert.deepEqual(S.decodePack(old(pack)), S.decodePack(pack));
});

test('AI replies to prompts from versions before the rename still open', () => {
  const body = JSON.stringify({ name: '计划', restSeconds: 60, moves: [{ name: '卧推', sets: 3, kg: 20, reps: 8 }] });
  const catalog = [{ n: '卧推', k: 'press' }], meta = () => ({ log: 'weight_reps' });
  const fresh = parse('LAIYINGDE-JSON ' + body + ' END-LAIYINGDE', catalog, meta);
  assert.deepEqual(parse(L.replyStart + ' ' + body + ' ' + L.replyEnd, catalog, meta), fresh);
});

test('settings saved under the old keys move once, and a value under the new key wins', () => {
  const saved = new Map([['gangji-lang', 'en'], ['gangji.theme', 'dark'], ['laiyingde.theme', 'light'], ['gangji-fold', '{"a":1}']]);
  const localStorage = { getItem: k => saved.has(k) ? saved.get(k) : null, setItem: (k, v) => saved.set(k, String(v)), removeItem: k => saved.delete(k) };
  const window = { localStorage };
  runInNewContext(readFileSync(new URL('../../main/assets/legacy.js', import.meta.url), 'utf8'), { window });
  assert.deepEqual(Object.fromEntries(saved), { 'laiyingde-lang': 'en', 'laiyingde.theme': 'light', 'laiyingde-fold': '{"a":1}' });
  assert.equal(window.LaiyingdeLegacy.backupFormat, L.backupFormat);
});
