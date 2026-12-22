const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const os = require('node:os');
const path = require('node:path');
const { spawnSync } = require('node:child_process');
const test = require('node:test');
const { callTool } = require('../server/tools.cjs');

process.env.TZ = 'Asia/Shanghai';
const fixture = path.join(__dirname, 'fixtures/synthetic-backup.json');
const sample = require(fixture);
const now = new Date(2026, 0, 1, 12).getTime();
const options = { now, env: { LAIYINGDE_BACKUP: fixture } };
const call = (name, args = {}) => callTool(name, args, options);

async function temp(t) {
  const directory = await fs.mkdtemp(path.join(os.tmpdir(), 'laiyingde-training-test-'));
  t.after(() => fs.rm(directory, { recursive: true, force: true }));
  return directory;
}

async function save(directory, filename, data) {
  const file = path.join(directory, filename);
  await fs.writeFile(file, JSON.stringify(data), 'utf8');
  return file;
}

test('overview reports range and current week/month, without personal fields', async () => {
  const result = await call('get_overview');
  assert.deepEqual(result.dataRange, { from: '2025-01-01', to: '2026-01-01' });
  assert.equal(result.workouts, 6);
  assert.equal(result.latestWorkout.session, 'jan-thu');
  assert.deepEqual(result.week, { workouts: 3, volumeKg: 2258, sets: 6 });
  assert.deepEqual(result.month, { workouts: 1, volumeKg: 1896, sets: 4 });
  assert.equal(result.latestWorkout.durationMs, 30 * 60 * 1000);
  assert.doesNotMatch(JSON.stringify(result), /虚构姓名|模拟置顶备注|measurements/);
});

test('list_workouts sorts by local date and makes both bounds inclusive', async () => {
  const result = await call('list_workouts', { from: '2025-12-28', to: '2025-12-31', limit: 2 });
  assert.equal(result.total, 3);
  assert.equal(result.truncated, true);
  assert.match(result.hint, /日期范围/);
  assert.deepEqual(result.items.map(entry => entry.session), ['dec-wed', 'dec-mon']);
  assert.equal(result.items[0].volumeKg, 188);
  assert.deepEqual(result.items[0].exercises, [{ key: 'lyd_0060', name: '杠铃卧推' }]);
  const latest = await call('list_workouts', { limit: 1 });
  assert.deepEqual(latest.items[0].exercises.map(entry => entry.key), ['lyd_0569', 'lyd_0060']);
  await assert.rejects(call('list_workouts', { to: '2025-02-29' }), { code: 'INVALID_ARGUMENTS' });
  await assert.rejects(call('list_workouts', { from: '2026-01-01', to: '2025-12-31' }), { code: 'INVALID_ARGUMENTS' });
});

test('get_workout shows kept, warmup, drop, failure, incomplete and RPE while set totals exclude two rows and volume keeps the warm-up', async () => {
  const result = await call('get_workout', { session: 'jan-thu' });
  // volume includes the 95 kg × 8 warm-up (760 kg); sets leave out the warm-up and the unfinished row
  assert.equal(result.volumeKg, 1896);
  assert.equal(result.sets, 4);
  assert.equal(result.totalSetRows, 6);
  assert.equal(result.nextOffset, null);
  assert.deepEqual(result.rows.map(({ weightKg, done, type, rpe }) => [weightKg, done, type, rpe]), [
    [50, true, null, null], [95, true, 'warmup', null], [40.1, true, null, null],
    [30.5, true, 'drop', 8.5], [20, true, 'failure', 10], [99, false, null, null],
  ]);
  assert.doesNotMatch(JSON.stringify(result), /虚构的当次备注/);
  await assert.rejects(call('get_workout', { session: 'unknown' }), { code: 'WORKOUT_NOT_FOUND' });
});

