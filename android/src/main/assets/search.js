'use strict';
GangjiTools.register(T=>{
  const {ctx,model,stats,prefs,save,btn,row,note,slot,set,show,close,esc}=T;
  let mode='',cache,recent;
  const aliases=[['蝴蝶机',/夹胸|蝴蝶/],['龙门架',/绳索|滑轮|龙门/],['绳索下压',/下压/],['潘德勒',/彭德|潘德|pendlay|潘得/i],['倒蹬',/腿举|倒蹬/],['高位下拉',/下拉/]];
  function matches(ex,q){
    if(aliases.some(([a,r])=>a.includes(q)&&r.test(ex.n+ex.en)))return true;
    return /^[a-z]+$/.test(q)&&Array.from(ex.n,c=>GangjiInitials[c]||c).join('').toLowerCase().includes(q);
  }
  function used(){
    const h=model().history;
    if(cache!==h){
      cache=h;recent=new Map();
      for(const w of h||[])for(const s of stats.working(w)){
        const r=recent.get(s.key)||{count:0,time:0};
        r.count++;r.time=Math.max(r.time,w.startedAt);recent.set(s.key,r);
      }
    }
    return recent;
  }
  const favorites=()=>new Set(prefs().favorites||[]);
  T.search={matches,filter(ex){
    if(!mode)return true;
    return mode==='fav'?favorites().has(ex.k):used().has(ex.k);
  },sort(items){
    if(mode==='used'||mode==='time')items.sort((a,b)=>used().get(b.k)[mode==='time'?'time':'count']-used().get(a.k)[mode==='time'?'time':'count']);
  }};
  slot('library',()=>row(...Object.entries({all:'全部',fav:'收藏',time:'最近',used:'常用'}).map(([id,text])=>btn('filter',((mode||'all')===id?'✓ ':'')+text,id))));
  set('filter',id=>{mode=id==='all'?'':id;ctx.ui.libLimit=40;ctx.refresh();});
  slot('detail',ex=>btn('favorite',favorites().has(ex.k)?'已收藏 · 移除':'☆ 收藏动作',ex.k));
  set('favorite',k=>{
    const f=favorites();if(f.has(k))f.delete(k);else f.add(k);
    save('favorites',[...f]);
    ctx.dismiss();
  });
});
