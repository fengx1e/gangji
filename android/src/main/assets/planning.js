'use strict';
GangjiTools.register(T=>{
  const {ctx,model,save,send,prefs,btn,row,note,input,select,show,val,set,esc,clone,close}=T;
  const plans=()=>model().templates||[];
  let folder='';
  const folders=()=>prefs().folders||[];
  T.planFolder=()=>folder;
  T.filterPlans=list=>!folder?list:list.filter(p=>folders().some(f=>f.name===folder&&f.ids.includes(p.id)));
  set('folders',()=>show('计划文件夹',btn('folderAll','显示全部')+
    folders().map((f,i)=>row(btn('folder',f.name+' · '+f.ids.length,i),btn('editFolder','整理',i),btn('shareFolder','分享',i),btn('folderUp','↑',i))).join('')+
    btn('editFolder','＋ 新建文件夹')));
  // ---- a whole folder as one text, and receiving one -------------------------------------------------------------
  const own=k=>{const x=ctx.resolve(k);return x?.custom?{k:x.k,n:x.n,p:x.p,e:x.e,...(x.lt?{lt:x.lt}:{}),...(x.sd?{sd:x.sd}:{}),...(x.ld?{ld:x.ld}:{})}:null;};
  set('shareFolder',i=>{
    const f=folders()[i],list=f.ids.map(id=>plans().find(p=>p.id===id)).filter(Boolean);
    if(!list.length)throw Error('这个文件夹里还没有计划。');
    send('copyText',{text:GangjiShare.encodePack(f.name,list,own)});
    show('已复制「'+f.name+'」',note(list.length+' 个计划按顺序打包，含组数、次数、重量、休息和周期，不含个人备注与训练记录。粘贴到微信等发给好友，对方复制整段文字后打开来硬的即可导入。'));
  });
  const received=window.strengthClipboard;
  window.strengthClipboard=(text,asked)=>{
    const pack=GangjiShare.hasPack(text)?GangjiShare.decodePack(text):null;
    if(!pack)return GangjiShare.hasPack(text)?show('无法导入',note('计划合集不完整。请让对方重新复制整段文字。')):received(text,asked);
    if(!asked&&(ctx.ui.overlay||ctx.ui.mode==='editor'||T.panel))return;
    const taken=plans().map(p=>p.name),names=[];
    for(const p of pack.plans)names.push(GangjiShare.freeName(p.name,[...taken,...names]));
    show('收到计划合集「'+pack.name+'」',pack.plans.map((p,i)=>'<section><b>'+esc(names[i])+'</b>'+note(p.moves.map(g=>g.name).join('、'))+'</section>').join('')+
      select('folder','文件夹',{1:'放进新文件夹「'+pack.name+'」',0:'不放进文件夹'},1)+note('导入后是普通计划，可在「训练」页修改。'),'导入 '+pack.plans.length+' 个计划',()=>{
        const custom=[...new Map(pack.plans.flatMap(p=>p.custom).filter(c=>!ctx.resolve(c.k)).map(c=>[c.k,c])).values()];
        pack.plans.forEach((p,i)=>send('importPlan',{template:{id:0,name:names[i],restSeconds:p.restSeconds,moves:p.moves,...(p.cycle?{cycle:p.cycle}:{})},custom:i?[]:custom}));
        const folder=val('folder')==='1';close();
        settle(names,ids=>{
          if(folder)save('folders',[...folders(),{name:GangjiShare.freeName(pack.name.slice(0,24),folders().map(f=>f.name)),ids}]);
          show('已导入',note(names.length+' 个计划已加入「训练」页'+(folder?'，放在文件夹「'+pack.name+'」':'')+'。'));
        });
      });
  };
  set('folderAll',()=>{folder='';close();ctx.refresh();});
  set('folder',i=>{folder=folders()[i].name;close();ctx.refresh();});
  set('folderUp',i=>{const list=clone(folders());list.splice(Math.max(0,i-1),0,list.splice(+i,1)[0]);save('folders',list);close();});
  set('editFolder',idx=>{
    const i=idx===''?-1:+idx,f=folders()[i];
    show('整理计划',input('folder','名称',f?.name||'','text','maxlength="24"')+
      plans().map(p=>'<label><span><input type="checkbox" data-pid="'+p.id+'" '+(f?.ids.includes(p.id)?'checked':'')+'> '+esc(p.name)+'</span></label>').join('')+
      note('勾选的计划会移入此文件夹。')+(f?btn('removeFolder','删除文件夹，保留计划',i):''),'保存',()=>{
        const name=val('folder'),ids=Array.from(T.panel.querySelectorAll('[data-pid]:checked'),n=>+n.dataset.pid);
        if(!name||folders().some((f,j)=>f.name===name&&i!==j))throw Error('请使用未重复的名称');
        const list=folders().map(f=>({...f,ids:f.ids.filter(id=>!ids.includes(id))}));
        list[i<0?list.length:i]={name,ids};folder='';save('folders',list);close();
      });
  });
  set('removeFolder',i=>{folder='';save('folders',folders().filter((_,j)=>j!==+i));close();});
  const catalog=[
    ['徒手基础','push-up','bodyweight-squat','front-plank'],
    ['哑铃推拉','dumbbell-bench-press','dumbbell-row-bilateral','dumbbell-seated-overhead-press'],
    ['上肢推','barbell-bench-press','dumbbell-incline-bench-press','cable-bar-pushdown'],
    ['背部训练','pull-ups','machine-pulldown','barbell-bent-over-row-overhand'],
    ['下肢训练','barbell-squat','barbell-romanian-deadlift','machine-45-degree-single-leg-press']
  ];
  // Moves the current gym lacks stay in; opening the plan offers replacements instead of dropping them.
  function preset(i){
    const [name,...keys]=catalog[i];
    return {id:0,name,restSeconds:90,moves:keys.map(k=>{const x=ctx.resolve(k);if(x?.k!==k)throw Error('课表动作需更新 · '+k);return x;}).map(x=>{
      const meta=ctx.meta(x);
      return {key:x.k,name:x.n,...meta,sets:Array.from({length:3},()=>[0,0,meta.log.includes('time')?30:8,0])};
    })};
  }
  // ---- 课表库: multi-day programs with filters, then the single-session examples --------------------------------
  const filter={level:'',goal:'',days:'',equip:'',fit:''};
  const P=()=>window.GangjiPrograms;
  const build=(pg,i)=>P().plan(pg,i,ctx.resolve,ctx.meta);
  const lacking=p=>T.planIssues?T.planIssues(p).length:0;
  // Minutes as the app estimates the longest day (work plus rests), so the card matches what the plan shows later.
  const minutesOf=pg=>Math.round(Math.max(...pg.plans.map((_,i)=>GangjiCoach.estimate(build(pg,i))))/60);
  const weeksOf=pg=>pg.cycle&&T.cycles?.[pg.cycle]?' · 含 '+T.cycles[pg.cycle].weeks.length+' 周周期':'';
  const weeksNote=pg=>pg.cycle&&T.cycles?.[pg.cycle]?'包含 '+T.cycles[pg.cycle].weeks.length+' 周周期，从今天算第 1 周，目标 RPE 逐周变化。':'';
  function programCard(pg){
    const plans=pg.plans.map((_,i)=>build(pg,i)),missing=plans.reduce((n,p)=>n+lacking(p),0);
    return '<section><b>'+esc(pg.name)+'</b>'+note(pg.level+' · '+pg.goal+' · 每周 '+pg.days+' 练 · 正式组约 '+minutesOf(pg)+' 分钟 · '+pg.equip+weeksOf(pg))+
      note(pg.note)+plans.map((p,i)=>'<div class="pg-day">'+btn('programDay','打开 '+p.name,pg.id+':'+i)+note(p.moves.map(g=>g.name).join('、'))+'</div>').join('')+
      note(missing?'当前场地需替换 '+missing+' 个动作，导入时可自动替换':'')+btn('program','导入整套 · '+plans.length+' 个计划',pg.id)+'</section>';
  }
  set('presets',()=>{
    const pick=(k,title,items)=>'<label>'+title+'<select data-f="'+k+'"><option value="">全部</option>'+
      items.map(v=>'<option value="'+v+'"'+(String(filter[k])===String(v)?' selected':'')+'>'+esc(k==='days'?'每周 '+v+' 练':v)+'</option>').join('')+'</select></label>';
    const F=P().FILTERS;
    const list=P().list.filter(pg=>(!filter.level||pg.level===filter.level)&&(!filter.goal||pg.goal===filter.goal)&&
      (!filter.days||pg.days===+filter.days)&&(!filter.equip||pg.equip===filter.equip)&&
      (!filter.fit||pg.plans.every((_,i)=>!lacking(build(pg,i)))));
    show('课表库',note('来硬的按常见训练结构编排的多日方案，导入后是普通计划，可以随意修改。重量留空，开练后按自己的记录填写。')+
      '<button type="button" class="tool-link tool-primary-link" data-tool="quiz">回答 5 个问题，帮我挑一套 ›</button>'+
      row(pick('level','水平',F.level),pick('goal','目标',F.goal))+row(pick('days','频率',F.days),pick('equip','器材',F.equip))+
      (GangjiGyms.current(model().personal)?'<label><span><input type="checkbox" data-f="fit" '+(filter.fit?'checked':'')+'> 只看当前场地能直接练的</span></label>':'')+
      (list.length?list.map(programCard).join(''):note('没有符合条件的方案，换个筛选试试。'))+
      '<details><summary>单次示例 · '+catalog.length+' 个</summary>'+
      catalog.map((_,i)=>{const p=preset(i),n=lacking(p);return '<section>'+btn('preset',p.name,i)+note(p.moves.map(g=>g.name).join('、'))+note(n?'当前场地需替换 '+n+' 个动作':'')+'</section>';}).join('')+'</details>'+
      btn('courseSources','课表依据与适用范围'),'',null,root=>{
        root.querySelectorAll('[data-f]').forEach(n=>n.onchange=()=>{filter[n.dataset.f]=n.type==='checkbox'?(n.checked?'1':''):n.value;T.open('presets');});
      });
  });
  // ---- questionnaire: five answers pick a program, then it is fitted to the time and the gym ----------------------
  let quiz=null;
  set('quiz',()=>{
    const done=(model().history||[]).length,here=GangjiGyms.current(model().personal);
    const a=quiz||{days:3,minutes:60,level:done>=60?'进阶':done>=15?'有基础':'新手',goal:'综合',place:here?'gym':'健身房'};
    show('帮我挑一套',note('按回答从课表库里排序，导入前还能看到每一天的动作。')+
      select('days','每周能练几天',{2:'2 天',3:'3 天',4:'4 天',5:'5 天',6:'6 天'},a.days)+
      select('minutes','每次最多多久',{30:'30 分钟',45:'45 分钟',60:'60 分钟',75:'75 分钟',90:'90 分钟'},a.minutes)+
      select('level','训练经验',{新手:'新手 · 半年以内',有基础:'有基础 · 半年到两年',进阶:'进阶 · 两年以上'},a.level)+
      select('goal','主要目标',{增肌:'增肌塑形',力量:'提升力量',减脂:'减脂',综合:'综合体能'},a.goal)+
      select('place','在哪练',{...(here?{gym:'当前场地「'+here.name+'」'}:{}),健身房:'器械齐全的健身房',哑铃:'家里，只有哑铃',壶铃:'家里，只有壶铃',弹力带:'只有弹力带',徒手:'没有器械'},a.place)+
      note(done?'经验按已有 '+done+' 次训练预选，可以改。':''),'看推荐',()=>{
        quiz={days:+val('days'),minutes:+val('minutes'),level:val('level'),goal:val('goal'),place:val('place')};
        T.open('quizResult');
      });
  });
  set('quizResult',()=>{
    const a=quiz,days=pg=>pg.plans.map((_,i)=>build(pg,i));
    const ranked=P().recommend(a,pg=>days(pg).reduce((n,p)=>n+lacking(p),0),
      minutesOf).slice(0,3);
    if(!ranked.length)return show('没有合适的方案',note('换个场地或器材条件再试。'));
    show('推荐给你',ranked.map((r,i)=>'<section class="quiz-pick'+(i?'':' quiz-best')+'"><b>'+(i?'':'最合适 · ')+esc(r.program.name)+'</b>'+
        note(r.program.level+' · '+r.program.goal+' · 每周 '+r.program.days+' 练 · 正式组约 '+r.minutes+' 分钟'+weeksOf(r.program))+
        '<ul class="quiz-why">'+r.reasons.map(x=>'<li>'+esc(x)+'</li>').join('')+'</ul>'+
        btn('quizPick','用这套 · '+r.program.plans.length+' 个计划',r.program.id)+'</section>').join('')+btn('quiz','‹ 改回答'));
  });
  set('quizPick',id=>{
    const pg=P().list.find(x=>x.id===id),a=quiz,cut=[];
    const plans=pg.plans.map((_,i)=>{
      const p=build(pg,i);
      if(GangjiCoach.estimate(p)<=a.minutes*60)return p;
      const t=GangjiCoach.trim(p,a.minutes,new Set([0]));
      if(t.removed.length)cut.push(p.name+'：'+t.removed.map(r=>r.name+(r.whole?'':' −'+r.sets+' 组')).join('、'));
      return t.plan;
    });
    T.importPlans(pg.name,plans,{cycle:pg.cycle,note:[weeksNote(pg),
      cut.length?'按每次 '+a.minutes+' 分钟压缩：'+cut.join('；')+'。':''].filter(Boolean).join(' ')});
  });
  set('programDay',ref=>{const [id,i]=ref.split(':'),pg=P().list.find(x=>x.id===id);close();ctx.draft(build(pg,+i));});
  set('program',id=>{
    const pg=P().list.find(x=>x.id===id);
    T.importPlans(pg.name,pg.plans.map((_,i)=>build(pg,i)),{cycle:pg.cycle,
      note:[weeksNote(pg),pg.plans.some(d=>d[1].some(m=>m[4]))?'主项按估算 1RM 的百分比定重量。':'',
        pg.rules?'部分动作已设加重规则，可在编辑计划里修改。':''].filter(Boolean).join(' ')});
  });
  /**
   * Saves several plans at once: names made unique, moves the current gym lacks optionally swapped, then a folder
   * and the rotation. Used by programs, AI weeks and received folders.
   */
  T.importPlans=(title,built,extra={})=>{
    const taken=plans().map(p=>p.name),names=[];
    for(const p of built)names.push(GangjiShare.freeName(p.name,[...taken,...names]));
    const issues=built.map(p=>T.planIssues?T.planIssues(p):[]),missing=issues.reduce((n,l)=>n+l.length,0);
    const schedule=!!prefs().schedule;
    show('导入「'+title+'」',built.map((p,i)=>'<section><b>'+esc(names[i])+'</b>'+note(p.moves.map(g=>g.name).join('、'))+
        note(issues[i].length?'缺器材：'+issues[i].map(it=>it.name).join('、'):'')+'</section>').join('')+
      select('folder','文件夹',{1:'放进新文件夹「'+title.slice(0,24)+'」',0:'不放进文件夹'},1)+
      select('rotate','排程',{1:'设为完成后轮换'+(schedule?'（替换现有排程）':''),0:'不改排程'},schedule?0:1)+
      (missing?select('adapt','当前场地缺少器材的 '+missing+' 个动作',{1:'自动换成可做的替代',0:'保持原样，开练前再处理'},1):'')+
      note(extra.note||''),'导入 '+built.length+' 个计划',()=>{
        const cycle=extra.cycle&&T.cycles?.[extra.cycle]?T.buildCycle(T.cycles[extra.cycle]):null;
        const ready=built.map((p,i)=>{
          let q={...p,name:names[i]};
          if(val('adapt')==='1'&&issues[i].length){
            const choices={},used=new Set();
            for(const it of issues[i]){const x=it.options.find(o=>!used.has(o.k));choices[it.i]=x||'keep';if(x)used.add(x.k);}
            q=GangjiCoach.adapt(q,choices,ctx.meta,k=>T.stats.lastUsedSet(model().history,k));
          }
          if(cycle)q.cycle=cycle;
          return q;
        });
        for(const template of ready)send('saveTemplate',{template});
        const folder=val('folder')==='1',rotate=val('rotate')==='1';
        close();ctx.dismiss();
        settle(names,ids=>{
          const fname=GangjiShare.freeName(title.slice(0,24),folders().map(f=>f.name));
          if(folder)save('folders',[...folders().map(f=>({...f,ids:f.ids.filter(x=>!ids.includes(x))})),{name:fname,ids}]);
          if(rotate)save('schedule',{method:'rotate',week:{},order:ids,since:Date.now()});
          show('已导入',note(names.length+' 个计划已加入「训练」页'+(folder?'，放在文件夹「'+fname+'」':'')+(rotate?'，并设为完成后轮换':'')+'。'));
        });
      });
  };
  /** Waits until the plans just saved show up with their ids, then hands the ids over in order. */
  function settle(names,done,tries=0){
    const ids=names.map(n=>plans().find(p=>p.name===n)?.id);
    if(ids.every(Boolean))return done(ids);
    if(tries>60)return show('导入未完成',note('部分计划还没有出现在列表里，请稍后到「训练」页查看。'));
    setTimeout(()=>settle(names,done,tries+1),150);
  }
  T.settlePlans=settle;
  set('courseSources',()=>show('课表依据与适用范围',
    note('推、拉、腿三套初始计划和这里的五个组合由来硬的编排，用于展示动作搭配与记录方式。示例重量、组次和休息没有针对个人评估。')+
    note('当前场地缺少器材时，打开计划会给出可替换的动作。这里按单次训练展示，不能仅凭一个组合判断整周的肌群覆盖。')+
    note('延伸阅读 · 美国运动医学会（ACSM）2026 年健康成人抗阻训练立场声明。该文讨论总体训练原则，未验证这里的具体课表。')+
    input('source','PubMed · PMID 41843416','https://pubmed.ncbi.nlm.nih.gov/41843416/','text','readonly')+
    btn('presets','返回课表库')));
  set('preset',i=>{close();ctx.draft(preset(i));});
});
