import assert from 'node:assert/strict';
import { randomBytes } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { DatabaseSync } from 'node:sqlite';
import test from 'node:test';
import { gzipSync } from 'node:zlib';
import worker from '../dist/server/index.js';

const origin = 'https://laiyingde.example';
const siteOwner = 'synthetic-owner';
const now = Date.parse('2026-01-01T12:00:00+08:00');
const migration = ['0000_sync.sql', '0001_changes.sql', '0002_delivery.sql', '0003_rename.sql']
  .map(name => readFileSync(new URL('../drizzle/' + name, import.meta.url), 'utf8')).join('\n');
const overview = 'get_overview';

function database(t) {
  const sqlite = new DatabaseSync(':memory:');
  sqlite.exec(migration);
  t.after(() => sqlite.close());
  const DB = {
    prepare(sql) {
      const prepared = sqlite.prepare(sql);
      const statement = parameters => ({
        bind: (...values) => statement(values.map(value => value instanceof ArrayBuffer ? new Uint8Array(value) : value)),
        async first() { return prepared.get(...parameters) ?? null; },
        async all() { return { results: prepared.all(...parameters) }; },
        async run() { return { meta: prepared.run(...parameters) }; },
        execute() {
          return prepared.columns().length
            ? { results: prepared.all(...parameters) }
            : { meta: prepared.run(...parameters) };
        },
      });
      return statement([]);
    },
    async batch(steps) {
      sqlite.exec('BEGIN');
      try {
        const results = steps.map(step => step.execute());
        sqlite.exec('COMMIT');
        return results;
      } catch (error) {
        sqlite.exec('ROLLBACK');
        throw error;
      }
    },
  };
  return { DB, sqlite };
}

const sample = {
  format: 'laiyingde-backup', version: 1, exportedAt: now - 5 * 60_000,
  app: {}, templates: [], personal: {
    notes: { lyd_0060: '模拟备注' }, measurements: [{ day: '2026-01-01', weight: 71.2, waist: 80.5 }],
    customExercises: [{ k: 'lyd_c_59e590f359e590f359e590f359e590f3', n: '弹力带肩外旋', p: '肩部', e: '其他' }],
  },
  history: [{
    session: 'synthetic-sync', name: '模拟训练', startedAt: now - 45 * 60_000, endedAt: now - 15 * 60_000,
    moves: [{ key: 'lyd_0060', name: '杠铃卧推', sets: [[1, 200, 8, 1], [2, 401, 8, 1], [3, 990, 8, 0]] }],
    marks: { 1: { t: 'warmup' }, 2: { t: 'drop', rpe: 8.5 } },
  }],
};

function request(env, path, { method = 'GET', body, headers = {} } = {}) {
  return worker.fetch(new Request(origin + path, { method, headers, body }), env);
}

function sync(env, method, key, backup, extra = {}) {
  const path = '/laiyingde/v1/' + (method === 'GET' ? 'status' : 'backup');
  const headers = key ? { Authorization: 'Bearer ' + key } : {};
  if (method === 'PUT') Object.assign(headers, {
    'Content-Type': 'application/json; charset=utf-8',
    'Content-Encoding': 'gzip', 'X-LaiYingDe-Exported-At': String(backup?.exportedAt),
  });
  Object.assign(headers, extra.headers);
  const body = extra.body ?? (backup && gzipSync(JSON.stringify(backup)));
  return request(env, path, { method, headers, body });
}

async function admin(env, action) {
  return request(env, '/manage/sync', {
    method: 'POST', body: new URLSearchParams({ action }),
    headers: { Origin: origin, 'oai-authenticated-user-id': siteOwner },
  });
}

async function issue(env) {
  const response = await admin(env, 'rotate');
  assert.equal(response.status, 200);
  assert.equal(response.headers.get('Cache-Control'), 'private, no-store');
  const key = (await response.text()).match(/value="([A-Za-z0-9_-]{32,})"/)?.[1];
  assert.ok(key);
  return key;
}

async function rpc(env, method, params, identity = siteOwner) {
  const headers = identity ? { 'oai-authenticated-user-id': identity } : {};
  return request(env, '/mcp', { method: 'POST', headers, body: JSON.stringify({ jsonrpc: '2.0', id: 1, method, params }) });
}

async function tool(env, name, arguments_) {
  const response = await rpc(env, 'tools/call', { name, arguments: arguments_ });
  assert.equal(response.status, 200);
  const { result } = await response.json();
  assert.equal(result.isError, undefined, result.isError ? result.content[0].text : undefined);
  assert.deepEqual(result.structuredContent, JSON.parse(result.content[0].text));
  return result.structuredContent;
}

async function expectError(response, status, code) {
  assert.equal(response.status, status);
  const data = await response.json();
  assert.deepEqual(Object.keys(data), ['ok', 'error', 'message']);
  assert.equal(data.ok, false);
  assert.equal(data.error, code);
  assert.doesNotMatch(data.message, /模拟训练|模拟备注|private-marker/);
}

test('upload key is server-generated, hashed, fenced on rotation and immediately revocable', async t => {
  const env = database(t);
  const key = await issue(env);
  const { key_hash } = env.sqlite.prepare('SELECT key_hash FROM laiyingde_state').get();
  assert.equal(key.length, 43);
  assert.match(key_hash, /^[a-f0-9]{64}$/);
  assert.notEqual(key_hash, key);
  assert.doesNotMatch(await (await request(env, '/manage/sync', {
    headers: { 'oai-authenticated-user-id': siteOwner },
  })).text(), new RegExp(key));
  const next = await issue(env);
  assert.notEqual(next, key);
  await expectError(await sync(env, 'GET', key), 401, 'unauthorized');
  assert.equal((await sync(env, 'GET', next)).status, 200);
  assert.equal((await admin(env, 'revoke')).status, 200);
  await expectError(await sync(env, 'DELETE', next), 401, 'unauthorized');
});

test('only the pinned owner signs into MCP and key management; bypass-only requests have no identity', async t => {
  const env = database(t);
  await issue(env);
  assert.equal((await rpc(env, 'tools/list', {}, null)).status, 401);
  assert.equal((await rpc(env, 'tools/call', { name: overview }, null)).status, 401);
  assert.equal((await rpc(env, 'tools/list', {}, 'synthetic-other-user')).status, 401);
  assert.equal((await request(env, '/manage/sync')).status, 401);
  assert.equal((await request(env, '/manage/sync', {
    method: 'POST', body: 'action=rotate',
    headers: { Origin: 'https://elsewhere.example', 'oai-authenticated-user-id': siteOwner },
  })).status, 403);
  for (const [extra, status] of [
    [{ Origin: 'null', 'Sec-Fetch-Site': 'same-origin' }, 200],
    [{ 'Sec-Fetch-Site': 'same-origin' }, 200],
    [{ Origin: 'https://internal.example', 'Sec-Fetch-Site': 'same-origin' }, 200],
    [{ Origin: 'null' }, 403],
    [{ Origin: 'null', 'Sec-Fetch-Site': 'cross-site' }, 403],
    [{ Origin: 'https://elsewhere.example', 'Sec-Fetch-Site': 'cross-site' }, 403],
    [{}, 403],
  ]) {
    assert.equal((await request(env, '/manage/sync', {
      method: 'POST', body: 'action=rotate', headers: { ...extra, 'oai-authenticated-user-id': siteOwner },
    })).status, status, JSON.stringify(extra));
  }
  const page = await request(env, '/manage/sync', { headers: { 'oai-authenticated-user-id': siteOwner } });
  assert.equal(page.headers.get('Referrer-Policy'), 'same-origin');
  const { result } = await (await rpc(env, 'tools/list')).json();
  assert.equal(result.tools.length, 44);
  assert.equal(new Set(result.tools.map(t=>t.name)).size,44);
  assert.equal(result.tools.filter(t=>t.annotations.readOnlyHint).length,23);
  assert.equal((await (await rpc(env,'initialize',{protocolVersion:'2025-06-18'})).json()).result.serverInfo.version,'0.6.0');
  const readOnly = result.tools.filter(tool => tool.annotations.readOnlyHint).map(tool => tool.name);
  assert.deepEqual(readOnly, ['get_overview', 'list_workouts', 'get_workout', 'get_exercise_history', 'get_period_stats',
    'get_body_records', 'search_exercises', 'list_templates', 'list_changes', 'get_training_settings','recommend_replacements','list_equipment', 'get_sync_status', 'preview_changes',
    'get_muscle_load','get_progression','get_training_trends','get_plateaus','get_personal_records',
    'get_training_adherence','get_workout_comparison','get_body_trends','get_training_report']);
  assert.equal((await rpc(env, 'tools/call', { name: 'add_workout', arguments: {} }, 'synthetic-other-user')).status, 401);
});

function changes(env, key, method = 'GET', body) {
  const headers = { Authorization: 'Bearer ' + key };
  if (body) headers['Content-Type'] = 'application/json; charset=utf-8';
  return request(env, '/laiyingde/v1/changes', { method, headers, body: body && JSON.stringify(body) });
}

