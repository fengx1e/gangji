'use strict';
LaiyingdeTools.register(T=>{
  const {model,stats,save,prefs,btn,row,note,select,show,el,val,slot,set,esc,clone,close}=T;
  const plans=()=>model().templates||[], plan=id=>plans().find(p=>p.id===Number(id));
  const day=t=>stats.dayKey(t), today=()=>day(Date.now());
  const names=()=>Object.fromEntries(plans().map(p=>[p.id,p.name]));
  function next(includeDeferred=false){
    const s=prefs().schedule;
    if(!s)return null;
    const done=model().history.filter(w=>w.endedAt>=s.since);
    if(s.method==='rotate'){
      const order=s.order.filter(id=>plan(id));
      if(!order.length)return null;
      let index=0;
      for(const w of done.slice().reverse())if(w.templateId===order[index])index=(index+1)%order.length;
      if(!includeDeferred&&s.defer>today())return null;
      return plan(order[(index+(s.skip||0))%order.length]);
    }
    const id=s.exceptions?.[today()]??s.week[new Date().getDay()];
    return done.some(w=>w.templateId===+id&&day(w.startedAt)===today())?null:plan(id);
  }
  T.next=next;
  // The home page's schedule tile and 下一练 card read from here.
  T.scheduleInfo=()=>{
    const s=prefs().schedule,p=next(),waiting=!p&&next(true);
    const detail=!s?'':s.method==='rotate'?'共 '+s.order.filter(id=>plan(id)).length+' 套轮换':
      '每周 '+Object.values(s.week||{}).filter(id=>plan(id)).length+' 天';
    return {on:!!s,method:s?modes[s.method]||modes.off:'',detail,next:p,waiting:waiting?{plan:waiting,date:s.defer}:null};
  };
  set('planned',id=>{if(T.work()?.session&&!T.work().endedAt)throw Error('请先结束当前训练');T.start(plan(id));});
  slot('logOptions',r=>r.rev==null&&prefs().schedule?select('credit','计入排程 · 仅在排程生效期内',{0:'仅补录，不推进',...names()},r.templateId||0):'');
  slot('credit',r=>{if(el('credit'))r.templateId=+val('credit');});
  const weekdays='日一二三四五六';
  const dateOf=d=>new Date(d+'T12:00:00');
  const offset=(d,n)=>{const v=dateOf(d);v.setDate(v.getDate()+n);return day(v);};
  const dateText=d=>{const v=dateOf(d);return (v.getMonth()+1)+' 月 '+v.getDate()+' 日';};
  const modes={off:'不安排',fixed:'固定星期',rotate:'完成后轮换'};
  const action=(op,label,attrs='')=>'<button type="button" data-sc="'+op+'" '+attrs+'>'+label+'</button>';
  const arrow='<svg width="18" height="18" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m7 4 6 6-6 6"/></svg>';
  function pageStart(key,month){
    const d=dateOf(key);
    return month?day(new Date(d.getFullYear(),d.getMonth(),1)):day(stats.startOfWeek(d));
  }
  function calendar(cursor,selected,month,first,marked){
    const start=pageStart(cursor,month),d=dateOf(start),y=d.getFullYear(),m=d.getMonth();
    const last=month?day(new Date(y,m+1,0)):offset(start,6);
    const from=month?(d.getDay()+6)%7:0;
    const label=month||start.slice(0,7)===last.slice(0,7)?y+' 年 '+(m+1)+' 月':
      dateText(start)+' – '+dateText(last);
    let cells='<i></i>'.repeat(from);
    for(let key=start;key<=last;key=offset(key,1)){
      const p=marked(key),now=key===today();
      cells+=action('date',String(dateOf(key).getDate()),'data-date="'+key+'" aria-label="'+key+
        (p?' · '+esc(p.name):'')+'" aria-pressed="'+(selected===key)+'"'+(now?' aria-current="date"':'')+
        (p?' class="scheduled"':'')+(key<first?' disabled':''));
    }
    const unit=month?'月':'周';
    return '<div class="sc-head">'+action('expand',label+arrow,'aria-expanded="'+month+'" aria-label="'+label+'，切换到'+(month?'周':'月')+'视图"')+
      (first<start||first>last?action('home',first===today()?'今天':'明天','aria-label="回到起始日期"'):'')+
      action('prev',arrow,'aria-label="上一'+unit+'"'+(start<=first?' disabled':''))+
      action('next',arrow,'aria-label="下一'+unit+'"')+'</div>'+
      '<div class="sc-dates"><div class="cal-weekdays">'+[...'一二三四五六日'].map(w=>'<span>'+w+'</span>').join('')+
      '</div><div class="cal-grid">'+cells+'</div></div>';
  }
  function shift(key,month,n){
    const d=dateOf(key);
    return month?day(new Date(d.getFullYear(),d.getMonth()+n,1)):offset(key,n*7);
  }
  function adjust(s,p,op,target){
    if(s.method==='rotate'){
      const ids=s.order.filter(id=>plan(id));
      const n=ids.indexOf(p.id)+(op==='skip'?1:0);
      s.order=ids.slice(n).concat(ids.slice(0,n));
      s.since=Date.now();s.defer=op==='move'?target:ids.length===1?offset(today(),1):'';
      delete s.skip;
    }else{
      s.exceptions={...s.exceptions,[today()]:0};
      if(op==='move')s.exceptions[target]=p.id;
    }
    return s;
  }
  set('schedule',()=>{
    const original=clone(prefs().schedule||{}),now=today(),due=next(),upcoming=due||next(true);
    const initial=original.method||'off',items=plans().slice();
    const week=Array.from({length:7},(_,i)=>plan(original.week?.[i])?.id||0);
    const enabled=new Set(items.filter(p=>!original.order||original.order.includes(p.id)).map(p=>p.id));
    const order=()=>items.filter(p=>enabled.has(p.id)).map(p=>p.id);
    const baseWeek=week.join(),baseOrder=order().join();
    let mode=initial,selected=now,cursor=now,month=false,op='',target='';
    const changed=()=>mode!==initial||(mode==='fixed'&&week.join()!==baseWeek)||(mode==='rotate'&&order().join()!==baseOrder);
    const weekday=key=>dateOf(key).getDay();
    const fixed=key=>plan((!changed()?original.exceptions?.[key]:undefined)??week[weekday(key)]);
    const first=()=>op==='move'?offset(now,1):now;
    const current=()=>changed()?plan(order()[0]):upcoming;
    function describe(key){
      if(mode==='fixed')return fixed(key);
      const dueDate=!changed()&&original.defer>now?original.defer:now;
      return key===dueDate?current():null;
    }
    function focus(){
      const p=describe(selected),isToday=selected===now;
      let short=(isToday?'今天':dateText(selected))+' · 周'+weekdays[weekday(selected)];
      let title=p?.name||(mode==='fixed'?'休息日':'完成当前计划后轮换');
      let actions='';
      if(op){
        title=due.name;
        short=op==='skip'?'跳过今天的计划':target?'改至 '+dateText(target)+' · 周'+weekdays[weekday(target)]:'选择新的训练日期';
        actions=action('cancel','取消');
      }else if(!changed()&&due&&isToday){
        actions=action('skip','跳过')+action('move','改期');
      }else if(!changed()&&due&&!isToday){
        actions=action('move','移到这天');
        title=mode==='rotate'?due.name:title;
        if(mode==='rotate')short+=' · 可改期';
      }else if(!changed()&&isToday&&mode==='fixed'&&p&&!due){
        short+=' · 已完成';
      }else if(mode==='rotate'&&!changed()&&!due&&upcoming){
        short='下一练 · '+dateText(original.defer);
        title=upcoming.name;
      }
      const conflict=op==='move'&&target&&mode==='fixed'&&fixed(target);
      return '<div class="sc-focus" aria-live="polite"><div><small>'+short+'</small><strong>'+esc(title)+'</strong></div>'+actions+'</div>'+
        (conflict?'<p class="sc-warning">这天已有「'+esc(conflict.name)+'」，确认后将替换当日安排。</p>':'');
    }
    function choices(){
      const rotate=mode==='rotate',index=weekday(selected),ids=order();
      const queue=rotate&&!changed()&&original.order?original.order.filter(id=>plan(id)):ids;
      const choices=rotate?[...queue.map(plan),...items.filter(p=>!enabled.has(p.id))]:[{id:0,name:'休息'},...items];
      return '<section class="sc-options"><header><b>'+(rotate?'轮换顺序':'每周'+weekdays[index])+'</b><small>'+
        (rotate?'已选 '+ids.length+' 项':'每周重复')+'</small></header>'+
        choices.map(p=>{
          const on=rotate?enabled.has(p.id):week[index]===p.id;
          const badge=rotate?'<i>'+(on?queue.indexOf(p.id)+1:'–')+'</i>':'';
          return action('plan',badge+'<span>'+esc(p.name)+'</span><i class="sc-check">'+(on?'✓':'')+'</i>',
            'data-id="'+p.id+'" aria-pressed="'+on+'"');
        }).join('')+'</section>';
    }
    function draw(){
      const panel=T.panel,dirty=changed();
      panel.querySelector('.tool-alert').textContent='';
      for(const b of panel.querySelectorAll('[data-method]')){
        b.classList.toggle('on',b.dataset.method===mode);
        b.setAttribute('aria-pressed',String(b.dataset.method===mode));
      }
      const ok=el('ok');
      ok.disabled=op==='move'&&!target;
      ok.textContent=op==='move'?(target?'确认改至 '+dateText(target):'请选择日期'):op==='skip'?'确认跳过':dirty?'保存排程':'完成';
      const help=op==='move'?'只调整这一次，选择明天或之后的日期。':op==='skip'?
        (mode==='rotate'&&enabled.size>1?'跳到轮换中的下一项。':'仅跳过今天，其他日期不变。'):
        mode==='off'?'可按固定星期安排训练，或在每次完成后轮换到下一项。':
        mode==='fixed'?'点日期，再选择每周这一天的计划。圆点表示已安排训练。':
        '按训练页的顺序轮换，完成当前计划后才会前进。';
      el('schedule').innerHTML=(mode==='off'?'':'<section class="sc-card">'+
        calendar(cursor,op==='move'?target:selected,month,first(),describe)+focus()+'</section>')+
        note(help)+(mode==='off'||op?'':choices())+
        (dirty&&initial!=='off'?note(mode==='off'?'保存后清除当前排程，保留训练记录。':'保存后从今天重新计算，原有单次改期将清除。'):'');
    }
    function page(n){
      const start=pageStart(cursor,month);
      if(n<0&&start<=first())return;
      cursor=shift(start,month,n);
      if(!op)selected=cursor<now?now:cursor;
      else if(op==='move')target='';
      draw();
    }
    function handle(b){
      switch(b.dataset.sc){
        case 'mode':
          if(b.dataset.method===mode)return;
          mode=b.dataset.method;selected=cursor=now;month=false;op=target='';break;
        case 'expand':month=!month;break;
        case 'prev':return page(-1);
        case 'next':return page(1);
        case 'home':cursor=first();if(!op)selected=now;target='';break;
        case 'date':
          if(op==='skip')return;
          if(op==='move')target=b.dataset.date;
          else selected=b.dataset.date;
          cursor=b.dataset.date;break;
        case 'plan':{
          const id=+b.dataset.id;
          if(mode==='fixed')week[weekday(selected)]=id;
          else if(enabled.has(id))enabled.delete(id);
          else enabled.add(id);
          break;
        }
        case 'cancel':op=target='';month=false;cursor=selected=now;break;
        case 'move':
          op='move';month=true;target=selected===now?'':selected;cursor=target||first();break;
        case 'skip':op='skip';break;
      }
      draw();
    }
    function submit(){
      if(now!==today()||JSON.stringify(original)!==JSON.stringify(prefs().schedule||{}))
        throw Error('日期或排程已变化，请重新打开排程。');
      if(op){
        if(!due||next()?.id!==due.id)throw Error('待练计划已变化，请重新打开排程。');
        if(op==='move'&&target<=now)throw Error('请选择未来日期。');
        save('schedule',adjust(original,due,op,target));
      }else if(changed()){
        if(mode==='rotate'&&!enabled.size)throw Error('请至少选择一个计划。');
        save('schedule',mode==='off'?null:{method:mode,week,order:order(),since:Date.now()});
      }
      close();
    }
    const tabs=Object.entries(modes).map(([id,label])=>action('mode',label,'class="ins-seg-btn" data-method="'+id+'"')).join('');
    show('排程与轮换','<div class="ins-seg sc-modes" data-target="schedule">'+tabs+'</div><div id="t-schedule"></div>','完成',submit,panel=>{
      draw();
      const root=panel.querySelector('.sheet-body');
      let start;
      root.onclick=e=>{const b=e.target.closest('[data-sc]');if(b&&!b.disabled)handle(b);};
      root.onpointerdown=e=>{start=e.isPrimary&&e.target.closest('.sc-dates')?{x:e.clientX,y:e.clientY}:null;};
      root.onpointercancel=()=>{start=null;};
      root.onpointerup=e=>{
        if(!start)return;
        const dx=e.clientX-start.x,dy=e.clientY-start.y;start=null;
        if(Math.abs(dx)>44&&Math.abs(dx)>Math.abs(dy)*1.5)page(dx<0?1:-1);
      };
    });
  });
});
