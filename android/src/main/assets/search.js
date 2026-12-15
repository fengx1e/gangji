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
  let savedKeys, favoriteSet;
  function favorites(){
    const keys=prefs().favorites;
    if(!favoriteSet||savedKeys!==keys){
      favoriteSet=new Set(keys||[]);
      savedKeys=keys;
    }
    return favoriteSet;
  }
  T.search={matches,get mode(){return mode;},filter(ex){
    if(!mode)return true;
    return mode==='fav'?favorites().has(ex.k):used().has(ex.k);
  },sort(items){
    if(mode==='used'||mode==='time')items.sort((a,b)=>used().get(b.k)[mode==='time'?'time':'count']-used().get(a.k)[mode==='time'?'time':'count']);
  }};
  slot('library',()=>row(...Object.entries({all:'全部',fav:'收藏',time:'最近',used:'常用'}).map(([id,text])=>btn('filter',((mode||'all')===id?'✓ ':'')+text,id))));
  set('filter',id=>{mode=id==='all'?'':id;ctx.ui.libLimit=40;ctx.refresh();document.getElementById('lib-right')?.scrollTo(0,0);});
  slot('detail',ex=>btn('favorite',favorites().has(ex.k)?'已收藏 · 移除':'☆ 收藏动作',ex.k));
  slot('detail',ex=>ex.custom?btn('mapTargets','标记主练与辅助',ex.k):'');
  set('mapTargets',key=>{
    const ex=ctx.resolve(key), muscles=prefs().muscles||{};
    show(ex.n+' · 肌群',note('主练每组计 1，辅助计 0.5。修改后将重算本机历史。清空可恢复未标记状态。')+
      Object.entries(GangjiMuscles.names).map(([k,n])=>T.select('muscle-'+k,n,{0:'不计入',1:'主练',0.5:'辅助'},ex.m[k]||0)).join(''),
      '保存映射',()=>{
        const map={};
        for(const k in GangjiMuscles.names)if(+T.val('muscle-'+k))map[k]=+T.val('muscle-'+k);
        if(Object.keys(map).length&&!Object.values(map).includes(1))throw Error('请至少标记一个主练肌群。');
        save('muscles',{...muscles,[key]:map});close();ctx.dismiss();
      });
  });
  set('favorite',k=>{
    const f=new Set(favorites());if(f.has(k))f.delete(k);else f.add(k);
    save('favorites',[...f]);
    ctx.dismiss();
  });
});
