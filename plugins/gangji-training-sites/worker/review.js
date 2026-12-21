function readTool(name, description, properties = {}, required = []) {
  return {name,description,inputSchema:fields(properties,required),
    annotations:{readOnlyHint:true,destructiveHint:false,idempotentHint:true,openWorldHint:false}};
}

const changeId = {type:'string',minLength:1,maxLength:64};
const operations = Object.fromEntries(writeTools.filter(spec => !spec.annotations.readOnlyHint).map(spec => {
  const {dryRun, ...properties} = spec.inputSchema.properties;
  spec.inputSchema.properties.dryRun = changeDryRun;
  return [spec.name,fields(properties,spec.inputSchema.required)];
}));
const reviewItems = {type:'array', minItems:1, maxItems:12, items:fields(operations),
  description:'每项仅一个工具名，值为参数对象，例如 [{"save_template":{...}}]，多日计划每天一项。'};
const reviewSpecs = [
  readTool('get_sync_status','查询快照版本、手机版本、导出与接收时间、等待写入数及可用功能。'),
  readTool('preview_changes','批量校验并预览，不入队。请展示每项内容并等待用户确认。',{changes:reviewItems},['changes']),
  changeTool('commit_changes','用户确认后提交原样的改动与预览指纹。手机逐项处理。',{
    changes:reviewItems, previewId:{type:'string',pattern:'^[a-f0-9]{64}$'}, confirmed:{type:'boolean'},
  },['changes','previewId','confirmed'],true),
  changeTool('cancel_pending_change','用户确认后取消手机尚未领取的改动。',{id:changeId,confirmed:{type:'boolean'}},['id','confirmed'],true),
  changeTool('undo_change','用户确认后请求手机撤销一项已写入改动。',{id:changeId,confirmed:{type:'boolean'}},['id','confirmed'],true),
];
const reviewNames = new Set(reviewSpecs.map(tool => tool.name));
writeTools.push(...reviewSpecs);

function canonical(value) {
  if (Array.isArray(value)) return value.map(canonical);
  if (!object(value)) return value;
  return Object.fromEntries(Object.keys(value).sort().map(key => [key,canonical(value[key])]));
}

const queueRevision = "(SELECT COALESCE(MAX(seq),0) FROM sqlite_sequence WHERE name='gangji_changes')";
const pendingSize = "(SELECT COUNT(*) FROM gangji_changes WHERE status='pending')";
const queueState = 'SELECT ' + queueRevision + ' AS revision, ' + pendingSize + ' AS count';
const staleReview = () => new ToolError('STALE_PREVIEW','快照、队列或参数已变化。请核对 list_changes 并重新预览。');

async function reviewTool(db, name, args, snapshot, now) {
  const backup = snapshot?.backup;
  if (name === 'get_sync_status') {
    const pendingChanges = await changePendingCount(db);
    return backup ? {version:backup.version, phoneVersion:backup.app.version, phoneCode:backup.app.code,
      exerciseIds:backup.app.exerciseIds ?? 0, planRevision:backup.app.planRevision ?? 0, settingsEnabled:backup.personal?.trainingSettings?.revision===1, exportedAt:backup.exportedAt, receivedAt:snapshot.receivedAt, pendingChanges}
      : {message:'暂无数据', pendingChanges};
  }
  if (name !== 'preview_changes' && !args.confirmed) changeBad('confirmed','请先获得用户明确确认。');
  if (name === 'cancel_pending_change') {
    const row = await db.prepare("DELETE FROM gangji_changes WHERE id=? AND status='pending' AND claimed=0 RETURNING id")
      .bind(args.id).first();
    if (!row) throw new ToolError('NOT_CANCELLABLE','改动不存在、已领取或已处理。请查看 list_changes。');
    return {id:args.id,status:'cancelled'};
  }
  if (name === 'undo_change') {
    requirePlanPhone(backup);
    const id = crypto.randomUUID();
    const op = {type:'undoChange', id, createdAt:now, targetId:args.id};
    const row = await db.prepare("INSERT INTO gangji_changes(id,created_at,op,summary,claimed) SELECT ?,?,?,?,0 FROM gangji_changes " +
      "WHERE id=? AND status='applied' AND json_extract(op,'$.type') <> 'undoChange' AND " + pendingSize + " < ? " +
      "AND NOT EXISTS (SELECT 1 FROM gangji_changes WHERE status='pending' AND json_extract(op,'$.targetId')=?) RETURNING id")
      .bind(id,now,JSON.stringify(op),'撤销改动 · '+args.id,args.id,CHANGE_PENDING_LIMIT,args.id).first();
    if (!row) changeBad('id','改动不可撤销、已请求撤销或队列已满。');
    return {id,status:'pending',note:CHANGE_NOTE};
  }

  const state = await db.prepare(queueState).first();
  const previewId = await hash(JSON.stringify([snapshot?.snapshotId,state.revision,state.count,canonical(args.changes)]));
  if (name === 'commit_changes' && previewId !== args.previewId) throw staleReview();
  const pending = await changePending(db);
  if (pending.length + args.changes.length > CHANGE_PENDING_LIMIT) throw new ToolError('QUEUE_FULL','请先同步手机。');
  const rows = [], preview = [];
  for (const item of args.changes) {
    if (Object.keys(item).length !== 1) changeBad('changes','每项只能指定一个操作。');
    const [tool, input] = Object.entries(item)[0];
    if (tool === 'set_exercise_note' && Boolean(input.key) === Boolean(input.name)) changeBad('动作','请指定名称或键。');
    // Seed per operation, counter per new exercise. A retry against a changed queue is rejected above.
    const seed = await hash(previewId + '/' + rows.length);
    let serial = 0;
    const allocate = () => ((parseInt(seed.slice(0,8),16) + ++serial) >>> 0).toString(16).padStart(8,'0') + seed.slice(8,32);
    const [op,summary,extra] = await changeBuild(tool,input,backup,pending,now,allocate);
    const id = crypto.randomUUID();
    pending.push(op);
    preview.push({tool, summary, input, exercises:extra?.exercises});
    rows.push({id,summary,op:{id,createdAt:now,...op}});
  }
  if (name === 'preview_changes') return {previewId,preview};
  // One guarded INSERT, including the snapshot and queue compare-and-swap. No partial batch on a retry.
  const result = await db.prepare(
    "INSERT INTO gangji_changes(id,created_at,op,summary,claimed) " +
    "SELECT json_extract(value,'$.id'),?,json_extract(value,'$.op'),json_extract(value,'$.summary'),0 FROM json_each(?) " +
    "WHERE (SELECT snapshot_id FROM gangji_state WHERE id=1) IS ? AND " + queueRevision + "=? AND " + pendingSize + "=? ORDER BY key")
    .bind(now,JSON.stringify(rows),snapshot?.snapshotId ?? null,state.revision,state.count).run();
  if (result.meta.changes !== rows.length) throw staleReview();
  return {changes:rows.map(({id,summary}) => ({id,summary})),status:'pending',note:CHANGE_NOTE};
}
