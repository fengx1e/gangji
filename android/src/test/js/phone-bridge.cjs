// Optional browser check for Android's WebView messages. No device or user data.
const assert = require('node:assert/strict');
const { chromium } = require('playwright');
const { pathToFileURL } = require('node:url');
const { resolve } = require('node:path');

(async () => {
  const browser = await chromium.launch({channel:'chrome', headless:true});
  try {
    const page = await browser.newPage({viewport:{width:390,height:840}});
    const errors = [];
    page.on('pageerror', e => errors.push(e.message));
    page.setDefaultTimeout(4000);
    await page.addInitScript(() => {
      window.Strength = {send(){},ready(){}};
    });
    await page.goto(pathToFileURL(resolve(__dirname,'../../main/assets/phone.html')).href);
    await page.evaluate(() => {
      const now = Date.now();
      const group = {key:'barbell-bench-press', name:'杠铃卧推', sets:[[1,600,8,0],[2,600,8,0]]};
      window.sample = {epoch:'boot',session:'current',rev:2,name:'推日',startedAt:now,endedAt:0,
        selected:1,restSeconds:90,restUntil:0,moves:[group],marks:{},kept:[],notes:{}};
      const history = Array.from({length:2000},(_,i) => ({ ...sample, session:'old-'+i,
        startedAt:now-(i+1)*86400000,endedAt:now-(i+1)*86400000+3000000,
        moves:[{...group,key:'ex_0025',sets:[[1,600,8,1]]}]}));
      window.reads = 0;
      const build = LaiyingdeStats.comparisonBase;
      LaiyingdeStats.comparisonBase = (...args) => { window.reads++; return build(...args); };
      strengthUpdate({workout:sample,history,templates:[],personal:{},logs:[],online:false,status:'off'});
    });
    await page.locator('.ex-vs').first().waitFor();
    assert.match(await page.locator('.ex-vs').first().innerText(), /480/);
    await page.locator('[data-act=openPad]').first().click();
    const stable = await page.evaluate(() => {
      const child = document.querySelector('#overlay').firstElementChild;
      strengthPatch({status:'on',online:true,hasNode:true});
      return !!child && child === document.querySelector('#overlay').firstElementChild;
    });
    assert.ok(stable);
    await page.evaluate(() => {
      strengthBack();
      const next = structuredClone(sample);
      next.rev = 3;
      next.selected = 2;
      next.moves[0].sets[0][3] = 1;
      strengthPatch({workout:next});
      strengthPatch({workout:sample}); // stale
    });
    assert.equal(await page.locator('[data-act=toggleDone].checked').count(),1);
    assert.equal(await page.evaluate(() => window.reads),1);
    assert.deepEqual(errors,[]);
    console.log('Android bridge: 2000 records, mapped previous volume, keypad, connection, stale patch and cache passed.');
  } finally { await browser.close(); }
})().catch(e => { console.error(e); process.exitCode = 1; });
