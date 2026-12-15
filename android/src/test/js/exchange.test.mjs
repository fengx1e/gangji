import {test} from 'node:test';
import assert from 'node:assert/strict';
import csv from '../../main/assets/exchange.js';
const resolve=()=>({k:'test',n:'测试'});
test('CSV escapes formulas and quotes, retains timing, side, distance and duplicate identity',()=>{
 const w={session:'x',startedAt:100000,endedAt:120000,name:'=SUM(1,2)',marks:{1:{side:'L',d:1000,rpe:8}},moves:[
  {key:'test',name:'测"试',log:'distance_time',sides:'single',sets:[[1,0,60,1]]}]};
 const text=csv.write([w]);
 assert.match(text,/'=SUM/);
 const rows=csv.parse(text);
 assert.equal(rows[0].exercise,'测"试');
 const a=csv.convert(rows,resolve)[0];
 assert.equal(a.session,csv.convert(rows,resolve)[0].session);
 assert.equal(a.moves[0].sets[0][2],60);
 assert.deepEqual(a.marks[1],{d:1000,side:'L',rpe:8});
});
test('Strong and Hevy sample columns and duration parsing',()=>{
 const strong='Date;Workout Name;Duration;Exercise Name;Weight;Reps\n2025-01-02 10:00:00;Day;1h 10m;Press;20;10';
 const hevy='title,start_time,end_time,exercise_title,weight_kg,reps\nDay,"2 Jan 2025, 10:00","2 Jan 2025, 11:10",Press,20,10';
 for(const text of [strong,hevy]){
   const w=csv.convert(csv.parse(text),resolve)[0];
   assert.equal(w.endedAt-w.startedAt,4200000);
   assert.deepEqual(w.moves[0].sets[0],[1,200,10,1]);
 }
});