async function toolError(env, name, arguments_) {
  const { result } = await (await rpc(env, 'tools/call', { name, arguments: arguments_ })).json();
  assert.equal(result.isError, true);
  return result.structuredContent.error;
}

test('v1 replacements use current keys and honor exclusions without a gym', async t => {
  const env = database(t);
  t.mock.method(Date, 'now', () => now);
  const key = await issue(env);
  assert.equal((await sync(env, 'PUT', key, sample)).status, 200);
  const args = {key:'lyd_0060',limit:3};
  const first = await tool(env,'recommend_replacements',args);
  assert.equal(first.filteredByGym,false);
  assert.equal(first.items.length,3);
  for (const item of first.items) {
    assert.match(item.key,/^lyd_\d+$/);
    assert.notEqual(item.key,args.key);
  }
  const exclude = first.items.map(item=>item.key);
  const next = await tool(env,'recommend_replacements',{...args,exclude});
  assert.ok(next.items.length > 0);
  assert.ok(next.items.every(item=>!exclude.includes(item.key)));
});

test('write tools queue phone-format changes that the phone pulls and settles', async t => {
  const env = database(t);
  t.mock.method(Date, 'now', () => now);
  const key = await issue(env);
  assert.equal((await sync(env, 'PUT', key, sample)).status, 200);

  const added = await tool(env, 'add_workout', {
    date: '2025-12-20', start: '18:30', minutes: 50, name: '推日',
    exercises: [
      { name: '杠铃卧推', sets: [{ weightKg: 40, reps: 10, type: 'warmup' }, { weightKg: 62.5, reps: 5, rpe: 8.5 }] },
      { key: 'lyd_0005', sets: [{ weightKg: 20, reps: 12 }] },
    ],
  });
  assert.equal(added.status, 'pending');
  assert.match(added.summary, /^补录训练 · 2025-12-20 18:30「推日」 · 2 个动作 3 组$/);
  assert.match(added.session, /^gpt-/);

  assert.match((await tool(env, 'update_workout', { session: 'synthetic-sync', start: '07:00' })).summary, /时间改为 2026-01-01 07:00，30 分钟/);
  assert.match((await tool(env, 'update_workout', { session: added.session, name: '推日 A' })).summary, /名称改为「推日 A」/);
  await tool(env, 'delete_workout', { session: 'synthetic-sync' });
  assert.equal((await tool(env, 'save_body_record', { date: '2025-12-20', weightKg: 72.46, bodyFatPercent: 0 })).summary,
    '身体记录 · 2025-12-20 · 体重 72.5 kg、清除体脂率');
  await tool(env, 'delete_body_record', { date: '2026-01-01' });
  await tool(env, 'save_template', { name: '推日', exercises: [{ name: '杠铃卧推', sets: [{ weightKg: 60, reps: 5, type: 'warmup' }] }] });
  await tool(env, 'delete_template', { name: '推日' });
  await tool(env, 'set_exercise_note', { key: 'lyd_0060', text: ' 收紧肩胛 ' });
  assert.equal((await tool(env, overview)).pendingChanges, 9);

  assert.equal((await toolError(env, 'add_workout', { date: '2026-01-05', exercises: [{ name: '杠铃卧推', sets: [{ weightKg: 1, reps: 1 }] }] })).code,
    'INVALID_ARGUMENTS');
  assert.equal((await toolError(env, 'add_workout', { date: '2026-02-30', exercises: [{ name: '杠铃卧推', sets: [{ weightKg: 1, reps: 1 }] }] })).code,
    'INVALID_ARGUMENTS');
  assert.equal((await toolError(env, 'add_workout', { date: '2025-12-01', exercises: [{ name: '不存在的动作', sets: [{ weightKg: 1, reps: 1 }] }] })).code,
    'EXERCISE_NOT_FOUND');
  assert.equal((await toolError(env, 'add_workout', { date: '2025-12-01', exercises: [{ name: '卧推', sets: [{ weightKg: 1, reps: 1, rpe: 7.3 }] }] })).code,
    'EXERCISE_NOT_FOUND');
  assert.equal((await toolError(env, 'update_workout', { session: 'missing', name: 'x' })).code, 'WORKOUT_NOT_FOUND');
  assert.equal((await toolError(env, 'delete_template', { name: '没有这个计划' })).code, 'TEMPLATE_NOT_FOUND');
  assert.equal((await toolError(env, 'save_body_record', { date: '2025-12-20', weightKg: 3 })).code, 'INVALID_ARGUMENTS');

  await expectError(await changes(env, 'x'.repeat(43)), 401, 'unauthorized');
  const pulled = await (await changes(env, key)).json();
  assert.equal(pulled.changes.length, 9);
  const [add, edit, , , , , template, , note] = pulled.changes;
  assert.equal(add.type, 'addWorkout');
  assert.equal(add.workout.startedAt, Date.parse('2025-12-20T18:30:00+08:00'));
  assert.equal(add.workout.endedAt - add.workout.startedAt, 50 * 60_000);
  assert.deepEqual(add.workout.moves, [
    { key: 'lyd_0060', name: '杠铃卧推', sets: [[1, 400, 10, 1], [2, 625, 5, 1]] },
    { key: 'lyd_0005', name: '上斜哑铃卧推', sets: [[3, 200, 12, 1]] },
  ]);
  assert.deepEqual(add.workout.marks, { 1: { t: 'warmup' }, 2: { rpe: 8.5 } });
  assert.deepEqual(edit, { id: edit.id, createdAt: now, type: 'editWorkout', session: 'synthetic-sync',
    startedAt: Date.parse('2026-01-01T07:00:00+08:00'), endedAt: Date.parse('2026-01-01T07:30:00+08:00') });
  assert.deepEqual(template.moves, [{ key: 'lyd_0060', name: '杠铃卧推', sets: [[0, 600, 5, 0, 'warmup']] }]);
  assert.equal(template.restSeconds, null);
  assert.deepEqual([note.type, note.key, note.text], ['pinNote', 'lyd_0060', '收紧肩胛']);

  const settle = [{ id: add.id, status: 'applied' }, { id: edit.id, status: 'failed', message: '找不到这次训练' },
    { id: note.id, status: 'applied' }];
  assert.equal((await changes(env, key, 'POST', { results: settle })).status, 200);
  assert.equal((await changes(env, key, 'POST', { results: [{ id: note.id, status: 'undone' }] })).status, 200);
  assert.equal((await changes(env, key, 'POST', { results: [{ id: 1 }] })).status, 400);
  assert.equal((await (await changes(env, key)).json()).changes.length, 6);
  const listed = (await tool(env, 'list_changes', { limit: 3 })).changes;
  assert.deepEqual(listed.map(change => change.status), ['undone', 'pending', 'pending']);
  const all = (await tool(env, 'list_changes', { limit: 50 })).changes;
  assert.deepEqual(all.at(-1).status, 'applied');
  assert.deepEqual(all.at(-2), { ...all.at(-2), status: 'failed', message: '找不到这次训练' });
  assert.equal((await tool(env, overview)).pendingChanges, 6);
});

test('phones from before the rename still sync over the old paths, header and backup format', async t => {
  const env = database(t);
  t.mock.method(Date, 'now', () => now);
  const key = await issue(env);
  const { legacy } = await import('../worker/legacy.js');
  const backup = { ...sample, format: legacy.backupFormat };
  const response = await request(env, legacy.syncPrefix + 'backup', { method: 'PUT', body: gzipSync(JSON.stringify(backup)), headers: {
    Authorization: 'Bearer ' + key, 'Content-Type': 'application/json; charset=utf-8', 'Content-Encoding': 'gzip',
    [legacy.exportHeader]: String(backup.exportedAt),
  } });
  assert.deepEqual(await response.json(), { ok: true, exportedAt: backup.exportedAt, workouts: 1 });
  const status = await request(env, legacy.syncPrefix + 'status', { headers: { Authorization: 'Bearer ' + key } });
  assert.equal((await status.json()).workouts, 1);
  assert.equal((await request(env, legacy.syncPrefix + 'other')).status, 404);
});

test('invalid keys receive JSON 401 and signed-in browsers cannot bypass the upload boundary', async t => {
  const env = database(t);
  const key = await issue(env);
  for (const method of ['GET', 'PUT', 'DELETE']) {
    await expectError(await sync(env, method), 401, 'unauthorized');
    await expectError(await sync(env, method, 'x'.repeat(43)), 401, 'unauthorized');
  }
  await expectError(await sync(env, 'GET', key, null, {
    headers: { 'oai-authenticated-user-id': siteOwner },
  }), 401, 'unauthorized');
});

