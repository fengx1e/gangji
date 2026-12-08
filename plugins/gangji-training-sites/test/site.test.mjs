import assert from 'node:assert/strict';
import { randomBytes } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { DatabaseSync } from 'node:sqlite';
import test from 'node:test';
import { gzipSync } from 'node:zlib';
import worker from '../dist/server/index.js';

const origin = 'https://gangji.example';
const siteOwner = 'synthetic-owner';
const now = Date.parse('2026-01-01T12:00:00+08:00');
const migration = readFileSync(new URL('../drizzle/0000_sync.sql', import.meta.url), 'utf8');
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
  format: 'gangji-backup', version: 1, exportedAt: now - 5 * 60_000,
  app: {}, templates: [], personal: { notes: { ex_0025: '模拟备注' }, measurements: [{ day: '2026-01-01', weight: 71.2 }] },
  history: [{
    session: 'synthetic-sync', name: '模拟训练', startedAt: now - 45 * 60_000, endedAt: now - 15 * 60_000,
    moves: [{ key: 'ex_0025', name: '杠铃卧推', sets: [[1, 200, 8, 1], [2, 401, 8, 1], [3, 990, 8, 0]] }],
    marks: { 1: { t: 'warmup' }, 2: { t: 'drop', rpe: 8.5 } },
  }],
};

function request(env, path, { method = 'GET', body, headers = {} } = {}) {
  return worker.fetch(new Request(origin + path, { method, headers, body }), env);
}

function sync(env, method, key, backup, extra = {}) {
  const path = '/gangji/v1/' + (method === 'GET' ? 'status' : 'backup');
  const headers = key ? { Authorization: 'Bearer ' + key } : {};
  if (method === 'PUT') Object.assign(headers, {
    'Content-Type': 'application/json; charset=utf-8',
    'Content-Encoding': 'gzip', 'X-Gangji-Exported-At': String(backup?.exportedAt),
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
  assert.equal(result.isError, undefined);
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
  const { key_hash } = env.sqlite.prepare('SELECT key_hash FROM gangji_state').get();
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
  assert.equal(result.tools.length, 6);
  assert.ok(result.tools.every(tool => tool.annotations.readOnlyHint));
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
  assert.deepEqual(stats.week, { workouts: 1, sets: 1, volumeKg: 321 });
  assert.equal((await tool(env, 'list_workouts')).items[0].session, 'synthetic-sync');
  assert.equal((await tool(env, 'get_workout', { session: 'synthetic-sync' })).rows[1].rpe, 8.5);
  assert.equal((await tool(env, 'get_exercise_history', { key: 'ex_0025' })).estimated1RM.value, 50.8);
  assert.deepEqual((await tool(env, 'get_period_stats', { period: 'all' })).current.parts, { 胸部: 1 });
  assert.equal((await tool(env, 'get_body_records')).items[0].weightKg, 71.2);

  const older = { ...sample, exportedAt: sample.exportedAt - 1, history: [] };
  await expectError(await sync(env, 'PUT', key, older), 409, 'stale');
  assert.equal((await tool(env, overview)).workouts, 1);
  assert.equal((await sync(env, 'PUT', key, { ...sample, history: [] })).status, 200);
  assert.equal((await tool(env, overview)).workouts, 0);
  assert.equal(env.sqlite.prepare('SELECT count(DISTINCT snapshot_id) AS n FROM gangji_chunks').get().n, 1);

  assert.deepEqual(await (await sync(env, 'DELETE', key)).json(), { ok: true });
  assert.deepEqual(await (await sync(env, 'GET', key)).json(), empty);
  assert.deepEqual(await tool(env, overview), { message: '暂无数据' });
  assert.equal(env.sqlite.prepare('SELECT count(*) AS n FROM gangji_chunks').get().n, 0);
});

test('format, version, timestamp, gzip, nickname, and both byte limits use the contract errors', async t => {
  const env = database(t);
  const key = await issue(env);
  await expectError(await sync(env, 'PUT', key, sample, { headers: { 'Content-Encoding': 'identity' } }), 415, 'unsupported_encoding');
  await expectError(await sync(env, 'PUT', key, sample, { headers: { 'Content-Type': 'text/plain' } }), 415, 'unsupported_encoding');
  await expectError(await sync(env, 'PUT', key, { ...sample, version: 2 }), 422, 'unsupported_version');
  await expectError(await sync(env, 'PUT', key, { ...sample, format: 'private-marker' }), 400, 'invalid_backup');
  await expectError(await sync(env, 'PUT', key, { ...sample, personal: { name: 'private-marker' } }), 400, 'invalid_backup');
  await expectError(await sync(env, 'PUT', key, sample, { headers: { 'X-Gangji-Exported-At': '1' } }), 400, 'invalid_backup');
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
  const chunks = env.sqlite.prepare('SELECT count(*) AS n FROM gangji_chunks').get().n;
  assert.ok(chunks > 1);
  env.sqlite.exec("CREATE TRIGGER simulated_failure BEFORE INSERT ON gangji_chunks BEGIN SELECT RAISE(ABORT, 'test'); END");
  await expectError(await sync(env, 'PUT', key, { ...sample, exportedAt: sample.exportedAt + 1 }), 500, 'internal_error');
  assert.equal((await tool(env, overview)).exportedAt, sample.exportedAt);
  assert.equal(env.sqlite.prepare('SELECT count(*) AS n FROM gangji_chunks').get().n, chunks);
});
