'use strict';

// Market and AppGallery adapters can implement the same status protocol when they ship.
// Never send a URL, a path, a version or a checksum from the WebView to the installer.
LaiyingdeTools.register(T => {
  const {ui}=T.ctx;
  const enabled=()=>T.model().app?.updateChannel==='open';
  const busy=()=>!!(T.work()?.session && !T.work().endedAt);
  const send=op=>T.send('appUpdate',{op});
  const icon='<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3v12m-5-5 5 5 5-5M4 15v3a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-3"/></svg>';
  const arrow='<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M9 6l6 6-6 6"/></svg>';
  const transfer=['downloading','waiting','verifying'];
  let state={phase:'idle',auto:true}, incoming=false, lastSample, speed='';
  const mb=n=>n>0&&n<104858?Math.ceil(n/1024)+' KiB':(n/1048576).toFixed(n<10485760?1:0)+' MiB';
  const badge=()=>state.version && !state.skipped;
  const label=()=>transfer.includes(state.phase)?'更新中':badge()?'有新版本':'';
  T.slot('profileUpdate',()=>enabled()?'<button type="button" data-tool="updates" class="menu-row update-entry">'+
    '<span class="menu-title">检查更新</span><span class="menu-detail">'+label()+'</span>'+arrow+'</button>':'');
  const messages={
    idle:'可检查 GitHub 上的最新正式版。', checking:'正在检查新版本…', current:'已是最新版本',
    offline:'暂时无法检查更新，请稍后重试。', transfer:'下载中断，可以重试或使用备用线路。',
    space:'剩余空间不足，请清理空间后重试。', storage:'无法保存安装包，请检查存储空间。',
    service:'系统下载服务暂不可用，请检查下载管理器。', unavailable:'无法打开系统页面，请检查安装来源设置。',
    patchInvalid:'增量更新未通过校验。请改用完整安装包。',
    invalid:'安装包校验未通过，已移除。请重新下载官方版本。',
    confirmMetered:'当前网络可能产生流量费用，仍要下载吗？',
    confirmAlternate:'备用线路也会使用当前网络，可能产生流量费用。继续下载吗？',
    waiting:'系统正在等待网络或重试下载。', verifying:'正在核对安装包和签名…',
    permission:'校验通过。请在系统设置中允许来硬的安装应用，再返回这里。',
    ready:'安装包已通过校验，安装需要你在系统中确认。'
  };
  const button=(op,title,primary=false)=>'<button type="button" class="btn '+(primary?'btn-primary':'btn-ghost')+
    '" data-tool="updateAction" data-ref="'+op+'">'+title+'</button>';
  function progress() {
    const pct=Math.min(100, Math.floor(100*state.bytes/state.size))||0;
    return '<div class="update-progress"><div><strong class="tabular">'+pct+'%</strong><span>'+
      (state.phase==='downloading'?speed:'')+'</span></div><progress value="'+pct+'" max="100"></progress>'+
      '<div class="tabular">'+mb(state.bytes)+' / '+mb(state.size)+'</div></div>';
  }
  function paint() {
    const root=document.getElementById('update-sheet');
    if (!root) return;
    const {phase,version,notes,size}=state;
    const pending=transfer.includes(phase);
    const checked=state.checked?new Date(state.checked).toLocaleString([],{
      month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',hour12:false
    }):'';
    const heading=pending?'正在更新':version?'发现新版本':'当前版本';
    const normal=version && !pending && !['checking','permission','ready','confirmMetered','confirmAlternate'].includes(phase);
    const hero='<div class="update-hero"><span class="update-icon">'+icon+'</span><div><small>'+heading+'</small>'+
      '<strong class="tabular">v'+T.esc(version||T.model().app.version)+'</strong>'+
      (version && !pending?'<small><span>当前版本</span> v'+T.esc(T.model().app.version)+'</small>':'')+'</div>'+
      (size?'<span class="update-size tabular">'+mb(size)+'</span>':'')+'</div>';
    const note=normal && notes?'<div class="update-notes">'+T.esc(notes.replace(/^>\s?/gm,'').replace(/\*\*/g,'')
      .replace(/\[([^\]]+)\]\(https?:\/\/[^)]+\)/g,'$1').replace(/^[-*] /gm,'• '))+'</div>':'';
    const choice=state.patchSize && version ? '<div class="update-choice">'+
      '<span>'+(state.delta?'增量更新':'完整安装包')+'</span>'+
      (state.delta?'<span><span>节省流量</span> '+mb(state.fullSize-size)+'</span>':'')+
      (normal && phase!=='patchInvalid'?button(state.delta?'useFull':'useDelta',state.delta?'切换到完整包':'切换到增量包'):'')+'</div>':'';
    let actions='';
    if (pending) {
      if (phase!=='verifying') actions=button('later','后台下载',true)+button('cancel','取消下载');
    } else if (phase==='confirmMetered'||phase==='confirmAlternate') {
      actions=button(phase==='confirmMetered'?'metered':'alternateMetered','使用当前网络下载',true)+button('status','返回');
    } else if (phase==='permission'||phase==='ready') {
      actions=(busy()?T.note('训练结束后可安装更新。'):phase==='permission'?button('permission','前往系统设置',true):
        button('install','安装更新',true))+button('cancel','移除安装包');
    } else if (phase!=='checking') {
      if (normal) {
        actions=(phase==='patchInvalid'?button('useFull','切换到完整包',true):button('download',phase==='available'?'下载更新':'重新下载',true))+
          '<div class="update-pair">'+button('later','稍后提醒')+button('skip','跳过此版本')+'</div>';
        if (['available','offline','transfer','invalid'].includes(phase))
          actions+=button('alternate','使用 CNB 备用下载');
      } else actions=button('check','检查更新',true);
      if (['offline','invalid','transfer','unavailable','service'].includes(phase)) actions+=button('page','前往 GitHub 发布页');
    }
    root.innerHTML=hero+choice+(pending?progress():'')+
      T.note(state.delta && phase==='verifying'?'正在合成并校验安装包…':messages[phase])+note+
      '<div class="update-buttons">'+actions+'</div>'+
      (!pending?'<div class="update-settings"><button type="button" class="menu-row banter-row" role="switch" aria-checked="'+state.auto+
        '" data-tool="updateAction" data-ref="'+(state.auto?'disable':'enable')+'"><span>自动检查更新</span><span class="banter-switch"></span></button>'+
        T.note('每天最多自动访问一次 GitHub，仅检查版本。下载需手动确认。')+
        '<div class="update-check">'+(checked?'<small><span>上次检查</span> '+T.esc(checked)+'</small>':'')+
        (normal?button('check','重新检查'):'')+'</div></div>':'');
  }

  function show() {
    T.show('版本更新','<div id="update-sheet"></div>',null,null,()=>{
      paint();
      return ()=>{
        incoming=false;
        if (state.phase==='verifying') send('dismiss');
      };
    });
  }
  T.slot('frame',frame=>{
    if (frame.workout?.session && !frame.workout.endedAt && !busy() && document.getElementById('update-sheet')) T.close();
  });
  T.set('updates',()=>{ if (enabled()) show(); });
  T.set('updateAction',op=>{
    if (op==='later') return T.close();
    if (!enabled()) return;
    if (op==='skip') T.close();
    if (op==='cancel') incoming=false;
    if (['download','metered','alternate','alternateMetered'].includes(op)) incoming=true;
    send(op);
  });

  window.strengthUpdateStatus=next=>{
    if (!enabled()) return;
    const sample=performance.now();
    if (next.phase==='downloading' && lastSample && sample-lastSample.at>=400 && next.bytes>=lastSample.bytes) {
      speed=mb((next.bytes-lastSample.bytes)*1000/(sample-lastSample.at))+'/s';
    } else speed='';
    lastSample=next.phase==='downloading'?{bytes:next.bytes,at:sample}:null;
    const progressOnly=next.phase===state.phase && ['downloading','waiting'].includes(next.phase);
    state=next;
    const entry=document.querySelector('.update-entry .menu-detail');
    if (entry) entry.textContent=label();
    if (next.prompt && !document.hidden && !busy() && !T.panel && !ui.overlay && !T.rehearsal &&
        ui.mode==='tabs' && ui.tab==='train' && !document.getElementById('walkthrough')) show();
    else if (progressOnly && document.querySelector('#update-sheet .update-progress'))
      document.querySelector('#update-sheet .update-progress').outerHTML=progress();
    else paint();
    if (incoming && next.phase==='ready' && !busy() && !document.hidden && document.getElementById('update-sheet')) {
      incoming=false;
      send('install');
    }
    if (!transfer.includes(next.phase)) incoming=false;
  };
});
