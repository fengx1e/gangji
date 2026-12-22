'use strict';
// Wires coach.js into the page: one equipment check before a plan is opened or started, the plan tools sheet
// (progression, today's time, weeks), the next-set hint while training and the gym each workout happened in.
LaiyingdeTools.register(T=>{
  const {ctx,model,stats,prefs,save,send,work,btn,row,note,select,input,num,val,el,show,set,slot,close,clone,esc}=T;
  const C=window.LaiyingdeCoach;
  const gym=()=>LaiyingdeGyms.current(model().personal);
  const allowed=()=>LaiyingdeGyms.filter(gym());
  const plan=id=>model().templates.find(p=>p.id===+id);
  const warn=text=>text?'<div class="tool-note tool-warn">'+esc(text)+'</div>':'';

  /** loads() for a plan or workout move at the current gym. */
  T.loads=g=>C.loads(T.machine(g),T.rack().stock);

  // ---- one equipment check for every way into a plan --------------------------------------------------------------

  function issues(p){
    const g=gym();
    if(!g||!p?.moves?.length)return [];
    const ok=allowed();
    return C.fit(p,k=>{const x=ctx.resolve(k);return !x||x.custom?null:LaiyingdeGyms.lacking(g,x.k);},
      (k,used)=>{
        const source=ctx.resolve(k),recs=stats.recommendReplacements(source?.k||k,{catalog:ctx.list(),allow:x=>!x.custom&&ok(x),
          history:model().history,excludeKeys:used,limit:8}).map(r=>r.ex);
        // Same kind of equipment first: an incline dumbbell press becomes a floor press before a push-up.
        return [...recs.filter(x=>x.e===source?.e),...recs.filter(x=>x.e!==source?.e)].slice(0,3);
      });
  }
  T.planIssues=issues;
  /** Runs `then(plan)` at once when the gym has everything; otherwise lets the user swap, keep or drop each move. */
  function check(p,then,verb){
    const list=issues(p);
    if(!list.length)return then(p);
    const taken=new Set();
    show('「'+gym().name+'」缺少器材',note('按训练目的给出替代，换上的动作参考它自己的历史重量，没有则留空。')+
      list.map(it=>{
        const options={...Object.fromEntries(it.options.map((x,j)=>['x'+j,'改用 '+x.n])),keep:'保留原动作',drop:'去掉这个动作'};
        const first=it.options.findIndex(x=>!taken.has(x.k));
        if(first>=0)taken.add(it.options[first].k);
        return '<section><b>'+esc(it.name)+'</b>'+note('缺 '+it.lacking.join('、')+(it.options.length?'':' · 当前场地没有合适的替代'))+
          select('fix'+it.i,'处理',options,first>=0?'x'+first:'keep')+'</section>';
      }).join('')+note('也可以在首页切换场地后再打开。'),verb,()=>{
        const choices={};
        const picked=new Set();
        for(const it of list){
          const v=val('fix'+it.i);choices[it.i]=v==='keep'||v==='drop'?v:it.options[+v.slice(1)];
          if(choices[it.i].k){if(picked.has(choices[it.i].k))throw Error('两个动作选了同一个替代：'+choices[it.i].n+'，请换一个。');picked.add(choices[it.i].k);}
        }
        const next=C.adapt(p,choices,ctx.meta,k=>stats.lastUsedSet(model().history,k));
        if(!next.moves.length)throw Error('至少保留一个动作。');
        close();then(next);
      });
  }
  T.checkPlan=check;
  const draft=ctx.draft;
  ctx.draft=p=>check(p,draft,'调整后打开');

  // Weeks and % of 1RM are applied as the workout starts; such a workout must not rewrite its plan at the end.
  let pending=null;
  function prepare(p){
    const now=Date.now(),cycle=C.cycleWeek(p.cycle,now);
    const pct=p.moves.some(g=>g.sets.some(s=>s[7]?.pct));
    if(!cycle&&!pct)return p;
    // Nearest weight the gym can load, so 16 kg × 110% becomes 18 kg dumbbells rather than staying at 16.
    const near=(kg,g)=>{const l=T.loads(g),lo=l.floor(kg),hi=l.up(lo);return hi!=null&&hi-kg<kg-lo?hi:lo;};
    const out=C.applyCycle(p,cycle?.week,k=>C.bestE1rm(model().history,k,stats,now),near);
    if(p.id)pending={id:p.id,at:now,why:cycle?'第 '+(cycle.index+1)+' 周 · '+cycle.week.name:'按 1RM 百分比'};
    return out;
  }
  const start=T.start;
  T.start=p=>check(p,q=>start(prepare(q)),'调整后开练');

  // The watch starts plans from its own copy. Plans with weeks or % of 1RM go to it as this week and next week ask,
  // with this gym's loads and the user's 1RM; WatchPlans.java picks the entry whose dates hold the moment it sends.
  const WEEK=7*86400000;
  function forWatch(){
    const m=model(),now=Date.now(),out=[];
    if(!m?.templates||work()?.session&&!work().endedAt)return;
    const today=new Date(new Date(now).setHours(0,0,0,0)).getTime();
    const near=(kg,g)=>{const l=T.loads(g),lo=l.floor(kg),hi=l.up(lo);return hi!=null&&hi-kg<kg-lo?hi:lo;};
    const e1rm=k=>C.bestE1rm(m.history,k,stats,now);
    const strip=moves=>moves.map(g=>({...g,sets:g.sets.map(s=>s.slice(0,8))}));
    for(const p of m.templates){
      if(out.length>=16)break;
      const pct=p.moves.some(g=>g.sets.some(s=>s[7]?.pct)),c=C.cycleWeek(p.cycle,now);
      if(!c&&!pct)continue;
      if(!c){out.push({id:p.id,from:today,until:today+2*WEEK,moves:strip(C.applyCycle(p,null,e1rm,near).moves)});continue;}
      const from=p.cycle.since+Math.floor((now-p.cycle.since)/WEEK)*WEEK;
      for(const k of [0,1]){
        const w=C.cycleWeek(p.cycle,from+k*WEEK+1);
        out.push({id:p.id,from:from+k*WEEK,until:from+(k+1)*WEEK,moves:strip(C.applyCycle(p,w.week,e1rm,near).moves)});
      }
    }
    const next=out.length?{plans:out}:null;
    if(JSON.stringify(next)!==JSON.stringify(prefs().watchPlans??null))save('watchPlans',next);
  }
  let watchTimer=0;
  slot('frame',()=>{clearTimeout(watchTimer);watchTimer=setTimeout(()=>{try{forWatch();}catch(e){/* The watch keeps the plan as written. */}},800);});
  T.startAs=(p,why)=>{if(p.id)pending={id:p.id,at:Date.now(),why};check(p,q=>start(prepare(q)),'调整后开练');};
  T.planLocked=w=>!!w&&!!prefs().planLock?.[w.session];
  /** From the plan widget or a reminder notification: start that plan as the start button would. */
  window.strengthStartPlan=id=>{
    const p=plan(id),w=work();
    if(w?.session&&!w.endedAt){window.strengthShowWorkout?.();return;}
    if(!p)return show('计划不存在',note('这个计划已被删除。长按小组件可以重新选择计划。'));
    close();T.start(p);
  };

  // ---- the gym each workout happened in, and the plan lock --------------------------------------------------------

  const sent=new Set();
  const capped=(map,n)=>Object.fromEntries(Object.entries(map).slice(-n));
  slot('training',w=>{
    const g=gym();
    if(g&&w.session&&!prefs().gymLog?.[w.session]&&!sent.has(w.session)){
      sent.add(w.session);save('gymLog',capped({...prefs().gymLog,[w.session]:g.id},3000));
    }
    if(pending&&w.templateId===pending.id&&w.startedAt>=pending.at-60000&&!sent.has('L'+w.session)){
      sent.add('L'+w.session);save('planLock',capped({...prefs().planLock,[w.session]:pending.why},500));pending=null;
    }
    const why=prefs().planLock?.[w.session];
    return why?note('本次'+(why.startsWith('第')?'按'+why:why)+'调整，结束时不会改写计划。'):'';
  });
  // ---- muscles worked so far, live ------------------------------------------------------------------------------------
  // Same shading as the workout summary (working sets per muscle: target 1, helpers 0.5), with the numbers beside it.
  const asDone=w=>({...w,kept:[],moves:(w.moves||[]).map(g=>({...g,sets:g.sets.map(r=>{const x=r.slice();x[3]=1;return x;})}))});
  const musclesOf=(w,plan)=>{const load=T.stats.muscleLoad(plan?asDone(w):w);return {load,levels:T.stats.muscleLevels(load)};};
  const byLoad=load=>Object.entries(load).filter(([,v])=>v>0).sort((a,b)=>b[1]-a[1]);
  const sexOf=()=>model().personal?.bodySex;
  const figure=(side,levels,cls)=>LaiyingdeBody.svg(sexOf(),side,levels,side==='front'?'正面':'背面').replace('class="body-map"','class="body-map '+cls+'"');
  slot('training',w=>{
    if(!window.LaiyingdeBody||!(w.moves||[]).length)return '';
    const done=musclesOf(w),plan=!byLoad(done.load).length,m=plan?musclesOf(w,true):done,top=byLoad(m.load);
    if(!top.length)return '';
    return '<button type="button" class="live-muscles ins-body-card" data-tool="liveMuscles" data-ref="'+(plan?'plan':'done')+'">'+
      '<span class="lm-figs">'+figure('front',m.levels,'lm-mini')+figure('back',m.levels,'lm-mini')+'</span>'+
      '<span class="lm-text"><b>'+(plan?'计划练到':'已练到')+'</b><small>'+top.slice(0,3).map(([k,v])=>esc(LaiyingdeBody.NAMES[k]||k)+' '+v).join(' · ')+' 组</small></span>'+
      '<span class="lm-go">›</span></button>';
  });
  set('liveMuscles',ref=>{
    const w=work();
    if(!w)return close();
    const plan=ref==='plan',m=musclesOf(w,plan),list=byLoad(m.load);
    show('肌群分布','<div class="ins-seg lm-seg">'+[['done','已完成'],['plan','整个计划']].map(([k,l])=>
        '<button type="button" class="ins-seg-btn'+((k==='plan')===plan?' on':'')+'" data-tool="liveMuscles" data-ref="'+k+'">'+l+'</button>').join('')+'</div>'+
      (list.length?'<div class="ins-body-card"><div class="ins-bodies"><figure>'+figure('front',m.levels,'lm-big')+'<figcaption>正面</figcaption></figure>'+
        '<figure>'+figure('back',m.levels,'lm-big')+'<figcaption>背面</figcaption></figure></div>'+
        '<div class="ins-legend"><span>1–2 组</span>'+[1,2,3,4].map(l=>'<i class="bm-swatch bm-l'+l+'"></i>').join('')+'<span>10+ 组</span></div></div>'+
        '<div class="ins-chips">'+list.map(([k,v])=>'<span class="ins-chip">'+esc(LaiyingdeBody.NAMES[k]||k)+' <b class="tabular">'+v+'</b> 组</span>').join('')+'</div>'
        :note('还没有完成的正式组。'))+
      note('按正式组计算：主练肌群算 1 组，辅助算 0.5 组；热身和恢复动作不计入。'));
  });

  /** Where a workout happened, or '' for older ones. Fixed machines compare only within one gym. */
  T.gymOf=w=>prefs().gymLog?.[w.session]||'';
  T.fixedMachine=key=>['固定器械','绳索'].includes(ctx.resolve(key)?.e);

  // ---- next set while training ---------------------------------------------------------------------------------------

  slot('set',(g,i,s)=>{
    if(prefs().simple||s[3]||(g.log||'weight_reps')!=='weight_reps')return '';
    const w=work(),marks=w.marks||{},rows=g.sets.filter(r=>marks[r[0]]?.t!=='warmup');
    const at=rows.indexOf(s);
    if(at<1||!rows[at-1][3]||rows.slice(0,at).some(r=>!r[3]))return '';
    const prev=rows[at-1],m=marks[prev[0]]||{},t=marks[s[0]]?.target;
    const hint=C.nextSet({weight:prev[1]/10,reps:prev[2],rpe:m.rpe||0},[s[0],s[1],s[2],0,'',0,'',t],T.loads(g));
    if(!hint)return '';
    return '<button type="button" class="tool-history tool-hint" data-tool="useHint" data-ref="'+i+':'+s[0]+':'+hint.weight+'">建议 '+hint.weight+' kg · '+esc(hint.text)+'</button>';
  });
  set('useHint',ref=>{
    const [i,id,kg]=ref.split(':').map(Number),g=work().moves[i],s=g.sets.find(r=>r[0]===id);
    if(!s||s[3])return;
    send('sessionTool',{tool:'fill',session:work().session,rev:work().rev,key:g.key,index:i,id,kg:Math.round(kg*10),reps:s[2],distance:work().marks?.[id]?.d||0});
  });

  // ---- plan tools: one entry on each plan card -------------------------------------------------------------------

  slot('planCard',p=>{
    const n=issues(p).length,c=C.cycleWeek(p.cycle,Date.now());
    return btn('planTools',n?'调整 · 缺器材 '+n:c?'第 '+(c.index+1)+'/'+c.count+' 周':'进步与调整',p.id);
  });
  set('planTools',id=>{
    const p=plan(id),n=issues(p).length,c=C.cycleWeek(p.cycle,Date.now());
    const min=Math.round(C.estimate(p)/60);
    show(p.name,warn(n?'当前场地「'+gym().name+'」做不了其中 '+n+' 个动作。':'')+
      (n?btn('fitPlan','按当前场地调整计划',id):'')+
      btn('progress','查看渐进建议',id)+
      btn('timed','按今天的时间开练 · 计划约 '+min+' 分钟',id)+
      btn('cycleOf',c?'多周周期 · 现在第 '+(c.index+1)+'/'+c.count+' 周 '+c.week.name:'设置多周周期',id)+
      T.html('planTools',p));
  });
  set('fitPlan',id=>{const p=plan(id);check(p,draft,'调整后打开');});
  set('cycleOf',id=>{close();draft(clone(plan(id)));setTimeout(()=>T.open('cycle'),0);});

  // ---- today's time ----------------------------------------------------------------------------------------------------

  set('timed',id=>{
    const p=plan(id);
    if(work()?.session&&!work().endedAt)throw Error('请先结束当前训练。');
    const keep=new Set(p.moves.map((_,i)=>i).filter(i=>i<Math.min(2,p.moves.length)));
    const options={30:'30 分钟',45:'45 分钟',60:'60 分钟',75:'75 分钟',90:'90 分钟'};
    const full=Math.round(C.estimate(p)/60);
    const fit=Object.keys(options).map(Number).find(m=>m<full)||30;
    show('按今天的时间',select('minutes','今天可用',options,String(Object.keys(options).map(Number).filter(m=>m<full).at(-1)||fit))+
      note('勾选必须保留的动作。先减后面动作的组数，只剩一组时去掉该动作；必保留动作最少保留两组。只改本次，不改计划。')+
      p.moves.map((g,i)=>'<label><span><input type="checkbox" data-keep="'+i+'" '+(keep.has(i)?'checked':'')+'> '+esc(g.name)+' · '+g.sets.length+' 组</span></label>').join('')+
      '<section id="t-cut"></section>','按此开练',()=>{
        const r=cut();close();T.startAs({...r.plan,id:p.id},'按 '+val('minutes')+' 分钟缩短');
      },root=>{root.onchange=()=>cut();cut();});
    function cut(){
      const picked=new Set(Array.from(T.panel.querySelectorAll('[data-keep]:checked'),n=>+n.dataset.keep));
      const r=C.trim(p,+val('minutes'),picked);
      el('cut').innerHTML='<b>约 '+Math.round(r.seconds/60)+' 分钟</b>'+(r.removed.length?note(r.removed.map(x=>x.whole?'去掉 '+x.name:x.name+' 减 '+x.sets+' 组').join('\n')):note('计划约 '+full+' 分钟，无需缩短。'));
      return r;
    }
  });

  // ---- weeks -------------------------------------------------------------------------------------------------------------

  // [name, load %, sets ±, target RPE (0 = keep the plan's)]: effort climbs with the load, the deload eases it.
  const CYCLES={
    wave4:{name:'4 周 · 逐周加重后减载',weeks:[['积累',100,0,7],['加重',105,0,8],['冲击',110,-1,9],['减载',60,-1,6]]},
    wave3:{name:'3 周 · 两周训练一周减载',weeks:[['训练',100,0,7.5],['加重',105,0,8.5],['减载',60,-1,6]]},
    volume4:{name:'4 周 · 先加组再减载',weeks:[['基础',100,0,7],['加组',100,1,8],['加组',100,2,8.5],['减载',60,-1,6]]},
    rir5:{name:'5 周 · 力竭余量逐周减少',weeks:[['余 3 次',100,0,7],['余 2 次',100,1,8],['余 1 次',100,1,9],['接近力竭',100,2,9.5],['减载',60,-1,6]]},
    block6:{name:'6 周 · 两轮加重与一次减载',weeks:[['积累',95,0,7],['积累',100,0,7.5],['强化',105,-1,8],['强化',110,-1,8.5],['冲击',115,-2,9],['减载',60,-1,6]]}
  };
  slot('draftPlan',d=>{
    const list=issues(d),c=C.cycleWeek(d.cycle,Date.now());
    return (list.length?warn('当前场地缺少：'+list.map(it=>it.name+'（'+it.lacking.join('、')+'）').join('；'))+btn('fitDraft','按当前场地替换'):'')+
      row(btn('cycle',c?'周期 · 第 '+(c.index+1)+'/'+c.count+' 周 '+c.week.name:'多周周期 · 未设置'));
  });
  set('fitDraft',()=>check(ctx.ui.draft,p=>{Object.assign(ctx.ui.draft,{moves:p.moves});ctx.refresh();},'应用到草稿'));
  set('cycle',()=>{
    const d=ctx.ui.draft;
    if(!d)return;
    const lines=c=>c.weeks.map(w=>w.name+' '+w.load+' '+(w.sets>0?'+':'')+w.sets+(w.rpe?' RPE'+w.rpe:'')).join('\n');
    const current=d.cycle?lines(d.cycle):'';
    show('多周周期',select('preset','方案',{'':'自定义',...Object.fromEntries(Object.entries(CYCLES).map(([k,v])=>[k,v.name])),off:'不使用周期'},current?'':'wave4')+
      '<label>每行一周：名称 负荷% 组数增减 目标RPE（可省略）<textarea id="t-weeks" maxlength="600">'+esc(current||lines(build(CYCLES.wave4)))+'</textarea></label>'+
      btn('addDeload','末尾加一周减载')+
      select('from','第 1 周从',{today:'今天',keep:'保持原起点'},d.cycle?'keep':'today')+
      note('开练时按当周把正式组重量乘以负荷%，并按场地档位取最接近的重量；组数增减作用于每个动作；写了 RPE 的周，每个正式组的目标 RPE 改为该值（RPE 9 约等于还能再做 1 次）。热身组不变。设为 1RM 百分比的组按近 120 天估算的 1RM 计算。按周调整过的训练结束时不会改写计划；在手表上开练也按当周计算。'),
      '应用到草稿',()=>{
        if(val('preset')==='off'){delete d.cycle;close();ctx.refresh();return;}
        const weeks=val('weeks').split('\n').map(l=>l.trim()).filter(Boolean).map((l,i)=>{
          const m=/^(.{1,12}?)\s+(\d{2,3})\s*%?\s+([+-]?\d)(?:\s+(?:RPE\s*)?(\d{1,2}(?:\.5)?))?$/i.exec(l);
          if(!m)throw Error('第 '+(i+1)+' 行应为「名称 负荷% 组数增减 RPE」，例如「减载 60 -1 RPE6」，RPE 可省略。');
          const load=+m[2],sets=+m[3],rpe=m[4]?+m[4]:0;
          if(load<40||load>120||sets<-5||sets>5)throw Error('负荷 40–120%，组数增减 −5 到 5。');
          if(rpe&&(rpe<6||rpe>10))throw Error('第 '+(i+1)+' 行 RPE 应为 6–10。');
          return {name:m[1].trim(),load,sets,...(rpe?{rpe}:{})};
        });
        if(!weeks.length||weeks.length>16)throw Error('请填写 1–16 周。');
        const since=val('from')==='keep'&&d.cycle?.since?d.cycle.since:new Date(new Date().setHours(0,0,0,0)).getTime();
        d.cycle={since,weeks};close();ctx.refresh();
      },root=>{
        el('preset').onchange=()=>{const c=CYCLES[val('preset')];if(c)el('weeks').value=lines(build(c));};
      });
  });
  // Edits the open weeks text in place; the sheet stays open.
  set('addDeload',()=>{const t=el('weeks');if(!t)return;const v=t.value.trimEnd();t.value=(v?v+'\n':'')+'减载 60 -1 RPE6';el('preset').value='';});
  const build=c=>({weeks:c.weeks.map(([name,load,sets,rpe])=>({name,load,sets,...(rpe?{rpe}:{})}))});
  T.cycles=CYCLES;T.buildCycle=c=>({since:new Date(new Date().setHours(0,0,0,0)).getTime(),...build(c)});
});
