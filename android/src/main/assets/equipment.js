'use strict';
GangjiTools.register(T=>{
  const {model,stats,prefs,input,show,val,save,close,set,note,num,ctx}=T;
  const key=()=> 'rack_'+(GangjiGyms.current(model().personal)?.id||'default');
  const rack=()=>prefs()[key()]||{bar:20,stock:[[25,2],[20,4],[15,2],[10,2],[5,1],[2.5,1],[1.25,1]],step:2.5};
  const store=patch=>save(key(),{...rack(),...patch});
  T.rack=rack;
  T.saveRack=store;
  T.machine=g=>{
    const r=rack(),override=r.machines?.[stats.canonicalKey(g.key)],eq=ctx.resolve(g.key)?.e;
    const step=override?.step||(eq==='哑铃'?r.db||2:r.step);
    const pin=override?.pin?.length?override.pin:['固定器械','绳索'].includes(eq)?r.pin:undefined;
    return {step,pin,bar:eq==='杠铃'?r.bar:0};
  };
  function pins(){
    const list=val('pin')?val('pin').split(/[,，]/).map(Number):[];
    if(list.length>100||list.some(n=>!Number.isFinite(n)||n<=0||n>500||Math.round(n*10)/10!==n))
      throw Error('请填写最多 100 个档位，单位 kg，保留一位小数。');
    return [...new Set(list)].sort((a,b)=>a-b);
  }
  set('rackStep',()=>{
    const r=rack();
    show('本场地的器械档位',input('db','哑铃每只步进 kg',r.db||2,'number')+
      input('pin','插销可选重量 kg，逗号分隔',(r.pin||[]).join(',')),'保存',()=>{
        store({db:num('db',.1,100,.1),pin:pins()});close();
      });
  });
  set('machine',id=>{
    const k=stats.canonicalKey(id),machines={...rack().machines},v=machines[k]||{};
    show(ctx.resolve(k)?.n||'本动作器械',note('仅在当前场地使用，按动作的计重方式填写。优先使用可选档位。全部留空恢复场地设置。')+
      input('step','本动作步进 kg',v.step||'','number')+input('pin','可选重量 kg，逗号分隔',(v.pin||[]).join(',')),'保存',()=>{
        const pin=pins(),step=val('step')?num('step',.1,100,.1):null;
        if(step||pin.length)machines[k]={pin,step};else delete machines[k];
        store({machines});close();
      });
  });
});
