import assert from 'node:assert/strict';
import test from 'node:test';
import '../../main/assets/health-hub.js';

test('health slots are opt-in, deduplicate reads and hide weight import after a manual entry', () => {
  const health = globalThis.LaiyingdeHealth;
  const requests = [];
  const send = (action, params) => requests.push({action, ...params});
  const node = {innerHTML: ''};
  globalThis.document = {getElementById: () => node};
  const model = {personal: {measurements: []}};
  assert.equal(health.slot(model, send), '');
  assert.equal(requests.length, 0);
  model.cloudSync = {enabled: true};
  health.slot(model, send);
  health.slot(model, send);
  assert.equal(requests.length, 1);
  const day = new Date(Date.now() + 28800000).toISOString().slice(0,10);
  health.receive(requests[0].requestId, {day, minutes:468, rhr:54, delta:-1, kg:74.4});
  assert.match(node.innerHTML, /7.8 h.*54 bpm.*低1.*healthWeight/);
  model.personal.measurements.push({day, weight:75});
  assert.doesNotMatch(health.slot(model, send), /healthWeight/);
  const rec = {session:'one', startedAt:100000, endedAt:200000, moves:[{sets:[[1,0,8,1],[2,0,8,0]]}],
    kept:[{sets:[[3,0,9,1]]}], marks:{1:{at:122000},2:{at:130000},3:{at:141000}}};
  health.slot(model, send, rec);
  health.receive(requests[1].requestId, {samples:[[100,110],[150,140]]});
  assert.match(node.innerHTML, /平均 125 · 峰值 140 bpm/);
  assert.equal(node.innerHTML.match(/<circle/g).length, 2);
  health.reset();
  node.innerHTML = '';
  health.receive(requests[1].requestId, {samples:[[100,140]]});
  assert.equal(node.innerHTML, '');
});

function renderChart(response, marks = {}, start = 100, end = 400) {
  const health = globalThis.LaiyingdeHealth;
  health.reset();
  let request;
  const node = {innerHTML:''};
  globalThis.document = {getElementById: () => node};
  const sets = Object.keys(marks).map(id => [+id, 500, 8, 1]);
  health.slot({cloudSync:{enabled:true}}, (action, args) => { request = args; },
    {session:'hr', startedAt:start*1000, endedAt:end*1000, moves:[{sets}], marks});
  health.receive(request.requestId, response);
  return node.innerHTML;
}

test('full time axis excludes padding, keeps dense readings and breaks at gaps', () => {
  const html = renderChart({samples:[[99,199],[100,110],[105,120],[110,130],[390,140],[395,150],[400,160],[401,200]]},
    {1:{at:105000},2:{at:180000},3:{at:400500},4:{}},100,400.5);
  assert.match(html, /全程心率/);
  assert.match(html, /平均 135 · 峰值 160 bpm/);
  assert.match(html, /6 个采样点 · 间隔中位数 5 秒/);
  assert.match(html, /心率缺失 · 08:01:50–08:06:30/);
  assert.match(html, /有 1 组完成时未匹配到心率/);
  assert.match(html, /1 组缺少有效完成时间/);
  assert.equal(html.match(/<polyline/g).length, 2);
  assert.equal(html.match(/stroke-dasharray/g).length, 3);
  for (const bpm of [90,120,150]) assert.ok(html.includes('>' + bpm + '</text>'));
});

test('no readings differs from legacy site, sparse samples stay separate, and midnight is labelled', () => {
  assert.equal(renderChart({}), '');
  assert.match(renderChart({samples:[]}), /缺少心率数据/);
  assert.match(renderChart({samples:[[99,100],[401,120]]}), /缺少心率数据/);
  const html = renderChart({samples:[[57500,98],[57700,125]]}, {}, 57400, 57800);
  assert.doesNotMatch(html, /<polyline/);
  assert.equal(html.match(/class="hub-gap"/g).length, 3);
  assert.match(html, /23:56.*00:03/);
  assert.doesNotMatch(renderChart({samples:[[100,110],[160,123],[220,132],[280,116],[340,135],[400,125]]}), /心率缺失/);
});
