'use strict';
GangjiTools.register(T=>{
  const {ctx,model,stats,prefs,save,btn,row,note,slot,set,show,close,esc}=T;
  let mode='',cache,recent;
  const aliases=[['蝴蝶机',/夹胸|蝴蝶/],['龙门架',/绳索|滑轮|龙门/],['绳索下压',/下压/],['潘德勒',/彭德|潘德|pendlay|潘得/i],['倒蹬',/腿举|倒蹬/],['高位下拉',/下拉/]];
  const alternateNames = {
    'cable-bench-press': ['坐姿绳索推胸', '仰卧绳索推胸', '仰卧绳索卧推'],
    'cable-bench-chest-fly': ['坐姿绳索飞鸟', '仰卧绳索飞鸟', '平凳绳索飞鸟'],
    'straight-bar-bench-mid-row': ['凳上俯身杠铃划船', '凳旁俯身杠铃划船'],
    'cable-single-arm-high-row-bench-supported': ['坐姿单臂绳索高位划船', '坐姿单臂胸托绳索划船'],
    'gj_0001': ['绳索单边侧拉', '单臂绳索水平外展'],
    'slider-leg-curl': ['滑盘腿弯举', '单腿滑盘弯举', 'slider leg curl'],
    'machine-lat-pullover': ['器械直臂下拉', '器械屈肘上拉', '肘垫式上拉'],
    'floor-seated-underhand-single-arm-pulldown': [
      '坐地反握单侧下拉', '坐地反握单臂下拉', '坐地反握单侧高位下拉', '坐地单侧下拉', '坐地单臂下拉',
      '坐地单臂反握下拉', '坐地单侧反握下拉', '坐姿反握单臂下拉', '单臂反握高位下拉', '反握高位下拉（坐地单臂）'
    ],
    'decline-russian-twist': ['下斜俄罗斯转体', '下斜凳负重俄罗斯转体', '下斜卷腹凳俄罗斯转体', '下斜负重俄罗斯转体'],
    'bodyweight-russian-twist': ['自重俄罗斯转体', '负重俄罗斯转体', '哑铃俄罗斯转体', '壶铃俄罗斯转体', '平地俄罗斯转体', 'dumbbell russian twist', 'kettlebell russian twist', 'bodyweight russian twist'],
    'decline-otis-up': ['下斜奥蒂斯起身', '下斜凳奥蒂斯卷腹', '下斜卷腹凳奥蒂斯起身', '下斜凳奥提斯起身'],
    ex_0641: ['奥蒂斯卷腹', '奥提斯起身', '负重起身'],
    crunches: ['负重卷腹', '杠铃片卷腹', '抱片卷腹', '哑铃卷腹', '平地卷腹', 'weighted crunch'],
    'decline-crunch': ['下斜凳卷腹', '下斜负重卷腹', '下斜凳负重卷腹'],
    'machine-face-pulls': ['站姿绳索面拉', '绳把面拉', '三头绳面拉', '站姿面拉'],
    ex_0007: ['交替侧下拉', '左右交替下拉', '交替下拉'],
    'machine-dips': ['固定器械坐姿臂屈伸', '器械坐姿臂屈伸'],
    'machine-chest-press': ['固定器械胸推', '固定器械推胸', '坐姿器械推胸'],
    'hammer-strength-v-squat': ['悍马深蹲', '悍马机蹲', 'v字深蹲', 'v 字深蹲', 'v蹲', 'v squat']
  };
  function matches(ex,q){
    if(alternateNames[ex.k]?.some(name=>name.includes(q)))return true;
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
