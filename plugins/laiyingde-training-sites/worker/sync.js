const MAX_COMPRESSED = 8 * 1024 * 1024;
const MAX_JSON = 32 * 1024 * 1024;

const syncErrors = {
  migration_required: [422, '请先在本地转换旧动作编号，再同步新版备份。'],
  invalid_backup: [400, '备份格式无效或无法读取。'],
  unauthorized: [401, '上传密钥无效或已作废。'],
  stale: [409, '服务器已有更新的快照。'],
  too_large: [413, '备份超过大小上限。'],
  unsupported_encoding: [415, '请上传 gzip 压缩的 UTF-8 JSON。'],
  unsupported_version: [422, '备份版本过高，请更新插件。'],
  method_not_allowed: [405, '此接口不支持该请求方法。'],
  internal_error: [500, '服务器暂时无法处理请求，请稍后重试。'],
};

class SyncError extends Error {
  constructor(code) {
    super(syncErrors[code][1]);
    this.code = code;
  }
}

function syncFailure(code) {
  const [status, message] = syncErrors[code];
  return json({ ok: false, error: code, message }, status);
}

async function readChunks(stream, maxBytes, onChunk) {
  if (!stream) throw new SyncError('invalid_backup');
  const reader = stream.getReader();
  let size = 0;
  try {
    for (;;) {
      const { value, done } = await reader.read();
      if (done) break;
      size += value.byteLength;
      if (size > maxBytes) throw new SyncError('too_large');
      onChunk(value);
    }
  } finally {
    // During an invalid gzip read, cancel may reject with the same decode error.
    await reader.cancel().catch(() => {});
  }
}

async function decodeSnapshot(compressed) {
  const decoder = new TextDecoder('utf-8', { fatal: true });
  const pieces = [];
  try {
    await readChunks(compressed.pipeThrough(new DecompressionStream('gzip')), MAX_JSON, chunk => {
      pieces.push(decoder.decode(chunk, { stream: true }));
    });
    pieces.push(decoder.decode());
    return JSON.parse(pieces.join(''));
  } catch (error) {
    if (error instanceof SyncError) throw error;
    throw new SyncError('invalid_backup');
  }
}

function validWorkout(workout, version) {
  const validMove = move => format.validMove(move, version, workout.marks || {});
  return object(workout) && typeof workout.session === 'string' && workout.session.length > 0 &&
    typeof workout.name === 'string' && Number.isSafeInteger(workout.startedAt) &&
    Number.isSafeInteger(workout.endedAt) && workout.startedAt > 0 &&
    workout.endedAt >= workout.startedAt && workout.endedAt <= 8.64e15 &&
    Array.isArray(workout.moves) && workout.moves.every(validMove) &&
    (workout.kept === undefined || (Array.isArray(workout.kept) && workout.kept.every(validMove))) &&
    (workout.marks === undefined || object(workout.marks));
}

function validateSnapshot(backup, header) {
  if (!object(backup) || backup.format !== 'laiyingde-backup' && backup.format !== legacy.backupFormat) throw new SyncError('invalid_backup');
  if (Number.isInteger(backup.version) && backup.version > 2) throw new SyncError('unsupported_version');
  if (![1, 2].includes(backup.version) || !Number.isSafeInteger(backup.exportedAt) || backup.exportedAt <= 0 ||
      header !== String(backup.exportedAt) || !object(backup.app) || !Array.isArray(backup.templates) ||
      !object(backup.personal) || Object.hasOwn(backup.personal, 'name') ||
      !Array.isArray(backup.history) || !backup.history.every(w => validWorkout(w, backup.version)) ||
      (backup.version === 2 && !backup.templates.every(plan => Array.isArray(plan?.moves) &&
        plan.moves.every(m => format.validMove(m, 2, {}, true))))) {
    throw new SyncError('invalid_backup');
  }
}

async function parseUpload(request) {
  const type = request.headers.get('Content-Type') ?? '';
  if (!/^application\/json\s*;\s*charset\s*=\s*(?:utf-8|"utf-8")$/i.test(type) ||
      request.headers.get('Content-Encoding')?.toLowerCase() !== 'gzip') {
    throw new SyncError('unsupported_encoding');
  }
  if (Number(request.headers.get('Content-Length')) > MAX_COMPRESSED) throw new SyncError('too_large');
  const chunks = [];
  await readChunks(request.body, MAX_COMPRESSED, chunk => chunks.push(chunk));
  const gzip = new Blob(chunks);
  const backup = await decodeSnapshot(gzip.stream());
  validateSnapshot(backup, request.headers.get('X-LaiYingDe-Exported-At') ?? request.headers.get(legacy.exportHeader));
  if (format.hasForeignIds(backup)) throw new SyncError('migration_required');
  return { backup, compressed: new Uint8Array(await gzip.arrayBuffer()) };
}

async function handleSync(request, db, endpoint) {
  try {
    // Private Sites dispatch consumes the bypass header and forwards no visitor identity.
    if (new URL(request.url).protocol !== 'https:' || request.headers.has('oai-authenticated-user-id')) {
      return syncFailure('unauthorized');
    }
    const keyHash = await uploadHash(request);
    const status = keyHash && await uploadStatus(db, keyHash);
    if (!status) return syncFailure('unauthorized');
    if (endpoint === 'status' && request.method === 'GET') return json({ ok: true, ...status });
    if (endpoint === 'changes') return await handleChanges(request, db);
    if (endpoint === 'backup' && request.method === 'DELETE') {
      return await deleteSnapshot(db, keyHash) ? json({ ok: true }) : syncFailure('unauthorized');
    }
    if (endpoint === 'backup' && request.method === 'PUT') {
      const receivedAt = Date.now();
      const { backup, compressed } = await parseUpload(request);
      const result = await storeSnapshot(db, keyHash, backup, compressed, receivedAt);
      return result === 'saved'
        ? json({ ok: true, exportedAt: backup.exportedAt, workouts: backup.history.length })
        : syncFailure(result);
    }
    return syncFailure('method_not_allowed');
  } catch (error) {
    return syncFailure(error instanceof SyncError ? error.code : 'internal_error');
  }
}
