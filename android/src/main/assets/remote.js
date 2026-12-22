'use strict';
LaiyingdeTools.register(T=>{
  const {model,btn,note,input,select,show,set,slot,send,val,el,esc,close}=T;
  slot('connections',()=>model().app?.localOnly?'':btn('dav','WebDAV 加密备份')+btn('davStatus','备份状态')+btn('davStop','关闭每日备份'));
  set('davStatus',()=>send('davStatus'));
  set('davStop',()=>show('关闭自动备份',note('停止后续任务并清除本机配置，远端文件仍保留。'),'确认关闭',()=>send('remote',{op:'disable'})));
  const password=id=>input(id,id==='pass'?'应用密码':'加密口令 · 至少 12 位','','password','autocomplete="off"');
  set('dav',()=>show('WebDAV 加密快照',note('只使用你信任的 HTTPS 目录。快照包括训练、计划、昵称、身体记录、动作及备注，不含照片、视频和场地。请单独保管加密口令，遗失后无法恢复。')+
    input('url','目录地址','','url')+input('user','用户名')+password('pass')+password('password')+
    select('operation','操作',{upload:'上传新快照',auto:'上传并启用每日自动备份',restore:'恢复指定快照'})+
    input('file','仅恢复填写 · 远端备份文件名')+note('自动模式会在设备保存加密连接配置。单次操作不会取消已启用的定期任务。'),
    '检查操作',()=>{
      const op=val('operation'),data={op:op==='restore'?'restore':'upload',url:val('url'),user:val('user'),pass:el('pass').value,password:el('password').value,file:val('file'),auto:op==='auto'};
      if(new URL(data.url).protocol!=='https:'||data.password.length<12||!data.user||!data.pass||op==='restore'&&!data.file)throw Error('请检查目录、账号、口令和文件名。');
      confirmRemote(data,op==='restore'?'下载并解密':data.auto?'上传并每日备份':'上传单次快照');
    }));
  function confirmRemote(data,action){
    show('确认连接',note(action+'\n'+data.url)+(data.prompt?note(data.prompt):''),'确认'+action,()=>{
      send('remote',data);show('处理中',note('正在连接 '+new URL(data.url).host));
    });
  }
  set('askModel',()=>{
    const prompt=document.getElementById('review-text').value;
    show('使用兼容模型',note('仅发送刚才预览的文本。服务地址和 API 密钥仅用于本次请求，回答不会自动改写训练。')+
      input('url','完整 HTTPS 地址 · /v1/chat/completions','','url')+input('model','模型名')+
      input('token','API 密钥（可选）','','password','autocomplete="off"'),'预览请求',()=>{
        if(!val('model')||new URL(val('url')).protocol!=='https:')throw Error('请填写模型名与 HTTPS 服务地址');
        confirmRemote({op:'model',url:val('url'),model:val('model'),token:val('token'),prompt},'发送给模型');
      });
  });
  window.strengthRemote=(kind,text)=>{
    if(kind==='answer')show('模型回复','<div style="white-space:pre-wrap;user-select:text">'+esc(text)+'</div>'+
      note('请核对建议。可将 LAIYINGDE-JSON 计划打开为新草稿。'), '预览计划',(text.includes('LAIYINGDE-JSON')||!!window.LaiyingdeLegacy&&text.includes(window.LaiyingdeLegacy.replyStart))?()=>T.previewSuggestion(text):null);
    else show(kind==='error'?'操作未完成':'WebDAV 备份',note(text));
  };
});
