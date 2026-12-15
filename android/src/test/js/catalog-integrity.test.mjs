import { test } from 'node:test';
import assert from 'node:assert/strict';
import { runInNewContext } from 'node:vm';
import { readFileSync } from 'node:fs';
import { start } from '../../../../vela/src/common/standalone.js';

const window = {};
const source = name => readFileSync(new URL('../../main/assets/'+name+'.js',import.meta.url),'utf8');
runInNewContext(source('catalog'),{window});
const active = new Map(window.EXERCISE_LIST.map(x=>[x.k,x]));

test('active catalog, replacement targets and legacy aliases remain unambiguous',()=>{
  assert.equal(active.size,window.EXERCISE_LIST.length);
  for(const x of active.values()){
    assert.match(x.k,/^[a-z][a-z0-9_-]{0,63}$/);
    assert.ok(x.al?.length,x.k);
    for(const k of x.al){
      assert.ok(active.has(k),x.k+' -> '+k);
      assert.notEqual(x.k,k);
    }
  }
  for(const [alias,k] of Object.entries(window.LEGACY_EXERCISE_KEYS)){
    assert.ok(active.has(k),alias);
    assert.ok(!active.has(alias)||alias===k,alias);
  }
  for(const x of window.RETIRED_EXERCISES)assert.equal(active.has(x.k),false);
});

test('mobile course library and independent watch use current IDs and names',()=>{
  const routes=new Map();
  let draft;
  const tools={
    ctx:{resolve:k=>active.get(k),meta:x=>({log:x.lt||'weight_reps'}),draft:p=>{draft=p;}},
    model:()=>({personal:{},templates:[]}), set:(key,fn)=>routes.set(key,fn),slot(){},close(){},
    show(){},btn(){return '';},note(){return '';}
  };
  runInNewContext(source('planning'),{
    GangjiTools:{register:fn=>fn(tools)},GangjiGyms:{filter:()=>()=>true,current:()=>null}
  });
  const verify=g=>assert.equal(active.get(g.key)?.n,g.name,g.key);
  routes.get('presets')();
  for(let i=0;i<5;i++){
    routes.get('preset')(i);
    assert.equal(draft.moves.length,3);
    draft.moves.forEach(verify);
  }
  start('fixture',Date.now()).moves.forEach(verify);
});