test('exercise history uses stats.js PRs, includes all 12 thresholds and scopes records to the date filter', async () => {
  const result = await call('get_exercise_history', { name: '卧推' });
  assert.deepEqual(result, await call('get_exercise_history', { key: 'lyd_0060' }));
  assert.equal(result.pinnedNote, '模拟置顶备注');
  assert.equal(result.maxWeight.value, 40.1);
  assert.equal(result.estimated1RM.value, 50.8);
  assert.equal(result.bestSet.value, 320.8);
  assert.equal(result.repMax[7].value, 40.1);
  assert.equal(result.repMax[9].value, 30.5);
  assert.equal(result.repMax[11].value, 20);
  assert.equal(result.repMax[12].value, 20);
  assert.equal(Object.keys(result.repMax).length, 12);
  assert.equal(result.workouts.items[0].date, '2026-01-01');
  assert.equal(result.workouts.items[0].sets, 3);
  const december = await call('get_exercise_history', { name: 'barbell bench press', to: '2025-12-31', limit: 1 });
  assert.equal(december.maxWeight.value, 37.5);
  assert.equal(december.workouts.truncated, true);
  await assert.rejects(call('get_exercise_history', {}), { code: 'INVALID_ARGUMENTS' });
});

test('periods match Monday and calendar year boundaries, and compare the previous elapsed span', async () => {
  const week = await call('get_period_stats', { period: 'week' });
  assert.equal(week.timeZone, 'Asia/Shanghai');
  assert.equal(week.from, '2025-12-29');
  assert.equal(week.toExclusive, '2026-01-05');
  assert.equal(week.current.workouts, 3);
  assert.equal(week.previous.workouts, 2);
  assert.equal(week.sameSpan.workouts, 1);
  assert.deepEqual(week.current.parts, { 胸部: 5, 下肢: 1 });
  assert.deepEqual(week.sameSpan.parts, { 背部: 1 });
  assert.equal(week.changeSameSpan.workouts.diff, 2);

  const year = await call('get_period_stats', { period: 'year' });
  assert.equal(year.from, '2026-01-01');
  assert.equal(year.previous.workouts, 5);
  assert.equal(year.sameSpan.workouts, 1);
  assert.equal(year.current.volumeKg, 1896);
  const month = await call('get_period_stats', { period: 'month' });
  assert.equal(month.previous.workouts, 4);
  const all = await call('get_period_stats', { period: 'all' });
  assert.equal(all.current.workouts, 6);
  assert.equal(all.sameSpan, null);
});

test('body records return only measurements, keeping their original units', async () => {
  const result = await call('get_body_records');
  assert.deepEqual(result.items, [
    { date: '2026-01-01', weightKg: 71.2, bodyFatPercent: 19.5, skeletalMuscleKg: 35.8 },
    { date: '2025-12-28', heightCm: 175.2, weightKg: 70.5 },
  ]);
  const filtered = await call('get_body_records', { from: '2026-01-01', limit: 1 });
  assert.equal(filtered.total, 1);
  assert.equal(filtered.truncated, false);
});

test('large responses cap returned workouts and paginate set detail', async t => {
  const directory = await temp(t);
  const base = sample.history[1];
  const bigger = { ...sample, history: Array.from({ length: 52 }, (_, i) => ({
    ...base, session: String(i), startedAt: base.startedAt + i,
    moves: Array.from({ length: 11 }, () => base.moves[0]),
  })) };
  const file = await save(directory, 'many.json', bigger);
  const config = { env: { LAIYINGDE_BACKUP: file } };
  const listed = await callTool('list_workouts', {}, config);
  assert.equal(listed.items.length, 50);
  assert.equal(listed.total, 52);
  assert.equal(listed.truncated, true);
  const detail = await callTool('get_workout', { session: '51' }, config);
  assert.equal(detail.rows.length, 50);
  assert.equal(detail.nextOffset, 50);
  const tail = await callTool('get_workout', { session: '51', offset: 50 }, config);
  assert.equal(tail.rows.length, 6);
  assert.equal(tail.nextOffset, null);
});

test('directory mode selects newest exportedAt and rejects a newer unsupported backup', async t => {
  const directory = await temp(t);
  await save(directory, 'renamed-backup.json', sample);
  await save(directory, '来硬的-备份-older.json', { ...sample, exportedAt: sample.exportedAt - 1, history: [] });
  await save(directory, '来硬的-备份-not-a-backup.json', { format: 'other', exportedAt: sample.exportedAt + 10 });
  const config = { env: { LAIYINGDE_BACKUP: directory } };
  assert.equal((await callTool('get_overview', {}, config)).workouts, 6);
  await save(directory, '来硬的-备份-future-version.json', { ...sample, version: 3, exportedAt: sample.exportedAt + 1 });
  await assert.rejects(callTool('get_overview', {}, config), { code: 'UNSUPPORTED_VERSION' });
});

