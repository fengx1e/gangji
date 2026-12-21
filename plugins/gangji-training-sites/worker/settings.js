const defaultRack = {bar:20,step:2.5,stock:[[25,2],[20,4],[15,2],[10,2],[5,1],[2.5,1],[1.25,1]]};
const shortCode = {type:'string',pattern:'^[a-z0-9_-]{1,32}$'};
const settingName = {type:'string',minLength:1,maxLength:24};
const listOf = (items,maxItems=50,minItems=0) => ({type:'array',items,minItems,maxItems});
const yesNo = {type:'boolean'};
const moveFields = changeExercises.items.properties;
const sectionNames = ['gyms','rack','favorites','excluded','customExercises','exercisePrefs','folders','schedule','reminder'];
const settingsReaders = [
  readTool('get_training_settings','仅应用户要求查看一个设置分区。ref 对应 list_templates 的计划编号。',{
    section:{type:'string',enum:sectionNames},gymId:shortCode,key:changeExerciseKey,offset:intRange(0,5000),
  },['section']),
  readTool('recommend_replacements','根据肌群、当前场地器械、历史和排除项找替代动作。未同步场地时不限器械。',{
    key:changeExerciseKey,exclude:listOf(changeExerciseKey),limit:intRange(1,20),gymId:shortCode,
  },['key']),
  readTool('list_equipment','查找手机支持的器械编号与名称。',{query:settingName,offset:intRange(0,500)}),
];
const settingQueries = new Set(settingsReaders.map(s=>s.name));
const settingWrites = new Set();
function settingTool(name,description,properties,required) {
  settingWrites.add(name);
  return changeTool(name,description+' 先预览再确认。',{...properties,confirmed:yesNo},required,true);
}
const ref = intRange(1,Number.MAX_SAFE_INTEGER);
writeTools.push(...settingsReaders,
  settingTool('save_custom_exercise','新建自定义动作，提供已有 key 则编辑并保留编号。',{
    key:{type:'string',pattern:'^cx_(?:[0-9a-f]{8}|[0-9a-f]{32})$'},name:{type:'string',minLength:1,maxLength:30},
    part:{type:'string',enum:['胸部','背部','下肢','肩部','手臂','核心','有氧']},
    equipment:{type:'string',enum:['杠铃','哑铃','绳索','固定器械','自重','其他']},
    log:moveFields.log,load:moveFields.load,sides:moveFields.sides,
  },['name','part','equipment']),
  settingTool('set_exercise_preferences','设置计重方式或左右拆分，reset 恢复默认。',{
    key:changeExerciseKey,load:moveFields.load,splitSides:yesNo,reset:yesNo,
  },['key']),
  settingTool('set_exercise_list','收藏动作或从插件的替代推荐中排除，enabled 为 false 时移出。',{
    key:changeExerciseKey,list:{type:'string',enum:['favorites','excluded']},enabled:yesNo,
  },['key','list','enabled']),
  settingTool('save_gym','用稳定 id 新建或更新场地。equipment 整体替换器械，active 切换当前场地。',{
    id:shortCode,name:settingName,active:yesNo,equipment:listOf(fields({code:shortCode,
      loading:{type:'string',enum:['plate','pin','both']}},['code']),128),
  },['id']),
  settingTool('save_equipment','修改指定场地的配重，单位 kg。省略 gymId 用当前场地。',{
    gymId:shortCode,bar:valueRange(0,500),step:valueRange(0.1,100),db:valueRange(0.1,100),
    pin:listOf(valueRange(0.1,500),100),stock:listOf(fields({kg:valueRange(0.05,100),pairs:intRange(0,12)},['kg','pairs']),16,1),
  },[]),
  settingTool('set_schedule','替换排程。fixed 用周日到周六七个计划 ref，0 表示休息。rotate 用 order。off 关闭。',{
    method:{type:'string',enum:['fixed','rotate','off']},week:listOf(intRange(0,Number.MAX_SAFE_INTEGER),7,7),
    order:listOf(ref,50,1),
  },['method']),
  settingTool('reschedule_training','固定排程单日覆盖，ref 为 0 表示休息。轮换排程用 date 延后下一练。',{
    date:changeDate,ref:intRange(0,Number.MAX_SAFE_INTEGER),
  },['date']),
  settingTool('set_training_reminder','设置手机本地训练提醒，gap 可选 0、2、3、4、7 天。',{
    enabled:yesNo,at:changeStart,gap:intRange(0,7),
  },['enabled']),
  settingTool('save_template_folder','按名称新建或更新计划文件夹，ids 为计划 ref 列表，空列表移除文件夹。',{
    name:settingName,ids:listOf(ref),
  },['name','ids']),
);

function sharedSettings(backup) {
  const settings = backup?.personal?.trainingSettings;
  if (backup?.version!==2 || settings?.revision!==1)
    throw new ToolError('SETTINGS_DISABLED','请在新版杠迹开启「同步训练设置」并完成同步。');
  return settings;
}

