'use strict';
LaiyingdeTools.register(T=>{
  const {model,slot,set,send,show,note,row,btn,el,close}=T;
  const android=()=>!model().app?.localOnly&&window.Strength?.csv;
  let heart='';
  slot('profile',()=>android()?btn('devices','健康设备'):'');
  slot('training',()=>android()?'<div id="t-heart" class="tool-note">'+T.esc(heart)+'</div>':'');
  slot('report',r=>android()?btn('writeHealth','写入 Health Connect',r.session):'');
  set('devices',()=>show('健康设备',note('Health Connect 使用 Android 14 及以上的系统服务，分别授权。蓝牙心率仅显示本次读数，不保存。')+
    btn('readHealth','读取近期体重')+row(btn('heart','连接心率带'),btn('heartOff','断开'))+'<div id="t-monitor">'+T.esc(heart)+'</div>'));
  set('writeHealth',session=>show('写入 Health Connect',note('仅提交这一次力量训练的起止时间。请核对训练类型。'),'确认写入',()=>{
    send('health',{session});close();
  }));
  set('readHealth',()=>send('health'));
  set('heart',()=>send('heart'));
  set('heartOff',()=>send('heart',{stop:true}));
  window.strengthPulse=value=>{
    heart=value;
    for(const id of ['heart','monitor'])if(el(id))el(id).textContent=value;
  };
});
