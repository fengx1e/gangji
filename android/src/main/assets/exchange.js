'use strict';
const LaiyingdeCsv=(()=>{
  const columns=['session','name','start','end','move','key','exercise','log','load','sides','set','kg','lb','reps','seconds','meters','type','side','rpe','done'];
  function write(history){
    const rows=[columns];
    for(const w of history){
      [...(w.kept||[]),...w.moves].forEach((g,index)=>g.sets.forEach(([id,kg,n,done])=>{
        const m=w.marks?.[id]||{},log=g.log||'weight_reps';
        rows.push([w.session,w.name,new Date(w.startedAt).toISOString(),new Date(w.endedAt).toISOString(),index,g.key,g.name,log,g.load||'total',g.sides||'both',id,
          kg/10,m.lb!=null?m.lb/10:'',/time|distance/.test(log)?'':n,log.includes('time')?n:'',m.d||0,m.t||'',m.side||'',m.rpe||'',done]);
      }));
    }
    return '\ufeff'+rows.map(r=>r.map(v=>{
      let s=String(v??'');
      if(typeof v==='string'&&/^[\s]*[=+@-]/.test(s))s="'"+s;
      return '"'+s.replace(/"/g,'""')+'"';
    }).join(',')).join('\r\n');
  }
  function parse(text){
    const input=text.replace(/^\ufeff/,'').replace(/\r\n?/g,'\n');
    const sep=input.split('\n')[0].includes(';')?';':',';
    let field='',line=[],quoted=false;
    const rows=[];
    for(let i=0;i<=input.length;i++){
      const c=input[i]??'\n';
      if(c==='"'){
        if(quoted&&input[i+1]==='"'){field+='"';i++;}else quoted=!quoted;
      }else if(!quoted&&(c===sep||c==='\n')){
        line.push(field);field='';
        if(c==='\n'){if(line.some(Boolean))rows.push(line);line=[];}
      }else field+=c;
    }
    if(quoted||rows.length<2)throw Error('CSV 无数据或引号不完整');
    const raw=rows.shift(),keys=raw.map(header);
    const out=rows.map((line,i)=>{
      if(line.length!==keys.length)throw Error('第 '+(i+2)+' 行列数不一致。');
      return Object.fromEntries(keys.map((k,j)=>[k,line[j].trim()]));
    });
    // The preview reports which columns were read and which were left out.
    out.headers=raw.map((name,j)=>({name:name.trim(),key:keys[j]}));
    return out;
  }
  // Column names from other apps: 「Weight (kg)」「重量（kg）」「weight_lbs」 all name the same column.
  const WEIGHT=['weight','重量','负重'], REPS=['reps','rep','repetitions','次数'], UNITS=['unit','units','weightunit','单位','重量单位'];
  function header(name){
    const flat=String(name).normalize('NFKC').toLowerCase().trim().replace(/[\s_\-]/g,'');
    const bracket=/^(.*?)[(\[]([^)\]]*)[)\]]$/.exec(flat);
    let base=bracket?bracket[1]:flat,unit=bracket?bracket[2]:'';
    const tail=/^(.+?)(kgs?|公斤|千克|lbs?|磅)$/.exec(base);
    if(!unit&&tail&&WEIGHT.includes(tail[1])){base=tail[1];unit=tail[2];}
    if(WEIGHT.includes(base)){
      if(/^(kgs?|公斤|千克)$/.test(unit))return 'kg';
      if(/^(lbs?|磅)$/.test(unit))return 'lb';
      return unit?flat:'weight';
    }
    if(REPS.includes(base))return 'reps';
    if(UNITS.includes(base))return 'unit';
    if(base==='distance'&&unit==='km')return 'distancekm';
    if(base==='distance'&&(unit==='m'||unit==='米'))return 'meters';
    return bracket?base:flat;
  }
  const POUNDS=/^(lbs?|磅|pounds?)$/i;
  // kg, or null when the row has no weight at all (blank is not the same as 0).
  function weightOf(r){
    const has=v=>v!=null&&v!=='';
    if(has(r.kg))return {kg:Number(r.kg),lb:has(r.lb)?Number(r.lb):null};
    if(has(r.lb))return {kg:Number(r.lb)*.45359237,lb:Number(r.lb)};
    if(has(r.weight)){
      if(POUNDS.test(r.unit||''))return {kg:Number(r.weight)*.45359237,lb:Number(r.weight)};
      return {kg:Number(r.weight)};
    }
    return null;
  }
  function date(str){
    const m=/^(\d{1,2}) ([A-Za-z]{3}) (\d{4}),? (\d{2}):(\d{2})/.exec(str||'');
    if(m){
      const month='jan feb mar apr may jun jul aug sep oct nov dec'.split(' ').indexOf(m[2].toLowerCase());
      if(month>=0)return new Date(+m[3],month,+m[1],+m[4],+m[5]).getTime();
    }
    return Date.parse(str);
  }
  function duration(s){
    const parts=String(s||'').match(/\d+\s*[hms]/gi);
    if(parts)return parts.reduce((sum,x)=>sum+parseInt(x)*({h:3600,m:60,s:1}[x.at(-1).toLowerCase()]),0);
    return String(s||'').split(':').reduce((n,x)=>n*60+Number(x),0);
  }
  function key(s){
    let v=2166136261;
    for(const c of s)v=Math.imul(v^c.charCodeAt(0),16777619);
    return (v>>>0).toString(36);
  }
  const label=r=>r.exercise||r.exercisename||r.exercisetitle||r['动作名称'];
  function convert(rows,resolve){
    const sessions=new Map();
    let blank=0;
    for(const r of rows){
      const start=date(r.start||r.starttime||r.date||r['开始时间']);
      const end=date(r.end||r.endtime||r['结束时间'])||start+duration(r.duration)*1000;
      const name=r.name||r.workoutname||r.title||r['训练名称']||'导入训练';
      if(!start||!end||end<=start||end>Date.now())throw Error('请检查时间列。需要起止时间或开始时间和训练时长。');
      const id='manual_csv_'+start+'_'+key(r.session||name);
      if(!sessions.has(id))sessions.set(id,{session:id,name:name.slice(0,30),startedAt:start,endedAt:end,moves:[],marks:{},notes:{}});
      const w=sessions.get(id),x=resolve(r);
      if(!x)throw Error('未匹配 '+label(r));
      const log=r.log||x.lt||'weight_reps';
      const marker=r.move??r.exerciseindex??x.k;
      let g=w.moves.at(-1);
      if(!g||g.key!==x.k||g.marker!==marker){
        g={key:x.k,name:x.n,marker,log,load:r.load||x.ld||'total',sides:r.sides||x.sd||'both',sets:[]};w.moves.push(g);
      }
      const i=w.moves.reduce((sum,g)=>sum+g.sets.length,1);
      const weight=weightOf(r),kg=weight?weight.kg:0;
      if(!weight&&/weight/.test(log))blank++;
      const n=log.includes('time')?duration(r.seconds||r.durationseconds):log==='weight_distance'?0:Number(r.reps||r['次数']||0);
      const d=Number(r.meters||r.distance||(r.distancekm?Number(r.distancekm)*1000:0));
      if(!Number.isFinite(kg)||kg<0||kg>500||!Number.isInteger(n)||n<0||!Number.isFinite(d)||d<0)throw Error('无效的重量、次数或距离');
      g.sets.push([i,Math.round(kg*10),n,r.done==='0'?0:1]);
      const m={},type=r.type||r.settype;
      if(['warmup','drop','failure'].includes(type))m.t=type;
      if(weight?.lb!=null)m.lb=Math.round(weight.lb*10);
      if(r.side&&!['L','R'].includes(r.side))throw Error('左右标记应为 L 或 R');
      if(r.side)m.side=r.side;if(r.rpe)m.rpe=+r.rpe;if(d)m.d=Math.round(d);
      if(Object.keys(m).length)w.marks[i]=m;
    }
    const result=Array.from(sessions.values());
    result.blank=blank;
    return result;
  }
  // What the preview tells the user about the columns before anything is saved.
  function columnsOf(rows){
    const list=rows.headers||[],read=[],ignored=[];
    const known={kg:'重量 · kg',lb:'重量 · 磅，换算为 kg',weight:'重量 · 未注明单位，按 kg',reps:'次数',unit:'重量单位'};
    if(list.some(c=>c.key==='unit'))known.weight='重量 · 单位见「'+list.find(c=>c.key==='unit').name+'」列';
    for(const {name,key} of list)if(known[key])read.push(name+' → '+known[key]);
    const used=new Set(['session','name','start','end','move','key','exercise','log','load','sides','set','kg','lb','reps','seconds','meters','type','side','rpe','done',
      'starttime','endtime','date','开始时间','结束时间','duration','workoutname','title','训练名称','exercisename','exercisetitle','动作名称','exerciseindex',
      'weight','unit','durationseconds','distance','distancekm','settype','setorder','setindex']);
    for(const {name,key} of list)if(!used.has(key))ignored.push(name);
    const weight=list.some(c=>['kg','lb','weight'].includes(c.key));
    return {read,ignored,weight};
  }
  return {write,parse,label,convert,columns:columnsOf,header};
})();
if(typeof module!=='undefined')module.exports=LaiyingdeCsv;
if(typeof LaiyingdeTools!=='undefined')LaiyingdeTools.register(T=>{
  const {ctx,model,send,btn,row,note,input,select,el,val,set,slot,show,close,esc}=T;
  const native=()=>!model().app?.localOnly&&window.Strength?.csv;
  slot('profile',()=>btn('exchange','导入与备份'));
  set('exchange',()=>show('数据与扩展',row(btn('exportCsv','导出 CSV'),btn('csvInput','导入 CSV'))+
    note('每组一行，UTF-8，可在 Excel 打开。包含训练名称和动作数据，不含照片和身体记录。完整恢复请使用 JSON 备份。')+
    T.html('connections')));
  set('exportCsv',()=>{
    const data=LaiyingdeCsv.write(model().history);
    if(native())window.Strength.csv(data);
    else{
      const a=document.createElement('a');a.download='LaiYingDe.csv';a.href=URL.createObjectURL(new Blob([data],{type:'text/csv;charset=utf-8'}));
      a.click();setTimeout(()=>URL.revokeObjectURL(a.href),5000);
    }
  });
  set('csvInput',()=>show('导入训练',note('支持来硬的 CSV、英文 Strong / Hevy 常见列。先匹配动作，再预览。文件不上传。')+
    (native()?btn('selectCsv','选择 CSV 文件'):'<input id="t-file" type="file" accept=".csv,text/csv">')+
    '<textarea id="t-csv" placeholder="或粘贴 CSV"></textarea>','匹配动作',()=>prepare(val('csv')),()=>{
      if(el('file'))el('file').onchange=async()=>{el('csv').value=await el('file').files[0].text();};
    }));
  set('selectCsv',()=>send('readCsv'));
  window.strengthCsv=text=>{if(el('csv'))el('csv').value=text;};
  function prepare(text){
    const rows=LaiyingdeCsv.parse(text),map=new Map(),missing=[],list=ctx.list();
    for(const r of rows){
      const name=LaiyingdeCsv.label(r);
      if(!name)throw Error('找不到动作名称列');
      if(map.has(name))continue;
      const candidates=list.filter(x=>[x.n,x.en].some(n=>n&&n.toLowerCase()===name.toLowerCase()));
      const match=r.key?ctx.resolve(r.key):candidates.length===1?candidates[0]:null;
      if(match)map.set(name,match);else {missing.push(name);map.set(name,null);}
    }
    const review=()=>{
      for(const [i,name] of missing.entries())map.set(name,ctx.resolve(val('map'+i)));
      const drafts=LaiyingdeCsv.convert(rows,r=>r.key&&ctx.resolve(r.key)||map.get(LaiyingdeCsv.label(r)));
      const add=drafts.filter(w=>!model().history.some(h=>h.session===w.session||h.startedAt===w.startedAt&&h.name===w.name));
      const cols=LaiyingdeCsv.columns(rows),weighted=add.some(w=>w.moves.some(g=>/weight/.test(g.log)));
      const warn=[];
      if(weighted&&!cols.weight)warn.push('文件里没有可识别的重量列，负重动作的重量会记为 0。请确认表头，例如 Weight、Weight (kg)、重量（kg）。');
      else if(drafts.blank)warn.push(drafts.blank+' 组重量为空，会记为 0。');
      const sets=add.reduce((n,w)=>n+w.moves.reduce((m,g)=>m+g.sets.length,0),0);
      const volume=add.reduce((n,w)=>n+T.stats.summary(w).volume,0);
      const line=w=>'<section><b>'+esc(w.name)+'</b> · '+T.stats.dayKey(w.startedAt)+note(w.moves.map(g=>g.name+' '+brief(g,w)).join('\n'))+'</section>';
      const shown=add.length>12?[...add.slice(0,6),null,...add.slice(-6)]:add;
      show('导入预览',warn.map(t=>'<div class="tool-note tool-warn">'+esc(t)+'</div>').join('')+
        note('新增 '+add.length+' 次 · '+sets+' 组 · 总容量 '+Math.round(volume)+' kg · 跳过疑似重复 '+(drafts.length-add.length)+' 次。')+
        note(cols.read.length?'已读取：'+cols.read.join('；'):'')+note(cols.ignored.length?'未使用的列：'+cols.ignored.join('、'):'')+
        shown.map(w=>w?line(w):note('… 中间 '+(add.length-12)+' 次省略，导入后可在「记录」页查看')).join('')+
        note(add.length>1?'内容较多时会自动分批保存。导入后可整批撤销。':'导入后可撤销。'),
        warn.length?'仍然导入':'确认导入',add.length?()=>T.journal.commitMany(add):null);
    };
    // 「60kg×10 ×3」 for equal sets in a row, so the weights are visible before saving.
    function brief(g,w){
      const meta=T.stats.groupMeta(g),runs=[];
      for(const s of g.sets){
        const text=ctx.brief(meta,s[1],s[2],w.marks?.[s[0]]?.d||0,w.marks?.[s[0]]?.side);
        if(runs.at(-1)?.text===text)runs.at(-1).n++;else runs.push({text,n:1});
      }
      return runs.map(r=>r.text+(r.n>1?' ×'+r.n:'')).join('、');
    }
    if(!missing.length)return review();
    const options={'':'请选择动作',...Object.fromEntries(list.map(x=>[x.k,x.n]))};
    show('确认未匹配动作',missing.map((name,i)=>select('map'+i,name,options,'')).join(''),'查看预览',review);
  }
});
