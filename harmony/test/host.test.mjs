import { test } from 'node:test';
import assert from 'node:assert/strict';
import core from '../core/build/web/core.js';
import createPhone from '../web/host.js';
import { eventFor, current, readState, preview } from '../../vela/src/common/protocol.js';

function phone(demo = true) {
  let data = '', time = 1800000000000, frame, wire, host;
  const disk = { read: () => data, commit: value => { data = value; return true; } };
  const boot = () => {
    host = createPhone(core, disk, () => time, (model, state) => { frame = model; wire = state; }, demo);
    host.ready();
  };
  boot();
  return {
    boot, disk, get frame() { return frame; }, get wire() { return wire; },
    tick(ms) { time += ms; },
    send(action, params) { host.apply({ session: frame.workout.session, action, ...params }); },
    event(op, value) { return eventFor(wire, 'preview', 1, op, value, time); },
    start(template = frame.templates[0]) { this.send('start', { template }); }
  };
}

test('original plans, restart during rest, skip, archive, delete and re-open', () => {
  const p = phone();
  assert.equal(p.frame.templates.length, 3);
  p.start();
  assert.equal(p.frame.workout.moves[0].key, 'barbell-bench-press');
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

test('custom plans, body records, settings and custom exercises use local data only', () => {
  const p = phone();
  const exercise = {k:'cx_1234abcd',n:'测试动作',p:'胸部',e:'哑铃'};
  p.send('saveCustomExercise',{exercise});
  p.send('saveTemplate',{template:{id:0,name:'新计划',restSeconds:0,
    moves:[{key:exercise.k,name:exercise.n,sets:[[0,200,8,0]]}]}});
  p.send('saveCustomExercise',{exercise:{...exercise,n:'改名'}});
  p.send('orderTemplates',{ids:[4,3,1,2]});
  p.send('saveProfile',{name:'模拟',weight:72.5});
  p.send('saveBodyFields',{fields:['bodyFat']});
  p.send('saveTheme',{theme:'warm-latte'});
  p.boot();
  assert.equal(p.frame.templates[0].moves[0].name,'改名');
  assert.equal(p.frame.personal.latest.weight,72.5);
  assert.equal(p.frame.personal.theme,'warm-latte');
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
