'use strict';

// The same adapter drives the local ArkWeb page and the isolated desktop demo.
// The page receives a copy: phone.js also modifies its own view model optimistically.
function createPhone(core, disk, now, render, demo) {
  const copy = value => JSON.parse(JSON.stringify(value));
  const unpack = raw => {
    const result = JSON.parse(raw);
    if (result.error) throw new Error(result.error);
    return result;
  };
  function workout(record, command) {
    return unpack(core.reduceWorkout(record ? JSON.stringify(record) : '', JSON.stringify(command), now()));
  }

  let state, wire, previous;
  const logs = [];
  function record(message) {
    const date = new Date(now());
    logs.unshift(date.toTimeString().slice(0, 8) + '  ' + message);
    logs.length = Math.min(logs.length, 20);
  }
  let lastNotice = '';
  function syncNotice(start) {
    if (demo) return;
    const w = state.workout;
    const active = w.session && !w.endedAt;
    let done = active ? 0 : -1, total = 0;
    if (active) {
      for (const group of [...(w.kept || []), ...w.moves]) {
        total += group.sets.length;
        for (const row of group.sets) if (row[3] === 1) ++done;
      }
    }
    const until = active && w.restUntil > now() ? w.restUntil : 0;
    const stamp = [w.session, done, total, until].join('/');
    if (lastNotice === stamp) return;
    try {
      disk.syncNotice(done, total, until, start);
      lastNotice = stamp;
    } catch {
      record('通知接口不可用');
    }
  }

  function publish() {
    render(copy({
      ...state, app: { localOnly: true, manualPlan: true, updateChannel: demo ? 'preview' : 'appgallery', platform: demo ? '浏览器演示' : 'HarmonyOS',
        version: demo ? '0.6.1 预览版' : '0.6.1 测试版' },
      online: false, hasNode: false, status: demo ? '本地表型预览' : '尚未接入设备',
      logs, photos: [], customMedia: {}
    }), copy(wire));
  }

  function ready() {
    const raw = disk.read();
    if (typeof raw !== 'string') throw new Error('未能读取训练数据');
    if (raw === '') {
      const templates = workout(null, { action: 'presets' }).plans.map((plan, i) => ({ ...plan, id: i + 1 }));
      state = { schema: 1, templates, nextId: templates.length + 1, history: [],
        personal: { name: '', theme: 'auto', bodySex: 'male', measurements: [], latest: {}, fields: [],
          customExercises: [], notes: {}, exercisePrefs: {} } };
    } else {
      state = JSON.parse(raw);
      if (state?.schema !== 1 || !state.workout?.epoch || !Array.isArray(state.templates) ||
          !Array.isArray(state.history) || !state.personal) throw new Error('记录版本或格式异常');
    }
    const result = workout(state.workout, { action: 'initial' });
    state.workout = result.workout;
    wire = result.wire;
    record(raw === '' ? '已加载初始计划' : '已读取本地记录');
    syncNotice(false);
    publish();
  }

  function apply(cmd) {
    const next = copy(state), p = next.personal;
    let nextWire = wire, checkpoint = previous;
    const index = next.history.findIndex(item => item.session === cmd.session);
    function savePlan(plan) {
      if (!plan.id) plan.id = next.nextId++;
      const i = next.templates.findIndex(t => t.id === plan.id);
      if (i === -1) next.templates.push(plan);
      else next.templates[i] = plan;
    }
    switch (cmd.action) {
      case 'importPlan': {
        const template = { ...cmd.template, id: 0 };
        const plan = workout(null, { action: 'plan', template }).plan;
        next.personal = unpack(core.updatePersonal(JSON.stringify(p), JSON.stringify(cmd), '')).personal;
        savePlan(plan);
        break;
      }
      case 'saveTemplate':
        savePlan(workout(null, { action: 'plan', template: cmd.template }).plan);
        break;
      case 'deleteTemplate':
        next.templates = next.templates.filter(t => t.id !== cmd.id);
        break;
      case 'orderTemplates': {
        const ids = [...new Set(cmd.ids)];
        const order = t => ids.includes(t.id) ? ids.indexOf(t.id) : ids.length;
        next.templates.sort((a, b) => order(a) - order(b));
        break;
      }
      case 'deleteHistory':
        if (index >= 0) {
          next.history.splice(index, 1);
          if (next.workout.session === cmd.session && next.workout.endedAt) {
            const cleared = workout(null, { action: 'initial' });
            next.workout = cleared.workout;
            nextWire = cleared.wire;
          }
        }
        break;
      case 'preference':
        p.tools = {...p.tools, [cmd.key]:cmd.value};
        break;
      case 'journal':
        for (const change of cmd.changes) {
          const i = next.history.findIndex(item => item.session === change.session);
          const result = workout(next.history[i], {...change, action:'journal'});
          if (i >= 0) next.history.splice(i,1);
          if (result.record) next.history.push(result.record);
        }
        next.history.sort((a,b) => b.endedAt-a.endedAt);
        break;
      case 'editHistory':
        if (index < 0) throw new Error('找不到训练记录');
        next.history[index] = workout(next.history[index], cmd).workout;
        break;
      case 'saveBanter': p.banter = cmd.enabled === true; break;
      case 'saveTheme': p.theme = cmd.theme; break;
      case 'setBodySex': p.bodySex = cmd.sex; break;
      case 'pinNote':
      case 'saveExercisePref': {
        const map = cmd.action === 'pinNote' ? p.notes : p.exercisePrefs;
        if (!/^[a-z][a-z0-9_-]{0,63}$/.test(cmd.key)) throw new Error('动作无效');
        const value = cmd.action === 'pinNote' ? cmd.text.trim() : cmd.pref;
        if (value) map[cmd.key] = value;
        else delete map[cmd.key];
        break;
      }
      case 'saveProfile': case 'editMeasurement': case 'deleteMeasurement':
      case 'saveGyms':
      case 'saveBodyFields': case 'saveCustomExercise': case 'deleteCustomExercise': {
        const date = new Date(now());
        const day = new Date(date.getTime() - date.getTimezoneOffset() * 60000).toISOString().slice(0, 10);
        next.personal = unpack(core.updatePersonal(JSON.stringify(p), JSON.stringify(cmd), day)).personal;
        if (cmd.action === 'saveCustomExercise') {
          for (const t of next.templates) for (const move of t.moves)
            if (move.key === cmd.exercise.k) move.name = cmd.exercise.n.trim();
        }
        break;
      }
      case 'undoLive':
      case 'start': case 'finish': case 'discard': case 'edit': case 'setRest':
      case 'addMove': case 'replace': case 'removeMove': case 'addSet': case 'removeSet':
      case 'addWarmup': case 'select': case 'markSet': case 'moveNote': case 'setMoveMeta':
      case 'sessionTool': case 'pause': case 'splitSides': case 'previewEvent': {
        if (cmd.action === 'previewEvent' && !demo) throw new Error('未接入手表');
        const undo = cmd.action === 'undoLive';
        if (undo && !previous) throw Error('没有可撤销的操作，或训练已变化');
        const result = workout(next.workout, undo ? {...cmd,previous} : cmd);
        checkpoint = !undo && !['start','finish','discard','pause','previewEvent'].includes(cmd.action)
          && result.workout.rev === state.workout.rev + 1 ? state.workout : null;
        next.workout = result.workout;
        nextWire = result.wire;
        if (cmd.action === 'finish') {
          next.history.unshift(copy(next.workout));
          if (result.plan) {
            // A finished workout knows nothing of the plan's weeks; keep them, as the Android store does.
            const old = next.templates.find(t => t.id === result.plan.id);
            if (old && old.cycle && !result.plan.cycle) result.plan.cycle = old.cycle;
            savePlan(result.plan);
          }
        }
        break;
      }
      default: throw new Error('此功能暂未开放');
    }
    let saved = false;
    try { saved = disk.commit(JSON.stringify(next)); } catch { /* Report the same failure for all storage errors. */ }
    if (!saved) {
      record('写入失败');
      throw new Error('写入失败，已保留上次记录');
    }
    record('已写入本地记录');
    state = next;
    previous = checkpoint;
    wire = nextWire;
    syncNotice(cmd.action === 'start');
    publish();
  }
  function uiError() {
    // Keep only the category in volatile diagnostics. Never persist the JS error message.
    record('手机界面错误');
    return logs.slice();
  }
  return { ready, apply, publish, uiError };
}

