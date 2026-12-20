// Offline, synthetic controller checks. The Python tests independently verify the source pixels.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import vm from 'node:vm';

const markup = readFileSync(new URL('./review_ui.html', import.meta.url), 'utf8');
const js = markup.split('<script>')[1].split('</script>')[0];

class Element {
  children = [];
  classList = {toggle() {}};
  scrollTop = 0;
  value = '';
  add(child) { this.append(child); }
  append(...els) { this.children.push(...els); }
  replaceChildren(...els) { this.children = els; }
  addEventListener() {}
  setAttribute() {}
  removeAttribute() {}
  getBoundingClientRect() { return {top:0, bottom:10}; }
  getContext() { return this; }
  fillRect() {}
  drawImage(im, x, y) { this.draw = [im.src, y / 360 * 10 + x / 360]; }
}

function preview(hash = '') {
  const ids = Object.fromEntries([...markup.matchAll(/ id="([\w-]+)"/g)].map(m => [m[1], new Element()]));
  function row(key, order, name, previous, decision, in02) {
    return {order, key, name, previous, in02, decision, number:order * 10, severity:in02?'严重':'通过',
      steps:[], qa:{frames:90, contact_mm:.2, penetration_mm:.9},
      changed:decision === '展示', focus:51, reason:'动作实测',
      a:{sheet:'a'+order, label:'旧版'}, b:{sheet:'b'+order, label:'本轮'}};
  }
  const rows = [
    row('press',1,'卧推','推胸','展示',true),
    row('hang',2,'悬垂','悬垂','保留',true),
    row('pull',3,'引体','引体','器械',false),
    row('press',4,'卧推','推胸','机型',false),
  ];
  ids.payload.textContent = JSON.stringify({
    rows,total:3,styles:{展示:'展示调整',保留:'复核保留',器械:'器械补正'},compare:'gear.html',
  });
  const document = {
    getElementById:id=>ids[id], createElement:()=>new Element(), createTextNode:x=>x,
    querySelectorAll:()=>[], addEventListener(){},
  };
  const pending = [];
  class TestImage {
    set src(value) {
      this.path=value;
      this.naturalWidth=3600;
      this.naturalHeight=3240;
      pending.push(this);
    }
    get src() { return this.path; }
  }
  vm.runInNewContext(js, {document, Image:TestImage, window:{addEventListener(){}},
    location:{hash}, URLSearchParams, Option:Element, requestAnimationFrame(){}});
  const finish=async()=>{
    for (const img of pending.splice(0).reverse()) img.onload();
    await new Promise(done=>setImmediate(done));
  };
  function change(key, value) {
    ids[key].value=value;
    (ids[key].onchange || ids[key].oninput)();
  }
  return {ids, change, finish};
}

test('a renamed dual-machine action appears only once in the rename list', async () => {
  const {ids,change,finish}=preview();
  assert.equal(ids.list.children.length,2);
  change('scope','names');
  assert.equal(ids.list.children.length,1);
  change('find','推胸');
  await finish();
  assert.equal(ids.name.textContent,'卧推');
  ids.switch.onclick();
  await finish();
  assert.equal(ids.scope.value,'variant');
  assert.equal(ids.list.children.length,1);
  assert.equal(ids.gear.href,'gear.html#key=press&variant');
  ids.switch.onclick();
  await finish();
  assert.deepEqual(ids.left.draw,['a1',0]);
  assert.deepEqual(ids.right.draw,['b1',0]);
});

test('late loads do not replace the newest pair, and both sides seek and loop together', async () => {
  const {ids,finish,change}=preview();
  ids.next.onclick();
  await finish();
  assert.deepEqual(ids.left.draw,['a2',0]);
  ids.focus.onclick();
  assert.deepEqual(ids.left.draw,['a2',50]);
  assert.deepEqual(ids.right.draw,['b2',50]);
  change('scrub','90');
  ids.forward.onclick();
  assert.deepEqual(ids.left.draw,['a2',0]);
  assert.deepEqual(ids.right.draw,['b2',0]);
  ids.back.onclick();
  assert.deepEqual(ids.right.draw,['b2',89]);
  change('find','#0010');
  await finish();
  assert.equal(ids.name.textContent,'卧推');
  change('find','missing');
  assert.equal(ids.item.hidden,true);
  ids.reset.onclick();
  assert.equal(ids.list.children.length,3);
});

test('an equipment deep link selects the variant for that key', async () => {
  const {ids,finish}=preview('#key=press&variant');
  await finish();
  assert.equal(ids.scope.value,'variant');
  assert.deepEqual(ids.left.draw,['a4',0]);
  assert.deepEqual(ids.right.draw,['b4',0]);
});
