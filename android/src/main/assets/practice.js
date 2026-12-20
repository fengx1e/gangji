'use strict';
const Practice = (() => {
  // `place(h)`: where a workout happened ('' unknown); `fixed(key)`: a machine whose loads differ between gyms.
  function reference(history,w,scope,stats,place,fixed){
    const sig=(g,m)=>{
      const {log,sides,load}=stats.groupMeta(g);
      return [stats.canonicalKey(g.key),log,sides,load,m.side||'',m.t==='warmup'?'warm':'work'].join('/');
    };
    const values=new Map();
    for(const h of history){
      if(!h.endedAt||h.startedAt>=w.startedAt||scope && (!w.templateId||h.templateId!==w.templateId))continue;
      const where=place?place(h):'',here=place?place(w):'';
      for(const s of stats.sets(h)){
        if(here&&where&&where!==here&&fixed?.(s.key))continue;
        const key=sig(s,{side:s.side,t:s.type});
        if(!values.has(key)||values.get(key).at<h.startedAt)values.set(key,{at:h.startedAt,sets:[]});
        const list=values.get(key);
        if(list.at===h.startedAt)list.sets.push(s);
      }
    }
    return session=>{
      const result=new Map(), indices=new Map();
      for(const g of session.moves)for(const s of g.sets){
        const k=sig(g,session.marks?.[s[0]]||{}), i=indices.get(k)||0;
        const value=values.get(k)?.sets[i];
        indices.set(k,i+1);
        if(value)result.set(s[0],value);
      }
      return result;
    };
  }

  // Inventory counts pairs. Find the largest feasible load not above target.
  function plates(target,bar,stock){
    const capacity=Math.max(0,Math.round((target-bar)*50));
    const dp=new Map([[0,[]]]);
    for(const [p,n] of stock)for(let i=0;i<n;i++)for(const [sum,items] of Array.from(dp).reverse()){
      const v=sum+Math.round(p*100);
      if(v<=capacity&&(!dp.has(v)||dp.get(v).length>items.length+1))dp.set(v,[...items,p]);
    }
    const best=Math.max(...dp.keys());
    return {side:dp.get(best),total:bar+best/50};
  }
  return {reference,plates};
})();
GangjiTools.register(T=>{
  const {ctx,work,model,stats,esc,btn,row,input,select,num,note,show,set,slot,close,send,save,prefs,val,el}=T;
  let cache,previous;
  function prepare(w){
    const h=model().history,scope=!!prefs().samePlan;
    const place=T.gymOf?(r=>r.session===w.session?GangjiGyms.current(model().personal)?.id||'':T.gymOf(r)):null;
    const here=place?place(w):'';
    if(cache?.history!==h||cache.session!==w.session||cache.scope!==scope||cache.here!==here)
      cache={history:h,scope,here,session:w.session,lookup:Practice.reference(h||[],w,scope,stats,place,T.fixedMachine)};
    previous=cache.lookup(w);
  }
  const tool=(g,index,tool,values)=>send('sessionTool',{tool,session:work().session,rev:work().rev,key:g.key,index,...values});
  slot('training',w=>{prepare(w);return row(btn('settings','训练设置'),btn('sessionNote',w.notes?._session?'查看笔记':'整场笔记'),btn('extras','训练工具'),btn('pause',w.pausedAt?'继续训练':'暂停'));});
  set('extras',()=>show('训练工具',row(btn('plates','杠铃配片'),btn('interval','间歇计时'),btn('rackStep','器械档位'))+btn('undoLive','撤销上一步')));
  set('undoLive',()=>{const {session,rev}=work();close();send('undoLive',{session,rev});});
  slot('group',(w,g,i)=>{
    const notes=model().personal?.notes||{},p=notes[stats.storedKey(notes,g.key)];
    return note(p?'置顶 · '+p:'')+note(w.notes?.[g.key])+row(btn('options',g.circuit?'循环设置':'动作设置',i),btn('rests','休息 '+(g.rest??w.restSeconds)+'s',i),
       ...(['weight_reps','bw_reps'].includes(stats.groupMeta(g).log)?[btn('ramp','阶梯热身',i)]:[]));
  });
  slot('set',(g,i,s)=>{
    const prev=previous?.get(s[0]);
    if(!prev||prefs().simple)return '';
    const text=ctx.brief(prev,Math.round(prev.weight*10),prev.reps,prev.distance,prev.side);
    return '<button type="button" class="tool-history" data-tool="fill" data-ref="'+i+':'+s[0]+'" '+(s[3]?'disabled':'')+'>上次 '+esc(text)+(s[3]?'':'  ↙')+'</button>';
  });
  set('fill',ref=>{
    const [i,id]=ref.split(':').map(Number), g=work().moves[i],s=g.sets.find(r=>r[0]===id),p=previous.get(id);
    const kg=Math.round(p.weight*10);
    if(s[3])return;
    const apply=()=>{tool(g,i,'fill',{id,kg,reps:p.reps,distance:p.distance});close();};
    if(s[1]||s[2]||work().marks?.[id]?.d)show('填入上次表现',note('将本组 '+ctx.brief(stats.groupMeta(g),s[1],s[2],work().marks?.[id]?.d||0)+' 改为 '+ctx.brief(p,kg,p.reps,p.distance)+'。其余组不变。'),'仅替换本组',apply);
    else apply();
  });
  function notes(k){
    const session=work().session,p=model().personal?.notes||{},pin=stats.storedKey(p,k);
    const area=(id,title,v)=>'<label>'+title+'<textarea id="t-'+id+'" maxlength="200">'+esc(v)+'</textarea></label>';
    show(k==='_session'?'整场笔记':'动作备注',(k==='_session'?'':area('pin','置顶 · 下次仍显示',p[pin]))+
      area('note','仅本次',work().notes?.[k]),'保存',()=>{
        if(k!=='_session'&&val('pin')!==(p[pin]||''))send('pinNote',{key:pin,text:val('pin')});
        send('moveNote',{key:k,text:val('note'),session});close();
      });
  }
  set('sessionNote',()=>notes('_session'));
  set('moveNotes',i=>notes(work().moves[i].key));
  set('rests',i=>{
    const g=work().moves[i];
    const ids=Object.fromEntries(g.sets.map(([id],idx)=>[id,'第 '+(idx+1)+' 组']));
    show('独立休息',select('scope','适用范围',{0:'整个动作',...ids},0)+input('secs','秒数 · 留空继承，0 关闭',g.rest??'','number')+
      note('单组优先，其次是动作和本次训练。当前整场 '+work().restSeconds+' 秒。'),'保存',()=>{
        const seconds=val('secs')===''?-1:num('secs',0,900);
        tool(g,+i,'rest',{id:+val('scope'),seconds});close();
      },()=>{el('scope').onchange=()=>{el('secs').value=(+val('scope')?work().marks?.[val('scope')]?.rest:g.rest)??'';};});
  });
  set('settings',()=>show('训练设置',
    select('scope','逐组上次表现',{all:'全部训练',same:'仅同一计划'},prefs().samePlan?'same':'all')+
    select('simple','训练显示',{0:'完整',1:'简洁 · 隐藏上次和组目标提示'},+!!prefs().simple)+
    select('alert','休息到点提醒',{none:'关闭',sound:'声音',buzz:'振动',both:'声音和振动',voice:'语音'},prefs().alert||'none')+
    note(model().app?.localOnly?'声音、语音及振动提醒当前仅在 Android 手机生效。':'提醒遵循系统声音和后台设置。')+
    (model().app?.localOnly?'':reminderFields())+
    select('lang','语言 · Language',{zh:'中文',en:'English',auto:'跟随系统 · System'},prefs().lang||'zh')+
    note('英文界面覆盖按钮、表单、提示和动作名称；动作的详细说明和器械图鉴暂时只有中文。')+T.html('settings'),
    '保存设置',()=>{
      T.html('saveSettings');
      save('samePlan',val('scope')==='same');save('simple',val('simple')==='1');save('alert',val('alert'));
      if(!model().app?.localOnly){
        const at=val('remindAt'),next=at?{at,gap:+val('remindGap')}:null;
        if(JSON.stringify(next)!==JSON.stringify(prefs().reminder??null))save('reminder',next);
      }
      if(val('lang')!==(prefs().lang||'zh'))save('lang',val('lang'));
      close();
    }));
  // Training-day reminder: a time of day, and for rotations or no schedule, how many days without training.
  function reminderFields(){
    const r=prefs().reminder||{},times={'':'关闭'};
    for(let m=6*60;m<=22*60;m+=30){const t=String(Math.floor(m/60)).padStart(2,'0')+':'+String(m%60).padStart(2,'0');times[t]=t;}
    const fixed=prefs().schedule&&prefs().schedule.method!=='rotate';
    return select('remindAt','训练日提醒',times,r.at||'')+
      select('remindGap',fixed?'按周排程时只在训练日提醒':'隔几天没练时提醒',{0:'不按间隔提醒',2:'隔 2 天',3:'隔 3 天',4:'隔 4 天',7:'隔 7 天'},r.gap??2)+
      note(fixed?'按周排程：到点提醒当天的计划，通知里可以直接开练；当天已练过就不提醒。':
        '轮换或没有排程：到点时如果已经隔了设定的天数没练，就提醒下一练。当天已练过或正在训练时不提醒。');
  }
  slot('profile',()=>btn('settings','训练设置'));
  // The saved language wins over the copy the page kept for its first paint.
  slot('frame',f=>{window.GangjiLang?.set(f?.personal?.tools?.lang||'zh');});
  slot('pad',ov=>btn('plates','配片',ctx.pad(ov)/10));
  set('plates',target=>{
    const r=T.rack();
    show('杠铃配片',input('total','目标总重 kg',+target||60,'number')+
      row(input('bar','空杆 kg',r.bar,'number'),input('step','训练步进 kg',r.step,'number'))+
      input('stock','片重 × 对数（用逗号分隔）',r.stock.map(x=>x.join('×')).join(', '))+
      '<section id="t-result"></section>'+note('按当前场地保存库存。左右两边相同，结果不超过目标，空杆过重时单独提示。'),
      '保存器械配置',()=>{const data=calc();T.saveRack(data);close();},
      root=>{root.oninput=()=>{try{calc();}catch(e){el('result').textContent=e.message;}};calc();});
    function calc(){
      const bar=num('bar',0,500,.1),step=num('step',.1,100,.05),total=num('total',0,500,.1);
      const stock=val('stock').split(/[,，]/).map(v=>v.split(/[xX×*]/).map(Number));
      if(stock.length>16||!stock.every(([p,n])=>p>=.05&&p<=100&&Number.isInteger(n)&&n>=0&&n<=12&&Math.abs(p*20-Math.round(p*20))<1e-6))throw Error('请输入片重和对数，例如 20×2,5×1');
      const match=Practice.plates(total,bar,stock);
      el('result').textContent='每边 '+(match.side.join(' + ')||'无片')+' · 可达 '+match.total.toFixed(1)+' kg · 差 '+(total-match.total).toFixed(1)+' kg';
      return {bar,step,stock};
    }
  });
  set('ramp',i=>{
    const w=work(),g=w.moves[i],{bar,step,pin}=T.machine(g);
    if(g.sets.some(s=>w.marks?.[s[0]]?.t==='warmup'))throw Error('已有热身组，请先检查现有记录。');
    const load=T.loads?T.loads(g):null;
    const plan=stats.warmup(g.sets[0][1]/10,{bar,step}).map(p=>{
      if(pin?.length)p.weight=pin.filter(v=>v<=p.weight).at(-1)||0;
      else if(load?.list)p.weight=load.floor(p.weight);
      return p;
    }).filter((p,j,all)=>p.weight>0&&(!j||p.weight>all[j-1].weight));
    if(!plan.length||plan.length+g.sets.length>30)throw Error('请检查首组重量、步进或组数。');
    show('阶梯热身',note(plan.map(p=>p.weight+' kg × '+p.reps+' 次').join('\n'))+note('按当前场地步进估算，请确认器械可用。'),'插入 '+plan.length+' 组',()=>{
      tool(g,+i,'ramp',{sets:plan.map(p=>[Math.round(p.weight*10),p.reps])});close();
    });
  });
});
