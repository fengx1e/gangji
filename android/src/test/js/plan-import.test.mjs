import {test} from 'node:test';
import assert from 'node:assert/strict';
import parse from '../../main/assets/plan-import.js';
test('suggestions open as unchecked sets, with strict names and metric bounds',()=>{
  const run=m=>parse('GANGJI-JSON '+JSON.stringify({name:'计划',restSeconds:60,moves:[m]})+' END-GANGJI',
    [{n:'卧推',k:'press'},{n:'跑步',k:'run'}],x=>({log:x.k==='run'?'distance_time':'weight_reps'}));
  const m={name:'卧推',sets:2,kg:42.5,reps:9};
  assert.deepEqual(run(m).moves[0].sets[0],[0,425,9,0,'',0]);
  for(const change of [{kg:501},{reps:0},{sets:31},{name:'未知'},{kg:42.56}])assert.throws(()=>run({...m,...change}));
  assert.deepEqual(run({name:'跑步',sets:1,kg:0,seconds:1500,meters:3000}).moves[0].sets[0],[0,0,1500,0,'',3000]);
});
