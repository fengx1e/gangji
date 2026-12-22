// Optional end-to-end regression. Requires Playwright and a local Chrome.
const { chromium } = require('playwright');
const { pathToFileURL } = require('node:url');
const { resolve } = require('node:path');
const assert = require('node:assert/strict');
const { execFileSync } = require('node:child_process');

// Optionally read the resources directly from a built HAP. No phone or signing keys are needed.
function phoneAssets(hap) {
  if (!hap) return name => ({path:resolve(__dirname, '../entry/src/main/resources/rawfile/phone', name)});
  const read = name => execFileSync('tar', ['-xOf',resolve(hap),name], { maxBuffer:16*1024*1024 });
  const { app, module } = JSON.parse(read('module.json').toString());
  assert.equal(app.bundleName,'com.strengthvela.laiyingde');
  assert.deepEqual(module.deviceTypes,['phone']);
  assert.deepEqual(module.requestPermissions || [],[]);
  const api = JSON.parse(read('pack.info').toString()).summary.modules[0].apiVersion;
  assert.equal(api.compatible,12);
  assert.ok(read('ets/modules.abc').length);
  const mime = { html:'text/html',css:'text/css',js:'text/javascript',webp:'image/webp' };
  return name => ({body:read('resources/rawfile/phone/'+name), contentType:mime[name.split('.').pop()]+'; charset=utf-8'});
}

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
    const snapshot = () => page.evaluate(() => JSON.parse(localStorage.getItem('laiyingde.browser.demo.v1')));
    const watch = name => page.locator('#face').getByRole('button',{name,exact:true}).click();
    await page.goto(pathToFileURL(resolve(out,'LaiYingDe-Demo.html')).href);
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
    await page.waitForFunction(() => JSON.parse(localStorage.getItem('laiyingde.browser.demo.v1')).history.length === 1);
    await page.reload();
    await tap('startBlank');
    await tap('openFinish');
    await tap('openDiscard');
    await tap('doDiscard');
    await page.reload();
    for (const tab of ['library','history','profile','train'])
      await phone.locator('[data-tab="'+tab+'"]').click();
    assert.equal((await snapshot()).history.length,1);
    // Test the actual staged resources with a stand-in for the native file bridge.
    // HTTPS mocks a local resource origin so Chromium enforces the production CSP.
    const assets = phoneAssets(process.argv[2]);
    const packaged = await browser.newPage({viewport:{width:390,height:840}});
    packaged.on('pageerror', error => errors.push(error.message));
    packaged.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
    packaged.setDefaultTimeout(4500);
    await packaged.addInitScript(() => {
      window.LaiyingdeDisk = {
        syncNotice: (...args) => { window.latestNotice = args; },
        read: () => localStorage.getItem('sandbox') || '',
        commit: value => { localStorage.setItem('sandbox',value); return true; }
      };
    });
    await packaged.route('**/*', route => {
      const uri = new URL(route.request().url());
      if (uri.hostname !== 'local.invalid' || !/^\/(?:[\w.-]+\.(?:html|js|css)|motions\/[a-z0-9_-]+\.webp)$/.test(uri.pathname)) {
        errors.push(uri.href);
        return route.abort();
      }
      return route.fulfill(assets(uri.pathname.slice(1)));
    });
    await packaged.goto('https://local.invalid/phone.html');
    await packaged.locator('[data-guide=exit]').click();
    await packaged.waitForFunction(()=>JSON.parse(localStorage.sandbox).personal.tools.tutorial.seen);
    await packaged.reload();
    assert.equal(await packaged.locator('#walkthrough').count(),0);
    const plan = await packaged.evaluate(() => LaiyingdeShare.encode({
      name:'推举练习', restSeconds:30, moves:[{ key:'ex_0025', name:'推举', sets:[[0,150,8,0]] }]
    }, () => null));
    const paste = async text => {
      await packaged.locator('[data-act=openCreate]').click();
      await packaged.locator('[data-cmd=readClipboard]').click();
      await packaged.locator('#plan-text').fill(text);
      await packaged.locator('[data-act=previewPlan]').click();
    };
    await paste('不完整的计划');
    await packaged.getByText('无法导入').waitFor();
    assert.equal(await packaged.evaluate(() => strengthBack()),true);
    await paste(plan);
    await packaged.locator('[data-act=importPlan]').click();
    await packaged.reload();
    assert.equal(await packaged.locator('[data-act=startTpl]').count(),4);
    await packaged.setViewportSize({width:360,height:740});
    await packaged.locator('[data-tab=profile]').click();
    await packaged.locator('[data-form=profile] input[data-metric=weight]').fill('72.5');
    await packaged.locator('[data-form=profile] button[type=submit]').click();
    assert.equal(await packaged.evaluate(() => JSON.parse(localStorage.sandbox).personal.latest.weight),72.5);
    assert.equal(await packaged.evaluate(() => strengthBack()),true);
    await packaged.locator('[data-act=startTpl]').first().click();
    assert.deepEqual(await packaged.evaluate(() => latestNotice),[0,20,0,true]);
    for (const [field, number] of [['weight','52.5'],['reps','8']]) {
      await packaged.locator('[data-act=openPad][data-id="1"][data-field="'+field+'"]').click();
      for (const digit of number) await packaged.locator('[data-act=padKey][data-val="'+digit+'"]').click();
      await packaged.locator('[data-act=padCommit]').click();
    }
    await packaged.locator('[data-act=toggleDone]').first().click();
    await packaged.reload();
    await packaged.locator('[data-act=toggleDone].checked').first().waitFor();
    assert.deepEqual(await packaged.evaluate(() => JSON.parse(localStorage.sandbox).workout.moves[0].sets[0]),[1,525,8,1]);
    assert.equal(await packaged.locator('[data-cmd=reconnect]').isVisible(),false);
    const deadline = await packaged.evaluate(() => JSON.parse(localStorage.sandbox).workout.restUntil);
    assert.deepEqual(await packaged.evaluate(() => latestNotice),[1,20,deadline,false]);
    await packaged.evaluate(() => { LaiyingdeDisk.commit = () => false; });
    const finish = async () => {
      await packaged.locator('[data-act=openFinish]').click();
      await packaged.locator('[data-act=doFinish][data-upd="0"]').click();
    };
    await finish();
    await packaged.getByText('写入失败，已保留上次记录').waitFor();
    assert.deepEqual(await packaged.evaluate(() => latestNotice),[1,20,deadline,false]);
    await packaged.locator('[data-act=toggleDone].checked').first().waitFor();
    await packaged.reload();
    await finish();
    assert.deepEqual(await packaged.evaluate(() => latestNotice),[-1,0,0,false]);
    await packaged.reload();
    assert.equal(await packaged.evaluate(() => JSON.parse(localStorage.sandbox).history.length),1);
    await packaged.locator('[data-tab=library]').click();
    await packaged.locator('.gym-selector').click();
    await packaged.locator('#gym-name').fill('测试场地');
    await packaged.locator('.gear-grid input[value=db]').check();
    await packaged.locator('.gear-grid input[value=incline]').check();
    await packaged.locator('[data-gym=save]').click();
    await packaged.locator('#lib-search').fill('杠铃卧推');
    assert.match(await packaged.innerText('#lib-right'), /当前场地没有匹配动作/);
    await packaged.locator('#lib-search').fill('哑铃卧推');
    assert.match(await packaged.innerText('#lib-right'), /哑铃卧推/);
    await packaged.reload();
    await packaged.locator('[data-tab=history]').click();
    await packaged.locator('[data-ref=reports]').click();
    await packaged.locator('[data-act=openReview]').click();
    await packaged.locator('[data-range=week]').click();
    await packaged.locator('#review-next').click();
    const prompt = await packaged.inputValue('#review-text');
    assert.match(prompt,/52\.5kg×8次/);
    assert.match(prompt,/哑铃、可调上斜凳/);
    assert.doesNotMatch(prompt,/测试场地|72\.5kg/);
    await packaged.locator('#review-back').click();
    await packaged.locator('[data-metric-key=weight]').check();
    await packaged.locator('#review-next').click();
    assert.match(await packaged.inputValue('#review-text'),/体重 72\.5kg/);
    await packaged.unrouteAll();
    await packaged.goto(pathToFileURL(resolve(out,'LaiYingDe-Phone.html')).href);
    await packaged.locator('[data-guide=exit]').click();
    await packaged.locator('[data-act=startTpl]').first().waitFor();
    assert.equal(await packaged.locator('iframe').count(),0);
    await packaged.screenshot({path:resolve(out,'phone.png')});
    await packaged.locator('[data-act=startTpl]').first().click();
    await packaged.locator('[data-act=toggleDone]').first().click();
    await packaged.reload();
    await packaged.locator('[data-act=toggleDone].checked').first().waitFor();
    await packaged.screenshot({path:resolve(out,'phone-rest.png')});
    assert.deepEqual(errors,[]);
    console.log('Phone UI checks passed using ' + (process.argv[2] ? 'HAP resources' : 'staged resources') +
      ' with a simulated file bridge. Offline preview checks passed.');
  } finally { await browser.close(); }
})().catch(e => { console.error(e); process.exitCode=1; });
