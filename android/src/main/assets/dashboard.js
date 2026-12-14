'use strict';
GangjiTools.register(T=>{
  const {model,ctx,prefs,save,stats,btn,row,note,select,input,esc,val,num,el,set,slot,close,show}=T;
  const names={chest:'胸',deltoids:'肩',triceps:'三头',biceps:'二头',forearm:'前臂',abs:'腹直肌',obliques:'腹斜肌',neck:'颈部','upper-back':'上背','lower-back':'下背',trapezius:'斜方肌',gluteal:'臀部',quadriceps:'股四头肌',adductors:'内收肌',hamstring:'腘绳肌',calves:'小腿',tibialis:'胫骨前肌'};
  const history=()=>model().history||[];
  slot('archive',()=>btn('dashboard','进度分析'));
  set('dashboard',()=>show('进度分析',row(btn('yearMap','全年热力图',ctx.ui.calYear),btn('calculators','计算工具'))+
    row(btn('recovery','肌群与恢复'),btn('radar','训练雷达'),btn('bodyGoal','身体目标'))+T.html('moreInsights')));
  set('yearMap',year=>{
    const hits=new Map();
    for(const w of history()){const d=stats.dayKey(w.startedAt);hits.set(d,(hits.get(d)||0)+stats.working(w).length);}
    let chart='';
    for(let month=0;month<12;month++){
      const d=new Date(+year,month,1);
      chart+='<section><b>'+(month+1)+' 月</b><div class="dates">';
      for(let i=0;i<(d.getDay()+6)%7;i++)chart+='<i></i>';
      while(d.getMonth()===month){
        const date=stats.dayKey(d),n=hits.get(date);
        chart+='<button type="button" aria-label="'+date+' · '+(n||0)+' 组" data-tool="day" data-ref="'+date+'" class="'+(n?'trained':'')+'" style="--shade:'+Math.min(100,34+(n||0)*3)+'%">'+d.getDate()+'</button>';
        d.setDate(d.getDate()+1);
      }
      chart+='</div></section>';
    }
    show(year+' 年训练',row(btn('yearMap','‹ 上一年',+year-1),btn('yearMap','下一年 ›',+year+1))+note('颜色越亮，完成的非热身组记录越多。点日期查看训练。')+'<div class="year-map">'+chart+'</div>');
  });
  set('day',date=>{
    const [y,m]=date.split('-').map(Number);
    Object.assign(ctx.ui,{calYear:y,calMonth:m,selDate:date,tab:'history'});close();ctx.refresh();
  });
  const start=()=>{const d=new Date();d.setHours(0,0,0,0);d.setDate(d.getDate()-(d.getDay()+6)%7);return d.getTime();};
  function load(from,to){
    const values={};
    for(const key in names)values[key]={sets:0,direct:0,last:0};
    for(const w of history()){
      if(w.startedAt>=to)continue;
      for(const s of stats.working(w)){
        const x=ctx.resolve(s.key);if(!x||x.rc)continue;
        for(const [muscle,factor] of Object.entries(x.m||{})){
          const v=values[muscle];if(!v||!factor)continue;
          v.last=Math.max(v.last,w.endedAt);
          if(w.startedAt<from)continue;
          const n=s.side?0.5:1;
          if(factor===1)v.direct+=n;
          v.sets+=factor*n;
        }
      }
    }
    return values;
  }
  set('recovery',()=>{
    const values=load(start(),Date.now()),targets=prefs().targets||{};
    const rows=Object.keys(names).map(k=>{
      const v=values[k],target=targets[k]||{};
      const hours=v.last?Math.max(0,Math.floor((Date.now()-v.last)/3600000)):null;
      return '<section><b>'+names[k]+' · '+v.sets+' 折算组</b>'+note('直接 '+v.direct+' 组'+(target.hi?' · 目标 '+target.lo+'–'+target.hi:'')+
        (target.hide?'':hours===null?' · 暂无记录':' · 距上次 '+hours+' 小时')+
        (target.feel?' · '+target.feel:''))+btn('targetMuscle','目标与主观恢复',k)+'</section>';
    }).join('');
    show('本周训练负荷',note('周一至今。主练计 1 组，辅助按动作权重折算，左右分记各计一半。距上次训练的时间仅供参考。')+rows);
  });
  set('targetMuscle',k=>{
    const goals=prefs().targets||{},g=goals[k]||{};
    show(names[k]+' · 本周目标',row(input('low','最低组数',g.lo||0,'number'),input('high','上限 · 0 清除',g.hi||0,'number'))+
      select('feel','当前感受',{'':'未记录','疲劳':'疲劳','一般':'一般','良好':'良好'},g.feel)+select('hide','距上次训练',{0:'显示',1:'隐藏'},+!!g.hide),
      '保存',()=>{
        const lo=num('low',0,300,.5),hi=num('high',0,300,.5);
        if(hi&&hi<lo)throw Error('上限应不小于下限');
        save('targets',{...goals,[k]:{lo,hi,feel:val('feel'),hide:val('hide')==='1'}});close();
      });
  });
  set('radar',()=>{
    const end=Date.now(),week=7*86400000,a=load(end-week,end),b=load(end-2*week,end-week);
    const keys=['chest','upper-back','deltoids','quadriceps','gluteal','abs'];
    const max=Math.max(1,...keys.flatMap(k=>[a[k].sets,b[k].sets]));
    const point=(i,r)=>[160+Math.sin(i*Math.PI/3)*r,132-Math.cos(i*Math.PI/3)*r];
    const poly=(r,attrs)=>'<polygon points="'+keys.map((k,i)=>point(i,100*r(k)).join(',')).join(' ')+'" '+attrs+'/>';
    show('肌群训练雷达','<svg viewBox="0 0 320 270" style="width:100%;height:260px">'+
      [.25,.5,.75,1].map(r=>poly(()=>r,'stroke="var(--border-strong)" fill="none"')).join('')+
      poly(k=>b[k].sets/max,'stroke="var(--muted)" fill="none" stroke-width="2" stroke-dasharray="4 3"')+
      poly(k=>a[k].sets/max,'stroke="var(--accent)" fill="var(--accent-soft)" stroke-width="2"')+
      keys.map((k,i)=>{const [x,y]=point(i,119);return '<text x="'+x+'" y="'+(y+4)+'" text-anchor="middle" fill="currentColor" font-size="12">'+names[k]+'</text>';}).join('')+'</svg>'+
      note('实线为最近 7×24 小时，虚线为之前等长时段。共同最高刻度 '+max+' 折算组。')+
      note(keys.map(k=>names[k]+'  '+a[k].sets+' / '+b[k].sets).join('\n')));
  });
  set('bodyGoal',()=>{
    const metrics=ctx.metrics,goals=prefs().bodyGoals||{};
    show('身体目标',select('metric','指标',Object.fromEntries(Object.entries(metrics).map(([k,m])=>[k,m.label+' '+m.unit])),ctx.ui.bodyMetric)+
      row(input('lo','目标下限','','number'),input('hi','目标上限','','number'))+note('两个数相同表示单条目标线，留空则清除。可在「我的」身体趋势中查看。'),'保存',()=>{
        const key=val('metric'),m=metrics[key],lower=val('lo')?num('lo',m.min,m.max,.1):null;
        save('bodyGoals',{...goals,[key]:lower?[lower,val('hi')?num('hi',lower,m.max,.1):lower]:null});close();
      },()=>{el('metric').onchange=()=>{const g=goals[val('metric')];el('lo').value=g?.[0]??'';el('hi').value=g?.[1]??'';};el('metric').onchange();});
  });
  set('calculators',()=>show('计算工具',row(btn('strength','估算 1RM'),btn('bodyCalc','FFMI 与能量'))));
  set('strength',()=>show('估算 1RM',row(input('kg','重量 kg','','number'),input('reps','次数','','number'))+
    input('base','个人参照 1RM kg · 可选','','number')+note('Epley 估算，单次直接采用实际值。分数仅比较个人参照，不代表人群排名。'),'计算',()=>{
      const e=stats.e1rm(num('kg',.1,500,.1),num('reps',1,10));
      show('力量估算',note('1RM 约 '+e+' kg'+(val('base')?' · 个人参照 '+Math.round(100*e/num('base',.1,1000,.1))+'%':'')));
    }));
  set('bodyCalc',()=>show('成人估算工具',row(input('kg','体重 kg','','number'),input('cm','身高 cm','','number'))+
    row(input('fat','体脂率 %','','number'),input('age','年龄','','number'))+
    select('sex','公式参数',{m:'男性',f:'女性'})+input('factor','自选活动系数','','number')+
    note('按去脂体重和身高计算 FFMI，Mifflin–St Jeor 估算静息消耗后乘活动系数。结果只作参考。'),'计算',()=>{
      const w=num('kg',15,500,.1),h=num('cm',50,260,.1),fat=num('fat',.1,100,.1),age=num('age',18,100),factor=num('factor',1,3,.01);
      show('估算结果',note('FFMI '+(w*(1-fat/100)/(h/100)**2).toFixed(1)+' kg/m²\n每日能量消耗约 '+Math.round((10*w+6.25*h-5*age+(val('sex')==='m'?5:-161))*factor)+' kcal'));
    }));
});
