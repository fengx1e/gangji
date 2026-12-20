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
    show(){},btn(){return '';},note(){return '';},row(){return '';},select(){return '';},esc:s=>s,prefs:()=>({}),save(){},send(){}
  };
  const programs={},coach={};
  runInNewContext(source('programs'),{window:programs});
  runInNewContext(source('coach'),{window:coach});
  runInNewContext(source('planning'),{
    GangjiTools:{register:fn=>fn(tools)},GangjiGyms:{filter:()=>()=>true,current:()=>null},GangjiCoach:coach.GangjiCoach,
    window:{GangjiPrograms:programs.GangjiPrograms,strengthClipboard(){}}
  });
  const verify=g=>assert.equal(active.get(g.key)?.n,g.name,g.key);
  routes.get('presets')();
  for(let i=0;i<5;i++){
    routes.get('preset')(i);
    assert.equal(draft.moves.length,3);
    draft.moves.forEach(verify);
  }
  const C=coach.GangjiCoach,ids=new Set();
  assert.ok(programs.GangjiPrograms.list.length>=25);
  for(const pg of programs.GangjiPrograms.list){
    assert.equal(ids.has(pg.id),false,pg.id);ids.add(pg.id);
    for(const [k,v] of Object.entries(programs.GangjiPrograms.FILTERS))assert.ok(v.includes(pg[k]),pg.id+' '+k);
    for(const [key,rule] of Object.entries(pg.rules||{})){
      assert.notEqual(C.parseRule(rule).kind,'auto',pg.id+' '+key);
      assert.ok(pg.plans.some(d=>d[1].some(m=>m[0]===key)),pg.id+' rule for a move it does not use: '+key);
    }
    pg.plans.forEach((day,i)=>{
      routes.get('programDay')(pg.id+':'+i);
      draft.moves.forEach(verify);
      // Every day fits the phone's limits and takes a sensible time.
      assert.ok(draft.moves.length<=24&&draft.moves.every(g=>g.sets.length<=30),pg.id+' '+i);
      const min=C.estimate(draft)/60;
      assert.ok(min>=15&&min<=95,pg.id+' '+day[0]+' '+Math.round(min)+' 分钟');
      if(day[2]?.circuit)assert.equal(draft.moves.filter(g=>g.circuit).length,day[2].circuit);
    });
  }
  start('fixture',Date.now()).moves.forEach(verify);
});

test('restored exercises keep their own history IDs and their instructions in the picker',()=>{
  const expected = {
    ex_0641: '奥蒂斯起身', ex_0007: '交替高位下拉'
  };
  for(const [key,name] of Object.entries(expected)){
    const row=active.get(key);
    assert.equal(row?.n,name);
    assert.equal(window.LEGACY_EXERCISE_KEYS[key],key);
    assert.ok(row.s.length>=3 && row.tp.length>=2,key);
    assert.ok(row.al.every(k=>active.has(k)),key);
  }
  assert.equal(active.get('ex_0007').sd,'alternating');
  assert.equal(active.has('ex_0233'),false);
  assert.match(active.get('machine-face-pulls').s.join(''),/眉心.*耳旁/);
  assert.equal(active.get('cable-single-arm-rear-delt-row').sd,'single');
});

test('machine chest press and seated dips stay separate and inner chest press remains history-only',()=>{
  assert.equal(active.get('machine-chest-press').n,'器械推胸');
  assert.equal(active.get('machine-dips').n,'坐姿器械臂屈伸');
  assert.equal(window.LEGACY_EXERCISE_KEYS.ex_1451,'machine-dips');
  for(const k of ['ex_0576','ex_0577'])assert.equal(window.LEGACY_EXERCISE_KEYS[k],'machine-chest-press');
  assert.equal(active.has('ex_1301'),false);
  assert.equal(window.LEGACY_EXERCISE_KEYS.ex_1301,undefined);
  assert.equal(window.RETIRED_EXERCISES.find(x=>x.k==='ex_1301').n,'器械内侧胸推');
});

test('motion audit labels match the demonstrated variants without losing old searches',()=>{
  const T={slot(){},set(){}};
  runInNewContext(source('initials'),{window});
  runInNewContext(source('search'),{GangjiInitials:window.GangjiInitials,GangjiTools:{register:f=>f(T)}});
  for (const [key,oldName,name] of [
    ['cable-bench-press','坐姿绳索推胸','平板绳索卧推'],
    ['cable-bench-chest-fly','坐姿绳索飞鸟','平板绳索飞鸟'],
    ['straight-bar-bench-mid-row','凳上俯身杠铃划船','凳端俯身杠铃划船'],
    ['cable-single-arm-high-row-bench-supported','坐姿单臂绳索高位划船','胸托坐姿单臂绳索高位划船'],
    ['gj_0001','绳索单边侧拉','绳索单臂水平侧拉'],
    ['slider-leg-curl','滑盘腿弯举','单腿滑盘腿弯举'],
    ['machine-lat-pullover','器械直臂下拉','坐姿器械上拉']
  ]) {
    assert.equal(active.get(key)?.n,name,key);
    assert.ok(T.search.matches(active.get(key),oldName),oldName);
    assert.equal([...active.values()].filter(x=>x.n===name).length,1);
  }
  assert.equal(active.get('slider-leg-curl').en,'Single-Leg Slider Leg Curl');
  assert.equal(active.get('gj_0001').t,'三角肌后束');
  assert.match(active.get('gj_0001').s.join(''),/水平拉开/);
  const shrug = active.get('barbell-behind-the-back-30-degree-shrug').s.join('');
  assert.match(shrug,/正握（掌心向后）/);
  assert.doesNotMatch(shrug,/反手/);
  assert.equal(active.get('cable-decline-bench-press').n,'坐姿下斜绳索推胸');
});

