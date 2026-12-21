import { test } from 'node:test';
import assert from 'node:assert/strict';
import core from '../core/build/web/core.js';
import createPhone from '../web/host.js';
import { eventFor, current, readState, preview } from '../../vela/src/common/protocol.js';

function phone(demo = true) {
  let data = '', time = 1800000000000, frame, wire, host;
  const events = [];
  const disk = { syncNotice: (...args) => events.push(args), read: () => data, commit: value => { data = value; return true; } };
  const boot = () => {
    host = createPhone(core, disk, () => time, (model, state) => { frame = model; wire = state; }, demo);
    host.ready();
  };
  boot();
  return {
    boot, disk, events, get frame() { return frame; }, get wire() { return wire; },
    tick(ms) { time += ms; },
    send(action, params) { host.apply({ session: frame.workout.session, action, ...params }); },
    event(op, value) { return eventFor(wire, 'preview', 1, op, value, time); },
    start(template = frame.templates[0]) { this.send('start', { template }); }
  };
}

test('local notification follows committed progress, rest, restart, finish and discard', () => {
  const p = phone(false);
  assert.deepEqual(p.events, [[-1,0,0,false]]);
  p.start();
  assert.deepEqual(p.events.at(-1),[0,20,0,true]);
  p.send('edit',{op:'weight',id:1,expected:450,value:525});
  assert.equal(p.events.length,2);
  p.send('edit',{op:'done',id:1,expected:0,value:1});
  const {restUntil,restToken:token} = p.frame.workout;
  assert.deepEqual(p.events.at(-1),[1,20,restUntil,false]);
  p.send('edit',{op:'rest',id:0,expected:0,value:10,token});
  p.boot();
  assert.deepEqual(p.events.at(-1),[1,20,restUntil+10000,false]);
  p.send('edit',{op:'rest',id:0,expected:0,value:0,token});
  assert.deepEqual(p.events.at(-1),[1,20,0,false]);
  const commit = p.disk.commit;
  p.disk.commit = () => false;
  assert.throws(() => p.send('finish'));
  assert.deepEqual(p.events.at(-1),[1,20,0,false]);
  p.disk.commit = commit;
  p.send('finish');
  assert.deepEqual(p.events.at(-1),[-1,0,0,false]);
  p.start();
  p.send('discard');
  assert.deepEqual(p.events.at(-1),[-1,0,0,false]);
  p.disk.syncNotice = () => { throw Error('no permission'); };
  p.start();
  assert.ok(p.frame.workout.session);
  assert.equal(p.frame.logs[0].includes('通知接口不可用'),true);
});

test('phone imports a plan and new custom exercises together, never replacing existing data', () => {
  const p = phone(false);
  const own = { k:'lyd_c_12345678123456781234567812345678', n:'自定义推举', p:'肩部', e:'哑铃' };
  const template = { id:1, name:'推举', restSeconds:30, moves:[{key:own.k,name:own.n,sets:[[0,120,10,0]]}] };
  const original = p.frame.templates[0];
  p.send('importPlan',{template,custom:[own]});
  p.boot();
  assert.deepEqual(p.frame.personal.customExercises,[own]);
  assert.deepEqual(p.frame.templates[0],original);
  assert.equal(p.frame.templates[3].id,4);
  p.send('importPlan',{template,custom:[{...own,n:'重复动作'}]});
  assert.deepEqual(p.frame.personal.customExercises,[own]);
  assert.throws(() => p.send('importPlan',{template:{...template,moves:[]},custom:[{...own,k:'lyd_c_12345679123456791234567912345679'}]}));
  p.boot();
  assert.equal(p.frame.templates.length,5);
  assert.deepEqual(p.frame.personal.customExercises,[own]);
});

