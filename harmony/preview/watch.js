const byId = id => document.getElementById(id);
const models = [
  ['华为 WATCH 5 · 46 mm', 466, 466],
  ['华为 WATCH GT 5 · 46 mm', 466, 466],
  ['华为 WATCH FIT 4', 408, 480],
  ['vivo WATCH 3', 466, 466],
  ['vivo WATCH 5', 466, 466]
];
for (const [model, w, h] of models) byId('models').add(new Option(model + '  ·  ' + w + ' × ' + h));
byId('models').onchange = () => {
  const [, w, h] = models[byId('models').selectedIndex];
  const shape = detectForm({screenWidth:w, screenHeight:h});
  byId('case').style.setProperty('--ratio', w + '/' + h);
  byId('case').style.setProperty('--radius', shape === 'round' ? '50%' : '25%');
  byId('face').classList.toggle('round', shape === 'round');
};
byId('models').onchange();

let sharedState, seq = 0, mode = '', wakeUntil = 0;
function emit(op, value) {
  const event = eventFor(sharedState, 'preview', ++seq, op, value, Date.now());
  if (event) document.querySelector('iframe').contentWindow.Strength.send(JSON.stringify({
    action: 'previewEvent', session: sharedState.session, event
  }));
}
function button(where, text, click, style = '') {
  const b = document.createElement('button');
  b.className = style;
  b.textContent = text;
  b.onclick = click;
  byId(where).append(b);
}
function setTime() {
  const ms = Math.max(0, wakeUntil - Date.now()), seconds = Math.ceil(ms / 1000);
  byId('value').textContent = Math.floor(seconds / 60) + ':' + String(seconds % 60).padStart(2, '0');
  byId('track').style.setProperty('--angle', 360 * Math.min(1,ms / Math.max(1,wakeUntil - sharedState.restStarted)) + 'deg');
  if (!ms) showWatch();
}
setInterval(() => { if (wakeUntil) setTime(); }, 250);
function showWatch() {
  const s = sharedState, entry = current(s);
  const resting = active(s) && s.restUntil > Date.now();
  wakeUntil = resting ? s.restUntil : 0;
  byId('face').classList.toggle('resting', resting);
  byId('actions').replaceChildren();
  byId('adjust').replaceChildren();
  const title = byId('name'), label = byId('label'), value = byId('value'), tip = byId('tip');
  value.textContent = '';
  if (!active(s) || !entry) {
    label.textContent = '来硬的';
    title.textContent = !active(s) ? '等待训练' : s.moves.length ? '已完成全部组' : '等待添加动作';
    tip.textContent = !active(s) ? '在手机端选择模板，点击「开始」。手表会显示当前动作和组数。' :
      s.moves.length ? '请在手机端结束训练，选择保存或放弃。' : '在手机上添加一个动作，开始记录。';
    if (!active(s)) button('actions','开始体验', () => {
      const frame = document.querySelector('iframe');
      const app = frame.contentWindow;
      // Trigger a real phone-side start. Never close an unsaved editor from the watch.
      const start = frame.contentDocument.querySelector('[data-act=startTpl]');
      if (start && frame.contentDocument.querySelector('#overlay.hidden')) start.click();
      else {
        frame.scrollIntoView({behavior:'smooth'});
        tip.textContent = '请先在手机端返回「训练」，选择或新建模板。';
      }
    }, 'main');
    return;
  }
  const {group, row, index} = entry;
  const phoneOnly = group.name.endsWith('（手机记）');
  label.textContent = (resting ? '休息 · 下一组' : '第 ' + (index+1) + ' / ' + group.sets.length + ' 组');
  title.textContent = group.name;
  if (resting) {
    tip.textContent = '两端共用手机的休息截止时间。可以在手表调整秒数，或直接跳过。';
    button('actions','−10', () => emit('rest', -10));
    button('actions','跳过', () => emit('rest', 0), 'rest');
    button('actions','+10', () => emit('rest', 10));
    setTime();
    return;
  }
  tip.textContent = phoneOnly ? '计时、距离在手机端记录，表端可以完成组。' : '点击重量或次数调整数值，再点「完成组」。手机会同步记录，并开始组间休息。';
  if (!phoneOnly && !mode) {
    button('adjust', row[1]/10 + ' kg', () => { mode = 'weight'; showWatch(); }, 'metric');
    button('adjust', row[2] + ' 次', () => { mode = 'reps'; showWatch(); }, 'metric');
  } else if (!phoneOnly) {
    const isWeight = mode === 'weight', delta = isWeight ? 5 : 1, number = row[isWeight ? 1 : 2];
    value.textContent = isWeight ? number/10 + ' kg' : number + ' 次';
    button('actions', '−', () => emit(mode, Math.max(0,number-delta)));
    button('actions', '确定', () => { mode = ''; showWatch(); }, 'rest');
    button('actions', '+', () => emit(mode, Math.min(isWeight ? 5000 : 999,number+delta)));
    return;
  }
  button('actions', '完成组', () => emit('done',1), 'main');
}
window.displayWatch = (wire, theme) => {
  if (wire.session !== sharedState?.session || wire.selected !== sharedState?.selected) mode = '';
  sharedState = wire;
  const palette = resolveWatchTheme(theme);
  for (const [name, color] of Object.entries({primary:palette.accent, ink:palette.accentInk, rest:palette.rest, restInk:palette.restInk}))
    byId('face').style.setProperty('--' + name,color);
  showWatch();
};
