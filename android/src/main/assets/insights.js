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

  let ctx = null;
  const state = { stack: [], period: 'month', metric: 'e1rm', recordsAll: false, preview: null, busy: false, bodyScope: 'week' };

  // ---------------------------------------------------------------- formatting

  function esc(s) { return ctx.esc(s); }
  function history() { return (ctx.model().history || []).filter(w => w && w.session); }
  function personal() { return ctx.model().personal || {}; }
  function sex() { return personal().bodySex === 'female' ? 'female' : 'male'; }
  function num(n) { return String(Math.round(n)).replace(/\B(?=(\d{3})+(?!\d))/g, ','); }
  function kgText(n) { return Number.isInteger(n) ? String(n) : n.toFixed(1); }
  function volume(kg) { return kg >= 10000 ? (kg / 1000).toFixed(1) + ' t' : num(kg) + ' kg'; }
  function minutes(ms) { return Math.max(0, Math.round(ms / 60000)); }
  function duration(ms) {
    const m = minutes(ms);
    return m >= 60 ? Math.floor(m / 60) + ':' + String(m % 60).padStart(2, '0') : m + ' 分钟';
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

  /** Levels 1..4 relative to the busiest muscle, for periods where absolute set counts would all saturate. */
  function relativeLevels(load) {
    let max = 0;
    for (const k in load) max = Math.max(max, load[k]);
    const levels = {};
    if (max > 0) for (const k in load) if (load[k] > 0) levels[k] = Math.max(1, Math.ceil(4 * load[k] / max));
    return levels;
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

  function bodyCard(levels, load, opts) {
    const o = opts || {};
    const s = o.sex || sex();
    const chips = Object.keys(load).filter(k => load[k] > 0).sort((a, b) => load[b] - load[a]).slice(0, o.chips || 6)
      .map(k => '<span class="ins-chip">' + esc(muscleName(k)) + ' <b class="tabular">' + kgText(Math.round(load[k] * 10) / 10) + '</b> 组</span>').join('');
    return '<section class="card ins-body-card">' +
      '<div class="ins-card-head"><h2>' + (o.title || '训练部位') + '</h2>' +
      seg([['male', '男'], ['female', '女']], s, 'insSex', 'sex') + '</div>' +
      (o.scope ? '<div class="ins-scope">' + seg([['week', '本周'], ['session', '本次']], o.scope.current, 'insBodyScope', 'scope') +
        '<span class="profile-note">' + esc(o.scope.note) + '</span></div>' : '') +
      '<div class="ins-bodies"><figure>' + BODY.svg(s, 'front', levels, '正面') + '<figcaption>正面</figcaption></figure>' +
      '<figure>' + BODY.svg(s, 'back', levels, '背面') + '<figcaption>背面</figcaption></figure></div>' +
      '<div class="ins-legend"><span>' + (o.relative ? '少' : '1–2 组') + '</span>' +
      [1, 2, 3, 4].map(l => '<i class="bm-swatch bm-l' + l + '"></i>').join('') + '<span>' + (o.relative ? '多' : '10+ 组') + '</span></div>' +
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

  function renderStats() {
    const list = history();
    const kind = state.period;
    const now = Date.now();
    let html = header('训练统计') + '<div class="scroll-pane"><div class="page-pad ins-page">' +
      seg(PERIODS, kind, 'insPeriod', 'kind');
    if (!list.length) return html + empty('完成第一次训练后，这里会显示统计、纪录和训练部位。') + '</div></div>';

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

    const reports = S.availableReports(list, now).filter(r => r.available);
    html += reports.map(r => '<button type="button" class="card ins-report-card" data-act="insReport" data-kind="' + r.kind +
      '" data-year="' + r.year + '" data-month="' + (r.month || '') + '" data-half="' + (r.half || '') + '">' +
      '<span class="ins-report-tag">' + (r.kind === 'month' ? '月报' : r.kind === 'half' ? '年中总结' : '年度总结') + '</span>' +
      '<b>' + esc(reportTitle(r)) + '</b><span class="ins-go">查看 ›</span></button>').join('');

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
      html += bodyCard(relativeLevels(c.muscles), c.muscles, { relative: true, title: '训练部位分布' });
      html += partsCard(c.parts);
      html += '<section class="card"><div class="ins-card-head"><h2>最常练的动作</h2></div>' +
        c.topExercises.map(ex => exerciseRow(ex.key, ex.name, ex.sets + ' 组 · ' + volume(ex.volume))).join('') + '</section>';
    } else {
      html += empty('这段时间还没有训练。');
    }
    html += recordsCard(list);
    return html + '</div></div>';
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

  function recordsCard(list) {
    const records = S.records(list);
    const rows = Object.keys(records).map(k => records[k]).filter(r => r.maxWeight || r.maxReps).sort((a, b) => b.last - a.last);
    if (!rows.length) return '';
    const shown = state.recordsAll ? rows : rows.slice(0, 8);
    return '<section class="card"><div class="ins-card-head"><h2>个人纪录</h2><span class="profile-note">' + rows.length + ' 个动作</span></div>' +
      shown.map(r => exerciseRow(r.key, r.name, r.maxWeight
        ? '最大 ' + kgText(r.maxWeight.value) + ' kg × ' + r.maxWeight.reps + (r.e1rm ? ' · 1RM ≈ ' + kgText(r.e1rm.value) + ' kg' : '')
        : '最多 ' + r.maxReps.value + ' 次')).join('') +
      (rows.length > 8 ? '<button type="button" class="btn btn-ghost btn-sm" data-act="insRecordsAll">' +
        (state.recordsAll ? '收起' : '显示全部 ' + rows.length + ' 个') + '</button>' : '') + '</section>';
  }

  // ---------------------------------------------------------------- single exercise page

  function renderExercise(page) {
    const list = history();
    const h = S.exerciseHistory(list, page.key);
    const ex = ctx.resolveEx(page.key);
    const last = h.points[h.points.length - 1];
    const name = nameOf(page.key, last && last.detail && h.records && h.records.name);
    const note = (personal().notes || {})[page.key] || '';
    let html = header(name) + '<div class="scroll-pane"><div class="page-pad ins-page">' +
      '<section class="card ins-ex-hero">' + ctx.gifHtml(page.key, 'gif-md') + '<div class="ins-ex-meta">' +
      (ex ? '<span>' + esc(ex.p + ' · ' + ex.e) + '</span>' : '') +
      '<span class="ins-note' + (note ? '' : ' empty') + '">' + (note ? esc(note) : '还没有置顶备注') + '</span>' +
      '<button type="button" class="btn btn-sm" data-act="insNote" data-key="' + esc(page.key) + '">' + (note ? '编辑备注' : '添加备注') + '</button>' +
      '</div></section>';
    if (!h.points.length) return html + empty('还没有这个动作的训练记录。完成一组后，这里会显示纪录和曲线。') + '</div></div>';

    const r = h.records;
    html += '<section class="ins-tiles">' +
      (r.maxWeight ? tile('最大重量', kgText(r.maxWeight.value) + ' kg', '× ' + r.maxWeight.reps + ' · ' + shortDay(r.maxWeight.date), 'accent') : tile('最多次数', r.maxReps.value + ' 次', shortDay(r.maxReps.date), 'accent')) +
      (r.e1rm ? tile('估算 1RM', kgText(r.e1rm.value) + ' kg', kgText(r.e1rm.weight) + ' × ' + r.e1rm.reps) : tile('估算 1RM', '—', '')) +
      (r.bestSet ? tile('单组最佳', num(r.bestSet.value) + ' kg', kgText(r.bestSet.weight) + ' × ' + r.bestSet.reps) : tile('单组最佳', '—', '')) +
      (r.bestSession ? tile('单次容量', volume(r.bestSession.value), shortDay(r.bestSession.date)) : tile('单次容量', '—', '')) +
      tile('训练次数', r.sessions, '首次 ' + shortDay(r.first)) +
      tile('最近一次', shortDay(r.last), last.sets + ' 组') + '</section>';

    html += '<section class="card"><div class="ins-card-head"><h2>变化曲线</h2></div>' + seg(METRICS, state.metric, 'insMetric', 'metric') +
      chart(h.points, state.metric) + '</section>';

    const reps = S.REP_MAX.filter(n => r.repMax[n]);
    if (reps.length) {
      html += '<section class="card"><div class="ins-card-head"><h2>次数纪录</h2><span class="profile-note">至少完成该次数的最大重量</span></div>' +
        '<div class="ins-repmax">' + reps.map(n => '<div><span>' + n + 'RM</span><b class="tabular">' + kgText(r.repMax[n].value) + '</b><small>' +
          shortDay(r.repMax[n].date) + '</small></div>').join('') + '</div></section>';
    }

    html += '<section class="card"><div class="ins-card-head"><h2>训练记录</h2><span class="profile-note">' + h.points.length + ' 次</span></div>' +
      h.points.slice().reverse().slice(0, 30).map(pt => '<button type="button" class="ins-log" data-act="insSummary" data-session="' + esc(pt.session) + '">' +
        '<span class="ins-log-day tabular">' + shortDay(pt.date) + '<small>' + new Date(pt.date).getFullYear() + '</small></span>' +
        '<span class="ins-log-sets">' + pt.detail.map(s => '<span class="ins-set' + (s.type ? ' ' + s.type : '') + ' tabular">' +
          kgText(s.weight) + '×' + s.reps + (s.rpe ? ' @' + s.rpe : '') + (s.type ? '<em>' + TYPE_TAG[s.type] + '</em>' : '') + '</span>').join('') + '</span>' +
        '<span class="ins-go">›</span></button>').join('') + '</section>';
    return html + '</div></div>';
  }

  function chart(points, metric) {
    const pts = points.slice(-30).map(p => ({ t: p.date, v: metric === 'e1rm' ? p.e1rm : metric === 'top' ? p.top.weight : metric === 'volume' ? p.volume : p.reps }))
      .filter(p => p.v > 0);
    if (pts.length < 2) return '<p class="profile-note">再练一次，就能看到变化曲线。</p>';
    const W = 320, H = 150, L = 8, R = 8, T = 14, B = 22;
    const lo = Math.min(...pts.map(p => p.v)), hi = Math.max(...pts.map(p => p.v));
    const span = hi - lo || Math.max(1, hi * 0.1);
    const t0 = pts[0].t, t1 = pts[pts.length - 1].t, tspan = t1 - t0 || 1;
    const xy = pts.map(p => [L + (p.t - t0) / tspan * (W - L - R), T + (1 - (p.v - lo) / span) * (H - T - B)]);
    const line = xy.map(([x, y]) => x.toFixed(1) + ',' + y.toFixed(1)).join(' ');
    const area = 'M' + xy[0][0].toFixed(1) + ',' + (H - B) + ' L' + line.replace(/ /g, ' L') + ' L' + xy[xy.length - 1][0].toFixed(1) + ',' + (H - B) + ' Z';
    const unit = metric === 'reps' ? ' 次' : ' kg';
    const fmt = v => metric === 'volume' ? volume(v) : kgText(Math.round(v * 10) / 10) + unit;
    const first = pts[0].v, lastV = pts[pts.length - 1].v;
    const change = lastV - first;
    return '<svg class="ins-chart" viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="变化曲线">' +
      '<line class="ins-grid" x1="' + L + '" x2="' + (W - R) + '" y1="' + T + '" y2="' + T + '"/>' +
      '<line class="ins-grid" x1="' + L + '" x2="' + (W - R) + '" y1="' + (H - B) + '" y2="' + (H - B) + '"/>' +
      '<path class="ins-area" d="' + area + '"/><polyline class="ins-line" points="' + line + '"/>' +
      xy.map(([x, y]) => '<circle class="ins-dot" cx="' + x.toFixed(1) + '" cy="' + y.toFixed(1) + '" r="3"/>').join('') +
      '<text class="ins-axis" x="' + L + '" y="' + (H - 6) + '">' + shortDay(t0) + '</text>' +
      '<text class="ins-axis" x="' + (W - R) + '" y="' + (H - 6) + '" text-anchor="end">' + shortDay(t1) + '</text>' +
      '<text class="ins-axis" x="' + (W - R) + '" y="' + (T - 3) + '" text-anchor="end">最高 ' + esc(fmt(hi)) + '</text></svg>' +
      '<div class="trend-summary"><span>' + esc(fmt(first)) + '</span><b>' + (change > 0 ? '+' : '') +
      (metric === 'volume' ? num(change) + ' kg' : kgText(Math.round(change * 10) / 10) + unit) + '</b><span>' + esc(fmt(lastV)) + '</span></div>';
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
    const same = before.filter(w => w.name === rec.name).sort((a, b) => when(b) - when(a))[0];
    const sameVolume = same ? S.summary(same).volume : 0;
    return {
      sum, prs, prKeys, weekIndex, streak: streak.current,
      milestones: S.milestonesOf(rec, list),
      compare: same && sameVolume ? Math.round((sum.volume - sameVolume) / sameVolume * 100) : null,
    };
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
      (d.compare != null ? '<div class="page-sub">比上次「' + esc(rec.name) + '」容量 ' + (d.compare > 0 ? '+' : '') + d.compare + '%</div>' : '') +
      d.milestones.map(m => '<p class="ins-highlight">' + milestoneText(m) + '</p>').join('') + '</section>';

    // The week this workout belongs to (Monday to Sunday) by default: which parts got enough work this week.
    const week = S.weekOf(list, when(rec));
    const weekly = state.bodyScope !== 'session';
    html += bodyCard(weekly ? week.levels : sum.levels, weekly ? week.totals.muscles : sum.muscles, {
      scope: { current: weekly ? 'week' : 'session',
        note: weekly ? shortDay(week.start) + '–' + shortDay(week.end - 86400000) + ' · ' + week.totals.workouts + ' 次训练' : '只看这次训练' } });

    if (d.prs.length) {
      html += '<section class="card"><div class="ins-card-head"><h2>本次新纪录</h2></div>' +
        groupRecords(d.prs).map(list => {
          const main = list[0];
          return '<div class="ins-pr"><span class="ins-pr-badge">PR</span><span class="ins-pr-main"><b>' + esc(nameOf(main.key, main.name)) + '</b><span>' +
            list.map(p => p.label).join(' · ') + '</span></span>' +
            '<span class="tabular ins-pr-val">' + prValue(main) + '<small>之前 ' + prPrevious(main) + '</small></span></div>';
        }).join('') + '</section>';
    }

    html += '<section class="card"><div class="ins-card-head"><h2>动作</h2>' +
      (sum.warmups ? '<span class="profile-note">另有 ' + sum.warmups + ' 组热身未计入</span>' : '') + '</div>' +
      (sum.exercises.length ? sum.exercises.map(ex => exerciseRow(ex.key, ex.name,
        ex.sets + ' 组 · 最佳 ' + kgText(ex.top.weight) + ' kg × ' + ex.top.reps,
        d.prKeys.has(ex.key) ? '<span class="ins-pr-badge">PR</span>' : '')).join('') : '<p class="profile-note">本次没有完成的正式组。</p>') + '</section>';

    html += '<div class="ins-share-actions"><button type="button" class="btn btn-primary" data-act="insPoster" data-session="' + esc(rec.session) + '">生成分享图</button></div>';
    return html + '</div></div>';
  }

  /** Records per exercise, the headline kind first (max weight, then e1RM, set, session, reps). */
  function groupRecords(prs) {
    const order = { maxWeight: 0, e1rm: 1, bestSet: 2, bestSession: 3, maxReps: 4 };
    const by = new Map();
    for (const p of prs) { if (!by.has(p.key)) by.set(p.key, []); by.get(p.key).push(p); }
    return Array.from(by.values()).map(list => list.sort((a, b) => order[a.kind] - order[b.kind]));
  }

  function prValue(p) {
    if (p.kind === 'maxReps') return p.value + ' 次';
    if (p.kind === 'bestSession') return volume(p.value);
    if (p.kind === 'bestSet') return num(p.value) + ' kg';
    return kgText(p.value) + ' kg';
  }
  function prPrevious(p) { return prValue({ kind: p.kind, value: p.previous }); }

  // ---------------------------------------------------------------- reviews

  function reportTitle(r) {
    if (r.kind === 'month') return r.year + '年' + r.month + '月';
    if (r.kind === 'half') return r.year + ' 上半年';
    return r.year + ' 年';
  }

  function renderReport(page) {
    const list = history();
    const win = { kind: page.kind, year: page.year, month: page.month, half: page.half || 1 };
    const r = S.report(list, win);
    const c = r.current, ch = r.change;
    const label = page.kind === 'month' ? '月报' : page.kind === 'half' ? '年中总结' : '年度总结';
    let html = header(reportTitle(win) + ' ' + label) + '<div class="scroll-pane"><div class="page-pad ins-page">' +
      '<section class="card ins-hero"><div class="ins-hero-date">' + esc(reportTitle(win)) + '</div><h1>' + label + '</h1>' +
      (r.firstTimeInPeriod ? '<p class="ins-highlight">这是你开始训练的第一个' + (page.kind === 'month' ? '月' : page.kind === 'half' ? '半年' : '年') + '。</p>' : '') +
      '<div class="ins-hero-stats">' + tile('训练次数', c.workouts, delta(ch.workouts, '', ' 次')) + tile('训练天数', c.days, delta(ch.days, '', ' 天')) +
      tile('训练容量', volume(c.volume), delta(ch.volume, '', '%'), 'accent') + tile('训练时长', hours(c.duration), delta(ch.duration, '', '%')) + '</div>' +
      '<div class="page-sub">与' + PREV[page.kind] + '相比</div></section>';
    const facts = [];
    if (r.prs.length) facts.push(['新纪录', r.prs.length + ' 项，涉及 ' + r.prExercises + ' 个动作']);
    if (r.heaviest) facts.push(['最大重量', nameOf(r.heaviest.key, r.heaviest.name) + ' ' + kgText(r.heaviest.weight) + ' kg × ' + r.heaviest.reps]);
    if (r.longest) facts.push(['最长一次', duration(r.longest.duration) + ' · ' + shortDay(r.longest.date)]);
    if (r.favouriteWeekday) facts.push(['最常训练', r.favouriteWeekday]);
    if (r.earliest) facts.push(['最早开练', hm(r.earliest.minutes) + ' · ' + shortDay(r.earliest.date)]);
    if (r.latest) facts.push(['最晚开练', hm(r.latest.minutes) + ' · ' + shortDay(r.latest.date)]);
    if (r.longestStreakWeeks > 1) facts.push(['最长连续', r.longestStreakWeeks + ' 周']);
    html += '<section class="card info-list">' + facts.map(([k, v]) => '<div class="info-row"><span>' + k + '</span><b>' + esc(v) + '</b></div>').join('') + '</section>';
    if (c.workouts) {
      html += bodyCard(relativeLevels(c.muscles), c.muscles, { relative: true, title: '训练部位分布' });
      html += '<section class="card"><div class="ins-card-head"><h2>最常练的动作</h2></div>' +
        c.topExercises.map(ex => exerciseRow(ex.key, ex.name, ex.sets + ' 组 · ' + volume(ex.volume))).join('') + '</section>';
    }
    return html + '</div></div>';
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

  // The launcher icon (res/drawable/ic_launcher_foreground.xml on #101511), cropped to its visible 72 dp.
  const ICON = {
    bg: '#101511', fg: '#C8FF2E',
    bar: 'M16,32 H20 V45 H16 Q13,45 13,42 V35 Q13,32 16,32 Z M25,26 H28 Q32,26 32,30 V34 H64 V30 Q64,26 68,26 H71 ' +
      'Q75,26 75,30 V47 Q75,51 71,51 H68 Q64,51 64,47 V42 H32 V47 Q32,51 28,51 H25 Q21,51 21,47 V30 Q21,26 25,26 Z ' +
      'M76,32 H80 Q83,32 83,35 V42 Q83,45 80,45 H76 Z',
    check: 'M36,64 L44,72 L61,55',
  };

  function iconSvg(size) {
    return '<svg width="' + size + '" height="' + size + '" viewBox="18 18 72 72" aria-hidden="true">' +
      '<rect x="18" y="18" width="72" height="72" rx="20" fill="' + ICON.bg + '"/>' +
      '<g transform="translate(13.68 13.68) scale(0.84)"><path fill="' + ICON.fg + '" d="' + ICON.bar + '"/>' +
      '<path fill="none" stroke="' + ICON.fg + '" stroke-width="7" stroke-linecap="round" stroke-linejoin="round" d="' + ICON.check + '"/></g></svg>';
  }

  function drawIcon(g, x, y, size) {
    const k = size / 72;
    g.save();
    roundRect(g, x, y, size, size, 20 * k);
    g.fillStyle = ICON.bg;
    g.fill();
    g.clip();
    g.translate(x - 18 * k, y - 18 * k);
    g.scale(k, k);
    g.translate(13.68, 13.68);
    g.scale(0.84, 0.84);
    g.fillStyle = ICON.fg;
    g.fill(new Path2D(ICON.bar));
    g.strokeStyle = ICON.fg;
    g.lineWidth = 7;
    g.lineCap = 'round';
    g.lineJoin = 'round';
    g.stroke(new Path2D(ICON.check));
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

  function setText(set) {
    return (set.weight > 0 ? kgText(set.weight) + ' kg × ' + set.reps : '自重 × ' + set.reps);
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
      text('杠迹', P + 40, y + 21, 16, c.strong, 800);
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
      for (const m of d.milestones) { text(milestoneText(m), P, y + 4, 14, c.accent, 800); y += 26; }
      // every exercise, every set
      line(y);
      if (!groups.length) { y += 34; text('本次没有完成的组', P, y - 8, 13, c.muted, 400); line(y); }
      for (const ex of groups) {
        y += 30;
        const pr = d.prKeys.has(ex.key);
        const warm = ex.sets.length - ex.working;
        const right = ex.working + ' 组' + (warm ? ' + 热身 ' + warm : '');
        g.font = '400 12px ' + font;
        const rw = g.measureText(right).width;
        text(right, W - P, y, 12, c.muted, 400, 'right');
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
          const label = setText(set);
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
      text(d.compare != null ? '比上次同计划容量 ' + (d.compare > 0 ? '+' : '') + d.compare + '%' : (sum.warmups ? '热身 ' + sum.warmups + ' 组未计入容量' : ''), P, y, 11, c.muted, 400);
      text('杠迹 · 力量训练记录', W - P, y, 11, c.dim, 400, 'right');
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

  function previewHtml() {
    if (!state.preview) return '';
    return '<div class="ins-preview"><div class="ins-preview-bar"><button type="button" class="icon-btn" data-act="insClosePreview" aria-label="关闭">✕</button>' +
      '<span>分享图预览</span><span class="icon-spacer"></span></div>' +
      '<div class="ins-preview-img"><img alt="训练小结分享图" src="' + state.preview + '"></div>' +
      '<div class="ins-preview-actions"><button type="button" class="btn" data-act="insSaveImage">保存到相册</button>' +
      '<button type="button" class="btn btn-primary" data-act="insShareImage">分享到微信 / QQ…</button></div></div>';
  }

  // ---------------------------------------------------------------- shell

  function renderPage() {
    const page = state.stack[state.stack.length - 1];
    if (page.page === 'stats') return renderStats();
    if (page.page === 'exercise') return renderExercise(page);
    if (page.page === 'summary') return renderSummary(page);
    if (page.page === 'report') return renderReport(page);
    return '';
  }

  function pageId(page) { return page ? page.page + ':' + (page.key || page.session || page.kind || '') : ''; }
  let lastPage = '';

  function renderInto(el) {
    const pane = el.querySelector('.scroll-pane');
    const id = pageId(state.stack[state.stack.length - 1]);
    const keep = pane && id === lastPage ? pane.scrollTop : 0;
    el.innerHTML = renderPage() + previewHtml();
    const next = el.querySelector('.scroll-pane');
    if (next) next.scrollTop = keep;
    lastPage = id;
  }

  function open(page) { state.stack.push(page); state.preview = null; ctx.render(); }

  function handle(act, btn) {
    const ds = btn.dataset;
    switch (act) {
      case 'insStats': ctx.closeOverlay(); open({ page: 'stats' }); return;
      case 'insExercise': ctx.closeOverlay(); open({ page: 'exercise', key: ds.key }); return;
      case 'insSummary': ctx.closeOverlay(); open({ page: 'summary', session: ds.session }); return;
      case 'insReport': open({ page: 'report', kind: ds.kind, year: Number(ds.year), month: Number(ds.month) || 0, half: Number(ds.half) || 0 }); return;
      case 'insBack': back(); return;
      case 'insPeriod': state.period = ds.kind; ctx.render(); return;
      case 'insMetric': state.metric = ds.metric; ctx.render(); return;
      case 'insBodyScope': state.bodyScope = ds.scope === 'session' ? 'session' : 'week'; ctx.render(); return;
      case 'insRecordsAll': state.recordsAll = !state.recordsAll; ctx.render(); return;
      case 'insSex': ctx.bridge('setBodySex', { sex: ds.sex }); ctx.model().personal = Object.assign({}, personal(), { bodySex: ds.sex }); ctx.render(); return;
      case 'insNote': ctx.editNote(ds.key, (personal().notes || {})[ds.key] || ''); return;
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
    open, renderInto, handle, back,
    poster, // exposed for tests and previews
    iconSvg,
  };
})();
