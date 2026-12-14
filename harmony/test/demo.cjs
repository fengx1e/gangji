// Optional end-to-end regression. Requires Playwright and a local Chrome.
const { chromium } = require('playwright');
const { pathToFileURL } = require('node:url');
const { resolve } = require('node:path');
const assert = require('node:assert/strict');

(async () => {
  const browser = await chromium.launch({channel: 'chrome', headless: true});
  try {
    const page = await browser.newPage({viewport:{width:1060,height:888}});
    const errors = [];
    page.on('pageerror', e => errors.push(e.message));
    page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
    page.on('request', r => { if (/^https?:/.test(r.url())) errors.push('Network request'); });
    page.setDefaultTimeout(4500);
    const out = resolve(__dirname, '../../build');
    const phone = page.frameLocator('iframe');
    const tap = act => phone.locator('[data-act="' + act + '"]').first().click();
    const snapshot = () => page.evaluate(() => JSON.parse(localStorage.getItem('gangji.browser.demo.v1')));
    const watch = name => page.locator('#face').getByRole('button',{name,exact:true}).click();
    await page.goto(pathToFileURL(resolve(out,'Gangji-Demo.html')).href);
    await phone.locator('[data-act=startTpl]').first().waitFor();
    assert.equal(await phone.locator('[data-act=startTpl]').count(),3);
    await watch('开始体验');
    await watch('45 kg');
    await watch('+');
    await watch('确定');
    await watch('10 次');
    await watch('−');
    await watch('确定');
    assert.deepEqual((await snapshot()).workout.moves[0].sets[0],[1,455,9,0]);
    await page.screenshot({path:resolve(out,'round.png')});
    await watch('完成组');
    const end = (await snapshot()).workout.restUntil;
    await page.reload();
    await watch('+10');
    assert.equal((await snapshot()).workout.restUntil,end+10000);
    await page.selectOption('#models',{index:2});
    await page.screenshot({path:resolve(out,'fit.png')});
    await phone.locator('[data-act=restDelta][data-val="0"]').click();
    await watch('完成组');
    await watch('跳过');
    await phone.locator('[data-act=toggleDone][data-id="3"]').click();
    await watch('跳过');
    for (let i=0; i<5; ++i) {
      await page.selectOption('#models',{index:i});
      await page.locator('#face').getByText('完成组').waitFor();
      assert.ok(await page.locator('#face').evaluate(face =>
        Array.from(face.querySelectorAll('button')).every(b => {
          const r = b.getBoundingClientRect();
          return document.elementFromPoint(r.x+r.width/2,r.y+r.height/2) === b;
        })));
    }
    await tap('openFinish');
    await phone.locator('[data-act=doFinish][data-upd="0"]').click();
    await page.waitForFunction(() => JSON.parse(localStorage.getItem('gangji.browser.demo.v1')).history.length === 1);
    await page.reload();
    await tap('startBlank');
    await tap('openDiscard');
    await tap('doDiscard');
    await page.reload();
    for (const tab of ['library','history','profile','train'])
      await phone.locator('[data-tab="'+tab+'"]').click();
    assert.equal((await snapshot()).history.length,1);
    // Test the actual staged resources with a stand-in for the native file bridge.
    // HTTPS mocks a local resource origin so Chromium enforces the production CSP.
    const packaged = await browser.newPage({viewport:{width:390,height:840}});
    packaged.on('pageerror', error => errors.push(error.message));
    packaged.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
    packaged.setDefaultTimeout(4500);
    await packaged.addInitScript(() => {
      window.GangjiDisk = {
        read: () => localStorage.getItem('sandbox') || '',
        commit: value => { localStorage.setItem('sandbox',value); return true; }
      };
    });
    await packaged.route('**/*', route => {
      const uri = new URL(route.request().url());
      if (uri.hostname !== 'local.invalid' || !/^\/[\w.-]+\.(html|js|css)$/.test(uri.pathname)) {
        errors.push(uri.href);
        return route.abort();
      }
      return route.fulfill({path:resolve(__dirname, '../entry/src/main/resources/rawfile/phone',uri.pathname.slice(1))});
    });
    await packaged.goto('https://local.invalid/phone.html');
    await packaged.locator('[data-act=startTpl]').first().click();
    await packaged.locator('[data-act=toggleDone]').first().click();
    await packaged.reload();
    await packaged.locator('[data-act=toggleDone].checked').first().waitFor();
    assert.equal(await packaged.locator('[data-cmd=reconnect]').isVisible(),false);
    assert.deepEqual(errors,[]);
    console.log('Desktop phone + five watch previews, restart, save, discard, four tabs and offline check passed.');
  } finally { await browser.close(); }
})().catch(e => { console.error(e); process.exitCode=1; });
