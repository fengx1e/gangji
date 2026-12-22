'use strict';
const $=id=>document.getElementById(id), esc=v=>String(v??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
let data,plan,historyRows,exercises;
function report(message){$('status').textContent=message;}
function load(input,source){
  if(input.format!=='laiyingde-backup'&&input.format!==window.LaiyingdeLegacy?.backupFormat||![1,2].includes(input.version)||!Array.isArray(input.history))throw Error('请使用来硬的 v1/v2 JSON 备份');
  data=input;
  exercises=EXERCISE_LIST.concat(data.personal?.customExercises||[]);
  LaiyingdeStats.setCustom((data.personal?.customExercises||[]).map(x=>({...x,assigned:true,
    m:LaiyingdeMuscles.weights(data.personal?.tools?.muscles?.[x.k])})));
  $('choices').innerHTML=exercises.map(x=>'<option value="'+esc(x.n)+'"></option>').join('');
  $('templates').innerHTML=(data.templates||[]).map((p,i)=>'<option value="'+i+'">'+esc(p.name)+'</option>').join('')+'<option value="-1">新建计划</option>';
  summary();selectPlan();$('empty').hidden=true;$('desk').hidden=false;report(source+' · 原文件保持不变');
}
function summary(){
  const n=+$('range').value,from=new Date();from.setHours(0,0,0,0);from.setDate(from.getDate()-n+1);
  historyRows=data.history.filter(w=>!n||w.startedAt>=from).sort((a,b)=>b.startedAt-a.startedAt);
  const t=LaiyingdeStats.totals(historyRows);
  $('metrics').innerHTML=[['训练次数',t.workouts],['训练天数',t.days],['累计容量 / kg',t.volume.toLocaleString()],['有效时长 / 分钟',Math.round(t.duration/60000)]].map(([k,v])=>'<section><small>'+k+'</small><b>'+v+'</b></section>').join('');
  $('top').innerHTML=t.topExercises.map(x=>esc(x.name)+' · '+x.sets+' 组<div class="bar"><i style="width:'+x.sets*100/t.topExercises[0].sets+'%"></i></div>').join('')||'<p>此时间段暂无记录</p>';
  $('recent').innerHTML=historyRows.map(w=>'<article><b>'+esc(w.name)+'</b><small>'+LaiyingdeStats.dayKey(w.startedAt)+' · '+LaiyingdeStats.working(w).length+' 组</small></article>').join('');
}
function selectPlan(){
  plan=structuredClone(data.templates?.[+$('templates').value]||{name:'新计划',restSeconds:90,moves:[]});
  $('name').value=plan.name;$('seconds').value=plan.restSeconds;render();
}
function render(){
  $('output').hidden=true;
  $('edit').innerHTML=plan.moves.map((g,i)=>'<article><b>'+esc(g.name)+'</b> <small>'+esc(g.load==='per_hand'?'每手':g.log==='assisted_reps'?'辅助':'')+'</small>'+
    g.sets.map((s,j)=>{
      const field=(k,label)=>'<label>'+label+'<input type="number" min="0" step="'+(k===1?'.1':'1')+'" data-v="'+[i,j,k].join(',')+'" value="'+Number((s[k]||0)/(k===1?10:1))+'"></label>';
      return '<div class="row"><small>'+(j+1)+' '+esc(s[6])+'</small>'+(!['distance_time','reps','time'].includes(g.log)?field(1,'kg'):'')+
        (g.log!=='weight_distance'?field(2,g.log?.includes('time')?'秒':'次'):'')+(g.log?.includes('distance')?field(5,'米'):'')+
        '<button data-del="'+i+','+j+'">删除</button></div>';
    }).join('')+'<button data-add="'+i+'">＋ 一组</button></article>').join('');
}
function encode(){
  plan.name=$('name').value.trim();plan.restSeconds=+$('seconds').value;
  const text=LaiyingdeShare.encode(plan,key=>data.personal?.customExercises?.find(x=>x.k===key));
  if(!plan.moves.length||!LaiyingdeShare.decode(text))throw Error('请检查名称、休息、次数和重量范围');
  $('output').hidden=false;$('output').value=text;$('output').select();return text;
}
function download(name,text){
  const link=document.createElement('a');link.href=URL.createObjectURL(new Blob([text],{type:'text/plain;charset=utf-8'}));link.download=name;link.click();setTimeout(()=>URL.revokeObjectURL(link.href),3000);
}
$('choose').onclick=()=>$('file').click();
$('file').onchange=async()=>{try{const f=$('file').files[0];if(f)load(JSON.parse(await f.text()),f.name);}catch{report('无法读取，请检查备份版本和内容。');}};
$('range').onchange=summary;$('templates').onchange=selectPlan;
$('edit').oninput=e=>{
  const [i,j,k]=e.target.dataset.v.split(',').map(Number),s=plan.moves[i].sets[j];
  if(k===5)s[4]??='';
  s[k]=Math.round(+e.target.value*(k===1?10:1));$('output').hidden=true;
};
$('edit').onclick=e=>{
  const d=e.target.dataset;
  if(d.del){const [i,j]=d.del.split(',').map(Number);plan.moves[i].sets.splice(j,1);if(!plan.moves[i].sets.length)plan.moves.splice(i,1);}
  else if(d.add){const g=plan.moves[+d.add];g.sets.push(structuredClone(g.sets.at(-1)));}
  else return;
  render();
};
$('insert').onclick=()=>{
  const x=exercises.find(x=>x.n===$('add').value);if(!x)return report('请选择动作库中的动作');
  plan.moves.push({key:x.k,name:x.n,...LaiyingdeStats.groupMeta({key:x.k,log:x.lt||x.log,sides:x.sd||x.sides,load:x.ld||x.load}),sets:[[0,0,(x.lt||x.log)==='weight_distance'?0:8,0]]});$('add').value='';render();
};
for (const id of ['name','seconds']) $(id).oninput=()=>{$('output').hidden=true;};
$('export').onclick=()=>{try{encode();}catch(e){report(e.message);}};
$('download').onclick=()=>{try{download('LaiYingDe-Plan.txt',encode());}catch(e){report(e.message);}};
$('csv').onclick=()=>download('LaiYingDe.csv',LaiyingdeCsv.write(historyRows));
$('sample').onclick=()=>{
  const moves=['barbell-bench-press','barbell-bent-over-row-overhand','barbell-squat'].map((key,i)=>({key,name:EXERCISE_LIST.find(x=>x.k===key).n,sets:[[0,400+i*50,8,0],[0,400+i*50,8,0]]}));
  const history=[1,3,7,11,14,19,24,27].map((n,i)=>{const endedAt=Date.now()-n*86400000;return {name:'力量训练',session:'demo'+i,startedAt:endedAt-3000000,endedAt,moves:moves.slice(0,3-i%3).map((m,k)=>({...m,sets:m.sets.map(([_,kg,r],j)=>[1+2*k+j,kg,r,1])}))};});
  load({format:'laiyingde-backup',version:2,templates:[{name:'全身力量',restSeconds:90,moves}],personal:{},history},'模拟训练');
};
