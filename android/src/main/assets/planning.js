'use strict';
GangjiTools.register(T=>{
  const {ctx,model,save,prefs,btn,row,note,input,show,val,set,esc,clone,close}=T;
  const plans=()=>model().templates||[];
  let folder='';
  const folders=()=>prefs().folders||[];
  T.planFolder=()=>folder;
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
