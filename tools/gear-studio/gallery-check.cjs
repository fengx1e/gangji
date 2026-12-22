// Run after gallery.mjs. Use the same Playwright and Chrome as the phone smoke tests.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const {pathToFileURL}=require('node:url');
const {resolve}=require('node:path');

(async()=>{
  require('node:fs').mkdirSync('build/gear-v3/overview',{recursive:true});
  const browser=await chromium.launch({channel:'chrome',headless:true});
  try{
    const p=await browser.newPage({viewport:{width:1244,height:948}});
    const errors=[];
    p.on('pageerror',e=>errors.push(e.message));
    p.on('request',r=>{if(/^https?:/.test(r.url()))errors.push(r.url());});
    await p.goto(pathToFileURL(resolve(__dirname,'../../build/LaiYingDe-Equipment-Blender.html')).href);
    await p.waitForSelector('.card');
    await p.evaluate(()=>Promise.all([...document.querySelectorAll('.card img')].slice(0,12).map(im=>im.decode())));
    await p.screenshot({path:'build/LaiYingDe-Equipment-Preview.png'});
    const counts=await p.evaluate(async()=>{
      const check=(ok,message)=>{if(!ok)throw new Error(message);};
      const $=s=>document.querySelector(s);
      const cards=[...document.querySelectorAll('.card')];
      const verify=async()=>{
        const images=[...document.querySelectorAll('#compare img')];
        check(images.length===2,'Missing comparison');
        await Promise.all(images.map(im=>im.decode()));
        check(images[0].src!==images[1].src&&images.every(im=>im.naturalWidth>=300),'Invalid or duplicate images');
        check($('#viewer').scrollWidth<=$('#viewer').clientWidth,'Horizontal overflow');
      };
      let photos=0,models=0;
      const checkRows=async(rows,parked=false)=>{
        for(const node of rows){
          node.click();
          const modes=[...document.querySelectorAll('[data-mode]')].map(b=>b.dataset.mode);
          for(const mode of modes.length?modes:[null]){
            if(mode)$('[data-mode="'+mode+'"]').click();
            $('[data-switch=angle0]')?.click();
            if(node.id!=='detail')check(!!$('#matches li')!==parked,'Match status '+node.dataset.station);
            await verify();
            models+=2;
            if($('[data-switch="angle1"]')){
              const first=$('#compare img').src;
              $('[data-switch="angle1"]').click();
              await verify();
              models+=2;
              check(first!==$('#compare img').src,'Angle switch failed');
            }
            if($('[data-switch=real]')){
              $('[data-switch=real]').click();
              await verify();
              photos++;
              check($('#compare a[href^="https://commons.wikimedia.org"]'),'Missing credit');
              if($('[data-switch=pick]')){
                const first=$('#compare img').src;
                $('[data-switch=pick]').click();
                await verify();
                check(first!==$('#compare img').src,'Variant switch failed');
              }
            }
          }
          $('#viewer .close').click();
        }
      };
      await checkRows([...cards,$('#detail')]);
      $('#groups button:last-child').click();
      const reserve=[...document.querySelectorAll('.card')];
      await checkRows(reserve,true);
      $('#groups button:first-child').click();
      return {items:cards.length,reserve:reserve.length,models,photos};
    });
    assert.deepEqual(counts,{items:94,reserve:4,models:262,photos:34});
    const n=()=>p.locator('.card').count();
    await p.check('#dual');
    assert.equal(await n(),3);
    await p.uncheck('#dual');
    await p.fill('#search','反向蝴蝶机');
    assert.equal(await n(),1);
    await p.click('[data-station=fly]');
    assert.ok(await p.locator('[data-mode=reverse][aria-pressed=true]').isVisible());
    assert.match(await p.textContent('#matches'),/反向蝴蝶机/);
    await p.click('[data-mode=fly]');
    assert.match(await p.textContent('#matches'),/蝴蝶机夹胸/);
    await p.keyboard.press('Escape');
    await p.fill('#search','');
    await p.check('#paired');
    assert.equal(await n(),25);
    await p.check('#photos');
    assert.equal(await n(),8);
    await p.uncheck('#paired');
    assert.equal(await n(),34);
    // Cable exercises may also contain 髋内收. Only the station with an abduction photo is excluded.
    await p.fill('#search','髋内收');
    assert.equal(await p.locator('[data-station=adduct]').count(),0);
    assert.equal(await p.locator('[data-station=cable]').count(),1);
    await p.fill('#search','髋内收机');
    assert.equal(await n(),0);
    await p.fill('#search','髋外展机');
    assert.equal(await n(),1);
    await p.click('[data-station=adduct]');
    assert.ok(await p.locator('[data-mode=abduct][aria-pressed=true]').isVisible());
    await p.keyboard.press('Escape');
    await p.fill('#search','');
    await p.uncheck('#photos');
    await p.fill('#search','不存在的器材');
    await p.click('#reset');
    assert.equal(await n(),94);
    await p.locator('.card').filter({hasText:'坐姿平推机'}).first().click();
    await p.waitForSelector('#compare .enlarge');
    await p.screenshot({path:'build/gear-v3/overview/compare.png'});
    await p.keyboard.press('ArrowRight');
    await p.keyboard.press('ArrowLeft');
    assert.equal(await p.textContent('#title'),'坐姿平推机');
    await p.keyboard.press('Escape');
    await p.setViewportSize({width:320,height:618});
    await p.click('#detail');
    await p.click('[data-switch=angle1]');
    await p.locator('.enlarge').first().click();
    await p.click('#large img');
    assert(await p.locator('#large img.zoom').isVisible());
    await p.keyboard.press('Escape');
    assert(await p.locator('#viewer').isVisible());
    await p.keyboard.press('Escape');
    await p.fill('#search','腿屈伸');
    await p.locator('.card').first().click();
    assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth&&
      document.querySelector('#viewer').scrollWidth<=document.querySelector('#viewer').clientWidth));
    await p.screenshot({path:'build/gear-v3/overview/compact.png'});
    assert.deepEqual(errors,[]);
    console.log('Offline equipment catalog passed',counts);
  }finally{await browser.close();}
})();
