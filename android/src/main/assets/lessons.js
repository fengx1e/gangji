'use strict';
// Every selector resolves to the existing control. A read-only stop explains the result of an operation.
const GangjiLessons=(()=>{
  const tap=(selector,text)=>({selector,text});
  const act=(key,text)=>tap('[data-act="'+key+'"]',text);
  const tool=(key,text)=>tap('[data-tool="'+key+'"]',text);
  const read=(selector,text)=>({...tap(selector,text),read:true});
  const choose=(selector,text)=>({...tap(selector,text),change:true});
  const chapter=(icon,title,path,steps)=>({icon,title,path,steps});
  const pick=[
    tap('[data-act=pickPart][data-part="胸部"]','左侧按部位筛选。点「胸部」找一个卧推动作。'),
    tap('[data-act=chooseEx][data-key="barbell-bench-press"]','点「杠铃卧推」卡片，把它加进来。')
  ];
  const basic=[
    chapter('play','开始一场训练','训练',[
      act('startBlank','点「开始空白训练」，边练边加动作。有排程时，首页最上方的蓝色卡片就是今天的下一练。')
    ]),
    chapter('library','从动作库添加动作','训练中 › 添加动作',[
      tap('[data-act=openPicker][data-mode=add]','点「添加动作」，打开动作库。'),...pick
    ]),
    chapter('check','记下完成的一组','训练中 › 动作卡片',[
      tap('[data-act=openPad][data-field=weight]','点第一组的重量，打开数字键盘。练习里的数字仅作示例。'),
      tap('[data-act=padKey][data-val="2"]','输入示例重量 20 kg。先点 2，替换原来的重量。'),
      tap('[data-act=padKey][data-val="0"]','再点 0。以后也可以用上方的加减键微调。'),
      act('padSwitch','点这里切换到次数，不用先关掉键盘。'),
      tap('[data-act=padKey][data-val="8"]','点 8，表示这一组做了 8 次。'),
      act('padCommit','点「完成」收起键盘。'),
      act('toggleDone','点第一组右侧的勾，标记这组已经做完。只有勾选的组才会计入记录。')
    ]),
    chapter('timer','掌握组间休息','训练中 › 组间休息',[
      tap('[data-act=restDelta][data-val="10"]','这里显示剩余休息时间。点「+10」给这次休息加 10 秒。'),
      tap('[data-act=restDelta][data-val="0"]','点「跳过」提前结束休息，下次仍使用原来的时长。')
    ]),
    chapter('save','结束并保存','训练中 › 结束',[
      act('openFinish','训练结束时点右上角的「结束」，先检查本次完成情况。'),
      tap('[data-act=doFinish][data-upd="0"]','点「保存本次训练记录」。这里只保存到练习环境，退出后自动清除。'),
      act('insBack','这里是练后小结。点左上角返回，去「记录」的日历找到刚才那一组。')
    ]),
    chapter('calendar','找回训练记录','记录 › 日历',[
      tap('[data-tab=history]','在底栏点「记录」，日历里能找回每一次训练。'),
      tap('[data-act=calDay].selected','点今天的日期，查看当天的训练。'),
      act('historyDetail','点这张记录卡，查看动作、每组重量和次数。'),
      read('.sheet .sheet-title','已打开训练详情。真实训练也会保存在这里，练习记录会在退出引导时清除。')
    ])
  ];
  const analysis=tap('[data-tab=history]','点底栏的「记录」。日历、肌群、进度和复盘都在这里，用上方的分段切换。');
  const advanced=[
    chapter('gym','按场地筛选动作','我的 › 我的健身房 › 配重对照',[
      tap('[data-tab=profile]','点「我的」，去登记平时训练的场地。'),
      act('openGyms','进入「我的健身房」。第一次会直接打开添加页。'),
      tap('[data-gym^="edit:"]','点「编辑」，看这家示例健身房里有什么器械。'),
      tap('[data-gym="picture:shoulder"]','找到推肩机，点「配重对照」，看看两种机器有什么区别。'),
      tap('[data-type=pin]','左边挂圆形杠铃片，右边用插销选配重块。试着点右边的「插片式」。'),
      read('.gym-count>div','无需专用器材的动作会自动包含。器材新增只统计这个场地能满足全部要求的动作。'),
      tap('[data-gym=save]','点「保存并使用」。正式使用时，场地会影响动作库和推荐。')
    ]),
    chapter('library','建一套常用模板','训练 › ＋ › 新建模板',[
      act('openCreate','点右上角的「＋」。新建、粘贴导入和课表库都在这里。'),
      act('newTpl','点「新建模板」，把经常一起练的动作存成一套。'),
      read('#draft-name','在这里给计划起名。练习已填好一个示例名字。'),
      tap('[data-act=openPicker][data-mode=draftAdd]','点「添加动作」，选择模板中的第一个动作。'),...pick,
      act('saveDraft','点「保存」完成这个模板。正式使用时也可以先调整组数和目标。'),
      read('[data-act=startTpl]','保存的计划在这里。以后点「开始」就能带入整套动作。')
    ]),
    chapter('calendar','安排下一练','训练 › 排程与轮换',[
      tool('schedule','点首页的「排程与轮换」卡片，进入训练日历。'),
      tap('[data-method=rotate]','固定星期适合规律的日程。试试「完成后轮换」，练完一项再轮到下一项。'),
      tap('#t-ok','点保存，按这里的顺序轮换。练习不会改变你的真实排程。')
    ]),
    chapter('effort','记录用力程度','训练中 › 组型 / RPE',[
      tool('effort','点第一组下方的「组型 / RPE」，记录这组实际有多吃力。'),
      choose('#t-effort','展开并选一个 RPE。例如 RPE 8 表示估计还能做 2 次。'),
      tap('#t-ok','点「记录」保存这一组的实际表现。模板里的目标不会跟着改变。'),
      read('[data-tool=effort]','刚才选择的 RPE 已经显示在这一组旁边。')
    ]),
    chapter('cycle','把动作编成循环组','训练中 › 动作设置 › 排序与循环',[
      tool('options','从第一个动作的「动作设置」开始，把相邻动作编成一组。'),
      tool('order','点「排序与循环」，设置交替训练的顺序。'),
      choose('#t-count','展开并选择「2 个动作交替」。每个动作各做一组算一轮。'),
      tap('#t-ok','应用规则。每轮结束再休息，已经完成的动作会自动跳过。'),
      read('[data-tool=options]','这里变成了「循环设置」。再次打开可以调整或拆开编组。')
    ]),
    chapter('plates','算出每侧配片','训练中 › 训练工具 › 杠铃配片',[
      tool('extras','点「训练工具」，这里有配片计算和间歇计时。'),
      tool('plates','打开「杠铃配片」。目标总重量包含空杆和两侧的片。'),
      read('#t-result','这里给出每边的片重。计算前要核对空杆重量和可用的杠铃片。'),
      tap('#t-ok','点这里保存当前场地的配片设置。')
    ]),
    chapter('trend','看懂渐进建议','训练 › 计划卡片 › 进步与调整',[
      tool('planTools','点计划卡上的「进步与调整」。渐进建议、按今天的时间开练和多周周期都在这里。'),
      tool('progress','点「查看渐进建议」。这里准备了两次达到目标的示例记录。不填 RPE 时按次数判断，配不出下一档重量时会先建议加次数。'),
      tap('#t-ok','先看建议，再点「预览调整」，检查下次计划里的重量。'),
      act('saveDraft','这是调整后的草稿。正式使用时，点「保存」才会更新原计划。')
    ]),
    chapter('body','点选肌群看动作','记录 › 肌群',[
      analysis,tap('[data-tool=analysisMode][data-ref=muscles]','点「肌群」。红色表示近期负荷高，橙色中等，绿色较低。'),
      tap('.rm-region[data-ref=chest]','点人体图上的胸部，查看相关训练和推荐动作。'),
      tap('.rm-ex','点一个推荐动作，查看动作信息和相关肌群。'),
      read('#overlay .sheet-title','这里可以查看动作说明、主练和辅助肌群，也能把动作加入训练。')
    ]),
    chapter('review','生成自己的复盘提示词','记录 › 复盘 › AI 训练复盘',[
      analysis,tap('[data-tool=analysisMode][data-ref=reports]','切换到「复盘」，查看月报、年报和提示词工具。'),
      act('openReview','点「AI 训练复盘」。即使没连接 AI，也能在本机生成提示词。'),
      tap('[data-range=week]','点「近 7 天」，也可以按最近一次或整月复盘。'),
      tap('#review-next','点「生成并预览」。身体记录和场地器材都可以自己决定是否附上。'),
      read('#review-text','提示词可以核对和编辑。实际使用时可复制给其他 AI。本次练习没有发送任何信息。')
    ])
  ];
  return {basic,advanced};
})();