test('original plans, restart during rest, skip, archive, delete and re-open', () => {
  const p = phone();
  assert.equal(p.frame.templates.length, 3);
  p.start();
  assert.equal(p.frame.workout.moves[0].key, 'lyd_0060');
  p.send('edit', { op:'done', id:1, expected:0, value:1 });
  const {session, restToken:token, restUntil:until} = p.frame.workout;
  assert.equal(until, 1800000090000);
  p.tick(25000);
  p.boot();
  assert.equal(p.frame.workout.session, session);
  p.send('edit', {op:'rest', id:0, expected:0, token, value:10});
  assert.equal(p.frame.workout.restUntil, until+10000);
  p.send('edit', {op:'rest', id:0, expected:0, token, value:0});
  assert.equal(p.frame.workout.restUntil, 0);
  p.send('finish', {update:true});
  assert.throws(() => p.send('finish'));
  p.boot();
  assert.equal(p.frame.history.length, 1);
  assert.equal(p.frame.templates[0].moves[0].sets[0][3], 0);
  p.send('deleteHistory', {session});
  p.boot();
  assert.equal(p.frame.history.length, 0);
  assert.ok(!p.disk.read().includes(session));
});

test('real Vela events and Android wire format agree, stale events rejected', () => {
  const p = phone();
  p.start();
  const event = p.event('weight', 475);
  p.send('previewEvent', {event});
  const parsed = readState({type:'state', v:2, at:1800000000000, state:p.wire});
  assert.equal(current(parsed.state).row[1], 475);
  p.send('previewEvent', {event:p.event('done',1)});
  assert.equal(p.frame.workout.selected, 2);
  p.send('previewEvent', {event:p.event('rest',0)});
  p.send('discard');
  p.start();
  assert.throws(() => p.send('previewEvent',{event}));
  assert.equal(p.frame.history.length, 0);
  const actual = phone(false);
  actual.start();
  assert.throws(() => actual.send('previewEvent',{event:actual.event('done',1)}));
});

test('gym profiles survive reload and invalid edits leave saved equipment intact', () => {
  const p = phone(false);
  const gyms = {active:'home', items:[{id:'home',name:'家里',equipment:['db','incline']}]};
  p.send('saveGyms',{gyms});
  p.boot();
  assert.deepEqual(p.frame.personal.gyms,gyms);
  assert.throws(() => p.send('saveGyms',{gyms:{...gyms,active:'missing'}}));
  p.boot();
  assert.deepEqual(p.frame.personal.gyms,gyms);
  p.send('saveGyms',{gyms:{active:'',items:[]}});
  p.boot();
  assert.deepEqual(p.frame.personal.gyms,{active:'',items:[]});
});

test('time, distance, set metadata and notes survive a reload, wire stays four columns', () => {
  const p = phone();
  p.start({id:0,name:'跑步',restSeconds:60,moves:[]});
  p.send('addMove',{key:'run',name:'跑步',log:'distance_time',weight:0,reps:1800,distance:5000,sets:1});
  p.send('moveNote',{key:'run',text:'轻松跑'});
  p.boot();
  assert.equal(p.frame.workout.marks['1'].d,5000);
  assert.equal(p.frame.workout.notes.run,'轻松跑');
  assert.equal(p.frame.workout.moves[0].sets[0][2],1800);
  assert.deepEqual(p.wire.moves[0].sets[0],[1,0,999,0]);
  assert.throws(() => p.send('previewEvent',{event:p.event('reps',10)}));
});

test('persistence failure and conflicting edits never publish speculative data', () => {
  const p = phone();
  p.start();
  const last = p.disk.read();
  assert.throws(() => p.send('edit',{op:'reps',id:1,expected:99,value:9}));
  p.disk.commit = () => false;
  assert.throws(() => p.send('finish'));
  assert.equal(p.disk.read(),last);
  assert.equal(p.frame.history.length,0);
  p.boot();
  assert.equal(p.frame.workout.endedAt,0);
  p.disk.read = () => '{"schema":9}';
  assert.throws(p.boot);
});