test('upload, query all six tools, stale update, replacement, and deletion', async t => {
  const env = database(t);
  t.mock.method(Date, 'now', () => now);
  const key = await issue(env);
  const empty = { ok: true, exportedAt: null, receivedAt: null, workouts: 0 };
  assert.deepEqual(await (await sync(env, 'GET', key)).json(), empty);
  assert.deepEqual(await tool(env, overview), { message: '暂无数据' });
  assert.deepEqual(await (await sync(env, 'PUT', key, sample)).json(), {
    ok: true, exportedAt: sample.exportedAt, workouts: 1,
  });
  assert.deepEqual(await (await sync(env, 'GET', key)).json(), {
    ok: true, exportedAt: sample.exportedAt, receivedAt: now, workouts: 1,
  });
  const stats = await tool(env, overview);
  assert.equal(stats.exportedAt, sample.exportedAt);
  assert.equal(stats.receivedAt, now);
  assert.deepEqual(stats.week, { workouts: 1, sets: 1, volumeKg: 481 });
  assert.equal((await tool(env, 'list_workouts')).items[0].session, 'synthetic-sync');
  assert.equal((await tool(env, 'get_workout', { session: 'synthetic-sync' })).rows[1].rpe, 8.5);
  assert.equal((await tool(env, 'get_exercise_history', { key: 'lyd_0060' })).estimated1RM.value, 50.8);
  assert.deepEqual((await tool(env, 'get_period_stats', { period: 'all' })).current.parts, { 胸部: 1 });
  const body = (await tool(env, 'get_body_records')).items[0];
  assert.deepEqual([body.weightKg, body.waistCm], [71.2, 80.5]);

  const older = { ...sample, exportedAt: sample.exportedAt - 1, history: [] };
  await expectError(await sync(env, 'PUT', key, older), 409, 'stale');
  assert.equal((await tool(env, overview)).workouts, 1);
  assert.equal((await sync(env, 'PUT', key, { ...sample, history: [] })).status, 200);
  assert.equal((await tool(env, overview)).workouts, 0);
  assert.equal(env.sqlite.prepare('SELECT count(DISTINCT snapshot_id) AS n FROM laiyingde_chunks').get().n, 1);

  assert.deepEqual(await (await sync(env, 'DELETE', key)).json(), { ok: true });
  assert.deepEqual(await (await sync(env, 'GET', key)).json(), empty);
  assert.deepEqual(await tool(env, overview), { message: '暂无数据' });
  assert.equal(env.sqlite.prepare('SELECT count(*) AS n FROM laiyingde_chunks').get().n, 0);
});

test('unconverted custom IDs and old phone creation requests fail safely', async t=>{
  const {env,key,data}=await modern(t,b=>{withSettings(b);b.app.exerciseIds=1;});
  const result=await toolError(env,'save_custom_exercise',{name:'测试新动作',part:'肩部',equipment:'其他',confirmed:true});
  assert.equal(result.code,'PHONE_UPDATE_REQUIRED');
  data.exportedAt++;
  data.personal.customExercises[0].k='cx_12345678';
  await expectError(await sync(env,'PUT',key,data),422,'migration_required');
  assert.equal((await tool(env,overview)).pendingChanges,0);
});

function migrationFixture() {
  const data = structuredClone(sample);
  data.version = 2;
  data.app.exerciseIds = 2;
  // Free text may contain old-looking strings. Only exercise references are IDs.
  data.history[0].notes = {lyd_0060:'ex_0025'};
  const custom = data.personal.customExercises[0].k;
  for (const section of ['tools','trainingSettings']) {
    data.personal[section] = {
      revision:1, favorites:['lyd_0060'], excluded:[custom], units:{lyd_0060:'kg'}, muscles:{},
      rack_default:{machines:{lyd_0060:{step:2}}}, rack_home:{machines:{[custom]:{step:1}}},
    };
  }
  return data;
}

const migrationCases = {
  'workout notes': data => { data.history[0].notes.ex_0025 = 'private-marker'; },
  'synced rack': data => { data.personal.trainingSettings.rack_home.machines['barbell-bench-press'] = 1; },
  'local rack': data => { data.personal.tools.rack_default.machines.cx_12345678 = 1; },
  'local favorites alongside synced settings': data => { data.personal.tools.favorites.push('barbell-squat'); },
  'local muscles alongside synced settings': data => { data.personal.tools.muscles.ex_0025 = {}; },
  'local rack without synced settings': data => {
    delete data.personal.trainingSettings;
    data.personal.tools.rack_home.machines.ex_0025 = 1;
  },
  'custom entry with a built-in identifier': data => { data.personal.customExercises[0].k = 'lyd_0060'; },
};

for (const [field,mutate] of Object.entries(migrationCases)) {
  test('upload rejects stale IDs without changing the snapshot: '+field,async t=>{
    const env = database(t), key = await issue(env), data = migrationFixture();
    assert.equal((await sync(env,'PUT',key,data)).status,200);
    const state = () => env.sqlite.prepare('SELECT snapshot_id,exported_at,received_at,workouts FROM laiyingde_state').get();
    const chunks = () => env.sqlite.prepare('SELECT * FROM laiyingde_chunks ORDER BY part').all();
    const original = state(), bytes = chunks();
    data.exportedAt++;
    mutate(data);
    await expectError(await sync(env,'PUT',key,data),422,'migration_required');
    assert.deepEqual(state(),original);
    assert.deepEqual(chunks(),bytes);
    assert.equal((await tool(env,overview)).exportedAt,original.exported_at);
  });

  test('existing snapshot blocks MCP until a converted upload: '+field,async t=>{
    const env = database(t), key = await issue(env), data = migrationFixture();
    assert.equal((await sync(env,'PUT',key,data)).status,200);
    const old = structuredClone(data);
    mutate(old);
    // Simulate a snapshot stored by an earlier Worker, bypassing the new PUT guard.
    env.sqlite.prepare('UPDATE laiyingde_chunks SET gzip_bytes=? WHERE part=0').run(gzipSync(JSON.stringify(old)));
    for (const name of [overview,'get_sync_status']) {
      const error = await toolError(env,name,{});
      assert.equal(error.code,'MIGRATION_REQUIRED');
      assert.doesNotMatch(error.message,/private-marker|ex_0025|模拟/);
    }
    assert.equal((await (await sync(env,'GET',key)).json()).exportedAt,data.exportedAt);
    data.exportedAt++;
    assert.equal((await sync(env,'PUT',key,data)).status,200);
    assert.equal((await tool(env,'get_sync_status')).exerciseIds,2);
    assert.equal((await tool(env,overview)).exportedAt,data.exportedAt);
  });
}

test('mixed IDs cannot overwrite a good snapshot, and dips count separately from presses',async t=>{
  const {env,key,data}=await modern(t,b=>{
    b.app.exerciseIds=2;
    b.history[0].marks={};
    b.history[0].moves=['lyd_0047','lyd_0044'].map((key,i)=>({key,name:'同名',sets:[[1+i,100,8,1]]}));
  });
  data.exportedAt++;
  data.history[0].moves[0].key='ex_0025';
  await expectError(await sync(env,'PUT',key,data),422,'migration_required');
  assert.deepEqual((await tool(env,'get_period_stats',{period:'all'})).current.parts,{'胸部':1,'手臂':1});
  for (const [key,part] of [['lyd_0047','手臂'],['lyd_0044','胸部']]) {
    const hit=(await tool(env,'search_exercises',{query:key})).results[0];
    assert.equal(hit.part,part);
    assert.equal(hit.timesTrained,1);
  }
});

test('format, version, timestamp, gzip, nickname, and both byte limits use the contract errors', async t => {
  const env = database(t);
  const key = await issue(env);
  await expectError(await sync(env, 'PUT', key, sample, { headers: { 'Content-Encoding': 'identity' } }), 415, 'unsupported_encoding');
  await expectError(await sync(env, 'PUT', key, sample, { headers: { 'Content-Type': 'text/plain' } }), 415, 'unsupported_encoding');
  await expectError(await sync(env, 'PUT', key, { ...sample, version: 3 }), 422, 'unsupported_version');
  await expectError(await sync(env, 'PUT', key, { ...sample, format: 'private-marker' }), 400, 'invalid_backup');
  await expectError(await sync(env, 'PUT', key, { ...sample, personal: { name: 'private-marker' } }), 400, 'invalid_backup');
  await expectError(await sync(env, 'PUT', key, sample, { headers: { 'X-LaiYingDe-Exported-At': '1' } }), 400, 'invalid_backup');
  await expectError(await sync(env, 'PUT', key, sample, { body: 'private-marker' }), 400, 'invalid_backup');
  await expectError(await sync(env, 'PUT', key, sample, {
    body: new Uint8Array(8 * 1024 * 1024 + 1),
  }), 413, 'too_large');
  await expectError(await sync(env, 'PUT', key, sample, {
    body: gzipSync(' '.repeat(32 * 1024 * 1024 + 1)),
  }), 413, 'too_large');
  assert.equal((await tool(env, overview)).message, '暂无数据');
});

