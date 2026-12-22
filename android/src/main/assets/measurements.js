'use strict';
// The compact card and the expanded chart use the same metric and date window.
LaiyingdeTools.register(T => {
  const {ui, metrics:BODY_METRICS, bodyFields, entryMetrics, metricValue} = T.ctx;
  const {esc} = T;
  function trendMetrics() { return bodyFields().filter(key => key !== 'height'); }

  function trendChart(samples, field, compact) {
    const metric = BODY_METRICS[field], values = samples.map(row => row[field]);
    const goals = compact ? [] : T.prefs().bodyGoals?.[field] || [];
    const low = Math.min(...values, ...goals);
    const span = Math.max(1, Math.max(...values, ...goals) - low);
    const times = samples.map(row => Date.parse(row.day));
    const elapsed = times.at(-1) - times[0] || 1;
    const y = value => 77 - (value - low) * 58 / span;
    const points = values.map((value, i) => [12 + (times[i] - times[0]) * 256 / elapsed, y(value)]);
    const delta = values.at(-1) - values[0];
    const change = (delta > 0 ? '+' : '') + delta.toFixed(1) + ' ' + (metric.changeUnit || metric.unit);
    const chart = '<svg class="profile-trend" role="img" aria-label="' + metric.label + '趋势" viewBox="0 0 280 90">' +
      goals.map(v => '<path d="M12 ' + y(v) + 'h256" stroke="var(--rest)" stroke-dasharray="4,4"/>').join('') +
      '<polyline fill="none" stroke="currentColor" stroke-linejoin="round" stroke-width="' + (compact ? 3.5 : 2) + '" points="' +
      points.map(([x, py]) => x.toFixed(1) + ',' + py.toFixed(1)).join(' ') + '"/>' +
      (compact ? points.slice(-1) : points).map(([x, py]) => '<circle fill="currentColor" cx="' + x.toFixed(1) + '" cy="' + py.toFixed(1) + '" r="' + (compact ? 6 : 3) + '"/>').join('') + '</svg>';
    if (compact) return '<span class="trend-readout"><strong>' + metricValue(values.at(-1)) + ' ' + metric.unit +
      '</strong><small>近 ' + samples.length + ' 次 ' + change + '</small></span>' + chart;
    return chart + (goals.length ? T.note('目标 ' + goals.join('–') + metric.unit + ' · ' +
      (values.at(-1) >= goals[0] && values.at(-1) <= goals[1] ? '已在区间内' :
       '距区间 ' + Math.min(...goals.map(v => Math.abs(v-values.at(-1)))).toFixed(1) + metric.unit)) : '') +
      '<div class="trend-summary"><span>' + esc(samples[0].day) + '</span><b>' + change + '</b><span>' + esc(samples.at(-1).day) + '</span></div>';
  }

  function trendContent(entries, compact = false) {
    const field = ui.bodyMetric, m = BODY_METRICS[field];
    const samples = entries.filter(row => row[field] > 0).slice(-14);
    return samples.length > 1 ? trendChart(samples, field, compact) :
      '<span class="profile-note">' + (samples.length ? '最近 ' + metricValue(samples[0][field]) + ' ' + m.unit +
        '，再记录一天即可查看趋势。' : '记录两个不同日期的' + m.label + '后即可查看趋势。') + '</span>';
  }

  function bodyTrend(entries, compact = false) {
    const options = trendMetrics();
    if (!options.includes(ui.bodyMetric)) ui.bodyMetric = 'weight';
    const field = ui.bodyMetric, m = BODY_METRICS[field], chart = trendContent(entries, compact);
    if (compact) return '<button type="button" class="card trend-preview" data-act="openMeasurements">' +
      '<span class="card-head"><b>' + m.label + '趋势</b><span>身体记录' + (entries.length ? ' · ' + entries.length + ' 条' : '') +
      ' ›</span></span><span class="trend-spark">' + chart + '</span></button>';
    const filters = options.length === 1 ? '' : '<div class="trend-filters">' + options.map(key =>
      '<button type="button" class="btn btn-sm ' + (key === field ? 'btn-primary' : '') +
      '" aria-pressed="' + (key === field) + '" data-act="bodyMetric" data-key="' + key + '">' + BODY_METRICS[key].label + '</button>').join('') +
      '</div>';
    return filters + '<div class="trend-panel" id="body-trend">' + chart + '</div>';
  }

  function measurementRow(row) {
    const chips = entryMetrics(row).filter(key => row[key] > 0).map(key =>
      '<span class="m-chip">' + BODY_METRICS[key].label + ' <b>' + esc(metricValue(row[key])) + '</b>' + BODY_METRICS[key].unit + '</span>').join('');
    return '<button type="button" class="measurement-row" data-act="editMeasurement" data-day="' + esc(row.day) + '">' +
      '<span class="m-day">' + esc(row.day.slice(5)) + '<small>' + esc(row.day.slice(0, 4)) + '</small></span>' +
      '<span class="m-chips">' + (chips || '<span class="m-chip">无数据</span>') + '</span>' +
      '<svg class="m-go" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M9 6l6 6-6 6"/></svg></button>';
  }

  T.slot('measurementPreview', entries => bodyTrend(entries, true));
  T.slot('trendContent', entries => trendContent(entries));
  T.slot('measurementDetails', entries => {
    const shown = ui.allMeasurements ? entries.slice().reverse() : entries.slice(-10).reverse();
    const more = entries.length > 10 ? '<button type="button" class="btn btn-ghost btn-sm" data-act="toggleMeasurements">' +
      (ui.allMeasurements ? '只看最近 10 条' : '显示全部 ' + entries.length + ' 条') + '</button>' : '';
    return '<div class="scroll-pane profile-pane">' +
      '<section class="card profile-card"><div class="card-head"><h2>' + (trendMetrics().length === 1 ? '体重趋势' : '身体趋势') + '</h2>' + T.btn('bodyGoal','设置目标') + '</div>' +
      bodyTrend(entries) + '</section>' +
      '<section class="card profile-card"><div class="card-head"><h2>记录明细</h2><span class="profile-note">' +
      (entries.length ? entries.length + ' 条 · 点按可修改' : '') + '</span></div>' +
      (shown.length ? '<div class="measurement-list">' + shown.map(measurementRow).join('') + '</div>' + more :
        '<span class="profile-note">暂无身体记录，可返回「我的」保存今日记录。</span>') + '</section></div>';
  });
});
