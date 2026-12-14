'use strict';
GangjiTools.register(T=>{
  const {ctx,model,stats,slot,set,btn,clone,show,note,close}=T;
  const plan=id=>model().templates.find(p=>p.id===+id);
  function suggestion(p){
    const past=model().history.filter(r=>r.templateId===p.id).slice(0,2),r=T.rack();
    const edits=[];
    if(past.length<2)return edits;
    p.moves.forEach((g,i)=>{
      if((g.log||'weight_reps')!=='weight_reps'||p.moves.filter(x=>x.key===g.key).length!==1)return;
      const samples=past.map(w=>stats.working(w).filter(s=>s.key===stats.canonicalKey(g.key)&&s.log==='weight_reps'&&s.load===(g.load||'total')));
      const targets=g.sets.filter(s=>s[4]!=='warmup');
      if(!targets.length||samples.some(a=>a.length!==targets.length))return;
      const change=samples.every(a=>a.every((s,j)=>s.reps>=(targets[j][7]?.max||targets[j][2])&&s.rpe&&s.rpe<=8&&s.weight===targets[j][1]/10))?1:
        samples.every(a=>a.every((s,j)=>s.reps<(targets[j][7]?.min||targets[j][2])&&s.rpe>=9&&s.weight===targets[j][1]/10))?-1:0;
      if(!change)return;
      const eq=ctx.resolve(g.key)?.e,step=eq==='哑铃'?r.db||2:r.step;
      const weights=targets.map(s=>{
        const old=s[1]/10;
        if(!['杠铃','哑铃'].includes(eq)&&r.pin?.length)return (change>0?r.pin:r.pin.slice().reverse()).find(v=>change*(v-old)>0)??old;
        return Math.min(500,Math.max(0,old+step*change));
      });
      edits.push({i,weights,why:g.name+(change>0?' · 连续两次达到上限且 RPE ≤ 8':' · 连续两次低于下限且 RPE ≥ 9')+' → '+weights.join(' / ')+' kg'});
    });
    return edits;
  }
  slot('planCard',p=>btn('progress','查看渐进建议',p.id));
  set('progress',id=>{
    const p=clone(plan(id)),edits=suggestion(p);
    if(!edits.length)return show('暂不调整',note('需要同一计划最近两次同重量的正式组、完整 RPE 和次数目标。未满足条件时保持计划。'));
    show('渐进建议',note(edits.map(e=>e.why).join('\n'))+note('规则估算，可关闭忽略。预览后手动保存才会更新计划。'),'预览调整',()=>{
      for(const edit of edits)p.moves[edit.i].sets.filter(s=>s[4]!=='warmup').forEach((s,j)=>s[1]=Math.round(edit.weights[j]*10));
      close();ctx.draft(p);
    });
  });
});