test('multi-chunk D1 replacement is atomic and a failed write leaves the prior snapshot intact', async t => {
  const env = database(t);
  const key = await issue(env);
  const large = {
    ...sample, personal: { ...sample.personal, syntheticPadding: randomBytes(1_000_000).toString('base64') },
  };
  assert.equal((await sync(env, 'PUT', key, large)).status, 200);
  const chunks = env.sqlite.prepare('SELECT count(*) AS n FROM laiyingde_chunks').get().n;
  assert.ok(chunks > 1);
  env.sqlite.exec("CREATE TRIGGER simulated_failure BEFORE INSERT ON laiyingde_chunks BEGIN SELECT RAISE(ABORT, 'test'); END");
  await expectError(await sync(env, 'PUT', key, { ...sample, exportedAt: sample.exportedAt + 1 }), 500, 'internal_error');
  assert.equal((await tool(env, overview)).exportedAt, sample.exportedAt);
  assert.equal(env.sqlite.prepare('SELECT count(*) AS n FROM laiyingde_chunks').get().n, chunks);
});

test('exercise search maps other apps\' names, custom exercises get a stable key and dryRun queues nothing', async t => {
  const env = database(t);
  t.mock.method(Date, 'now', () => now);
  const key = await issue(env);
  assert.equal((await sync(env, 'PUT', key, {...sample,version:2,app:{exerciseIds:2}})).status, 200);

  const top = async query => (await tool(env, 'search_exercises', { query, limit: 5 })).results.map(item => item.key);
  for (const [query, expected] of [
    ['面拉', 'lyd_0261'], ['绳索单臂侧平举', 'lyd_0255'], ['器械坐姿推举', 'lyd_0221'], ['蝴蝶机反向飞鸟', 'lyd_0209'],
    ['仰卧抱臂卷腹', 'lyd_0383'], ['负重俄罗斯转体_腿部上抬版', 'lyd_0422'], ['奥蒂斯起身', 'lyd_0374'], ['悬垂举腿', 'lyd_0404'],
  ]) assert.equal((await top(query))[0], expected, query);
  // Exercises the user added on the phone are found under their own part.
  const own = (await tool(env, 'search_exercises', { query: '弹力带肩外旋' })).results[0];
  assert.deepEqual([own.key, own.part, own.custom, own.match], ['lyd_c_59e590f359e590f359e590f359e590f3', '肩部', true, 'exact']);
  const exact = await tool(env, 'search_exercises', { query: '杠铃卧推', limit: 3 });
  assert.deepEqual(exact.results[0], { key: 'lyd_0060', name: '杠铃卧推', english: 'Barbell Bench Press', part: '胸部', timesTrained: 1, match: 'exact' });
  assert.ok((await tool(env, 'search_exercises', { query: '卷腹', part: '胸部' })).results.every(item => item.part === '胸部'));
  const batch = await tool(env, 'search_exercises', { queries: ['面拉', '奥蒂斯起身', '悬垂举腿'], limit: 3 });
  assert.deepEqual(batch.searches.map(entry => [entry.query, entry.results[0].key]), [['面拉', 'lyd_0261'], ['奥蒂斯起身', 'lyd_0374'], ['悬垂举腿', 'lyd_0404']]);
  assert.ok(batch.searches.every(entry => entry.results.length <= 3));
  assert.equal((await toolError(env, 'search_exercises', {})).code, 'INVALID_ARGUMENTS');
  assert.equal((await toolError(env, 'search_exercises', { query: '面拉', queries: ['面拉'] })).code, 'INVALID_ARGUMENTS');

  // Not found: the error names close catalog exercises with their keys.
  const missing = await toolError(env, 'add_workout', { date: '2025-12-07', exercises: [{ name: '绳索面拉测试变式', sets: [{ weightKg: 15, reps: 12 }] }] });
  assert.equal(missing.code, 'EXERCISE_NOT_FOUND');
  assert.match(missing.message, /绳索面拉（lyd_0261）/);
  assert.match(missing.message, /custom: true/);
  // Brackets and separators do not matter when the name is otherwise the catalog's.
  const loose = await tool(env, 'add_workout', { date: '2025-12-07', dryRun: true,
    exercises: [{ name: '负重_俄罗斯转体', sets: [{ weightKg: 5, reps: 15 }] }] });
  assert.equal(loose.exercises[0].key, 'lyd_0422');

  // dryRun checks everything and shows the mapping without queueing.
  const checked = await tool(env, 'add_workout', { date: '2025-12-07', start: '19:30', dryRun: true, exercises: [
    { key: 'lyd_0247', sets: [{ weightKg: 15, reps: 12 }] },
    { name: '绳索单边侧拉_手扶', custom: true, sets: [{ weightKg: 5, reps: 15 }, { weightKg: 5, reps: 15 }] },
  ] });
  assert.equal(checked.dryRun, true);
  assert.equal(checked.session, undefined);
  assert.match(checked.summary, /2025-12-07 19:30「补录训练」 · 2 个动作 3 组/);
  assert.deepEqual(checked.exercises.map(item => [item.input, item.name, item.custom ?? false]),
    [['lyd_0247', '站姿单臂绳索后束划船', false], ['绳索单边侧拉_手扶', '绳索单边侧拉_手扶', true]]);
  assert.match(checked.exercises[1].key, /^lyd_c_[0-9a-f]{32}$/);
  assert.equal((await tool(env, overview)).pendingChanges, 0);

  // A custom exercise keeps one key, including in plans, without deriving the ID from a name.
  const added = await tool(env, 'add_workout', { date: '2025-12-07', exercises: [
    { name: '绳索单边侧拉_手扶', custom: true, sets: [{ weightKg: 5, reps: 15 }] }] });
  assert.equal(added.exercises[0].key, checked.exercises[1].key);
  const again = await tool(env, 'save_template', { name: '肩日', exercises: [{ name: '绳索单边侧拉_手扶', sets: [{ weightKg: 5, reps: 15 }] }] });
  assert.equal(again.exercises[0].key, checked.exercises[1].key);
  assert.ok((await tool(env, 'search_exercises', { query: '绳索单边侧拉' })).results.some(item => item.custom && item.key === checked.exercises[1].key));
  assert.equal((await tool(env, overview)).pendingChanges, 2);
  assert.equal((await toolError(env, 'add_workout', { date: '2025-12-07', dryRun: 'yes',
    exercises: [{ key: 'lyd_0247', sets: [{ weightKg: 1, reps: 1 }] }] })).code, 'INVALID_ARGUMENTS');
});

test('ChatGPT reads plans in the phone\'s order, renames them, reorders them and rewrites their exercises', async t => {
  const env = database(t);
  t.mock.method(Date, 'now', () => now);
  const key = await issue(env);
  const plans = [
    { id: 3, name: '腿日', restSeconds: 120, position: 0, moves: [{ key: 'lyd_0060', name: '杠铃卧推', sets: [[0, 600, 5, 0, 'warmup'], [0, 1000, 5, 0]] }] },
    { id: 1, name: '推日', restSeconds: 90, position: 1, moves: [
      { key: 'lyd_0060', name: '杠铃卧推', sets: [[0, 800, 8, 0]] }, { key: 'lyd_0247', name: '站姿单臂绳索后束划船', sets: [[0, 150, 12, 0]] }] },
  ];
  const old = { ...sample, app: { code: 17 }, templates: plans };
  assert.equal((await sync(env, 'PUT', key, old)).status, 200);

  const read = await tool(env, 'list_templates', {});
  assert.deepEqual(read.templates.map(plan => [plan.order, plan.name]), [[1, '腿日'], [2, '推日']]);
  assert.deepEqual(read.templates[0].exercises[0], { key: 'lyd_0060', name: '杠铃卧推', part: '胸部',
    sets: [{ weightKg: 60, reps: 5, type: 'warmup' }, { weightKg: 100, reps: 5 }] });
  assert.deepEqual((await tool(env, 'list_templates', { name: '推日' })).templates.map(plan => plan.name), ['推日']);
  assert.match((await toolError(env, 'list_templates', { name: '肩日' })).message, /现有计划：「腿日」「推日」/);

  // An older phone cannot keep exercises it was not sent, so those changes wait for an update.
  assert.equal((await toolError(env, 'order_templates', { names: ['推日'] })).code, 'PHONE_UPDATE_REQUIRED');
  assert.equal((await toolError(env, 'save_template', { name: '推日', newName: '胸日' })).code, 'PHONE_UPDATE_REQUIRED');

  assert.equal((await sync(env, 'PUT', key, { ...old, exportedAt: now - 60_000, app: { code: 18 } })).status, 200);
  const order = await tool(env, 'order_templates', { names: ['推日', '腿日'] });
  assert.equal(order.summary, '调整计划顺序 · 推日 → 腿日');
  const renamed = await tool(env, 'save_template', { name: '推日', newName: '胸日', restSeconds: 100 });
  assert.match(renamed.summary, /修改计划 ·「推日」· 改名为「胸日」，休息 100 秒/);
  // Exercises in a new order replace the plan's list.
  const moved = await tool(env, 'save_template', { name: '腿日', exercises: [
    { key: 'lyd_0247', sets: [{ weightKg: 15, reps: 12 }] }, { key: 'lyd_0060', sets: [{ weightKg: 100, reps: 5 }] }] });
  assert.deepEqual(moved.exercises.map(item => item.key), ['lyd_0247', 'lyd_0060']);

  assert.equal((await toolError(env, 'save_template', { name: '腿日' })).code, 'INVALID_ARGUMENTS');
  assert.equal((await toolError(env, 'save_template', { name: '肩日', restSeconds: 60 })).code, 'TEMPLATE_NOT_FOUND');
  assert.equal((await toolError(env, 'save_template', { name: '腿日', newName: '胸日' })).code, 'TEMPLATE_EXISTS');
  assert.equal((await toolError(env, 'order_templates', { names: ['推日'] })).code, 'TEMPLATE_NOT_FOUND');
  assert.equal((await toolError(env, 'order_templates', { names: ['腿日', '腿日'] })).code, 'INVALID_ARGUMENTS');
  assert.equal((await tool(env, 'list_templates', {})).pendingChanges, 3);

  // The phone receives exactly these operations.
  const pulled = await (await changes(env, key)).json();
  assert.deepEqual(pulled.changes.map(({ id, createdAt, ...op }) => op), [
    { type: 'orderTemplates', names: ['推日', '腿日'] },
    { type: 'saveTemplate', name: '推日', newName: '胸日', restSeconds: 100, moves: null },
    { type: 'saveTemplate', name: '腿日', restSeconds: null, moves: [
      { key: 'lyd_0247', name: '站姿单臂绳索后束划船', sets: [[0, 150, 12, 0]] }, { key: 'lyd_0060', name: '杠铃卧推', sets: [[0, 1000, 5, 0]] }] },
  ]);
});

