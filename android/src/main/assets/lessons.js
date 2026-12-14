'use strict';

// Interactive examples. Only the in-memory rehearsal and built-in catalog are available here.
const GangjiLessons = (() => {
  const pic = window.GangjiGearArt.svg;
  const escape = window.GangjiTools.esc;
  const btn = (id,text,cls='',more='') => '<button type="button" data-try="'+id+'" class="'+cls+'" '+more+'>'+text+'</button>';
  const tick = '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m5 12 5 5L20 7"/></svg>';
  const name = id => window.EXERCISE_LIST.find(x=>x.k===id)?.n || '';
  const options = (key,values,current) => '<div class="ins-seg learn-seg" data-target="learn-'+key+'">'+
    Object.entries(values).map(([k,v])=>btn(key+':'+k,v,'ins-seg-btn'+(String(current)===k?' on':''),'aria-pressed="'+(String(current)===k)+'"')).join('')+'</div>';
  const note = text => '<p class="learn-caption">'+text+'</p>';
  const line = (label,value) => '<div class="learn-line"><span>'+label+'</span><b>'+value+'</b></div>';
  const done = text => '<div class="learn-result">'+tick+'<b>'+text+'</b></div>';
  const exerciseKeys=['barbell-bench-press','barbell-bent-over-row-overhand','barbell-squat'];
  const sample = () => ({key:exerciseKeys[0],kg:20,reps:8,period:'week',load:60,rpe:8,schedule:'fixed',weekday:1});
  const result = d => name(d.key)+' · '+d.kg+' kg × '+d.reps+' 次';
  const compact = d => '<div class="learn-ex">'+pic('bb')+'<div><b>'+name(d.key)+'</b><small>杠铃 · 负重次数</small></div></div>';
  const timerText = s => String(Math.floor(s/60)).padStart(2,'0')+':'+String(s%60).padStart(2,'0');
  const basic=[
    {
      reset(d){d.started=false;d.template=false;},
      icon:'play', title:'开始一场训练', path:'训练', hint:'点「开始空白训练」，试着从零记录。平时也可以点已有计划旁的「开始」。',
      view:d=>d.started?done(d.template?'推日分化已就绪':'空白训练已就绪')+note('在训练页点左上角可以暂时收起训练。'):
        '<h3>训练</h3>'+btn('blank','＋ 开始空白训练','learn-main')+note('我的训练计划')+
        '<div class="learn-plan"><div><b>推日分化 · 胸肩三头</b><small>5 个动作 · 20 组</small></div>'+btn('template','开始','learn-soft')+'</div>',
      act(d,k){
        d.started=true;
        if(k==='template'){ d.template=true;return '模板会带入预设动作和组数。接下来试试给这次训练加一个动作。'; }
        return '空白训练由你自己选动作。练习过程不会启动真实训练。';
      }
    },
    {
      reset(d){d.chosen=false;d.picker=false;},
      icon:'library',title:'从动作库添加动作',path:'训练中 › 添加动作',hint:'点「添加动作」，再选一个动作。正式训练时还能按部位和器械筛选。',
      view(d){
        if(!d.picker)return '<h3>'+(d.template?'推日分化 · 胸肩三头':'空白训练')+'</h3><div class="learn-art">'+pic('bb')+'</div>'+btn('pick','＋ 添加动作','learn-main');
        return '<h3>选择动作</h3>'+exerciseKeys.map((id,i)=>btn('move:'+i,'<span>'+name(id)+'</span><small>'+['胸部','背部','下肢'][i]+'</small>'+(d.chosen&&d.key===id?tick:'<b>＋</b>'),'learn-pick'+(d.chosen&&d.key===id?' chosen':''))).join('');
      },
      act(d,k,v){
        if(k==='pick'){d.picker=true;return '';}
        d.key=exerciseKeys[+v];d.chosen=true;
        return '已加入'+name(d.key)+'。在动作库里点动作名称，还能查看主练和辅助肌群。';
      }
    },
    {
      edit(d,box){
        d.logged=false;
        const toggle=box.querySelector('[data-try=record]');
        toggle.className='learn-soft';toggle.setAttribute('aria-pressed','false');
      },
      reset(d){d.logged=false;},
      icon:'check',title:'记下完成的一组',path:'训练中 › 动作卡片',hint:'点数字修改重量和次数，再点右侧的勾。这里用的是示例数据，实际训练按自己的表现填写。',
      view:d=>compact(d)+'<div class="learn-set"><span>组</span><span>重量 kg</span><span>次数</span><span>完成</span><b>1</b>'+
        '<input aria-label="示例重量" type="number" inputmode="decimal" step=".1" value="'+d.kg+'"><input aria-label="示例次数" type="number" inputmode="numeric" value="'+d.reps+'">'+
        btn('record',tick,d.logged?'learn-main':'learn-soft','aria-label="完成这一组" aria-pressed="'+d.logged+'"')+'</div>'+(d.logged?done('已记录 · '+d.kg+' kg × '+d.reps+' 次'):note('只有勾选完成的组才会计入记录。')),
      act(d,k,v,root){
        if(d.logged){d.logged=false;return '';}
        const [w,n]=[...root.querySelectorAll('input')].map(x=>x.valueAsNumber);
        if(!(w>0&&w<=500&&Number.isInteger(w*10)&&Number.isInteger(n)&&n>0&&n<=999))throw Error('示例重量填 0.1–500 kg，次数填 1–999 的整数。');
        d.kg=w;d.reps=n;d.logged=true;return '这一组的容量是 '+Number((w*n).toFixed(1))+' kg。勾错时可以再点一次取消。';
      }
    },
    {
      reset(d){d.seconds=90;},
      icon:'timer',title:'掌握组间休息',path:'训练中 › 组间休息',hint:'打开休息计时后，勾完一组就会倒计时。试试调整 10 秒，或点「跳过」。',
      view:d=>'<div class="learn-timer"><small>组间休息</small><strong>'+timerText(d.seconds??90)+'</strong><span>下一组 · '+name(d.key)+'</span></div>'+
        '<div class="learn-row">'+btn('rest:-10','−10','learn-soft')+btn('rest:10','+10','learn-soft')+btn('rest:0','跳过','learn-main')+'</div>'+note('练习中的时间暂停，方便你慢慢试。'),
      act(d,k,v){d.seconds=+v?Math.min(599,Math.max(0,(d.seconds??90)+Number(v))):0;return d.seconds?'已调到 '+timerText(d.seconds)+'。真实训练中，倒计时会继续。':'已跳过本次休息。下次仍会使用你设置的时长。';}
    },
    {
      reset(d){d.saved=false;d.finishing=false;},
      icon:'save',title:'结束并保存',path:'训练中 › 结束',hint:'点右上角「结束」，再选「保存本次训练记录」。练习只会生成一条临时示例。',
      view:d=>d.saved?done('练习小结')+line('完成组数','1 组')+line('训练容量',Number((d.kg*d.reps).toFixed(1))+' kg'):
        d.finishing?'<h3>结束这次练习？</h3>'+note(result(d))+btn('save','保存本次训练记录','learn-main')+btn('resume','继续训练','learn-soft'):
        '<div class="learn-plan"><b>训练中</b>'+btn('finish','结束','learn-main')+'</div>'+compact(d)+line('已完成',d.kg+' kg × '+d.reps+' 次'),
      act(d,k){if(k==='save'){d.saved=true;return '保存后可以查看小结。如果改了模板，结束时也可以选择同步更新模板。';}d.finishing=k==='finish';return '';}
    },
    {
      reset(d){d.found=false;},
      icon:'calendar',title:'找回训练记录',path:'历史 › 当日记录',hint:'点日历上有标记的日期，找到刚才的练习。正式记录可以按日期查看，也能补录或编辑。',
      view(d){
        const date=new Date(),idx=(date.getDay()+6)%7;
        return '<h3>'+ (date.getMonth()+1)+' 月 · 本周</h3><div class="learn-week">'+[...'一二三四五六日'].map((w,i)=>{
          const num=new Date(date.getFullYear(),date.getMonth(),date.getDate()+i-idx).getDate();
          return btn('day:'+i,'<small>'+w+'</small><b>'+num+'</b>',i===idx?'marked'+(d.found?' chosen':''):'','aria-label="周'+w+(i===idx?'，有训练':'')+'"');
        }).join('')+'</div>'+(d.found?done(result(d)):note('有训练的日期会显示当日计划和容量。'));
      },
      act(d,k,v){if(+v!==(new Date().getDay()+6)%7)throw Error('这天没有示例记录。试试带圆点的日期。');d.found=true;return '已经找到这次训练。打开「分析」，还能看肌群负荷、训练进度和月报。';}
    }
  ];
  function reviewData(d){
    const now=Date.now();
    const rows=[0,2,5,12,18].map((days,i)=>({
      startedAt:now-(days*24*60+24)*60000,endedAt:now-(days*24*60+4)*60000,
      moves:[{key:d.key,name:name(d.key),sets:[[1,Math.round(d.kg*10),d.reps,1]]}]
    }));
    return window.GangjiReview.report(rows,d.period,now);
  }
  const muscles={chest:'胸大肌',deltoids:'三角肌',quadriceps:'股四头肌'};
  const advanced=[
    {
      icon:'gym',title:'按场地筛选动作',path:'我的 › 我的健身房 › 配重对照',hint:'看看两台推肩机的配重结构，选择其中一种。下方会显示这个场地可以匹配的动作。',
      view(d){
        const match=window.GangjiGyms.filter({equipment:['shoulder'],loading:{shoulder:d.gear}});
        return '<h3>推肩机 · 配重对照</h3><div class="learn-row">'+['plate','pin'].map((id,i)=>btn('gear:'+id,pic('shoulder',id)+'<b>'+['挂片式','插片式'][i]+'</b><small>'+['圆形杠铃片','配重块和插销'][i]+'</small>','learn-option'+(d.gear===id?' chosen':''))).join('')+'</div>'+
          (d.gear?note('匹配动作 · '+window.EXERCISE_LIST.filter(x=>match(x)&&window.GangjiGyms.requirements.get(x.k)?.includes('shoulder')).map(x=>x.n).join('、')):'');
      },
      act(d,k,v){d.gear=v;return '已选'+(v==='plate'?'挂片式':'插片式')+'。动作库和推荐会按场地筛选，未注明配重方式的动作仍会保留。';}
    },
    {
      icon:'library',title:'建一套常用模板',path:'训练 › 新建模板',hint:'起一个模板名，用「添加动作」放进一个动作，再保存。下次就可以直接从计划卡片开始。',
      reset(d){d.inPlan=false;d.draftName='我的训练计划';},
      view:d=>'<div class="learn-plan"><b>新建模板</b>'+btn('storePlan','保存','learn-main')+'</div>'+
        '<label class="learn-field">模板名称<input maxlength="30" value="'+escape(d.draftName)+'"></label>'+
        (d.inPlan?compact(d)+line('组目标','8–10 次 · RPE 8'):btn('append','＋ 添加动作','learn-soft'))+
        note('练习使用示例动作，正式编辑时可以从动作库自由选择。'),
      act(d,k,v,box){
        d.draftName=box.querySelector('input').value.trim();
        if(k==='append'){d.inPlan=true;return '';}
        if(!d.draftName)throw Error('请先填写模板名。');
        if(!d.inPlan)throw Error('先点「添加动作」，再保存模板。');
        return '示例模板已就绪。在编辑页点「组目标」，还能设置次数范围、目标 RPE 和休息时间。';
      }
    },
    {
      icon:'calendar',title:'安排下一练',path:'训练 › 排程与轮换',hint:'点一个星期安排推日，或切到「完成后轮换」体验计划如何前进。',
      view:d=>options('schedule',{fixed:'固定星期',rotate:'完成后轮换'},d.schedule)+(d.schedule==='fixed'?
        '<div class="learn-week">'+[...'一二三四五六日'].map((n,i)=>btn('week:'+i,'<small>周</small><b>'+n+'</b>',d.scheduled&&i===d.weekday?'chosen':'')).join('')+'</div>'+line('推日分化',d.scheduled?'每周'+[...'一二三四五六日'][d.weekday]:'选择星期'):
        line('下一练',['推日','拉日','腿日'][d.turn||0])+btn('turn','模拟完成当前计划','learn-main')),
      act(d,k,v){
        if(k==='schedule'){d.schedule=v;return '';}
        if(k==='week'){d.weekday=+v;d.scheduled=true;return '固定星期会每周重复。临时变化可以在日历里只改这一次。';}
        d.turn=((d.turn||0)+1)%3;return '完成后按顺序轮到下一项。没有完成时，第二天仍是同一项。';
      }
    },
    {
      icon:'effort',title:'记录用力程度',path:'训练中 › 正式组 / RPE',hint:'模板里的组目标是计划值。这里记录实际表现。选一个 RPE，看看对应的预留次数 RIR。',
      view:d=>compact(d)+line('计划目标','8–10 次 · RPE 8')+options('rpe',{7:'RPE 7',8:'RPE 8',9:'RPE 9',10:'RPE 10'},d.rated?d.rpe:null)+
        line('预留次数',d.rated?'约 '+(10-d.rpe)+' 次':'待选择'),
      act(d,k,v){d.rated=true;d.rpe=+v;return 'RPE '+v+' 对应 RIR '+(10-v)+'。找不到入口时，在「我的 › 训练设置」切回完整显示。';}
    },
    {
      icon:'cycle',title:'把动作编成循环组',path:'训练中 › 动作设置 › 排序与循环',hint:'从第一个动作开始，选择连续编组的数量，点「应用循环规则」，看看一轮如何安排。',
      view:d=>options('size',{2:'2 个动作交替',3:'3 个动作交替'},d.size||2)+
        exerciseKeys.map((k,i)=>line(i<(d.size||2)?'第 '+(i+1)+' 个':'独立动作',name(k))).join('')+
        (d.cycle?done('一轮 '+d.cycle+' 组 · 轮末休息'):btn('cycle','应用循环规则','learn-main')),
      reset(d){d.cycle=0;},
      act(d,k,v){
        if(k==='size'){d.size=+v;d.cycle=0;return '';}
        d.cycle=d.size||2;
        return '每个动作各完成一组再休息。想拆开时，从「循环设置」回到「排序与循环」。';
      }
    },
    {
      reset(d){d.calculated=false;},
      icon:'plates',title:'算出每侧配片',path:'训练中 › 训练工具 › 杠铃配片',hint:'这里假设空杆 20 kg，两侧对称。选一个示例总重量，查看每侧要装的杠铃片。',
      view(d){
        const r=Practice.plates(d.load,20,[[20,2],[15,2],[10,2],[5,2],[2.5,2]]);
        return '<h3>目标总重量</h3>'+options('load',{40:'40 kg',60:'60 kg',75:'75 kg'},d.calculated?d.load:null)+
          (d.calculated?'<div class="learn-discs">'+r.side.map(n=>'<div>'+pic('plate')+'<b>'+n+' kg</b></div>').join('')+'</div>'+line('每侧',r.side.join(' + ')+' kg'):'<div class="learn-art">'+pic('plate')+'</div>');
      },
      act(d,k,v){d.calculated=true;d.load=+v;return '总重量包含空杆和两侧的片。正式计算前，先核对空杆重量和场地库存。';}
    },
    {
      reset(d){d.adjusted=false;},
      icon:'trend',title:'看懂渐进建议',path:'训练 › 计划卡片 › 查看渐进建议',hint:'示例计划连续两次达到次数上限，且每组 RPE 不超过 8。点「预览调整」看看下次的草稿。',
      view:d=>'<h3>杠铃卧推</h3>'+line('前一次','40 kg × 10 次 · RPE 8')+line('上一次','40 kg × 10 次 · RPE 8')+
        (d.adjusted?done('计划草稿 · 40 → 42.5 kg'):btn('adjust','预览调整','learn-main')),
      act(d){d.adjusted=true;return '示例按 2.5 kg 步进。实际建议还会核对组数、原重量和器械档位，保存草稿后才会修改计划。';}
    },
    {
      icon:'body',title:'点选肌群看动作',path:'分析 › 肌群状态',hint:'点选正面图上有颜色的肌群，或点右侧名称，查看相关的主练动作。',
      view(d){
        const status={chest:{level:'high',label:'高负荷'},deltoids:{level:'mid',label:'中负荷'},quadriceps:{level:'low',label:'低负荷'}};
        const svg=window.GangjiBody.interactive('male','front',status,d.muscle,true);
        const examples=d.muscle?window.EXERCISE_LIST.filter(x=>x.m?.[d.muscle]===1&&!x.rc&&!x.recovery).slice(0,2):[];
        return '<div class="learn-map">'+svg+'<div>'+Object.entries(muscles).map(([k,n])=>btn('muscle:'+k,'<i class="rm-dot rm-'+status[k].level+'"></i>'+n,'learn-soft'+(k===d.muscle?' chosen':''))).join('')+'</div></div>'+
          (d.muscle?note(status[d.muscle].label+' · 主练示例 · '+examples.map(x=>x.n).join('、')):'');
      },
      act(d,k,v){d.muscle=v;return '颜色反映估算的近期训练负荷，灰色表示无记录。点「全部」可以再筛主练或辅助动作。';}
    },
    {
      reset(d){d.prompt=false;},
      icon:'review',title:'生成自己的复盘提示词',path:'分析 › 训练复盘 › AI 训练复盘',hint:'切换时间范围，点「生成并预览」。本次只使用练习数据，不会读取你的历史或发送给 AI。',
      view(d){
        const data=reviewData(d);
        return options('period',{last:'最近一次',week:'近 7 天',month:'近 30 天'},d.period)+line('模拟记录',data.rows.length+' 次训练')+
          (d.prompt?'<div class="learn-prompt" tabindex="0">'+escape(window.GangjiReview.prompt(data,{period:d.period,mode:'review'}))+'</div>':btn('generate','生成并预览','learn-main'));
      },
      act(d,k,v){if(k==='period'){d.period=v;d.prompt=false;return '';}d.prompt=true;return '实际使用时，身体记录和器材可以自行勾选。先核对内容，再决定是否复制到其他 AI。';}
    }
  ];
  return {basic,advanced,sample,tick};
})();
