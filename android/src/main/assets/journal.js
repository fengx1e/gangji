'use strict';
LaiyingdeTools.register(T=>{
  const {ctx,model,stats,send,work,btn,row,note,input,el,val,num,select,show,slot,set,close,clone,esc}=T;
  const local=t=>new Date(t-new Date(t).getTimezoneOffset()*60000).toISOString().slice(0,16);
  const record=id=>model().history.find(w=>w.session===id);
  let backup=null;
  function commit(changes){
    const payload=changes.map(c=>({...c}));
    if(JSON.stringify(changes).length>68000||JSON.stringify(changes.map(c=>record(c.session))).length>66000)throw Error('内容较长，请拆成更小的批次。');
    backup=payload.map(c=>{
      const before=record(c.session);
      return before?{...clone(before),expected:before.rev+1}:{session:c.session,expected:1,remove:true};
    });
    send('journal',{changes:payload});close();ctx.dismiss();
  }
  // Long histories go out in several messages of whole workouts; one undo removes them all.
  const LIMIT=60000;
  function batches(list){
    const out=[];let part=[],size=0;
    for(const c of list){
      const n=JSON.stringify(c).length;
      if(n>LIMIT)throw Error((c.name||'一次训练')+' · '+stats.dayKey(c.startedAt)+' 内容过长，请删掉部分组后再导入。');
      if(part.length&&size+n>LIMIT){out.push(part);part=[];size=0;}
      part.push(c);size+=n;
    }
    if(part.length)out.push(part);
    return out;
  }
  function commitMany(changes){
    if(changes.some(c=>record(c.session)))return commit(changes);
    const parts=batches(changes.map(c=>({...c})));
    backup=changes.map(c=>({session:c.session,expected:1,remove:true}));
    for(const part of parts)send('journal',{changes:part});
    close();ctx.dismiss();
    return parts.length;
  }
  set('undoJournal',()=>{
    if(!backup||!backup.every(item=>record(item.session)?.rev===item.expected))throw Error('记录已变化，无法撤销。');
    for(const part of batches(backup))send('journal',{changes:part});
    backup=null;ctx.refresh();
  });
  slot('history',day=>row(btn('logDay','＋ 补录训练',day),backup?btn('undoJournal','撤销上次修改'):'',T.html('archive')));
  slot('record',r=>note(r.notes?._session)+Object.entries(r.notes||{}).filter(([k])=>k!=='_session').map(([k,v])=>
    note((r.moves.find(g=>g.key===k)?.name||'动作')+' · '+v)).join('')+
    row(btn('editDay','编辑',r.session),btn('repeat','再练一次',r.session),btn('asPlan','另存计划',r.session))+T.html('report',r));
  function template(r){
    const moves=[...(r.kept||[]),...r.moves].map(g=>({...g,sets:g.sets.filter(s=>s[3]).map(([id,w,n])=>{
      const m=r.marks?.[id]||{},row=[0,w,n,0,m.t||'',m.d||0];
      const goal=m.rest==null?m.target:{min:0,max:0,effort:0,...m.target,rest:m.rest};
      if(m.side||goal)row.push(m.side||"");if(goal)row.push(goal);
      return row;
    })})).filter(g=>g.sets.length);
    if(!moves.length||moves.length>24)throw Error('需要 1–24 个有完成记录的动作。');
    return {name:r.name,moves,id:0,restSeconds:r.restSeconds??90};
  }
  set('asPlan',id=>{ctx.dismiss();ctx.draft(template(record(id)));});
  set('repeat',id=>{
    if(work()?.session&&!work().endedAt)throw Error('请先结束当前训练。');
    const plan=template(record(id));ctx.dismiss();T.start(plan);
  });
  T.start=plan=>send('start',{template:plan});
  set('editDay',id=>edit(clone(record(id))));
  set('logDay',day=>{
    const end=Math.min(Date.now(),new Date(day+'T19:00').getTime());
    if(!end||day>stats.dayKey(Date.now()))throw Error('请选择今天或更早的日期。');
    const start=Math.max(+new Date(day+'T00:00'),end-3600000);
    edit({session:'manual_'+Date.now().toString(36),startedAt:start,endedAt:end,name:'补录训练',marks:{},notes:{},moves:[]});
  });
  function edit(r){
    let next=Math.max(0,...[...(r.kept||[]),...r.moves].flatMap(g=>g.sets.map(s=>s[0])))+1;
    if(r.rev!=null)r.expected=r.rev;
    const list=ctx.list();
    function draw(){
      show(r.expected!=null?'修改已完成训练':'补录训练',input('title','训练名称',r.name,'text','maxlength="30"')+
        input('start','开始',local(r.startedAt),'datetime-local')+input('end','结束',local(r.endedAt),'datetime-local')+
        input('memo','整场笔记',r.notes._session||'','text','maxlength="200"')+
        (r.kept?.length?note('替换前完成的组原样保留。'):'')+
        r.moves.map((g,i)=>{
          const log=stats.groupMeta(g).log,d=log.includes('distance');
          return '<section><b>'+esc(g.name)+'</b>'+g.sets.map(([id,w,n,done])=>{
            const m=r.marks[id]||{};
            return '<div>'+note((m.side||'')+(m.t||'')+(done?'':' · 未完成'))+
              row(!['reps','distance_time'].includes(log)?input('w'+id,'kg',w/10,'number','step=".1"'):'',
              log!=='weight_distance'?input('n'+id,log.includes('time')?'秒':'次',n,'number'):'',
              d?input('d'+id,'米',m.d||0,'number'):'',btn('removeEntry','删除',id))+'</div>';
          }).join('')+btn('insertEntry','＋ 一组',i)+'</section>';
        }).join('')+input('keyword','查找动作','','search')+'<div id="t-hits"></div>'+T.html('logOptions',r),
        '保存记录',()=>{
          flush();if(!r.name||!r.moves.length||r.startedAt<=0||r.startedAt>=r.endedAt||r.endedAt>Date.now())throw Error('请检查名称、动作及起止时间。');
          commit([r]);
        },()=>{el('keyword').oninput=()=>{
          const q=val('keyword').toLowerCase();
          el('hits').innerHTML=q?list.filter(x=>x.n.includes(q)||T.search.matches(x,q)).slice(0,10).map(x=>btn('appendEntry',x.n,x.k)).join(' '):'';
        };});
    }
    function flush(){
      T.html('credit',r);
      r.name=val('title'); r.notes._session=val('memo');
      for(const [k,id] of [['startedAt','start'],['endedAt','end']]){
        if(local(r[k])!==val(id))r[k]=Date.parse(val(id));
        if(!Number.isFinite(r[k]))throw Error('请选择起止时间。');
      }
      for(const g of r.moves)for(const s of g.sets){
        const id=s[0];
        if(el('w'+id))s[1]=Math.round(num('w'+id,0,500,.1)*10);
        if(el('n'+id))s[2]=num('n'+id,0,g.log?.includes('time')?86400:999);
        if(el('d'+id))(r.marks[id]||={}).d=num('d'+id,0,500000);
      }
    }
    set('removeEntry',id=>{flush();for(const g of r.moves)g.sets=g.sets.filter(s=>s[0]!==+id);r.moves=r.moves.filter(g=>g.sets.length);draw();});
    set('insertEntry',i=>{flush();const g=r.moves[i],s=g.sets.at(-1);g.sets.push([next++,s[1],s[2],1]);draw();});
    set('appendEntry',k=>{flush();const x=ctx.resolve(k);r.moves.push({key:k,name:x.n,...ctx.meta(x),sets:[[next++,0,10,1]]});draw();});
    draw();
  }
  T.journal={commit,commitMany,batches,template,record};
});
