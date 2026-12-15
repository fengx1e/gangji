'use strict';
GangjiTools.register(T=>{
  const {ctx,model,stats,send,save,prefs,btn,row,note,input,select,show,el,val,slot,set,esc,clone,close}=T;
  const plans=()=>model().templates||[], plan=id=>plans().find(p=>p.id===Number(id));
  const day=t=>stats.dayKey(t), today=()=>day(Date.now());
  const names=()=>Object.fromEntries(plans().map(p=>[p.id,p.name]));
  function next(){
    const s=prefs().schedule;
    if(!s)return null;
    const done=model().history.filter(w=>w.endedAt>=s.since);
    if(s.method==='rotate'){
      const order=s.order.filter(id=>plan(id));
      if(!order.length)return null;
      let index=0;
      for(const w of done.slice().reverse())if(w.templateId===order[index])index=(index+1)%order.length;
      if(s.defer>today())return null;
      return plan(order[(index+(s.skip||0))%order.length]);
    }
    const id=s.exceptions?.[today()]??s.week[new Date().getDay()];
    return done.some(w=>w.templateId===+id&&day(w.startedAt)===today())?null:plan(id);
  }
  T.next=next;
  slot('plans',()=>{
    const p=next();
    return row(btn('schedule','排程与轮换'),btn('folders','文件夹'),btn('presets','课表库'))+
      (p?row(btn('planned','下一练 · '+p.name,p.id)):prefs().schedule?note('今天没有待练计划'):'');
  });
  set('planned',id=>{if(T.work()?.session&&!T.work().endedAt)throw Error('请先结束当前训练');T.start(plan(id));});
  slot('logOptions',r=>r.rev==null&&prefs().schedule?select('credit','计入排程 · 仅在排程生效期内',{0:'仅补录，不推进',...names()},r.templateId||0):'');
  slot('credit',r=>{if(el('credit'))r.templateId=+val('credit');});
  set('schedule',()=>{
    const s=prefs().schedule||{},labels=['日','一','二','三','四','五','六'];
    const choices={'0':'休息',...names()};
    show('排程与轮换',select('method','安排方式',{off:'不安排',fixed:'固定星期',rotate:'完成后轮换'},s.method||'off')+
      '<section id="t-week">'+labels.map((n,i)=>select('d'+i,'周'+n,choices,s.week?.[i]||0)).join('')+'</section>'+
      '<section id="t-cycle">'+note('按训练页的计划顺序轮换，勾选参与的计划。完成当前计划才会前进。')+
      plans().map(p=>'<label><span><input type="checkbox" data-cycle="'+p.id+'" '+(!s.order||s.order.includes(p.id)?'checked':'')+'> '+esc(p.name)+'</span></label>').join('')+'</section>'+
      (next()?input('defer','仅调整今天的计划 · 选择其他日期或直接跳过','','date')+
        row(btn('skip','跳过今天'),btn('defer','单次改期')):'')+note('重新保存排程后从今天重新计算，补录默认不推进轮换。'),
      '保存排程',()=>{
        const order=Array.from(T.panel.querySelectorAll('[data-cycle]:checked'),n=>+n.dataset.cycle);
        if(!order.length&&val('method')==='rotate')throw Error('请至少选择一个计划');
        save('schedule',val('method')==='off'?null:{method:val('method'),week:labels.map((_,i)=>+val('d'+i)),order,since:Date.now()});close();
      },()=>{
        const update=()=>{el('week').classList.toggle('hidden',val('method')!=='fixed');el('cycle').classList.toggle('hidden',val('method')!=='rotate');};
        el('method').onchange=update;update();
      });
  });
  for(const op of ['skip','defer'])set(op,()=>{
    const s=clone(prefs().schedule),date=val('defer'),p=next();
    if(op==='defer'&&date<=today())throw Error('请选择未来日期');
    if(s.method==='rotate'){
      s.order=s.order.filter(id=>plan(id));
      const n=s.order.indexOf(p.id)+(op==='skip'?1:0);
      s.order=s.order.slice(n).concat(s.order.slice(0,n));s.since=Date.now();s.defer=op==='defer'?date:'';
    }else{
      s.exceptions={...s.exceptions,[today()]:0};
      if(op==='defer')s.exceptions[date]=p.id;
    }
    save('schedule',s);close();
  });
  let folder='';
  const folders=()=>prefs().folders||[];
  T.filterPlans=list=>!folder?list:list.filter(p=>folders().some(f=>f.name===folder&&f.ids.includes(p.id)));
  set('folders',()=>show('计划文件夹',btn('folderAll','显示全部')+
    folders().map((f,i)=>row(btn('folder',f.name+' · '+f.ids.length,i),btn('editFolder','整理',i),btn('folderUp','↑',i))).join('')+
    btn('editFolder','＋ 新建文件夹')));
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
  function preset(i){
    const [name,...keys]=catalog[i],allowed=GangjiGyms.filter(GangjiGyms.current(model().personal));
    return {id:0,name,restSeconds:90,moves:keys.map(k=>{const x=ctx.resolve(k);if(x?.k!==k)throw Error('课表动作需更新 · '+k);return x;}).filter(allowed).map(x=>{
      const meta=ctx.meta(x);
      return {key:x.k,name:x.n,...meta,sets:Array.from({length:3},()=>[0,0,meta.log.includes('time')?30:8,0])};
    })};
  }
  set('presets',()=>show('课表库',note('来硬的自编示例 · 按当前场地筛选。导入前请确认重量与组次。')+btn('courseSources','课表依据与适用范围')+
    catalog.map((_,i)=>{const p=preset(i);return p.moves.length?'<section>'+btn('preset',p.name,i)+note(p.moves.map(g=>g.name).join('、'))+'</section>':'';}).join('')));
  set('courseSources',()=>show('课表依据与适用范围',
    note('推、拉、腿三套初始计划和这里的五个组合由来硬的编排，用于展示动作搭配与记录方式。示例重量、组次和休息没有针对个人评估。')+
    note('器械筛选可能移除部分动作。这里按单次训练展示，不能仅凭一个组合判断整周的肌群覆盖。')+
    note('延伸阅读 · 美国运动医学会（ACSM）2026 年健康成人抗阻训练立场声明。该文讨论总体训练原则，未验证这里的具体课表。')+
    input('source','PubMed · PMID 41843416','https://pubmed.ncbi.nlm.nih.gov/41843416/','text','readonly')+
    btn('presets','返回课表库')));
  set('preset',i=>{close();ctx.draft(preset(i));});
});
