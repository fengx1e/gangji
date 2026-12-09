// Write tools. ChatGPT queues changes here; the phone pulls them, applies them and reports back (docs/cloud-sync.md).
// The phone stays the source of truth: nothing here edits the stored snapshot.
const CHANGE_PENDING_LIMIT = 200;
const CHANGE_KEEP = 200;
const CHANGE_PULL = 100;
const CHANGE_SET_TYPES = ['warmup', 'drop', 'failure'];
const CHANGE_BODY = {
  heightCm: ['height', 50, 260, '身高', ' cm'],
  weightKg: ['weight', 15, 500, '体重', ' kg'],
  bodyFatPercent: ['bodyFat', 0.1, 100, '体脂率', '%'],
  skeletalMuscleKg: ['skeletalMuscle', 0.1, 300, '骨骼肌', ' kg'],
  chestCm: ['chest', 20, 300, '胸围', ' cm'],
  hipCm: ['hip', 20, 300, '臀围', ' cm'],
  armCm: ['arm', 5, 150, '臂围', ' cm'],
  thighCm: ['thigh', 10, 200, '大腿围', ' cm'],
};
const CHANGE_STATUS = { pending: '等待手机同步', applied: '已写入手机', failed: '手机未能写入', undone: '已在手机上撤销' };
const CHANGE_NOTE = '已提交。杠迹联网运行时会自动写入手机（打开 App 时，或后台约 15 分钟内），写入并重新同步后查询工具才能看到。' +
  '用户可以在杠迹「我的 → 同步到 ChatGPT」里撤销这条改动。';

const changeDate = { type: 'string', pattern: '^[0-9]{4}-[0-9]{2}-[0-9]{2}$', description: '上海时区日期 YYYY-MM-DD。' };
const changeStart = { type: 'string', pattern: '^([01][0-9]|2[0-3]):[0-5][0-9]$', description: '开始时间 HH:MM（24 小时制）。' };
const changeSession = { type: 'string', minLength: 1, maxLength: 64, description: '训练的 session，来自 list_workouts。' };
const changeExerciseName = { type: 'string', minLength: 1, maxLength: 64, description: '动作中文名，如「杠铃卧推」。' };
const changeExerciseKey = { type: 'string', pattern: '^[a-z][a-z0-9_-]{0,23}$', description: '动作键。名称有歧义时，用候选里的 key。' };
const changeSets = {
  type: 'array', minItems: 1, maxItems: 30, items: {
    type: 'object', additionalProperties: false, required: ['weightKg', 'reps'], properties: {
      weightKg: { type: 'number', minimum: 0, maximum: 500, description: '重量 kg，自重填 0，精确到 0.1。' },
      reps: { type: 'integer', minimum: 0, maximum: 999 },
      type: { type: 'string', enum: ['normal', 'warmup', 'drop', 'failure'], description: '组类型，默认 normal（正式组）。' },
      rpe: { type: 'number', minimum: 6, maximum: 10, description: '可选，6–10，步长 0.5。' },
    },
  },
};
const changeExercises = {
  type: 'array', minItems: 1, maxItems: 24, description: '按训练顺序列出动作，每个动作给 name 或 key。',
  items: {
    type: 'object', additionalProperties: false, required: ['sets'],
    properties: { name: changeExerciseName, key: changeExerciseKey, sets: changeSets },
  },
};
const changeBodyProperties = Object.fromEntries(Object.entries(CHANGE_BODY).map(([field, [, min, max, label, unit]]) =>
  [field, { type: 'number', minimum: 0, maximum: max, description: label + '（' + unit.trim() + '），' + min + '–' + max + '；填 0 清除该项。' }]));

function changeTool(name, description, properties, required, destructive) {
  return {
    name, description, inputSchema: { type: 'object', properties, required, additionalProperties: false },
    annotations: { readOnlyHint: false, destructiveHint: destructive, idempotentHint: false, openWorldHint: false },
  };
}