test('v2 mixed sessions, current IDs, nested set metadata and write-back', async t => {
  const env = database(t), key = await issue(env);
  const v2 = structuredClone(sample);
  v2.version = 2;
  const id = 'lyd_1034';
  v2.history[0].moves.push({ key:id, name:'划船', log:'distance_time', sets:[[4,0,1800,1]] });
  v2.history[0].marks[4] = {d:5000};
  assert.equal((await sync(env,'PUT',key,v2)).status,200);
  const row = (await tool(env,'get_workout',{session:'synthetic-sync'})).rows.at(-1);
  assert.equal(row.durationSeconds,1800);
  assert.equal(row.distanceMeters,5000);
  assert.equal(row.reps,undefined);
  const old = await tool(env,'get_exercise_history',{key:'lyd_0060'});
  assert.equal(old.pinnedNote,'模拟备注');
  assert.equal(old.estimated1RM.value,50.8);
  await tool(env,'add_workout',{date:'2025-12-20',exercises:[
    {key:id,sets:[{weightKg:0,durationSeconds:1800,distanceMeters:5000}]},
    {key:'lyd_0105',sets:[{weightKg:10,reps:8,side:'L'},{weightKg:12,reps:7,side:'R'}]}
  ]});
  const added = (await (await changes(env,key)).json()).changes[0].workout;
  assert.equal(added.moves[0].log,'distance_time');
  assert.equal(added.moves[0].sets[0][2],1800);
  assert.equal(added.moves[1].sides,'single');
  assert.deepEqual(added.marks, {1:{d:5000},2:{side:'L'},3:{side:'R'}});
  v2.history[0].moves[1].sets[0][2] = 86401;
  await expectError(await sync(env,'PUT',key,v2),400,'invalid_backup');
});

test('protect advanced plans on legacy phones', async t => {
  const env = database(t), key = await issue(env);
  const plan = {name:'A', restSeconds:90, moves:[{key:'lyd_0060', name:'卧推', rule:'hold', sets:[[0,600,5,0]]}]};
  const data = {...sample, version:2, app:{code:50}, templates:[plan]};
  assert.equal((await sync(env,'PUT',key,data)).status, 200);
  const edit = {name:'A', restSeconds:60};
  assert.equal((await toolError(env,'save_template',edit)).code, 'PHONE_UPDATE_REQUIRED');
  data.app.planRevision = 1;
  assert.equal((await sync(env,'PUT',key,data)).status, 200);
  assert.equal((await tool(env,'save_template',edit)).status, 'pending');
});

async function modern(t, modify = () => {}) {
  const env = database(t), key = await issue(env);
  t.mock.method(Date,'now',() => now);
  const data = structuredClone(sample);
  data.version = 2;
  data.app = {exerciseIds:2,planRevision:2,code:60,version:'test'};
  modify(data);
  assert.equal((await sync(env,'PUT',key,data)).status,200);
  return {env,key,data};
}

test('multi-day plans preview and commit once, round-trip targets, reject stale proposals',async t => {
  const {env,key,data} = await modern(t);
  assert.equal((await tool(env,'get_sync_status')).planRevision,2);
  const target = {min:5,max:8,effort:8.5,pct:80,rest:120};
  const cycle = {since:now,weeks:[{name:'基础',load:100,rpe:8},{name:'减量',load:65,sets:-1}]};
  const exercises = [{key:'lyd_0060',rule:'double:2.5:2:10',sets:[{weightKg:50,reps:6,target}]}];
  const batch = {changes:['A','B'].map(name => ({save_template:{name,cycle,exercises}}))};
  const preview = await tool(env,'preview_changes',batch);
  assert.equal(preview.preview.length,2);
  assert.equal((await tool(env,'list_changes')).changes.length,0);
  const commit = {...batch,previewId:preview.previewId,confirmed:true};
  assert.equal((await toolError(env,'commit_changes',{...commit,confirmed:false})).code,'INVALID_ARGUMENTS');
  assert.equal((await toolError(env,'commit_changes',{...commit,changes:batch.changes.slice(1)})).code,'STALE_PREVIEW');
  assert.equal((await tool(env,'commit_changes',commit)).changes.length,2);
  assert.equal((await toolError(env,'commit_changes',commit)).code,'STALE_PREVIEW');
  const pulled = (await (await changes(env,key)).json()).changes;
  assert.deepEqual(pulled.map(op => op.name),['A','B']);
  assert.deepEqual(pulled[0].moves[0].sets[0],[0,500,6,0,'',0,'',target]);
  data.templates = pulled;
  await sync(env,'PUT',key,data);
  const [a] = (await tool(env,'list_templates')).templates;
  assert.deepEqual(a.cycle,cycle);
  assert.deepEqual(a.exercises[0].sets[0].target,target);
  assert.equal(a.exercises[0].rule,exercises[0].rule);
  for (const rule of ['linear:0.1:2:10','double:2:3:40'])
    assert.equal((await toolError(env,'save_template',{name:'A',exercises:[{...exercises[0],rule}]})).code,'INVALID_ARGUMENTS');
  target.effort = 8.1;
  assert.equal((await toolError(env,'preview_changes',batch)).code,'INVALID_ARGUMENTS');
});

test('cancel before delivery only, retry delivery, request phone undo once',async t => {
  const {env,key} = await modern(t);
  const note = {key:'lyd_0060',text:'测试'};
  const first = await tool(env,'set_exercise_note',note);
  assert.equal((await tool(env,'cancel_pending_change',{id:first.id,confirmed:true})).status,'cancelled');
  const {id} = await tool(env,'set_exercise_note',note);
  for (let i=0;i<2;i++) assert.deepEqual((await (await changes(env,key)).json()).changes.map(row=>row.id),[id]);
  assert.equal((await toolError(env,'cancel_pending_change',{id,confirmed:true})).code,'NOT_CANCELLABLE');
  await changes(env,key,'POST',{results:[{id,status:'applied'}]});
  await tool(env,'undo_change',{id,confirmed:true});
  assert.equal((await toolError(env,'undo_change',{id,confirmed:true})).code,'INVALID_ARGUMENTS');
  assert.equal((await (await changes(env,key)).json()).changes[0].targetId,id);
});

test('nine analytics: Monday across year, real PR baseline, plateau, progression, adherence and privacy',async t=>{
  const {env} = await modern(t,data=>{
    data.templates = [{ref:1,name:'A',restSeconds:90,moves:[{key:'lyd_0060',name:'卧推',rule:'hold',sets:[[0,401,8,0]]}]}];
    data.personal.trainingSettings = {schedule:{method:'fixed',week:[0,1,0,0,1,0,0],since:now-4*86400000}};
    data.personal.measurements.push({day:'2025-12-31',weight:72,waist:81});
    const base = data.history[0];
    for (const offset of [1,3,4]) {
      const w = structuredClone(base);
      w.session='day-'+offset;
      w.startedAt-=offset*86400000;
      w.endedAt-=offset*86400000;
      if (offset===4) w.moves[0].sets[1][1]=350;
      data.history.push(w);
    }
    for (const w of data.history) w.templateId=1;
  });
  const weeks = (await tool(env,'get_training_trends',{weeks:8})).weeks;
  assert.equal(weeks.length,8);
  assert.deepEqual(weeks.slice(-2).map(w=>[w.from,w.sets]),[['2025-12-22',1],['2025-12-29',3]]);
  assert.equal((await toolError(env,'get_training_trends',{weeks:6})).code,'INVALID_ARGUMENTS');
  const load = await tool(env,'get_muscle_load',{days:4});
  assert.equal(load.parts['胸部'],3);
  assert.equal(load.items.find(m=>m.muscle==='chest').lastIntervalDays,1);
  assert.equal((await tool(env,'get_progression',{name:'A'})).items[0].kind,'hold');
  assert.equal((await tool(env,'get_plateaus')).items.length,1);
  const records = (await tool(env,'get_personal_records')).records;
  assert.ok(records.items.some(r=>r.kind==='maxWeight' && r.value===40.1));
  const report = await tool(env,'get_training_report',{period:'year'});
  assert.equal(report.current.workouts,1);
  assert.equal(report.records.total,0);
  const adherence = await tool(env,'get_training_adherence');
  assert.equal(adherence.completed,2);
  assert.equal(adherence.actual.items[0].plannedVolumeKg,321);
  assert.equal((await tool(env,'get_workout_comparison',{previous:'day-4'})).deltaKg,41);
  const body = await tool(env,'get_body_trends',{metric:'waistCm'});
  assert.equal(body.delta,-0.5);
  assert.deepEqual(body.items[0],{date:'2026-01-01',value:80.5});
  assert.equal(JSON.stringify(report).includes('waist'),false);
});

