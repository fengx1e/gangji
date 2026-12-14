'use strict';
GangjiTools.register(T=>{
  const {ui}=T.ctx, courses=GangjiLessons;
  const titles={basic:'新手教程',advanced:'进阶教程'};
  const preview=!!window.GangjiExperience;
  const storageKey='gangji.tutorial.v1.'+(window.GangjiExperience?.storage?'sample':'local');
  const paths={
    cycle:'M3 10a9 9 0 0 1 16-3l2 3m0-6v6h-6M21 14a9 9 0 0 1-16 3l-2-3m0 6v-6h6',
    play:'M6 4.5v15L19 12Z',library:'M4 5h6v6H4zM14 5h6v6h-6zM4 15h6v5H4zM17 14v7m-3.5-3.5h7',
    check:'M4 12l5 5L20 6',timer:'M9 2h6m-3 0v3m6 1 2-2M12 13V9m8 4a8 8 0 1 1-16 0 8 8 0 1 1 16 0',
    save:'M4 4h13l3 3v13H4zM8 4v6h8V4M8 20v-6h8v6',calendar:'M4 5h16v15H4zM8 3v4m8-4v4M4 10h16m-12 5h2m4 0h2',
    gym:'M2 10v4m3-7v10m3-12v14M8 12h8m0-7v14m3-12v10m3-7v4',effort:'M3 19h3v-4H3zm7 0h3v-9h-3zm7 0h3V5h-3z',
    plates:'M12 3a9 9 0 1 0 0 18 9 9 0 1 0 0-18M12 9a3 3 0 1 0 0 6 3 3 0 1 0 0-6',
    trend:'M3 17l6-6 4 4 8-10m-7 0h7v7',body:'M12 3a2 2 0 1 0 .01 0M3 8l6 2h6l6-2m-12 2 1 5-3 6m8-11-1 5 3 6',
    review:'M4 4h16v13H10l-6 4zM8 9h8m-8 4h5',right:'M9 5l7 7-7 7',back:'M15 5l-7 7 7 7',
    list:'M8 6h13M8 12h13M8 18h13M3 6h.5M3 12h.5M3 18h.5',arrow:'M4 12h16m-7-7 7 7-7 7',
    tip:'M9 19h6m-5 3h4M9 16c0-3-4-3-4-8a7 7 0 0 1 14 0c0 5-4 5-4 8z'
  };
  const icon=id=>'<svg width="21" height="21" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="'+paths[id]+'"/></svg>';
  const button=(id,label,cls='',attrs='')=>'<button type="button" data-guide="'+id+'" class="'+cls+'" '+attrs+'>'+label+'</button>';
  let root,enteredSession,screen,course,index,practice,feedback,trigger,blocked,progress,lastSaved;
  const completed=(key,i)=>!!(progress?.[key]&(1<<i));
  const count=key=>courses[key].filter((_,i)=>completed(key,i)).length;
  function load(frame){
    let saved=frame.personal?.tools?.tutorial;
    if(preview)try{saved=JSON.parse(localStorage.getItem(storageKey));}catch{}
    progress={seen:!!saved?.seen,basic:saved?.basic|0,advanced:saved?.advanced|0};
  }
  function persist(){
    const data=JSON.stringify(progress);
    if(data===lastSaved)return;
    lastSaved=data;
    if(preview){
      try{localStorage.setItem(storageKey,data);}catch{}
    }else T.save('tutorial',{...progress});
  }
  function menu(key){
    const n=count(key),total=courses[key].length;
    const info=n===total?'已完成':n?'已练习 '+n+' / '+total:key==='basic'?'从开练到保存':'计划、器械与分析';
    return '<button type="button" class="menu-row" data-tool="tutorial" data-ref="'+key+'"><span class="learn-menu-title">'+
      icon(key==='basic'?'play':'trend')+titles[key]+'</span><span class="menu-detail">'+info+'</span>'+icon('right')+'</button>';
  }
  T.slot('tutorials',()=>'<section id="learn-menu" class="card menu-card">'+menu('basic')+menu('advanced')+'</section>');

  // Two machined stacks and a knurled grip. All colors follow the active theme.
  function hero(){
    function plate(x,r,accent){
      const color=accent?'var(--accent)':'#536270',rim=accent?'var(--accent)':'#97a6b6';
      const face=accent?'url(#learn-bright)':'url(#learn-metal)';
      return '<g transform="translate('+x+' 0)"><ellipse rx="'+r*.48+'" ry="'+r+'" fill="'+color+'"/>'+
        '<path d="M0 -'+r+'h15v'+r*2+'H0z" fill="'+face+'"/>'+
        '<g transform="translate(15 0)"><ellipse rx="'+r*.48+'" ry="'+r+'" fill="'+face+'" stroke="'+rim+'" stroke-width="1.1"/>'+
        '<ellipse rx="'+r*.38+'" ry="'+r*.82+'" fill="#141d26" stroke="'+rim+'" stroke-width="1.4"/>'+
        '<ellipse rx="'+r*.29+'" ry="'+r*.64+'" fill="url(#learn-metal)"/>'+
        '<ellipse rx="9" ry="18" fill="#0a1016" stroke="'+rim+'" stroke-width="2"/></g></g>';
    }
    const rod=(x,len,r)=>'<g transform="translate('+x+' 0)"><rect y="-'+r+'" width="'+len+'" height="'+2*r+'" fill="url(#learn-rod)"/>'+
      '<ellipse cx="'+len+'" rx="'+r*.5+'" ry="'+r+'" fill="#515e68" stroke="#aab6bf"/></g>';
    return '<svg class="learn-hero" viewBox="0 0 360 240" aria-hidden="true"><defs>'+
      '<linearGradient id="learn-metal" x2=".35" y2="1"><stop stop-color="#768594"/><stop offset=".38" stop-color="#354453"/><stop offset="1" stop-color="#111820"/></linearGradient>'+
      '<linearGradient id="learn-bright" x2="0" y2="1"><stop stop-color="var(--accent)"/><stop offset="1" stop-color="var(--accent-ink)"/></linearGradient>'+
      '<linearGradient id="learn-rod" x2="0" y2="1"><stop stop-color="#566777"/><stop offset=".26" stop-color="#e3eef5"/><stop offset=".58" stop-color="#8394a3"/><stop offset="1" stop-color="#34414f"/></linearGradient></defs>'+
      '<g fill="none" stroke="var(--accent)" stroke-width="1"><circle cx="180" cy="120" r="109" opacity=".18"/>'+
      '<circle cx="180" cy="120" r="95" opacity=".4" stroke-dasharray="1 6"/><ellipse transform="rotate(17 180 120)" cx="180" cy="120" rx="160" ry="69" opacity=".25"/>'+
      '<path d="M42 61h12m-6-6v12m251 112h16m-8-8v16M94 201h9m-4-5v10" stroke-width="2"/></g>'+
      '<g transform="translate(180 120) rotate(-23)">'+rod(-145,36,10)+plate(-118,42,false)+plate(-100,52,true)+plate(-80,56,false)+
      rod(-65,137,11)+Array.from({length:21},(_,i)=>'<path d="M'+(-39+4*i)+' -10l-5 20" stroke="#283848" opacity=".5" stroke-width="2"/>').join('')+
      plate(46,56,false)+plate(67,53,true)+plate(88,45,false)+rod(103,33,13)+'<ellipse cx="137" rx="4" ry="8" fill="var(--accent)"/></g></svg>';
  }
  function welcome(){
    return '<header><div class="learn-brand">'+window.GangjiInsights.iconSvg(34)+'杠迹</div>'+button('exit','跳过')+'</header>'+
      '<div class="learn-scroll learn-intro">'+hero()+
      '<div class="learn-eyebrow">新手教程 · '+courses.basic.length+' 步互动练习</div><h1>记下你的第一练</h1>'+
      '<p>从选动作到保存记录，跟着做一遍。<br>练习用的是模拟数据，不会写入训练历史。</p></div>'+
      '<footer>'+button('start','开始练习'+icon('arrow'),'learn-cta')+button('advanced','我想直接看进阶教程','learn-text')+'</footer>';
  }
  function top(label,side){
    return '<header>'+button('back',icon('back'),'learn-round','aria-label="返回"')+'<b>'+label+'</b>'+
      button(side,side==='exit'?'退出':icon('list'),side==='exit'?'':'learn-round','aria-label="'+(side==='exit'?'退出':'章节目录')+'"')+'</header>';
  }
  function directory(){
    const lessons=courses[course],n=count(course);
    return top(titles[course],'exit')+'<div class="learn-scroll learn-directory"><div class="learn-eyebrow">已完成 '+n+' / '+lessons.length+'</div>'+
      '<h1>'+(course==='basic'?'从第一组开始':'把训练安排得更细')+'</h1>'+
      '<p>可按顺序练习，也可以直接点选章节。</p>'+
      '<div class="learn-chapters">'+lessons.map((item,i)=>button('step:'+i,'<i>'+icon(item.icon)+'</i><span><b>'+item.title+
        '</b><small>'+item.path+'</small></span>'+icon(completed(course,i)?'check':'right'),completed(course,i)?'passed':'')).join('')+'</div></div>'+
      '<footer>'+button('start',(n===lessons.length?'从头再练':n?'继续练习':'开始练习')+icon('arrow'),'learn-cta')+'</footer>';
  }
  function step(){
    const lessons=courses[course],item=lessons[index];
    return top(titles[course],'list')+'<div class="learn-progress"><div>'+
      lessons.map((_,i)=>'<i class="'+(i===index?'here':completed(course,i)?'past':'')+'"></i>').join('')+
      '</div><span>'+(index+1)+' / '+lessons.length+'</span></div>'+
      '<div class="learn-scroll learn-step"><div class="learn-eyebrow">'+item.path+'</div><h1>'+item.title+'</h1><p>'+item.hint+'</p>'+
      '<section class="learn-stage"><div class="learn-label"><i></i>模拟练习</div><div id="learn-scene">'+item.view(practice)+'</div></section>'+
      '<div id="learn-feedback" role="status"></div></div><footer class="learn-bottom">'+
      button('exit','稍后再学','learn-text')+button('next',(index===lessons.length-1?'查看进度':'下一步')+icon('arrow'),'learn-cta','disabled')+'</footer>';
  }
  function finale(){
    const total=courses[course].length,n=count(course),all=n===total;
    return top(titles[course],'list')+'<div class="learn-scroll learn-intro"><div class="learn-medal">'+icon(all?'check':'trend')+'</div>'+
      '<div class="learn-eyebrow">'+titles[course]+' · '+n+' / '+total+'</div><h1>'+
      (all?(course==='basic'?'第一练，完成！':'进阶教程已完成'):'还有 '+(total-n)+' 个章节')+'</h1><p>'+
      (all?(course==='basic'?'回到训练页，选一套计划就能开始。<br>也可以继续探索排程、配片和肌群分析。':'用自己的计划试一试。<br>在「我的 › 关于杠迹」可以随时重学。'):'已记下学习进度。可以继续练习，也能稍后从「关于杠迹」回来。')+
      '</p></div><footer>'+(!all?button('start','继续未完成章节','learn-cta'):course==='basic'?button('advanced','进入进阶教程'+icon('arrow'),'learn-cta'):'')+
      button('train','回到训练页',all&&course==='advanced'?'learn-cta':'learn-text')+'</footer>';
  }
  function show(page){
    screen=page;feedback='';
    if(page==='step')courses[course][index].reset?.(practice);
    root.innerHTML=page==='welcome'?welcome():page==='directory'?directory():page==='finale'?finale():step();
    const title=root.querySelector('h1');
    title.tabIndex=-1;title.focus({preventScroll:true});
  }
  function leave(goTrain=false,interrupted=false){
    if(!root)return;
    root.remove();root=null;
    blocked.forEach(n=>n.inert=false);
    blocked=[];
    if(!interrupted)persist();
    const panel=document.getElementById('learn-menu');
    if(panel)panel.innerHTML=menu('basic')+menu('advanced');
    if(goTrain)document.querySelector('.tab-btn[data-tab=train]').click();
    else if(trigger?.isConnected)trigger.focus({preventScroll:true});
    practice=trigger=null;
  }
  function navigate(key){
    const [action,ref]=key.split(':');
    if(action==='exit'||action==='train')return leave(action==='train');
    if(action==='advanced'){course='advanced';return show('directory');}
    if(action==='list')return show('directory');
    if(action==='back'){
      if(screen==='step'&&index>0){index--;return show('step');}
      if(screen==='step'||screen==='finale')return show('directory');
      return leave();
    }
    if(action==='next'){
      if(!feedback)return;
      if(index+1===courses[course].length)return show('finale');
      index++;
    }else if(action==='start'){
      index=screen==='welcome'?0:Math.max(0,courses[course].findIndex((_,i)=>!completed(course,i)));
      if(!index&&course==='basic')practice=courses.sample();
    }else if(action==='step')index=+ref;
    else return;
    show('step');
  }
  function interact(b){
    const [key,v]=b.dataset.try.split(':'),item=courses[course][index];
    const box=root.querySelector('#learn-scene'),status=root.querySelector('#learn-feedback');
    try{
      feedback=item.act(practice,key,v||b.dataset.ref,box);
      if(feedback){
        progress[course]|=1<<index;
        persist();
      }
      box.innerHTML=item.view(practice);
      status.className='';status.textContent=feedback;
      if(feedback)status.insertAdjacentHTML('afterbegin',icon('check'));
    }catch(e){
      feedback='';status.className='learn-error';status.textContent=e.message;
    }
    root.querySelector('[data-guide=next]').disabled=!feedback;
    if(status.textContent)status.scrollIntoView({block:'nearest'});
    const focus=[...box.querySelectorAll('[data-try]')].find(n=>n.dataset.try===b.dataset.try&&n.dataset.ref===b.dataset.ref);
    (focus||box.querySelector('button')||root.querySelector('[data-guide=next]'))?.focus({preventScroll:true});
  }
  function open(kind){
    if(root)return;
    T.close();
    if(!progress)load(ui.model);
    progress.seen=true;
    enteredSession=ui.model.workout?.endedAt?null:ui.model.workout?.session;
    trigger=document.activeElement;
    course=kind==='advanced'?'advanced':'basic';practice=courses.sample();
    const app=document.getElementById('app');
    blocked=[...app.children,document.getElementById('preview-bar')].filter(node=>node&&!node.inert);
    blocked.forEach(n=>n.inert=true);
    root=document.createElement('div');root.id='walkthrough';
    root.setAttribute('role','dialog');root.setAttribute('aria-modal','true');root.setAttribute('aria-label','杠迹使用教程');
    root.onclick=e=>{
      e.stopPropagation();
      const b=e.target.closest('[data-try],[data-guide]');
      if(!b||b.disabled)return;
      if(b.hasAttribute('data-guide'))navigate(b.dataset.guide);else interact(b);
    };
    root.oninput=()=>{
      courses[course][index].edit?.(practice,root.querySelector('#learn-scene'));
      feedback='';
      root.querySelector('#learn-feedback').textContent='';
      root.querySelector('[data-guide=next]').disabled=true;
      root.querySelector('.learn-result')?.remove();
    };
    root.onkeydown=e=>{
      e.stopPropagation();
      if(e.key==='Escape'){e.preventDefault();navigate('back');}
      else if(e.target.matches('.rm-region')&&['Enter',' '].includes(e.key)){e.preventDefault();interact(e.target);}
    };
    app.append(root);
    show(kind==='welcome'?'welcome':'directory');
  }
  T.set('tutorial',open);
  T.tutorialBack=()=>{if(!root)return false;navigate('back');return true;};
  T.interruptTutorial=()=>leave(false,true);
  T.tutorialFrame=frame=>{
    if(!progress)load(frame);
    const active=frame.workout?.session&&!frame.workout.endedAt;
    if(active||frame.watchFinished){
      if(root&&(frame.watchFinished||frame.workout.session!==enteredSession))leave(false,true);
      return;
    }
    if(ui.booted||!frame.app||progress.seen||frame.history?.length||frame.personal?.measurements?.length||
      frame.personal?.name||document.documentElement.hasAttribute('data-demo'))return;
    queueMicrotask(()=>{
      if(!root&&!(ui.model.workout?.session&&!ui.model.workout.endedAt)&&ui.mode==='tabs'&&ui.tab==='train'&&!ui.overlay&&!T.panel&&!ui.model.watchFinished)open('welcome');
    });
  };
});