const writeTools = [
  changeTool('add_workout', '补录一次已经完成的训练（例如以前没用杠迹记的训练）。写入前先和用户确认日期、动作和每组重量次数。', {
    date: changeDate, start: { ...changeStart, description: '开始时间 HH:MM，默认 19:00。' },
    minutes: { type: 'integer', minimum: 1, maximum: 600, description: '训练时长（分钟），默认 60。' },
    name: { type: 'string', minLength: 1, maxLength: 64, description: '训练名称，如「推日」，默认「补录训练」。' },
    exercises: changeExercises,
  }, ['date', 'exercises'], false),
  changeTool('update_workout', '修改一次训练的日期、时间、时长、名称或动作。给 exercises 时会整体替换这次训练的全部动作和组。', {
    session: changeSession, date: changeDate, start: changeStart,
    minutes: { type: 'integer', minimum: 1, maximum: 600, description: '训练时长（分钟）。' },
    name: { type: 'string', minLength: 1, maxLength: 64 }, exercises: changeExercises,
  }, ['session'], true),
  changeTool('delete_workout', '删除一次训练。调用前必须得到用户明确同意。', { session: changeSession }, ['session'], true),
  changeTool('save_body_record', '新增或修改某一天的身体记录（体重、体脂率、围度等），同一天已有记录时只改给出的项。', {
    date: changeDate, ...changeBodyProperties,
  }, ['date'], false),
  changeTool('delete_body_record', '删除某一天的整条身体记录。调用前必须得到用户明确同意。', { date: changeDate }, ['date'], true),
  changeTool('save_template', '新建训练计划；已有同名计划时整体替换它的动作和组。', {
    name: { type: 'string', minLength: 1, maxLength: 30, description: '计划名称，同名即替换。' },
    restSeconds: { type: 'integer', minimum: 0, maximum: 900, description: '默认组间休息秒数。新计划默认 90，替换时不给则保持原值。' },
    exercises: changeExercises,
  }, ['name', 'exercises'], true),
  changeTool('delete_template', '按名称删除训练计划。调用前必须得到用户明确同意。', {
    name: { type: 'string', minLength: 1, maxLength: 30 },
  }, ['name'], true),
  changeTool('set_exercise_note', '设置某个动作的置顶备注（每次练这个动作时显示），text 为空字符串时清除。', {
    name: changeExerciseName, key: changeExerciseKey, text: { type: 'string', maxLength: 200 },
  }, ['text'], true),
  {
    name: 'list_changes', description: '查看最近通过 ChatGPT 提交的改动，以及它们是否已写入手机。',
    inputSchema: { type: 'object', additionalProperties: false, required: [], properties: {
      limit: { type: 'integer', minimum: 1, maximum: 50, default: 20 },
    } },
    annotations: { readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false },
  },
];

function changeBad(path, detail) {
  throw new ToolError('INVALID_ARGUMENTS', (path || '参数') + ' ' + detail);
}

function changeCheck(value, schema, path) {
  if (schema.type === 'object') {
    if (!object(value)) changeBad(path, '应为对象。');
    for (const key of schema.required ?? []) if (!Object.hasOwn(value, key)) changeBad(path ? path + '.' + key : key, '必填。');
    for (const [key, child] of Object.entries(value)) {
      if (!Object.hasOwn(schema.properties, key)) changeBad(path ? path + '.' + key : key, '是未知参数。');
      changeCheck(child, schema.properties[key], path ? path + '.' + key : key);
    }
  } else if (schema.type === 'array') {
    if (!Array.isArray(value) || value.length < (schema.minItems ?? 0) || value.length > (schema.maxItems ?? Infinity)) {
      changeBad(path, '数量应为 ' + (schema.minItems ?? 0) + '–' + schema.maxItems + ' 个。');
    }
    value.forEach((item, i) => changeCheck(item, schema.items, path + '[' + i + ']'));
  } else if (schema.type === 'string') {
    if (typeof value !== 'string' || value.length < (schema.minLength ?? 0) || value.length > (schema.maxLength ?? 128) ||
        (schema.pattern && !new RegExp(schema.pattern).test(value)) || (schema.enum && !schema.enum.includes(value))) {
      changeBad(path, '格式无效。');
    }
  } else {
    const ok = schema.type === 'integer' ? Number.isSafeInteger(value) : typeof value === 'number' && Number.isFinite(value);
    if (!ok || value < schema.minimum || value > schema.maximum) changeBad(path, '应在 ' + schema.minimum + '–' + schema.maximum + ' 之间。');
  }
}

function changeTime(date, start, path) {
  const [year, month, day] = date.split('-').map(Number);
  const [hour, minute] = (start ?? '19:00').split(':').map(Number);
  const at = new ShanghaiDate(year, month - 1, day, hour, minute).getTime();
  const check = new ShanghaiDate(at);
  if (check.getFullYear() !== year || check.getMonth() !== month - 1 || check.getDate() !== day) changeBad(path, '不是真实存在的日期。');
  return at;
}

