'use strict';
// Use the normal screens and event handlers. Only the persistence boundary changes during a tour.
function beginPractice(T,course,index){
  const {ui,refresh,resolve}=T.ctx, original={...ui},now=Date.now(),day=new Date();
  const key='barbell-bench-press',rowKey='barbell-bent-over-row-overhand';
  const group=(key,n=1)=>({key,name:resolve(key).n,sets:[[n,400,10,0],[n+1,400,10,0]]});
  const plan={name:'上肢训练',id:1,restSeconds:120,moves:[group(key)]};
  function workout(moves){
    return {session:'practice',name:'自由力量训练',rev:1,startedAt:now-60000,endedAt:0,selected:1,
      restUntil:0,restSeconds:120,kept:[],notes:{},marks:{},moves};
  }
  function record(days){
    const r=workout([group(key)]);
    r.templateId=1;r.session='practice-'+days;r.name=plan.name;
    r.endedAt=now-86400000*days;r.startedAt=r.endedAt-1500000;
    for(const s of r.moves[0].sets){s[3]=1;r.marks[s[0]]={rpe:8};}
    return r;
  }
  const advanced=course==='advanced';
  const model={app:original.model.app,templates:[plan,{...plan,id:2,name:'背部训练',moves:[group(rowKey)]}],
    personal:{tools:{},measurements:[],notes:{},theme:original.model.personal?.theme,bodySex:original.model.personal?.bodySex,
      gyms:{active:'',items:[{id:'gym_example',name:'示例健身房',equipment:['db','bench']}]}},
    history:advanced?[record(1),record(4)]:[],workout:null,photos:[],logs:[]};
  Object.assign(ui,{model,mode:'tabs',tab:'train',analysisMode:'muscles',profilePage:null,overlay:null,pendingShare:null,timer:null,draft:null,
    timeWeightOn:{},fold:{session:'practice',open:{},closed:{}},calYear:day.getFullYear(),calMonth:day.getMonth()+1,selDate:T.stats.dayKey(now)});
  const active=w=>{model.workout=w;ui.mode='active';};
  const rest=(w,seconds)=>{w.restStarted=Date.now();w.restUntil=seconds?w.restStarted+seconds*1000:0;};
  if(advanced&&[3,4,5].includes(index))active(workout([group(key),group(rowKey,3)]));
  if(!advanced&&index>0){
    const w=workout(index===1?[]:[group(key)]);
    if(index===5)model.history=[record(0)];
    else {
      if(index>=3)w.moves[0].sets[0]=[1,200,8,1];
      if(index===3)rest(w,120);
      active(w);
    }
  }
  function send(action,c){
    const w=model.workout;
    switch(action){
      case 'start': active(workout([]));break;
      case 'addMove':
        w.moves.push({key:c.key,name:c.name,sets:Array.from({length:c.sets},(_,i)=>[i+1,c.weight,c.reps,0])});break;
      case 'edit':
        if(c.op==='rest')rest(w,c.value?Math.max(1,Math.ceil((w.restUntil-Date.now())/1000))+c.value:0);
        else {
          const s=w.moves[0].sets.find(s=>s[0]===c.id);
          s[{weight:1,reps:2,done:3}[c.op]]=c.value;
          if(c.op==='done')rest(w,w.restSeconds);
        }
        break;
      case 'finish':
        w.endedAt=Date.now();w.restUntil=0;model.history=[w];model.workout=null;return;
      case 'saveGyms':model.personal.gyms=c.gyms;ui.overlay?.saved?.();break;
      case 'saveTemplate':model.templates=[c.template];break;
      case 'preference':model.personal.tools[c.key]=c.value;break;
      case 'markSet':w.marks[c.id]={rpe:c.rpe,t:c.type};break;
      case 'sessionTool':if(c.tool==='circuit')w.moves.forEach(g=>g.circuit=1);break;
      default:return; // No unhandled command may leave the rehearsal.
    }
    // Keypad commits and picker adds close their sheet in the originating click handler.
    if(ui.overlay)queueMicrotask(()=>{if(T.rehearsal?.send===send&&!ui.overlay)refresh();});
    else refresh();
  }
  let pending=false;
  function receive(frame,patch){
    if(patch&&frame.workout&&frame.workout.epoch===original.model.workout?.epoch&&frame.workout.rev<original.model.workout?.rev)return true;
    const real=patch?{...original.model,...frame}:frame;
    if(real.watchFinished||(real.workout?.session&&!real.workout.endedAt&&real.workout.session!==original.model.workout?.session)){
      T.interruptTutorial();return false;
    }
    original.model=real;pending=true;return true;
  }
  function close(){
    T.close();GangjiInsights.reset();
    T.rehearsal=null;
    for(const k of Object.keys(ui))if(!(k in original))delete ui[k];
    Object.assign(ui,original);
    if(pending)window.strengthUpdate(original.model);
    refresh();
  }
  T.rehearsal={send,receive,close};
  refresh();
}
