// Exercise the inline controller with synthetic data. No file URLs, codecs, or browser needed.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import vm from 'node:vm';

const html = readFileSync(new URL('./dashboard.html', import.meta.url), 'utf8');
const script = html.split('<script>')[1].split('</script>')[0];

class Element {
  children = [];
  value = '';
  currentTime = 0;
  duration = 3;
  paused = true;
  append(child) { this.children.push(child); }
  add(child) { this.append(child); }
  replaceChildren() { this.children = []; }
  setAttribute(key, value) { this[key] = value; }
  removeAttribute(key) { delete this[key]; }
  click() { this.onclick(); }
  pause() { this.paused = true; }
  play() { this.paused = false; return Promise.resolve(); }
  set src(file) {
    this.file = file;
    this.currentTime = 0;
    this.onloadedmetadata?.();
  }
}

function preview(search) {
  const ids = Object.fromEntries([...html.matchAll(/ id="([a-zA-Z0-9_-]+)"/g)].map(m => [m[1], new Element()]));
  const rows = [
    {key:'press', name:'下斜卧推', current:true, changed:true, decline:true, old:'original/press',
      legView:'audit/press.png',fixture:'检查双侧',media:[{version:'主版',group:'支撑',folder:'new/press',link:'press'}]},
    {key:'curl', name:'下斜卷腹', decline:true,old:'original/curl',legView:'audit/curl.png',media:[]},
    {key:'pull', name:'拉雪橇', current:true,changed:true, old:'original/pull',angle:'rear/pull',
      media:[{version:'主版',group:'路径',folder:'new/pull',link:'pull'}]}
  ];
  const stats = {round_total:2,decline:2,angles:1,qa:{frames:180}};
  const document = {createElement:()=>new Element(),getElementById:key=>ids[key],addEventListener(){}};
  const location = {hash:'',search};
  const history = {replaceState(a,b,url){ location.hash=url; }};
  const context = {document,location,history,URLSearchParams,Option:Element};
  vm.runInNewContext(script.replace('__DATA__', JSON.stringify({rows,stats})), context);
  return ids;
}

test('switching cameras retains pause and time, choosing the original restarts playback', () => {
  const ui = preview('?group=angles');
  assert.equal(ui.results.children.length,1);
  assert.equal(ui.movie.file,'new/pull/pull-720.mp4');
  ui.movie.pause();
  ui.movie.currentTime = 1.5;
  ui.versions.children[1].click();
  assert.equal(ui.movie.file,'rear/pull/pull-720.mp4');
  assert.equal(ui.movie.paused,true);
  assert.equal(ui.movie.currentTime,1.5);
  assert.equal(ui.check.href,'rear/pull/qa-report.json');
  ui.versions.children[0].click();
  assert.equal(ui.movie.currentTime,1.5);
  ui.versions.children[2].click();
  assert.equal(ui.movie.currentTime,0);
  assert.equal(ui.movie.paused,false);
});

test('fixture list includes verified unchanged versions and switches side inspection frames', () => {
  const ui = preview('?group=decline');
  assert.equal(ui.results.children.length,2);
  assert.equal(ui.sideView.href,'audit/press.png');
  ui.versions.children[1].click();
  assert.equal(ui.sideView.hidden,true);
  ui.next.click();
  assert.equal(ui.sideView.href,'audit/curl.png');
  assert.equal(ui.check.href,'original/curl/qa-report.json');
  assert.equal(ui.movie.file,'original/curl/curl-720.mp4');
  ui.next.click();
  assert.equal(ui.movie.file,'new/press/press-720.mp4');
  ui.search.value = '无匹配结果';
  ui.search.oninput();
  assert.equal(ui.view.hidden,true);
  assert.equal(ui.movie.paused,true);
});