function changeClock(at) {
  const time = new ShanghaiDate(at);
  return String(time.getHours()).padStart(2, '0') + ':' + String(time.getMinutes()).padStart(2, '0');
}

function changeNormalized(name) {
  return String(name).trim().normalize('NFKC').toLowerCase().replace(/\s+/g, '');
}

/** Catalog exercises plus the names this user's history uses for them. */
function changeExerciseIndex(backup) {
  const index = new Map();
  for (const entry of catalog.exercises) index.set(entry.k, { key: entry.k, name: entry.n, aliases: [entry.n, entry.en] });
  for (const workout of backup?.history ?? []) {
    for (const move of (workout.kept ?? []).concat(workout.moves ?? [])) {
      const item = index.get(move.key) ?? { key: move.key, name: move.name, aliases: [] };
      item.aliases.push(move.name);
      index.set(move.key, item);
    }
  }
  return index;
}

function changeResolve(spec, index, path) {
  if (spec.key) {
    const item = index.get(catalog.legacy[spec.key] ?? spec.key);
    if (!item) throw new ToolError('EXERCISE_NOT_FOUND', path + ' 的动作键 ' + spec.key + ' 不存在。');
    return item;
  }
  if (!spec.name) changeBad(path, '需要动作名称 name 或动作键 key。');
  const query = changeNormalized(spec.name);
  const exact = [], partial = [];
  for (const item of index.values()) {
    const names = item.aliases.filter(Boolean).map(changeNormalized);
    if (names.includes(query)) exact.push(item);
    else if (names.some(name => name.includes(query))) partial.push(item);
  }
  const primary = exact.filter(item => changeNormalized(item.name) === query);
  if (exact.length === 1) return exact[0];
  if (primary.length === 1) return primary[0];
  const options = (exact.length ? exact : partial).slice(0, 8).map(item => item.name + '（' + item.key + '）');
  throw new ToolError(exact.length ? 'EXERCISE_AMBIGUOUS' : 'EXERCISE_NOT_FOUND',
    '「' + spec.name + '」' + (exact.length ? '对应多个动作' : '不在动作库里') +
    (options.length ? '。可选：' + options.join('、') + '。请确认后用 key 指定。' : '。请换个常见叫法，或先用 get_exercise_history 查找。'));
}

/** Exercises in the phone's format: rows are [id, weight×10, reps, done(, type)]. Workouts keep types and RPE in marks. */
function changeMoves(exercises, index, forTemplate) {
  let id = 1;
  const moves = [], marks = {};
  exercises.forEach((exercise, i) => {
    const item = changeResolve(exercise, index, 'exercises[' + i + ']');
    const sets = exercise.sets.map((set, j) => {
      const type = CHANGE_SET_TYPES.includes(set.type) ? set.type : null;
      if (set.rpe !== undefined && set.rpe * 2 !== Math.round(set.rpe * 2)) changeBad('exercises[' + i + '].sets[' + j + '].rpe', '步长为 0.5。');
      const weight = Math.round(set.weightKg * 10);
      if (forTemplate) return type ? [0, weight, set.reps, 0, type] : [0, weight, set.reps, 0];
      const mark = {};
      if (type) mark.t = type;
      if (set.rpe !== undefined) mark.rpe = set.rpe;
      if (Object.keys(mark).length) marks[id] = mark;
      return [id++, weight, set.reps, 1];
    });
    moves.push({ key: item.key, name: item.name, sets });
  });
  return { moves, marks, sets: moves.reduce((sum, move) => sum + move.sets.length, 0) };
}

async function changePending(db) {
  const { results } = await db.prepare("SELECT op FROM gangji_changes WHERE status = 'pending' ORDER BY seq").all();
  return results.map(row => JSON.parse(row.op));
}

/** A workout from the snapshot, or one still waiting in the queue. */
function changeWorkout(backup, pending, session) {
  const stored = backup?.history?.find(workout => workout.session === session);
  if (stored) return stored;
  const queued = pending.filter(op => op.type === 'addWorkout' && op.workout.session === session).at(-1);
  if (queued && !pending.some(op => op.type === 'deleteWorkout' && op.session === session)) return queued.workout;
  throw new ToolError('WORKOUT_NOT_FOUND', '找不到该训练，请先用 list_workouts 获取 session。');
}

function changeNotFuture(at, now, path) {
  if (at > now + 10 * 60_000) changeBad(path, '不能是未来的时间。');
}

