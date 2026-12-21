const DAY_MS = 86400000;
const recentWeeks = {weeks:{...intRange(4,12),description:'包括本周，选 4、8 或 12，默认 4。'}};
const analysisSpecs = [
  readTool('get_muscle_load','最近若干自然日各肌群的加权组数、训练天数和间隔。',{days:intRange(1,90)}),
  readTool('get_progression','按指定训练计划及最近同计划记录给出进阶建议，不修改计划。',{name:changeExerciseName},['name']),
  readTool('get_training_trends','按周对比容量、组数、频率和部位。',recentWeeks),
  readTool('get_plateaus','检查连续几次同动作重量次数训练的估算 1RM 是否停滞。',{sessions:intRange(3,10)}),
  readTool('get_personal_records','列出最近打破的个人纪录，首次训练不计。',{...recentWeeks,key:changeExerciseKey}),
  readTool('get_training_adherence','最近计划和实际容量、组数对比。已同步排程时按计划引用核对执行情况。',recentWeeks),
  readTool('get_workout_comparison','比较指定的两次训练，默认最近两次。',{session:changeSession,previous:changeSession}),
  readTool('get_body_trends','仅在用户明确询问时返回指定身体指标的趋势。',{
    metric:{type:'string',enum:Object.keys(CHANGE_BODY)},...recentWeeks},['metric']),
  readTool('get_training_report','本周、本月或本年的训练总结、上期同期对比与个人纪录。',{
    period:{type:'string',enum:['week','month','year']}},['period']),
];
const analysisNames = new Set(analysisSpecs.map(spec=>spec.name));
writeTools.push(...analysisSpecs);

function bounded(items) {
  return {items:items.slice(0,50),total:items.length,...(items.length>50 ? {note:'仅显示前 50 条，可缩小范围。'} : {})};
}

function analyze(name,args,backup,now) {
  if (!backup) return {message:'暂无数据'};
  const weeks = args.weeks ?? 4;
  if (![4,8,12].includes(weeks)) changeBad('weeks','应为 4、8 或 12。');
  const start = stats.startOfWeek(now) - (weeks-1)*7*DAY_MS;
  const history = backup.history.filter(w=>w.startedAt<=now).sort((a,b)=>b.startedAt-a.startedAt);
  const recent = history.filter(w=>w.startedAt>=start);
  const source = format.catalogFor(backup, catalog, catalogV1);
  const map = engine.exerciseMap(source,backup);
  stats.setAliases(source.legacy ?? {});
  const result = {timeZone:'Asia/Shanghai',asOf:backup.exportedAt};
  switch (name) {
    case 'get_muscle_load': {
      const days = args.days ?? 7, today = changeTime(stats.dayKey(now),'00:00');
      const list = history.filter(w=>w.startedAt>=today-(days-1)*DAY_MS);
      const dates = new Map();
      for (const w of list) for (const [key,value] of Object.entries(stats.muscleLoad(w,map))) {
        if (!(value>0)) continue;
        if (!dates.has(key)) dates.set(key,new Set());
        dates.get(key).add(stats.dayKey(w.startedAt));
      }
      const {muscles,parts} = stats.totals(list,map);
      return {...result,days,parts, ...bounded([...dates].map(([muscle,set])=>{
        const [last,prior] = set;
        const at = changeTime(last,'00:00');
        return {muscle,weightedSets:muscles[muscle],days:set.size,last,daysSince:(today-at)/DAY_MS,
          lastIntervalDays:prior ? (at-changeTime(prior,'00:00'))/DAY_MS : null};
      }))};
    }
    case 'get_progression': {
      const plan = backup.templates.find(p=>p.name===args.name);
      if (!plan) changeTemplateMissing(args.name,backup);
      const past = history.filter(w=>plan.ref ? w.templateId===plan.ref : w.name===plan.name).slice(0,5);
      const items = [];
      for (const move of plan.moves) {
        const key = stats.canonicalKey(move.key);
        if ((move.log || 'weight_reps')!=='weight_reps' || plan.moves.filter(m=>stats.canonicalKey(m.key)===key).length!==1) continue;
        const targets = move.sets.filter(row=>row[4]!=='warmup');
        const {load,sides} = stats.groupMeta(move);
        const sessions = past.map(w=>{
          const sets = stats.working(w).filter(s=>s.key===key);
          const matches = sets.every((s,i)=>s.log==='weight_reps' && s.load===load &&
            s.sides===sides && s.side===(targets[i]?.[6] || ''));
          return {feel:coach.feelOf(w),sets:matches ? sets : []};
        });
        const shared = backup.personal?.trainingSettings;
        const rack = shared?.['rack_'+(shared.gyms?.active || 'default')] ?? defaultRack;
        const equipment = map[key]?.e;
        const machine = {step:equipment==='哑铃' ? rack.db || 2 : rack.step,
          pin:['固定器械','绳索'].includes(equipment) ? rack.pin : undefined,bar:equipment==='杠铃' ? rack.bar : 0};
        const hint = coach.progress(move,sessions,coach.loads(machine,rack.stock));
        items.push({key,name:move.name,kind:hint.kind,reason:hint.reason,weightsKg:hint.weights,reps:hint.reps,sets:hint.sets});
      }
      return {...result,matchedSessions:past.length,equipmentSource:backup.personal?.trainingSettings ? "shared-or-default" : "default",items};
    }
    case 'get_training_trends':
      return {...result,weeks:Array.from({length:weeks},(_,i)=>{
        const week = stats.weekOf(recent,start+i*7*DAY_MS,map);
        const {workouts,days,volume,sets,parts} = week.totals;
        return {from:stats.dayKey(week.start),workouts,days,volumeKg:volume,sets,parts};
      })};
    case 'get_plateaus': {
      const sessions = args.sessions ?? 3, byMove = new Map();
      for (const w of history) {
        const best = new Map();
        for (const s of stats.working(w)) {
          if (s.log!=='weight_reps') continue;
          const id = [s.key,s.load,s.sides].join('/');
          const value = stats.e1rm(s.weight,s.reps,s.log);
          if (!(value>0)) continue;
          if (!best.has(id) || value>best.get(id).value) best.set(id,{key:s.key,name:s.name,load:s.load,sides:s.sides,value});
        }
        for (const [id,entry] of best) {
          if (!byMove.has(id)) byMove.set(id,{...entry,values:[]});
          const series = byMove.get(id).values;
          if (series.length<sessions) series.unshift(entry.value);
        }
      }
      const items = [...byMove.values()].filter(({values})=>values.length===sessions &&
        values.every((v,i)=>v>0 && (!i || v<=values[i-1]))).map(({values,value,...meta})=>({...meta,estimated1RMKg:values}));
      return {...result,sessions,...bounded(items)};
    }
    case 'get_personal_records':
    case 'get_training_report': {
      const report = args.period ? stats.period(history,args.period,now,map) : null;
      const records = new Map(history.map(w=>[w.session,[]]));
      for (const group of engine.byMode(history)) {
        for (const [session,prs] of Object.entries(stats.recordsBySession(group.history))) {
          for (const pr of prs) records.get(session).push({...group.meta,...pr});
        }
      }
      const rows = history.filter(w=>w.startedAt>=(report?.start ?? start)).flatMap(w=>
        records.get(w.session).filter(r=>!args.key || r.key===stats.canonicalKey(args.key))
          .map(r=>({session:w.session,date:stats.dayKey(w.startedAt),...r})));
      return {...result,...(report ?? {}),records:bounded(rows),units:'重量和容量 kg，时间秒，距离米，汇总 duration 毫秒'};
    }
    case 'get_training_adherence':
      return {...result,...adherence(backup,recent,history,start,now,map)};
    case 'get_workout_comparison': {
      const a = args.session ? history.find(w=>w.session===args.session) : history[0];
      const b = args.previous ? history.find(w=>w.session===args.previous) : history.find(w=>w.startedAt<a?.startedAt);
      if (!a || !b || a.session===b.session) throw new ToolError('WORKOUT_NOT_FOUND','需要两次不同的训练。');
      const summary = w=>{
        const {sets,volume,parts} = stats.summary(w,map);
        const exercises = engine.byMode([w]).flatMap(group=>stats.summary(group.history[0],map).exercises)
          .map(ex=>({...ex,top:engine.displayTop(ex.log,ex.top)}));
        return {session:w.session,date:stats.dayKey(w.startedAt),sets,volumeKg:volume,parts,exercises:exercises.slice(0,50)};
      };
      const current = summary(a), previous = summary(b);
      return {...result,current,previous,deltaKg:current.volumeKg-previous.volumeKg,deltaSets:current.sets-previous.sets};
    }
    case 'get_body_trends': {
      const [field] = CHANGE_BODY[args.metric], firstDay = stats.dayKey(start), today = stats.dayKey(now);
      const rows = (backup.personal?.measurements ?? []).filter(row=>row.day>=firstDay && row.day<=today &&
        Number.isFinite(row[field]) && row[field]>0).sort((a,b)=>b.day.localeCompare(a.day))
        .map(row=>({date:row.day,value:row[field]}));
      return {...result,metric:args.metric,delta:rows.length>1 ? Math.round((rows[0].value-rows.at(-1).value)*10)/10 : null,...bounded(rows)};
    }
  }
}

