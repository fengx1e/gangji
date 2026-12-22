const CHUNK_BYTES = 512 * 1024;

async function hash(value) {
  const digest = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(value));
  return Array.from(new Uint8Array(digest), byte => byte.toString(16).padStart(2, '0')).join('');
}

function newUploadKey() {
  const bytes = crypto.getRandomValues(new Uint8Array(32));
  return btoa(String.fromCharCode(...bytes)).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
}

async function ownerAccess(db, request) {
  const identity = request.headers.get('oai-authenticated-user-id');
  if (!identity) return null;
  const ownerHash = await hash(identity);
  const state = await db.prepare('SELECT owner_hash AS ownerHash FROM laiyingde_state WHERE id = 1').first();
  // Sites limits this private deployment to the owner. First key creation also pins that Site-scoped identity.
  return state && (!state.ownerHash || state.ownerHash === ownerHash) ? ownerHash : null;
}

async function rotateKey(db, ownerHash) {
  const key = newUploadKey();
  const result = await db.prepare(
    'UPDATE laiyingde_state SET owner_hash = ?, key_hash = ? WHERE id = 1 AND (owner_hash IS NULL OR owner_hash = ?)',
  ).bind(ownerHash, await hash(key), ownerHash).run();
  return result.meta.changes === 1 ? key : null;
}

async function revokeKey(db, ownerHash) {
  await db.prepare('UPDATE laiyingde_state SET key_hash = NULL WHERE id = 1 AND owner_hash = ?').bind(ownerHash).run();
}

async function uploadHash(request) {
  const token = /^Bearer ([A-Za-z0-9_-]{32,128})$/i.exec(request.headers.get('Authorization') ?? '');
  return token ? hash(token[1]) : null;
}

async function uploadStatus(db, keyHash) {
  return db.prepare(
    'SELECT exported_at AS exportedAt, received_at AS receivedAt, workouts FROM laiyingde_state WHERE id = 1 AND key_hash = ?',
  ).bind(keyHash).first();
}

async function storeSnapshot(db, keyHash, backup, compressed, receivedAt) {
  const id = crypto.randomUUID();
  const steps = [db.prepare(
    'UPDATE laiyingde_state SET snapshot_id = ?, exported_at = ?, received_at = ?, workouts = ? ' +
    'WHERE id = 1 AND key_hash = ? AND (exported_at IS NULL OR exported_at <= ?)',
  ).bind(id, backup.exportedAt, receivedAt, backup.history.length, keyHash, backup.exportedAt)];

  for (let offset = 0; offset < compressed.byteLength; offset += CHUNK_BYTES) {
    const chunk = compressed.slice(offset, offset + CHUNK_BYTES);
    steps.push(db.prepare(
      'INSERT INTO laiyingde_chunks (snapshot_id, part, gzip_bytes) ' +
      'SELECT ?, ?, ? FROM laiyingde_state WHERE id = 1 AND snapshot_id = ?',
    ).bind(id, offset / CHUNK_BYTES, chunk.buffer, id));
  }

  // A D1 batch is transactional. It publishes matching metadata and chunks together, or rolls both back.
  steps.push(db.prepare(
    'DELETE FROM laiyingde_chunks WHERE snapshot_id <> ? AND EXISTS (SELECT 1 FROM laiyingde_state WHERE id = 1 AND snapshot_id = ?)',
  ).bind(id, id));
  steps.push(db.prepare('SELECT snapshot_id AS snapshotId FROM laiyingde_state WHERE id = 1 AND key_hash = ?').bind(keyHash));
  const result = (await db.batch(steps)).at(-1).results[0];
  if (!result) return 'unauthorized';
  return result.snapshotId === id ? 'saved' : 'stale';
}

async function deleteSnapshot(db, keyHash) {
  const results = await db.batch([
    db.prepare(
      'UPDATE laiyingde_state SET snapshot_id = NULL, exported_at = NULL, received_at = NULL, workouts = 0 WHERE id = 1 AND key_hash = ?',
    ).bind(keyHash),
    db.prepare(
      'DELETE FROM laiyingde_chunks WHERE EXISTS (SELECT 1 FROM laiyingde_state WHERE id = 1 AND key_hash = ? AND snapshot_id IS NULL)',
    ).bind(keyHash),
  ]);
  return results[0].meta.changes === 1;
}

async function latestSnapshot(db) {
  const { results } = await db.prepare(
    'SELECT s.snapshot_id AS snapshotId, s.received_at AS receivedAt, c.gzip_bytes AS bytes ' +
    'FROM laiyingde_state s JOIN laiyingde_chunks c ON c.snapshot_id = s.snapshot_id WHERE s.id = 1 ORDER BY c.part',
  ).all();
  if (!results.length) return null;
  const blob = new Blob(results.map(row => new Uint8Array(row.bytes)));
  const backup = await decodeSnapshot(blob.stream());
  if (format.hasForeignIds(backup)) throw new ToolError('MIGRATION_REQUIRED', '请先在本地转换旧动作编号，再同步新版备份。');
  return { snapshotId: results[0].snapshotId, backup, receivedAt: results[0].receivedAt };
}