test('legacy empty history yields no records or inferred schedule',async t=>{
  const env = database(t), key = await issue(env);
  await sync(env,'PUT',key,{...sample,history:[]});
  assert.equal((await tool(env,'get_training_adherence')).schedule,null);
  assert.equal((await tool(env,'get_plateaus')).total,0);
  assert.equal((await tool(env,'get_personal_records')).records.total,0);
  assert.equal((await toolError(env,'get_workout_comparison')).code,'WORKOUT_NOT_FOUND');
});

function withSettings(data) {
  data.personal.trainingSettings = {revision:1,gyms:{active:'',items:[]},favorites:[],excluded:[],
    folders:[{name:'旧',ids:[7]}]};
  data.templates = [{ref:7,name:'A',restSeconds:90,moves:[{key:'lyd_0060',name:'卧推',sets:[[0,400,8,0]]}]}];
}

test('private settings require opt-in and confirmation, scope every read and allow dry runs',async t=>{
  const {env,key,data} = await modern(t);
  const args = {section:'gyms'};
  assert.equal((await toolError(env,'get_training_settings',args)).code,'SETTINGS_DISABLED');
  assert.equal((await toolError(env,'set_schedule',{method:'off',confirmed:true})).code,'SETTINGS_DISABLED');
  withSettings(data);
  data.personal.trainingSettings.privateMarker = 'not-visible';
  await sync(env,'PUT',key,data);
  assert.deepEqual(await tool(env,'get_training_settings',args),{gyms:{active:'',items:[]}});
  assert.equal((await toolError(env,'get_training_settings',{section:'privateMarker'})).code,'INVALID_ARGUMENTS');
  assert.equal((await toolError(env,'set_schedule',{method:'off'})).code,'INVALID_ARGUMENTS');
  assert.equal((await tool(env,'set_schedule',{method:'off',dryRun:true})).dryRun,true);
  assert.equal((await toolError(env,'set_schedule',{method:'rotate',order:[8],dryRun:true})).code,'INVALID_ARGUMENTS');
  assert.equal((await toolError(env,'save_equipment',{stock:[{kg:1.01,pairs:1}],dryRun:true})).code,'INVALID_ARGUMENTS');
  assert.equal((await tool(env,'list_changes')).changes.length,0);
});

test('preview and queue custom exercise, preferences, lists, gym equipment, scheduling, reminder and folder',async t=>{
  const {env,key} = await modern(t,withSettings);
  const batch = {changes:[
    {save_custom_exercise:{key:'lyd_c_59e590f359e590f359e590f359e590f3',name:'改名外旋',part:'肩部',equipment:'其他'}},
    {set_exercise_preferences:{key:'lyd_c_59e590f359e590f359e590f359e590f3',load:'one',splitSides:true}},
    {set_exercise_list:{key:'lyd_c_59e590f359e590f359e590f359e590f3',list:'favorites',enabled:true}},
    {save_gym:{id:'gym1',name:'训练室',equipment:[{code:'bb'},{code:'bench'}],active:true}},
    {save_equipment:{step:1.25,db:1,pin:[1,2],stock:[{kg:2.5,pairs:2}]}},
    {set_schedule:{method:'fixed',week:[0,7,0,0,7,0,0]}},
    {reschedule_training:{date:'2026-01-02',ref:7}},
    {set_training_reminder:{enabled:true,at:'19:30',gap:3}},
    {save_template_folder:{name:'新',ids:[7]}},
  ]};
  const {previewId} = await tool(env,'preview_changes',batch);
  await tool(env,'commit_changes',{...batch,previewId,confirmed:true});
  const ops = (await (await changes(env,key)).json()).changes;
  assert.deepEqual(ops.map(op=>op.field),['custom','exercisePref','favorites','gyms','rack_gym1','schedule','schedule','reminder','folders']);
  assert.equal(ops[0].value.k,ops[0].expected.k);
  assert.equal(ops[0].value.n,'改名外旋');
  assert.equal(ops[1].value.splitSides,true);
  assert.deepEqual(ops[2].value,['lyd_c_59e590f359e590f359e590f359e590f3']);
  assert.equal(ops[3].value.active,'gym1');
  assert.deepEqual(ops[4].value.stock,[[2.5,2]]);
  assert.equal(ops[4].value.bar,20);
  assert.deepEqual(ops[6].expected,ops[5].value);
  assert.equal(ops[6].value.exceptions['2026-01-02'],7);
  assert.deepEqual(ops[7].value,{at:'19:30',gap:3});
  assert.deepEqual(ops[8].value,[{name:'旧',ids:[]},{name:'新',ids:[7]}]);
  const added = await tool(env,'save_custom_exercise',{name:'测试动作',part:'核心',equipment:'其他',confirmed:true});
  assert.match(added.key,/^lyd_c_[a-f0-9]{32}$/);
  assert.equal((await tool(env,'search_exercises',{query:'测试动作'})).results[0].key,added.key);
});

test('equipment lookup, gym-filtered replacements and hard exclusions; rotation deferral',async t=>{
  const {env} = await modern(t,d=>{
    withSettings(d);
    d.personal.trainingSettings.gyms = {active:'test',items:[{id:'test',name:'测试',equipment:[]}]};
    d.personal.trainingSettings.schedule = {method:'rotate',since:now-86400000,order:[7]};
  });
  assert.ok((await tool(env,'list_equipment',{query:'杠铃'})).items.some(x=>x.code==='bb'));
  const first = await tool(env,'recommend_replacements',{key:'lyd_0060'});
  assert.equal(first.filteredByGym,true);
  assert.ok(first.items.length>0);
  assert.ok(first.items.every(item=>item.equipment!=='杠铃'));
  const blocked = first.items.map(item=>item.key);
  const second = await tool(env,'recommend_replacements',{key:'lyd_0060',exclude:blocked});
  assert.ok(second.items.every(item=>!blocked.includes(item.key)));
  assert.equal((await tool(env,'get_training_adherence')).next,'A');
  assert.equal((await tool(env,'reschedule_training',{date:'2026-01-03',dryRun:true})).value.defer,'2026-01-03');
});

test('delivery and rename migrations preserve previous queue and snapshot, protect previously fetched work',t=>{
  const sqlite = new DatabaseSync(':memory:');
  t.after(()=>sqlite.close());
  const sql = file=>readFileSync(new URL('../drizzle/'+file,import.meta.url),'utf8');
  const migrate = file=>sqlite.exec(sql(file));
  // 0000–0001 created the tables under the name used before the rename; read it from them.
  const old = name=>sql(name==='changes'?'0001_changes.sql':'0000_sync.sql').match(new RegExp('CREATE TABLE (\\w+_'+name+') '))[1];
  migrate('0000_sync.sql');
  migrate('0001_changes.sql');
  sqlite.exec("UPDATE "+old('state')+" SET snapshot_id='synthetic',workouts=3 WHERE id=1");
  const insert = sqlite.prepare("INSERT INTO "+old('changes')+"(id,created_at,op,summary) VALUES (?,1,'{}','test')");
  insert.run('old');
  const writes = sqlite.prepare('SELECT total_changes() AS n').get().n;
  migrate('0002_delivery.sql');
  assert.equal(sqlite.prepare('SELECT total_changes() AS n').get().n,writes);
  // A previous Worker may still handle requests during deployment or after a rollback.
  insert.run('legacy-worker');
  migrate('0003_rename.sql');
  sqlite.exec("INSERT INTO laiyingde_changes(id,created_at,op,summary,claimed) VALUES ('new',1,'{}','test',0)");
  const cancelled = sqlite.prepare("DELETE FROM laiyingde_changes WHERE status='pending' AND claimed=0 RETURNING id").all();
  assert.deepEqual(cancelled.map(row=>row.id),['new']);
  assert.deepEqual(sqlite.prepare('SELECT claimed FROM laiyingde_changes ORDER BY seq').all().map(row=>row.claimed),[1,1]);
  assert.equal(sqlite.prepare("SELECT workouts FROM laiyingde_state WHERE snapshot_id='synthetic'").get().workouts,3);
  // The change queue keeps counting from where it was, so previews made before the rename stay invalid.
  assert.equal(sqlite.prepare("SELECT seq FROM sqlite_sequence WHERE name='laiyingde_changes'").get().seq,3);
  assert.equal(sqlite.prepare("SELECT count(*) AS n FROM sqlite_master WHERE name LIKE '"+old('state').split('_')[0]+"%'").get().n,0);
});

