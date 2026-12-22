// Run after staging the phone with harmony/prepare.mjs. Only local files and synthetic data.
const {chromium} = require('playwright');
const assert = require('node:assert/strict');
const {resolve} = require('node:path');
const {pathToFileURL} = require('node:url');
const fs = require('node:fs');

(async () => {
  const browser = await chromium.launch({channel:'chrome'});
  try {
    for (const platform of ['HarmonyOS','Android']) {
      const p = await browser.newPage({viewport:{width:platform==='Android'?360:390,height:780},
        colorScheme:platform==='Android'?'dark':'light',reducedMotion:'reduce'});
      const errors = [];
      p.on('pageerror',e => errors.push(e.message));
      p.on('request',r => { if (/^https?:/.test(r.url())) errors.push(r.url()); });
      p.setDefaultTimeout(5000);
      await p.addInitScript(() => {
        window.opened = [];
        window.LaiyingdeDisk = {read:()=>'',commit:()=>true,syncNotice:()=>{},
          openFeedback:url=>window.opened.push(url)};
      });
      await p.goto(pathToFileURL(resolve('harmony/entry/src/main/resources/rawfile/phone/phone.html')).href);
      const tap = selector => p.locator(selector).first().click();
      const tool = key => tap('[data-tool="'+key+'"]');
      const snap = name => p.screenshot({path:'build/feedback-'+platform+'-'+name+'.png'});
      await tap('[data-guide=exit]');
      if (platform==='Android') await p.evaluate(() => {
        LaiyingdeTools.model().app = {version:'0.6.0',android:'16',sdk:36};
        Strength.send = raw => { const cmd=JSON.parse(raw); if(cmd.action==='source') opened.push(cmd.url); };
      });
      await tap('[data-tab=profile]');
      await tap('[data-act=openAbout]');
      await snap('about');
      const check = async (category,key) => {
        const box = p.locator('#t-diag');
        assert.equal(await box.isChecked(),false);
        let address = await p.inputValue('#t-address');
        assert.equal(new URL(address).searchParams.has('prefill_诊断摘要'),false);
        if (category==='问题反馈') {
          await box.check();
          const withCounts=await p.inputValue('#t-address');
          const summary=new URL(withCounts).searchParams.get('prefill_诊断摘要');
          assert.equal(summary,await p.locator('.feedback-counts').innerText());
          assert.equal(summary,'界面异常 × 2 · 写入失败 × 1');
          assert.doesNotMatch(decodeURIComponent(withCounts),/PRIVATE|2026-|23:59|令牌|备份异常/);
          await box.uncheck();
          assert.equal(await p.inputValue('#t-address'),address);
          await box.check();
          address=withCounts;
        }
        const url = new URL(address);
        assert.match(url.origin+url.pathname,/^https:\/\/[a-z0-9]+\.feishu\.cn\/share\/base\/shr\w+$/);
        for (const file of ['android/src/main/java/com/strengthvela/training/MainActivity.java',
          'harmony/entry/src/main/ets/pages/Index.ets']) {
          assert.ok(fs.readFileSync(file,'utf8').includes(url.origin+url.pathname+'?prefill_'));
        }
        assert.equal(url.searchParams.get('prefill_平台'),platform);
        assert.equal(url.searchParams.get('prefill_反馈类型'),category);
        assert.match(url.searchParams.get('prefill_应用版本'),/^\d+\.\d+/);
        if (key) {
          assert.equal(url.searchParams.get('prefill_动作编号'),key);
          assert.ok(url.searchParams.get('prefill_动作名称'));
        } else assert.equal([...url.searchParams].length,category==='问题反馈'?4:3);
        assert.equal(await p.evaluate(()=>opened.length),0);
        await tap('#t-ok');
        assert.deepEqual(await p.evaluate(()=>opened.splice(0)),[address]);
        assert.equal(await box.isChecked(),false);
        assert.ok(!new URL(await p.inputValue('#t-address')).searchParams.has('prefill_诊断摘要'));
        await tool('close');
        return url;
      };
      if (platform==='HarmonyOS') {
        const line=await p.evaluate(()=>{
          Strength.send(JSON.stringify({action:'uiError',message:'PRIVATE'}));
          return LaiyingdeTools.model().logs[0];
        });
        assert.match(line,/手机界面错误$/);
        assert.doesNotMatch(line,/PRIVATE/);
      }
      await p.evaluate(() => {
        LaiyingdeTools.model().logs=[
          '2026-12-21 23:59:58  手机界面错误 · PRIVATE_1', '手机界面错误 · 令牌 PRIVATE_2',
          '23:59:59  写入失败', ...Array(17).fill('PRIVATE 训练写入失败'), '恢复备份失败 · PRIVATE'
        ];
      });
      for (const [id,title] of [['bug','问题反馈'],['idea','功能建议'],['gear','动作与器械纠错']]) {
        await tool('community');
        if (id==='bug') await snap('menu');
        await tap('[data-tool=feedback][data-ref="'+id+'"]');
        await check(title);
      }
      await tool('community');
      await tool('publicIssue');
      assert.equal(await p.locator('#t-diag').count(),0);
      await tap('#t-ok');
      assert.deepEqual(await p.evaluate(()=>opened.splice(0)),['https://github.com/fengx1e/laiyingde/issues/new']);
      await tool('close');
      await tap('[data-tab=library]');
      const key='lyd_0002';
      await p.fill('#lib-search', await p.evaluate(k=>LaiyingdeTools.ctx.resolve(k).n,key));
      await tap('#lib-right [data-key="'+key+'"]');
      const swap=p.locator('#overlay [data-act=motionType][aria-pressed=false]');
      let expected;
      if (await swap.count()) {
        expected=await swap.innerText();
        await swap.click();
      } else assert.ok(!process.env.LAIYINGDE_MOTION_ASSETS);
      await snap('detail');
      await tool('correctMotion');
      await snap('motion');
      const link=await check('动作与器械纠错',key);
      if (expected) assert.equal(link.searchParams.get('prefill_演示机型'),expected);
      assert.ok(await p.locator('#overlay [data-tool=correctMotion]').isVisible());
      await p.setViewportSize({width:320,height:600});
      await p.evaluate(() => { LaiyingdeLang.set('en'); LaiyingdeTools.model().logs=[]; });
      await tool('correctMotion');
      await p.getByText('Include diagnostic summary',{exact:true}).waitFor();
      assert.equal(await p.locator('.feedback-counts').innerText(),'No recognized errors');
      assert.equal(await p.locator('.sheet-body').last().evaluate(e=>e.scrollWidth>e.clientWidth),false);
      await snap('small');
      assert.deepEqual(errors,[]);
      console.log(platform,'feedback passed',expected||'no variant pack');
      await p.close();
    }
  } finally { await browser.close(); }
})().catch(e=>{ console.error(e); process.exitCode=1; });
