const stats = require('./vendor/stats.js');
const format = require('./format.cjs');
const v1 = require('./vendor/catalog-v1.json');
const currentCatalog = require('./vendor/catalog.json');
const { loadBackup, ToolError, object } = require('./backup.cjs');

const MAX_RESULTS = 50;
const DATE_PATTERN = '^[0-9]{4}-[0-9]{2}-[0-9]{2}$';
const date = { type: 'string', pattern: DATE_PATTERN, description: '本地日期 YYYY-MM-DD，含当日。' };
const queryWindow = { from: date, to: date, limit: { type: 'integer', minimum: 1, maximum: MAX_RESULTS, default: MAX_RESULTS } };
const token = { type: 'string', minLength: 1, maxLength: 128 };
const hints = { readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false };

// A request-local index keeps custom names and body parts out of other snapshots.
function exerciseMap(source, backup) {
  const catalog = Object.create(null);
  for (const ex of [...(source.retired || []), ...source.exercises]) catalog[ex.k] = ex;
  for (const [old,k] of Object.entries(source.legacy)) catalog[old] = catalog[k];
  for (const {k,n,p} of format.customExercises(backup)) catalog[k] = {k,n,p,custom:true};
  return catalog;
}

function tool(name, description, properties, required = []) {
  return { name, description, inputSchema: { type: 'object', properties, required, additionalProperties: false },
    annotations: hints };
}

const tools = [
  tool('get_overview', '查看杠迹训练的数据范围、次数、最近训练和本周、本月概况。', {}),
  tool('list_workouts', '按时间倒序列出训练，返回供详情工具使用的 session。', queryWindow),
  tool('get_workout', '查看一次训练的逐组明细和 RPE。组数较多时用 nextOffset 继续。', {
    session: token, offset: { type: 'integer', minimum: 0, maximum: Number.MAX_SAFE_INTEGER, default: 0 },
  }, ['session']),
  tool('get_exercise_history', '按动作名称或动作键查询进步、1–12RM 和置顶备注。名称含糊时返回候选。', {
    name: token, key: token, ...queryWindow,
  }),
  tool('get_period_stats', '查看部位组数、周期总量及上一周期同期对比。', {
    period: { type: 'string', enum: ['week', 'month', 'year', 'all'], default: 'week' },
  }),
  tool('get_body_records', '仅在用户明确请求身体记录时调用，按日期倒序返回身高、体重等。', queryWindow),
];

function badArguments(message) {
  throw new ToolError('INVALID_ARGUMENTS', message);
}

function validateArguments(args, schema) {
  if (!object(args) || schema.required.some(key => !Object.hasOwn(args, key))) {
    badArguments('缺少工具必填参数。');
  }
  for (const [key, value] of Object.entries(args)) {
    if (!Object.hasOwn(schema.properties, key)) badArguments('工具收到未知参数。');
    const spec = schema.properties[key];
    if (spec.type === 'integer') {
      if (!Number.isSafeInteger(value) || value < spec.minimum || value > spec.maximum) {
        badArguments('limit 应为 1–50 的整数，offset 应为非负整数。');
      }
    } else if (typeof value !== 'string' || !value.trim() || value.length > (spec.maxLength ?? 128) ||
        (spec.pattern && !new RegExp(spec.pattern).test(value)) || (spec.enum && !spec.enum.includes(value))) {
      badArguments('参数无效。日期使用 YYYY-MM-DD，period 只能为 week、month、year 或 all。');
    }
  }
}

function dateAt(value) {
  const [year, month, day] = value.split('-').map(Number);
  const result = new Date(0);
  result.setFullYear(year, month - 1, day);
  result.setHours(0, 0, 0, 0);
  if (result.getFullYear() !== year || result.getMonth() !== month - 1 || result.getDate() !== day) {
    badArguments('请使用真实存在的本地日期。');
  }
  return result;
}