test('config and env paths work, and format, version, missing and malformed files get safe errors', async t => {
  const directory = await temp(t);
  const configFile = path.join(directory, '.laiyingde-training.json');
  const config = { env: {}, configFile };
  await assert.rejects(callTool('get_overview', {}, config), { code: 'BACKUP_NOT_CONFIGURED' });
  await save(directory, '.laiyingde-training.json', { backupPath: fixture });
  assert.equal((await callTool('get_overview', {}, config)).workouts, 6);
  const badPaths = [
    [await save(directory, 'wrong.json', { ...sample, format: 'other' }), 'INVALID_FORMAT'],
    [await save(directory, 'version.json', { ...sample, version: 3 }), 'UNSUPPORTED_VERSION'],
    [await save(directory, 'invalid.json', { ...sample, history: [null] }), 'INVALID_BACKUP'],
    [path.join(directory, 'nonexistent.json'), 'BACKUP_NOT_FOUND'],
  ];
  const malformed = path.join(directory, 'malformed.json');
  await fs.writeFile(malformed, '{"secret marker for error redaction"');
  badPaths.push([malformed, 'INVALID_JSON']);
  for (const [file, code] of badPaths) {
    await assert.rejects(callTool('get_overview', {}, { ...config, env: { LAIYINGDE_BACKUP: file } }), error => {
      assert.equal(error.code, code);
      assert.ok(!error.message.includes(file));
      assert.doesNotMatch(error.message, /secret marker/);
      return true;
    });
  }
});

test('empty history and optional fields work, and similar names can be disambiguated', async t => {
  const directory = await temp(t);
  const empty = await save(directory, 'empty.json', { ...sample, history: [], personal: {} });
  const env = { LAIYINGDE_BACKUP: empty };
  assert.equal((await callTool('get_overview', {}, { now, env })).latestWorkout, null);
  assert.deepEqual((await callTool('get_body_records', {}, { env })).items, []);
  const another = { ...sample.history[0], moves: [{ key: 'lyd_0005', name: '上斜杠铃卧推', sets: [[1, 300, 5, 1]] }] };
  const several = await save(directory, 'several.json', { ...sample, history: [...sample.history, another] });
  const matches = await callTool('get_exercise_history', { name: '卧推' }, { env: { LAIYINGDE_BACKUP: several } });
  assert.equal(matches.ambiguous, true);
  assert.deepEqual(new Set(matches.candidates.items.map(item => item.key)), new Set(['lyd_0060', 'lyd_0005']));
});

test('manifest entrypoint supports MCP discovery and all six calls without logging or writing to the backup', async () => {
  const root = path.resolve(__dirname, '..');
  const legacy = require('../.mcp.json').mcpServers['laiyingde-training'];
  const portable = require('../mcp.json').mcpServers['laiyingde-training'];
  assert.equal(require('../.codex-plugin/plugin.json').version, require('../plugin.json').version);
  assert.deepEqual(legacy.args, portable.args);
  const server = legacy.args[0].replace('${PLUGIN_ROOT}', root);
  const before = await fs.readFile(fixture);
  const calls = [
    ['get_overview', {}],
    ['list_workouts', {}],
    ['get_workout', { session: 'jan-thu' }],
    ['get_exercise_history', { key: 'lyd_0060' }],
    ['get_period_stats', { period: 'all' }],
    ['get_body_records', {}],
  ];
  const requests = [
    { id: 1, method: 'initialize', params: { protocolVersion: '2025-11-25', capabilities: {} } },
    { method: 'notifications/initialized' },
    { id: 2, method: 'tools/list' },
    ...calls.map(([name, args], i) => ({ id: i + 3, method: 'tools/call', params: { name, arguments: args } })),
    { id: 9, method: 'tools/call', params: { name: 'get_workout', arguments: { session: 'absent' } } },
  ];
  const run = spawnSync(process.execPath, [server], {
    cwd: root, input: requests.map(request => JSON.stringify({ jsonrpc: '2.0', ...request })).join('\n') + '\n',
    encoding: 'utf8', env: { ...process.env, LAIYINGDE_BACKUP: fixture }, timeout: 10_000,
  });
  assert.equal(run.status, 0);
  assert.equal(run.stderr, '');
  const replies = run.stdout.trimEnd().split('\n').map(JSON.parse);
  assert.equal(replies.length, 9);
  assert.equal(replies[0].result.serverInfo.name, 'laiyingde-training');
  assert.deepEqual(replies[1].result.tools.map(tool => tool.name), calls.map(([name]) => name));
  assert.ok(replies[1].result.tools.every(tool => tool.annotations.readOnlyHint && !tool.annotations.openWorldHint));
  for (const { result } of replies.slice(2, 8)) {
    assert.equal(result.isError, undefined);
    assert.deepEqual(JSON.parse(result.content[0].text), result.structuredContent);
  }
  assert.equal(replies[8].result.isError, true);
  assert.equal(replies[8].result.structuredContent.error.code, 'WORKOUT_NOT_FOUND');
  assert.deepEqual(await fs.readFile(fixture), before);
});

