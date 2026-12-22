'use strict';
LaiyingdeTools.register(T=>{
  const {ctx,model,stats,slot,set,btn,clone,show,note,close,esc,select,input,num,val,el}=T;
  const plan=id=>model().templates.find(p=>p.id===+id);
  // Rules live in coach.js: weight only when the gym can load the next step, otherwise reps; RPE when recorded;
  // three flat sessions deload; the feel after training holds or trims. Fixed machines compare within one gym.
  function suggestion(p,past){
    const edits=[],here=LaiyingdeGyms.current(model().personal)?.id||'';
    p.moves.forEach((g,i)=>{
      if((g.log||'weight_reps')!=='weight_reps'||p.moves.filter(x=>x.key===g.key).length!==1)return;
      const own=here&&T.fixedMachine?.(g.key)?past.filter(w=>!T.gymOf(w)||T.gymOf(w)===here):past;
      const sessions=own.slice(0,5).map(w=>({feel:LaiyingdeCoach.feelOf(w),sets:stats.working(w)
        .filter(s=>s.key===g.key&&s.log==='weight_reps'&&s.load===(g.load||'total')).map(s=>({weight:s.weight,reps:s.reps,rpe:s.rpe}))}));
      const r=LaiyingdeCoach.progress(g,sessions,T.loads(g));
      const targets=g.sets.filter(s=>s[4]!=='warmup');
      edits.push({i,change:r.kind,reason:r.reason,old:targets.map(s=>s[1]/10),weights:r.weights.map(w=>Math.round(w*10)/10),reps:r.reps,sets:r.sets,reset:r.reset,count:sessions.length});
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
  const KINDS={up:['↗ 建议加重','up'],reps:['↗ 先加次数','up'],down:['↘ 建议减重','down'],deload:['↘ 减载重新爬坡','down'],sets:['↘ 先减一组','down']};
  function group(p,edits,kind){
    const list=edits.filter(e=>e.change===kind);
    if(!list.length)return '';
    const [title,tone]=KINDS[kind];
    return '<section class="pg-group '+tone+'"><div class="pg-title"><b>'+title+'</b><span>'+list.length+' 个动作</span></div>'+
      '<p>'+[...new Set(list.map(e=>e.reason))].map(esc).join('<br>')+'</p>'+list.map(e=>kind==='reps'?repsRow(p.moves[e.i],e):kind==='sets'?
        '<div class="pg-move"><b>'+esc(p.moves[e.i].name)+'</b><div class="pg-pair"><small>正式组</small><div><span>'+e.old.length+'</span><i>→</i><strong>'+(e.old.length-1)+'</strong> 组</div></div></div>':
        loadRow(p.moves[e.i],e)).join('')+'</section>';
  }
  function repsRow(g,e){
    return '<div class="pg-move"><b>'+esc(g.name)+'</b><div class="pg-pair"><small>每组目标</small><div><span>'+
      g.sets.filter(s=>s[4]!=='warmup').map(s=>s[7]?.max||s[2])[0]+'</span><i>→</i><strong>'+e.reps[0]+'</strong> 次</div></div></div>';
  }
  function unchanged(p,edits,count){
    const same=p.moves.map((g,i)=>[g,edits.find(e=>e.i===i)]).filter(([,e])=>!e||e.change==='hold');
    if(!same.length)return '';
    const why=[...new Set(same.map(([g,e])=>e?.reason||(!/^weight_reps$/.test(g.log||'weight_reps')?'这些动作不按负重与次数调整。':'')).filter(Boolean))];
    return '<section class="pg-group"><div class="pg-title"><b>保持原计划</b><span>'+same.length+' 个动作</span></div>'+
      (why.length?'<p>'+why.map(esc).join('<br>')+'</p>':'')+'<div class="pg-same">'+same.map(([g])=>esc(g.name)).join('、')+'</div></section>';
  }
  // ---- the user's own rule per move (训记的递增规则): kept on the plan move as `rule` -----------------------------------
  slot('draftGroup',(g,i)=>(g.log||'weight_reps')==='weight_reps'?
    '<div class="tool-row">'+btn('rule','加重规则 · '+LaiyingdeCoach.ruleLabel(g.rule),i)+'</div>':'');
  set('rule',i=>{
    const g=ctx.ui.draft.moves[i],r=LaiyingdeCoach.parseRule(g.rule),step=Math.max(.25,Math.round(T.loads(g).step*4)/4);
    const ranged=g.sets.some(s=>s[4]!=='warmup'&&s[7]?.max>s[7]?.min);
    show(g.name+' · 加重规则',select('kind','怎么加重',{auto:'自动判断（默认）',linear:'每次做满就加重',double:'双重渐进：先加次数，做到上限再加重',hold:'不自动调整'},r.kind)+
      '<div id="t-ruleopts">'+input('step','每次加 kg',r.step||step,'number','step="0.25"')+
      select('fails','连续没完成几次后降重',{1:'1 次',2:'2 次',3:'3 次',4:'4 次',5:'5 次'},r.fails||3)+
      select('drop','降多少',{5:'5%',10:'10%',15:'15%',20:'20%'},r.drop||10)+'</div>'+
      '<div id="t-rulewhy"></div>','应用到计划',()=>{
        const kind=val('kind');
        if(kind==='auto'){delete g.rule;close();ctx.refresh();return;}
        if(kind==='hold'){g.rule='hold';close();ctx.refresh();return;}
        const next={kind,step:num('step',.25,50,.25),fails:+val('fails'),drop:+val('drop')};
        if(kind==='double'&&!ranged)g.sets.forEach(s=>{
          if(s[4]==='warmup')return;
          while(s.length<7)s.push(s.length===5?0:'');
          const t=s[7]||{min:s[2],max:s[2],effort:0};
          s[7]={...t,min:t.min||s[2],max:Math.max(t.max||0,(t.min||s[2])+4)};
        });
        g.rule=LaiyingdeCoach.formatRule(next);close();ctx.refresh();
      },root=>{
        const why={auto:'连续两次每组做满目标次数就按场地最小档加重；配不出时先加次数。连续两次低于下限减重，三次停滞减约 10%。填了 RPE 也会参考。',
          linear:'每次训练每组都做满目标次数，下次就加上面的重量；没做满就保持；连续没完成到设定次数，按比例降重再爬。适合新手线性进步。',
          double:'每组次数在区间里往上加，全部做到上限再加重，加重后次数回到下限。'+(ranged?'':'这个动作现在没有次数区间，应用时把每组设为当前次数到多 4 次。'),
          hold:'渐进建议不再调整这个动作，例如技术练习或热身动作。'};
        const paint=()=>{const k=val('kind');el('ruleopts').hidden=k==='auto'||k==='hold';el('rulewhy').innerHTML=note(why[k]+(k==='linear'||k==='double'?' 按场地档位取不超过目标的最重一档，至少加一档。':''));};
        el('kind').onchange=paint;paint();
      });
  });
  set('progress',id=>{
    const p=clone(plan(id)),past=model().history.filter(r=>r.templateId===p.id).slice(0,8);
    const edits=suggestion(p,past),changes=edits.filter(e=>e.change!=='hold');
    const dates=past.slice(0,3).map(w=>stats.dayKey(w.startedAt).slice(5).replace('-','/')).reverse();
    const body='<div class="pg-plan"><b>'+esc(p.name)+'</b><span>'+(dates.length?dates.join(' · '):'暂无训练')+'</span></div>'+
      Object.keys(KINDS).map(k=>group(p,edits,k)).join('')+unchanged(p,edits,past.length);
    const own=p.moves.filter(g=>g.rule).map(g=>g.name+'：'+LaiyingdeCoach.ruleLabel(g.rule));
    const rules=own.length?note('按你设的规则：'+own.join('；')+'。其余动作自动判断。在编辑计划里每个动作的「加重规则」修改。'):
      note('每个动作都可以在编辑计划里设「加重规则」，例如每次做满就加 2.5 kg。');
    if(!changes.length)return show('渐进建议',body+rules+note('不填 RPE 也能判断：连续两次每组做满目标次数即可加重。'));
    show('渐进建议',body+rules+note('仅调整正式组，预览后保存才会更新计划。按场地档位核对过可以配出的重量。'),'预览调整',()=>{
      for(const e of changes){
        const g=p.moves[e.i],work=g.sets.filter(s=>s[4]!=='warmup');
        if(e.change==='reps')work.forEach((s,j)=>{
          const t=s[7]||{min:s[2],max:s[2],effort:0};
          while(s.length<7)s.push(s.length===5?0:'');
          s[7]={...t,min:t.min||s[2],max:e.reps[j]};
        });
        else if(e.change==='sets')g.sets.splice(g.sets.indexOf(work.at(-1)),1);
        else work.forEach((s,j)=>{s[1]=Math.round(e.weights[j]*10);if(e.reset&&s[7]?.min)s[2]=s[7].min;});
      }
      close();ctx.draft(p);
    });
  });
});