if (typeof module !== 'undefined') module.exports = createPhone;
else {
  const demo = document.documentElement.hasAttribute('data-demo');
  const phonePreview = document.documentElement.hasAttribute('data-phone-preview');
  const key = phonePreview ? 'laiyingde.browser.phone.v1' : 'laiyingde.browser.demo.v1';
  const storage = (phonePreview && window.LaiyingdeExperience?.storage) || (demo || phonePreview ? {
    read: () => localStorage.getItem(key) ?? '',
    commit: data => { localStorage.setItem(key, data); return true; }
  } : window.LaiyingdeDisk);
  function notice(message, fatal = false) {
    const box = document.getElementById('notice');
    box.textContent = message;
    box.hidden = false;
    clearTimeout(notice.timer);
    if (!fatal) notice.timer = setTimeout(() => { box.hidden = true; }, 3500);
  }
  const host = createPhone(window, storage, Date.now, (frame, wire) => {
    window.strengthUpdate(frame);
    if (demo && parent !== window) parent.displayWatch(wire, frame.personal.theme);
  }, demo || phonePreview);
  let loaded = false;
  window.Strength = {
    ready() {
      try { host.ready(); loaded = true; }
      catch (error) { console.error(error); notice('无法加载本机记录，已暂停写入。请检查存储后重启。', true); }
    },
    send(raw) {
      if (!loaded) return;
      if (raw.length > 70000) { notice('内容太长，未保存'); return; }
      const cmd = JSON.parse(raw);
      // AppGallery can implement this command and return window.strengthUpdateStatus in a future store build.
      if (cmd.action === 'appUpdate') return;
      if (cmd.action === 'uiError') {
        window.strengthPatch({logs:host.uiError()});
        return;
      }
      // Allow the originating click handler to finish navigating before replacing its model.
      queueMicrotask(() => {
        try {
          host.apply(cmd);
          if (cmd.action === 'saveProfile') notice('今日记录已保存');
          if (cmd.action === 'importPlan') notice('已导入计划「' + cmd.template.name + '」');
        } catch (error) {
          host.publish(); // Undo optimistic UI edits after validation or storage failure.
          notice(error.message || '操作未保存');
          if (cmd.action === 'finish' || cmd.action === 'discard') window.strengthShowWorkout();
        }
      });
    },
    image() { notice('预览版暂不支持系统分享'); }
  };
}
