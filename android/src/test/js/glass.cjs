// Run with Node, Playwright and local Chrome. All frames use synthetic data.
const assert = require('node:assert/strict');
const { chromium } = require('playwright');
const { pathToFileURL } = require('node:url');
const { resolve } = require('node:path');

(async () => {
  const browser = await chromium.launch({channel:'chrome', headless:true});
  try {
    const page = await browser.newPage({viewport:{width:390,height:844}, hasTouch:true});
    const errors = [];
    page.on('pageerror', e => errors.push(e.message));
    page.setDefaultTimeout(3500);
    await page.goto(pathToFileURL(resolve(__dirname, '../../main/assets/phone.html')).href);
    const first = sel => page.locator(sel).first();
    const click = sel => first(sel).click();
    async function aligned(selector) {
      await first(selector).waitFor();
      await page.waitForFunction(sel => {
        const track = document.querySelector(sel);
        const a = track.querySelector('button[aria-pressed=true]')?.getBoundingClientRect();
        const lens = track.querySelector('.glass-lens');
        const b = lens?.getBoundingClientRect();
        return a && b && a.width && !lens.getAnimations().length &&
          ['left','top','width','height'].every(k => Math.abs(a[k]-b[k]) < .1);
      }, selector);
      const corners = await first(selector).evaluate(bar => {
        const lens = bar.querySelector('.glass-lens');
        const style = getComputedStyle(bar);
        const inset = parseFloat(style.paddingTop) + parseFloat(style.borderTopWidth);
        // Browsers clamp a uniform pill radius to half the shorter side.
        function radius(el) {
          const r = el.getBoundingClientRect();
          return Math.min(parseFloat(getComputedStyle(el).borderTopLeftRadius), r.width / 2, r.height / 2);
        }
        return { inset, diff: radius(bar) - radius(lens), padding: style.padding };
      });
      assert.ok(Math.abs(corners.diff - corners.inset) < .1, selector + JSON.stringify(corners));
      assert.ok(!corners.padding.includes(' '), selector + ' needs the same inset on both axes');
    }
    async function checkEnd(selector, end) {
      await aligned(selector);
      const gaps = await first(selector).evaluate(bar => {
        const outer = bar.getBoundingClientRect();
        const inner = bar.querySelector('.glass-lens').getBoundingClientRect();
        return { left:inner.left - outer.left, right:outer.right - inner.right,
          top:inner.top - outer.top, bottom:outer.bottom - inner.bottom };
      });
      const edges = end === 'left' || end === 'right' ? ['top', 'bottom'] : ['left', 'right'];
      for (const edge of edges) assert.ok(Math.abs(gaps[end] - gaps[edge]) < .1, selector + JSON.stringify(gaps));
    }
    const input = await page.context().newCDPSession(page);
    async function swipe(from, to, cancel = false) {
      const a = await first(from).boundingBox(), b = await first(to).boundingBox();
      const touch = (type, t) => input.send('Input.dispatchTouchEvent', {type, touchPoints: t == null ? [] : [{
        x:(1-t)*(a.x+a.width/2)+t*(b.x+b.width/2), y:(1-t)*(a.y+a.height/2)+t*(b.y+b.height/2)
      }]});
      await touch('touchStart', 0);
      for (let i=1; i<=8; i++) await touch('touchMove', i/8);
      await touch(cancel ? 'touchCancel' : 'touchEnd');
    }
    await checkEnd('.tab-bar', 'left');
    const selection = first('.tab-bar .glass-lens');
    const resting = await selection.evaluate(el => {
      const s = getComputedStyle(el);
      return [s.backgroundImage, s.boxShadow, s.borderTopWidth, s.backgroundColor];
    });
    assert.deepEqual(resting.slice(0,3), ['none','none','0px']);
    await first('[data-tab=train]').hover();
    await page.mouse.down();
    await page.waitForFunction(color =>
      getComputedStyle(document.querySelector('.tab-bar .glass-lens')).backgroundColor !== color, resting[3]);
    await page.mouse.up();
    await page.waitForFunction(color =>
      getComputedStyle(document.querySelector('.tab-bar .glass-lens')).backgroundColor === color, resting[3]);
    await swipe('[data-tab=train]', '[data-tab=profile]', true);
    await aligned('.tab-bar');
    assert.equal(await first('.tab-btn.active').getAttribute('data-tab'), 'train');
    await swipe('[data-tab=train]', '[data-tab=library]');
    await checkEnd('.muscle-rail', 'top');
    await checkEnd('.equip-index', 'top');
    await swipe('[data-part=全部]', '[data-part=背部]');
    await aligned('.muscle-rail');
    assert.equal(await first('.rail-btn.active').innerText(), '背部');
    await swipe('.equip-mark', '.equip-mark[data-equip=自重]');
    await aligned('.equip-index');
    assert.equal(await first('.equip-mark.on').getAttribute('data-equip'), '自重');
    await click('[data-part=有氧]');
    await checkEnd('.muscle-rail', 'bottom');
    await click('[data-part=全部]');
    await click('[data-act=newCustomEx]');
    await click('[data-act=customPart][data-val=手臂]');
    await aligned('.custom-seg');
    await click('button[data-act=closeOverlay]');
    await click('[data-tab=history]');
    await click('[data-ref=muscles]');
    await aligned('[data-target=record]');
    assert.equal(await first('.ins-seg').evaluate(el => getComputedStyle(el).backdropFilter), 'none');
    await click('[data-ref=progress]');
    assert.ok(await page.evaluate(() => document.querySelector('.ins-seg .glass-lens').getAnimations().length));
    await aligned('[data-target=record]');
    await page.emulateMedia({ reducedMotion:'reduce' });
    await click('[data-ref=reports]');
    assert.equal(await page.evaluate(() => document.querySelector('.ins-seg .glass-lens').getAnimations().length), 0);
    await aligned('[data-target=record]');
    await page.setViewportSize({width:320,height:640});
    await aligned('.tab-bar');
    await page.evaluate(() => strengthUpdate({workout:null,history:[],templates:[],personal:{fields:['bodyFat','waist']}}));
    await click('[data-tab=profile]');
    await checkEnd('.tab-bar', 'right');
    await aligned('.name-sex-row .ins-seg');
    await click('[data-act=openMeasurements]');
    await page.emulateMedia({reducedMotion:'no-preference'});
    const metric = key => '[data-act=bodyMetric][data-key='+key+']';
    const lens = await first('.trend-filters .glass-lens').elementHandle();
    await click(metric('waist'));
    assert.ok(await lens.evaluate(el => el.isConnected && el.getAnimations().length));
    await checkEnd('.trend-filters','right');
    await swipe(metric('waist'),metric('weight'));
    await checkEnd('.trend-filters','left');
    assert.equal(await first('.trend-filters [aria-pressed=true]').getAttribute('data-key'),'weight');
    await page.evaluate(() => strengthUpdate({workout:null,history:[],templates:[],
      personal:{fields:['bodyFat','waist','arm','hip','thigh','chest','skeletalMuscle']}}));
    await aligned('.trend-filters');
    await swipe(metric('weight'),metric('hip'),true);
    await aligned('.trend-filters');
    assert.equal(await first('.trend-filters [aria-pressed=true]').getAttribute('data-key'),'weight');
    await swipe(metric('weight'),metric('hip'));
    await aligned('.trend-filters');
    assert.equal(await first('.trend-filters [aria-pressed=true]').getAttribute('data-key'),'hip');
    await page.emulateMedia({reducedMotion:'reduce'});
    await page.evaluate(() => {
      const moves = [
        {key:'dumbbell-bench-press',name:'哑铃卧推',sets:[[1,100,8,0]]},
        {key:'timeTest',name:'计时',log:'time',sets:[[2,0,45,0]]},
        {key:'distTest',name:'距离',log:'distance_time',sets:[[3,0,60,0]]}
      ];
      strengthUpdate({workout:{epoch:'phone',session:'sample',rev:1,name:'训练',startedAt:Date.now(),
        endedAt:0,selected:1,restSeconds:90,restUntil:0,moves,marks:{},kept:[],notes:{}},
        history:[],templates:[],personal:{},logs:[],online:false});
    });
    await click('[data-act=openPicker][data-mode=replace]');
    await click('[data-act=pickEquip][data-equip=其他]');
    await aligned('.replace-chips');
    await click('[data-act=pickToggleAll]');
    await click('#overlay [data-part=下肢]');
    await aligned('#overlay .muscle-rail');
    await checkEnd('#overlay .equip-index', 'top');
    await click('button[data-act=closeOverlay]');
    await click('[data-act=openRestSetting]');
    await aligned('.rest-grid');
    await click('button[data-act=closeOverlay]');
    await click('[data-act=openMoveMenu]');
    await aligned('.move-menu-opts');
    await click('button[data-act=closeOverlay]');
    await click('[data-act=timerOpen]');
    await aligned('.inline-timer-modes');
    await click('[data-act=openPad][data-field=distance]');
    await aligned('.keypad-unit-seg');
    assert.deepEqual(errors, []);
    console.log('Glass controls passed: surface, press, touch, cancellation, remount, reduced motion and all 11 layouts.');
  } finally { await browser.close(); }
})().catch(e => { console.error(e); process.exitCode = 1; });
