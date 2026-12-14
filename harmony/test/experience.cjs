const { chromium } = require('playwright');
const assert = require('node:assert/strict');
const { pathToFileURL } = require('node:url');
const { resolve } = require('node:path');

(async () => {
  const b = await chromium.launch({channel:'chrome'});
  try {
    const p = await b.newPage({viewport:{width:390,height:844}});
    p.setDefaultTimeout(4500);
    const errors=[];
    p.on('pageerror',e=>{errors.push(e.message);console.error(e.message)});
    p.on('request',r=>{if(/^https?:/.test(r.url()))errors.push(r.url())});
    const tap=s=>p.locator(s).first().click();
    const tab=id=>tap('[data-tab="'+id+'"]');
    const tool=id=>tap('[data-tool="'+id+'"]');
    const goto=async name=>p.goto(pathToFileURL(resolve('build/Gangji-'+name+'.html')).href);
    const mode=async(sample)=>p.waitForFunction(value=>!!window.GangjiExperience?.storage===value&&!!document.querySelector('#preview-bar'),sample);
    const normal='gangji.browser.phone.v1',demo='gangji.browser.experience.v1';
    const read=key=>p.evaluate(k=>localStorage.getItem(k),key);
    await goto('Phone');
    await mode(false);
    await tap('[data-act=startTpl]');
    await p.waitForSelector('[data-tool=extras]');
    const saved=await read(normal);
    assert.ok(JSON.parse(saved).workout.session);
    await tap('#switch-data');
    await mode(true);
    assert.equal(await read(normal),saved);
    const d=JSON.parse(await read(demo));
    assert.equal(d.history.length,42);
    assert.equal(d.personal.measurements.length,12);
    assert.equal(d.personal.gyms.items.length,3);
    assert.ok(await p.evaluate(()=>{
      const byKey=new Map(EXERCISE_LIST.map(x=>[x.k,x.n]));
      const {history,templates}=JSON.parse(localStorage.getItem('gangji.browser.experience.v1'));
      return [...history,...templates].every(w=>w.moves.every(g=>byKey.get(g.key)===g.name));
    }));
    for(const [id,match] of [[1,'47.5'],[2,'37.5']]){
      await tap('[data-tool=progress][data-ref="'+id+'"]');
      assert.ok((await p.locator('.tool-panel').innerText()).includes(match));
      await tool('close');
    }
    await tool('presets');
    assert.equal(await p.locator('[data-tool=preset]').count(),5);
    await tool('courseSources');
    assert.match(await p.locator('.tool-panel').innerText(),/41843416/);
    await tool('close');
    await tab('history');
    await tap('[data-act=calPrev]');
    const cell=p.locator('.cal-cell').filter({hasText:'5km'}).first();
    await cell.click();
    assert.match(await p.locator('[data-act=historyDetail]').first().innerText(),/5 km/);
    await tab('analysis');await tap('[data-tool=analysisMode][data-ref=progress]');assert.equal(await p.locator('.rm-day').count(),84);
    assert.equal(await p.locator('.rm-panel svg').count(),1);
    await tab('profile');assert.ok((await p.locator('#body').innerText()).includes('71.8'));
    await tab('library');
    for(const size of [[390,844],[320,640],[430,932]]){
      await p.setViewportSize({width:size[0],height:size[1]});
      await p.waitForSelector('.muscle-rail .glass-lens');
      assert.ok(await p.evaluate(()=>['.muscle-rail','.equip-index','.lib-right'].every(selector=>{
        const e=document.querySelector(selector);
        return getComputedStyle(e).scrollbarWidth==='none'&&e.getBoundingClientRect().right<=innerWidth;
      })));
    }
    for(const filter of ['time','used']){
      await tap('[data-tool=filter][data-ref="'+filter+'"]');
      await tab('train');await tap('[data-act=newTpl]');
      await tap('[data-mode=draftAdd]');
      assert.ok(await p.locator('#pick-right .lib-item').count()>=30);
      await p.reload();await tab('library');
    }
    await tap('#guide');await tool('resetSample');await Promise.all([p.waitForEvent('domcontentloaded'),tap('#t-ok')]);
    await mode(true);
    await tap('#guide');await tool('clearSample');await tap('#t-ok');
    await mode(false);
    assert.equal(await read(demo),null);
    assert.equal(await read(normal),saved);
    await goto('Experience');await mode(true);
    assert.equal(JSON.parse(await read(demo)).history.length,42);
    assert.deepEqual(errors,[]);
    console.log('Preview isolation, history, suggestions, course sources, library and switching passed.');
  } finally {await b.close();}
})();