function activeGym(settings,id) {
  const key = id ?? settings?.gyms?.active;
  if (!key || key==='default') return null;
  const item = settings?.gyms?.items.find(g=>g.id===key);
  if (!item) changeBad('gymId','找不到场地。');
  return item;
}

function querySettings(name,args,backup,now) {
  const offset = args.offset ?? 0;
  const page = rows=>({...bounded(rows.slice(offset)),offset,total:rows.length});
  if (name==='list_equipment') return page(Object.entries(gymIndex.labels)
    .filter(([code,label])=>!args.query || label.includes(args.query) || code.includes(args.query))
    .map(([code,label])=>({code,label})));
  if (name==='recommend_replacements') {
    const settings = backup?.personal?.trainingSettings;
    const gym = activeGym(settings,args.gymId);
    const keys = changeExerciseIndex(backup);
    const item = changeResolve(args,keys,'key');
    const blocked = new Set([...(settings?.excluded ?? []),...(args.exclude ?? [])].map(keys.keyOf));
    const allowed = gymIndex.filter(gym);
    const custom = format.customExercises(backup).map(ex=>({...ex,custom:true}));
    const source = format.catalogFor(backup, catalog, catalogV1);
    stats.setAliases(source.legacy);
    // The Android scorer looks up the source in the candidate array. Include just
    // this retired entry, which it excludes by key, never the whole history table.
    const past = source.retired?.find(ex=>ex.k===item.key);
    const items = stats.recommendReplacements(item.key,{
      catalog:[...source.exercises,...custom,...(past ? [past] : [])],history:backup?.history ?? [],now,
      allow:ex=>!blocked.has(ex.k) && allowed({...ex,k:catalog.legacy[ex.k] ?? ex.k}),limit:args.limit ?? 8,
    }).map(({key,ex,reason})=>({key,name:ex.n,equipment:ex.e,reason,favorite:settings?.favorites?.some(id => keys.keyOf(id) === key) ?? false}));
    return {filteredByGym:!!gym,items};
  }
  const s = sharedSettings(backup);
  if (args.section==='rack') {
    const id = activeGym(s,args.gymId)?.id ?? 'default';
    return {gymId:id,rack:s['rack_'+id] ?? defaultRack,usingDefaults:!s['rack_'+id]};
  }
  if (args.section==='customExercises') return page((backup.personal.customExercises ?? []).filter(e=>!args.key || e.k===args.key));
  const ids = changeExerciseIndex(backup);
  if (args.section==='exercisePrefs') return page(Object.entries(backup.personal.exercisePrefs ?? {})
    .filter(([key])=>!args.key || ids.keyOf(args.key)===ids.keyOf(key)).map(([key,value])=>({key:ids.keyOf(key),...value})));
  if (['favorites','excluded'].includes(args.section)) return page([...new Set((s[args.section] ?? []).map(ids.keyOf))]);
  const value = s[args.section] ?? null;
  return Array.isArray(value) ? page(value) : {[args.section]:value};
}

