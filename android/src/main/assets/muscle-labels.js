'use strict';

// Exercise targets can be more precise than the regions painted on the body map.
(function () {
  const names = {
    chest: '胸大肌', deltoids: '三角肌', triceps: '肱三头肌', biceps: '肱二头肌',
    forearm: '前臂肌群', abs: '腹直肌', obliques: '腹斜肌', neck: '颈部',
    'upper-back': '上背部', 'lower-back': '下背部', trapezius: '斜方肌',
    gluteal: '臀肌', quadriceps: '股四头肌', adductors: '内收肌群',
    hamstring: '腘绳肌', calves: '小腿肌群', tibialis: '胫骨前肌'
  };
  const regions = Object.fromEntries(Object.entries(names).map(([k, v]) => [v, k]));
  Object.assign(regions, {
    三角肌前束: 'deltoids', 三角肌中束: 'deltoids', 三角肌后束: 'deltoids',
    背阔肌: 'upper-back', 菱形肌: 'upper-back', 竖脊肌: 'lower-back',
    臀大肌: 'gluteal', 臀中肌: 'gluteal', '臀中肌/外展': 'gluteal', 大腿内收肌: 'adductors',
    前锯肌: 'obliques', 肩胛提肌: 'trapezius'
  });

  // Text-only emphasis, curated against the catalog instructions. For push-ups
  // feet elevated and hands elevated reverse the corresponding bench angles.
  // Avoid inferring a focus from a name, e.g. near-upright presses (60°).
  // Keep the original chest region for statistics, replacement ranking and maps.
  const chestFocus = new Map();
  for (const key of [
    'barbell-incline-bench-press', 'dumbbell-incline-bench-press', 'smith-machine-incline-bench-press',
    'kettlebell-incline-bench-press', 'cable-incline-bench-press', 'gj_0259', 'gj_0260',
    'lever-incline-single-arm-chest-press', 'incline-machine-chest-press',
    'dumbbell-incline-chest-fly', 'incline-dumbbell-fly-with-twist', 'cable-low-to-high-fly',
    'decline-push-up', 'incline-push-up-depth-jump', 'stability-ball-feet-elevated-push-up',
    'suspension-feet-elevated-push-up'
  ]) chestFocus.set(key, '上胸');
  for (const key of [
    'decline-barbell-bench-press', 'dumbbell-decline-bench-press', 'smith-machine-decline-bench-press',
    'cable-decline-bench-press', 'gj_0261', 'decline-machine-chest-press',
    'dumbbell-decline-chest-fly', 'cable-high-to-low-fly', 'incline-push-up',
    'wide-incline-push-up', 'close-grip-incline-push-up', 'reverse-grip-incline-push-up'
  ]) chestFocus.set(key, '下胸');

  function emphasis(ex) {
    if (!ex || ex.custom || ex.rc || ex.recovery || ex.p === '有氧' || !ex.m?.chest) return '';
    return chestFocus.get(ex.k) || '';
  }

  // Catalog weights describe the app's grouping, not measured muscle activation.
  function describe(ex) {
    if (ex?.custom && ex.assigned) {
      const targets = Object.keys(ex.m).filter(k => Object.hasOwn(names,k));
      return [['主练',1],['辅助',.5]].map(([role,w]) => [role,targets.filter(k=>ex.m[k]===w).map(k=>names[k])]).filter(([,group])=>group.length);
    }
    if (!ex || ex.custom || !ex.t) return [];
    if (ex.t === '心肺耐力') return [['目标', [ex.t]]];
    const main = [ex.t], helpers = [];
    for (const [slug, weight] of Object.entries(ex.m || {}).sort((a, b) => b[1] - a[1])) {
      if (!Object.hasOwn(names, slug) || slug === regions[ex.t] || !(weight > 0)) continue;
      // Hip flexors have no dedicated body-map region. Honor the specific target.
      if (weight === 1 && ex.t !== '髋屈肌') main.push(names[slug]);
      else if (weight < 1) helpers.push(names[slug]);
    }
    if (ex.rc || ex.recovery || ex.p === '有氧') return [['涉及', main.concat(helpers)]];
    return helpers.length ? [['主练', main], ['辅助', helpers]] : [['主练', main]];
  }

  const cache = new WeakMap();
  function rows(ex) {
    if (!ex) return [];
    if (!cache.has(ex)) cache.set(ex, describe(ex));
    return cache.get(ex);
  }

  function html(ex, esc) {
    const groups = rows(ex);
    if (!groups.length) return '';
    const focus = emphasis(ex);
    function label(name) {
      const suffix = name === names.chest && focus
        ? '<span class="muscle-focus">（偏' + focus + '）</span>' : '';
      return '<span class="muscle-name">' + esc(name) + suffix + '</span>';
    }
    return '<span class="muscle-labels">' + groups.map(([role, muscles]) =>
      '<span class="muscle-role"><b>' + role + '</b><span>' +
      muscles.map(label).join('、') +
      '</span></span>').join('') + '</span>';
  }

  // Lists show 主/辅 and mark the chest focus as 上/下: one line in rows, one line per role in tiles.
  // Tiles carry the short names too; CSS swaps them in when the tile is narrow.
  const roles = { 主练: '主', 辅助: '辅' };
  const short = {
    胸大肌: '胸', 三角肌: '肩', 三角肌前束: '肩前束', 三角肌中束: '肩中束', 三角肌后束: '肩后束',
    肱三头肌: '三头', 肱二头肌: '二头', 前臂肌群: '前臂', 腹直肌: '腹', 腹斜肌: '腹斜', 颈部: '颈',
    上背部: '上背', 下背部: '下背', 斜方肌: '斜方', 臀肌: '臀', 臀大肌: '臀大', 臀中肌: '臀中', '臀中肌/外展': '臀中',
    股四头肌: '股四', 内收肌群: '内收', 大腿内收肌: '内收', 腘绳肌: '腘绳', 小腿肌群: '小腿', 胫骨前肌: '胫前',
    背阔肌: '背阔', 菱形肌: '菱形', 竖脊肌: '竖脊', 前锯肌: '前锯', 肩胛提肌: '肩胛提', 髋屈肌: '髋屈', 心肺耐力: '心肺'
  };
  function shorten(name) { return short[name] || name.replace(/(肌群|肌|部)$/, '') || name; }
  function line(ex, esc, stack) {
    const groups = rows(ex);
    if (!groups.length) return '';
    const focus = emphasis(ex);
    const text = groups.map(([role, muscles]) => {
      // Chest keeps its upper/lower emphasis as one character: 胸大肌（上）, short 上胸.
      const long = muscles.map(name => name === names.chest && focus ? name + '（' + focus[0] + '）' : name);
      const brief = muscles.map(name => name === names.chest && focus ? focus : shorten(name));
      const full = esc(long.join('、'));
      const cell = stack ? '<span class="m-full">' + full + '</span><span class="m-short">' +
        esc([...new Set(brief)].join('、')) + '</span>' : full;
      // Characters on the full line, label included; the tile's container query adds the gap and margins.
      const fit = stack ? ' fit-' + Math.min(20, long.join('、').length + (roles[role] || role).length) : '';
      return '<span class="muscle-role' + fit + '"><b>' + (roles[role] || role) + '</b>' + cell + '</span>';
    });
    return '<span class="muscle-labels muscle-line' + (stack ? ' stack' : '') + '">' + text.join('') + '</span>';
  }

  function matches(ex, query) {
    if (rows(ex).some(([, muscles]) => muscles.some(name => name.includes(query)))) return true;
    const focus = emphasis(ex);
    if (!focus) return false;
    const side = focus[0];
    return ('胸大肌（偏' + focus + '）').includes(query) || query === focus + '肌' ||
      query === '胸大肌' + side + '部' || query === '胸肌' + side + '部';
  }

  function weights(mapping) {
    const valid = {};
    for (const key of Object.keys(names)) if ([1,.5].includes(mapping?.[key])) valid[key]=mapping[key];
    return valid;
  }
  const api = { rows, html, line, shorten, matches, names, weights };
  if (typeof module !== 'undefined') module.exports = api;
  else window.GangjiMuscles = api;
})();
