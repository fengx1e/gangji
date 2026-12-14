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

  // Catalog weights describe the app's grouping, not measured muscle activation.
  function describe(ex) {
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
    return '<span class="muscle-labels">' + groups.map(([role, muscles]) =>
      '<span class="muscle-role"><b>' + role + '</b><span>' +
      muscles.map(name => '<span class="muscle-name">' + esc(name) + '</span>').join('、') +
      '</span></span>').join('') + '</span>';
  }

  function matches(ex, query) {
    return rows(ex).some(([, muscles]) => muscles.some(name => name.includes(query)));
  }

  const api = { rows, html, matches };
  if (typeof module !== 'undefined') module.exports = api;
  else window.GangjiMuscles = api;
})();
