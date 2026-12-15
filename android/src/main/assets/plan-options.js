'use strict';
GangjiTools.register(T=>{
  const {ctx,stats,model,slot,btn,row,note,select,input,num,val,show,set,clone,close}=T;
  const allowed=()=>GangjiGyms.filter(GangjiGyms.current(model().personal));
  slot('draftGroup',(g,i)=>row(btn('alternate',ctx.resolve(g.alternate)?.n?'备选 · '+ctx.resolve(g.alternate).n:'添加备选动作',i),
    stats.groupMeta(g).log==='weight_reps'&&!g.sets.some(s=>s[6])?btn('sequence','组序列',i):''));
  set('alternate',i=>{
    const moves=ctx.ui.draft.moves,g=moves[i],source=ctx.resolve(g.key),ok=allowed();
    const options={'':'不设备选'};
    const recs=stats.recommendReplacements(source?.k||g.key,{
      catalog:ctx.list().filter(x=>x===source||(!x.custom&&ok(x))),
      history:model().history,excludeKeys:moves.map(m=>stats.canonicalKey(m.key)),limit:15});
    for(const {ex} of recs)options[ex.k]=ex.n;
    if(ctx.resolve(g.alternate))options[g.alternate]=ctx.resolve(g.alternate).n;
    show('器械被占时',select('alt','备选动作',options,g.alternate||'')+
      note('候选按当前场地筛选。开练前可单次替换，重新填写重量。'),'应用到计划',()=>{
        if(val('alt'))g.alternate=val('alt');else delete g.alternate;
        close();ctx.refresh();
      });
  });
  const start=T.start;
  T.start=plan=>{
    const ok=allowed(),choices=[];
    plan.moves.forEach((g,i)=>{
      const x=ctx.resolve(g.alternate);
      if(x&&ok(x)&&!plan.moves.some(m=>stats.canonicalKey(m.key)===x.k))choices.push({g,i,x});
    });
    if(!choices.length)return start(plan);
    show('确认本次器械',choices.map(({g,i,x})=>select('use'+i,g.name,{0:'保持原动作',1:'改用 '+x.n},0)).join('')+
      note('只替换本次，使用新动作默认次数和空白重量。结束时如选择更新原计划，替换也会写回。'),'继续',()=>{
      const p=clone(plan),used=new Set();
      for(const {g,i,x} of choices)if(val('use'+i)==='1'){
        if(used.has(x.k))throw Error('多个动作选用了同一个备选，请重新选择。');
        used.add(x.k);
        const meta=ctx.meta(x);
        const sets=g.sets.filter(s=>s[6]!=='R').map(()=>[0,0,meta.log==='weight_distance'?0:x.r||10,0]);
        p.moves[i]={key:x.k,name:x.n,...meta,sets,circuit:g.circuit,rest:g.rest};
      }
      close();start(p);
    });
  };
  set('sequence',i=>{
    const g=ctx.ui.draft.moves[i];
    show('追加训练组',select('style','序列',{pyramid:'金字塔 · 三组',pause:'休息暂停 · 一组加两次短组'},'pyramid')+
      input('kg','起始重量 kg',g.sets.at(-1)[1]/10,'number','step=".1"')+
      input('count','起始次数',Math.max(5,g.sets.at(-1)[2]),'number')+
      input('step','金字塔 · 每组增加 kg',2.5,'number','step=".1"')+
      input('short','休息暂停 · 短休息秒数',15,'number')+
      note('金字塔每组减两次。休息暂停保持重量，后两组各为起始次数的三分之一，向下取整。可在开练前修改。'),'追加三组',()=>{
        if(g.sets.length>27)throw Error('每个动作最多 30 组。');
        const w=Math.round(num('kg',0,500,.1)*10),n=num('count',5,999),pause=val('style')==='pause';
        const rest=pause?num('short',1,900):0,step=pause?0:Math.round(num('step',.1,250,.1)*10);
        if(w+2*step>5000)throw Error('最后一组超过重量上限。');
        for(let k=0;k<3;k++){
          const count=pause?(k?Math.floor(n/3):n):n-k*2;
          g.sets.push([0,w+step*k,count,0,'',0,'',{min:count,max:count,effort:0,...(pause&&k<2?{rest}:{})}]);
        }
        close();ctx.refresh();
      });
  });
});
