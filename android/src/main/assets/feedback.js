'use strict';

// Only the form's public fill link belongs here. Never embed the Base URL or an API token.
LaiyingdeTools.register(T => {
  const form = 'https://r0cha4lx2kh.feishu.cn/share/base/shrcnGQEtd4j6pwlEV16r98sBzc';
  const issues = 'https://github.com/fengx1e/laiyingde/issues/new';
  const paths = {
    chat:'M4 4h16v13H10l-6 4zM8 9h8m-8 4h5',
    bug:'M5 5h14v14H5zM12 9v3m0 3v.1',
    idea:'M9 19h6m-5 3h4M9 16c0-3-4-3-4-8a7 7 0 0 1 14 0c0 5-4 5-4 8z',
    gear:'M2 10v4m3-7v10m3-12v14M8 12h8m0-7v14m3-12v10m3-7v4',
    link:'M14 4h6v6m0-6L10 14m0-9H4v15h15v-6',
    right:'M9 5l7 7-7 7'
  };
  const types = {
    bug:['问题反馈','闪退、显示或功能异常'],
    idea:['功能建议','希望增加或改进的功能'],
    gear:['动作与器械纠错','演示、器械或文字有误']
  };
  const icon = id => '<svg width="19" height="19" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="'+paths[id]+'"/></svg>';
  const item = (tool,id,title,detail) =>
    '<button type="button" class="menu-row feedback-row" data-tool="'+tool+'" data-ref="'+id+'">'+
      icon(id)+'<span>'+title+'<small>'+detail+'</small></span>'+icon('right')+'</button>';
  T.slot('about', () => '<section class="card menu-card"><button type="button" class="menu-row feedback-entry" data-tool="community">'+
    '<span>'+icon('chat')+'<span>帮助与反馈</span></span><span class="menu-detail">问题、建议与纠错</span>'+icon('right')+'</button></section>');
  T.slot('detail', ex => ex.custom ? '' : T.btn('correctMotion','动作纠错',ex.k));

  T.set('community', () => T.show('帮助与反馈',
    '<div class="feedback-group">'+Object.entries(types).map(([id,labels]) => item('feedback',id,...labels)).join('')+'</div>'+
    '<div class="feedback-group">'+item('publicIssue','link','GitHub 社区','公开讨论，需 GitHub 账号')+'</div>'+
    T.note('飞书反馈仅维护者可见，GitHub 议题公开可见。')));

  // Both phone hosts put the newest event first. Count only known event prefixes.
  // Never append a match, timestamp, server message or other part of a log line.
  const categories = [
    ['界面异常', /^手机界面错误/],
    ['操作失败', /^(?:手机操作错误|手机操作未保存|训练操作未保存)/],
    ['写入失败', /^(?:写入失败|训练写入失败|独立训练暂未写入)/],
    ['手表连接异常', /^(?:手表连接失败|未发现手表节点|手表应用无回执|手表节点在线但没有应用消息|小米 SDK 未回应监听操作)/],
    ['同步异常', /^(?:同步设置保存失败|同步到 ChatGPT · (?:失败|稍后重试))/],
    ['备份异常', /^(?:读取|恢复)备份失败/],
    ['图片或媒体异常', /^(?:分享图片失败|保存图片失败|自定义动作媒体保存失败)/],
    ['通知异常', /^通知接口不可用/]
  ];
  function diagnostics(logs) {
    const lines = (logs || []).slice(0,20).filter(line => typeof line === 'string')
      .map(line => line.replace(/^(?:\d{4}-\d\d-\d\d )?\d\d:\d\d:\d\d  /,''));
    const summary = [];
    for (const [name, pattern] of categories) {
      const count = lines.filter(line => pattern.test(line)).length;
      if (count) summary.push(window.LaiyingdeLang.t(name)+' × '+count);
    }
    return summary.join(' · ') || window.LaiyingdeLang.t('未匹配到已知异常');
  }

  function confirm(title, url, body, action, summary) {
    const app = T.model().app;
    const harmony = app.localOnly && app.platform === 'HarmonyOS';
    const canOpen = !app.localOnly || (harmony && typeof window.LaiyingdeDisk?.openFeedback === 'function');
    const optIn = summary ? '<div class="feedback-logs"><label><input id="t-diag" type="checkbox" autocomplete="off">附带诊断摘要</label>'+
      '<div class="feedback-counts" data-no-i18n>'+T.esc(summary)+'</div>'+
      T.note('仅统计最近 20 条应用日志。勾选后，摘要会出现在飞书链接和浏览器历史中。')+'</div>' : '';
    const link = () => summary && T.el('diag').checked ? url+'&prefill_'+encodeURIComponent('诊断摘要')+'='+encodeURIComponent(summary) : url;
    const address = T.input('address','反馈地址',url,'text','readonly')+
      '<button type="button" class="tool-link feedback-copy" id="t-copy">复制链接</button>';
    T.show(title, body + optIn + (canOpen ? '<details><summary>无法打开？查看链接</summary>'+address+'</details>' : address),
      canOpen ? action : '关闭', () => {
        if (!canOpen) return T.close();
        const target = link();
        if (summary) {
          T.el('diag').checked = false;
          T.el('diag').onchange();
        }
        if (harmony) window.LaiyingdeDisk.openFeedback(target);
        else T.send('source',{url:target});
      }, () => {
        const field = T.el('address'), copy = T.el('copy');
        if (summary) {
          const box = T.el('diag');
          box.checked = false;
          box.onchange = () => { field.value = link(); copy.textContent = '复制链接'; };
        }
        field.onclick = () => field.select();
        copy.onclick = async () => {
          try {
            await navigator.clipboard.writeText(link());
          } catch {
            field.focus();
            field.select();
            try {
              if (!document.execCommand('copy')) throw Error();
            } catch {
              copy.textContent = '请长按选中的文字，选择复制。';
              return;
            }
          }
          copy.textContent = '链接已复制';
        };
      });
  }
  T.set('publicIssue', () => confirm('社区反馈',issues,
    T.note('GitHub 议题公开可见。请先遮挡截图中的姓名、身体数据、设备标识和密钥。'),'打开 GitHub'));

  function feedback(id, ex) {
    const app = T.model().app;
    const title = types[id][0];
    const platform = app.localOnly ? app.platform : 'Android';
    const fields = {'反馈类型':title,'平台':platform,'应用版本':app.version};
    if (ex) {
      fields['动作编号'] = ex.k;
      fields['动作名称'] = ex.n;
      // A manual preview switch or a failed alternate can override the saved gym preference.
      const stage = document.querySelector('#overlay .detail-stage');
      if (stage?.querySelector('[data-motion]')?.dataset.motion === ex.k) {
        const kind = stage.querySelector('[data-act="motionType"][aria-pressed="true"]')?.dataset.kind;
        const loading = window.LaiyingdeGymIndex;
        const type = kind || loading?.needsType.get(ex.k);
        fields['演示机型'] = loading?.styles[type] || '默认演示';
      }
    }
    const selected = Object.entries(fields).filter(([,value]) => value);
    const query = selected.map(([k,v]) => 'prefill_'+encodeURIComponent(k)+'='+encodeURIComponent(v)).join('&');
    const preview = selected.map(([k,v]) => '<div><span>'+k+'</span><b>'+T.esc(v)+'</b></div>').join('');
    confirm(title,form+'?'+query,
      '<div class="feedback-preview">'+preview+'</div>'+
      T.note('飞书表单将预填以上信息。可在浏览器中添加打码截图，不会附带训练记录、身体数据或日志原文。'),
      '打开飞书表单',diagnostics(T.model().logs));
  }
  T.set('feedback', id => feedback(id));
  T.set('correctMotion', key => {
    const ex = T.ctx.resolve(key);
    if (ex && !ex.custom) feedback('gear', ex);
  });
});
