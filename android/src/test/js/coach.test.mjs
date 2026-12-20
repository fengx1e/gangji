import {test} from 'node:test';
import assert from 'node:assert/strict';
import coach from '../../main/assets/coach.js';

const bar = {step:2.5, bar:20};
const stock = [[20,1],[5,1]];
test('loads lists what the plates make and refuses big jumps',()=>{
  const l=coach.loads(bar,stock);
  assert.deepEqual(l.list,[20,30,60,70]);
  assert.equal(l.up(60),70);
  assert.equal(l.tooFar(60,70),true);
  assert.equal(l.floor(65),60);
  const free=coach.loads({step:2.5,bar:20},[[20,2],[10,1],[5,1],[2.5,1],[1.25,1]]);
  assert.equal(free.up(60),62.5);
  assert.equal(free.tooFar(60,62.5),false);
  const pin=coach.loads({step:5,pin:[10,15,25]});
  assert.equal(pin.up(15),25);assert.equal(pin.down(15),10);assert.equal(pin.up(25),null);
  const db=coach.loads({step:2});
  assert.equal(db.up(10),12);assert.equal(db.floor(11.3),10);
});

const move=(kg,reps,range)=>({key:'bench',sets:[1,2,3].map(()=>[0,kg*10,reps,0,'',0,'',range||undefined].filter((v,i)=>i<7||v))});
const sess=(kg,reps,rpe,feel='')=>({feel,sets:[1,2,3].map(()=>({weight:kg,reps,rpe}))});
test('progress: plates decide between adding weight and adding reps, RPE optional',()=>{
  const small=coach.loads(bar,stock),full=coach.loads(bar,[[20,2],[10,1],[5,1],[2.5,1],[1.25,1]]);
  let r=coach.progress(move(60,10),[sess(60,10,8),sess(60,10,8)],small);
  assert.equal(r.kind,'reps');assert.deepEqual(r.reps,[12,12,12]);assert.match(r.reason,/70 kg/);
  r=coach.progress(move(60,10),[sess(60,10,0),sess(60,10,0)],full);
  assert.equal(r.kind,'up');assert.deepEqual(r.weights,[62.5,62.5,62.5]);
  r=coach.progress(move(60,10),[sess(60,10,9),sess(60,10,8)],full);
  assert.equal(r.kind,'hold');
  r=coach.progress(move(60,10),[sess(60,10,7,'疲惫'),sess(60,10,7)],full);
  assert.equal(r.kind,'hold');assert.match(r.reason,/疲惫/);
  r=coach.progress(move(60,10),[sess(60,7,9.5),sess(60,6,10)],full);
  assert.equal(r.kind,'down');assert.deepEqual(r.weights,[57.5,57.5,57.5]);
  r=coach.progress(move(60,10),[sess(60,9,8),sess(60,9,8),sess(60,9,8)],full);
  assert.equal(r.kind,'deload');assert.deepEqual(r.weights,[52.5,52.5,52.5]);
  r=coach.progress(move(60,8,{min:8,max:12,effort:0}),[sess(60,9,0,'疲惫'),sess(60,9,0,'疲惫')],full);
  assert.equal(r.kind,'sets');
  r=coach.progress(move(60,8,{min:8,max:12,effort:0}),[sess(60,10,0),sess(60,9,0)],full);
  assert.equal(r.kind,'hold');assert.match(r.reason,/区间/);
  assert.equal(coach.progress(move(60,10),[sess(60,10,0)],full).kind,'hold');
});

test('nextSet suggests within the set and respects reachable loads',()=>{
  const full=coach.loads(bar,[[20,2],[10,1],[5,1],[2.5,1],[1.25,1]]);
  const next=[0,600,8,0];
  assert.deepEqual(coach.nextSet({weight:60,reps:8,rpe:7},next,full),{weight:62.5,text:'RPE 7 还有余力'});
  assert.equal(coach.nextSet({weight:60,reps:10,rpe:0},next,full).weight,62.5);
  assert.equal(coach.nextSet({weight:60,reps:9,rpe:0},next,full),null);
  assert.equal(coach.nextSet({weight:60,reps:5,rpe:0},next,full).weight,57.5);
  assert.equal(coach.nextSet({weight:60,reps:8,rpe:7},next,coach.loads(bar,stock)),null);
  assert.equal(coach.nextSet({weight:60,reps:8,rpe:7},[0,650,8,0],full),null);
});

