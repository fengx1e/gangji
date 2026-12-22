'use strict';
LaiyingdeTools.register(T=>{
  const {model,ctx,prefs,save,stats,btn,row,note,select,input,esc,val,num,el,set,slot,close,show}=T;
  const names={chest:'胸',deltoids:'肩',triceps:'三头',biceps:'二头',forearm:'前臂',abs:'腹直肌',obliques:'腹斜肌',neck:'颈部','upper-back':'上背','lower-back':'下背',trapezius:'斜方肌',gluteal:'臀部',quadriceps:'股四头肌',adductors:'内收肌',hamstring:'腘绳肌',calves:'小腿',tibialis:'胫骨前肌'};
  const history=()=>model().history||[];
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
  function heatmap(data){
    const d=new Date(LaiyingdeLoad.monday(data.now));
    d.setDate(d.getDate()-11*7);
    let blocks='';
    for(let i=0;i<84;i++){
      const date=stats.dayKey(d),n=data.days.get(date)||0;
      const shade=n>=16?4:n>=10?3:n>=5?2:n?1:0;
      blocks+='<button type="button" aria-label="'+date+' · '+n+' 组" data-tool="day" data-ref="'+date+
        '" class="rm-day shade-'+shade+'"'+(+d>data.now?' disabled':'')+'></button>';
      d.setDate(d.getDate()+1);
    }
    return '<div class="rm-heat">'+blocks+'</div>';
  }
  function radar(data){
    const axes=['chest','upper-back','deltoids','quadriceps','gluteal','abs'],v=data.muscles;
    const max=Math.max(1,...axes.flatMap(k=>[v[k].current,v[k].previous]));
    const point=(i,r)=>[160+Math.sin(i*Math.PI/3)*r,130-Math.cos(i*Math.PI/3)*r];
    const poly=(r,attrs)=>'<polygon points="'+axes.map((k,i)=>point(i,92*r(k)).join(',')).join(' ')+'" '+attrs+'/>';
    const chart='<svg viewBox="0 0 320 264" role="img" aria-label="两周肌群折算组数对比">'+
      [.25,.5,.75,1].map(r=>poly(()=>r,'stroke="var(--border-strong)" fill="none"')).join('')+
      axes.map((_,i)=>'<line x1="160" y1="130" x2="'+point(i,92)[0]+'" y2="'+point(i,92)[1]+'" stroke="var(--border)"/>').join('')+
      poly(k=>v[k].previous/max,'stroke="var(--muted)" fill="none" stroke-width="2" stroke-dasharray="4 3"')+
      poly(k=>v[k].current/max,'stroke="var(--accent)" fill="var(--accent-soft)" stroke-width="2"')+
      axes.map((k,i)=>{
        const [x,y]=point(i,117);
        return '<text x="'+x+'" y="'+(y-2)+'" text-anchor="middle" fill="currentColor" font-size="12">'+names[k]+
          '</text><text x="'+x+'" y="'+(y+14)+'" text-anchor="middle" font-size="11" fill="var(--muted)">'+
          Number(v[k].current.toFixed(2))+' / '+Number(v[k].previous.toFixed(2))+'</text>';
      }).join('')+'</svg>';
    return chart;
  }
  slot('progressOverview',data=>{
    const n=data.totals;
    const numbers=[[n.sessions,'训练次数'],[n.sets,'完成组数'],[n.minutes,'有效分钟']];
    const goals=Object.entries(prefs().bodyGoals||{}).filter(([k,g])=>g&&ctx.metrics[k]);
    const rows=goals.map(([k,[low,high]])=>{
      const m=ctx.metrics[k],latest=model().personal.latest?.[k];
      return '<div class="rm-goal"><b>'+esc(m.label)+'</b><span>'+(latest?Number(latest)+' '+m.unit:'未记录')+
        '</span><span>目标 '+Number(low)+(low===high?'':'–'+Number(high))+' '+m.unit+'</span></div>';
    }).join('');
    return '<section class="rm-panel"><header><h2>本周训练</h2>'+btn('yearMap','全年热力图 ›',new Date(data.now).getFullYear())+'</header>'+
      '<div class="rm-numbers">'+numbers.map(([v,label])=>'<div><b>'+v+'</b>'+label+'</div>').join('')+'</div>'+
      heatmap(data)+note('近 12 周 · 从左到右，每列从周一开始。点日期查看记录。')+'</section>'+
      '<section class="rm-panel"><h2>肌群训练雷达</h2><div class="rm-key"><span>最近 7 天</span><span>前 7 天</span> · 折算组</div>'+
      radar(data)+'</section>'+
      LaiyingdeInsights.progressDetails()+
      '<section class="rm-panel"><header><h2>身体目标</h2>'+btn('bodyGoal',goals.length?'调整 ›':'设置 ›')+'</header>'+
      (rows||note('可为体重、腰围等指标设置一个目标范围。'))+'</section>';
  });
  set('targetMuscle',k=>{
    const goals=prefs().targets||{},g=goals[k]||{};
    show(names[k]+' · 本周目标',row(input('low','最低组数',g.lo||0,'number'),input('high','上限 · 0 清除',g.hi||0,'number'))+
      select('feel','当前感受',{'':'未记录','疲劳':'疲劳','一般':'一般','良好':'良好'},g.feel)+select('hide','近期负荷和上次时间',{0:'显示',1:'隐藏'},+!!g.hide),
      '保存',()=>{
        const lo=num('low',0,300,.5),hi=num('high',0,300,.5);
        if(hi&&hi<lo)throw Error('上限应不小于下限');
        save('targets',{...goals,[k]:{lo,hi,feel:val('feel'),feelDay:val('feel')?stats.dayKey(Date.now()):'',hide:val('hide')==='1'}});close();
      });
  });
  set('bodyGoal',()=>{
    const metrics=ctx.metrics,goals=prefs().bodyGoals||{};
    show('身体目标',select('metric','指标',Object.fromEntries(Object.entries(metrics).map(([k,m])=>[k,m.label+' '+m.unit])),ctx.ui.bodyMetric)+
      row(input('lo','目标下限','','number'),input('hi','目标上限','','number'))+note('两个数相同表示单条目标线，留空则清除。可在「我的」身体趋势中查看。'),'保存',()=>{
        const key=val('metric'),m=metrics[key],lower=val('lo')?num('lo',m.min,m.max,.1):null;
        save('bodyGoals',{...goals,[key]:lower?[lower,val('hi')?num('hi',lower,m.max,.1):lower]:null});close();
      },()=>{el('metric').onchange=()=>{const g=goals[val('metric')];el('lo').value=g?.[0]??'';el('hi').value=g?.[1]??'';};el('metric').onchange();});
  });
  set('strength',()=>show('估算 1RM',row(input('kg','重量 kg','','number'),input('reps','次数','','number'))+
    input('base','个人参照 1RM kg · 可选','','number')+note('Epley 估算，单次直接采用实际值。分数仅比较个人参照，不代表人群排名。'),'计算',()=>{
      const e=stats.e1rm(num('kg',.1,500,.1),num('reps',1,10));
      show('力量估算',note('1RM 约 '+e+' kg'+(val('base')?' · 个人参照 '+Math.round(100*e/num('base',.1,1000,.1))+'%':'')));
    }));
  set('bodyCalc',()=>{
    const {latest={},bodySex}=model().personal;
    show('FFMI 与能量',row(input('kg','体重 kg',latest.weight||'','number'),input('cm','身高 cm',latest.height||'','number'))+
    row(input('fat','体脂率 %',latest.bodyFat||'','number'),input('age','年龄','','number'))+
    select('sex','公式参数',{m:'男性',f:'女性'},bodySex==='female'?'f':'m')+input('factor','自选活动系数','','number')+
    note('按去脂体重和身高计算 FFMI，Mifflin–St Jeor 估算静息消耗后乘活动系数。结果只作参考。'),'计算',()=>{
      const w=num('kg',15,500,.1),h=num('cm',50,260,.1),fat=num('fat',.1,100,.1),age=num('age',18,100),factor=num('factor',1,3,.01);
      show('估算结果',note('FFMI '+(w*(1-fat/100)/(h/100)**2).toFixed(1)+' kg/m²\n每日能量消耗约 '+Math.round((10*w+6.25*h-5*age+(val('sex')==='m'?5:-161))*factor)+' kcal'));
    });
  });
});
