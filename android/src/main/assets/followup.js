'use strict';
GangjiTools.register(T=>{
  const {ctx,stats,slot,set,btn,row,show,note,select,model,val,clone,close,send,input}=T;
  slot('report',r=>btn('impression','练后感受',r.session));
  set('impression',id=>{
    const r=T.journal.record(id),text=r.notes?._session||'';
    const prefix=/^【感受 · (轻松|适中|吃力|疲惫)】\s*/;
    show('练后感受',select('rating','整体感受',{'':'不标记',轻松:'轻松',适中:'适中',吃力:'吃力',疲惫:'疲惫'},text.match(prefix)?.[1]||'')+
      '<label>整场笔记<textarea maxlength="200" id="t-remark">'+T.esc(text.replace(prefix,''))+'</textarea></label>'+
      note('记录在整场笔记中，随训练一起备份。可在「记录」页撤销。'),'保存',()=>{
        const memo=(val('rating')?'【感受 · '+val('rating')+'】 ':'')+val('remark');
        if(memo.length>200)throw Error('含感受标签最多 200 字。');
        T.journal.commit([{...r,expected:r.rev,notes:{...r.notes,_session:memo}}]);
      });
  });
  slot('about',()=>btn('community','问题反馈与截图'));
  set('community',()=>{
    const url='https://github.com/fengx1e/gangji/issues/new';
    show('社区反馈',note('GitHub 议题公开可见。可在外部浏览器中填写复现步骤、预期结果和实际表现，并自行添加打码截图。请遮挡姓名、身体数据、设备标识和密钥。来硬的不会附带日志或训练记录。')+
      input('address','反馈地址',url,'text','readonly'),model().app.localOnly?'关闭':'打开 GitHub',()=>{
        close();if(!model().app.localOnly)send('source',{url});
      });
  });
  slot('archive',()=>model().history.length?btn('reconcile','整理重复动作'):'');
  set('reconcile',()=>{
    const keys=new Map();
    for(const w of model().history)for(const g of w.moves)keys.set(g.key,g.name);
    if(!keys.size)throw Error('暂时没有训练记录。');
    const choices=Object.fromEntries([...keys].map(([k,n])=>[k,n+' · '+k]));
    show('合并历史中的动作',select('from','原动作',choices)+
      input('into','目标动作名或编号','','search')+'<div id="t-hits"></div>'+
      note('选择正确的目标动作后预览。仅处理计量方式一致的历史组，保留模板和动作库原项。可整批撤销。'),null,null,()=>{
        T.el('into').oninput=()=>{
          const q=val('into').toLowerCase();
          T.el('hits').innerHTML=q?ctx.list().filter(x=>x.n.includes(q)||x.k===q||T.search.matches(x,q)).slice(0,12)
            .map(x=>btn('mergeInto',x.n,x.k)).join(''):'';
        };
      });
  });
  set('mergeInto',k=>{
    const x=ctx.resolve(k),from=val('from'),target=ctx.meta(x);
    if(k===from)throw Error('请选择不同的动作。');
    const changes=[];let skipped=0,sets=0;
    const metaMatches=g=>['log','load','sides'].every(f=>stats.groupMeta(g)[f]===target[f]);
    for(const source of model().history){
      const affected=source.moves.filter(g=>g.key===from);
      if(!affected.length)continue;
      if(!affected.every(metaMatches)||source.kept?.some(g=>g.key===from)||source.notes?.[from]&&source.notes?.[k]){
        skipped++;continue;
      }
      const r=clone(source);
      for(const g of r.moves)if(g.key===from){g.key=k;g.name=x.n;sets+=g.sets.length;}
      if(r.notes?.[from]){r.notes[k]=r.notes[from];delete r.notes[from];}
      r.expected=r.rev;changes.push(r);
    }
    if(!changes.length)throw Error('没有可安全合并的记录，请核对计量方式、备注和原动作。');
    show('确认整理历史',note(from+' → '+x.n+' · '+changes.length+' 场，共 '+sets+' 组。'+
      (skipped?'计量或备注有冲突、含替换前记录等原因跳过 '+skipped+' 场。':'')+'保留组值，训练统计将重新计算。'),'确认合并',()=>T.journal.commit(changes));
  });
});