function adherence(backup,recent,history,start,now,map) {
  const plans = new Map(backup.templates.filter(p=>p.ref).map(p=>[p.ref,p]));
  const schedule = backup.personal?.trainingSettings?.schedule;
  const items = recent.map(w=>{
    const plan = plans.get(w.templateId);
    const {sets,volume} = stats.summary(w,map);
    return {session:w.session,date:stats.dayKey(w.startedAt),sets,volumeKg:volume,
      ...(plan ? {currentPlan:plan.name,plannedVolumeKg:stats.templateVolume(plan),
        plannedSets:plan.moves.reduce((n,m)=>n+m.sets.filter(row=>row[4]!=='warmup').length,0)} : {})};
  });
  const out = {actual:bounded(items),schedule:schedule?.method ?? null};
  if (!schedule) return out;
  const done = history.filter(w=>w.endedAt>=schedule.since);
  if (schedule.method==='rotate') {
    const order = schedule.order.filter(id=>plans.has(id));
    if (!order.length) return out;
    let count = 0, matched = 0;
    for (const w of done.reverse()) if (w.templateId===order[count%order.length]) {
      count++;
      if (w.startedAt>=start) matched++;
    }
    return {...out,matched,next:plans.get(order[(count+(schedule.skip||0))%order.length]).name,defer:schedule.defer};
  }
  const due = [];
  for (let at=start;at<=now;at+=DAY_MS) {
    if (at+DAY_MS<=schedule.since) continue;
    const date = stats.dayKey(at);
    const id = schedule.exceptions?.[date] ?? schedule.week[new ShanghaiDate(at).getDay()];
    if (plans.has(id)) due.push({date,plan:plans.get(id).name,completed:done.some(w=>w.templateId===id && stats.dayKey(w.startedAt)===date)});
  }
  return {...out,scheduled:due.length,completed:due.filter(d=>d.completed).length,days:bounded(due.reverse())};
}