function workoutsIn(history, { from, to }) {
  const start = from ? dateAt(from).getTime() : -Infinity;
  const last = to ? dateAt(to) : null;
  const end = last ? last.setDate(last.getDate() + 1) : Infinity;
  return history.filter(workout => workout.startedAt >= start && workout.startedAt < end);
}

function summaries(list, limit, map) {
  const truncated = list.length > limit;
  return {
    total: list.length, items: list.slice(0, limit).map(map), truncated,
    ...(truncated ? { hint: '结果已截断，可以缩小 from/to 日期范围。' } : {}),
  };
}

function groups(workout) {
  return (workout.kept || []).concat(workout.moves);
}

function workoutInfo(workout, catalog) {
  const result = stats.summary(workout, catalog);
  return {
    session: result.session, name: result.name, date: stats.dayKey(result.startedAt),
    startedAt: result.startedAt, endedAt: result.endedAt, durationMs: result.duration,
    volumeKg: result.volume, sets: result.sets,
  };
}

function overview(backup, now, catalog) {
  const { history, exportedAt } = backup;
  const first = history.at(-1), last = history[0];
  function count(kind) {
    const { workouts, volume, sets } = stats.period(history, kind, now, catalog).current;
    return { workouts, volumeKg: volume, sets };
  }
  return {
    exportedAt, timeZone: Intl.DateTimeFormat().resolvedOptions().timeZone,
    dataRange: first ? { from: stats.dayKey(first.startedAt), to: stats.dayKey(last.startedAt) } : null,
    workouts: history.length, latestWorkout: last ? workoutInfo(last, catalog) : null,
    week: count('week'), month: count('month'),
  };
}

function listWorkouts(history, args, catalog) {
  return summaries(workoutsIn(history, args), args.limit ?? MAX_RESULTS, workout => {
    const moves = groups(workout);
    const exercises = new Map(moves.map(({ key, name }) => [key, { key, name }]));
    return {
      ...workoutInfo(workout, catalog), exercises: [...exercises.values()].slice(0, MAX_RESULTS),
      exercisesTruncated: exercises.size > MAX_RESULTS,
    };
  });
}

function workoutDetail(workout, offset = 0, catalog) {
  const detail = groups(workout).flatMap((move, groupIndex) => move.sets.map((row, index) => {
    const { key, name } = move;
    const [id, , , done] = row;
    const mark = workout.marks?.[id];
    return {
      groupIndex: groupIndex + 1, setIndex: index + 1, key, name, id, ...format.metadata(move), ...format.setValues(move, row, mark), done: done === 1,
      type: ['warmup', 'drop', 'failure'].includes(mark?.t) ? mark.t : null,
      rpe: Number.isFinite(mark?.rpe) && mark.rpe > 0 ? mark.rpe : null,
    };
  }));
  const nextOffset = offset + MAX_RESULTS < detail.length ? offset + MAX_RESULTS : null;
  return {
    ...workoutInfo(workout, catalog), totalSetRows: detail.length, offset, nextOffset, truncated: nextOffset !== null,
    rows: detail.slice(offset, offset + MAX_RESULTS),
    ...(nextOffset !== null ? { hint: '组明细已截断，可以使用 nextOffset 继续查询。' } : {}),
  };
}

function normalized(name) {
  return name.trim().normalize('NFKC').toLowerCase();
}

