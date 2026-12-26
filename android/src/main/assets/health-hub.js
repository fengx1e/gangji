// Only approved numeric summaries cross the Android bridge. Keep them in memory for this page.
(function (root) {
  'use strict';
  const slots = new Map();
  let serial = 0;
  const en = () => root.LaiyingdeLang?.lang === 'en';
  const date = ms => new Date(ms + 8 * 3600000).toISOString();
  const clock = sec => date(sec * 1000).slice(11, 16);

  function recovery(data, measurements) {
    if (!data.day || data.day !== date(Date.now()).slice(0, 10)) return '';
    const parts = [];
    if (data.minutes) parts.push((en() ? 'Sleep ' : '昨晚睡眠 ') + (data.minutes / 60).toFixed(1) + ' h');
    if (data.rhr) {
      const diff = data.delta == null ? '' : en()
        ? ' (' + (data.delta > 0 ? '+' : '') + data.delta + ' vs 7-day avg)'
        : '（较7日均值' + (data.delta ? (data.delta > 0 ? '高' : '低') + Math.abs(data.delta) : '持平') + '）';
      parts.push((en() ? 'Resting HR ' : '晨起静息心率 ') + data.rhr + ' bpm' + diff);
    }
    const recorded = measurements?.some(m => m.day === data.day && m.weight > 0);
    return parts.join(' · ') + (data.kg && !recorded
      ? '<button class="btn btn-sm" type="button" data-act="bridge" data-cmd="healthWeight">' +
        (en() ? 'Import weight ' : '导入今日体重 ') + data.kg + ' kg</button>' : '');
  }

  // The server also returns warm-up/recovery padding. Only actual session samples belong on this axis.
  function timeline(samples, start, end) {
    const rows = samples.filter(([ts]) => ts >= start && ts <= end);
    const steps = rows.slice(1).map(([ts], i) => ts - rows[i][0]).sort((a,b) => a - b);
    const middle = Math.floor(steps.length / 2);
    const interval = steps.length ? (steps[middle] + steps[(steps.length - 1) >> 1]) / 2 : null;
    const limit = Math.min(90, Math.max(5, 1.5 * (interval || 60)));
    const gaps = [], runs = [];
    let prev = start;
    for (const point of rows) {
      if (point[0] - prev > limit) gaps.push([prev, point[0]]);
      if (!runs.length || point[0] - prev > limit) runs.push([]);
      runs[runs.length - 1].push(point);
      prev = point[0];
    }
    if (end - prev > limit) gaps.push([prev, end]);
    return {rows, runs, gaps, interval, limit};
  }

  function chart({samples}, rec) {
    // No response (including legacy 404) is different from a successful read with no matching data.
    if (!Array.isArray(samples)) return '';
    const start = Math.floor(rec.startedAt / 1000), end = Math.floor(rec.endedAt / 1000);
    const duration = end - start;
    const title = en() ? 'Workout heart rate' : '全程心率';
    const header = '<section class="card hub-chart tabular"><div class="hub-heading"><b>' + title + '</b>' +
      '<span>' + clock(start) + ' – ' + clock(end) + '</span></div>';
    const {rows, runs, gaps, interval, limit} = timeline(samples, start, end);
    if (!rows.length || duration <= 0) return header + '<p>' + (en()
      ? 'No matching heart rate. Check workout times and watch sync.'
      : '本次训练时段缺少心率数据，请核对训练时间和手表同步状态。') + '</p></section>';

    const rates = rows.map(p => p[1]);
    const peak = rates.reduce((a,b) => Math.max(a,b));
    const avg = Math.round(rates.reduce((a,b) => a+b, 0) / rates.length);
    const min = rates.reduce((a,b) => Math.min(a,b));
    const bottom = Math.min(75, min - 6), top = Math.max(160, peak + 8);
    const x = t => +(29 + (t - start) / duration * 285).toFixed(2);
    const y = bpm => +(122 - (bpm - bottom) / (top - bottom) * 114).toFixed(2);
    const grid = [30,60,90,120,150,180,210,240].filter(bpm => bpm > bottom && bpm <= top)
      .map(bpm => '<text x="22" y="' + (y(bpm)+3.5) + '" text-anchor="end">' + bpm + '</text>' +
        '<path d="M29 ' + y(bpm) + 'H314" stroke="currentColor" stroke-opacity=".43" stroke-dasharray="4 4"/>').join('');
    const ticks = duration < 240 ? [0, .5, 1] : [0, .25, .5, .75, 1];
    const labels = ticks.map(f => {
      const t = start + duration * f;
      return '<text x="' + x(t) + '" y="141" text-anchor="' + (f === 0 ? 'start' : f === 1 ? 'end' : 'middle') +
        '">' + date(t * 1000).slice(11, duration < 240 ? 19 : 16) + '</text>';
    }).join('');
    const bands = gaps.map(([a,b]) => '<rect class="hub-gap" x="' + x(a) + '" width="' + (x(b)-x(a)).toFixed(2) +
      '" y="6" height="117" fill="url(#hub-hatch)"/>').join('');
    const lines = runs.map(run => run.length === 1
      ? '<circle cx="' + x(run[0][0]) + '" cy="' + y(run[0][1]) + '" r="2.4" fill="var(--accent)"/>'
      : '<polyline points="' + run.map(([t,bpm]) => x(t) + ',' + y(bpm)).join(' ') +
        '" fill="none" stroke="var(--accent)" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>').join('');

    const done = [...(rec.moves || []), ...(rec.kept || [])].flatMap(g =>
      g.sets.filter(row => row[3] === 1).map(row => ({
        t: rec.marks?.[row[0]]?.at / 1000,
        seconds: ['time','weight_time','distance_time'].includes(g.log) && row[2] > 0 ? row[2] : 45
      })));
    const times = done.filter(({t}) => t >= start && t <= rec.endedAt / 1000);
    let missing = 0;
    const dots = times.map(({t, seconds}) => {
      let lo = 0, hi = rows.length;
      while (lo < hi) {
        const mid = (lo + hi) >> 1;
        if (rows[mid][0] <= t) lo = mid + 1;
        else hi = mid;
      }
      const a = rows[lo - 1], b = rows[lo];
      // Locate the marker on the drawn line only when the execution window had a reading.
      let cy;
      if (a && t - a[0] < 1) cy = y(a[1]);
      else if (a && b && t - a[0] <= seconds && b[0] - a[0] <= limit)
        cy = y(a[1] + (b[1] - a[1]) * (t - a[0]) / (b[0] - a[0]));
      if (cy == null) missing++;
      return '<circle cx="' + x(Math.min(t,end)) + '" cy="' + (cy ?? 123) + '" r="3.4"' +
        (cy == null ? ' fill="var(--surface)" stroke="var(--muted)"' : '') + '><title>' + clock(t) + '</title></circle>';
    }).join('');
    const label = (en() ? 'Average ' : '平均 ') + avg + (en() ? ' · Peak ' : ' · 峰值 ') + peak + ' bpm';
    const density = rows.length + (en() ? ' samples' : ' 个采样点') +
      (interval ? (en() ? ' · Median interval ' + interval + 's' : ' · 间隔中位数 ' + interval + ' 秒') : '');
    const notes = [];
    if (gaps.length) {
      const range = ([a,b]) => [a,b].map(t => date(t*1000).slice(11, a % 60 || b % 60 ? 19 : 16)).join('–');
      notes.push((en() ? 'Missing HR · ' : '心率缺失 · ') + gaps.slice(0,2).map(range).join(' / ') +
        (gaps.length > 2 ? (en() ? ' (' + gaps.length + ' gaps)' : ' 等 ' + gaps.length + ' 段') : ''));
    }
    if (missing) notes.push(en() ? '○ No matching HR for ' + missing + ' sets' : '○ 有 ' + missing + ' 组完成时未匹配到心率');
    if (done.length > times.length) notes.push(en() ? 'Missing set times: ' + (done.length - times.length)
      : (done.length - times.length) + ' 组缺少有效完成时间');
    return header + '<div class="hub-stats">' + label + '</div>' +
      '<svg viewBox="0 0 320 148" role="img" aria-label="' + title + ' · ' + label + '">' +
      '<defs><pattern id="hub-hatch" width="6" height="6" patternUnits="userSpaceOnUse">' +
      '<path d="M0 6L6 0" stroke="currentColor" stroke-opacity=".3"/></pattern></defs>' + bands + grid + labels +
      '<path d="M29 123H314" stroke="var(--border-strong)"/>' + lines +
      '<g fill="var(--ink-strong)" stroke="var(--surface)" stroke-width="1.3">' + dots + '</g></svg>' +
      '<div class="hub-caption"><span>' + density + '</span>' +
      (times.length > missing ? '<span>' + (en() ? '● Set completed' : '● 完成组') + '</span>' : '') + '</div>' +
      (notes.length ? '<p>' + notes.join('<br>') + '</p>' : '') + '</section>';
  }

  function slot(model, send, record) {
    if (!model.cloudSync?.enabled || model.app?.localOnly) return '';
    const kind = record ? 'chart' : 'recovery';
    const key = record ? [record.session, record.startedAt, record.endedAt].join('/') : date(Date.now()).slice(0, 10);
    let item = slots.get(kind);
    if (!item || item.key !== key || Date.now() - item.created > 300000) {
      item = {id: ++serial, key, created: Date.now(), data: {}};
      slots.set(kind, item);
      send('healthRead', {session: record?.session || '', requestId: item.id});
    }
    const measurements = model.personal?.measurements;
    item.html = () => record ? chart(item.data, record) : recovery(item.data, measurements);
    return '<div class="hub-' + kind + '-slot" id="hub-' + item.id + '">' + item.html() + '</div>';
  }

  function receive(id, data) {
    const item = [...slots.values()].find(v => v.id === id);
    if (!item) return;
    item.data = data;
    const node = root.document.getElementById('hub-' + id);
    if (node) node.innerHTML = item.html();
  }
  root.LaiyingdeHealth = {slot, receive, reset: () => slots.clear()};
})(typeof window === 'undefined' ? globalThis : window);