test('diagnostics stay in memory, bounded and free of input data', () => {
  const p = phone(false);
  for (let i=0; i<22; ++i) p.send('saveProfile',{name:'模拟昵称',weight:72.5});
  assert.equal(p.frame.logs.length,20);
  assert.doesNotMatch(p.frame.logs.join(''),/模拟昵称|72\.5/);
  assert.equal(JSON.parse(p.disk.read()).logs,undefined);
  p.boot();
  assert.equal(p.frame.logs.length,1);
});

test('custom plans, body records, settings and custom exercises use local data only', () => {
  const p = phone();
  const exercise = {k:'lyd_c_1234abcd1234abcd1234abcd1234abcd',n:'测试动作',p:'胸部',e:'哑铃'};
  p.send('saveCustomExercise',{exercise});
  p.send('saveTemplate',{template:{id:0,name:'新计划',restSeconds:0,
    moves:[{key:exercise.k,name:exercise.n,sets:[[0,200,8,0]]}]}});
  p.send('saveCustomExercise',{exercise:{...exercise,n:'改名'}});
  p.send('orderTemplates',{ids:[4,3,1,2]});
  p.send('saveProfile',{name:'模拟',weight:72.5});
  p.send('saveBodyFields',{fields:['bodyFat']});
  p.send('saveTheme',{theme:'dark'});
  p.boot();
  assert.equal(p.frame.templates[0].moves[0].name,'改名');
  assert.equal(p.frame.personal.latest.weight,72.5);
  assert.equal(p.frame.personal.theme,'dark');
  assert.throws(() => p.send('saveProfile',{weight:600}));
  p.send('deleteMeasurement',{day:p.frame.personal.measurements[0].day});
  assert.deepEqual(p.frame.personal.latest,{});
});

test('shared core and offline watch agree on left/right pairs and following drop', () => {
  const p = phone();
  p.start({name:'单臂',restSeconds:90,moves:[{key:'row', name:'划船',sides:'single',load:'one',
    sets:[[0,100,10,0,'',0,'L'],[0,120,8,0,'',0,'R'],[0,80,10,0,'drop'],[0,90,10,0]]}]});
  for (let id=1; id<=3; id++) {
    const before = preview(p.wire,[p.event('done',1)]);
    p.send('edit',{op:'done',id,expected:0,value:1});
    assert.equal(before.selected,p.wire.selected);
    assert.equal(before.restUntil,p.wire.restUntil);
    assert.equal(before.restUntil > 0,id===3);
  }
  p.boot();
  assert.equal(p.frame.workout.marks[2].side,'R');
});

test('per-set rest overrides the move, wire mirrors it, stale edits are rejected',()=>{
  const p=phone();p.start();
  const g=p.frame.workout.moves[0],tool=(tool,x)=>p.send('sessionTool',{rev:p.frame.workout.rev,index:0,key:g.key,tool,...x});
  tool('rest',{seconds:32});
  tool('rest',{id:1,seconds:0});
  assert.equal(p.wire.rests['1'],0);
  assert.equal(p.wire.rests['2'],32);
  p.send('edit',{id:1,op:'done',expected:0,value:1});
  assert.equal(p.frame.workout.restUntil,0);
  assert.throws(()=>tool('fill',{id:1,kg:500,reps:1,distance:0}));
  p.send('edit',{id:2,op:'done',expected:0,value:1});
  assert.equal(p.frame.workout.restUntil-p.frame.workout.restStarted,32000);
});

test('journal is atomic, does not start a session and guards revisions',()=>{
  const p=phone(),item={session:'manual_a',startedAt:1000,endedAt:2000,name:'补录',
    moves:[{key:'press',name:'卧推',sets:[[1,600,8,1]]}],marks:{},notes:{_session:'完成'}};
  const commit=(...changes)=>p.send('journal',{changes});
  assert.throws(()=>commit(item,{...item,session:'manual_b',endedAt:12}));
  assert.equal(p.frame.history.length,0);
  commit(item);p.boot();
  assert.equal(p.frame.history[0].notes._session,'完成');
  assert.equal(p.frame.workout.session,'');
  assert.throws(()=>commit(item));
  commit({...item,expected:1,name:'修订'});
  assert.equal(p.frame.history[0].name,'修订');
  commit({session:item.session,expected:2,remove:true});
  assert.equal(p.frame.history.length,0);
});