test('same timestamp replacement invalidates preview and concurrent commits only queue once',async t=>{
  const {env,key,data} = await modern(t);
  const batch = {changes:[{set_exercise_note:{key:'lyd_0060',text:'测试'}}]};
  const first = await tool(env,'preview_changes',batch);
  await sync(env,'PUT',key,data);
  const args = {...batch,previewId:first.previewId,confirmed:true};
  assert.equal((await toolError(env,'commit_changes',args)).code,'STALE_PREVIEW');
  args.previewId=(await tool(env,'preview_changes',batch)).previewId;
  const calls = await Promise.all([1,2].map(async ()=> (await (await rpc(env,'tools/call',
    {name:'commit_changes',arguments:args})).json()).result.structuredContent));
  assert.equal(calls.filter(row=>row.status==='pending').length,1);
  assert.equal(calls.filter(row=>row.error?.code==='STALE_PREVIEW').length,1);
  assert.equal((await tool(env,'list_changes')).changes.length,1);
});

test('migrated backup combines sessions, preserves note storage and metadata', async t=>{
  const {env,key} = await modern(t,b=>{
    withSettings(b);
    b.app.exerciseIds=2;
    b.personal.trainingSettings.favorites=['lyd_0060'];
    b.personal.exercisePrefs={lyd_0060:{load:'one'}};
    for (const i of [0,1]) {
      const row=structuredClone(b.history[0]);
      row.session='past-'+i;
      row.startedAt-=(i+1)*86400000;
      row.endedAt-=(i+1)*86400000;
      row.moves[0].key='lyd_0060';
      b.history.push(row);
    }
  });
  {
    const id = 'lyd_0060';
    assert.equal((await tool(env,'search_exercises',{query:id})).results[0].key,'lyd_0060');
    const r=await tool(env,'get_exercise_history',{key:id});
    assert.deepEqual([r.key,r.pinnedNote,r.workouts.items.length],['lyd_0060','模拟备注',3]);
  }
  const found=(await tool(env,'search_exercises',{query:'杠铃卧推'})).results[0];
  assert.deepEqual([found.key,found.timesTrained],['lyd_0060',3]);
  assert.equal((await tool(env,'list_templates',{})).templates[0].exercises[0].key,'lyd_0060');
  await tool(env,'set_exercise_note',{key:'lyd_0060',text:'新备注'});
  await tool(env,'set_exercise_preferences',{key:'lyd_0060',load:'total',confirmed:true});
  await tool(env,'set_exercise_list',{key:'lyd_0060',list:'favorites',enabled:false,confirmed:true});
  const ops=(await (await changes(env,key)).json()).changes;
  assert.equal(ops[0].key,'lyd_0060');
  assert.equal(ops[1].key,'lyd_0060');
  assert.deepEqual(ops[2].expected,['lyd_0060']);
  assert.deepEqual(ops[2].value,[]);
});

test('custom rename, old aliases, reused names and body part counts are scoped to the uploaded snapshot',async t=>{
  const old='lyd_c_59e590f359e590f359e590f359e590f3', other='lyd_c_'+'a'.repeat(32);
  const {env,key,data}=await modern(t,b=>{
    b.app.exerciseIds=2;
    b.personal.customExercises[0].n='旋肩新名';
    b.personal.notes[old]='保留备注';
    b.history[0].marks={};
    b.history[0].moves=[{key:old,name:'弹力带肩外旋',sets:[[1,70,12,1]]}];
  });
  for(const args of [{key:old},{name:'旋肩新名'},{name:'弹力带肩外旋'}]){
    const r=await tool(env,'get_exercise_history',args);
    assert.deepEqual([r.key,r.name,r.pinnedNote,r.workouts.items.length],[old,'旋肩新名','保留备注',1]);
  }
  assert.equal((await tool(env,'get_period_stats',{period:'all'})).current.parts['肩部'],1);
  assert.equal((await tool(env,'get_muscle_load',{days:7})).parts['肩部'],1);
  data.exportedAt++;
  data.personal.customExercises.push({k:other,n:'弹力带肩外旋',p:'手臂',e:'其他'});
  data.history[0].moves.push({key:other,name:'弹力带肩外旋',sets:[[2,50,8,1]]});
  assert.equal((await sync(env,'PUT',key,data)).status,200);
  assert.equal((await tool(env,'get_exercise_history',{name:'弹力带肩外旋'})).key,other);
  assert.equal((await tool(env,'search_exercises',{query:'弹力带肩外旋'})).results[0].key,other);
  assert.equal((await tool(env,'get_exercise_history',{name:'旋肩新名'})).key,old);
  assert.deepEqual((await tool(env,'get_period_stats',{period:'all'})).current.parts,{'肩部':1,'手臂':1});
});

test('registry custom IDs survive rename, creation under old name and batch preview',async t=>{
  const {env,key}=await modern(t,b=>{withSettings(b);b.app.exerciseIds=2;b.personal.customExercises[0].n='测试外旋原名';});
  const batch={changes:[
    {save_custom_exercise:{key:'lyd_c_59e590f359e590f359e590f359e590f3',name:'改名外旋',part:'肩部',equipment:'其他'}},
    {save_custom_exercise:{name:'测试外旋原名',part:'手臂',equipment:'其他'}},
    {save_template:{name:'区分动作',exercises:['改名外旋','测试外旋原名'].map(name=>({name,sets:[{weightKg:1,reps:8}]}))}}
  ]};
  const {previewId,preview}=await tool(env,'preview_changes',batch);
  await tool(env,'commit_changes',{...batch,previewId,confirmed:true});
  const ops=(await (await changes(env,key)).json()).changes;
  assert.match(ops[1].key,/^lyd_c_[0-9a-f]{32}$/);
  assert.deepEqual(ops[2].moves.map(m=>m.key),['lyd_c_59e590f359e590f359e590f359e590f3',ops[1].key]);
  assert.deepEqual(preview[2].exercises.map(m=>m.key),ops[2].moves.map(m=>m.key));
});

for (const registry of [false,true]) {
  test('v2 replacement targets, face pulls and rows follow phone directory, registry='+registry, async t=>{
    const {env}=await modern(t,b=>{
      if (registry) b.app.exerciseIds=2;
      b.history[0].moves.push({key:'lyd_0036',name:'旧双杠',sets:[[4,100,6,1]]});
    });
    const key='lyd_0036';
    const first=await tool(env,'recommend_replacements',{key,limit:4});
    assert.equal(first.items.length,4);
    const exclude=first.items.map(e=>e.key);
    const second=await tool(env,'recommend_replacements',{key,exclude});
    assert.ok(second.items.length);
    for (const e of [...first.items,...second.items]) {
      assert.ok(e.key.startsWith('lyd_'));
      assert.notEqual(e.key,key);
    }
    assert.ok(second.items.every(e=>!exclude.includes(e.key)));
    const press=await tool(env,'recommend_replacements',{key:'lyd_0060'});
    assert.ok(press.items.some(e=>e.reason.includes('主练')));
    const rope='lyd_0261';
    const row='lyd_0247';
    for(const [query,expected] of [['面拉',rope],['绳把面拉',rope],['face pull',rope],
      ['lyd_0247',row],['站姿单臂绳索后束划船',row]]) {
      assert.equal((await tool(env,'search_exercises',{query})).results[0].key,expected);
    }
    const preview=await tool(env,'save_template',{dryRun:true,name:'新计划',
      exercises:['面拉','站姿单臂绳索后束划船'].map(name=>({name,sets:[{weightKg:5,reps:10}]}))});
    assert.deepEqual(preview.exercises.map(e=>e.key),[rope,row]);
  });
}

test('editing single-arm sessions retains snapshot semantics and raw IDs even after pending edits',async t=>{
  const {env,key}=await modern(t,b=>{
    withSettings(b);
    b.app.exerciseIds=2;
    b.personal.exercisePrefs={lyd_0247:{load:'one',splitSides:true}};
    const old={key:'lyd_0247',name:'旧划船'};
    b.templates[0].moves=[{...old,sets:[[0,100,8,0]]}];
    Object.assign(b.history[0],{marks:{},moves:[{...old,sets:[[1,100,8,1]]}]});
  });
  const exercises=(await tool(env,'list_templates')).templates[0].exercises;
  assert.equal(exercises[0].key,'lyd_0247');
  await tool(env,'save_template',{name:'A',newName:'B',exercises});
  await tool(env,'save_template',{name:'B',exercises});
  await tool(env,'update_workout',{session:'synthetic-sync',exercises:[{key:'lyd_0247',sets:[{weightKg:10,reps:8}]}]});
  const ops=(await (await changes(env,key)).json()).changes;
  for(const {moves:[m]} of ops) {
    assert.deepEqual([m.key,m.name,m.log,m.sides,m.load,m.sets.length],['lyd_0247','旧划船',undefined,undefined,undefined,1]);
  }
  assert.equal((await tool(env,'get_overview')).latestWorkout.volumeKg,80);
});

