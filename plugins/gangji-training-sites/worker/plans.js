const intRange = (minimum, maximum) => ({type:'integer', minimum, maximum});
const valueRange = (minimum, maximum) => ({type:'number', minimum, maximum});
const fields = (properties, required = []) => ({type:'object', additionalProperties:false, properties, required});
const planWeek = fields({
  name:{type:'string', minLength:1, maxLength:12}, load:intRange(40,120), sets:intRange(-5,5), rpe:valueRange(6,10),
}, ['name','load']);
const planCycle = fields({
  since:{...intRange(1,8640000000000000), description:'起始毫秒时间戳。'},
  weeks:{type:'array',minItems:1,maxItems:16,items:planWeek,description:'各周负荷百分比、增减组数及目标 RPE，减量周可降低负荷和组数。'},
}, ['since','weeks']);
const planTarget = fields({
  min:intRange(0,999), max:intRange(0,999), effort:valueRange(0,10), pct:intRange(30,110), rest:intRange(0,900),
});
planTarget.description = '次数下限/上限、目标 RPE（0 或 6–10）、1RM 百分比和休息秒数。空对象清除。';

function planExercises(base) {
  const p = base.items.properties;
  const {rpe, ...setFields} = p.sets.items.properties;
  return {...base, items:fields({
    ...p, part:{type:'string',maxLength:32,description:'可原样传回 list_templates 的部位，实际部位由动作库决定。'},
    rule:{type:'string',pattern:'^(hold|(linear|double):[0-9]{1,2}([.][0-9]{1,2})?:[1-5]:[0-9]{1,2})?$',
      description:'hold 固定，linear:2.5:2:10 线性或 double:2.5:2:10 双进阶，依次为增重 kg、连续失败次数和减重百分比，空串清除。'},
    rest:intRange(0,900), alternate:changeExerciseKey, circuit:{type:'string',pattern:'^[a-z0-9_-]{1,32}$'},
    sets:{...p.sets, items:fields({...setFields,target:planTarget},['weightKg'])},
  },['sets'])};
}

function requirePlanPhone(backup) {
  if (backup?.version !== 2 || !(backup.app.planRevision >= 2))
    throw new ToolError('PHONE_UPDATE_REQUIRED','请更新杠迹并重新同步后再使用此功能。');
}

function planEffort(n) {
  if (n && (n < 6 || !Number.isInteger(n * 2))) changeBad('RPE','应为 6–10，步长 0.5。');
}

function applyPlanFields(op, args, backup, index) {
  if (args.clearCycle && args.cycle) changeBad('cycle','不能同时设置和清除周期。');
  if (args.cycle || args.clearCycle) {
    requirePlanPhone(backup);
    for (const week of args.cycle?.weeks ?? []) {
      if (!week.name.trim()) changeBad('cycle','周名称不能为空。');
      planEffort(week.rpe);
    }
    op.cycle = args.cycle ?? null;
  }
  args.exercises?.forEach((exercise,i) => {
    const move = op.moves[i];
    if (exercise.rule && exercise.rule !== 'hold') {
      const [,step,,drop] = exercise.rule.split(':').map(Number);
      if (step < 0.25 || step > 50 || drop < 5 || drop > 30) changeBad('rule','增重范围 0.25–50 kg，减重范围 5–30%。');
    }
    if (exercise.alternate) changeResolve({key:exercise.alternate},index,'alternate');
    for (const field of ['rule','rest','alternate','circuit']) {
      if (exercise[field] === undefined) continue;
      requirePlanPhone(backup);
      move[field] = field === 'alternate' ? index.keyOf(exercise[field]) : exercise[field];
    }
    exercise.sets.forEach(({target},j) => {
      if (!target) return;
      requirePlanPhone(backup);
      if ((target.min ?? 0) > (target.max ?? 0)) changeBad('target','次数上限不能小于下限。');
      planEffort(target.effort);
      const row = move.sets[j];
      while (row.length < 7) row.push(row.length === 5 ? 0 : '');
      row.push(target);
    });
  });
}

// The phone's split helper handles warmups and distances. Carry the optional
// plan target onto both emitted rows after it has been validated.
function splitNewPlanRows(move) {
  const rows = stats.splitPlanRows(move.sets, true);
  if (!rows) changeBad('sets','左右分记后每个动作不能超过 30 组。');
  let i = 0;
  for (const row of rows) {
    const target = move.sets[i][7];
    if (row[6] && target) row[7] = target;
    if (row[6] !== 'L') i++;
  }
  move.sets = rows;
}
