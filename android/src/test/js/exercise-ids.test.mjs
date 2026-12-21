import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createRequire} from 'node:module';
import {runInNewContext} from 'node:vm';

const require = createRequire(import.meta.url);
const registry = require('../../../../scripts/exercise-ids.json');
const {nextId} = require('../../../../scripts/exercise-ids.cjs');
const current = require('../../../../plugins/gangji-training/server/vendor/catalog.json');
const v1 = require('../../../../plugins/gangji-training/server/vendor/catalog-v1.json');
const format = require('../../../../plugins/gangji-training/server/format.cjs');
const window = {};
for (const file of ['catalog','stats','motion-variants','gym-catalog','gym-index']) {
  runInNewContext(readFileSync(new URL('../../main/assets/'+file+'.js',import.meta.url),'utf8'),{window});
}
const stats = window.GangjiStats;

test('permanent IDs and all previous releases resolve without merging retired movements',()=>{
  const active = new Map(window.EXERCISE_LIST.map(e=>[e.k,e]));
  const retired = new Set(window.RETIRED_EXERCISES.map(e=>e.k));
  const legacy = format.catalogFor({version:2},current,v1);
  assert.equal(legacy.exercises.length,1072);
  assert.equal(new Set(legacy.exercises.map(e=>e.k)).size,1072);
  assert.equal(v1.exercises.length,1324);
  for (const {k} of v1.exercises) {
    assert.notEqual(active.has(stats.canonicalKey(k)),retired.has(k),k);
  }
  for (const {k,n,al} of current.exercises) {
    assert.match(k,/^lyd_[0-9]{4,}$/);
    assert.equal(active.get(k).n,n);
    assert.deepEqual(Array.from(active.get(k).al || []),al || []);
    assert.ok(Object.hasOwn(registry,k));
    if (!registry[k]) continue;
    assert.equal(stats.canonicalKey(registry[k]),k);
    assert.equal(legacy.legacy[k],registry[k]);
    assert.equal(legacy.exercises.find(e=>e.k===registry[k]).n,n);
  }
  assert.equal(nextId({lyd_1072:null,lyd_0001:'old'}),'lyd_1073');
  assert.equal(nextId({lyd_9999:null}),'lyd_10000');
});

test('a mixed backup resolves aliases in kept sets, templates, old notes and equipment settings',()=>{
  const row = key => ({key,name:'卧推',sets:[[1,100,8,1]]});
  const tools = {favorites:['ex_0025','barbell-bench-press','lyd_0060'],rack_default:{machines:{ex_0025:42}}};
  const frame={history:['ex_0025','barbell-bench-press','lyd_0060'].map((k,i)=>({
    session:'s'+i,startedAt:10000+i,kept:[row(k)],moves:[]})),
    templates:[{moves:[{...row('gj_0211'),alternate:'ex_0025'}]}],personal:{tools,notes:{ex_0025:'旧备注'}}};
  stats.normalizeFrame(frame);
  stats.normalizeFrame(frame);
  assert.equal(frame.templates[0].moves[0].key,'lyd_1032');
  assert.equal(frame.templates[0].moves[0].alternate,'lyd_0060');
  assert.equal(stats.exerciseHistory(frame.history,'barbell-bench-press').points.length,3);
  assert.equal(stats.storedKey(frame.personal.notes,'lyd_0060'),'ex_0025');
  assert.deepEqual([...tools.favorites],['lyd_0060']);
  assert.equal(tools.rack_default.machines.lyd_0060,42);
});

test('R4 and newly named media can coexist, with new files taking priority',()=>{
  const media=window.GangjiMotionVariants;
  const names=Object.values(current.previous);
  const old=media.create(new Set(names),window.GangjiGymIndex);
  for (const [id,file] of Object.entries(current.previous))
    assert.equal(old.source(id),'motions/'+file+'.webp');
  const mixed=media.create(new Set([...names,'lyd_0060']),window.GangjiGymIndex);
  assert.equal(mixed.source('lyd_0060'),'motions/lyd_0060.webp');
});

test('same-name custom movements keep distinct IDs across a plan share',()=>{
  const share = require('../../main/assets/share.js');
  const original = share.customKey('外旋');
  const id = share.newCustomKey(new Set([original]));
  assert.match(id,/^cx_[0-9a-f]{32}$/);
  const plan={name:'测试',restSeconds:90,moves:[{key:id,name:'外旋',sets:[[0,100,8,0]]}]};
  const decoded=share.decode(share.encode(plan,()=>({k:id,n:'外旋',p:'肩部',e:'其他'})));
  assert.equal(decoded.moves[0].key,id);
  assert.equal(decoded.custom[0].k,id);
  stats.setCustom([{k:id,n:'新外旋',p:'肩部'}]);
  assert.equal(stats.totals([{moves:[{...plan.moves[0],sets:[[1,100,8,1]]}]}]).parts['肩部'],1);
});