test('new moves use stored and queued preferences, split only plan working rows, keep targets',async t=>{
  const {env,key}=await modern(t,b=>{
    withSettings(b);
    b.app.exerciseIds=2;
    b.personal.exercisePrefs={lyd_0105:{splitSides:true},lyd_0038:{load:'total'}};
  });
  const set={weightKg:12,reps:8}, target={min:7,max:10};
  const exercises=[{key:'lyd_0105',sets:[{...set,type:'warmup'},{...set,target}]},
    {key:'lyd_0038',sets:[set]},{key:'lyd_0038',load:'per_hand',sets:[set]}];
  await tool(env,'save_template',{name:'新',exercises});
  await tool(env,'set_exercise_preferences',{key:'lyd_0038',load:'one',confirmed:true});
  await tool(env,'add_workout',{date:'2025-12-01',exercises:['lyd_0105','lyd_0038'].map(key=>({key,sets:[set]}))});
  const [plan,,work]=(await (await changes(env,key)).json()).changes;
  assert.deepEqual(plan.moves[0].sets,[[0,120,8,0,'warmup'],[0,120,8,0,'',0,'L',target],[0,120,8,0,'',0,'R',target]]);
  assert.deepEqual(plan.moves.slice(1).map(m=>m.load),['total','per_hand']);
  assert.equal(work.workout.moves[0].sets.length,1);
  assert.equal(work.workout.moves[1].load,'one');
  const invalid=await toolError(env,'save_template',{name:'超限',exercises:[{key:'lyd_0105',sets:Array(16).fill(set)}]});
  assert.equal(invalid.code,'INVALID_ARGUMENTS');
});

test('no PR between different loads or sides, even within one workout',async t=>{
  const {env}=await modern(t,b=>{
    b.app.exerciseIds=2;
    const base=b.history[0];
    b.history=[['lyd_0038',30,'per_hand'],['lyd_0038',50,'total'],['lyd_0038',20,'per_hand']].map(([key,kg,load],i)=>({
      ...base,session:'w'+i,startedAt:base.startedAt-i*86400000,endedAt:base.endedAt-i*86400000,
      marks:{},moves:[{key,name:'测试',load,sets:[[1,kg*10,5,1]]}]
    }));
    b.history[0].kept=[{key:'lyd_0038',name:'单侧',sides:'single',sets:[[2,600,5,1]]}];
  });
  const r=await tool(env,'get_exercise_history',{key:'lyd_0038'});
  assert.equal(r.recordsByMode.length,3);
  assert.equal(r.workouts.total,3);
  assert.equal(r.workouts.items[0].volumeKg,900);
  assert.equal(r.workouts.items[0].modes.length,2);
  const pr=(await tool(env,'get_personal_records',{key:'lyd_0038'})).records.items.filter(r=>r.kind==='maxWeight');
  assert.deepEqual(pr.map(r=>[r.value,r.previous,r.load]),[[30,20,'per_hand']]);
  const summary=await tool(env,'get_workout_comparison',{session:'w0',previous:'w1'});
  assert.equal(summary.current.exercises.length,2);
});

test('reordering two entries with the same ID preserves their distinct units and targets',async t=>{
  const {env,key}=await modern(t,b=>{
    withSettings(b);
    b.app.exerciseIds=2;
    b.templates[0].moves=[
      {key:'lyd_0247',name:'动作甲',sets:[[0,100,8,0]]},
      {key:'lyd_0247',name:'动作乙',load:'one',sides:'single',sets:[[0,90,7,0,'',0,'L',{min:6,max:9}]]},
    ];
  });
  const exercises=(await tool(env,'list_templates')).templates[0].exercises.reverse();
  assert.deepEqual(exercises.map(e=>e.key),['lyd_0247','lyd_0247']);
  await tool(env,'save_template',{name:'A',exercises});
  const [{moves}]=(await (await changes(env,key)).json()).changes;
  assert.deepEqual(moves.map(m=>[m.key,m.name,m.load,m.sides]),[
    ['lyd_0247','动作乙','one','single'],['lyd_0247','动作甲',undefined,undefined],
  ]);
  assert.deepEqual(moves[0].sets[0].slice(6),['L',{min:6,max:9}]);
  exercises[0].storedKey='lyd_0060';
  assert.equal((await toolError(env,'save_template',{name:'A',exercises})).code,'INVALID_ARGUMENTS');
});

test('all summaries agree on per-hand, alternating, split sides, warmups, skipped sets and recovery',async t=>{
  const {env}=await modern(t,b=>{
    b.app.exerciseIds=2;
    Object.assign(b.history[0],{
      kept:[{key:'lyd_0038',name:'旧卧推',sets:[[1,100,5,1]]}],
      moves:[
        {key:'lyd_0038',name:'卧推',load:'per_hand',sets:[[2,100,6,1],[3,200,5,1],[4,900,5,0]]},
        {key:'lyd_0112',name:'交替下拉',sides:'alternating',load:'one',sets:[[5,100,4,1]]},
        {key:'lyd_0105',name:'划船',sides:'single',load:'one',sets:[[6,100,5,1],[7,100,4,1]]},
        {key:'lyd_0897',name:'拉伸',log:'time',sets:[[8,0,40,1]]},
      ],
      marks:{2:{t:'warmup'},3:{t:'drop'},6:{side:'L'},7:{side:'R',t:'failure'}},
    });
  });
  const period=(await tool(env,'get_period_stats',{period:'all'})).current;
  for(const item of [period,(await tool(env,'get_overview')).latestWorkout,
    (await tool(env,'get_training_trends')).weeks.at(-1),
    (await tool(env,'get_workout',{session:'synthetic-sync'}))]) {
    assert.deepEqual([item.volumeKg,item.sets],[540,5]);
  }
  assert.deepEqual(period.parts,{'胸部':2,'背部':2});
  const load=await tool(env,'get_muscle_load');
  assert.deepEqual(load.parts,period.parts);
  assert.equal(load.items.find(e=>e.muscle==='chest').weightedSets,2);
});

test('progression does not compare paired rows against unpaired rows of the same key',async t=>{
  const {env}=await modern(t,b=>{
    withSettings(b);
    b.app.exerciseIds=2;
    const move={key:'lyd_0105',name:'划船',sides:'single',load:'one'};
    b.templates[0].moves=[{...move,sets:[[0,100,5,0],[0,100,5,0]]}];
    const w=b.history[0];
    b.history=[0,1].map(i=>({...w,session:'s'+i,templateId:7,startedAt:w.startedAt-i*86400000,
      endedAt:w.endedAt-i*86400000,marks:{1:{side:'L'},2:{side:'R'}},
      moves:[{...move,key:'lyd_0105',sets:[[1,100,10,1],[2,100,10,1]]}]}));
  });
  assert.equal((await tool(env,'get_progression',{name:'A'})).items[0].kind,'hold');
});

test('note-only source honors registry gym routing, favorites and exclusion by ID',async t=>{
  const {env,key,data}=await modern(t,b=>{
    withSettings(b);
    b.app.exerciseIds=2;
    b.personal.notes.lyd_0036='模拟旧备注';
    b.personal.trainingSettings.gyms={active:'home',items:[{id:'home',name:'测试',equipment:[]}]};
  });
  const args={key:'lyd_0036'};
  const old=await tool(env,'get_exercise_history',args);
  assert.equal(old.pinnedNote,'模拟旧备注');
  assert.equal(old.workouts.total,0);
  const result=await tool(env,'recommend_replacements',args);
  assert.ok(result.filteredByGym && result.items.length);
  assert.ok(result.items.every(e=>e.key.startsWith('lyd_') && e.equipment!=='杠铃'));
  const current=result.items[0].key;
  const legacy=(await tool(env,'recommend_replacements',{key:'lyd_0060'})).items;
  assert.ok(legacy.length);
  data.app.exerciseIds=0;
  data.exportedAt++;
  assert.equal((await sync(env,'PUT',key,data)).status,200);
  const previous=(await tool(env,'recommend_replacements',args)).items[0].key;
  assert.equal(previous,current);
  data.app.exerciseIds=2;
  data.personal.trainingSettings.favorites=[previous];
  data.exportedAt++;
  assert.equal((await sync(env,'PUT',key,data)).status,200);
  const first=(await tool(env,'recommend_replacements',args)).items[0];
  assert.equal(first.key,current);
  assert.equal(first.favorite,true);
  const filtered=await tool(env,'recommend_replacements',{...args,exclude:[previous]});
  assert.ok(filtered.items.every(e=>e.key!==current));
});