function changeLabel(at, name) {
  return stats.dayKey(at) + ' ' + changeClock(at) + '「' + name + '」';
}

async function changeBuild(name, args, backup, pending, now) {
  const index = changeExerciseIndex(backup);
  switch (name) {
    case 'add_workout': {
      const startedAt = changeTime(args.date, args.start, 'date');
      changeNotFuture(startedAt, now, 'date');
      const { moves, marks, sets } = changeMoves(args.exercises, index, false);
      const title = (args.name ?? '补录训练').trim() || '补录训练';
      const workout = {
        epoch: crypto.randomUUID(), rev: 1, session: 'gpt-' + crypto.randomUUID(), name: title,
        startedAt, endedAt: startedAt + (args.minutes ?? 60) * 60_000, restSeconds: 90,
        moves, kept: [], marks, notes: {}, nextId: sets + 1,
      };
      return [{ type: 'addWorkout', workout }, '补录训练 · ' + changeLabel(startedAt, title) + ' · ' + moves.length + ' 个动作 ' + sets + ' 组',
        { session: workout.session }];
    }
    case 'update_workout': {
      const base = changeWorkout(backup, pending, args.session);
      if (Object.keys(args).length === 1) changeBad('', '至少需要修改一项。');
      const op = { type: 'editWorkout', session: args.session };
      const parts = [];
      if (args.date || args.start || args.minutes) {
        const duration = args.minutes ?? Math.max(1, Math.round((base.endedAt - base.startedAt) / 60_000));
        const startedAt = args.date || args.start
          ? changeTime(args.date ?? stats.dayKey(base.startedAt), args.start ?? changeClock(base.startedAt), 'date')
          : base.startedAt;
        changeNotFuture(startedAt, now, 'date');
        Object.assign(op, { startedAt, endedAt: startedAt + duration * 60_000 });
        parts.push('时间改为 ' + stats.dayKey(startedAt) + ' ' + changeClock(startedAt) + '，' + duration + ' 分钟');
      }
      if (args.name) { op.name = args.name.trim(); parts.push('名称改为「' + op.name + '」'); }
      if (args.exercises) {
        const { moves, marks, sets } = changeMoves(args.exercises, index, false);
        Object.assign(op, { moves, marks });
        parts.push('动作改为 ' + moves.length + ' 个 ' + sets + ' 组');
      }
      return [op, '修改训练 · ' + changeLabel(base.startedAt, base.name) + ' · ' + parts.join('，')];
    }
    case 'delete_workout': {
      const base = changeWorkout(backup, pending, args.session);
      return [{ type: 'deleteWorkout', session: args.session }, '删除训练 · ' + changeLabel(base.startedAt, base.name)];
    }
    case 'save_body_record': {
      changeTime(args.date, '00:00', 'date');
      changeNotFuture(changeTime(args.date, '00:00', 'date'), now, 'date');
      const values = {}, parts = [];
      for (const [field, [key, min, , label, unit]] of Object.entries(CHANGE_BODY)) {
        if (!Object.hasOwn(args, field)) continue;
        const value = Math.round(args[field] * 10) / 10;
        if (value !== 0 && value < min) changeBad(field, '应在 ' + min + '–' + CHANGE_BODY[field][2] + ' 之间，或填 0 清除。');
        values[key] = value;
        parts.push(value ? label + ' ' + value + unit : '清除' + label);
      }
      if (!parts.length) changeBad('', '至少需要一项身体数据。');
      return [{ type: 'saveBody', day: args.date, values }, '身体记录 · ' + args.date + ' · ' + parts.join('、')];
    }
    case 'delete_body_record': {
      changeTime(args.date, '00:00', 'date');
      return [{ type: 'deleteBody', day: args.date }, '删除身体记录 · ' + args.date];
    }
    case 'save_template': {
      const title = args.name.trim();
      if (!title) changeBad('name', '不能为空。');
      const { moves } = changeMoves(args.exercises, index, true);
      const exists = (backup?.templates ?? []).some(plan => plan.name === title);
      return [{ type: 'saveTemplate', name: title, restSeconds: args.restSeconds ?? null, moves },
        (exists ? '替换计划' : '新建计划') + ' ·「' + title + '」· ' + moves.length + ' 个动作'];
    }
    case 'delete_template': {
      const title = args.name.trim();
      const known = (backup?.templates ?? []).some(plan => plan.name === title) ||
        pending.some(op => op.type === 'saveTemplate' && op.name === title);
      if (!known) throw new ToolError('TEMPLATE_NOT_FOUND', '找不到名为「' + title + '」的训练计划。');
      return [{ type: 'deleteTemplate', name: title }, '删除计划 ·「' + title + '」'];
    }
    case 'set_exercise_note': {
      const item = changeResolve(args, index, '动作');
      const text = args.text.trim();
      return [{ type: 'pinNote', key: item.key, name: item.name, text }, (text ? '置顶备注 · ' : '清除置顶备注 · ') + item.name];
    }
  }
}