test('alternating sequence, rest per round, pause/resume and plan targets',()=>{
  const p=phone();
  const template=JSON.parse(JSON.stringify(p.frame.templates[0]));
  template.moves[0].sets[0]=[0,450,8,0,'',0,'',{min:8,max:12,effort:8}];
  p.start(template);
  assert.equal(p.frame.workout.marks[1].target.max,12);
  p.send('sessionTool',{rev:p.frame.workout.rev,index:0,key:template.moves[0].key,tool:'circuit',count:2});
  const second=p.frame.workout.moves[1].sets[0][0];
  assert.equal(p.wire.sequence[1],second);
  p.send('edit',{op:'done',id:1,expected:0,value:1});
  assert.equal(p.frame.workout.selected,second);
  assert.equal(p.frame.workout.restUntil,0);
  p.send('edit',{op:'done',id:second,expected:0,value:1});
  assert.equal(p.frame.workout.selected,2);
  assert.ok(p.frame.workout.restUntil>0);
  p.send('pause',{rev:p.frame.workout.rev});p.tick(7000);p.boot();
  assert.throws(()=>p.send('edit',{op:'done',id:2,expected:0,value:1}));
  p.send('pause',{rev:p.frame.workout.rev});
  assert.equal(p.frame.workout.pausedMs,7000);
  p.send('finish',{update:true});
  assert.equal(p.frame.templates[0].moves[0].sets[0][7].max,12);
});

test('one-step undo respects watch edits, revision and persistence',()=>{
  const p=phone();
  p.start();
  p.send('edit',{op:'done',id:1,expected:0,value:1});
  const rev=p.frame.workout.rev;
  assert.throws(()=>p.send('undoLive',{rev:rev-1}));
  p.send('undoLive',{rev});
  assert.equal(p.frame.workout.moves[0].sets[0][3],0);
  assert.equal(p.frame.workout.restUntil,0);
  assert.equal(p.frame.workout.rev,rev+1);
  assert.throws(()=>p.send('undoLive',{rev:rev+1}));
  p.send('edit',{op:'weight',id:1,expected:450,value:500});
  p.send('previewEvent',{event:p.event('done',1)});
  assert.throws(()=>p.send('undoLive',{rev:p.frame.workout.rev}));
  p.boot();
  assert.equal(p.frame.workout.moves[0].sets[0][3],1);
});

test('rest-pause and alternate survive editing, restart and saving to template',()=>{
  const p=phone();
  const template=structuredClone(p.frame.templates[0]);
  const g=template.moves[0];
  g.alternate='bench-alternative';
  g.sets[0]=[0,450,10,0,'',0,'',{min:8,max:10,effort:8,rest:15}];
  p.start(template);
  p.send('edit',{op:'done',id:1,expected:0,value:1});
  p.boot();
  const w=p.frame.workout;
  assert.equal(w.restUntil-w.restStarted,15000);
  p.send('finish',{update:true});
  const saved=p.frame.templates[0].moves[0];
  assert.equal(saved.alternate,g.alternate);
  assert.equal(saved.sets[0][7].rest,15);
});

test('registry custom IDs independently survive rename, old name reuse and restart',()=>{
  const p=phone();
  const a={k:'lyd_c_0123456789abcdef0123456789abcdef',n:'自定义动作甲',p:'肩部',e:'绳索'};
  const b={...a,k:'lyd_c_fedcba9876543210fedcba9876543210',p:'手臂'};
  for (const exercise of [a,{...a,n:'改名动作乙'},b]) p.send('saveCustomExercise',{exercise});
  p.boot();
  const items=p.frame.personal.customExercises;
  assert.equal(items.length,2);
  assert.equal(items.find(x=>x.k===a.k).n,'改名动作乙');
  assert.equal(items.find(x=>x.k===b.k).p,'手臂');
});