function buildSetting(name,args,backup,pending,now,index) {
  const s = {...sharedSettings(backup)};
  const custom = new Map((backup.personal.customExercises ?? []).map(e=>[e.k,e]));
  const prefs = new Map(Object.entries(backup.personal.exercisePrefs ?? {}));
  for (const op of pending.filter(op=>op.type==='trainingSetting')) {
    if (op.field==='custom') custom.set(op.key,op.value);
    else if (op.field==='exercisePref') prefs.set(op.key,op.value);
    else s[op.field]=op.value;
  }
  function change(field,value,key,expected=s[field]) {
    const op = {type:'trainingSetting',field,key,expected:expected ?? null,value};
    if (new TextEncoder().encode(JSON.stringify(op)).length>60000) changeBad('设置','内容过长，请在手机调整。');
    return [op,'训练设置 · '+name,{field,key,value}];
  }
  function checkPlans(ids) {
    if (ids.some(id=>id && !backup.templates.some(p=>p.ref===id))) changeBad('ref','请使用已同步的计划编号。');
  }
  const exercise = ()=>custom.has(args.key) ? args.key : changeResolve(args,index,'key').key;
  switch (name) {
    case 'save_custom_exercise': {
      const n = args.name.trim(), k = args.key ?? changeCustomKey(index, n), old = custom.get(k);
      if (!n || Boolean(old)!==Boolean(args.key) ||
          [...index.values()].some(e=>!e.custom && changeLoose(e.name)===changeLoose(n) && old?.n!==n) ||
          [...custom.values()].some(e=>e.k!==k && changeLoose(e.n)===changeLoose(n)))
        changeBad('key','动作重名、编号冲突或原动作不存在。');
      const entry = {...old,k,n,p:args.part,e:args.equipment,...format.metadata(args)};
      for (const [field,def] of Object.entries({log:'weight_reps',load:'total',sides:'both'}))
        if (entry[field]===def) delete entry[field];
      return change('custom',entry,k,old);
    }
    case 'set_exercise_preferences': {
      const requested = exercise();
      const key = prefs.has(requested) ? requested : [...prefs.keys()].find(k => index.keyOf(k) === requested) ?? requested;
      const old = prefs.get(key);
      if (args.reset && (args.load || args.splitSides!==undefined)) changeBad('reset','重置和设置不能同时进行。');
      if (!args.reset && !args.load && args.splitSides===undefined) changeBad('设置','请指定计重或拆分方式。');
      const value = args.reset ? {} : {...old};
      if (args.load) value.load=args.load;
      if (args.splitSides===true) value.splitSides=true;
      if (args.splitSides===false) delete value.splitSides;
      return change('exercisePref',Object.keys(value).length ? value : null,key,old);
    }
    case 'set_exercise_list': {
      const key = exercise(), list = new Set((s[args.list] ?? []).map(index.keyOf));
      if (args.enabled) list.add(key); else list.delete(key);
      return change(args.list,[...list]);
    }
    case 'save_gym': {
      const gyms = structuredClone(s.gyms);
      let item = gyms.items.find(g=>g.id===args.id);
      if (!item) {
        if (args.id==='default' || gyms.items.length>=20 || !args.name || !args.equipment) changeBad('场地','新场地需名称和器械，最多 20 个。');
        item = {id:args.id};
        gyms.items.push(item);
      }
      if (args.name!==undefined) item.name=args.name.trim();
      if (!item.name) changeBad('name','名称不能为空。');
      if (args.equipment) {
        const codes = args.equipment.map(e=>e.code);
        if (codes.some(k=>!Object.hasOwn(gymIndex.labels,k)) || new Set(codes).size!==codes.length) changeBad('equipment','器械编号无效或重复。');
        item.equipment=codes;
        const loading = Object.fromEntries(args.equipment.filter(e=>e.loading).map(e=>[e.code,e.loading]));
        if (Object.keys(loading).length) item.loading=loading;
        else delete item.loading;
      }
      if (args.active) gyms.active=args.id;
      else if (args.active===false && gyms.active===args.id) gyms.active='';
      return change('gyms',gyms);
    }
    case 'save_equipment': {
      const field = 'rack_'+(activeGym(s,args.gymId)?.id ?? 'default');
      if (!['bar','step','db','pin','stock'].some(k=>args[k]!==undefined)) changeBad('器械','需要配重设置。');
      const multiple = (v,scale)=>v===undefined || Math.abs(v*scale-Math.round(v*scale))<1e-6;
      if (!multiple(args.step,20) || !multiple(args.bar,10) || !multiple(args.db,10) ||
          args.pin?.some(v=>!multiple(v,10)) || args.stock?.some(p=>!multiple(p.kg,20)))
        changeBad('器械','片重和步进按 0.05 kg，其他重量按 0.1 kg。');
      const value = {...defaultRack,...s[field]};
      for (const k of ['bar','step','db','pin']) if (args[k]!==undefined) value[k]=args[k];
      if (args.stock) value.stock=args.stock.map(p=>[p.kg,p.pairs]);
      return change(field,value);
    }
    case 'set_schedule': {
      if (args.method==='off') return change('schedule',null);
      const field = args.method==='fixed' ? 'week' : 'order';
      if (!args[field]) changeBad(field,'必填。');
      if (field==='order' && new Set(args.order).size!==args.order.length) changeBad('order','轮换计划不能重复。');
      checkPlans(args[field]);
      return change('schedule',{method:args.method,[field]:args[field],since:now});
    }
    case 'reschedule_training': {
      changeTime(args.date,'00:00');
      if (!s.schedule || args.date<stats.dayKey(now)) changeBad('date','需已有排程且日期不能早于今天。');
      if (s.schedule.method==='rotate') {
        if (args.ref!==undefined) changeBad('ref','轮换只接受延后日期。');
        return change('schedule',{...s.schedule,defer:args.date});
      }
      if (args.ref===undefined) changeBad('ref','需指定计划或休息。');
      checkPlans([args.ref]);
      return change('schedule',{...s.schedule,exceptions:{...s.schedule.exceptions,[args.date]:args.ref}});
    }
    case 'set_training_reminder': {
      const gap = args.gap ?? 2;
      if (args.enabled && (!args.at || ![0,2,3,4,7].includes(gap))) changeBad('提醒','请检查时间及间隔。');
      return change('reminder',args.enabled ? {at:args.at,gap} : null);
    }
    case 'save_template_folder': {
      const folder = args.name.trim();
      if (!folder || new Set(args.ids).size!==args.ids.length) changeBad('文件夹','名称为空或编号重复。');
      checkPlans(args.ids);
      const list = (s.folders ?? []).filter(f=>f.name!==folder)
        .map(f=>({...f,ids:f.ids.filter(id=>!args.ids.includes(id))}));
      if (args.ids.length) list.push({name:folder,ids:args.ids});
      return change('folders',list);
    }
  }
}
