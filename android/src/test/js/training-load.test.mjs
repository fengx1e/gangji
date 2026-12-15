import assert from 'node:assert/strict';
import test from 'node:test';
import model from '../../main/assets/training-load.js';
import stats from '../../main/assets/stats.js';

const hour=3600000;
const now=+new Date(2026,11,16,15);
const keys=['chest','triceps','biceps'];
const resolve=k=>({k,m:{chest:1,triceps:.5},rc:k==='stretch',p:k==='run'?'有氧':'胸部'});
function workout(hours=0,key='press'){
  const endedAt=now-hours*hour;
  return {startedAt:endedAt-hour,endedAt,pausedMs:10*60000,
    moves:[{key,name:key,sides:'single',sets:[[1,250,8,1],[2,250,8,1],[3,0,8,1],[4,0,8,0]]}],
    marks:{1:{side:'L',rpe:9},2:{side:'R',rpe:9},3:{t:'warmup'}}};
}
const load=rows=>model.aggregate(rows,stats,resolve,keys,now);
test('weekly totals exclude pauses, pair unilateral rows and distinguish no data',()=>{
  const d=load([workout()]);
  assert.deepEqual(d.totals,{sessions:1,sets:2,minutes:50});
  assert.equal(d.muscles.chest.direct,1);
  assert.equal(d.muscles.chest.load,1.2);
  assert.equal(d.muscles.triceps.direct,0);
  assert.equal(d.muscles.triceps.sets,.5);
  assert.equal(model.level(d.muscles.chest),'mid');
  assert.equal(model.level(d.muscles.biceps),'unknown');
});
test('decay, RPE and historical windows do not change weekly set credits',()=>{
  const d=load([workout(36),workout(169),workout(350),workout(0,'stretch'),workout(0,'run'),workout(-1)]);
  assert.equal(d.muscles.chest.sets,1);
  assert.equal(d.muscles.chest.current,1);
  assert.equal(d.muscles.chest.previous,1);
  assert.equal(d.muscles.chest.latest,now-36*hour);
  assert.equal(load([workout(36)]).muscles.chest.load,.6);
  assert.equal(model.level(d.muscles.chest),'low');
  const easy=workout();
  easy.marks[1].rpe=easy.marks[2].rpe=6;
  assert.equal(load([easy]).muscles.chest.load,.8);
  assert.equal(model.level(load(Array(4).fill(workout())).muscles.chest),'high');
});
test('recommendations filter unavailable and uncredited exercises and order main before helper',()=>{
  const list=['press','bench','run','stretch','blocked','helper','custom'].map(resolve);
  list[5].m.chest=.5;
  list[6].m.chest=0;
  const result=model.related(list,'chest',x=>x.k!=='blocked',new Map([['press',now]]),new Set(['helper','bench']));
  assert.deepEqual(result.map(r=>r.x.k),['bench','press','helper']);
  assert.ok(!result[2].main);
  const fresh=model.related(list,'chest',()=>true,new Map(),new Set(),new Set(['bench','helper']));
  assert.deepEqual(fresh.map(r=>r.x.k),['bench','press','blocked','helper']);
  assert.deepEqual(model.related(list,'chest',()=>false,new Map(),new Set()),[]);
});