test('alternate names and initials find the restored rows without conflating movement variants',()=>{
  const T={slot(){},set(){}};
  runInNewContext(source('initials'),{window});
  runInNewContext(source('search'),{GangjiInitials:window.GangjiInitials,GangjiTools:{register:f=>f(T)}});
  for(const [query,key] of [['奥蒂斯卷腹','ex_0641'],['adsqs','ex_0641'],['交替侧下拉','ex_0007'],
      ['坐地反握单侧下拉','floor-seated-underhand-single-arm-pulldown'],
      ['坐地单臂下拉','floor-seated-underhand-single-arm-pulldown'],
      ['zdfwdbgwxl','floor-seated-underhand-single-arm-pulldown'],
      ['下斜俄罗斯转体','decline-russian-twist'],['下斜奥蒂斯起身','decline-otis-up'],
      ['三头绳面拉','machine-face-pulls'],['抱片卷腹','crunches'],['负重卷腹','crunches'],
      ['下斜凳负重卷腹','decline-crunch'],['壶铃俄罗斯转体','bodyweight-russian-twist'],
      ['固定器械坐姿臂屈伸','machine-dips'],['固定器械胸推','machine-chest-press'],
      ['v字深蹲','hammer-strength-v-squat'],['悍马深蹲','hammer-strength-v-squat']]){
    assert.ok(T.search.matches(active.get(key),query),query);
  }
  assert.ok(!T.search.matches(active.get('cable-single-arm-rear-delt-row'),'绳把后束划船'));
  assert.ok(!T.search.matches(active.get('gj_0109'),'抱片卷腹'));
  for(const k of ['single-arm-lat-pulldown','gj_0112','ex_0007']){
    assert.equal(T.search.matches(active.get(k),'坐地反握单侧下拉'),false);
  }
});

test('floor and decline variations preserve the old forms and history keys',()=>{
  const floor=active.get('floor-seated-underhand-single-arm-pulldown');
  assert.equal(floor.sd,'single');
  assert.match(floor.s.join(''),/坐在地面.*支撑手拇指朝下.*反握身前的固定立杆.*发力手侧握绳索把手.*掌心朝向身体中线.*换另一侧/);
  assert.match(active.get('single-arm-lat-pulldown').s.join(''),/膝垫/);
  for(const key of ['decline-otis-up','decline-russian-twist','decline-crunch']){
    const row=active.get(key);
    assert.match(row.s.join(''),/下斜凳.*滚垫/);
    assert.equal(row.p,'核心');
  }
  for(const key of ['ex_0845','ex_0846','ex_2371','dumbbell-russian-twist','gj_0210']){
    assert.equal(window.LEGACY_EXERCISE_KEYS[key],'bodyweight-russian-twist');
  }
  assert.equal(window.LEGACY_EXERCISE_KEYS.ex_0832,'crunches');
  for(const key of ['decline-otis-up','decline-russian-twist','decline-crunch','crunches','bodyweight-russian-twist','ex_0641']){
    const ex=active.get(key);
    assert.deepEqual([ex.lt,ex.ld,ex.w],['bw_reps','added',0],key);
    assert.match(ex.s.join(''),/杠铃片/);
  }
  assert.match(active.get('decline-otis-up').s.join(''),/胸前.*推起.*收回胸前/);
});

test('every exercise, including ones added later, gets same-target replacements first',async()=>{
  const {createRequire}=await import('node:module');
  const S=createRequire(import.meta.url)('../../main/assets/stats.js');
  const list=window.EXERCISE_LIST;
  for(const x of list){
    // Fields the ranking reads: body part, main target and the muscle weights (empty for cardio).
    assert.ok(x.p&&x.t&&x.m,x.k+' needs p, t and m');
    const recs=S.recommendReplacements(x.k,{catalog:list});
    assert.ok(recs.length>=5,x.k+' has '+recs.length+' replacements');
    if(list.some(o=>o!==x&&o.p===x.p&&o.t===x.t))assert.equal(recs[0].ex.t,x.t,x.k);
  }
});
