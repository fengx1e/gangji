import {test} from 'node:test';
import assert from 'node:assert/strict';
import parse from '../../main/assets/plan-import.js';
test('suggestions open as unchecked sets, with strict names and metric bounds',()=>{
  const run=m=>parse('LAIYINGDE-JSON '+JSON.stringify({name:'计划',restSeconds:60,moves:[m]})+' END-LAIYINGDE',
    [{n:'卧推',k:'press'},{n:'跑步',k:'run'}],x=>({log:x.k==='run'?'distance_time':'weight_reps'}));
  const m={name:'卧推',sets:2,kg:42.5,reps:9};
  assert.deepEqual(run(m).moves[0].sets[0],[0,425,9,0,'',0]);
  for(const change of [{kg:501},{reps:0},{sets:31},{name:'未知'},{kg:42.56}])assert.throws(()=>run({...m,...change}));
  assert.deepEqual(run({name:'跑步',sets:1,kg:0,seconds:1500,meters:3000}).moves[0].sets[0],[0,0,1500,0,'',3000]);
});
test('a week of plans comes in one block or several, with per-plan errors',()=>{
  const cat=[{n:'卧推',k:'press'},{n:'深蹲',k:'squat'}],meta=()=>({log:'weight_reps'});
  const day=(name,move)=>({name,restSeconds:90,moves:[{name:move,sets:3,kg:0,reps:8}]});
  const week='LAIYINGDE-JSON '+JSON.stringify({plans:[day('周一 · 推','卧推'),day('周三 · 腿','深蹲')]})+' END-LAIYINGDE';
  const all=parse.all(week,cat,meta);
  assert.deepEqual(all.map(p=>p.name),['周一 · 推','周三 · 腿']);
  assert.equal(parse(week,cat,meta).name,'周一 · 推');
  const two='LAIYINGDE-JSON '+JSON.stringify(day('A','卧推'))+' END-LAIYINGDE\n文字\nLAIYINGDE-JSON '+JSON.stringify(day('B','深蹲'))+' END-LAIYINGDE';
  assert.equal(parse.all(two,cat,meta).length,2);
  assert.throws(()=>parse.all('LAIYINGDE-JSON '+JSON.stringify({plans:[day('A','卧推'),day('B','硬拉')]})+' END-LAIYINGDE',cat,meta),/第 2 个计划/);
  assert.throws(()=>parse.all('LAIYINGDE-JSON {bad END-LAIYINGDE',cat,meta),/JSON/);
});
