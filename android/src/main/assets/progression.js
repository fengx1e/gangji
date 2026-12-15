'use strict';
GangjiTools.register(T=>{
  const {ctx,model,stats,slot,set,btn,clone,show,note,close,esc}=T;
  const plan=id=>model().templates.find(p=>p.id===+id);
  function suggestion(p,past){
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
      const {step,pin}=T.machine(g);
      const weights=targets.map(s=>{
        const old=s[1]/10;
        if(pin?.length)return (change>0?pin:pin.slice().reverse()).find(v=>change*(v-old)>0)??old;
        return Math.min(500,Math.max(0,old+step*change));
      });
      if(weights.every((v,j)=>Math.round(v*10)===targets[j][1]))return;
      edits.push({i,change,old:targets.map(s=>s[1]/10),weights:weights.map(w=>Math.round(w*10)/10)});
    });
    return edits;
  }
  // Collapse only consecutive sets with identical before/after weights.
  function loadRow(g,edit){
    const runs=[];
    edit.weights.forEach((next,j)=>{
      const old=edit.old[j],last=runs.at(-1);
      if(last&&last.old===old&&last.next===next)last.end++;
      else runs.push({start:j+1,end:j+1,old,next});
    });
    const unit=g.load==='per_hand'?'kg/只':g.load==='one'?'kg/单只':'kg';
    return '<div class="pg-move"><b>'+esc(g.name)+'</b>'+runs.map(({old,next,start,end})=>{
      const sets=runs.length===1?end+' 组':'第 '+start+(end===start?'':'–'+end)+' 组';
      const change=old===next?'<span>保持</span>':'<span>'+old+'</span><i>→</i>';
      return '<div class="pg-pair"><small>'+sets+'</small><div>'+change+'<strong>'+next+'</strong> '+unit+'</div></div>';
    }).join('')+'</div>';
  }
  function group(p,edits,direction){
    const list=edits.filter(e=>e.change===direction);
    if(!list.length)return '';
    const up=direction>0;
    return '<section class="pg-group '+(up?'up':'down')+'"><div class="pg-title"><b>'+
      (up?'↗ 建议加重':'↘ 建议减载')+'</b><span>'+list.length+' 个动作</span></div>'+
      '<p>'+(up?'连续两次达到目标上限，RPE ≤ 8':'连续两次低于目标下限，RPE ≥ 9')+'</p>'+
      list.map(e=>loadRow(p.moves[e.i],e)).join('')+'</section>';
  }
  function unchanged(moves,count){
    if(!moves.length)return '';
    const reason=!moves.some(g=>(g.log||'weight_reps')==='weight_reps')?'这些动作不按负重与次数调整。':
      count<2?'已记录 '+count+' 次。完成两次同计划训练，记录正式组的重量、次数和 RPE 后再来查看。':
      '当前未触发调整。请检查最近两次训练的正式组数和重量是否与计划一致，并记录每组次数和 RPE。';
    return '<section class="pg-group"><div class="pg-title"><b>保持原计划</b><span>'+moves.length+' 个动作</span></div>'+
      '<p>'+reason+'</p><div class="pg-same">'+moves.map(g=>esc(g.name)).join('、')+'</div></section>';
  }
  slot('planCard',p=>btn('progress','查看渐进建议',p.id));
  set('progress',id=>{
    const p=clone(plan(id)),past=model().history.filter(r=>r.templateId===p.id).slice(0,2);
    const edits=suggestion(p,past),changed=new Set(edits.map(e=>e.i));
    const dates=past.map(w=>stats.dayKey(w.startedAt).slice(5).replace('-','/')).reverse();
    const body='<div class="pg-plan"><b>'+esc(p.name)+'</b><span>'+(dates.length?dates.join(' · '):'暂无训练')+'</span></div>'+
      group(p,edits,1)+group(p,edits,-1)+unchanged(p.moves.filter((_,i)=>!changed.has(i)),past.length);
    if(!edits.length)return show('渐进建议',body);
    show('渐进建议',body+note('仅调整正式组重量，预览后保存才会更新计划。'),'预览调整',()=>{
      for(const edit of edits)p.moves[edit.i].sets.filter(s=>s[4]!=='warmup').forEach((s,j)=>s[1]=Math.round(edit.weights[j]*10));
      close();ctx.draft(p);
    });
  });
});
