// Run after node harmony/prepare.mjs --demo. Uses an isolated browser profile and local fixtures.
const {chromium} = require('playwright');
const assert = require('node:assert/strict');
const {pathToFileURL} = require('node:url');
const {resolve} = require('node:path');

(async () => {
  const browser = await chromium.launch({channel:'chrome'});
  try {
    const page = await browser.newPage({viewport:{width:390,height:844}});
    const errors = [];
    page.on('pageerror', error => { errors.push(error.message); console.error(error.message); });
    page.setDefaultTimeout(5500);
    const tap = s => page.locator(s).first().click();
    const shot = name => page.screenshot({path:'build/brand-'+name+'.png'});
    const toggle = '[data-act=toggleBanter]';
    const profile = '[data-tab=profile]';
    await page.goto(pathToFileURL(resolve('build/LaiYingDe-Phone.html')).href);
    await page.waitForSelector('[data-act=startTpl]');
    assert.equal(await page.title(), '来硬的');
    if (await page.locator('[data-guide=exit]').count()) await tap('[data-guide=exit]');
    assert.equal(await page.locator('.coach-line').count(),0);
    await tap(profile);
    assert.equal(await page.getAttribute(toggle,'aria-checked'),'false');
    await tap(toggle);
    await page.waitForSelector(toggle+'[aria-checked=true]');
    await page.locator(toggle).scrollIntoViewIfNeeded();
    await shot('settings');
    await page.reload();
    await page.waitForSelector('.coach-line');
    await shot('home');
    await tap('[data-act=startTpl]');
    await page.waitForSelector('#coach');
    assert.equal(await page.textContent('#coach'),'今天想练哪儿？');
    await tap('[data-act=toggleDone]');
    await page.waitForFunction(() => document.querySelector('#coach')?.textContent==='挺能干啊。');
    await page.waitForFunction(() => document.querySelector('#coach')?.textContent==='喘口气，一会儿继续。');
    await shot('rest');
    await page.evaluate(() => { const real = Date.now; Date.now = () => real()+120000; });
    await page.waitForFunction(() => document.querySelector('#coach')?.textContent==='起来，再顶一组。');
    await tap('[data-act=openFinish]');
    await page.getByText('这就不行了？').waitFor();
    await tap('[data-act=doFinish][data-upd="0"]');
    await page.getByText(/榨干了，明天见/).waitFor();
    await shot('summary');
    // Make the synthetic record yesterday's lighter lift to verify the PR line.
    await page.evaluate(() => {
      const key = 'laiyingde.browser.phone.v1';
      const state = JSON.parse(localStorage.getItem(key));
      const rec = state.history[0];
      rec.startedAt -= 86400000;
      rec.endedAt -= 86400000;
      rec.moves[0].sets[0][1] = 200;
      localStorage.setItem(key, JSON.stringify(state));
    });
    await page.reload();
    await tap('[data-act=startTpl]');
    await tap('[data-act=toggleDone]');
    await page.waitForSelector('[data-act=toggleDone].checked');
    await tap('[data-act=openFinish]');
    await tap('[data-act=doFinish][data-upd="0"]');
    await page.getByText(/今天是真的硬/).waitFor();
    await shot('record');
    await page.reload();
    await tap(profile);
    await tap(toggle);
    await page.waitForSelector(toggle+'[aria-checked=false]');
    await page.reload();
    await page.waitForSelector('[data-act=startTpl]');
    assert.equal(await page.locator('.coach-line').count(),0);
    assert.deepEqual(errors,[]);
    console.log('Banter on/off, persistence, rest and summary passed.');
  } finally { await browser.close(); }
})().catch(e=>{console.error(e); process.exitCode=1;});
