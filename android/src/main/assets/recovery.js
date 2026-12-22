'use strict';
LaiyingdeTools.register(T=>{
  const {ctx,model,prefs,stats,esc,show,set,note,close,el}=T;
  const names=LaiyingdeMuscles.names, keys=Object.keys(names);
  const levels={high:'高负荷',mid:'中负荷',low:'低负荷',unknown:'无记录'};
  const dot=level=>'<i class="rm-dot rm-'+level+'"></i>';
  const decimal=n=>Number(n.toFixed(2));
  const arrow='<svg class="rm-arrow" viewBox="0 0 20 20" aria-hidden="true"><path d="m7 4 6 6-6 6"/></svg>';
  const button=(op,label,id='',cls='')=>'<button type="button" class="'+cls+'" data-tool="'+op+'" data-ref="'+esc(id)+'">'+label+'</button>';
  let selected='',cache;
  function snapshot(){
    const {history,personal}=model(),now=Date.now();
    const mapping=JSON.stringify([personal?.customExercises,personal?.tools?.muscles]);
    if(!cache||cache.history!==history||cache.mapping!==mapping||Math.floor(cache.data.now/60000)!==Math.floor(now/60000)){
      cache={history,mapping,data:LaiyingdeLoad.aggregate(history||[],stats,ctx.resolve,keys,now)};
    }
    return cache.data;
  }
  function age(then,now){
    if(!then)return '暂无训练记录';
    const h=Math.floor((now-then)/3600000);
    return h<1?'不到 1 小时前':h<48?h+' 小时前':Math.floor(h/24)+' 天前';
  }
  function states(data){
    const result={},goals=prefs().targets||{};
    for(const key of keys){
      const m=data.muscles[key],level=goals[key]?.hide?'hidden':LaiyingdeLoad.level(m);
      result[key]={level,label:level==='hidden'?'已隐藏':levels[level]};
    }
    return result;
  }
  function recommendations(key,data){
    const gym=LaiyingdeGyms.current(model().personal);
    const planned=new Set((model().templates||[]).flatMap(p=>(p.moves||[]).map(g=>g.key)));
    return LaiyingdeLoad.related(ctx.list(),key,LaiyingdeGyms.filter(gym),data.used,new Set(prefs().favorites||[]),planned);
  }
  function exercise(r){
    const {x,main,last,favorite}=r;
    return button('muscleExercise','<span class="rm-role '+(main?'primary':'')+'">'+(main?'主练':'辅助')+'</span>'+
      '<span class="rm-ex-name">'+esc(x.n)+'<small>'+esc(x.e)+(favorite?' · 已收藏':'')+(last?' · 练过':r.planned?' · 计划内':'')+'</small></span>'+arrow,x.k,'rm-ex');
  }
  function actions(key,data,feel){
    const matches=recommendations(key,data);
    const main=matches.filter(r=>r.main);
    const list=(main.length?main:matches).slice(0,3);
    const heavy=feel==='疲劳'||(!prefs().targets?.[key]?.hide&&LaiyingdeLoad.level(data.muscles[key])==='high');
    const title=!list.length||!main.length?'相关动作':'推荐动作';
    return '<section class="rm-exercises"><header><h2>'+title+'</h2>'+
      (matches.length?button('related','全部 '+matches.length+' 个'+arrow,key,'rm-link'):'')+'</header>'+
      (list.length?(heavy?note('按肌群和器械匹配，供安排后续训练。'):'')+list.map(exercise).join(''):
       note('当前场地没有匹配的动作。可切换场地查看。')+LaiyingdeGyms.selector(model().personal,esc))+'</section>';
  }
  function muscles(data){
    const status=states(data),goals=prefs().targets||{};
    if(!selected)selected=keys.filter(k=>!goals[k]?.hide).sort((a,b)=>data.muscles[b].load-data.muscles[a].load)[0]||'chest';
    const k=selected,m=data.muscles[k],g=goals[k]||{},state=status[k];
    const figure=side=>'<div>'+LaiyingdeBody.interactive(model().personal.bodySex,side,status,k)+
      '<small>'+(side==='front'?'正面':'背面')+'</small></div>';
    const last=g.hide?'':(m.latest?'上次训练 · ':'')+age(m.latest,data.now);
    const lastEx=[...m.exercises].find(([,at])=>at===m.latest);
    const recent=lastEx&&ctx.resolve(lastEx[0]);
    const goal=g.hi?'目标 '+g.lo+'–'+g.hi+' 组':'未设目标';
    const feel=g.feel?((g.feelDay===stats.dayKey(data.now)?'今日':g.feelDay?g.feelDay.slice(5)+' ':'上次')+'感受 · '+g.feel):'';
    const target=button('targetMuscle',(feel?esc(feel):'目标与感受')+arrow,k,'rm-link');
    return '<article class="rm-map">'+
      '<header><span>点选肌群，查看负荷与推荐动作</span>'+button('loadInfo','估算说明','','rm-link')+'</header>'+
      '<div class="rm-figures">'+figure('front')+figure('back')+'</div>'+
      '<div class="rm-legend">'+Object.entries(levels).map(([v,label])=>'<span>'+dot(v)+label+'</span>').join('')+'</div>'+
      '<section class="rm-focus" aria-live="polite">'+
      '<header>'+button('muscleList',names[k]+arrow,'','rm-selected-name')+
      '<span class="rm-level">'+dot(state.level)+state.label+'</span>'+target+'</header>'+
      (last?'<div class="rm-since">'+last+(recent?' · '+esc(recent.n):'')+'</div>':'')+
      '<div class="rm-load"><span>本周 <b>'+decimal(m.sets)+'</b> 折算组</span><span>主练 '+decimal(m.direct)+' 组</span><span>'+goal+'</span></div>'+
      (g.hi?'<div class="rm-track"><i style="width:'+Math.min(100,100*m.sets/g.hi)+'%"></i></div>':'')+
      '</section></article>'+actions(k,data,g.feelDay===stats.dayKey(data.now)?g.feel:'');
  }
  // 记录's segments: the calendar lives in the history tab, the other three in this analysis page.
  function setMode(mode){
    if(mode==='calendar')ctx.ui.tab='history';
    else{ctx.ui.tab='analysis';ctx.ui.analysisMode=mode;}
    close();ctx.refresh();
  }
  T.recordSeg=current=>{
    const segment=(id,label)=>button('analysisMode',label,id,'ins-seg-btn'+(current===id?' on':''));
    return '<div class="ins-seg record-seg" data-target="record">'+segment('calendar','日历')+segment('muscles','肌群')+
      segment('progress','进度')+segment('reports','复盘')+'</div>';
  };
  T.analysisPage=()=>{
    const mode=ctx.ui.analysisMode||'muscles';
    const content=mode==='reports'?LaiyingdeInsights.reportsPage():
      mode==='progress'?T.html('progressOverview',snapshot()):muscles(snapshot());
    return '<div class="scroll-pane rm-page">'+
      '<div class="gym-heading"><h1 class="page-title">记录</h1>'+
      (mode==='muscles'?LaiyingdeGyms.selector(model().personal,esc):'<span class="rm-date">'+stats.dayKey(Date.now())+'</span>')+'</div>'+
      T.recordSeg(mode)+content+'</div>';
  };
  set('analysisMode',setMode);
  set('muscle',k=>{
    if(!Object.hasOwn(names,k))return;
    selected=k;close();ctx.refresh();
    // Keep the tapped region in sight while revealing the first two recommendations.
    const pane=document.querySelector('.rm-page'),figures=pane?.querySelector('.rm-figures');
    const items=pane?.querySelectorAll('.rm-ex');
    if(figures&&items.length){
      const edge=pane.getBoundingClientRect(),last=items[Math.min(items.length,2)-1].getBoundingClientRect();
      const by=Math.min(figures.getBoundingClientRect().top-edge.top-6,last.bottom-edge.bottom+6);
      if(by>0)pane.scrollBy({top:by,behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'instant':'smooth'});
    }
  });
  document.addEventListener('keydown',event=>{
    if(!event.target.matches?.('.rm-region')||!['Enter',' '].includes(event.key))return;
    event.preventDefault();
    const key=event.target.dataset.ref;
    T.open('muscle',key);
    document.querySelector('.rm-region[aria-pressed="true"]')?.focus({preventScroll:true});
  });
  set('muscleList',()=>{
    const data=snapshot(),status=states(data);
    show('选择肌群',keys.map(k=>button('muscle',dot(status[k].level)+names[k]+
      '<small>'+status[k].label+' · 本周 '+decimal(data.muscles[k].sets)+' 组</small>',k,'rm-pick')).join(''));
  });
  set('loadInfo',()=>show('如何读肌群图',
    note('颜色估算近期训练负荷，用来回顾训练间隔。实际恢复还受睡眠、身体状况等影响。没有记录的肌群用灰色表示。')+
    note('只计已保存的正式组。主练计 1，辅助按动作权重折算，单侧左右分记各计一半。热身、放松与有氧不计入。')+
    note('图上负荷按组累加。RPE 9 及以上乘 1.2，已填且不超过 7 乘 0.8。每过 36 小时权重减半。加权值达到 4 显示高负荷，达到 1 显示中负荷，其余为低负荷。时间与分档均为展示规则。')+
    note('本周组数从周一算起，不随时间衰减。感受来自手动填写，独立显示。动作按场地筛选，依次优先主练、收藏、近期练过和计划内的动作。')));
  set('muscleExercise',key=>{
    if(!ctx.resolve(key))return;
    close();ctx.ui.overlay={type:'exDetail',key};ctx.open();
  });
  set('related',key=>{
    const list=recommendations(key,snapshot());
    show(names[key]+' · 相关动作',T.input('exerciseQuery','搜索名称或器械','','search')+
      T.select('exerciseRole','肌群作用',{all:'全部',primary:'主练',helper:'辅助'},'all')+
      '<div class="rm-results" id="t-exercises"></div>',null,null,()=>{
        const update=()=>{
          const q=T.val('exerciseQuery').toLowerCase(),role=T.val('exerciseRole');
          const matches=list.filter(({x,main})=>(role==='all'||main===(role==='primary'))&&
            (!q||(x.n+' '+(x.en||'')+' '+x.e).toLowerCase().includes(q)||T.search.matches(x,q)));
          el('exercises').innerHTML=matches.map(exercise).join('')||note('没有匹配的动作。');
        };
        el('exerciseQuery').oninput=el('exerciseRole').onchange=update;
        update();
      });
  });
});