test('fit and adapt keep the plan shape when equipment is missing',()=>{
  const plan={name:'哑铃推拉',restSeconds:90,moves:[
    {key:'barbell-bench-press',name:'杠铃卧推',sets:[[0,600,8,0,'warmup'],[0,800,8,0,'',0,'',{min:6,max:8,effort:0}]]},
    {key:'row',name:'划船',sets:[[0,200,10,0]]},
    {key:'own',name:'自定义',sets:[[0,0,10,0]]}]};
  const lacking=k=>k==='barbell-bench-press'?['杠铃','卧推架']:k==='own'?null:[];
  const issues=coach.fit(plan,lacking,()=>[{k:'db-press',n:'哑铃卧推',r:10}]);
  assert.equal(issues.length,1);assert.equal(issues[0].i,0);assert.deepEqual(issues[0].lacking,['杠铃','卧推架']);
  const meta=()=>({log:'weight_reps',sides:'both',load:'per_hand'});
  const out=coach.adapt(plan,{0:issues[0].options[0]},meta,k=>k==='db-press'?{weight:22.5}:null);
  assert.equal(out.moves[0].key,'db-press');assert.equal(out.moves[0].load,'per_hand');
  assert.deepEqual(out.moves[0].sets.map(s=>s[1]),[225,225]);
  assert.equal(out.moves[0].sets[0][4],'warmup');assert.deepEqual(out.moves[0].sets[1][7],{min:6,max:8,effort:0});
  assert.equal(coach.adapt(plan,{0:'drop'},meta,()=>null).moves.length,2);
  assert.equal(plan.moves[0].key,'barbell-bench-press');
});

test('trim keeps chosen moves and cuts accessories first',()=>{
  const g=(name,n)=>({key:name,name,sets:Array.from({length:n},()=>[0,500,10,0])});
  const plan={name:'p',restSeconds:120,moves:[g('深蹲',5),g('卧推',4),g('弯举',4),g('卷腹',3)]};
  const full=coach.estimate(plan);
  assert.equal(full,16*30+15*120+3*60);
  const r=coach.trim(plan,30,new Set([0]));
  assert.ok(r.seconds<=1800);
  assert.equal(r.plan.moves[0].sets.length,5);
  assert.ok(r.removed.some(x=>x.name==='卷腹'));
  assert.equal(plan.moves[3].sets.length,3);
  const tiny=coach.trim(plan,5,new Set([0,1,2,3]));
  assert.ok(tiny.plan.moves.every(m=>m.sets.length>=2));
});

test('cycle weeks scale loads, change sets and resolve % of 1RM',()=>{
  const cycle={since:Date.UTC(2026,0,1),weeks:[{name:'积累',load:100,sets:0},{name:'强化',load:105,sets:-1},{name:'减载',load:60,sets:-1}]};
  assert.equal(coach.cycleWeek(cycle,Date.UTC(2026,0,1)+8*86400000).index,1);
  assert.equal(coach.cycleWeek(cycle,Date.UTC(2026,0,1)+21*86400000).round,2);
  assert.equal(coach.cycleWeek(null,0),null);
  const plan={moves:[{key:'squat',sets:[[0,400,5,0,'warmup'],[0,1000,5,0],[0,1000,5,0],[0,0,5,0,'',0,'',{min:5,max:5,effort:0,pct:80}]]}]};
  const floor=kg=>Math.floor(kg/2.5)*2.5;
  const week=coach.applyCycle(plan,cycle.weeks[2],()=>125,floor);
  assert.deepEqual(week.moves[0].sets.map(s=>s[1]),[400,600,600]);
  const pct=coach.applyCycle(plan,null,()=>125,floor);
  assert.equal(pct.moves[0].sets[3][1],1000);
  assert.equal(coach.applyCycle(plan,null,()=>0,floor).moves[0].sets[3][1],0);
  assert.equal(coach.feelOf({notes:{_session:'【感受 · 吃力】 腿软'}}),'吃力');
});

test('strength level: bodyweight multiples, reps for pull-ups, missing bodyweight and the next band',()=>{
  const now=Date.UTC(2026,11,1),day=86400000;
  const stats={canonicalKey:k=>k,e1rm:(w,r)=>r===1?w:Math.round(w*(1+r/30)*10)/10,
    working:w=>w.sets};
  const history=[
    {startedAt:now-10*day,sets:[{key:'barbell-bench-press',weight:80,reps:1,log:'weight_reps'},{key:'pull-ups',weight:0,reps:12,log:'bw_reps'}]},
    {startedAt:now-400*day,sets:[{key:'barbell-squat',weight:200,reps:1,log:'weight_reps'}]}];
  const rows=coach.strength(history,stats,80,'male',now,180);
  assert.deepEqual(rows.map(r=>r.id),['bench','pullup']);
  const bench=rows[0];
  assert.equal(bench.ratio,1);assert.equal(bench.level,3);assert.equal(bench.next.name,'进阶');
  assert.equal(bench.next.at,120);assert.equal(bench.need,40);
  assert.equal(rows[1].level,3);assert.equal(rows[1].need,6);
  assert.equal(coach.strength(history,stats,0,'male',now,180)[0].level,null);
  assert.equal(coach.strength(history,stats,80,'female',now,180)[0].level,4);
  assert.equal(coach.standing(3.5,[1,1.5,2,2.5,3]).pos,1);
  assert.equal(coach.standing(0.5,[1,1.5,2,2.5,3]).pos,0);
  assert.equal(coach.standing(1.25,[1,1.5,2,2.5,3]).pos,0.1);
});

