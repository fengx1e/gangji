'use strict';

/*
 * Statistics, single-exercise, workout summary and review pages, plus the share image.
 * phone.js only adds entry points: it calls init() with its helpers, renderInto() while a page is open,
 * handle() for clicks whose data-act starts with "ins", and back() for the system back gesture.
 * Every color comes from the theme variables (CSS classes here, getComputedStyle for the Canvas image).
 */
(function () {
  const S = window.GangjiStats;
  const BODY = window.GangjiBody;
  const WEEKDAY = ['周日', '周一', '周二', '周三', '周四', '周五', '周六'];
  const PERIODS = [['week', '本周'], ['month', '本月'], ['year', '今年'], ['all', '全部']];
  const PREV = { week: '上周', month: '上月', year: '去年', half: '上半年' };
  const TYPE_TAG = { warmup: '热身', drop: '递减', failure: '力竭' };
  const METRICS = [['e1rm', '估算 1RM'], ['top', '最大重量'], ['volume', '训练容量'], ['reps', '总次数']];
  const METRICS_BY_LOG = {
    weight_reps: METRICS,
    bw_reps: [['reps', '总次数'], ['maxReps', '单组最多'], ['top', '最大附加']],
    assisted_reps: [['minAssist', '最少辅助'], ['maxReps', '单组最多'], ['reps', '总次数']],
    reps: [['maxReps', '单组最多'], ['reps', '总次数']],
    time: [['maxTime', '单组最长'], ['duration', '累计时长']],
    weight_time: [['top', '最大负重'], ['maxTime', '单组最长'], ['duration', '累计时长']],
    distance_time: [['distance', '总距离'], ['duration', '时长'], ['bestPace', '最快配速']],
    weight_distance: [['top', '最大负重'], ['distance', '总距离']],
  };

  let ctx = null;
  const state = { stack: [], period: 'month', metric: 'e1rm', recordsAll: false, preview: null, busy: false, reportsAll: false, reportMetric: 'workouts' };

  // ---------------------------------------------------------------- formatting

  function esc(s) { return ctx.esc(s); }
  function history() { return (ctx.model().history || []).filter(w => w && w.session); }
  function personal() { return ctx.model().personal || {}; }
  function sex() { return personal().bodySex === 'female' ? 'female' : 'male'; }
  function num(n) { return String(Math.round(n)).replace(/\B(?=(\d{3})+(?!\d))/g, ','); }
  function kgText(n) { return Number.isInteger(n) ? String(n) : n.toFixed(1); }
  function secText(sec) {
    const s = Math.max(0, Math.round(sec || 0));
    const h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60), r = s % 60;
    return h > 0 ? h + ':' + String(m).padStart(2, '0') + ':' + String(r).padStart(2, '0')
      : String(m).padStart(2, '0') + ':' + String(r).padStart(2, '0');
  }
  function distText(meters) {
    const m = Math.max(0, Math.round(meters || 0));
    if (m >= 1000) {
      const km = m / 1000;
      return (Number.isInteger(km) ? String(km) : km.toFixed(km < 10 ? 2 : 1).replace(/\.?0+$/, '')) + ' km';
    }
    return m + ' m';
  }
  function paceText(secPerKm) {
    const p = Math.round(secPerKm || 0);
    return p > 0 ? Math.floor(p / 60) + "'" + String(p % 60).padStart(2, '0') + '"/km' : '—';
  }
  function setBrief(s, log) {
    const lt = log || s.log || 'weight_reps';
    const side = s.side ? (s.side === 'L' ? '左 ' : '右 ') : '';
    if (lt === 'bw_reps') return side + (s.weight > 0 ? '+' + kgText(s.weight) + ' kg × ' : '自重 × ') + s.reps;
    if (lt === 'assisted_reps') return side + (s.weight > 0 ? '−' + kgText(s.weight) + ' kg × ' : '自重 × ') + s.reps;
    if (lt === 'reps') return side + s.reps + ' 次';
    if (lt === 'time') return side + (s.weight > 0 ? '+' + kgText(s.weight) + ' kg · ' : '') + secText(s.reps);
    if (lt === 'weight_time') return side + (s.weight > 0 ? kgText(s.weight) + ' kg · ' : '') + secText(s.reps);
    if (lt === 'distance_time') return side + (s.distance > 0 ? distText(s.distance) + ' · ' : '') + secText(s.reps);
    if (lt === 'weight_distance') return side + (s.weight > 0 ? kgText(s.weight) + ' kg · ' : '') + distText(s.distance || 0);
    return side + (s.weight > 0 ? kgText(s.weight) + ' kg × ' + s.reps : '自重 × ' + s.reps);
  }
  function volume(kg) { return kg >= 10000 ? (kg / 1000).toFixed(1) + ' t' : num(kg) + ' kg'; }
  function minutes(ms) { return Math.max(0, Math.round(ms / 60000)); }
  function duration(ms) {
    const m = minutes(ms);
    // 「1:03」 reads like a minute and three seconds, so hours are spelled out: 1小时3分.
    return m >= 60 ? Math.floor(m / 60) + '小时' + (m % 60 ? m % 60 + '分' : '') : m + ' 分钟';
  }
  function hours(ms) { const h = ms / 3600000; return (h >= 10 ? Math.round(h) : h.toFixed(1)) + ' 小时'; }
  function clock(t) { const d = new Date(t); return String(d.getHours()).padStart(2, '0') + ':' + String(d.getMinutes()).padStart(2, '0'); }
  function day(t) { const d = new Date(t); return (d.getMonth() + 1) + '月' + d.getDate() + '日 ' + WEEKDAY[d.getDay()]; }
  function fullDay(t) { const d = new Date(t); return d.getFullYear() + '年' + (d.getMonth() + 1) + '月' + d.getDate() + '日'; }
  function shortDay(t) { const d = new Date(t); return (d.getMonth() + 1) + '/' + d.getDate(); }
  function hm(minutesOfDay) { return String(Math.floor(minutesOfDay / 60)).padStart(2, '0') + ':' + String(minutesOfDay % 60).padStart(2, '0'); }
  function when(w) { return w.startedAt || w.endedAt || 0; }
  function nameOf(key, fallback) { const ex = ctx.resolveEx(key); return (ex && ex.n) || fallback || key; }
  function muscleName(slug) { return BODY.NAMES[slug] || slug; }

  function delta(ch, kind, unit) {
    if (!ch || kind === 'all') return '';
    const pct = ch.ratio;
    if (ch.diff === 0) return '<span class="ins-delta">持平</span>';
    const up = ch.diff > 0;
    const text = unit === '%' ? (pct == null ? '新增' : (up ? '+' : '') + Math.round(pct) + '%') : (up ? '+' : '') + num(ch.diff) + unit;
    return '<span class="ins-delta ' + (up ? 'up' : 'down') + '"><i aria-hidden="true">' + (up ? '▲' : '▼') + '</i>' + text + '</span>';
  }

  function header(title, right) {
    return '<header class="active-header"><div class="active-bar">' +
      '<button type="button" class="icon-btn" data-act="insBack" aria-label="返回">‹</button>' +
      '<div class="active-center"><div class="active-name">' + esc(title) + '</div></div>' +
      (right || '<span class="icon-spacer"></span>') + '</div></header>';
  }

  function seg(items, current, act, attr) {
    return '<div class="ins-seg" role="tablist">' + items.map(([id, label]) =>
      '<button type="button" class="ins-seg-btn' + (id === current ? ' on' : '') + '" aria-pressed="' + (id === current) +
      '" data-act="' + act + '" data-' + attr + '="' + id + '">' + label + '</button>').join('') + '</div>';
  }

  function tile(label, value, extra, cls) {
    return '<div class="ins-tile' + (cls ? ' ' + cls : '') + '"><span class="ins-tile-label">' + label + '</span>' +
      '<b class="tabular">' + value + '</b>' + (extra ? '<span class="ins-tile-extra">' + extra + '</span>' : '') + '</div>';
  }

  /** Body map for the Monday-to-Sunday week holding `t`, shaded by absolute working-set counts. Sex comes from 我的 → 设置. */
  function weekBodyCard(list, t, title) {
    const week = S.weekOf(list, t);
    const load = week.totals.muscles;
    const s = sex();
    const chips = Object.keys(load).filter(k => load[k] > 0).sort((a, b) => load[b] - load[a]).slice(0, 6)
      .map(k => '<span class="ins-chip">' + esc(muscleName(k)) + ' <b class="tabular">' + kgText(Math.round(load[k] * 10) / 10) + '</b> 组</span>').join('');
    return '<section class="card ins-body-card">' +
      '<div class="ins-card-head"><h2>' + title + '</h2><span class="profile-note tabular">' +
      shortDay(week.start) + '–' + shortDay(week.end - 86400000) + ' · ' + week.totals.workouts + ' 次训练</span></div>' +
      '<div class="ins-bodies"><figure>' + BODY.svg(s, 'front', week.levels, '正面') + '<figcaption>正面</figcaption></figure>' +
      '<figure>' + BODY.svg(s, 'back', week.levels, '背面') + '<figcaption>背面</figcaption></figure></div>' +
      '<div class="ins-legend"><span>1–2 组</span>' +
      [1, 2, 3, 4].map(l => '<i class="bm-swatch bm-l' + l + '"></i>').join('') + '<span>10+ 组</span></div>' +
      (chips ? '<div class="ins-chips">' + chips + '</div>' : '<p class="profile-note">这些动作没有对应的肌肉数据</p>') +
      '</section>';
  }

  function empty(text) { return '<section class="card ins-empty">' + text + '</section>'; }

  // ---------------------------------------------------------------- statistics page

  function rangeLabel(kind, p, list) {
    if (kind === 'all') {
      const first = list.length ? Math.min(...list.map(when)) : 0;
      return first ? '自 ' + fullDay(first) + ' 起' : '';
    }
    const d = new Date(p.start);
    if (kind === 'week') return shortDay(p.start) + ' – ' + shortDay(p.end - 1);
    if (kind === 'month') return d.getFullYear() + '年' + (d.getMonth() + 1) + '月';
    return d.getFullYear() + '年';
  }

  function progressDetails() {
    const list = history(), kind = state.period, now = Date.now();
    if (!list.length) return empty('完成第一次训练后，这里会显示周期对比和个人纪录。');
    let html = '<div class="ins-page rm-stack"><h2>周期对比</h2>' +
      seg(PERIODS, kind, 'insPeriod', 'kind');
    const p = S.period(list, kind, now);
    const c = p.current, ch = p.changeSameSpan;
    html += '<div class="ins-range"><span>' + esc(rangeLabel(kind, p, list)) + '</span>' +
      (kind === 'all' ? '' : '<span>对比' + PREV[kind] + '同期</span>') + '</div>' +
      '<section class="ins-tiles">' +
      tile('训练次数', c.workouts, delta(ch && ch.workouts, kind, ' 次')) +
      tile('训练天数', c.days, delta(ch && ch.days, kind, ' 天')) +
      tile('训练容量', volume(c.volume), delta(ch && ch.volume, kind, '%'), 'accent') +
      tile('完成组数', num(c.sets), delta(ch && ch.sets, kind, ' 组')) +
      tile('总次数', num(c.reps), delta(ch && ch.reps, kind, ' 次')) +
      tile('训练时长', hours(c.duration), c.workouts ? '平均 ' + duration(c.duration / c.workouts) : '') +
      '</section>';

    const streak = S.streakWeeks(list, now);
    const rest = S.restDays(list, now);
    const anniversary = S.anniversary(list, now);
    const ms = S.milestones(list);
    html += '<section class="card"><div class="ins-card-head"><h2>训练习惯</h2></div><div class="ins-habits">' +
      '<div><b class="tabular">' + streak.current + '</b><span>连续训练周</span></div>' +
      '<div><b class="tabular">' + streak.longest + '</b><span>最长连续周</span></div>' +
      '<div><b class="tabular">' + (rest < 0 ? '—' : rest) + '</b><span>' + (rest === 0 ? '今天练过' : '天未训练') + '</span></div></div>' +
      (streak.current && !streak.thisWeek ? '<p class="profile-note">本周练一次就能保持连续。</p>' : '') +
      (anniversary && anniversary.today ? '<p class="ins-highlight">今天是你开始训练 ' + anniversary.years + ' 周年。</p>' :
        anniversary ? '<p class="profile-note">从 ' + fullDay(anniversary.first) + ' 第一次训练起，已经 ' + num(anniversary.days) + ' 天。</p>' : '') +
      milestoneBar('累计训练', ms.workouts, ms.next.workouts, ' 次') +
      milestoneBar('累计容量', ms.tonnes, ms.next.tonnes, ' 吨') + '</section>';

    if (c.workouts) {
      html += partsCard(c.parts);
      // A week is too short for a favourites list; it starts at the month view.
      if (kind !== 'week') html += '<section class="card"><div class="ins-card-head"><h2>最常练的动作</h2></div>' +
        c.topExercises.map(ex => exerciseRow(ex.key, ex.name, ex.sets + ' 组 · ' + volume(ex.volume))).join('') + '</section>';
    } else {
      html += empty('这段时间还没有训练。');
    }
    return html + strengthCard(list) + recordsCard(list) + '</div>';
  }

  /** Main lifts against bodyweight standards; bands read as names and a marker on a scale, never by color alone. */
  function strengthCard(list) {
    const C = window.GangjiCoach;
    if (!C || !C.strength) return '';
    const bw = Number(personal().latest && personal().latest.weight) || 0;
    const rows = C.strength(list, S, bw, sex(), Date.now(), 180);
    if (!rows.length) return '';
    const value = r => r.reps ? r.value + ' 次' : '1RM ≈ ' + kgText(r.value) + ' kg' + (r.ratio ? ' · ' + r.ratio + '× 体重' : '');
    const line = r => {
      if (r.level == null) return '<span class="profile-note">记录体重后显示等级</span>';
      const name = r.level ? C.LEVELS[r.level - 1] : '未到入门';
      return '<div class="ins-sl-scale" aria-hidden="true">' + (r.level ? '<i style="left:' + Math.round(r.pos * 100) + '%"></i>' : '') +
          C.LEVELS.map(n => '<span>' + n + '</span>').join('') + '</div>' +
        '<div class="ins-sl-foot"><b>' + name + '</b>' + (r.next ? '<span>距「' + r.next.name + '」还差 ' +
          (r.reps ? r.need + ' 次' : kgText(r.need) + ' kg') + '</span>' : '<span>已到最高一档</span>') + '</div>';
    };
    return '<section class="card ins-sl"><div class="ins-card-head"><h2>力量水平</h2><span class="profile-note">' +
        (bw ? '体重 ' + kgText(bw) + ' kg · ' : '') + (sex() === 'female' ? '女性' : '男性') + '标准</span></div>' +
      rows.map(r => '<div class="ins-sl-row"><button type="button" class="ins-sl-name" data-act="insExercise" data-key="' + esc(r.key) + '">' +
        '<b>' + esc(r.name) + '</b><span class="tabular">' + value(r) + '</span></button>' + line(r) + '</div>').join('') +
      '<p class="profile-note">按近半年最好的一组估算 1RM，与体重相比分五档；引体向上按单组最多次数。只是大致参考，不同标准之间会有出入。</p></section>';
  }

  function reportsPage() {
    const list = history(), now = Date.now();
    let html = '<div class="rm-stack"><button type="button" class="btn btn-accent-soft review-shortcut" data-act="openReview">AI 训练复盘<small>生成提示词 ›</small></button>';
    if (!list.length) return html + empty('保存训练后，这里会按月份和年份汇总报告。') + '</div>';
    const reports = S.availableReports(list, now).filter(r => r.available);
    if (reports.length) html += '<h2>近期报告</h2>';
    html += reports.map(r => '<button type="button" class="card ins-report-card" data-act="insReport" data-kind="' + r.kind +
      '" data-year="' + r.year + '" data-month="' + (r.month || '') + '" data-half="' + (r.half || '') + '">' +
      '<span class="ins-report-tag">' + (r.kind === 'month' ? '月报' : r.kind === 'half' ? '年中总结' : '年度总结') + '</span>' +
      '<b>' + esc(reportTitle(r)) + '</b><span class="ins-go">查看 ›</span></button>').join('');

    return html + historyReports() + '</div>';
  }

  function milestoneBar(label, value, next, unit) {
    if (!next) return '<div class="ins-milestone"><span>' + label + ' ' + num(value) + unit + '</span><span>已达成全部里程碑</span></div>';
    const pct = Math.min(100, value / next * 100);
    return '<div class="ins-milestone"><div class="ins-milestone-top"><span>' + label + '</span><span class="tabular">' +
      (unit === ' 吨' ? value.toFixed(1) : num(value)) + ' / ' + num(next) + unit + '</span></div>' +
      '<div class="ins-bar"><i style="width:' + pct.toFixed(1) + '%"></i></div></div>';
  }

  function partsCard(parts) {
    const rows = Object.keys(parts).map(k => [k, parts[k]]).sort((a, b) => b[1] - a[1]);
    const max = rows.length ? rows[0][1] : 1;
    const total = rows.reduce((n, r) => n + r[1], 0) || 1;
    return '<section class="card"><div class="ins-card-head"><h2>部位组数</h2><span class="profile-note">不含热身组</span></div>' +
      rows.map(([part, sets]) => '<div class="ins-part"><span>' + esc(part) + '</span><div class="ins-bar"><i style="width:' +
        (sets / max * 100).toFixed(1) + '%"></i></div><span class="tabular">' + sets + ' 组 · ' + Math.round(sets / total * 100) + '%</span></div>').join('') +
      '</section>';
  }

  function exerciseRow(key, name, detail, badge) {
    return '<button type="button" class="ins-row" data-act="insExercise" data-key="' + esc(key) + '">' +
      ctx.gifHtml(key, 'gif-xs') + '<span class="ins-row-main"><b>' + esc(nameOf(key, name)) + (badge || '') + '</b>' +
      '<span class="tabular">' + detail + '</span></span><span class="ins-go">›</span></button>';
  }

  function loadSuffix(load) {
    return load === 'per_hand' ? '（每只）' : load === 'one' ? '（单只）' : '';
  }
  function sideSuffix(sides) {
    return (sides === 'single' || sides === 'alternating') ? '（每侧）' : '';
  }

  function recordHeadline(r) {
    const ls = loadSuffix(r.load), ss = sideSuffix(r.sides);
    if (r.log === 'bw_reps') {
      return (r.maxAdded ? '最大附加 +' + kgText(r.maxAdded.value) + ' kg × ' + r.maxAdded.reps : '') +
        (r.maxAdded && r.maxReps ? ' · ' : '') + (r.maxReps ? '单组最多 ' + r.maxReps.value + ' 次' + ss : '');
    }
    if (r.log === 'assisted_reps') {
      return (r.minAssist ? '最少辅助 −' + kgText(r.minAssist.value) + ' kg × ' + r.minAssist.reps : '') +
        (r.minAssist && r.maxReps ? ' · ' : '') + (r.maxReps ? '最多 ' + r.maxReps.value + ' 次' : '');
    }
    if (r.log === 'reps') return r.maxReps ? '单组最多 ' + r.maxReps.value + ' 次' + ss + (r.bestTotalReps ? ' · 单次 ' + r.bestTotalReps.value + ' 次' : '') : '';
    if (r.log === 'time') return r.maxTime ? '最长 ' + secText(r.maxTime.value) + (r.bestSessionTime ? ' · 累计 ' + secText(r.bestSessionTime.value) : '') : '';
    if (r.log === 'weight_time') {
      return (r.maxWeight ? '最大 ' + kgText(r.maxWeight.value) + ' kg' + ls : '') +
        (r.maxWeight && r.maxTime ? ' · ' : '') + (r.maxTime ? '最长 ' + secText(r.maxTime.value) : '');
    }
    if (r.log === 'distance_time') {
      return (r.maxDistance ? '最远 ' + distText(r.maxDistance.value) : '') +
        (r.maxDistance && r.bestPace ? ' · ' : '') + (r.bestPace ? '最快 ' + paceText(r.bestPace.value) : '');
    }
    if (r.log === 'weight_distance') {
      return (r.maxWeight ? '最大 ' + kgText(r.maxWeight.value) + ' kg' + ls : '') +
        (r.maxWeight && r.maxDistance ? ' · ' : '') + (r.maxDistance ? '最远 ' + distText(r.maxDistance.value) : '');
    }
    if (r.maxWeight) return '最大 ' + kgText(r.maxWeight.value) + ' kg' + ls + ' × ' + r.maxWeight.reps + (r.e1rm ? ' · 1RM ≈ ' + kgText(r.e1rm.value) + ' kg' + ls : '');
    return r.maxReps ? '最多 ' + r.maxReps.value + ' 次' + ss : '';
  }

  function recordsCard(list) {
    const records = S.records(list);
    const rows = Object.keys(records).map(k => records[k]).filter(r => recordHeadline(r)).sort((a, b) => b.last - a.last);
    if (!rows.length) return '';
    const shown = state.recordsAll ? rows : rows.slice(0, 8);
    return '<section class="card"><div class="ins-card-head"><h2>个人纪录</h2><span class="profile-note">' + rows.length + ' 个动作</span></div>' +
      shown.map(r => exerciseRow(r.key, r.name, recordHeadline(r))).join('') +
      (rows.length > 8 ? '<button type="button" class="btn btn-ghost btn-sm" data-act="insRecordsAll">' +
        (state.recordsAll ? '收起' : '显示全部 ' + rows.length + ' 个') + '</button>' : '') + '</section>';
  }

  // ---------------------------------------------------------------- single exercise page

  function exerciseTiles(r, last, log) {
    const tail = tile('训练次数', r.sessions, '首次 ' + shortDay(r.first)) +
      tile('最近一次', shortDay(r.last), last.sets + ' 组');
    if (log === 'bw_reps') {
      return (r.maxAdded ? tile('最大附加', '+' + kgText(r.maxAdded.value) + ' kg', '× ' + r.maxAdded.reps + ' · ' + shortDay(r.maxAdded.date), 'accent') : tile('最大附加', '纯自重', '')) +
        (r.maxReps ? tile('单组最多', r.maxReps.value + ' 次', shortDay(r.maxReps.date), r.maxAdded ? '' : 'accent') : tile('单组最多', '—', '')) +
        (r.bestTotalReps ? tile('单次总次数', r.bestTotalReps.value + ' 次', shortDay(r.bestTotalReps.date)) : tile('单次总次数', '—', '')) +
        tail;
    }
    if (log === 'assisted_reps') {
      return (r.minAssist ? tile('最少辅助', '−' + kgText(r.minAssist.value) + ' kg', '× ' + r.minAssist.reps + ' · ' + shortDay(r.minAssist.date), 'accent') : tile('最少辅助', '—', '')) +
        (r.maxReps ? tile('单组最多', r.maxReps.value + ' 次', shortDay(r.maxReps.date)) : tile('单组最多', '—', '')) +
        tail;
    }
    if (log === 'reps') {
      return (r.maxReps ? tile('单组最多', r.maxReps.value + ' 次', shortDay(r.maxReps.date), 'accent') : tile('单组最多', '—', '')) +
        (r.bestTotalReps ? tile('单次总次数', r.bestTotalReps.value + ' 次', shortDay(r.bestTotalReps.date)) : tile('单次总次数', '—', '')) +
        tail;
    }
    if (log === 'time') {
      return (r.maxTime ? tile('单组最长', secText(r.maxTime.value), shortDay(r.maxTime.date), 'accent') : tile('单组最长', '—', '')) +
        (r.bestSessionTime ? tile('单次累计', secText(r.bestSessionTime.value), shortDay(r.bestSessionTime.date)) : tile('单次累计', '—', '')) +
        tail;
    }
    if (log === 'weight_time') {
      return (r.maxWeight ? tile('最大负重', kgText(r.maxWeight.value) + ' kg', shortDay(r.maxWeight.date), 'accent') : tile('最大负重', '—', '')) +
        (r.maxTime ? tile('单组最长', secText(r.maxTime.value), shortDay(r.maxTime.date)) : tile('单组最长', '—', '')) +
        tail;
    }
    if (log === 'distance_time') {
      return (r.maxDistance ? tile('最远距离', distText(r.maxDistance.value), shortDay(r.maxDistance.date), 'accent') : tile('最远距离', '—', '')) +
        (r.bestPace ? tile('最快配速', paceText(r.bestPace.value), shortDay(r.bestPace.date)) : tile('最快配速', '—', '≥400m 起计')) +
        tail;
    }
    if (log === 'weight_distance') {
      return (r.maxWeight ? tile('最大负重', kgText(r.maxWeight.value) + ' kg', shortDay(r.maxWeight.date), 'accent') : tile('最大负重', '—', '')) +
        (r.maxDistance ? tile('最远距离', distText(r.maxDistance.value), shortDay(r.maxDistance.date)) : tile('最远距离', '—', '')) +
        tail;
    }
    const ls = loadSuffix(r.load);
    return (r.maxWeight ? tile('最大重量' + ls, kgText(r.maxWeight.value) + ' kg', '× ' + r.maxWeight.reps + ' · ' + shortDay(r.maxWeight.date), 'accent') : tile('最多次数', r.maxReps ? r.maxReps.value + ' 次' : '—', r.maxReps ? shortDay(r.maxReps.date) : '', 'accent')) +
      (r.e1rm ? tile('估算 1RM' + ls, kgText(r.e1rm.value) + ' kg', kgText(r.e1rm.weight) + ' × ' + r.e1rm.reps) : tile('估算 1RM', '—', '')) +
      (r.bestSet ? tile('单组最佳', num(r.bestSet.value) + ' kg', kgText(r.bestSet.weight) + ' × ' + r.bestSet.reps) : tile('单组最佳', '—', '')) +
      (r.bestSession ? tile('单次容量', volume(r.bestSession.value), shortDay(r.bestSession.date)) : tile('单次容量', '—', '')) +
      tail;
  }

  function renderExercise(page) {
    const list = history();
    const h = S.exerciseHistory(list, page.key);
    const ex = ctx.resolveEx(page.key);
    const last = h.points[h.points.length - 1];
    const name = nameOf(page.key, last && last.detail && h.records && h.records.name);
    const note = (personal().notes || {})[S.storedKey(personal().notes, page.key)] || '';
    let html = header(name) + '<div class="scroll-pane"><div class="page-pad ins-page">' +
      '<section class="card ins-ex-hero">' + ctx.gifHtml(page.key, 'gif-md') + '<div class="ins-ex-meta">' +
      (ex ? '<span>' + esc(ex.p + ' · ' + ex.e) + '</span>' : '') +
      '<span class="ins-note' + (note ? '' : ' empty') + '">' + (note ? esc(note) : '还没有置顶备注') + '</span>' +
      '<button type="button" class="btn btn-sm" data-act="insNote" data-key="' + esc(page.key) + '">' + (note ? '编辑备注' : '添加备注') + '</button>' +
      '</div></section>';
    if (!h.points.length) return html + empty('还没有这个动作的训练记录。完成一组后，这里会显示纪录和曲线。') + '</div></div>';

    const r = h.records;
    const log = (r && r.log) || (last && last.log) || (ex && ex.lt) || 'weight_reps';
    const tabs = METRICS_BY_LOG[log] || METRICS;
    const metric = tabs.some(t => t[0] === state.metric) ? state.metric : tabs[0][0];

    html += '<section class="ins-tiles">' + exerciseTiles(r, last, log) + '</section>';

    html += '<section class="card"><div class="ins-card-head"><h2>变化曲线</h2></div>' + seg(tabs, metric, 'insMetric', 'metric') +
      chart(h.points, metric) + '</section>';

    const reps = log === 'weight_reps' ? S.REP_MAX.filter(n => r.repMax[n]) : [];
    if (reps.length) {
      html += '<section class="card"><div class="ins-card-head"><h2>次数纪录</h2><span class="profile-note">至少完成该次数的最大重量</span></div>' +
        '<div class="ins-repmax">' + reps.map(n => '<div><span>' + n + 'RM</span><b class="tabular">' + kgText(r.repMax[n].value) + '</b><small>' +
          shortDay(r.repMax[n].date) + '</small></div>').join('') + '</div></section>';
    }

    html += '<section class="card"><div class="ins-card-head"><h2>训练记录</h2><span class="profile-note">' + h.points.length + ' 次</span></div>' +
      h.points.slice().reverse().slice(0, 30).map(pt => '<button type="button" class="ins-log" data-act="insSummary" data-session="' + esc(pt.session) + '">' +
        '<span class="ins-log-day tabular">' + shortDay(pt.date) + '<small>' + new Date(pt.date).getFullYear() + '</small></span>' +
        '<span class="ins-log-sets">' + pt.detail.map(s => '<span class="ins-set' + (s.type ? ' ' + s.type : '') + ' tabular">' +
          esc(setBrief(s, pt.log)) + (s.rpe ? ' @' + s.rpe : '') + (s.type ? '<em>' + TYPE_TAG[s.type] + '</em>' : '') + '</span>').join('') + '</span>' +
        '<span class="ins-go">›</span></button>').join('') + '</section>';
    return html + '</div></div>';
  }

  function metricPointValue(p, metric) {
    if (metric === 'e1rm') return p.e1rm;
    if (metric === 'top') return p.top.weight;
    if (metric === 'volume') return p.volume;
    if (metric === 'reps') return p.reps;
    if (metric === 'maxReps') return Math.max(0, ...(p.detail || []).filter(s => s.type !== 'warmup').map(s => s.reps));
    if (metric === 'minAssist') return p.minAssist || 0;
    if (metric === 'maxTime') return Math.max(0, ...(p.detail || []).filter(s => s.type !== 'warmup').map(s => s.reps));
    if (metric === 'duration') return p.duration || 0;
    if (metric === 'distance') return p.distance || 0;
    if (metric === 'bestPace') return p.bestPace || 0;
    return 0;
  }

  function chart(points, metric) {
    const lowerBetter = metric === 'minAssist' || metric === 'bestPace';
    const pts = points.slice(-30).map(p => ({ t: p.date, v: metricPointValue(p, metric) })).filter(p => p.v > 0);
    if (pts.length < 2) return '<p class="profile-note">再练一次，就能看到变化曲线。</p>';
    const W = 320, H = 150, L = 8, R = 8, T = 14, B = 22;
    const lo = Math.min(...pts.map(p => p.v)), hi = Math.max(...pts.map(p => p.v));
    const span = hi - lo || Math.max(1, hi * 0.1);
    const t0 = pts[0].t, t1 = pts[pts.length - 1].t, tspan = t1 - t0 || 1;
    const xy = pts.map(p => [
      L + (p.t - t0) / tspan * (W - L - R),
      T + (lowerBetter ? (p.v - lo) / span : 1 - (p.v - lo) / span) * (H - T - B)
    ]);
    const line = xy.map(([x, y]) => x.toFixed(1) + ',' + y.toFixed(1)).join(' ');
    const area = 'M' + xy[0][0].toFixed(1) + ',' + (H - B) + ' L' + line.replace(/ /g, ' L') + ' L' + xy[xy.length - 1][0].toFixed(1) + ',' + (H - B) + ' Z';
    const fmt = v => {
      if (metric === 'volume') return volume(v);
      if (metric === 'reps' || metric === 'maxReps') return Math.round(v) + ' 次';
      if (metric === 'minAssist') return '−' + kgText(Math.round(v * 10) / 10) + ' kg';
      if (metric === 'maxTime' || metric === 'duration') return secText(v);
      if (metric === 'distance') return distText(v);
      if (metric === 'bestPace') return paceText(v);
      return kgText(Math.round(v * 10) / 10) + ' kg';
    };
    const first = pts[0].v, lastV = pts[pts.length - 1].v;
    const change = lastV - first;
    const diffText = () => {
      const sign = change > 0 ? '+' : change < 0 ? '−' : '';
      const abs = Math.abs(change);
      if (metric === 'volume') return (change > 0 ? '+' : '') + num(change) + ' kg';
      if (metric === 'reps' || metric === 'maxReps') return sign + Math.round(abs) + ' 次';
      if (metric === 'maxTime' || metric === 'duration') return sign + secText(abs);
      if (metric === 'distance') return sign + distText(abs);
      if (metric === 'bestPace') return sign + secText(abs) + '/km';
      return sign + kgText(Math.round(abs * 10) / 10) + ' kg';
    };
    const bestLabel = lowerBetter ? '最佳 ' + fmt(lo) : '最高 ' + fmt(hi);
    return '<svg class="ins-chart" viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="变化曲线">' +
      '<line class="ins-grid" x1="' + L + '" x2="' + (W - R) + '" y1="' + T + '" y2="' + T + '"/>' +
      '<line class="ins-grid" x1="' + L + '" x2="' + (W - R) + '" y1="' + (H - B) + '" y2="' + (H - B) + '"/>' +
      '<path class="ins-area" d="' + area + '"/><polyline class="ins-line" points="' + line + '"/>' +
      xy.map(([x, y]) => '<circle class="ins-dot" cx="' + x.toFixed(1) + '" cy="' + y.toFixed(1) + '" r="3"/>').join('') +
      '<text class="ins-axis" x="' + L + '" y="' + (H - 6) + '">' + shortDay(t0) + '</text>' +
      '<text class="ins-axis" x="' + (W - R) + '" y="' + (H - 6) + '" text-anchor="end">' + shortDay(t1) + '</text>' +
      '<text class="ins-axis" x="' + (W - R) + '" y="' + (T - 3) + '" text-anchor="end">' + esc(bestLabel) + '</text></svg>' +
      '<div class="trend-summary"><span>' + esc(fmt(first)) + '</span><b>' + esc(diffText()) + '</b><span>' + esc(fmt(lastV)) + '</span></div>';
  }

  // ---------------------------------------------------------------- workout summary

  function summaryData(rec, list) {
    const sum = S.summary(rec);
    const prs = S.newRecords(rec, list);
    const prKeys = new Set(prs.map(p => p.key));
    const before = list.filter(w => w.session !== rec.session && when(w) <= when(rec));
    const weekStart = S.startOfWeek(when(rec));
    const weekIndex = before.filter(w => when(w) >= weekStart).length + 1;
    const streak = S.streakWeeks(before.concat([rec]), when(rec));
    const vs = S.compareVolumes(rec, list);
    return {
      sum, prs, prKeys, weekIndex, streak: streak.current, vs,
      milestones: S.milestonesOf(rec, list),
      compare: vs.total.pct,
    };
  }

  function pctText(p) { return (p > 0 ? '+' : '') + p + '%'; }

  /** "+8%" in the accent color when up, muted when down; empty when there is no earlier volume. */
  function pctHtml(p) {
    return p == null ? '' : '<span class="vs-pct ' + (p >= 0 ? 'up' : 'down') + '">' + pctText(p) + '</span>';
  }

  function milestoneText(m) {
    return m.kind === 'workouts' ? '第 ' + m.value + ' 次训练' : '累计容量突破 ' + m.value + ' 吨';
  }

  function renderSummary(page) {
    const list = history();
    const rec = list.find(w => w.session === page.session);
    if (!rec) {
      const waiting = page.pendingSince && Date.now() - page.pendingSince < 15000;
      return header('训练小结') + '<div class="scroll-pane"><div class="page-pad ins-page">' +
        empty(waiting ? '正在保存训练…' : '找不到这次训练，可能已被删除。') + '</div></div>';
    }
    const d = summaryData(rec, list);
    const sum = d.sum;
    let html = header('训练小结') + '<div class="scroll-pane"><div class="page-pad ins-page">' +
      '<section class="card ins-hero"><div class="ins-hero-date tabular">' + day(rec.startedAt) + ' · ' + clock(rec.startedAt) + '–' + clock(rec.endedAt || rec.startedAt) + '</div>' +
      '<h1>' + esc(rec.name) + '</h1><div class="page-sub">本周第 ' + d.weekIndex + ' 练' + (d.streak > 1 ? ' · 连续训练 ' + d.streak + ' 周' : '') + '</div>' +
      '<div class="ins-hero-stats">' +
      tile('时长', duration(sum.duration)) + tile('训练容量', volume(sum.volume)) + tile('完成组数', sum.sets) +
      tile('新纪录', d.prs.length ? new Set(d.prs.map(p => p.key)).size : 0, '', d.prs.length ? 'accent' : '') + '</div>' +
      (d.compare != null ? '<div class="page-sub vs-total">比上次「' + esc(rec.name) + '」容量 ' + pctHtml(d.compare) +
        ' <span class="tabular">（上次 ' + volume(d.vs.total.previous) + '）</span></div>' : '') +
      (personal().banter ? '<p class="ins-highlight">' + (d.prs.length ? '今天是真的硬。 ' : '') + '榨干了，明天见。</p>' : '') +
      d.milestones.map(m => '<p class="ins-highlight">' + milestoneText(m) + '</p>').join('') + '</section>';

    // The week this workout belongs to (Monday to Sunday): which parts got enough work this week.
    html += weekBodyCard(list, when(rec), '本周训练部位');

    if (d.prs.length) {
      html += '<section class="card"><div class="ins-card-head"><h2>本次新纪录</h2></div>' +
        groupRecords(d.prs).map(list => {
          const main = list[0];
          return '<div class="ins-pr"><span class="ins-pr-badge">PR</span><span class="ins-pr-main"><b>' + esc(nameOf(main.key, main.name)) + '</b><span>' +
            list.map(p => p.label).join(' · ') + '</span></span>' +
            '<span class="tabular ins-pr-val">' + prValue(main) + '<small>之前 ' + prPrevious(main) + '</small></span></div>';
        }).join('') + '</section>';
    }

    const exNotes = [];
    if (sum.warmups) exNotes.push('容量含热身 ' + sum.warmups + ' 组');
    if (sum.recoverySets) exNotes.push('恢复 ' + sum.recoverySets + ' 组不计入热力图');
    html += '<section class="card"><div class="ins-card-head"><h2>动作</h2>' +
      (exNotes.length ? '<span class="profile-note">' + exNotes.join(' · ') + '</span>' : '') + '</div>' +
      (sum.exercises.length ? sum.exercises.map(ex => {
        const v = d.vs.byKey[ex.key];
        const bestText = ex.top ? setBrief(ex.top, ex.log) : '';
        return exerciseRow(ex.key, ex.name,
          ex.sets + ' 组' + (bestText ? ' · 最佳 ' + esc(bestText) : '') +
          (ex.volume > 0 ? ' · ' + volume(ex.volume) : '') +
          (v && v.pct != null ? ' · 比上次 ' + pctHtml(v.pct) : ''),
          d.prKeys.has(ex.key) ? '<span class="ins-pr-badge">PR</span>' : '');
      }).join('') : '<p class="profile-note">本次没有完成的正式组。</p>') + '</section>';

    html += '<div class="ins-share-actions"><button type="button" class="btn btn-primary" data-act="insPoster" data-session="' + esc(rec.session) + '">生成分享图</button></div>';
    return html + '</div></div>';
  }

  /** Records per exercise, the headline kind first. */
  function groupRecords(prs) {
    const order = {
      maxWeight: 0, maxAdded: 1, minAssist: 2, e1rm: 3, bestSet: 4, bestSession: 5,
      maxTime: 6, bestSessionTime: 7, maxDistance: 8, bestPace: 9, maxReps: 10, bestTotalReps: 11
    };
    const by = new Map();
    for (const p of prs) { if (!by.has(p.key)) by.set(p.key, []); by.get(p.key).push(p); }
    return Array.from(by.values()).map(list => list.sort((a, b) => (order[a.kind] ?? 99) - (order[b.kind] ?? 99)));
  }

  function prValue(p) {
    const ls = loadSuffix(p.load);
    const ss = sideSuffix(p.sides);
    if (p.kind === 'maxReps') return p.value + ' 次' + ss;
    if (p.kind === 'bestTotalReps') return p.value + ' 次';
    if (p.kind === 'maxAdded') return '+' + kgText(p.value) + ' kg';
    if (p.kind === 'minAssist') return '−' + kgText(p.value) + ' kg';
    if (p.kind === 'maxTime' || p.kind === 'bestSessionTime') return secText(p.value);
    if (p.kind === 'maxDistance') return distText(p.value);
    if (p.kind === 'bestPace') return paceText(p.value);
    if (p.kind === 'bestSession') return volume(p.value);
    if (p.kind === 'bestSet') return num(p.value) + ' kg';
    return kgText(p.value) + ' kg' + ls;
  }
  function prPrevious(p) { return prValue({ kind: p.kind, value: p.previous, load: p.load, sides: p.sides }); }

  // ---------------------------------------------------------------- reviews

  function reportTitle(r) {
    if (r.kind === 'month') return r.year + '年' + r.month + '月';
    if (r.kind === 'half') return r.year + ' 上半年';
    return r.year + ' 年';
  }

  const REPORT_METRICS = [['workouts', '次数'], ['volume', '容量'], ['duration', '时长'], ['sets', '组数']];

  function monthDay(t) { const d = new Date(t); return (d.getMonth() + 1) + '月' + d.getDate() + '日'; }
  function signed(n, text) { return (n > 0 ? '+' : n < 0 ? '−' : '±') + text(Math.abs(n)); }
  function volumeBig(kg) { return kg >= 1000 ? (kg / 1000).toFixed(kg >= 100000 ? 0 : 1) + '<em>吨</em>' : num(kg) + '<em>kg</em>'; }
  function hoursBig(ms) { const h = ms / 3600000; return (h >= 100 ? Math.round(h) : h.toFixed(1)) + '<em>小时</em>'; }

  /** Something familiar of about the same weight. */
  function volumeCompare(kg) {
    const things = [[180000, '架满载的大型客机'], [5000, '头成年非洲象'], [1500, '辆家用轿车'], [80, '台双开门冰箱']];
    for (const [unit, what] of things) {
      const n = kg / unit;
      if (n >= 1) return '约等于 ' + (n >= 10 ? Math.round(n) : n.toFixed(1)) + ' ' + what;
    }
    return '';
  }

  /** The period before, for labels: 11月 / 2025 / 上半年. */
  function prevName(page) {
    if (page.kind === 'month') return (page.month === 1 ? 12 : page.month - 1) + '月';
    if (page.kind === 'half') return page.half === 2 ? '上半年' : (page.year - 1) + '下半年';
    return String(page.year - 1);
  }
  function curName(page) { return page.kind === 'month' ? page.month + '月' : page.kind === 'half' ? (page.half === 2 ? '下半年' : '上半年') : String(page.year); }

  function shares(parts) {
    const total = Object.keys(parts || {}).reduce((n, k) => n + parts[k], 0);
    const out = {};
    for (const k of Object.keys(parts || {})) out[k] = total ? parts[k] / total * 100 : 0;
    return out;
  }

  /** Two lines that say what the period was about: the biggest change, and where the work went. */
  function headline(r, c, base, page) {
    const ch = r.change, lines = [];
    const metrics = [['训练容量', ch.volume], ['训练时长', ch.duration], ['训练次数', ch.workouts]].filter(([, x]) => x && x.ratio != null);
    if (base && base.workouts && metrics.length) {
      const [name, x] = metrics.reduce((a, m) => Math.abs(m[1].ratio) > Math.abs(a[1].ratio) ? m : a);
      lines.push(name + ' ' + (x.ratio > 0 ? '+' : '') + x.ratio.toFixed(1) + '%');
    } else lines.push(c.workouts + ' 次训练，' + c.days + ' 天打卡');
    const now = shares(c.parts), was = shares(base && base.parts);
    const top = Object.keys(now).sort((a, b) => now[b] - now[a])[0];
    const rise = Object.keys(now).map(k => [k, now[k] - (was[k] || 0)]).sort((a, b) => b[1] - a[1])[0];
    if (rise && base && base.workouts && rise[1] >= 5) lines.push('重心移向' + rise[0]);
    else if (top) lines.push(top + '练得最多');
    const say = top ? '练了 ' + c.workouts + ' 次，' + top + '一共 ' + c.parts[top] + ' 组，排在第一。' : '';
    return { lines, say, top, rise };
  }

  function seriesShort(metric, v) {
    if (!v) return '';
    if (metric === 'volume') return v >= 1000 ? (v / 1000).toFixed(v >= 100000 ? 0 : 1) + 't' : Math.round(v) + '';
    if (metric === 'duration') { const h = v / 3600000; return (h >= 10 ? Math.round(h) : h.toFixed(1)) + 'h'; }
    return String(v);
  }

  function seriesSay(series, page) {
    const metric = state.reportMetric, name = { workouts: '训练', volume: '训练容量', duration: '训练时长', sets: '完成组数' }[metric];
    const text = v => metric === 'workouts' ? v + ' 次' : metric === 'sets' ? v + ' 组' : metric === 'volume' ? volume(v) : hours(v);
    if (page.kind === 'month') {
      const cur = series[series.length - 1], prev = series.slice(0, -1).filter(m => m[metric] > 0);
      if (!prev.length) return '';
      const avg = prev.reduce((n, m) => n + m[metric], 0) / prev.length;
      const diff = Math.round((cur[metric] - avg) / avg * 100);
      return '<p class="ins-say">本月' + name + ' <b>' + text(cur[metric]) + '</b>，' + (Math.abs(diff) < 5 ? '和前几个月的平均水平相当。' :
        diff > 0 ? '比前几个月平均<b>多 ' + diff + '%</b>。' : '比前几个月平均少 ' + (-diff) + '%。') + '</p>';
    }
    const peak = series.reduce((a, m) => m[metric] > a[metric] ? m : a, series[0]);
    if (!peak[metric]) return '';
    return '<p class="ins-say"><b>' + peak.month + ' 月</b>是投入最多的月份，' + name + ' <b>' + text(peak[metric]) + '</b>。</p>';
  }

  /** One bar per month; the reviewed month (or, in a year, the best month) is highlighted. */
  function seriesCard(series, page) {
    const metric = state.reportMetric;
    const values = series.map(m => m[metric]);
    const max = Math.max(1, ...values);
    const best = page.kind === 'month' ? -1 : values.indexOf(Math.max(...values));
    const bars = series.map((m, i) => {
      const on = page.kind === 'month' ? m.current : i === best && values[i] > 0;
      const h = values[i] ? Math.max(4, values[i] / max * 100) : 0;
      return '<div class="ins-col' + (on ? ' on' : '') + '"><span class="ins-col-val tabular">' + seriesShort(metric, values[i]) + '</span>' +
        '<div class="ins-col-track"><i style="height:' + h.toFixed(1) + '%"></i></div>' +
        '<span class="ins-col-label">' + m.month + (series.length <= 6 ? '月' : '') + '</span></div>';
    }).join('');
    return '<section class="ins-sec"><div class="ins-sec-head"><h2>' + (page.kind === 'month' ? '近 6 个月' : '训练节律') + '</h2>' +
      seg(REPORT_METRICS, metric, 'insReportMetric', 'metric') + '</div>' +
      '<div class="ins-cols' + (series.length > 6 ? ' dense' : '') + '">' + bars + '</div>' + seriesSay(series, page) + '</section>';
  }

  /** Training days: a month grid for a month report, a week-by-weekday footprint for longer periods. */
  function calendarCard(list, page, r, now) {
    const byDay = new Map();
    for (const w of list) {
      const d = new Date(when(w)), k = d.getFullYear() * 10000 + (d.getMonth() + 1) * 100 + d.getDate();
      if (!byDay.has(k) || when(w) > when(byDay.get(k))) byDay.set(k, w);
    }
    const today = new Date(now), todayKey = today.getFullYear() * 10000 + (today.getMonth() + 1) * 100 + today.getDate();
    let body;
    if (page.kind === 'month') {
      const y = page.year, m = page.month, lead = (new Date(y, m - 1, 1).getDay() + 6) % 7, days = new Date(y, m, 0).getDate();
      let cells = '';
      for (let i = 0; i < lead; i++) cells += '<span></span>';
      for (let d = 1; d <= days; d++) {
        const k = y * 10000 + m * 100 + d, w = byDay.get(k);
        const cls = 'ins-day' + (w ? ' on' : '') + (k === todayKey ? ' today' : '') + (k > todayKey ? ' future' : '');
        cells += w ? '<button type="button" class="' + cls + '" data-act="insSummary" data-session="' + esc(w.session) + '">' + d + '</button>'
          : '<span class="' + cls + '">' + d + '</span>';
      }
      body = '<div class="ins-cal"><div class="ins-cal-head">' + ['一', '二', '三', '四', '五', '六', '日'].map(d => '<span>' + d + '</span>').join('') + '</div>' +
        '<div class="ins-cal-grid">' + cells + '</div></div>';
    } else {
      // Columns are weeks (Monday first), rows weekdays.
      const start = new Date(r.start), end = new Date(r.end);
      const cursor = new Date(start.getFullYear(), start.getMonth(), start.getDate() - (start.getDay() + 6) % 7);
      let cells = '', labels = '', week = 0;
      while (cursor < end) {
        if (cursor.getDay() === 1 && cursor.getDate() <= 7 && cursor >= start && cursor.getMonth() % 2 === 0) {
          labels += '<span style="grid-column:' + (week + 1) + '/span 4">' + (cursor.getMonth() + 1) + '月</span>';
        }
        const k = cursor.getFullYear() * 10000 + (cursor.getMonth() + 1) * 100 + cursor.getDate();
        cells += '<span class="ins-hm' + (cursor < start ? ' out' : byDay.has(k) ? ' on' : '') + (k === todayKey ? ' today' : '') + (k > todayKey ? ' future' : '') + '"></span>';
        cursor.setDate(cursor.getDate() + 1);
        if (cursor.getDay() === 1) week++;
      }
      const cols = 'grid-template-columns:repeat(' + (week + 1) + ',minmax(0,1fr))';
      body = '<div class="ins-hm-wrap"><div class="ins-hm-labels" style="' + cols + '">' + labels + '</div>' +
        '<div class="ins-hm-grid" style="' + cols + '">' + cells + '</div></div>';
    }
    const st = r.streakDays;
    const say = st && st.days > 1 ? '<p class="ins-say">' + monthDay(st.from) + '至' + monthDay(st.to) + '连续训练 <b>' + st.days + ' 天</b>，是' +
      (page.kind === 'month' ? '本月' : '这段时间') + '最长的连续打卡。</p>' : '';
    return '<section class="ins-sec"><div class="ins-sec-head"><h2>' + (page.kind === 'month' ? '训练日历' : '全年打卡') + '</h2>' +
      '<span class="profile-note">' + byDay.size + ' 天</span></div>' + body + say + '</section>';
  }

  /** Sets per body part, this period (filled dot) against the one before (hollow dot). */
  function structureCard(c, base, page, head) {
    const now = c.parts || {}, was = (base && base.parts) || {};
    const parts = Array.from(new Set(Object.keys(now).concat(Object.keys(was)))).sort((a, b) => (now[b] || 0) - (now[a] || 0) || (was[b] || 0) - (was[a] || 0));
    if (!parts.length) return '';
    const max = Math.max(1, ...parts.map(k => Math.max(now[k] || 0, was[k] || 0)));
    const hasBase = base && base.workouts;
    const rows = parts.map(k => {
      const a = (was[k] || 0) / max * 100, b = (now[k] || 0) / max * 100;
      return '<div class="ins-db"><span class="ins-db-name">' + esc(k) + '</span><div class="ins-db-track">' +
        (hasBase ? '<i class="ins-db-line" style="left:' + Math.min(a, b).toFixed(1) + '%;width:' + Math.abs(b - a).toFixed(1) + '%"></i>' +
          '<i class="ins-db-dot was" style="left:' + a.toFixed(1) + '%"></i>' : '') +
        '<i class="ins-db-dot" style="left:' + b.toFixed(1) + '%"></i></div>' +
        '<span class="ins-db-val tabular"><b>' + (now[k] || 0) + '</b>' + (hasBase ? '<small>' + (was[k] || 0) + '</small>' : '') + '</span></div>';
    }).join('');
    const sNow = shares(now), sWas = shares(was);
    const top3 = parts.filter(k => now[k]).slice(0, 3).map(k => k + ' ' + Math.round(sNow[k]) + '%').join('、');
    let say = (page.kind === 'month' ? '本月' : '这段时间') + '主要分布：' + top3 + '。';
    if (hasBase && head.rise && head.rise[1] >= 5) say = head.rise[0] + '占比 ' + Math.round(sWas[head.rise[0]] || 0) + '% → <b>' + Math.round(sNow[head.rise[0]]) + '%</b>；' + say;
    const title = hasBase && head.rise && head.rise[1] >= 5 ? '部位变化 · ' + head.rise[0] + '占比上升' : '部位变化';
    return '<section class="ins-sec"><div class="ins-sec-head"><h2>' + esc(title) + '</h2>' +
      (hasBase ? '<span class="ins-legend"><i class="was"></i>' + prevName(page) + '<i></i>' + curName(page) + '</span>' : '') + '</div>' +
      '<div class="ins-db-list">' + rows + '</div><p class="ins-say">' + say + '</p><p class="profile-note">正式组数，不含热身组</p></section>';
  }

  function liftText(b) { return b ? kgText(b.weight) + '×' + b.reps : '—'; }
  function setChange(b, a) {
    if (!b || !a) return '<span class="ins-chg">' + (b ? '新' : '—') + '</span>';
    const dw = b.weight - a.weight;
    if (dw) return '<span class="ins-chg' + (dw > 0 ? ' up' : '') + '">' + signed(dw, x => kgText(x) + ' kg') + '</span>';
    const dr = b.reps - a.reps;
    return '<span class="ins-chg' + (dr > 0 ? ' up' : '') + '">' + (dr ? '同重 ' + signed(dr, String) : '持平') + '</span>';
  }

  /** Heaviest set of the main lifts, against last month (month report) or the best ever before (longer periods). */
  function liftsCard(list, page) {
    const rows = (list || []).filter(p => p.best);
    if (!rows.length) return '';
    if (page.kind === 'month') {
      return '<section class="ins-sec"><div class="ins-sec-head"><h2>主项对比</h2></div><div class="ins-table four">' +
        '<div class="ins-tr head"><span>动作</span><span>' + prevName(page) + '</span><span>' + curName(page) + '</span><span>变化</span></div>' +
        rows.map(p => '<button type="button" class="ins-tr" data-act="insExercise" data-key="' + esc(p.key) + '"><span class="ins-tname">' + esc(nameOf(p.key, p.name)) + '</span>' +
          '<span class="tabular dim">' + liftText(p.previous) + '</span><span class="tabular">' + liftText(p.best) + '</span>' + setChange(p.best, p.previous) + '</button>').join('') +
        '</div><p class="profile-note">练得最多的动作各取最重的一组（重量×次数）。</p></section>';
    }
    return '<section class="ins-sec"><div class="ins-sec-head"><h2>主项进阶</h2><span class="profile-note">与之前的最好成绩相比</span></div>' +
      '<div class="ins-prog">' + rows.slice(0, 4).map(p => {
        const gain = p.before ? p.best.weight - p.before : 0;
        return '<button type="button" class="ins-prog-cell" data-act="insExercise" data-key="' + esc(p.key) + '"><span class="ins-prog-name">' + esc(nameOf(p.key, p.name)) + '</span>' +
          '<b class="tabular">' + kgText(p.best.weight) + '<em>kg</em><small>× ' + p.best.reps + '</small></b>' +
          '<span class="ins-prog-was">' + (p.before ? '之前最好 ' + kgText(p.before) + ' kg' : '之前没有记录') + '</span>' +
          '<span class="ins-prog-tag' + (gain > 0 || !p.before ? ' up' : '') + '">' + (gain > 0 ? '+' + kgText(gain) + ' kg 新高' : !p.before ? '首次记录' : gain === 0 ? '追平最好' : '保持中') + '</span></button>';
      }).join('') + '</div></section>';
  }

  /** Days, time, average, sets and longest run against the period before. */
  function rhythmCard(r, c, base, page) {
    if (!base || !base.workouts) return '';
    const prevSt = r.previousStreakDays ? r.previousStreakDays.days : 0, st = r.streakDays ? r.streakDays.days : 0;
    const avg = t => t.workouts ? minutes(t.duration / t.workouts) : 0;
    const rows = [['天数', base.days, c.days, ' 天'], ['时长', minutes(base.duration), minutes(c.duration), ' 分钟'], ['均时', avg(base), avg(c), ' 分钟'],
      ['正式组', base.sets, c.sets, ' 组'], ['连练', prevSt, st, ' 天']];
    return '<section class="ins-sec"><div class="ins-sec-head"><h2>数据对比</h2>' + (r.partial ? '<span class="profile-note">' + prevName(page) + '取同期</span>' : '') + '</div>' +
      '<div class="ins-table three"><div class="ins-tr head"><span>指标</span><span>' + prevName(page) + '</span><span>' + curName(page) + '</span></div>' +
      rows.map(([k, a, b, unit]) => '<div class="ins-tr"><span>' + k + '</span><span class="tabular dim">' + num(a) + '</span><span class="tabular"><b>' + num(b) + '</b>' + unit + '</span></div>').join('') +
      '</div></section>';
  }

  const SLOTS = [['清晨', '5–9 点', '早起训练派', '天还没完全亮就开始热身了。'], ['上午', '9–12 点', '上午行动派', '把一天里最好的状态留给训练。'],
    ['午间', '12–14 点', '午休挤时间', '午饭前后的空档也没有放过。'], ['下午', '14–18 点', '下午能量派', '在精力最足的下午去训练。'],
    ['晚间', '18–22 点', '下班训练党', '白天的事做完，晚上的时间留给训练。'], ['深夜', '22–5 点', '夜猫子', '夜深了，训练馆就是你的主场。']];

  function personaCard(r, c) {
    const top = r.slots.indexOf(Math.max(...r.slots)), slot = SLOTS[top];
    const fav = c.topExercises[0];
    return '<section class="ins-sec ins-persona"><div><span class="ins-k">训练时段</span><b>' + slot[2] + '</b>' +
      '<p>最常在' + slot[0] + '（' + slot[1] + '）训练，共 ' + r.slots[top] + ' 次。' + slot[3] + '</p></div>' +
      (fav ? '<button type="button" data-act="insExercise" data-key="' + esc(fav.key) + '"><span class="ins-k">练得最多</span><b>' + esc(nameOf(fav.key, fav.name)) + '</b>' +
        '<p>一共 <em class="tabular">' + fav.sets + '</em> 组正式组，容量 ' + volume(fav.volume) + '。</p></button>' : '') + '</section>';
  }

  /** The best new record per exercise in the period, headline kind first. */
  function reportRecordsCard(prs) {
    if (!prs.length) return '';
    const order = { maxWeight: 0, e1rm: 1, bestSet: 2, bestSession: 3, maxReps: 4 };
    const by = new Map();
    for (const p of prs) {
      const cur = by.get(p.key);
      if (!cur) by.set(p.key, { main: p, count: 1 });
      else {
        cur.count++;
        if (order[p.kind] < order[cur.main.kind] || (p.kind === cur.main.kind && p.date > cur.main.date)) cur.main = p;
      }
    }
    const rows = Array.from(by.values()).sort((a, b) => b.count - a.count || b.main.date - a.main.date);
    const shown = state.recordsAll ? rows : rows.slice(0, 5);
    return '<section class="ins-sec"><div class="ins-sec-head"><h2>新纪录</h2><span class="profile-note">' + prs.length + ' 项 · ' + rows.length + ' 个动作</span></div>' +
      shown.map(({ main, count }) => '<button type="button" class="ins-pr" data-act="insExercise" data-key="' + esc(main.key) + '">' +
        '<span class="ins-pr-badge">PR</span><span class="ins-pr-main"><b>' + esc(nameOf(main.key, main.name)) + '</b><span>' +
        esc(main.label || '') + (count > 1 ? ' · 共 ' + count + ' 项' : '') + ' · ' + shortDay(main.date) + '</span></span>' +
        '<span class="tabular ins-pr-val">' + prValue(main) + '</span></button>').join('') +
      (rows.length > 5 ? '<button type="button" class="btn btn-ghost btn-sm" data-act="insRecordsAll">' + (state.recordsAll ? '收起' : '查看全部 ' + rows.length + ' 个动作') + '</button>' : '') +
      '</section>';
  }

  function topExercisesCard(c, page) {
    return '<section class="ins-sec"><div class="ins-sec-head"><h2>最常练的动作</h2></div>' +
      c.topExercises.map((ex, i) => exerciseRow(ex.key, ex.name, ex.sets + ' 组 · ' + volume(ex.volume), i === 0 ? '<span class="ins-top-badge">最多</span>' : '')).join('') + '</section>';
  }

  function playButton(page, c) {
    return c.workouts ? '<div class="ins-play-row"><button type="button" class="btn btn-accent-soft btn-sm" data-act="insStory" data-kind="' + page.kind + '" data-year="' + page.year +
      '" data-month="' + (page.month || '') + '" data-half="' + (page.half || '') + '">▶ 播放回顾</button>' +
      '<button type="button" class="btn btn-sm" data-act="insReviewPoster">生成分享图</button></div>' : '';
  }

  function stripStat(label, value) { return '<div><b class="tabular">' + value + '</b><span>' + label + '</span></div>'; }

  function renderReport(page) {
    const list = history();
    const win = { kind: page.kind, year: page.year, month: page.month, half: page.half || 1 };
    const now = Date.now();
    const r = S.report(list, win, undefined, now);
    const c = r.current, base = r.partial ? r.sameSpan : r.previous;
    const label = page.kind === 'month' ? '训练月报' : page.kind === 'half' ? '年中总结' : '年度总结';
    const inPeriod = list.filter(w => when(w) >= r.start && when(w) < r.end);
    const head = headline(r, c, base, page);
    const upTo = r.partial ? '截至 ' + shortDay(now) : '';
    let html = header(reportTitle(win) + ' ' + label) + '<div class="scroll-pane"><div class="page-pad ins-page ins-report">';

    if (page.kind === 'month') {
      const dv = base ? c.volume - base.volume : 0;
      html += '<section class="ins-mast"><div class="ins-mast-kicker"><span>' + reportTitle(win) + ' · 月报</span>' +
        (upTo ? '<span class="ins-live">' + upTo + '</span>' : '') + '</div>' +
        '<div class="ins-mast-main"><div class="ins-mast-head"><h1>' + head.lines.map(esc).join('<br>') + '</h1><p>本月' + esc(head.say) + '</p></div>' +
        '<div class="ins-mast-num"><b class="tabular">' + volumeBig(c.volume) + '</b><span>本月训练容量</span>' +
        (base && base.workouts ? '<strong class="tabular">较' + (r.partial ? '上月同期 ' : prevName(page) + ' ') + signed(dv, volume) + '</strong>' : '') + '</div></div>' +
        (r.firstTimeInPeriod ? '<p class="ins-highlight">这是你开始训练的第一个月。</p>' : '') +
        '<div class="ins-strip">' + stripStat('训练次数', c.workouts) + stripStat('训练天数', c.days) + stripStat('完成正式组', c.sets) + '</div>' + playButton(page, c) + '</section>';
      if (!c.workouts) return html + '<p class="profile-note">本月还没有训练记录。</p></div></div>';
      html += structureCard(c, base, page, head) + liftsCard(r.progress, page);
      html += '<div class="ins-two">' + calendarCard(inPeriod, page, r, now) + rhythmCard(r, c, base, page) + '</div>';
      html += seriesCard(S.reportSeries(list, win), page) + reportRecordsCard(r.prs) + topExercisesCard(c, page);
    } else {
      const avgMin = c.workouts ? minutes(c.duration / c.workouts) : 0;
      html += '<section class="ins-mast"><div class="ins-rhero-main"><div><div class="ins-rhero-big tabular">' + page.year + '</div>' +
        '<div class="ins-rhero-sub"><i></i>' + (page.kind === 'half' ? (page.half === 2 ? '下半年' : '上半年') + ' · ' : '') + label + (upTo ? ' · ' + upTo : '') + '</div></div>' +
        '<div class="ins-rhero-days"><span>打卡</span><b class="tabular">' + c.days + '</b><span>天</span></div></div>' +
        (r.firstTimeInPeriod ? '<p class="ins-highlight">这是你开始训练的第一年。</p>' : '') + playButton(page, c) + '</section>';
      if (!c.workouts) return html + '<p class="profile-note">这段时间还没有训练记录。</p></div></div>';
      html += '<section class="ins-sec"><div class="ins-sec-head"><h2>总览</h2>' + (base && base.workouts ? '<span class="profile-note">与' + prevName(page) + (r.partial ? '同期' : '') + '相比</span>' : '') + '</div>' +
        '<div class="ins-big2"><div><span>总训练容量</span><b class="tabular">' + volumeBig(c.volume) + '</b>' + delta(r.change.volume, '', '%') +
        '<small>' + volumeCompare(c.volume) + '</small></div>' +
        '<div><span>累计训练时长</span><b class="tabular">' + hoursBig(c.duration) + '</b>' + delta(r.change.duration, '', '%') +
        '<small>' + (avgMin ? '平均每次 ' + avgMin + ' 分钟' : '') + '</small></div></div>' +
        '<div class="ins-strip">' + stripStat('训练次数', c.workouts) + stripStat('训练天数', c.days) + stripStat('完成正式组', c.sets) + '</div></section>';
      html += personaCard(r, c) + seriesCard(S.reportSeries(list, win), page) + calendarCard(inPeriod, page, r, now) +
        structureCard(c, base, page, head) + liftsCard(r.progress, page) + reportRecordsCard(r.prs) + topExercisesCard(c, page);
    }

    const facts = [];
    if (r.heaviest) facts.push(['最大重量', kgText(r.heaviest.weight) + ' kg', nameOf(r.heaviest.key, r.heaviest.name) + ' × ' + r.heaviest.reps]);
    if (r.longest) facts.push(['最长一次', duration(r.longest.duration), shortDay(r.longest.date)]);
    if (r.favouriteWeekday) facts.push(['最常训练', r.favouriteWeekday, '']);
    if (r.longestStreakWeeks > 1) facts.push(['最长连续', r.longestStreakWeeks + ' 周', '每周都有训练']);
    if (r.earliest) facts.push(['最早开练', hm(r.earliest.minutes), shortDay(r.earliest.date)]);
    if (r.latest) facts.push(['最晚开练', hm(r.latest.minutes), shortDay(r.latest.date)]);
    html += '<section class="ins-sec"><div class="ins-sec-head"><h2>亮点</h2></div><div class="ins-facts">' +
      facts.map(([k, v, sub]) => '<div class="ins-fact"><span>' + k + '</span><b class="tabular">' + esc(v) + '</b>' + (sub ? '<small>' + esc(sub) + '</small>' : '') + '</div>').join('') +
      '</div></section>';
    return html + '</div></div>';
  }

  // ---------------------------------------------------------------- story: the review as full-screen pages

  /** A number that counts up when its page comes into view. */
  function cnt(value, dec) {
    const v = Number(value) || 0;
    return '<span class="st-num tabular" data-count="' + v + '" data-dec="' + (dec || 0) + '">' + (dec ? v.toFixed(dec) : num(v)) + '</span>';
  }
  function ani(html, delay, cls) { return '<div class="st-a' + (cls ? ' ' + cls : '') + '" style="--d:' + (delay || 0) + 'ms">' + html + '</div>'; }
  function slide(kind, html) { return '<section class="st-slide st-' + kind + '"><div class="st-glow"></div><div class="st-body">' + html + '</div></section>'; }

  /** A 24-hour dial with the time slots drawn as arcs, the busiest one in the accent color. */
  function dial(slots) {
    const ranges = [[5, 9], [9, 12], [12, 14], [14, 18], [18, 22], [22, 29]];
    const max = Math.max(1, ...slots), top = slots.indexOf(max);
    const pt = h => { const t = (h / 24) * Math.PI * 2 - Math.PI / 2; return [100 + 76 * Math.cos(t), 100 + 76 * Math.sin(t)]; };
    const arcs = ranges.map(([from, to], i) => {
      if (!slots[i]) return '';
      const [x1, y1] = pt(from + 0.15), [x2, y2] = pt(to - 0.15);
      return '<path class="st-arc' + (i === top ? ' top' : '') + '" pathLength="1" style="--d:' + (300 + i * 140) + 'ms;opacity:' + (0.35 + 0.65 * slots[i] / max).toFixed(2) + '" d="M' +
        x1.toFixed(1) + ' ' + y1.toFixed(1) + ' A76 76 0 ' + (to - from > 12 ? 1 : 0) + ' 1 ' + x2.toFixed(1) + ' ' + y2.toFixed(1) + '"/>';
    }).join('');
    const ticks = [0, 6, 12, 18].map(h => { const t = (h / 24) * Math.PI * 2 - Math.PI / 2;
      return '<text x="' + (100 + 50 * Math.cos(t)).toFixed(1) + '" y="' + (104 + 50 * Math.sin(t)).toFixed(1) + '">' + h + '</text>'; }).join('');
    return '<svg class="st-dial" viewBox="0 0 200 200" aria-hidden="true"><circle cx="100" cy="100" r="76" class="st-dial-ring"/>' + arcs + ticks + '</svg>';
  }

  function renderStory(page) {
    const list = history();
    const win = { kind: page.kind, year: page.year, month: page.month, half: page.half || 1 };
    const now = Date.now();
    const r = S.report(list, win, undefined, now);
    const c = r.current, base = r.partial ? r.sameSpan : r.previous;
    const inPeriod = list.filter(w => when(w) >= r.start && when(w) < r.end).sort((x, y) => when(x) - when(y));
    const month = page.kind === 'month';
    const span = month ? '这个月' : '这一年';
    const slides = [];

    slides.push(slide('cover', ani('<div class="st-kicker">来硬的 · ' + (month ? '月度回顾' : '年度回顾') + '</div>', 100) +
      ani('<div class="st-cover-big tabular">' + (month ? page.month + '<small>月</small>' : page.year) + '</div>', 250) +
      ani('<p class="st-lead">' + (month ? page.year + ' 年 ' + page.month + ' 月' : page.year + ' 年') + '，你在训练里留下了这些。</p>', 500) +
      (r.partial ? ani('<p class="st-note">' + (month ? '本月' : '今年') + '还没结束，数据截至 ' + shortDay(now) + '</p>', 650) : '') +
      ani('<div class="st-hint">上滑开始<i></i></div>', 900)));

    if (inPeriod.length) {
      const first = inPeriod[0], d = new Date(when(first));
      slides.push(slide('first', ani('<div class="st-kicker">第一练</div>', 0) +
        ani('<div class="st-date tabular">' + (d.getMonth() + 1) + '月' + d.getDate() + '日<small>' + WEEKDAY[d.getDay()] + ' ' + hm(d.getHours() * 60 + d.getMinutes()) + '</small></div>', 150) +
        ani('<p class="st-lead">' + span + '的第一次训练，是「' + esc(first.name || '训练') + '」。</p>', 400) +
        (r.firstTimeInPeriod ? ani('<p class="st-tag">也是你在来硬的里的第一次训练</p>', 650) : '')));
    }

    slides.push(slide('count', ani('<div class="st-kicker">' + span + '你一共训练了</div>', 0) +
      ani('<div class="st-big">' + cnt(c.workouts) + '<em>次</em></div>', 150) +
      ani('<p class="st-lead">分布在 <b>' + c.days + '</b> 个不同的日子里' + (base && base.workouts ? '，' + (c.workouts >= base.workouts ? '比' + (month ? '上个月' : '去年') + '多 ' + (c.workouts - base.workouts) + ' 次' : '比' + (month ? '上个月' : '去年') + '少 ' + (base.workouts - c.workouts) + ' 次') : '') + '。</p>', 450) +
      ani(storyDays(inPeriod, page, r, now), 650, 'st-days-wrap')));

    const t = c.volume / 1000;
    slides.push(slide('volume', ani('<div class="st-kicker">举起的总重量</div>', 0) +
      ani('<div class="st-big">' + (c.volume >= 1000 ? cnt(t, t >= 100 ? 0 : 1) + '<em>吨</em>' : cnt(c.volume) + '<em>kg</em>') + '</div>', 150) +
      ani('<p class="st-lead">' + (volumeCompare(c.volume) || '每一组都算数。') + (volumeCompare(c.volume) ? '。' : '') + '</p>', 450) +
      ani('<div class="st-stack">' + Array.from({ length: 12 }, (_, i) => '<i style="--i:' + i + '"></i>').join('') + '</div>', 600) +
      (base && base.volume ? ani('<p class="st-note">与' + (month ? '上月' : '去年') + (r.partial ? '同期' : '') + '相比 ' + signed(c.volume - base.volume, volume) + '</p>', 800) : '')));

    const avg = c.workouts ? minutes(c.duration / c.workouts) : 0;
    slides.push(slide('time', ani('<div class="st-kicker">在训练上花的时间</div>', 0) +
      ani('<div class="st-big">' + cnt(c.duration / 3600000, 1) + '<em>小时</em></div>', 150) +
      ani('<p class="st-lead">平均每次 <b>' + avg + '</b> 分钟' + (r.longest ? '，最长的一次练了 <b>' + duration(r.longest.duration) + '</b>（' + shortDay(r.longest.date) + '）' : '') + '。</p>', 450) +
      ani(dial(r.slots), 600) +
      ani('<p class="st-tag">' + SLOTS[r.slots.indexOf(Math.max(...r.slots))][2] + ' · 最常在' + SLOTS[r.slots.indexOf(Math.max(...r.slots))][0] + '训练</p>', 1300)));

    if (!month) {
      const series = S.reportSeries(list, win), max = Math.max(1, ...series.map(m => m.workouts));
      const peak = series.reduce((x, m) => m.workouts > x.workouts ? m : x, series[0]);
      slides.push(slide('rhythm', ani('<div class="st-kicker">每个月的训练次数</div>', 0) +
        ani('<div class="st-bars">' + series.map((m, i) => '<div class="st-bar' + (m === peak ? ' top' : '') + '"><span class="tabular">' + (m.workouts || '') + '</span>' +
          '<i style="--h:' + (m.workouts / max * 100).toFixed(1) + '%;--d:' + (200 + i * 70) + 'ms"></i><small>' + m.month + '</small></div>').join('') + '</div>', 100) +
        ani('<p class="st-lead"><b>' + peak.month + ' 月</b>练得最勤，一共 ' + peak.workouts + ' 次。</p>', 1100)));
    }

    if (r.streakDays && (r.streakDays.days > 1 || r.longestStreakWeeks > 1)) {
      slides.push(slide('streak', ani('<div class="st-kicker">最长的连续</div>', 0) +
        (r.streakDays.days > 1 ? ani('<div class="st-big">' + cnt(r.streakDays.days) + '<em>天</em></div>', 150) +
          ani('<p class="st-lead">' + monthDay(r.streakDays.from) + '到' + monthDay(r.streakDays.to) + '，每天都在训练。</p>', 400) : '') +
        (r.longestStreakWeeks > 1 ? ani('<div class="st-chain">' + Array.from({ length: Math.min(r.longestStreakWeeks, 12) }, (_, i) => '<i style="--i:' + i + '"></i>').join('') + '</div>', 600) +
          ani('<p class="st-lead">连续 <b>' + r.longestStreakWeeks + ' 周</b>，每周都没有落下。</p>', 800) : '')));
    }

    const parts = Object.keys(c.parts || {}).sort((x, y) => c.parts[y] - c.parts[x]);
    if (parts.length) {
      const pmax = c.parts[parts[0]], share = shares(c.parts);
      slides.push(slide('parts', ani('<div class="st-kicker">练得最多的部位</div>', 0) +
        ani('<div class="st-word">' + esc(parts[0]) + '</div>', 150) +
        ani('<p class="st-lead">' + c.parts[parts[0]] + ' 组正式组，占全部的 ' + Math.round(share[parts[0]]) + '%。</p>', 400) +
        ani('<div class="st-hbars">' + parts.slice(0, 6).map((k, i) => '<div class="st-hbar"><span>' + esc(k) + '</span><i style="--w:' + (c.parts[k] / pmax * 100).toFixed(1) +
          '%;--d:' + (650 + i * 90) + 'ms"></i><b class="tabular">' + c.parts[k] + '</b></div>').join('') + '</div>', 550)));
    }

    const fav = c.topExercises[0];
    if (fav) {
      slides.push(slide('fav', ani('<div class="st-kicker">' + span + '最常练的动作</div>', 0) +
        ani('<div class="st-gif">' + ctx.gifHtml(fav.key, 'gif-lg') + '</div>', 150) +
        ani('<div class="st-word small">' + esc(nameOf(fav.key, fav.name)) + '</div>', 350) +
        ani('<p class="st-lead">' + fav.sets + ' 组，容量 ' + volume(fav.volume) + '。</p>', 550) +
        (c.topExercises.length > 1 ? ani('<div class="st-list">' + c.topExercises.slice(1, 4).map((ex, i) => '<div style="--d:' + (750 + i * 120) + 'ms"><b>' + (i + 2) + '</b><span>' +
          esc(nameOf(ex.key, ex.name)) + '</span><small class="tabular">' + ex.sets + ' 组</small></div>').join('') + '</div>', 700) : '')));
    }

    const lifts = (r.progress || []).filter(x => x.best && x.best.weight > 0);
    if (r.prs.length || lifts.length) {
      const up = lifts.filter(x => x.before && x.best.weight > x.before);
      slides.push(slide('prs', ani('<div class="st-kicker">变强的证据</div>', 0) +
        (r.prs.length ? ani('<div class="st-big">' + cnt(r.prs.length) + '<em>项新纪录</em></div>', 150) : '') +
        ani('<div class="st-lifts">' + lifts.slice(0, 4).map((x, i) => '<div style="--d:' + (450 + i * 140) + 'ms"><span>' + esc(nameOf(x.key, x.name)) + '</span><b class="tabular">' +
          kgText(x.best.weight) + '<small>kg × ' + x.best.reps + '</small></b>' +
          (x.before ? (x.best.weight > x.before ? '<em class="up">+' + kgText(x.best.weight - x.before) + ' kg</em>' : '<em>之前 ' + kgText(x.before) + ' kg</em>') : '<em class="up">首次记录</em>') + '</div>').join('') + '</div>', 300) +
        (up.length ? ani('<p class="st-lead">' + up.length + ' 个主项的最好成绩被刷新了。</p>', 1100) : '')));
    }

    // Closing card: everything on one page.
    slides.push(slide('end', ani('<div class="st-kicker">' + reportTitle(win) + ' · ' + (month ? '月度回顾' : '年度回顾') + '</div>', 0) +
      ani('<div class="st-card"><div class="st-card-top"><span class="tabular">' + (month ? page.month + '月' : page.year) + '</span>' + iconSvg(34) + '</div>' +
        '<div class="st-card-grid">' + [['训练', c.workouts + ' 次'], ['天数', c.days + ' 天'], ['容量', volume(c.volume)], ['时长', hours(c.duration)],
          ['新纪录', r.prs.length + ' 项'], ['最常练', parts[0] || '—']].map(([k, v]) => '<div><span>' + k + '</span><b class="tabular">' + esc(v) + '</b></div>').join('') + '</div>' +
        (fav ? '<div class="st-card-foot">最常练的动作 · ' + esc(nameOf(fav.key, fav.name)) + '</div>' : '') + '</div>', 150, 'st-pop') +
      ani('<p class="st-lead">' + (month ? '下个月' : '新的一年') + '，继续加油。</p>', 500) +
      ani('<button type="button" class="btn btn-primary st-share" data-act="insReviewPoster">生成分享图 · 保存或分享</button>' +
        '<div class="st-actions"><button type="button" class="btn" data-act="insStoryDetail">查看完整报告</button>' +
        '<button type="button" class="btn btn-ghost" data-act="insBack">完成</button></div>', 650)));

    return '<div class="st" role="dialog" aria-label="' + esc(reportTitle(win)) + '回顾"><div class="st-progress">' +
      slides.map(() => '<i></i>').join('') + '</div><button type="button" class="st-close" data-act="insBack" aria-label="关闭">✕</button>' +
      '<div class="st-scroller">' + slides.join('') + '</div></div>';
  }

  /** Training days that light up one by one: a month calendar, or a year of small squares. */
  function storyDays(list, page, r, now) {
    const on = new Set(list.map(w => { const d = new Date(when(w)); return d.getFullYear() * 10000 + (d.getMonth() + 1) * 100 + d.getDate(); }));
    const start = new Date(r.start), end = new Date(r.end);
    const cursor = new Date(start.getFullYear(), start.getMonth(), start.getDate());
    let cells = '', i = 0;
    const lead = page.kind === 'month' ? (start.getDay() + 6) % 7 : 0;
    for (let k = 0; k < lead; k++) cells += '<span class="out"></span>';
    const step = page.kind === 'month' ? 30 : 4;
    while (cursor < end) {
      const k = cursor.getFullYear() * 10000 + (cursor.getMonth() + 1) * 100 + cursor.getDate();
      cells += '<span class="' + (on.has(k) ? 'on' : '') + (cursor.getTime() > now ? ' future' : '') + '" style="--d:' + (700 + i * step) + 'ms">' + (page.kind === 'month' ? cursor.getDate() : '') + '</span>';
      cursor.setDate(cursor.getDate() + 1); i++;
    }
    return '<div class="st-days ' + (page.kind === 'month' ? 'month' : 'year') + '">' + cells + '</div>';
  }

  /** Reveal pages as they scroll into view: progress bar, staggered entrances and counting numbers. */
  function mountStory(el) {
    const root = el.querySelector('.st');
    if (!root || root.dataset.mounted) return;
    root.dataset.mounted = '1';
    const scroller = root.querySelector('.st-scroller');
    const slides = Array.from(root.querySelectorAll('.st-slide'));
    const bars = Array.from(root.querySelectorAll('.st-progress i'));
    const still = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const count = node => {
      const to = Number(node.dataset.count), dec = Number(node.dataset.dec) || 0;
      const fmt = v => dec ? v.toFixed(dec) : num(v);
      if (still || !to) { node.textContent = fmt(to); return; }
      const t0 = performance.now(), ms = 1100;
      const tick = t => {
        const p = Math.min(1, (t - t0) / ms), e = 1 - Math.pow(1 - p, 3);
        node.textContent = fmt(to * e);
        if (p < 1) requestAnimationFrame(tick);
      };
      node.textContent = fmt(0);
      requestAnimationFrame(tick);
    };
    const show = i => {
      bars.forEach((b, j) => b.classList.toggle('on', j <= i));
      const s = slides[i];
      if (!s || s.classList.contains('in')) return;
      s.classList.add('in');
      s.querySelectorAll('.st-num').forEach(n => setTimeout(() => count(n), 150));
    };
    const io = new IntersectionObserver(entries => {
      for (const e of entries) if (e.isIntersecting) show(slides.indexOf(e.target));
    }, { root: scroller, threshold: 0.55 });
    slides.forEach(s => io.observe(s));
    show(0);
  }

  // ---------------------------------------------------------------- report entry points

  function dismissedReports() {
    try { return JSON.parse(localStorage.getItem('gangji-report-dismissed') || '[]'); } catch (ignored) { return []; }
  }

  function reportId(r) { return r.kind + ':' + r.year + (r.month ? '-' + r.month : ''); }

  function reportButton(r, tag, title, extra) {
    return '<button type="button" class="card ins-report-card" data-act="insReport" data-kind="' + r.kind + '" data-year="' + r.year +
      '" data-month="' + (r.month || '') + '" data-half=""><span class="ins-report-tag">' + tag + '</span><b>' + esc(title) + '</b>' +
      (extra || '') + '<span class="ins-go">查看 ›</span></button>';
  }

  let homeMemo = { key: '', html: '' };

  /** Last month's (and in January last year's) review at the top of the home page during the first week. */
  function homeReports() {
    const list = history(), now = Date.now();
    const dismissed = dismissedReports();
    const due = S.homeReports(list, now).filter(r => !dismissed.includes(reportId(r)));
    if (!due.length) return '';
    const key = due.map(reportId).join() + '|' + list.length + '|' + (list.length ? when(list[list.length - 1]) : 0);
    if (homeMemo.key === key) return homeMemo.html;
    const html = due.map(r => {
      const rep = S.report(list, { kind: r.kind, year: r.year, month: r.month, half: 1 }, undefined, now), c = rep.current;
      const sub = [c.days + ' 天', hours(c.duration)].concat(rep.prs.length ? ['新纪录 ' + rep.prs.length + ' 项'] : []).join(' · ');
      return '<div class="ins-home-report"><button type="button" class="ins-hr" data-act="insStory" data-kind="' + r.kind + '" data-year="' + r.year +
        '" data-month="' + (r.month || '') + '" data-half=""><span class="ins-hr-big">' + (r.kind === 'year' ? r.year : r.month + '月') + '</span>' +
        '<span class="ins-hr-main"><span class="ins-hr-kicker">' + (r.kind === 'year' ? '年度总结已生成' : '月报已生成') + '</span>' +
        '<b class="tabular">' + c.workouts + ' 次训练 · ' + volume(c.volume) + '</b><span class="tabular">' + sub + '</span></span>' +
        '<span class="ins-hr-go">查看</span></button>' +
        '<button type="button" class="ins-home-close" data-act="insReportDismiss" data-id="' + reportId(r) + '" aria-label="不再显示">✕</button></div>';
    }).join('');
    homeMemo = { key, html };
    return html;
  }

  /** Every month and year with training, for the history tab. The running ones read up to today. */
  function historyReports() {
    const { months, years } = S.reportList(history(), Date.now());
    if (!years.length) return '';
    const shownYears = state.reportsAll ? years : years.slice(0, 2);
    const max = Math.max(1, ...months.map(m => m.workouts));
    const body = shownYears.map(y => {
      const byMonth = new Map(months.filter(m => m.year === y.year).map(m => [m.month, m]));
      const last = y.current ? new Date().getMonth() + 1 : 12;
      const chips = [];
      for (let m = last; m >= 1; m--) {
        const e = byMonth.get(m);
        if (!e) { chips.push('<span class="ins-mchip empty"><b>' + m + '月</b><span>—</span></span>'); continue; }
        chips.push('<button type="button" class="ins-mchip' + (e.current ? ' current' : '') + '" data-act="insReport" data-kind="month" data-year="' + e.year +
          '" data-month="' + e.month + '" data-half=""><b>' + m + '月</b><span class="tabular">' + (e.current ? '进行中' : e.workouts + ' 次') + '</span>' +
          '<i style="width:' + Math.max(8, e.workouts / max * 100).toFixed(0) + '%"></i></button>');
      }
      return '<div class="ins-report-year"><button type="button" class="ins-yrow' + (y.current ? ' current' : '') + '" data-act="insReport" data-kind="year" data-year="' + y.year +
        '" data-month="" data-half=""><span class="ins-yrow-big tabular">' + y.year + '</span><span class="ins-yrow-main"><b>年度总结</b><span class="tabular">' +
        y.workouts + ' 次训练 · ' + byMonth.size + ' 个月' + (y.current ? ' · 截至今天' : '') + '</span></span><span class="ins-go">›</span></button>' +
        '<div class="ins-mgrid">' + chips.join('') + '</div></div>';
    }).join('');
    return '<div class="section-bar"><span>月报与年报</span><span class="tabular">' + months.length + ' 个月</span></div>' +
      '<section class="card ins-report-list">' + body +
      (years.length > 2 ? '<button type="button" class="btn btn-ghost btn-sm" data-act="insReportsAll">' +
        (state.reportsAll ? '收起' : '显示更早的 ' + (years.length - 2) + ' 年') + '</button>' : '') + '</section>';
  }

  // ---------------------------------------------------------------- share image

  function colors() {
    const t = BODY.token;
    return {
      bg: t('--bg'), surface: t('--surface'), surface2: t('--surface-2'), deep: t('--surface-deep'), border: t('--border'),
      ink: t('--ink'), strong: t('--ink-strong'), muted: t('--muted'), dim: t('--dim'),
      accent: t('--accent'), accentInk: t('--accent-ink'),
    };
  }

  // Same silhouette as the app launcher and the watch. Keep the face cutouts transparent.
  const ICON = {
    bg: '#C8FF2E', fg: '#0B090A',
    face: 'M64 41 C53 58 59 69 73 74 Q128 38 183 74 C197 69 203 58 192 41 Q189 36 195 38 C220 49 232 80 212 100 C222 112 227 130 227 147 C227 194 183 228 128 228 C73 228 29 194 29 147 C29 130 34 112 44 100 C24 80 36 49 61 38 Q67 36 64 41 Z ' +
      'M67 106 Q67 101 72 103 L111 122 Q118 126 111 128 C80 133 71 128 67 106 Z ' +
      'M141 125 C148 115 173 103 181 101 Q190 99 189 112 Q189 119 182 119 Q159 121 144 130 Q136 133 141 125 Z ' +
      'M54 142 Q56 137 61 139 Q66 140 64 146 L55 170 Q53 175 48 173 Q43 171 45 166 Z ' +
      'M202 142 Q200 137 195 139 Q190 140 192 146 L201 170 Q203 175 208 173 Q213 171 211 166 Z ' +
      'M69 140 Q71 134 77 136 L80 137 Q86 139 84 145 L80 156 Q128 184 176 156 L172 145 Q170 139 176 137 L179 136 Q185 134 187 140 L199 173 Q201 179 195 181 L192 182 Q186 184 184 178 L181 169 Q128 198 75 169 L72 178 Q70 184 64 182 L61 181 Q55 179 57 173 Z'
  };

  function iconSvg(size) {
    return '<svg width="' + size + '" height="' + size + '" viewBox="0 0 256 256" aria-hidden="true">' +
      '<rect width="256" height="256" rx="68" fill="' + ICON.bg + '"/>' +
      '<path fill="' + ICON.fg + '" fill-rule="evenodd" d="' + ICON.face + '"/></svg>';
  }

  function drawIcon(g, x, y, size) {
    g.save();
    g.translate(x, y);
    g.scale(size / 256, size / 256);
    roundRect(g, 0, 0, 256, 256, 68);
    g.fillStyle = ICON.bg;
    g.fill();
    g.fillStyle = ICON.fg;
    g.fill(new Path2D(ICON.face), 'evenodd');
    g.restore();
  }

  function roundRect(g, x, y, w, h, r) {
    g.beginPath();
    g.moveTo(x + r, y);
    g.arcTo(x + w, y, x + w, y + h, r);
    g.arcTo(x + w, y + h, x, y + h, r);
    g.arcTo(x, y + h, x, y, r);
    g.arcTo(x, y, x + w, y, r);
    g.closePath();
  }

  function fit(g, text, max) {
    if (g.measureText(text).width <= max) return text;
    let s = text;
    while (s.length > 1 && g.measureText(s + '…').width > max) s = s.slice(0, -1);
    return s + '…';
  }

  const SET_TAG = { warmup: '热身', drop: '递减', failure: '力竭' };

  function setText(set, log) {
    return setBrief(set, log || set.log);
  }

  /**
   * Draws the summary poster at 1080 px wide in the current theme and returns a PNG data URL: the
   * headline numbers, then every exercise with each completed set's weight × reps. Laid out twice,
   * once to measure the height and once on a canvas of exactly that height.
   */
  function poster(rec, list) {
    const d = summaryData(rec, list), sum = d.sum, c = colors();
    const groups = S.exerciseSets(rec);
    const font = getComputedStyle(document.body).fontFamily;
    const U = 2, W = 540, P = 28;

    function paint(g) {
      const text = (s, x, y, size, color, weight, align) => {
        g.font = (weight || 400) + ' ' + size + 'px ' + font;
        g.fillStyle = color;
        g.textAlign = align || 'left';
        g.textBaseline = 'alphabetic';
        g.fillText(s, x, y);
      };
      const line = y => { g.beginPath(); g.moveTo(P, y); g.lineTo(W - P, y); g.strokeStyle = c.border; g.lineWidth = 1; g.stroke(); };
      let y = P;
      // brand and date
      drawIcon(g, P, y, 30);
      text('来硬的', P + 40, y + 21, 16, c.strong, 800);
      text(day(rec.startedAt), W - P, y + 12, 12, c.muted, 600, 'right');
      text(clock(rec.startedAt) + ' – ' + clock(rec.endedAt || rec.startedAt), W - P, y + 28, 12, c.muted, 400, 'right');
      y += 66;
      g.font = '800 27px ' + font;
      text(fit(g, rec.name, W - 2 * P), P, y, 27, c.strong, 800);
      y += 24;
      text('本周第 ' + d.weekIndex + ' 练' + (d.streak > 1 ? ' · 连续训练 ' + d.streak + ' 周' : ''), P, y, 13, c.muted, 400);
      y += 20;
      // stat tiles
      const stats = [[duration(sum.duration), '时长'], [volume(sum.volume), '训练容量'], [String(sum.sets), '完成组数'],
        [String(new Set(d.prs.map(p => p.key)).size), '新纪录']];
      const gap = 8, tw = (W - 2 * P - 3 * gap) / 4;
      stats.forEach(([v, l], i) => {
        const x = P + i * (tw + gap);
        roundRect(g, x, y, tw, 62, 14); g.fillStyle = c.surface; g.fill();
        g.strokeStyle = c.border; g.lineWidth = 1; g.stroke();
        g.font = '800 20px ' + font;
        text(fit(g, v, tw - 10), x + tw / 2, y + 30, 20, i === 3 && d.prs.length ? c.accent : c.strong, 800, 'center');
        text(l, x + tw / 2, y + 50, 11, c.muted, 400, 'center');
      });
      y += 84;
      if (d.compare != null) {
        const lead = '比上次「' + rec.name + '」容量 ';
        g.font = '700 14px ' + font;
        const shown = fit(g, lead, W - 2 * P - 160);
        const lw = g.measureText(shown).width;
        text(shown, P, y + 4, 14, c.ink, 700);
        g.font = '900 16px ' + font;
        const pt = pctText(d.compare);
        text(pt, P + lw, y + 4, 16, d.compare >= 0 ? c.accent : c.muted, 900);
        text('上次 ' + volume(d.vs.total.previous), P + lw + g.measureText(pt).width + 8, y + 4, 12, c.muted, 400);
        y += 26;
      }
      for (const m of d.milestones) { text(milestoneText(m), P, y + 4, 14, c.accent, 800); y += 26; }
      // every exercise, every set
      line(y);
      if (!groups.length) { y += 34; text('本次没有完成的组', P, y - 8, 13, c.muted, 400); line(y); }
      for (const ex of groups) {
        y += 30;
        const pr = d.prKeys.has(ex.key);
        const warm = ex.sets.length - ex.working;
        const v = d.vs.byKey[ex.key];
        const pct = v && v.pct != null ? pctText(v.pct) : '';
        g.font = '800 13px ' + font;
        const pw = pct ? g.measureText(pct).width + 6 : 0;
        if (pct) text(pct, W - P, y, 13, v.pct >= 0 ? c.accent : c.muted, 800, 'right');
        const right = ex.working + ' 组' + (warm ? ' + 热身 ' + warm : '') + (v && v.now ? ' · ' + volume(v.now) : '');
        g.font = '400 12px ' + font;
        const rw = g.measureText(right).width + pw;
        text(right, W - P - pw, y, 12, c.muted, 400, 'right');
        g.font = '700 15px ' + font;
        const name = fit(g, nameOf(ex.key, ex.name), W - 2 * P - rw - (pr ? 46 : 14));
        text(name, P, y, 15, c.ink, 700);
        if (pr) {
          const nx = P + g.measureText(name).width + 8;
          roundRect(g, nx, y - 14, 28, 17, 5); g.fillStyle = c.accent; g.fill();
          text('PR', nx + 14, y - 1.5, 10, c.accentInk, 900, 'center');
        }
        y += 12;
        // set chips, in order: "1  100 kg × 5"; warm-ups dimmed, drop / failure tagged
        let cx = P, rowTop = y;
        ex.sets.forEach((set, i) => {
          const tag = SET_TAG[set.type] || '';
          const label = setText(set, ex.log);
          g.font = '700 13px ' + font;
          const lw = g.measureText(label).width;
          g.font = '600 10px ' + font;
          const iw = g.measureText(String(i + 1)).width, tgw = tag ? g.measureText(tag).width + 6 : 0;
          const w = 10 + iw + 7 + lw + (tag ? 6 + tgw : 0) + 10;
          if (cx + w > W - P && cx > P) { cx = P; rowTop += 34; }
          roundRect(g, cx, rowTop, w, 27, 8);
          g.fillStyle = set.type === 'warmup' ? c.bg : c.surface; g.fill();
          g.strokeStyle = c.border; g.lineWidth = 1; g.stroke();
          let tx = cx + 10;
          text(String(i + 1), tx, rowTop + 18, 10, c.dim, 600);
          tx += iw + 7;
          text(label, tx, rowTop + 18.5, 13, set.type === 'warmup' ? c.muted : c.strong, 700);
          tx += lw + 6;
          if (tag) {
            roundRect(g, tx, rowTop + 6, tgw, 15, 4); g.fillStyle = c.surface2; g.fill();
            text(tag, tx + 3, rowTop + 17, 10, c.muted, 600);
          }
          cx += w + 6;
        });
        y = rowTop + 27 + 14;
        line(y);
      }
      y += 30;
      text((d.vs && Object.values(d.vs.byKey).some(v => v.pct != null) ? '动作后的百分比：比上次做这个动作的容量' : '') +
        (sum.warmups ? (d.vs && Object.values(d.vs.byKey).some(v => v.pct != null) ? ' · ' : '') + '容量含热身 ' + sum.warmups + ' 组' : ''), P, y, 11, c.muted, 400);
      text('来硬的 · 力量训练记录', W - P, y, 11, c.dim, 400, 'right');
      return y + P;
    }

    const probe = document.createElement('canvas');
    probe.width = W; probe.height = 1;
    const height = paint(probe.getContext('2d'));
    const canvas = document.createElement('canvas');
    canvas.width = W * U;
    canvas.height = Math.ceil(height * U);
    const g = canvas.getContext('2d');
    g.scale(U, U);
    g.fillStyle = c.bg;
    g.fillRect(0, 0, W, height);
    paint(g);
    return canvas.toDataURL('image/png');
  }

  /**
   * The review's closing card as a 1080 × 1920 PNG (9:16, for chats and stories) in the current theme:
   * the period, a one-line headline, six numbers, the training days, the monthly rhythm (years) and the
   * most-trained exercises.
   */
  function reviewPoster(page) {
    const list = history();
    const win = { kind: page.kind, year: page.year, month: page.month, half: page.half || 1 };
    const now = Date.now();
    const r = S.report(list, win, undefined, now);
    const cur = r.current, base = r.partial ? r.sameSpan : r.previous;
    const head = headline(r, cur, base, page);
    const month = page.kind === 'month';
    const days = new Set(list.filter(w => when(w) >= r.start && when(w) < r.end).map(w => {
      const d = new Date(when(w)); return d.getFullYear() * 10000 + (d.getMonth() + 1) * 100 + d.getDate();
    }));
    const c = colors(), font = getComputedStyle(document.body).fontFamily;
    const U = 2, W = 540, H = 960, P = 28;
    const canvas = document.createElement('canvas');
    canvas.width = W * U; canvas.height = H * U;
    const g = canvas.getContext('2d');
    g.scale(U, U);
    const text = (str, x, y, size, color, weight, align) => {
      g.font = (weight || 400) + ' ' + size + 'px ' + font;
      g.fillStyle = color; g.textAlign = align || 'left'; g.textBaseline = 'alphabetic';
      g.fillText(str, x, y);
    };
    const glow = (x, y, rad, alpha) => {
      const gr = g.createRadialGradient(x, y, 0, x, y, rad);
      gr.addColorStop(0, c.accent); gr.addColorStop(1, 'rgba(0,0,0,0)');
      g.save(); g.globalAlpha = alpha; g.fillStyle = gr; g.fillRect(0, 0, W, H); g.restore();
    };
    g.fillStyle = c.bg; g.fillRect(0, 0, W, H);
    glow(W * 0.85, 120, 360, 0.16);
    glow(0, H * 0.78, 300, 0.07);

    // header
    drawIcon(g, P, P, 30);
    text('来硬的', P + 40, P + 21, 16, c.strong, 800);
    text(month ? '月度回顾' : page.kind === 'half' ? '半年回顾' : '年度回顾', W - P, P + 20, 13, c.accent, 800, 'right');

    // the period, big
    let y = 210;
    if (month) {
      g.font = '900 150px ' + font;
      const nw = g.measureText(String(page.month)).width;
      text(String(page.month), P - 6, y, 150, c.accent, 900);
      text('月', P + nw, y, 48, c.strong, 900);
    } else text(String(page.year), P - 6, y, 150, c.accent, 900);
    y += 36;
    text(reportTitle(win) + ' · 训练回顾' + (r.partial ? ' · 截至 ' + shortDay(now) : ''), P, y, 15, c.muted, 600);
    y += 42;
    g.font = '900 26px ' + font;
    text(fit(g, head.lines.join('，'), W - 2 * P), P, y, 26, c.strong, 900);

    // six numbers
    y += 24;
    const st = r.streakDays && r.streakDays.days > 1 ? [r.streakDays.days + ' 天', '最长连续'] : [r.longestStreakWeeks + ' 周', '最长连续'];
    const tiles = [[cur.workouts + ' 次', '训练'], [cur.days + ' 天', '打卡'], [volume(cur.volume), '训练容量'],
      [hours(cur.duration), '训练时长'], [r.prs.length + ' 项', '新纪录'], st];
    const gap = 8, tw = (W - 2 * P - 2 * gap) / 3, th = 74;
    tiles.forEach(([v, l], i) => {
      const x = P + (i % 3) * (tw + gap), ty = y + Math.floor(i / 3) * (th + gap);
      roundRect(g, x, ty, tw, th, 16); g.fillStyle = c.surface; g.fill(); g.strokeStyle = c.border; g.lineWidth = 1; g.stroke();
      text(l, x + 14, ty + 26, 12, c.muted, 600);
      g.font = '900 24px ' + font;
      text(fit(g, v, tw - 24), x + 14, ty + 58, 24, i === 4 && r.prs.length ? c.accent : c.strong, 900);
    });
    y += 2 * th + gap + 40;

    // training days
    text(month ? '训练日历' : '全年打卡', P, y, 14, c.strong, 800);
    text(days.size + ' 天', W - P, y, 12, c.muted, 600, 'right');
    y += 14;
    const todayKey = (d => d.getFullYear() * 10000 + (d.getMonth() + 1) * 100 + d.getDate())(new Date(now));
    if (month) {
      const lead = (new Date(page.year, page.month - 1, 1).getDay() + 6) % 7, count = new Date(page.year, page.month, 0).getDate();
      const cw = (W - 2 * P - 6 * 6) / 7, ch = 26;
      for (let d = 1; d <= count; d++) {
        const i = lead + d - 1, x = P + (i % 7) * (cw + 6), cy = y + Math.floor(i / 7) * (ch + 6);
        const k = page.year * 10000 + page.month * 100 + d, on = days.has(k);
        roundRect(g, x, cy, cw, ch, 7); g.fillStyle = on ? c.accent : c.surface; g.fill();
        g.save(); if (k > todayKey) g.globalAlpha = 0.35;
        text(String(d), x + cw / 2, cy + 17.5, 11, on ? c.accentInk : c.dim, on ? 900 : 600, 'center');
        g.restore();
      }
      y += Math.ceil((lead + count) / 7) * (ch + 6) + 26;
    } else {
      const start = new Date(r.start), end = new Date(r.end);
      const cursor = new Date(start.getFullYear(), start.getMonth(), start.getDate() - (start.getDay() + 6) % 7);
      const weeks = Math.ceil((end - cursor) / (7 * 86400000));
      const cs = (W - 2 * P - (weeks - 1) * 2) / weeks;
      let col = 0;
      while (cursor < end) {
        const row = (cursor.getDay() + 6) % 7;
        if (cursor >= start) {
          const k = cursor.getFullYear() * 10000 + (cursor.getMonth() + 1) * 100 + cursor.getDate();
          roundRect(g, P + col * (cs + 2), y + row * (cs + 2), cs, cs, 1.5);
          g.fillStyle = days.has(k) ? c.accent : c.surface; g.fill();
        }
        cursor.setDate(cursor.getDate() + 1);
        if (cursor.getDay() === 1) col++;
      }
      y += 7 * (cs + 2) + 34;
      // monthly rhythm
      const series = S.reportSeries(list, win), max = Math.max(1, ...series.map(m => m.workouts));
      const peak = series.reduce((a2, m) => m.workouts > a2.workouts ? m : a2, series[0]);
      text('每月训练次数', P, y, 14, c.strong, 800);
      y += 12;
      const bw = (W - 2 * P - (series.length - 1) * 6) / series.length, bh = 84;
      series.forEach((m, i) => {
        const x = P + i * (bw + 6), h = m.workouts ? Math.max(3, m.workouts / max * bh) : 0;
        if (h) { roundRect(g, x, y + bh - h, bw, h, Math.min(5, h / 2)); g.fillStyle = m === peak ? c.accent : c.surface2; g.fill(); }
        text(String(m.month), x + bw / 2, y + bh + 15, 10, m === peak ? c.strong : c.dim, m === peak ? 800 : 500, 'center');
      });
      y += bh + 44;
    }

    // most-trained exercises
    const top = cur.topExercises.slice(0, month ? 3 : 3);
    if (top.length && y < H - 150) {
      text('最常练的动作', P, y, 14, c.strong, 800);
      y += 10;
      top.forEach((ex, i) => {
        if (y + 34 > H - 70) return;
        roundRect(g, P, y, W - 2 * P, 30, 10); g.fillStyle = c.surface; g.fill();
        text(String(i + 1), P + 14, y + 20, 13, c.accent, 900);
        g.font = '700 14px ' + font;
        text(fit(g, nameOf(ex.key, ex.name), W - 2 * P - 150), P + 34, y + 20, 14, c.ink, 700);
        text(ex.sets + ' 组 · ' + volume(ex.volume), W - P - 14, y + 20, 12, c.muted, 600, 'right');
        y += 36;
      });
    }

    // footer
    const slot = r.slots && Math.max(...r.slots) ? SLOTS[r.slots.indexOf(Math.max(...r.slots))] : null;
    g.beginPath(); g.moveTo(P, H - 56); g.lineTo(W - P, H - 56); g.strokeStyle = c.border; g.lineWidth = 1; g.stroke();
    text(slot ? slot[2] + ' · 最常在' + slot[0] + '训练' : '', P, H - 30, 12, c.muted, 600);
    text('来硬的 · 力量训练记录', W - P, H - 30, 12, c.dim, 500, 'right');
    return canvas.toDataURL('image/png');
  }

  function previewHtml() {
    if (!state.preview) return '';
    return '<div class="ins-preview"><div class="ins-preview-bar"><button type="button" class="icon-btn" data-act="insClosePreview" aria-label="关闭">✕</button>' +
      '<span>分享图预览</span><span class="icon-spacer"></span></div>' +
      '<div class="ins-preview-img"><img alt="分享图" src="' + state.preview + '"></div>' +
      '<div class="ins-preview-actions"><button type="button" class="btn" data-act="insSaveImage">保存到相册</button>' +
      '<button type="button" class="btn btn-primary" data-act="insShareImage">分享到微信 / QQ…</button></div></div>';
  }

  // ---------------------------------------------------------------- shell

  function renderPage() {
    const page = state.stack[state.stack.length - 1];
    if (page.page === 'exercise') return renderExercise(page);
    if (page.page === 'summary') return renderSummary(page);
    if (page.page === 'report') return renderReport(page);
    if (page.page === 'story') return renderStory(page);
    return '';
  }

  function pageId(page) { return page ? page.page + ':' + (page.key || page.session || (page.kind ? page.kind + page.year + '-' + (page.month || 0) : '')) : ''; }
  let lastPage = '';

  function renderInto(el) {
    const pane = el.querySelector('.scroll-pane');
    const id = pageId(state.stack[state.stack.length - 1]);
    // A running story keeps its place and animations through unrelated re-renders.
    if (id.startsWith('story:') && id === lastPage && el.querySelector('.st')) {
      const old = el.querySelector('.ins-preview');
      if (old) old.remove();
      if (state.preview) el.insertAdjacentHTML('beforeend', previewHtml());
      return;
    }
    const keep = pane && id === lastPage ? pane.scrollTop : 0;
    el.innerHTML = renderPage() + previewHtml();
    const next = el.querySelector('.scroll-pane');
    if (next) next.scrollTop = keep;
    lastPage = id;
    if (id.startsWith('story:')) mountStory(el);
  }

  function open(page) { state.stack.push(page); state.preview = null; ctx.render(); }

  function handle(act, btn) {
    const ds = btn.dataset;
    switch (act) {
      case 'insExercise': ctx.closeOverlay(); open({ page: 'exercise', key: ds.key }); return;
      case 'insSummary': ctx.closeOverlay(); open({ page: 'summary', session: ds.session }); return;
      case 'insStory': open({ page: 'story', kind: ds.kind, year: Number(ds.year), month: Number(ds.month) || 0, half: Number(ds.half) || 0 }); return;
      case 'insStoryDetail': {
        const pg = state.stack.pop();
        open({ page: 'report', kind: pg.kind, year: pg.year, month: pg.month, half: pg.half });
        return;
      }
      case 'insReport': open({ page: 'report', kind: ds.kind, year: Number(ds.year), month: Number(ds.month) || 0, half: Number(ds.half) || 0 }); return;
      case 'insBack': back(); return;
      case 'insPeriod': state.period = ds.kind; ctx.render(); return;
      case 'insMetric': state.metric = ds.metric; ctx.render(); return;
      case 'insRecordsAll': state.recordsAll = !state.recordsAll; ctx.render(); return;
      case 'insReportsAll': state.reportsAll = !state.reportsAll; ctx.render(); return;
      case 'insReportMetric': state.reportMetric = ds.metric; ctx.render(); return;
      case 'insReportDismiss': {
        const list = dismissedReports().concat(ds.id).slice(-24);
        try { localStorage.setItem('gangji-report-dismissed', JSON.stringify(list)); } catch (ignored) { /* shows again next time */ }
        ctx.render();
        return;
      }
      case 'insNote': {
        const key = S.storedKey(personal().notes, ds.key);
        ctx.editNote(key, personal().notes?.[key] || '');
        return;
      }
      case 'insPoster': {
        const rec = history().find(w => w.session === ds.session);
        if (!rec || state.busy) return;
        state.busy = true;
        btn.textContent = '正在生成…';
        setTimeout(() => {
          try { state.preview = poster(rec, history()); }
          finally { state.busy = false; ctx.render(); }
        }, 30);
        return;
      }
      case 'insReviewPoster': {
        const pg = state.stack[state.stack.length - 1];
        if (!pg || state.busy) return;
        state.busy = true;
        const label = btn.textContent;
        btn.textContent = '正在生成…';
        setTimeout(() => {
          try { state.preview = reviewPoster(pg); }
          finally { state.busy = false; btn.textContent = label; ctx.render(); }
        }, 30);
        return;
      }
      case 'insClosePreview': state.preview = null; ctx.render(); return;
      case 'insShareImage': if (state.preview) ctx.shareImage(state.preview, 'share'); return;
      case 'insSaveImage': if (state.preview) ctx.shareImage(state.preview, 'save'); return;
      default:
    }
  }

  function back() {
    if (state.preview) { state.preview = null; ctx.render(); return true; }
    if (!state.stack.length) return false;
    state.stack.pop();
    ctx.render();
    return true;
  }

  window.GangjiInsights = {
    init(c) { ctx = c; },
    active() { return state.stack.length > 0; },
    reset() { state.stack = []; state.preview = null; },
    open, renderInto, handle, back, homeReports, progressDetails, reportsPage,
    poster, // exposed for tests and previews
    iconSvg,
  };
})();