function exerciseMatches(history, notes, args, catalog) {
  const entries = new Map();
  for (const workout of history) {
    for (const { key, name } of groups(workout)) {
      const item = entries.get(key) || { key, name, names: new Set() };
      item.names.add(normalized(name));
      entries.set(key, item);
    }
  }
  for (const [key, note] of Object.entries(notes)) {
    if (!entries.has(key) && typeof note === 'string') {
      const name = catalog[key]?.n || key;
      entries.set(key, { key, name, names: new Set([normalized(name)]) });
    }
  }
  for (const item of entries.values()) {
    if (catalog[item.key]?.custom) item.name = catalog[item.key].n;
  }
  if (args.key) {
    const key = normalized(args.key);
    const entry = entries.get(key);
    return entry ? [entry] : [];
  }
  const query = normalized(args.name);
  const exactKey = entries.get(query);
  if (exactKey) return [exactKey];
  const exact = [], partial = [];
  for (const item of entries.values()) {
    const aliases = [...item.names, catalog[item.key]?.n, catalog[item.key]?.en].filter(Boolean).map(normalized);
    if (aliases.includes(query)) exact.push(item);
    else if (aliases.some(name => name.includes(query))) partial.push(item);
  }
  // Reusing the pre-rename name must select the new exercise, not its namesake.
  const primary = exact.filter(item => normalized(catalog[item.key]?.n || item.name) === query);
  if (!primary.length && Object.values(catalog).some(e => e?.custom && normalized(e.n) === query)) return [];
  return primary.length ? primary : exact.length ? exact : partial;
}

function repMaxTo12(record, history) {
  // Android reports selected thresholds. Fill the three missing thresholds with its same "at least n reps" rule.
  const repMax = Object.fromEntries(Array.from({ length: 12 }, (_, i) => [i + 1, record?.repMax[i + 1] ?? null]));
  const missing = [7, 9, 11];
  for (const workout of history) {
    for (const set of stats.working(workout)) {
      for (const reps of missing) {
        if (set.log === 'weight_reps' && set.reps >= reps && set.weight > (repMax[reps]?.value ?? 0)) {
          repMax[reps] = { value: set.weight, reps: set.reps, session: workout.session, date: workout.startedAt };
        }
      }
    }
  }
  return repMax;
}

function exerciseHistory(backup, args, catalog, legacy) {
  const notes = object(backup.personal.notes) ? backup.personal.notes : {};
  const keyOf = k => backup.version === 2 && Object.hasOwn(legacy,k) ? legacy[k] : k;
  const lookup = backup.history.map(w => ({ ...w, kept: [], moves: groups(w).map(m => ({...m, key:keyOf(m.key)})) }));
  const noteKeys = new Map(Object.keys(notes).map(k => [keyOf(k),k]));
  const matches = exerciseMatches(lookup, Object.fromEntries(noteKeys), args.key ? {...args,key:keyOf(args.key)} : args, catalog);
  if (!matches.length) throw new ToolError('EXERCISE_NOT_FOUND', '找不到该动作的训练记录或置顶备注。');
  if (matches.length > 1) {
    return { ambiguous: true, candidates: summaries(matches, MAX_RESULTS, ({ key, name }) => ({ key, name })),
      hint: '匹配到多个动作，请使用其中一个动作的 key 继续查询。' };
  }
  const [{ key, name }] = matches;
  // Give stats.js only the selected exercise, retaining set ids and the workout's marks.
  const history = workoutsIn(lookup, args).reverse().flatMap(workout => {
    const moves = groups(workout).filter(move => move.key === key);
    return moves.length ? [{ ...workout, moves, kept: [] }] : [];
  });
  const { points, records } = stats.exerciseHistory(history, key);
  return {
    key, name, pinnedNote: notes[key] ?? notes[noteKeys.get(key)] ?? null,
    maxWeight: records?.maxWeight ?? null, estimated1RM: records?.e1rm ?? null, bestSet: records?.bestSet ?? null,
    repMax: repMaxTo12(records, history),
    workouts: summaries(points.reverse(), args.limit ?? MAX_RESULTS, point => ({
      session: point.session, date: stats.dayKey(point.date), startedAt: point.date, sets: point.sets,
      reps: point.reps, volumeKg: point.volume,
      ...(point.log !== 'weight_reps' ? {log:point.log} : {}),
      ...(point.duration ? {durationSeconds:point.duration} : {}),
      ...(point.distance ? {distanceMeters:point.distance} : {}),
      top: format.timed(point.log) ? {weight:point.top.weight, durationSeconds:point.top.reps} : point.top,
      estimated1RMKg: point.e1rm || null,
    })),
  };
}

