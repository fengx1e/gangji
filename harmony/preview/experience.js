'use strict';
// Loaded in the standalone browser preview only. Keep all sample writes in their own namespace.
(() => {
  const root = document.documentElement;
  const sample = location.hash === '#sample' ||
    (root.hasAttribute('data-experience') && location.hash !== '#normal');
  const key = 'laiyingde.browser.experience.v1';
  const foldKey = key + '.fold';

  function generate() {
    const now = new Date();
    const round = n => Math.round(n * 10) / 10;
    const at = days => {
      const date = new Date(now);
      date.setDate(date.getDate() - days);
      date.setHours(18, 30, 0, 0);
      return Math.min(+date, +now - 60000);
    };
    const day = days => LaiyingdeStats.dayKey(at(days));
    const reduce = (cmd, time = +now) => {
      const r = JSON.parse(window.reduceWorkout('', JSON.stringify(cmd), time));
      if (r.error) throw Error(r.error);
      return r;
    };
    const exercises = new Map(window.EXERCISE_LIST.map(x => [x.k,x]));
    const templates = reduce({action:'presets'}).plans.map((p,i)=>({...p,id:i+1}));
    const run = exercises.get('lyd_1060'), plank = exercises.get('lyd_0401');
    const cardio = {id:4,name:'跑步与核心',restSeconds:60,moves:[run,plank].map(x=>({
      key:x.k,name:x.n,log:x.lt,load:x.ld,sides:x.sd||'both',
      sets:x===run?[[0,0,1800,0,'',5000]]:[[0,0,45,0],[0,0,45,0],[0,0,45,0]]
    }))};
    templates.push(cardio);
    const unilateral=templates[1].moves.find(g=>g.sides==='single');
    if(unilateral)unilateral.sets.forEach((s,i)=>{s[4]='';s[5]=0;s[6]=i%2?'R':'L';});
    const history=[];
    function record(index,week,days) {
      const template=templates[index], endedAt=at(days);
      const startedAt=endedAt-(index===3?37:48+((week+index)%6)*3)*60000;
      const w=reduce({action:'start',template},startedAt).workout;
      w.session='sample_'+week+'_'+index;
      w.endedAt=endedAt;
      w.selected=0;
      const hard=index===1&&week<2;
      for(const [i,g] of w.moves.entries()){
        const x=exercises.get(g.key);
        if(!x||x.n!==g.name)throw Error('请同步动作总表');
        for(const [j,s] of g.sets.entries()){
          const m=w.marks[s[0]]||{};
          if(index===3){
            if(i===0)s[2]+=week*18;
            else s[2]-=Math.min(week,8);
          }else{
            const delta=Math.floor(week/2)*(x.e==='杠铃'?25:10);
            s[1]=Math.max(10,s[1]-delta);
            s[2]=Math.max(1,s[2]-(hard?2:week<2?0:(week+i+j)%3));
            m.rpe=hard?9:week<2?7.5:7+(i+j+week)%4*.5;
          }
          w.marks[s[0]]=m;
          s[3]=1;
        }
      }
      w.rev+=w.moves.reduce((n,g)=>n+g.sets.length,0);
      w.notes._session=['【感受 · 适中】最后两组节奏稳定。','【感受 · 吃力】下拉未达到目标次数。','【感受 · 适中】记录了完整的组间休息。','【感受 · 轻松】完成 5 公里和计时支撑。'][index];
      history.push(w);
    }
    const measurements=[];
    for(let w=0;w<12;w++){
      record(0,w,w*7);
      record(2,w,w*7+2);
      record(1,w,w*7+4);
      if(w%2===0)record(3,w,w*7+5);
      measurements.push({day:day(w*7+1),height:175,weight:round(71.8+w*.24+Math.sin(w)*.4),
        bodyFat:round(17.5+w*.15),waist:round(80+w*.27),skeletalMuscle:round(32.6-w*.08)});
    }
    const bench=templates[0].moves[0];
    bench.sets.forEach(s=>{s[4]='';s[5]=0;s[6]='';s[7]={min:8,max:10,effort:8};});
    const tools={
      schedule:{method:'rotate',since:history.at(-1).startedAt,order:[1,2,3],week:[0,0,0,0,0,0,0]},
      folders:[{name:'力量分化',ids:[1,2,3]},{name:'耐力训练',ids:[4]}],
      favorites:[bench.key,run.k,plank.k,templates[2].moves[0].key,templates[1].moves[0].key],
      targets:{chest:{lo:8,hi:14,feel:'良好'},quadriceps:{lo:8,hi:12,feel:'一般'},'upper-back':{lo:8,hi:16,feel:'疲劳'}},
      bodyGoals:{weight:[70,72],waist:[78,80]},rack_default:{bar:20,step:2.5,db:2,stock:[[20,4],[15,2],[10,2],[5,2],[2.5,2],[1.25,1]]}
    };
    return {schema:1,templates,nextId:5,history,workout:reduce({action:'initial'}).workout,
      personal:{name:'体验用户',bodySex:'male',theme:'auto',measurements,latest:measurements[0],
        fields:['bodyFat','waist','skeletalMuscle'],customExercises:[],notes:{[bench.key]:'留意每组节奏，最后一组记录 RPE。'},
        exercisePrefs:{},tools,gyms:{active:'',items:[
          {id:'g_sample_club',name:'街角健身房',equipment:['bb','rack','bench','incline','db','cable','pulldown','row','legpress','quad','pull']},
          {id:'g_sample_home',name:'家中 · 哑铃和凳子',equipment:['db','bench']},
          {id:'g_sample_free',name:'出差 · 徒手',equipment:[]}
        ]}}};
  }

  window.LaiyingdeExperience={
    foldKey:sample?foldKey:'laiyingde-fold',
    storage:sample?{
      read(){
        let raw=localStorage.getItem(key);
        if(!raw){
          raw=JSON.stringify(generate());
          localStorage.setItem(key,raw);
        }
        return raw;
      },
      commit(data){localStorage.setItem(key,data);return true;}
    }:null
  };
  // The simulated history is always identified, including in the training screen.
  document.addEventListener('DOMContentLoaded',()=>{
    const bar=document.createElement('div');
    bar.id='preview-bar';
    bar.innerHTML='<span>'+(sample?'模拟数据 · 12 周':'本地预览')+'</span>'+
      (sample?'<button id="guide">体验指南</button><button id="switch-data">退出体验</button>':
      '<button id="switch-data">体验 12 周模拟数据 ›</button>');
    document.getElementById('app').before(bar);
    const switchMode=mode=>{location.hash=mode;location.reload();};
    document.getElementById('switch-data').onclick=()=>switchMode(sample?'normal':'sample');
    if(!sample)return;
    const T=window.LaiyingdeTools;
    if(root.hasAttribute('data-tutorial'))T.open('tutorial','welcome');
    document.getElementById('guide').onclick=()=>T.show('体验指南',
      T.row(T.btn('tutorial','新手教程','welcome'),T.btn('tutorial','进阶教程','advanced'))+
      T.note('初始样本包含 42 次训练、12 次身体测量和 3 个场地。这里的操作只改变模拟记录。退出后可回到原预览。')+
      ['训练 · 在排程与轮换中点月份展开日历。推日和拉日可查看加重、减载建议。',
       '动作库 · 编辑「街角健身房」并搜索推肩，点「配重对照」对比挂片和插片。',
       '历史 · 按日期查看、补录训练或整理重复动作。',
       '分析 · 点选正背面肌群查看负荷和推荐动作，在训练进度看热力图和周期对比，到训练复盘查看月报、生成 AI 提示词。',
       '我的 · 点趋势图查看身体记录，滑动切换指标。图下方可直接打开两种计算器。'].map(t=>'<section>'+T.esc(t)+'</section>').join('')+
      T.row(T.btn('resetSample','重新生成样本'),T.btn('clearSample','清除样本并退出')));
    for(const reset of [true,false]){
      T.set(reset?'resetSample':'clearSample',()=>T.show(reset?'重置模拟记录':'清除模拟记录',
        T.note('本次模拟中的修改和进行中的训练将被清除。原预览记录保持不变。'),'确认',()=>{
          localStorage.removeItem(key);localStorage.removeItem(foldKey);
          switchMode(reset?'sample':'normal');
        }));
    }
  });
})();
