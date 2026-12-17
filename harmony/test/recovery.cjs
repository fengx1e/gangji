// Physical pointer hit-tests on the two SVG bodies plus the existing training bridge.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const {pathToFileURL}=require('node:url');
const {resolve}=require('node:path');
(async()=>{
  const browser=await chromium.launch({channel:'chrome'});
  try{
    const p=await browser.newPage({viewport:{width:390,height:844},hasTouch:true,reducedMotion:'reduce'});
    p.setDefaultTimeout(4000);
    const errors=[];
    p.on('pageerror',e=>{errors.push(e.message);console.error(e)});
    const tap=s=>p.locator(s).first().tap(),tab=id=>tap('[data-tab="'+id+'"]'),
      records=async(mode='muscles')=>{await tab('history');await tap('[data-tool=analysisMode][data-ref='+mode+']');};
    const tool=id=>tap('[data-tool="'+id+'"]');
    const shoot=name=>p.screenshot({path:'build/'+name+'.png'});
    async function hit(key){
      const pt=await p.locator('path[data-ref="'+key+'"]').first().evaluate(path=>{
        const b=path.getBoundingClientRect();
        for(let x=Math.ceil(b.left);x<b.right;x+=2)for(let y=Math.ceil(b.top);y<b.bottom;y+=2){
          if([[0,0],[-2,0],[2,0],[0,2],[0,-2]].every(([a,c])=>document.elementFromPoint(x+a,y+c)===path))return {x,y};
        }
      });
      assert.ok(pt,key+' needs an accessible touch area');
      await p.touchscreen.tap(pt.x,pt.y);
      await p.waitForSelector('path[data-ref="'+key+'"][aria-pressed=true]');
    }
    await p.goto(pathToFileURL(resolve('build/Gangji-Experience.html')).href);
    await records();
    assert.equal(await p.locator('.rm-body').count(),2);
    assert.equal(await p.locator('nav.tab-bar button').count(),4);
    assert.equal(await p.locator('.tab-btn.active').innerText(),'记录');
    assert.deepEqual(await p.locator('[data-tool=analysisMode]').allInnerTexts(),['日历','肌群','进度','复盘']);
    await shoot('muscle-recovery');
    for(const sex of ['male','female']){
      if(sex==='female'){
        await tab('profile');await tap('[data-sex=female]');await records();
        assert.match(await p.locator('.rm-body').first().getAttribute('viewBox'),/^40 /);
      }
      await hit('upper-back');
      assert.match(await p.locator('.rm-selected-name').innerText(),/上背/);
      await hit('quadriceps');
      assert.match(await p.locator('.rm-selected-name').innerText(),/股四头/);
      await hit('chest');
      assert.equal(await p.locator('.rm-ex').first().getAttribute('data-ref'),'barbell-bench-press');
    }
    await shoot('muscle-detail');
    await tool('related');await p.selectOption('#t-exerciseRole','helper');
    assert.ok(await p.locator('.rm-results .rm-ex').count()>0);
    assert.equal(await p.locator('.rm-results .rm-role.primary').count(),0);
    await p.selectOption('#t-exerciseRole','primary');
    await p.fill('#t-exerciseQuery','杠铃卧推');
    await tap('.rm-results [data-ref=barbell-bench-press]');
    assert.match(await p.locator('#overlay .sheet-title').innerText(),/杠铃卧推/);
    await tap('[data-act=addFromDetail]');
    await tap('[data-act=minimizeActive]');await records();
    await tap('[data-act=openGyms]');await tap('[data-gym="use:g_sample_free"]');
    await p.waitForFunction(()=>document.querySelector('.gym-selector')?.innerText.includes('出差'));
    assert.ok(await p.evaluate(()=>[...document.querySelectorAll('.rm-ex')].every(b=>
      GangjiGyms.requirements.get(b.dataset.ref).length===0)));
    await tool('muscleList');assert.equal(await p.locator('.rm-pick').count(),17);
    await tap('button[data-ref=gluteal]');await tool('targetMuscle');
    await p.selectOption('#t-feel','疲劳');await p.fill('#t-high','12');await tap('#t-ok');
    await p.waitForFunction(()=>document.querySelector('.rm-focus')?.innerText.includes('疲劳'));
    await tap('.rm-ex');await tap('[data-act=addFromDetail]');
    await p.waitForFunction(()=>JSON.parse(localStorage.getItem('gangji.browser.experience.v1')).workout.moves.length===2);
    await tap('[data-act=minimizeActive]');await records();await tap('[data-tool=analysisMode][data-ref=progress]');
    await p.waitForSelector('.rm-panel svg');await shoot('training-progress');
    await tap('[data-act=insPeriod][data-kind=year]');
    assert.match(await p.locator('.ins-tiles').innerText(),/42/);
    await tap('[data-ref=reports]');
    assert.ok(await p.locator('.ins-mchip[data-act=insReport]').count());
    await tap('.ins-mchip[data-act=insReport]');
    await tap('[data-act=insBack]');
    assert.ok(await p.locator('[data-act=openReview]').isVisible());
    await tap('[data-ref=progress]');
    await tap('.rm-day:not(.shade-0)');
    assert.equal(await p.locator('.tab-btn.active').getAttribute('data-tab'),'history');
    assert.ok(await p.locator('[data-act=historyDetail]').count());
    for(const [width,height] of [[320,640],[430,932]]){
      await p.setViewportSize({width,height});await records();
      await tap('[data-ref=muscles]');
      assert.ok(await p.evaluate(()=>[...document.querySelectorAll('.rm-body,.rm-page,.tab-btn,.rm-focus')].every(e=>
        e.getBoundingClientRect().right<=innerWidth+.5&&e.scrollWidth<=e.clientWidth+1)));
    }
    assert.deepEqual(errors,[]);
    console.log('Both muscle maps, filters, exercise details, add/start, saved goals and progress navigation passed.');
  }finally{await browser.close();}
})();
