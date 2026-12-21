// Write tools. ChatGPT queues changes here; the phone pulls them, applies them and reports back (docs/cloud-sync.md).
// The phone stays the source of truth: nothing here edits the stored snapshot.
const CHANGE_PENDING_LIMIT = 200;
const CHANGE_KEEP = 200;
const CHANGE_PULL = 60;
const CHANGE_SET_TYPES = ['warmup', 'drop', 'failure'];
const CHANGE_BODY = {
  heightCm: ['height', 50, 260, '身高', ' cm'],
  weightKg: ['weight', 15, 500, '体重', ' kg'],
  bodyFatPercent: ['bodyFat', 0.1, 100, '体脂率', '%'],
  skeletalMuscleKg: ['skeletalMuscle', 0.1, 300, '骨骼肌', ' kg'],
  chestCm: ['chest', 20, 300, '胸围', ' cm'],
  waistCm: ['waist', 20, 300, '腰围', ' cm'],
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
const changeExerciseKey = { type: 'string', pattern: '^[a-z][a-z0-9_-]{0,63}$', description: '动作键。名称有歧义时，用候选里的 key。' };
const changeSets = {
  type: 'array', minItems: 1, maxItems: 30, items: {
    type: 'object', additionalProperties: false, required: ['weightKg'], properties: {
      weightKg: { type: 'number', minimum: 0, maximum: 500, description: '重量 kg，自重填 0，精确到 0.1。' },
      reps: { type: 'integer', minimum: 0, maximum: 999, description: '次数类动作必填' },
      durationSeconds: { type: 'integer', minimum: 0, maximum: 86400 },
      distanceMeters: { type: 'integer', minimum: 0, maximum: 500000 },
      side: { type: 'string', enum: ['L', 'R'] },
      type: { type: 'string', enum: ['normal', 'warmup', 'drop', 'failure'], description: '组类型，默认 normal（正式组）。' },
      rpe: { type: 'number', minimum: 6, maximum: 10, description: '可选，6–10，步长 0.5。' },
    },
  },
};
const changeExercises = {
  type: 'array', minItems: 1, maxItems: 24,
  description: '按训练顺序列出动作，每个动作给 name 或 key。名称和动作库不完全一样时，先用 search_exercises 查到最贴近的动作，直接用它的 key；动作库里没有相近动作时设 custom: true。',
  items: {
    type: 'object', additionalProperties: false, required: ['sets'],
    properties: {
      name: changeExerciseName, key: changeExerciseKey,
      storedKey: {...changeExerciseKey, description:'编辑同一动作的多条旧记录时原样传回。新动作省略。'},
      log: { type:'string', enum:['weight_reps','reps','assisted_reps','bw_reps','time','weight_time','distance_time','weight_distance'] },
      load: { type:'string', enum:['total','per_hand','one','added','assist','none'] },
      sides: { type:'string', enum:['single','alternating','both'] },
      custom: { type: 'boolean', description: '动作库里没有相近动作时设为 true，按 name 记为自定义动作（部位统计归入「其他」）。只在 search_exercises 的结果里确实没有同一个动作时使用。' },
      sets: changeSets,
    },
  },
};
const changeDryRun = { type: 'boolean', description: '为 true 时只校验并返回动作匹配结果，不提交。批量补录前建议先用它核对。' };
const changeBodyProperties = Object.fromEntries(Object.entries(CHANGE_BODY).map(([field, [, min, max, label, unit]]) =>
  [field, { type: 'number', minimum: 0, maximum: max, description: label + '（' + unit.trim() + '），' + min + '–' + max + '；填 0 清除该项。' }]));

function changeTool(name, description, properties, required, destructive) {
  return {
    name, description, inputSchema: { type: 'object', properties, required, additionalProperties: false },
    annotations: { readOnlyHint: false, destructiveHint: destructive, idempotentHint: false, openWorldHint: false },
  };
}

const writeTools = [
  {
    name: 'search_exercises',
    description: '在当前版本动作库和用户练过的动作里按名称或编号搜索，返回动作 key、标准名称、部位，以及用户练过几次。' +
      '其他 App 常用简称或不同叫法（如「面拉」「器械坐姿推举」「奥蒂斯起身」），请根据动作本身从结果里自己选最贴近的一个，用它的 key 写入，不必逐个询问用户；' +
      '用户练过的动作优先。写入后在回复里列出「原名 → 杠迹动作」的对应关系。只有几个候选是明显不同的动作、无法判断时才问用户。' +
      '迁移整份记录时用 queries 一次查完所有动作名。',
    inputSchema: { type: 'object', additionalProperties: false, required: [], properties: {
      query: { type: 'string', minLength: 1, maxLength: 64, description: '一个动作名称，中文或英文，如「面拉」「器械坐姿推举」「face pull」。' },
      queries: { type: 'array', minItems: 1, maxItems: 60, items: { type: 'string', minLength: 1, maxLength: 64 },
        description: '一次搜索多个动作名称（与 query 二选一），每个返回前几个候选。' },
      part: { type: 'string', enum: ['胸部', '背部', '下肢', '肩部', '手臂', '核心', '有氧', '其他'], description: '可选，只看某个部位。' },
      limit: { type: 'integer', minimum: 1, maximum: 30, default: 10 },
    } },
    annotations: { readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false },
  },
  changeTool('add_workout', '补录一次已经完成的训练（例如以前没用杠迹记的训练）。写入前先和用户确认日期、动作和每组重量次数。', {
    date: changeDate, start: { ...changeStart, description: '开始时间 HH:MM，默认 19:00。' },
    minutes: { type: 'integer', minimum: 1, maximum: 600, description: '训练时长（分钟），默认 60。' },
    name: { type: 'string', minLength: 1, maxLength: 64, description: '训练名称，如「推日」，默认「补录训练」。' },
    exercises: changeExercises, dryRun: changeDryRun,
  }, ['date', 'exercises'], false),
  changeTool('update_workout', '修改一次训练的日期、时间、时长、名称或动作。给 exercises 时会整体替换这次训练的全部动作和组。', {
    session: changeSession, date: changeDate, start: changeStart,
    minutes: { type: 'integer', minimum: 1, maximum: 600, description: '训练时长（分钟）。' },
    name: { type: 'string', minLength: 1, maxLength: 64 }, exercises: changeExercises, dryRun: changeDryRun,
  }, ['session'], true),
  changeTool('delete_workout', '删除一次训练。调用前必须得到用户明确同意。', { session: changeSession }, ['session'], true),
  changeTool('save_body_record', '新增或修改某一天的身体记录（体重、体脂率、围度等），同一天已有记录时只改给出的项。', {
    date: changeDate, ...changeBodyProperties,
  }, ['date'], false),
  changeTool('delete_body_record', '删除某一天的整条身体记录。调用前必须得到用户明确同意。', { date: changeDate }, ['date'], true),
  {
    name: 'list_templates',
    description: '读取手机上的训练计划（按用户排好的顺序），含每个动作的 key、名称和每组重量、次数、组类型。' +
      '修改计划前先读取：调整动作顺序或组数时，把读到的动作按新顺序整体传给 save_template。',
    inputSchema: { type: 'object', additionalProperties: false, required: [], properties: {
      name: { type: 'string', minLength: 1, maxLength: 30, description: '可选，只看这个计划。' },
    } },
    annotations: { readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false },
  },
  changeTool('save_template', '新建或修改训练计划。给 exercises 时按给出的顺序整体替换动作和组（调整动作顺序也用它）；' +
    '只改名称（newName）或休息时间时可以不给 exercises，动作保持不变。计划在列表里的位置不变。', {
    name: { type: 'string', minLength: 1, maxLength: 30, description: '计划名称。已有同名计划时修改它，否则新建。' },
    newName: { type: 'string', minLength: 1, maxLength: 30, description: '可选，把计划改成这个名称。' },
    restSeconds: { type: 'integer', minimum: 0, maximum: 900, description: '默认组间休息秒数。新计划默认 90，修改时不给则保持原值。' },
    exercises: planExercises(changeExercises), cycle:planCycle, clearCycle:{type:'boolean'}, dryRun: changeDryRun,
  }, ['name'], true),
  changeTool('order_templates', '调整训练计划在列表里的顺序。names 按新顺序列出计划名称，没列出的计划排在后面、保持原来的先后。', {
    names: { type: 'array', minItems: 1, maxItems: 50, items: { type: 'string', minLength: 1, maxLength: 30 },
      description: '计划名称，按希望的顺序排列。' },
  }, ['names'], false),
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
  } else if (schema.type === 'boolean') {
    if (typeof value !== 'boolean') changeBad(path, '应为 true 或 false。');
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

/** Looser form for matching names across apps: no brackets, separators or version marks. */
function changeLoose(name) {
  return changeNormalized(name).replace(/v\.?\d+$/, '').replace(/[()（）\[\]【】{}<>《》_\-－—·・,，.。、/\\|:：;；'"“”‘’!！?？+＋*×]/g, '');
}

// Words other apps use for the same thing. Each pair rewrites part of a name into the catalog's wording.
const CHANGE_SYNONYMS = [
  ['蝴蝶机', '固定器械'], ['器械', '固定器械'], ['固定固定器械', '固定器械'],
  ['反向飞鸟', '反向飞鸟'], ['夹胸', '飞鸟'], ['推举', '肩推'], ['肩上推举', '肩推'], ['抬腿', '举腿'], ['腿部上抬', '举腿'], ['腿上抬', '举腿'],
  ['单边', '单臂'], ['单侧', '单臂'], ['侧拉', '侧平举'], ['侧平拉', '侧平举'], ['起身', '卷腹'], ['抱臂', ''], ['手扶', ''], ['版', ''],
  ['高位下拉', '下拉'], ['史密斯', '史密斯机'], ['史密斯机机', '史密斯机'], ['龙门架', '绳索'], ['拉力器', '绳索'], ['坐姿划船', '坐姿划船'],
  ['腿举', '腿举'], ['倒蹬', '腿举'], ['硬拉', '硬拉'], ['罗马尼亚', '罗马尼亚'], ['二头', '二头'], ['弯举', '弯举'], ['臂屈伸', '臂屈伸'],
];

/** The name as given, without its "_variant" tail, and with other apps' words swapped for the catalog's. */
function changeVariants(name, v2) {
  const base = changeNormalized(name);
  const out = new Map([[changeLoose(base), 1]]);
  const head = base.split(/[_＿]/)[0];
  if (head && head !== base) out.set(changeLoose(head), 0.9);
  for (const [source, weight] of [[base, 0.95], [head, 0.85]]) {
    let swapped = v2 ? source : source.replaceAll('面拉','后三角肌划船（绳把）').replaceAll('facepull','rear delt row');
    for (const [from, to] of CHANGE_SYNONYMS) if (from !== to) swapped = swapped.split(from).join(to);
    const loose = changeLoose(swapped);
    if (loose && !out.has(loose)) out.set(loose, weight);
    // Posture words that one app names and another leaves out.
    const bare = changeLoose(swapped.replace(/坐姿|站姿|站立|仰卧|俯卧|俯身|跪姿/g, ''));
    if (bare.length >= 2 && !out.has(bare)) out.set(bare, weight * 0.88);
  }
  return out;
}

function changeBigrams(text) {
  const out = new Map();
  for (let i = 0; i < text.length - 1; i++) out.set(text.slice(i, i + 2), (out.get(text.slice(i, i + 2)) ?? 0) + 1);
  return out;
}

function changeDice(a, b) {
  if (a.length < 2 || b.length < 2) return 0;
  const x = changeBigrams(a), y = changeBigrams(b);
  let shared = 0;
  for (const [gram, n] of x) shared += Math.min(n, y.get(gram) ?? 0);
  return 2 * shared / (a.length - 1 + b.length - 1);
}

/** 0–100: how well a catalog or history exercise matches a name from the user or another app. */
function changeScore(variants, item) {
  let best = 0;
  for (const alias of item.loose) {
    for (const [query, weight] of variants) {
      if (!query || !alias) continue;
      let score;
      if (alias === query) score = 100;
      else if (alias.includes(query)) score = 62 + 26 * query.length / alias.length;
      else if (query.includes(alias) && alias.length >= 2) score = 48 + 26 * alias.length / query.length;
      else score = 70 * changeDice(query, alias);
      best = Math.max(best, score * weight);
    }
  }
  return Math.min(100, best + Math.min(6, item.uses * 2));
}

function changeSuggest(name, index, limit = 8, part) {
  const byId = index.get(index.keyOf(name.trim()));
  if (byId) return !part || byId.part===part ? [{item:byId,score:100}] : [];
  const variants = changeVariants(name, index.v2);
  return Array.from(index.values())
    .filter(item => !part || item.part === part)
    .map(item => ({ item, score: changeScore(variants, item) }))
    .filter(entry => entry.score >= 28)
    .sort((a, b) => b.score - a.score ||
      Number(changeLoose(b.item.name) === changeLoose(name)) - Number(changeLoose(a.item.name) === changeLoose(name)) ||
      b.item.uses - a.item.uses || a.item.name.length - b.item.name.length)
    .slice(0, limit);
}

function changeSearch(args, backup, pending) {
  if (Boolean(args.query) === Boolean(args.queries)) changeBad('', '请提供 query 或 queries 其中之一。');
  const index = changeExerciseIndex(backup, pending);
  const one = (query, limit) => ({
    query,
    results: changeSuggest(query, index, limit, args.part).map(({ item, score }) => ({
      key: item.key, name: item.name, ...(item.english ? { english: item.english } : {}), part: item.part,
      ...format.metadata(item), ...(item.splitSides ? {splitSides:true} : {}), timesTrained: item.uses,
      ...(item.retired ? {retired:true} : {}), ...(item.custom ? { custom: true } : {}),
      match: score >= 99 ? 'exact' : score >= 60 ? 'close' : 'similar',
    })),
  });
  const note = '从候选里选和原动作最贴近的一个直接用它的 key 写入，写入后告诉用户对应关系；没有相近的动作时写入时设 custom: true。';
  if (args.query) return { ...one(args.query, args.limit ?? 10), note };
  return { searches: args.queries.map(query => one(query, args.limit ?? 5)), note };
}

/** Catalog exercises, the user's own exercises, and the names their history, plans and queued changes use. */
function changeExerciseIndex(backup, pending = []) {
  const index = new Map();
  const source = format.catalogFor(backup, catalog, catalogV1);
  index.v2 = backup?.version === 2;
  index.registry = backup?.app?.exerciseIds === 1 && index.v2;
  index.keyOf = key => Object.hasOwn(source.legacy, key) ? source.legacy[key] : key;
  for (const entry of source.exercises) {
    index.set(entry.k, { key: entry.k, name: entry.n, log:entry.lt, sides:entry.sd, load:entry.ld,
      english: entry.en, part: entry.p || '其他', aliases: [entry.n, entry.en, ...(entry.aliases ?? [])], uses: 0 });
  }
  // Added on the phone (Android 0.4.0+) with a body part and equipment; keys follow changeCustomKey.
  for (const entry of format.customExercises(backup)) {
    if (index.has(entry.k)) continue;
    index.set(entry.k, { key: entry.k, name: entry.n, ...format.metadata(entry), part: typeof entry.p === 'string' ? entry.p : '其他', aliases: [entry.n], uses: 0, custom: true });
  }
  const retired = new Map((source.retired ?? []).map(e=>[e.k,e]));
  // A pinned note can outlive the last session or template using a retired key.
  for (const key of Object.keys(backup?.personal?.notes ?? {})) {
    const past = retired.get(key);
    if (past) index.set(key,{key,name:past.n,part:past.p,aliases:[past.n,past.en],uses:0,retired:true});
  }
  const add = (move, used) => {
    if (!move?.key || !move.name) return;
    const key = index.keyOf(move.key);
    const past = retired.get(key);
    const item = index.get(key) ?? {key, name:move.name, ...format.metadata(move), part:past?.p || '其他',
      aliases:past ? [past.n,past.en] : [], uses:0, retired:!!past, custom:!past && key.startsWith('cx_')};
    item.aliases.push(move.name);
    if (used) item.uses++;
    index.set(key, item);
  };
  for (const workout of backup?.history ?? []) {
    const keys = new Set();
    for (const move of (workout.kept ?? []).concat(workout.moves ?? [])) { add(move, !keys.has(index.keyOf(move.key))); keys.add(index.keyOf(move.key)); }
  }
  for (const plan of backup?.templates ?? []) for (const move of plan.moves ?? []) add(move, false);
  for (const op of pending) {
    if (op.type==='trainingSetting' && op.field==='custom' && op.value) {
      const {k,n,p} = op.value;
      index.set(k,{key:k,name:n,part:p,aliases:[n,...(index.get(k)?.aliases ?? [])],uses:index.get(k)?.uses ?? 0,custom:true,...format.metadata(op.value)});
    }
    for (const move of op.workout?.moves ?? op.moves ?? []) add(move, false);
  }
  const prefs = new Map(Object.entries(backup?.personal?.exercisePrefs ?? {}));
  for (const op of pending) if (op.type==='trainingSetting' && op.field==='exercisePref') {
    if (op.value) prefs.set(op.key,op.value);
    else prefs.delete(op.key);
  }
  // Prefer a stored current key to older aliases (the phone's storedKey rule).
  const defaults = new Map();
  for (const [id,pref] of prefs) {
    const key = index.keyOf(id);
    if (key===id || !defaults.has(key)) defaults.set(key,pref);
  }
  for (const item of index.values()) {
    item.loose = Array.from(new Set(item.aliases.filter(Boolean).map(changeLoose)));
    const pref = index.v2 && defaults.get(item.key);
    if (!pref) continue;
    if (['total','one','per_hand'].includes(pref.load) &&
        ['weight_reps','weight_time','weight_distance'].includes(item.log ?? 'weight_reps')) item.load = pref.load;
    if (item.sides==='single' && pref.splitSides===true) item.splitSides=true;
  }
  return index;
}

// Plans: the phone's list as last synced, and what queued changes will do to it.

/** Android versionCode from which the phone renames plans, keeps their exercises and orders them. */
const CHANGE_PHONE_TEMPLATES = 18;

function changePhoneSupports(backup, what) {
  if ((Number(backup?.app?.code) || 0) < CHANGE_PHONE_TEMPLATES) {
    throw new ToolError('PHONE_UPDATE_REQUIRED', '手机上的杠迹版本过旧，不支持' + what + '。请先把杠迹更新到 0.3.6 或更高，' +
      '或者改为用 save_template 给出完整的 exercises。');
  }
}

// Resolve the plan as the phone will see it, including pending renames and edits.
function changeTemplate(title, backup, pending) {
  const plans = new Map((backup?.templates ?? []).map(p => [p.name,p]));
  for (const op of pending) {
    if (op.type === 'deleteTemplate') plans.delete(op.name);
    if (op.type !== 'saveTemplate') continue;
    const prior = plans.get(op.name);
    plans.delete(op.name);
    plans.set(op.newName || op.name, {moves:op.moves ?? prior?.moves, cycle:op.cycle ?? prior?.cycle});
  }
  return plans.get(title);
}

function changeTemplateMissing(title, backup) {
  const names = (backup?.templates ?? []).map(plan => '「' + plan.name + '」').join('');
  throw new ToolError('TEMPLATE_NOT_FOUND', '找不到名为「' + title + '」的训练计划。' + (names ? '现有计划：' + names + '。' : '手机上还没有训练计划。'));
}

function changeTemplates(args, backup, pending) {
  const index = changeExerciseIndex(backup, pending);
  const plans = (backup?.templates ?? []).map((plan, i) => ({
    order: i + 1, ref:plan.ref, name: plan.name, ...(plan.cycle ? {cycle:plan.cycle} : {}), restSeconds: plan.restSeconds,
    exercises: (plan.moves ?? []).map(move => ({
      ...(index.keyOf(move.key)!==move.key ? {storedKey:move.key} : {}),
      key: index.keyOf(move.key), name: index.get(index.keyOf(move.key))?.name ?? move.name, ...format.metadata(move),
      ...Object.fromEntries(['rule','rest','alternate','circuit'].filter(k => move[k] !== undefined).map(k => [k,move[k]])),
      part: index.get(index.keyOf(move.key))?.part ?? '其他',
      sets: (move.sets ?? []).map(row => ({ ...format.setValues(move,row,{d:row[5],side:row[6]}), ...(row[7] ? {target:row[7]} : {}), ...(row[4] ? { type: row[4] } : {}) })),
    })),
  }));
  const queued = pending.filter(op => ['saveTemplate', 'deleteTemplate', 'orderTemplates'].includes(op.type));
  const chosen = args.name ? plans.filter(plan => plan.name === args.name.trim()) : plans;
  if (args.name && !chosen.length && !changeTemplate(args.name.trim(), backup, pending)) changeTemplateMissing(args.name.trim(), backup);
  return {
    templates: chosen,
    ...(queued.length ? { pendingChanges: queued.length, note: '还有 ' + queued.length + ' 条计划改动等待写入手机，上面是写入前的样子。' } : {}),
  };
}

// New phones support 128-bit IDs. Older phones require eight hexadecimal digits.
// Batch preview and commit use the same snapshot-bound allocation sequence.
function changeCustomKey(index, name) {
  // Legacy clients and their dry runs expect the name-based ID if it is still free.
  if (!index.registry) {
    let hash = 0x811c9dc5;
    for (const ch of changeLoose(name)) hash = Math.imul(hash ^ ch.codePointAt(0), 0x01000193) >>> 0;
    const old = 'cx_' + hash.toString(16).padStart(8,'0');
    if (!index.has(old)) return old;
  }
  const length = index.registry ? 32 : 8;
  for (let i=0; i<16; i++) {
    const raw = index.allocate ? index.allocate() : crypto.randomUUID().replaceAll('-','');
    const key = 'cx_' + raw.slice(0,length);
    if (!index.has(key)) return key;
  }
  changeBad('key','自定义动作编号冲突，请重新预览。');
}

function changeResolve(spec, index, path) {
  if (spec.key) {
    const item = index.get(index.keyOf(spec.key));
    if (!item) throw new ToolError('EXERCISE_NOT_FOUND', path + ' 的动作键 ' + spec.key + ' 不存在。请用 search_exercises 查找。');
    return item;
  }
  if (!spec.name) changeBad(path, '需要动作名称 name 或动作键 key。');
  const query = changeNormalized(spec.name), loose = changeLoose(spec.name);
  const exact = [], same = [];
  for (const item of index.values()) {
    if (item.aliases.filter(Boolean).map(changeNormalized).includes(query)) exact.push(item);
    else if (loose && item.loose.includes(loose)) same.push(item);
  }
  const primary = exact.filter(item => changeNormalized(item.name) === query);
  if (exact.length === 1) return exact[0];
  if (primary.length === 1) return primary[0];
  if (!exact.length && same.length === 1) return same[0];
  if (spec.custom && !exact.length && !same.length) {
    const name = spec.name.trim();
    const key = changeCustomKey(index, name);
    const item = { key, name, part: '其他', aliases: [name], loose: [loose], uses: 0, custom: true };
    index.set(key,item);
    return item;
  }
  const ambiguous = exact.length > 1 || same.length > 1;
  const options = ambiguous
    ? (exact.length > 1 ? exact : same).slice(0, 8).map(item => ({ item }))
    : changeSuggest(spec.name, index, 6);
  const text = options.map(({ item }) => item.name + '（' + item.key + '）').join('、');
  throw new ToolError(ambiguous ? 'EXERCISE_AMBIGUOUS' : 'EXERCISE_NOT_FOUND',
    path + '「' + spec.name + '」' + (ambiguous ? '对应多个动作' : '在动作库里没有同名动作') +
    (text ? '。相近的有：' + text + '。请选最贴近原动作的一个，用它的 key 重试，并在回复里告诉用户对应关系' : '') +
    (ambiguous ? '。' : '；如果动作库里没有相近动作，设 custom: true 记为自定义动作。'));
}

/** Exercises in the phone's format: rows are [id, weight×10, reps, done(, type)]. Workouts keep types and RPE in marks. */
function changeMoves(exercises, index, forTemplate, previous = []) {
  const remaining = [...previous], splitPlanMoves = new Set();
  let id = 1;
  const moves = [], marks = {}, resolved = [];
  exercises.forEach((exercise, i) => {
    const item = changeResolve(exercise, index, 'exercises[' + i + ']');
    // Match each stored occurrence once. A new catalog default cannot reinterpret old sets.
    const original = exercise.storedKey ?? exercise.key;
    if (exercise.storedKey && index.keyOf(original)!==item.key) changeBad('storedKey','原编号与动作不匹配。');
    let at = remaining.findIndex(m => m.key === original);
    if (at < 0) at = remaining.findIndex(m => index.keyOf(m.key) === item.key);
    const prior = at < 0 ? null : remaining.splice(at,1)[0];
    const meta = {...format.metadata(prior ?? item), ...format.metadata(exercise)};
    const split = forTemplate && !prior && meta.sides === 'single' && item.splitSides &&
      !exercise.sets.some(s=>s.side);
    if (!index.v2 && Object.keys(meta).length) changeBad('exercises', '请先同步 v2 备份再使用扩展记录方式。');
    const timed = format.timed(meta.log);
    const distance = ['distance_time','weight_distance'].includes(meta.log);
    const sets = exercise.sets.map((set, j) => {
      const path = 'exercises[' + i + '].sets[' + j + ']';
      if (timed !== (set.durationSeconds !== undefined) ||
          (!timed && meta.log !== 'weight_distance') !== (set.reps !== undefined) ||
          (!distance && set.distanceMeters !== undefined) ||
          (set.side && meta.sides !== 'single')) changeBad(path, '次数、秒数、距离或左右侧与记录方式不符。');
      const count = set.durationSeconds ?? set.reps ?? 0;
      const type = CHANGE_SET_TYPES.includes(set.type) ? set.type : null;
      if (set.rpe !== undefined && set.rpe * 2 !== Math.round(set.rpe * 2)) changeBad('exercises[' + i + '].sets[' + j + '].rpe', '步长为 0.5。');
      const weight = Math.round(set.weightKg * 10);
      if (forTemplate) {
        const row = [0, weight, count, 0];
        if (type || set.distanceMeters || set.side) row.push(type || '');
        if (set.distanceMeters || set.side) row.push(set.distanceMeters || 0);
        if (set.side) row.push(set.side);
        return row;
      }
      const mark = {};
      if (type) mark.t = type;
      if (set.side) mark.side = set.side;
      if (set.distanceMeters) mark.d = set.distanceMeters;
      if (set.rpe !== undefined) mark.rpe = set.rpe;
      if (Object.keys(mark).length) marks[id] = mark;
      return [id++, weight, count, 1];
    });
    const move = { key: prior?.key ?? item.key, name: prior?.name ?? item.name, ...meta, sets };
    if (split) splitPlanMoves.add(move);
    moves.push(move);
    resolved.push({ input: exercise.name ?? exercise.key, key: item.key, name: item.name, part: item.part,
      ...(move.key !== item.key ? {storedKey:move.key} : {}), ...meta,
      ...(split ? {splitSides:true} : {}), ...(item.custom ? { custom: true } : {}) });
  });
  return { moves, marks, resolved, splitPlanMoves, sets: moves.reduce((sum, move) => sum + move.sets.length, 0) };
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

async function changeBuild(name, args, backup, pending, now, allocate) {
  const index = changeExerciseIndex(backup, pending);
  index.allocate = allocate;
  if (settingWrites.has(name)) return buildSetting(name,args,backup,pending,now,index);
  switch (name) {
    case 'add_workout': {
      const startedAt = changeTime(args.date, args.start, 'date');
      changeNotFuture(startedAt, now, 'date');
      const { moves, marks, sets, resolved } = changeMoves(args.exercises, index, false);
      const title = (args.name ?? '补录训练').trim() || '补录训练';
      const workout = {
        epoch: crypto.randomUUID(), rev: 1, session: 'gpt-' + crypto.randomUUID(), name: title,
        startedAt, endedAt: startedAt + (args.minutes ?? 60) * 60_000, restSeconds: 90,
        moves, kept: [], marks, notes: {}, nextId: sets + 1,
      };
      return [{ type: 'addWorkout', workout }, '补录训练 · ' + changeLabel(startedAt, title) + ' · ' + moves.length + ' 个动作 ' + sets + ' 组',
        { session: workout.session, exercises: resolved }];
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
      let resolved;
      if (args.exercises) {
        const previous = pending.findLast(op=>op.type==='editWorkout' && op.session===args.session && op.moves);
        const built = changeMoves(args.exercises, index, false, previous?.moves ?? [...(base.kept ?? []),...base.moves]);
        Object.assign(op, { moves: built.moves, marks: built.marks });
        resolved = built.resolved;
        parts.push('动作改为 ' + built.moves.length + ' 个 ' + built.sets + ' 组');
      }
      return [op, '修改训练 · ' + changeLabel(base.startedAt, base.name) + ' · ' + parts.join('，'), resolved ? { exercises: resolved } : {}];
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
      const rename = args.newName?.trim() ?? '';
      if (args.newName !== undefined && !rename) changeBad('newName', '不能为空。');
      if (!args.exercises && !rename && !args.cycle && !args.clearCycle && args.restSeconds === undefined) changeBad('', '请给出 exercises、newName 或 restSeconds 中至少一项。');
      const prior = changeTemplate(title, backup, pending);
      const exists = Boolean(prior);
      if (!(backup?.app?.planRevision >= 1) && (prior?.cycle || prior?.moves?.some(move =>
          move.rule || move.rest != null || move.circuit || move.alternate || move.sets.some(row => row[7])))) {
        throw new ToolError('PHONE_UPDATE_REQUIRED', '请先升级手机并同步，以保留计划的周期与目标。');
      }
      if (!args.exercises || rename) {
        if (!exists) changeTemplateMissing(title, backup);
        changePhoneSupports(backup, '修改计划名称或只改休息时间');
      }
      if (rename && rename !== title && changeTemplate(rename, backup, pending)) {
        throw new ToolError('TEMPLATE_EXISTS', '已有名为「' + rename + '」的训练计划，请换一个名称。');
      }
      const built = args.exercises ? changeMoves(args.exercises, index, true, prior?.moves) : null;
      const parts = [];
      if (rename && rename !== title) parts.push('改名为「' + rename + '」');
      if (args.restSeconds !== undefined) parts.push('休息 ' + args.restSeconds + ' 秒');
      if (built) parts.push(built.moves.length + ' 个动作');
      const op = { type: 'saveTemplate', name: title, restSeconds: args.restSeconds ?? null, moves: built?.moves ?? null };
      applyPlanFields(op, args, backup, index);
      for (const move of built?.splitPlanMoves ?? []) splitNewPlanRows(move);
      if (args.cycle || args.clearCycle) parts.push(args.clearCycle ? '清除周期' : args.cycle.weeks.length + ' 周周期');
      if (rename && rename !== title) op.newName = rename;
      return [op, (exists ? '修改计划' : '新建计划') + ' ·「' + title + '」· ' + parts.join('，'),
        built ? { exercises: built.resolved } : {}];
    }
    case 'order_templates': {
      const names = args.names.map(item => item.trim());
      if (names.some(item => !item)) changeBad('names', '名称不能为空。');
      if (new Set(names).size !== names.length) changeBad('names', '名称不能重复。');
      for (const title of names) if (!changeTemplate(title, backup, pending)) changeTemplateMissing(title, backup);
      changePhoneSupports(backup, '调整计划顺序');
      return [{ type: 'orderTemplates', names }, '调整计划顺序 · ' + names.join(' → ')];
    }
    case 'delete_template': {
      const title = args.name.trim();
      if (!changeTemplate(title, backup, pending)) changeTemplateMissing(title, backup);
      return [{ type: 'deleteTemplate', name: title }, '删除计划 ·「' + title + '」'];
    }
    case 'set_exercise_note': {
      const item = changeResolve(args, index, '动作');
      const text = args.text.trim();
      const notes = backup?.personal?.notes ?? {};
      const key = Object.hasOwn(notes,item.key) ? item.key : Object.keys(notes).find(k => index.keyOf(k) === item.key) ?? item.key;
      return [{ type: 'pinNote', key, name: item.name, text }, (text ? '置顶备注 · ' : '清除置顶备注 · ') + item.name];
    }
  }
}

async function changeList(db, limit = 20) {
  const { results } = await db.prepare(
    'SELECT id, created_at AS createdAt, summary, status, claimed, message, settled_at AS settledAt FROM gangji_changes ORDER BY seq DESC LIMIT ?',
  ).bind(limit).all();
  return {
    changes: results.map(row => ({
      id: row.id, createdAt: new Date(row.createdAt).toISOString(), summary: row.summary, status: row.status,
      statusText: CHANGE_STATUS[row.status], canCancel: row.status === "pending" && !row.claimed, ...(row.message ? { message: row.message } : {}),
      ...(row.settledAt ? { settledAt: new Date(row.settledAt).toISOString() } : {}),
    })),
  };
}

async function changePendingCount(db) {
  return (await db.prepare("SELECT COUNT(*) AS n FROM gangji_changes WHERE status = 'pending'").first()).n;
}

async function callWriteTool(db, name, args, snapshot, now = Date.now()) {
  const backup = snapshot?.backup;
  const spec = writeTools.find(tool => tool.name === name);
  changeCheck(args, spec.inputSchema, '');
  if (settingQueries.has(name)) return querySettings(name,args,backup,now);
  if (settingWrites.has(name) && !args.dryRun && !args.confirmed) changeBad('confirmed','请先获得用户明确确认。');
  if (analysisNames.has(name)) return analyze(name,args,backup,now);
  if (reviewNames.has(name)) return reviewTool(db, name, args, snapshot, now);
  if (name === 'list_changes') return changeList(db, args.limit ?? 20);
  if (name === 'search_exercises') return changeSearch(args, backup, await changePending(db));
  if (name === 'list_templates') return changeTemplates(args, backup, await changePending(db));
  if (name === 'set_exercise_note' && Boolean(args.key) === Boolean(args.name)) changeBad('', '请提供一个动作名称 name 或动作键 key。');
  const pending = await changePending(db);
  if (pending.length >= CHANGE_PENDING_LIMIT) {
    throw new ToolError('QUEUE_FULL', '已有 ' + pending.length + ' 条改动等待手机同步，请先打开杠迹完成同步。');
  }
  const { dryRun, ...rest } = args;
  const [op, summary, extra = {}] = await changeBuild(name, rest, backup, pending, now);
  if (dryRun) {
    const { session, ...checked } = extra;
    return { dryRun: true, summary, ...checked, note: '校验通过，尚未提交。确认动作对应无误后，去掉 dryRun 再调用一次。' };
  }
  const id = crypto.randomUUID();
  await db.prepare('INSERT INTO gangji_changes (id, created_at, op, summary, claimed) VALUES (?, ?, ?, ?, 0)')
    .bind(id, now, JSON.stringify({ id, createdAt: now, ...op }), summary).run();
  return { id, status: 'pending', statusText: CHANGE_STATUS.pending, summary, ...extra, note: CHANGE_NOTE };
}

/** GET: the changes waiting for the phone. POST {results:[{id, status, message?}]}: what the phone did with them. */
async function handleChanges(request, db) {
  if (request.method === 'GET') {
    const { results } = await db.prepare("UPDATE gangji_changes SET claimed = 1 WHERE seq IN " +
      "(SELECT seq FROM gangji_changes WHERE status = 'pending' ORDER BY seq LIMIT ?) RETURNING seq, op")
      .bind(CHANGE_PULL).all();
    return json({ ok: true, changes: results.sort((a,b) => a.seq-b.seq).map(row => JSON.parse(row.op)) });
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