function periodStats(history, kind, now, catalog) {
  const { start, end, current, previous, sameSpan, change, changeSameSpan } = stats.period(history, kind, now, catalog);
  const project = total => {
    if (!total) return null;
    const { volume, duration, ...counts } = total;
    return { ...counts, volumeKg: volume, durationMs: duration };
  };
  return {
    period: kind, timeZone: Intl.DateTimeFormat().resolvedOptions().timeZone,
    from: start === undefined ? null : stats.dayKey(start),
    toExclusive: end === undefined ? null : stats.dayKey(end),
    current: project(current), previous: project(previous), sameSpan: project(sameSpan),
    change: change ?? null, changeSameSpan: changeSameSpan ?? null,
  };
}

const measurementFields = {
  height: 'heightCm', weight: 'weightKg', bodyFat: 'bodyFatPercent', skeletalMuscle: 'skeletalMuscleKg',
  chest: 'chestCm', waist: 'waistCm', hip: 'hipCm', arm: 'armCm', thigh: 'thighCm',
};

function bodyRecords(personal, args) {
  const list = Array.isArray(personal.measurements) ? personal.measurements : [];
  const matches = list.filter(entry => entry && typeof entry.day === 'string' &&
    new RegExp(DATE_PATTERN).test(entry.day) && (!args.from || entry.day >= args.from) && (!args.to || entry.day <= args.to));
  matches.sort((a, b) => b.day.localeCompare(a.day));
  return summaries(matches, args.limit ?? MAX_RESULTS, entry => {
    const measurement = { date: entry.day };
    for (const [key, field] of Object.entries(measurementFields)) {
      if (Number.isFinite(entry[key]) && entry[key] > 0) measurement[field] = Math.round(entry[key] * 10) / 10;
    }
    return measurement;
  });
}

async function callTool(name, args, { now = Date.now(), ...config } = {}) {
  const spec = tools.find(tool => tool.name === name);
  if (!spec) throw new ToolError('UNKNOWN_TOOL', '工具不存在。');
  validateArguments(args, spec.inputSchema);
  if (args.from) dateAt(args.from);
  if (args.to) dateAt(args.to);
  if (args.from && args.to && args.from > args.to) badArguments('from 必须早于或等于 to。');
  if (name === 'get_exercise_history' && Boolean(args.key) === Boolean(args.name)) {
    badArguments('请提供一个动作名称 name 或动作键 key。');
  }

  const backup = await loadBackup(config);
  // One backup per synchronous query, shared stats module also used by the Android phone.
  const source = format.catalogFor(backup, currentCatalog, v1);
  const legacy = backup.version === 2 ? source.legacy : {};
  const catalog = exerciseMap(source, backup);
  stats.setAliases(legacy);
  const original = backup.history.slice().sort((a, b) => b.startedAt - a.startedAt);
  // Keep the unmodified move names for historical alias searches.
  if (name === 'get_exercise_history') return exerciseHistory(backup, args, catalog, legacy);
  const currentMove = move => {
    const key = stats.canonicalKey(move.key);
    return {...move, key, name: catalog[key]?.custom ? catalog[key].n : move.name};
  };
  const history = original.map(w => ({...w, moves:w.moves.map(currentMove), kept:w.kept?.map(currentMove)}));
  switch (name) {
    case 'get_overview': return overview({...backup,history}, now, catalog);
    case 'list_workouts': return listWorkouts(history, args, catalog);
    case 'get_workout': {
      const workout = history.find(entry => entry.session === args.session);
      if (!workout) throw new ToolError('WORKOUT_NOT_FOUND', '找不到该训练，请从 list_workouts 获取 session。');
      return workoutDetail(workout, args.offset, catalog);
    }
    case 'get_period_stats': return periodStats(history, args.period ?? 'week', now, catalog);
    case 'get_body_records': return bodyRecords(backup.personal, args);
  }
}

module.exports = { tools, callTool };