test('v2 timed workouts report seconds and meters, and v1 stays readable', async t => {
  const dir = await temp(t);
  const w = {...sample.history[0], kept:[], marks:{1:{d:4600}},
    moves:[{key:'lyd_1034',name:'划船',log:'distance_time',sets:[[1,0,1500,1]]}]};
  const file = await save(dir,'test.json',{ ...sample, version:2, history:[w] });
  const cfg = {now,env:{LAIYINGDE_BACKUP:file}};
  const row = (await callTool('get_workout',{session:w.session},cfg)).rows[0];
  assert.equal(row.durationSeconds,1500);
  assert.equal(row.distanceMeters,4600);
  assert.equal(row.reps,undefined);
  const result = await callTool('get_exercise_history',{key:w.moves[0].key},cfg);
  assert.equal(result.workouts.items[0].durationSeconds,1500);
  assert.equal(result.workouts.items[0].reps,0);
  assert.equal(result.estimated1RM,null);
  assert.ok((await call('get_exercise_history',{key:'lyd_0060'})).workouts.items.length);
});

test('renamed custom exercise and body-part stats stay local to one backup, across snapshot formats',async t=>{
  const dir=await temp(t);
  const key='lyd_c_1122dead1122dead1122dead1122dead', name='历史外旋';
  const row={...sample.history[0],kept:[],marks:{},moves:[{key,name,sets:[[1,140,8,1]]}]};
  for (const [i,part] of ['肩部','背部','手臂'].entries()) {
    const current='改名外旋'+i;
    const file=await save(dir,'custom'+i+'.json',{...sample,version:i===0 ? 1 : 2,
      app:i===2 ? {exerciseIds:1} : {},personal:{customExercises:[{k:key,n:current,p:part,e:'绳索'}]},history:[row]});
    const cfg={now,env:{LAIYINGDE_BACKUP:file}};
    const history=await callTool('get_exercise_history',{name:current},cfg);
    assert.deepEqual([history.key,history.name,history.workouts.items.length],[key,current,1]);
    assert.equal((await callTool('get_exercise_history',{name},cfg)).key,key);
    assert.deepEqual((await callTool('get_period_stats',{period:'all'},cfg)).current.parts,{[part]:1});
    assert.equal((await callTool('get_workout',{session:row.session},cfg)).rows[0].name,current);
    assert.equal(JSON.parse(await fs.readFile(file,'utf8')).history[0].moves[0].name,name);
  }
});

test('local plugin rejects unconverted references instead of counting the wrong body part', async t=>{
  const dir=await temp(t);
  const data=structuredClone(sample);
  data.history[0].moves[0].key='ex_0025';
  const file=await save(dir,'legacy.json',data);
  await assert.rejects(callTool('get_period_stats',{period:'all'},{now,env:{LAIYINGDE_BACKUP:file}}),
    {code:'MIGRATION_REQUIRED'});
});

