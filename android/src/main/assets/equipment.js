'use strict';
GangjiTools.register(T=>{
  const {model,stats,prefs,input,select,show,val,save,close,set,note,num,ctx}=T;
  const key=()=> 'rack_'+(GangjiGyms.current(model().personal)?.id||'default');
  const rack=()=>prefs()[key()]||{bar:20,stock:[[25,2],[20,4],[15,2],[10,2],[5,1],[2.5,1],[1.25,1]],step:2.5};
  const store=patch=>save(key(),{...rack(),...patch});
  T.rack=rack;
  T.saveRack=store;
  // The machine an exercise uses, so one weight stack serves every exercise done on it.
  const index=window.GangjiGymIndex;
  const deviceOf=k=>index?.requirements.get(k)?.find(id=>index.weighted.has(id))||'';
  T.deviceOf=deviceOf;
  T.machine=g=>{
    const r=rack(),k=stats.canonicalKey(g.key),override=r.machines?.[k],eq=ctx.resolve(g.key)?.e;
    const shared=r.devices?.[deviceOf(k)];
    const step=override?.step||shared?.step||(eq==='哑铃'?r.db||2:r.step);
    const pin=override?.pin?.length?override.pin:shared?.pin?.length?shared.pin:['固定器械','绳索'].includes(eq)?r.pin:undefined;
    return {step,pin,bar:eq==='杠铃'?r.bar:0};
  };
  function pins(){
    const list=val('pin')?val('pin').split(/[,，]/).map(Number):[];
    if(list.length>100||list.some(n=>!Number.isFinite(n)||n<=0||n>500||Math.round(n*10)/10!==n))
      throw Error('请填写最多 100 个档位，单位 kg，保留一位小数。');
    return [...new Set(list)].sort((a,b)=>a-b);
  }
  set('rackStep',()=>{
    const r=rack(),here=GangjiGyms.current(model().personal)?.id||'default';
    const others=(model().personal?.gyms?.items||[]).filter(g=>g.id!==here&&prefs()['rack_'+g.id]);
    show('本场地的器械档位',input('db','哑铃每只步进 kg',r.db||2,'number')+
      input('pin','插销可选重量 kg，逗号分隔',(r.pin||[]).join(','))+
      (others.length?select('copy','从其他场地复制',{'':'不复制',...Object.fromEntries(others.map(g=>[g.id,g.name]))},''):'')+
      note(Object.keys(r.devices||{}).length?'已按器械保存 '+Object.keys(r.devices).length+' 台的档位。':''),'保存',()=>{
        if(val('copy')){save(key(),JSON.parse(JSON.stringify(prefs()['rack_'+val('copy')])));close();return;}
        store({db:num('db',.1,100,.1),pin:pins()});close();
      });
  });
  set('machine',id=>{
    const k=stats.canonicalKey(id),r=rack(),machines={...r.machines},devices={...r.devices},code=deviceOf(k);
    const label=code?index.labels[code]:'',count=code?(index.actions(code)||[]).length:0;
    const v=machines[k]||(code&&devices[code])||{};
    show(ctx.resolve(k)?.n||'本动作器械',note('仅在当前场地使用，按动作的计重方式填写。优先使用可选档位。全部留空恢复场地设置。')+
      input('step','步进 kg',v.step||'','number')+input('pin','可选重量 kg，逗号分隔',(v.pin||[]).join(','))+
      (code?select('scope','适用范围',{device:label+' · 用这台器械的 '+count+' 个动作',move:'仅本动作'},machines[k]?'move':'device'):''),'保存',()=>{
        const pin=pins(),step=val('step')?num('step',.1,100,.1):null,value=step||pin.length?{pin,step}:null;
        if(code&&val('scope')==='device'){delete machines[k];if(value)devices[code]=value;else delete devices[code];}
        else if(value)machines[k]=value;else delete machines[k];
        store({machines,devices});close();
      });
  });
});
