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
test('weight columns with units are read, pounds converted, blanks counted instead of silently zero',()=>{
 const row=h=>csv.parse('Date,Workout Name,Duration,Exercise Name,'+h+',Reps\n2026-12-15 06:00:00,t,30m,卧推,60,10');
 for(const h of ['Weight','weight_kg','Weight (kg)','重量（kg）','重量(kg)','重量','WEIGHT [KG]'])
   assert.equal(csv.convert(row(h),resolve)[0].moves[0].sets[0][1],600,h);
 for(const h of ['Weight (lbs)','weight_lbs','重量（磅）']){
   const w=csv.convert(row(h),resolve)[0];
   assert.equal(w.moves[0].sets[0][1],272,h);
   assert.equal(w.marks[1].lb,600,h);
 }
 const rows=csv.parse('Date,Workout Name,Duration,Exercise Name,Weight,Weight Unit,Reps,Notes\n'+
   '2026-12-15 06:00:00,t,30m,a,100,lbs,10,x\n2026-12-15 06:00:00,t,30m,a,,kg,8,x');
 const out=csv.convert(rows,resolve);
 assert.equal(out[0].moves[0].sets[0][1],454);
 assert.equal(out[0].moves[0].sets[1][1],0);
 assert.equal(out.blank,1);
 const cols=csv.columns(rows);
 assert.equal(cols.weight,true);
 assert.deepEqual(cols.ignored,['Notes']);
 assert.equal(csv.columns(csv.parse('Date,Workout Name,Duration,Exercise Name,Reps\n2026-12-15 06:00:00,t,30m,a,10')).weight,false);
});
test('own export round-trips through the new header reader',()=>{
 const w={session:'s1',startedAt:100000,endedAt:160000,name:'A',marks:{2:{lb:1350}},moves:[{key:'test',name:'测试',sets:[[1,600,10,1],[2,612,8,1]]}]};
 const back=csv.convert(csv.parse(csv.write([w])),resolve)[0];
 assert.deepEqual(back.moves[0].sets.map(s=>s[1]),[600,612]);
 assert.equal(back.marks[2].lb,1350);
});
