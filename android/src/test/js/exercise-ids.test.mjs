import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createRequire} from 'node:module';
import {runInNewContext} from 'node:vm';

const require = createRequire(import.meta.url);
const registry = require('../../../../scripts/exercise-ids.json');
const {nextId} = require('../../../../scripts/exercise-ids.cjs');
const current = require('../../../../plugins/laiyingde-training/server/vendor/catalog.json');
const window = {};
for (const file of ['catalog','stats','motion-variants','gym-catalog','gym-index']) {
  runInNewContext(readFileSync(new URL('../../main/assets/'+file+'.js',import.meta.url),'utf8'),{window});
}
const stats = window.LaiyingdeStats;

test('phone, registry, local reader and media use the same standalone IDs',()=>{
  const active = new Map(window.EXERCISE_LIST.map(e=>[e.k,e]));
  assert.deepEqual(Object.keys(current),['exercises']);
  assert.equal(active.size,1072);
  assert.deepEqual([...active.keys()],current.exercises.map(e=>e.k));
  const media = window.LaiyingdeMotionMedia.create(new Set([...active.keys(),'ex_0025']),window.LaiyingdeGymIndex);
  for (const {k,n,al} of current.exercises) {
    assert.match(k,/^lyd_[0-9]{4,}$/);
    assert.equal(active.get(k).n,n);
    assert.deepEqual(Array.from(active.get(k).al || []),al || []);
    assert.equal(registry[k],null);
    assert.equal(media.source(k),'motions/'+k+'.webp');
  }
  assert.equal(media.source('ex_0025'),'');
  assert.equal(nextId({lyd_1072:null,lyd_0001:null}),'lyd_1073');
  assert.equal(nextId({lyd_9999:null}),'lyd_10000');
});

test('the desktop sample only uses exercises in the catalog',()=>{
  const sample=readFileSync(new URL('../../../../desktop/desk.js',import.meta.url),'utf8').match(/const moves=\[([^\]]+)\]/)[1];
  const keys=[...sample.matchAll(/'([^']+)'/g)].map(m=>m[1]);
  assert.ok(keys.length);
  for (const k of keys) assert.ok(window.EXERCISE_LIST.some(e=>e.k===k),k);
});

test('provenance covers every active exercise, without importing a retired directory',()=>{
  const rows=readFileSync(new URL('../../../../docs/exercise-sources.csv',import.meta.url),'utf8')
    .trim().split(/\r?\n/).slice(1);
  const keys=rows.map(row=>row.split(',',1)[0]);
  assert.equal(new Set(keys).size,rows.length);
  assert.deepEqual(keys.sort(),current.exercises.map(e=>e.k).sort());
  assert.equal(window.RETIRED_EXERCISES,undefined);
  assert.equal(window.LEGACY_EXERCISE_KEYS,undefined);
  assert.ok(Object.values(registry).every(value=>value===null));
});

test('old raw identifiers cannot silently merge with another workout',()=>{
  const history=['ex_0025','barbell-bench-press','lyd_0060'].map((key,i)=>({
    session:'s'+i,startedAt:10000+i,kept:[{key,name:'卧推',sets:[[1,100,8,1]]}],moves:[]}));
  assert.equal(stats.exerciseHistory(history,'lyd_0060').points.length,1);
});

test('same-name custom movements keep distinct IDs across a plan share',()=>{
  const share = require('../../main/assets/share.js');
  const original = share.newCustomKey(new Set());
  const id = share.newCustomKey(new Set([original]));
  assert.match(id,/^lyd_c_[0-9a-f]{32}$/);
  const plan={name:'测试',restSeconds:90,moves:[{key:id,name:'外旋',sets:[[0,100,8,0]]}]};
  const decoded=share.decode(share.encode(plan,()=>({k:id,n:'外旋',p:'肩部',e:'其他'})));
  assert.equal(decoded.moves[0].key,id);
  assert.equal(decoded.custom[0].k,id);
  stats.setCustom([{k:id,n:'新外旋',p:'肩部'}]);
  assert.equal(stats.totals([{moves:[{...plan.moves[0],sets:[[1,100,8,1]]}]}]).parts['肩部'],1);
});
