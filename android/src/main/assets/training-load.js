'use strict';

// All calculations use completed records. Load is a display heuristic, never a prescription.
const LaiyingdeLoad = (() => {
  const hour = 3600000, week = 168 * hour;
  const monday = time => {
    const d = new Date(time);
    d.setHours(0,0,0,0);
    d.setDate(d.getDate()-(d.getDay()+6)%7);
    return +d;
  };
  function aggregate(history, stats, resolve, keys, now) {
    const start=monday(now), days=new Map(), used=new Map();
    const muscles=Object.fromEntries(keys.map(k=>[k,{
      latest:0,load:0,sets:0,direct:0,current:0,previous:0,exercises:new Map()
    }]));
    const totals={sessions:0,sets:0,minutes:0};
    for(const w of history){
      if(!w.endedAt||w.endedAt>now||w.endedAt<w.startedAt)continue;
      const rows=stats.working(w);
      const day=stats.dayKey(w.startedAt);
      days.set(day,(days.get(day)||0)+rows.length);
      if(w.startedAt>=start){
        totals.sessions++;
        totals.sets+=rows.length;
        totals.minutes+=Math.max(0,w.endedAt-w.startedAt-(w.pausedMs||0))/60000;
      }
      const decay=2**(-(now-w.endedAt)/(36*hour));
      for(const s of rows){
        const x=resolve(s.key);
        if(!x||x.rc||x.recovery||x.p==='有氧')continue;
        const id=x.k, split=s.sides==='single' && s.side ? .5 : 1;
        const effort=s.rpe>=9?1.2:s.rpe>0&&s.rpe<=7?.8:1;
        used.set(id,Math.max(used.get(id)||0,w.endedAt));
        for(const [key,weight] of Object.entries(x.m||{})){
          if(!Object.hasOwn(muscles,key)||!(weight>0))continue;
          const m=muscles[key],n=split*weight;
          m.latest=Math.max(m.latest,w.endedAt);
          m.exercises.set(id,Math.max(m.exercises.get(id)||0,w.endedAt));
          m.load+=n*decay*effort;
          if(w.startedAt>=start){
            m.sets+=n;
            if(weight===1)m.direct+=split;
          }
          if(w.startedAt>=now-week)m.current+=n;
          else if(w.startedAt>=now-2*week)m.previous+=n;
        }
      }
    }
    totals.minutes=Math.round(totals.minutes);
    return {now,muscles,days,used,totals};
  }
  function level(m) {
    if(!m.latest)return 'unknown';
    return m.load>=4?'high':m.load>=1?'mid':'low';
  }
  function related(list,key,allowed,used,favorites,planned=new Set()){
    const result=[];
    for(const x of list){
      const weight=x.m?.[key];
      if(!(weight>0)||x.rc||x.recovery||x.p==='有氧'||!allowed(x))continue;
      result.push({x,main:weight===1,favorite:favorites.has(x.k),planned:planned.has(x.k),last:used.get(x.k)||0});
    }
    return result.sort((a,b)=>Number(b.main)-Number(a.main)||
      Number(b.favorite)-Number(a.favorite)||b.last-a.last||Number(b.planned)-Number(a.planned));
  }
  return {aggregate,level,related,monday};
})();
if(typeof module!=='undefined')module.exports=LaiyingdeLoad;
