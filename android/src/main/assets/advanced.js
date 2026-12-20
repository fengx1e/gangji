'use strict';
GangjiTools.register(T=>{
  const {model,work,ctx,send,set,slot,btn,row,note,select,input,val,num,el,close,show,stats,save,prefs,clone}=T;
  const types={'':'正式组',warmup:'热身组',drop:'递减组',failure:'力竭组'};
  const levels={'0':'未指定'};
  for(let i=6;i<=10;i+=.5)levels[String(i)]='RPE '+i+' · RIR '+(10-i);
  const unit=k=>prefs().units?.[stats.canonicalKey(k)]||prefs().unit||'kg';
  const lb=(weight,mark)=>mark?.lb!=null&&Math.round(mark.lb*.45359237)===weight?mark.lb/10:Math.round(weight/.45359237)/10;
  T.lb=lb;T.unit=unit;
  const change=(i,tool,params={})=>send('sessionTool',{key:work().moves[i].key,session:work().session,rev:work().rev,index:+i,tool,...params});
  const elapsed=w=>Math.max(0,(w.pausedAt||w.endedAt||Date.now())-w.startedAt-(w.pausedMs||0));
  T.elapsed=elapsed;
  slot('settings',()=>select('unit','训练重量 · 历史统计和手表统一 kg',{kg:'千克 kg',lb:'磅 lb'},prefs().unit)+
    select('weigh','开练前记录体重',{0:'关闭',1:'当天未记录时询问'},+!!prefs().weigh)+
    input('stale','忘记结束提醒 · 分钟，0 关闭',prefs().stale??180,'number'));
  slot('saveSettings',()=>{
    const stale=num('stale',0,1440);save('stale',stale);save('weigh',val('weigh')==='1');save('unit',val('unit'));
  });
  const start=T.start;
  T.start=plan=>{
    if(!prefs().weigh||model().personal.measurements?.some(m=>m.day===stats.dayKey(Date.now())&&m.weight))return start(plan);
    set('skipWeigh',()=>{close();start(plan);});
    show('今天的体重',input('weight','体重 kg','','number','step=".1"')+btn('skipWeigh','直接开练'),'记录并开练',()=>{
      send('saveProfile',{weight:num('weight',15,500,.1),name:model().personal.name||''});close();start(plan);
    });
  };
  let old,baseline;
  slot('training',w=>{
    if(old!==model().history||baseline?.session!==w.session){
      old=model().history;baseline={session:w.session,records:stats.records((old||[]).filter(r=>r.startedAt<w.startedAt))};
    }
    const pr=stats.compareRecords(baseline.records,w);
    return (w.pausedAt?note('训练已暂停 · 组间休息已取消'):note(pr.length?'暂定纪录 · '+pr.map(r=>r.name+' '+r.label).join('、'):''))+
      '<div id="t-long" class="tool-note"></div>';
  });
  T.tick=w=>{
    const n=prefs().stale??180;
    if(el('long'))el('long').textContent=n>0&&elapsed(w)>=n*60000?'训练已超过 '+n+' 分钟，请确认是否结束。':'';
  };
  set('pause',()=>send('pause',{session:work().session,rev:work().rev}));
  set('options',i=>{
    const g=work().moves[i];
    show(g.name,btn('moveNotes','备注与置顶',i)+btn('order','排序与循环',i)+btn('machine','器械档位',g.key)+btn('unit','切换单位 · '+unit(g.key),g.key));
  });
  set('unit',k=>show('动作单位',select('u','本动作优先使用',{'':'跟随全局',kg:'千克 kg',lb:'磅 lb'},prefs().units?.[stats.canonicalKey(k)])+
    note('磅输入单独保留，手机统计和手表按 0.1 kg 显示。'),'保存',()=>{
      save('units',{...prefs().units,[stats.canonicalKey(k)]:val('u')});close();
    }));
  set('lb',ref=>{
    const [i,id]=ref.split(':').map(Number),s=work().moves[i].sets.find(r=>r[0]===id);
    show('以磅记录',input('lb','重量 lb',lb(s[1],work().marks?.[id]),'number','step=".1"')+
      note('单次输入保存原始磅数和等值千克。'),'确认',()=>{
        change(i,'pounds',{id,lb:Math.round(num('lb',0,1102.3,.1)*10)});close();
      });
  });
  set('order',i=>{
    const left=work().moves.length-i,g=work().moves[i];
    const choices={0:g.circuit?'拆开当前循环组':'独立动作'};
    for(let n=2;n<=left;n++)choices[n]=n+' 个动作交替 · 至 '+work().moves[+i+n-1].name;
    show('动作顺序',row(btn('up','整组上移',i),btn('down','整组下移',i))+
      select('count','从本动作开始连续编组',choices,0)+note('每个动作做一组，每轮结束休息。做完的动作自动跳过，左右组与递减组保持相邻。'),'应用循环规则',()=>{
        change(i,'circuit',{count:+val('count')});close();
      });
  });
  for(const [op,dir] of [['up',-1],['down',1]])set(op,i=>{
    const g=work().moves[i],edge=work().moves.at(dir===1?-1:0);
    if(g===edge||g.circuit&&g.circuit===edge.circuit)throw Error('已到边界');
    change(i,'move',{dir});close();
  });
  const goal=t=>t?[t.min?(t.min===t.max?t.min:t.min+'–'+t.max)+' 次':'',t.pct?'1RM '+t.pct+'%':'',t.effort?'目标 RPE '+t.effort:'',t.rest!=null?'休息 '+t.rest+'s':''].filter(Boolean).join(' · '):'';
  slot('set',(g,i,s)=>{
    if(prefs().simple&&unit(g.key)!=='lb')return '';
    const m=work().marks?.[s[0]]||{};
    return (prefs().simple?'':btn('effort',(types[m.t]||'组型')+(m.rpe?' · RPE '+m.rpe:' / RPE'),s[0]))+
      (prefs().simple?'':note(goal(m.rest==null?m.target:{...m.target,rest:m.rest})))+(unit(g.key)==='lb'&&!['reps','distance_time'].includes(g.log)?btn('lb',lb(s[1],m)+' lb · 编辑',i+':'+s[0]):'');
  });
  set('effort',id=>{
    const m=work().marks?.[id]||{};
    show('本组实际表现',select('type','组型',types,m.t)+select('effort','实际用力程度',levels,m.rpe||0),'记录',()=>{
      send('markSet',{session:work().session,id:+id,type:val('type'),rpe:+val('effort')});close();
    });
  });
  slot('target',(g,i,s,j)=>btn('target',[types[s[4]],goal(s[7])].filter(Boolean).join(' · ')||'组目标',i+':'+j));
  set('target',ref=>{
    const [i,j]=ref.split(':').map(Number),g=ctx.ui.draft.moves[i],s=g.sets[j],t=s[7]||{};
    const range=!/time|distance/.test(g.log||'');
    show('计划 · 第 '+(j+1)+' 组',select('type','组型',types,s[4])+select('effort','目标用力程度',levels,t.effort||0)+
      (range?row(input('lo','最低次数',t.min||s[2],'number'),input('hi','最高次数',t.max||s[2],'number')):'')+
      ((g.log||'weight_reps')==='weight_reps'?input('pct','按 1RM 百分比定重量 · 留空不用',t.pct??'','number','placeholder="例如 75"'):'')+
      input('singleRest','单组休息秒数 · 留空继承',t.rest??'','number')+
      input('rest','动作休息秒数 · 留空继承',g.rest??'','number'),'应用到计划',()=>{
        const min=range?num('lo',0,999):0,max=range?num('hi',min,999):0;
        if(val('rest'))g.rest=num('rest',0,900);else delete g.rest;
        if(range)s[2]=min;s[4]=val('type');s[5]??=0;s[6]??='';
        s[7]={min,max,effort:+val('effort'),...(val('pct')?{pct:num('pct',30,110)}:{}),...(val('singleRest')?{rest:num('singleRest',0,900)}:{})};close();ctx.refresh();
      });
  });

  set('interval',()=>{
    const current=prefs().interval;
    if(current?.session===work().session && Date.now()<current.end)return countdown(current);
    show('组内间歇',select('mode','模式',{emom:'EMOM · 每分钟开始',tabata:'Tabata · 20 秒 / 10 秒',custom:'自定义'},'emom')+
      row(input('work','训练秒数',60,'number'),input('rest','休息秒数',0,'number'),input('rounds','轮数',8,'number')),
      '开始计时',()=>{
        const a=num('work',1,3600),b=num('rest',0,900),rounds=num('rounds',1,99),start=Date.now();
        const v={session:work().session,a,b,rounds,start,end:start+(a+b)*rounds*1000};save('interval',v);countdown(v);
      },()=>{el('mode').onchange=()=>{const tab=val('mode')==='tabata';el('work').value=tab?20:60;el('rest').value=tab?10:0;};});
  });
  function countdown(v){
    show('组内间歇','<h2 id="t-time"></h2>'+note('关闭窗口后可重新打开，按实际时刻恢复。'),'停止',()=>{save('interval',null);close();},()=>{
      const tick=()=>{
        const t=Math.floor((Date.now()-v.start)/1000),phase=t%(v.a+v.b);
        el('time').textContent=Date.now()>=v.end?'已完成':(1+Math.floor(t/(v.a+v.b)))+'/'+v.rounds+' · '+(phase<v.a?'训练 '+(v.a-phase):'休息 '+(v.a+v.b-phase))+' 秒';
      };
      tick();const id=setInterval(tick,250);return ()=>clearInterval(id);
    });
  }
});