async function changeList(db, limit = 20) {
  const { results } = await db.prepare(
    'SELECT id, created_at AS createdAt, summary, status, message, settled_at AS settledAt FROM gangji_changes ORDER BY seq DESC LIMIT ?',
  ).bind(limit).all();
  return {
    changes: results.map(row => ({
      id: row.id, createdAt: new Date(row.createdAt).toISOString(), summary: row.summary, status: row.status,
      statusText: CHANGE_STATUS[row.status], ...(row.message ? { message: row.message } : {}),
      ...(row.settledAt ? { settledAt: new Date(row.settledAt).toISOString() } : {}),
    })),
  };
}

async function changePendingCount(db) {
  return (await db.prepare("SELECT COUNT(*) AS n FROM gangji_changes WHERE status = 'pending'").first()).n;
}

async function callWriteTool(db, name, args, backup, now = Date.now()) {
  const spec = writeTools.find(tool => tool.name === name);
  changeCheck(args, spec.inputSchema, '');
  if (name === 'list_changes') return changeList(db, args.limit ?? 20);
  if (name === 'set_exercise_note' && Boolean(args.key) === Boolean(args.name)) changeBad('', '请提供一个动作名称 name 或动作键 key。');
  const pending = await changePending(db);
  if (pending.length >= CHANGE_PENDING_LIMIT) {
    throw new ToolError('QUEUE_FULL', '已有 ' + pending.length + ' 条改动等待手机同步，请先打开杠迹完成同步。');
  }
  const [op, summary, extra = {}] = await changeBuild(name, args, backup, pending, now);
  const id = crypto.randomUUID();
  await db.prepare('INSERT INTO gangji_changes (id, created_at, op, summary) VALUES (?, ?, ?, ?)')
    .bind(id, now, JSON.stringify({ id, createdAt: now, ...op }), summary).run();
  return { id, status: 'pending', statusText: CHANGE_STATUS.pending, summary, ...extra, note: CHANGE_NOTE };
}

/** GET: the changes waiting for the phone. POST {results:[{id, status, message?}]}: what the phone did with them. */
async function handleChanges(request, db) {
  if (request.method === 'GET') {
    const { results } = await db.prepare("SELECT op FROM gangji_changes WHERE status = 'pending' ORDER BY seq LIMIT ?")
      .bind(CHANGE_PULL).all();
    return json({ ok: true, changes: results.map(row => JSON.parse(row.op)) });
  }
  if (request.method !== 'POST') throw new SyncError('method_not_allowed');
  if (!/^application\/json\b/i.test(request.headers.get('Content-Type') ?? '')) throw new SyncError('unsupported_encoding');
  const chunks = [];
  await readChunks(request.body, 64 * 1024, chunk => chunks.push(chunk));
  let body;
  try { body = JSON.parse(await new Blob(chunks).text()); } catch { throw new SyncError('invalid_backup'); }
  const results = body?.results;
  if (!Array.isArray(results) || results.length > CHANGE_PENDING_LIMIT || !results.every(item => object(item) &&
      typeof item.id === 'string' && item.id.length <= 64 && ['applied', 'failed', 'undone'].includes(item.status) &&
      (item.message === undefined || (typeof item.message === 'string' && item.message.length <= 200)))) {
    throw new SyncError('invalid_backup');
  }
  const now = Date.now();
  const steps = results.map(item => db.prepare(
    'UPDATE gangji_changes SET status = ?, message = ?, settled_at = ? WHERE id = ? AND ' +
    (item.status === 'undone' ? "status IN ('pending', 'applied')" : "status IN ('pending', 'failed')"),
  ).bind(item.status, item.message ?? null, now, item.id));
  steps.push(db.prepare(
    "DELETE FROM gangji_changes WHERE status <> 'pending' AND seq NOT IN " +
    "(SELECT seq FROM gangji_changes WHERE status <> 'pending' ORDER BY seq DESC LIMIT ?)",
  ).bind(CHANGE_KEEP));
  await db.batch(steps);
  return json({ ok: true });
}