test('local reader checks workout notes and both rack settings without interpreting text as keys', async t=>{
  const dir = await temp(t);
  const data = structuredClone(sample);
  data.version = 2;
  data.app = {exerciseIds:2};
  data.personal.tools = {rack_default:{machines:{lyd_0060:{step:1}}}};
  data.personal.trainingSettings = {revision:1,rack_home:{machines:{lyd_0060:{step:2}}}};
  data.history[0].notes = {lyd_0060:'ex_0025'};
  const check = async (name,backup) => {
    const file = await save(dir,name+'.json',backup);
    return callTool('get_overview',{},{now,env:{LAIYINGDE_BACKUP:file}});
  };
  assert.equal((await check('valid',data)).workouts,data.history.length);
  for (const section of ['notes','trainingSettings','tools']) {
    const old = structuredClone(data);
    if (section === 'notes') old.history[0].notes.ex_0025 = '测试';
    else old.personal[section].rack_extra = {machines:{ex_0025:1}};
    await assert.rejects(check(section,old),{code:'MIGRATION_REQUIRED'});
  }
});

test('one official catalog with complete targets across snapshot versions', () => {
  const current = require('../server/vendor/catalog.json');
  const { exerciseMap } = require('../server/tools.cjs');
  assert.deepEqual(Object.keys(current),['exercises']);
  for (const version of [1,2]) {
    const map = exerciseMap(current,{version});
    assert.equal(Object.keys(map).length,1072);
    for (const e of current.exercises) {
      assert.match(e.k,/^lyd_[0-9]{4,}$/);
      assert.ok(e.t);
      assert.ok((e.al ?? []).every(k=>map[k]));
    }
  }
});

test('eight log types use Android records and units, including less assistance and longer distances', async t=>{
  const dir = await temp(t);
  const cases = [
    ['weight_reps',100,8,'e1rm',12.7], ['bw_reps',50,6,'maxAdded',5],
    ['assisted_reps',200,8,'minAssist',10], ['reps',0,15,'maxReps',15],
    ['time',0,60,'maxTime',60], ['weight_time',100,30,'maxWeight',10],
    ['distance_time',0,150,'bestPace',300], ['weight_distance',150,0,'maxDistance',100],
  ];
  const marks = {3:{t:'warmup'},4:{d:500},5:{d:100}};
  const moves = cases.map(([log,weight,count],i)=>({
    key:'lyd_c_'+String(i).padStart(32,'0'),name:log,log,
    sets:[[10+i,weight,count,1]],
  }));
  moves[0].sets.push([3,500,6,1],[50,600,6,0]);
  moves[2].sets.push([2,100,5,1]);
  moves[6].sets[0][0]=4;
  moves[7].sets[0][0]=5;
  const workout={...sample.history[0],kept:[],moves,marks};
  const file=await save(dir,'logs.json',{...sample,version:2,app:{exerciseIds:1},history:[workout]});
  for (const [i,[log,,,kind,value]] of cases.entries()) {
    const result=await callTool('get_exercise_history',{key:moves[i].key},{now,env:{LAIYINGDE_BACKUP:file}});
    const [record]=result.recordsByMode, [point]=result.workouts.items;
    assert.equal(record[kind].value,value,log);
    if (i) assert.equal(result.estimated1RM,null);
    if (log==='assisted_reps') assert.equal(point.top.weight,10);
    if (log==='weight_reps') assert.deepEqual([point.sets,point.volumeKg],[1,380]);
    if (log==='distance_time') assert.equal(point.bestPaceSecondsPerKm,300);
    if (i>=4) assert.equal(point.top.reps,undefined);
    if (i>=6) assert.equal(point.top.distanceMeters,marks[i-2].d);
  }
});

test('only exact IDs merge history, and saved names still locate a renamed built-in', async t=>{
  const dir=await temp(t);
  const workout={...sample.history[0],kept:[],marks:{},moves:[
    {key:'lyd_0247',name:'站姿单臂绳索后束划船',sides:'single',sets:[[1,100,8,1]]},
    {key:'lyd_0261',name:'绳索面拉',sets:[[2,100,8,1]]},
  ]};
  const file=await save(dir,'aliases.json',{...sample,version:2,app:{exerciseIds:1},history:[workout]});
  for (const [name,key,volume] of [['站姿单臂绳索后束划船','lyd_0247',160],['绳把面拉','lyd_0261',80]]) {
    const result=await callTool('get_exercise_history',{name},{now,env:{LAIYINGDE_BACKUP:file}});
    assert.equal(result.key,key);
    assert.equal(result.workouts.items[0].volumeKg,volume);
  }
});