test('a move rule replaces the automatic judgement',()=>{
  const load=coach.loads({step:2.5},null);
  const row=(kg,n,t)=>[0,kg*10,n,0,'',0,'',t||{min:n,max:n,effort:0}];
  const g=rule=>({key:'squat',rule,sets:[row(100,5),row(100,5),row(100,5)]});
  const sess=(...reps)=>({sets:reps.map(r=>({weight:100,reps:r,rpe:0})),feel:''});
  assert.deepEqual(coach.parseRule('linear:2.5:3:10'),{kind:'linear',step:2.5,fails:3,drop:10});
  assert.equal(coach.parseRule('linear:99:3:10').kind,'auto');
  assert.equal(coach.formatRule(coach.parseRule('double:5:2:15')),'double:5:2:15');
  assert.equal(coach.ruleLabel('linear:2.5:3:10'),'做满 +2.5 kg');
  // Linear: one good session is enough, unlike the automatic rule which waits for two.
  assert.equal(coach.progress(g(''),[sess(5,5,5)],load).kind,'hold');
  const up=coach.progress(g('linear:2.5:3:10'),[sess(5,5,5)],load);
  assert.equal(up.kind,'up');assert.deepEqual(up.weights,[102.5,102.5,102.5]);
  assert.deepEqual(coach.progress(g('linear:5:3:10'),[sess(5,5,5)],load).weights,[105,105,105]);
  // Misses hold until the set number in a row, then drop by the percentage.
  assert.equal(coach.progress(g('linear:2.5:3:10'),[sess(5,4,3),sess(5,5,4)],load).kind,'hold');
  const down=coach.progress(g('linear:2.5:3:10'),[sess(5,4,3),sess(5,5,4),sess(4,4,4)],load);
  assert.equal(down.kind,'deload');assert.deepEqual(down.weights,[90,90,90]);
  assert.equal(coach.progress(g('linear:2.5:2:20'),[sess(5,4,3),sess(5,5,4)],load).weights[0],80);
  assert.equal(coach.progress(g('hold'),[sess(5,5,5),sess(5,5,5)],load).kind,'hold');
  // Double progression: reps climb inside the range, the weight goes up only at the top and reps start over.
  const range={min:8,max:12,effort:0};
  const d={key:'press',rule:'double:2:3:10',sets:[row(20,8,range),row(20,8,range)]};
  const rs=(...reps)=>({sets:reps.map(r=>({weight:20,reps:r})),feel:''});
  assert.equal(coach.progress(d,[rs(11,12)],load).kind,'hold');
  const top=coach.progress(d,[rs(12,12)],load);
  assert.equal(top.kind,'up');assert.equal(top.reset,true);assert.deepEqual(top.weights,[22.5,22.5]);
  // A gym that cannot load more holds with the reason.
  const pins=coach.loads({pin:[20,25]},null);
  assert.match(coach.progress({...d,sets:[row(25,8,range)]},[{sets:[{weight:25,reps:12}]}],pins).reason,/配不出/);
});

test('cycle weeks can set the target RPE of working sets',()=>{
  const plan={moves:[{key:'squat',sets:[[0,400,5,0,'warmup'],[0,1000,5,0],[0,1000,8,0,'',0,'',{min:6,max:8,effort:0}]]}]};
  const week=coach.applyCycle(plan,{name:'冲击',load:100,sets:1,rpe:9},()=>0,kg=>kg);
  assert.equal(week.moves[0].sets[0][7],undefined);
  assert.deepEqual(week.moves[0].sets.slice(1).map(s=>s[7]),[{min:5,max:5,effort:9},{min:6,max:8,effort:9},{min:6,max:8,effort:9}]);
  assert.equal(coach.applyCycle(plan,{name:'a',load:100,sets:0},()=>0,kg=>kg).moves[0].sets[1][7],undefined);
});
