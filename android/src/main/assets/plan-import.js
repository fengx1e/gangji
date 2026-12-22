'use strict';
// Parse only explicit data. Numbers become editable targets, never completed sets.
// A week comes as {"plans":[…]} in one block, or as several blocks; one plan as a plain object, as before.
function parseSuggestedPlans(text, catalog, meta) {
  // Replies to prompts from versions before the rename carry the old markers (legacy.js).
  const old=globalThis.LaiyingdeLegacy,start=old?'(?:LAIYINGDE-JSON|'+old.replyStart+')':'LAIYINGDE-JSON',end=old?'(?:END-LAIYINGDE|'+old.replyEnd+')':'END-LAIYINGDE';
  const blocks=[...String(text).matchAll(new RegExp(start+'\\s*([\\s\\S]*?)\\s*'+end,'g'))];
  if(!blocks.length)throw Error('请粘贴含 LAIYINGDE-JSON 与 END-LAIYINGDE 的计划。');
  const list=[];
  for(const [,body] of blocks){
    let p;
    try{p=JSON.parse(body);}catch(e){throw Error('计划 JSON 格式有误，请让模型重新输出。');}
    if(Array.isArray(p?.plans))list.push(...p.plans);else list.push(p);
  }
  if(list.length>7)throw Error('一次最多导入 7 个计划。');
  return list.map((p,i)=>{
    try{return parseSuggestedPlan.one(p,catalog,meta);}
    catch(e){throw Error((list.length>1?'第 '+(i+1)+' 个计划 · ':'')+e.message);}
  });
}
function parseSuggestedPlan(text, catalog, meta) { return parseSuggestedPlans(text, catalog, meta)[0]; }
parseSuggestedPlan.all=parseSuggestedPlans;
parseSuggestedPlan.one=function(p, catalog, meta) {
  function check(n,min,max){
    if(!Number.isInteger(n)||n<min||n>max)throw Error('请核对计划中的数字和单位。');
    return n;
  }
  if(typeof p?.name!=='string'||!p.name.trim()||p.name.trim().length>30||!Array.isArray(p.moves))
    throw Error('计划需要名称和动作。');
  check(p.moves.length,1,24);
  const moves=p.moves.map(m=>{
    const hits=catalog.filter(x=>x.n===m.name||x.k===m.name);
    if(hits.length!==1)throw Error('请替换为动作库中唯一的名称或编号 · '+m.name);
    const x=hits[0],fields=meta(x);
    const count=check(m.sets,1,30);
    const timed=fields.log.includes('time'),distance=fields.log.includes('distance');
    const kg=check(Math.round(m.kg*10),0,5000);
    if(typeof m.kg!=='number'||kg/10!==m.kg||kg&&['time','distance_time','reps'].includes(fields.log))
      throw Error(x.n+' 的重量不适用，请检查 kg。');
    const reps=fields.log==='weight_distance'?0:check(timed?m.seconds:m.reps,1,timed?86400:999);
    const meters=distance?check(m.meters,1,500000):0;
    return {key:x.k,name:x.n,...fields,sets:Array.from({length:count},()=>[0,kg,reps,0,'',meters])};
  });
  return {id:0,name:p.name.trim(),restSeconds:check(p.restSeconds,0,900),moves};
}
if(typeof module!=='undefined')module.exports=parseSuggestedPlan;
if(typeof LaiyingdeTools!=='undefined')LaiyingdeTools.register(T=>{
  const {ctx,slot,set,show,btn,note,val,esc,close}=T;
  slot('connections',()=>btn('pastePlan','粘贴 AI 计划'));
  set('pastePlan',(_,text)=>T.previewSuggestion(text||''));
  T.previewSuggestion=text=>show('预览 AI 计划',note('粘贴提示词生成的 LAIYINGDE-JSON。一次训练打开为草稿；一周的多次训练可一起导入成一个文件夹。请核对动作、每只或总重、组次与时间。')+
    '<textarea id="t-suggestion" maxlength="60000">'+esc(text)+'</textarea>','下一步',()=>{
      const plans=parseSuggestedPlan.all(val('suggestion'),ctx.list(),ctx.meta);
      if(plans.length===1){close();ctx.dismiss();ctx.draft(plans[0]);return;}
      const d=new Date();
      T.importPlans('AI 计划 '+(d.getMonth()+1)+'.'+d.getDate(),plans);
    });
});
