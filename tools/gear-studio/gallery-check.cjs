// Run after gallery.mjs. Use the same Playwright and Chrome as the phone smoke tests.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const {pathToFileURL}=require('node:url');
const {resolve}=require('node:path');

(async()=>{
  require('node:fs').mkdirSync('build/gear-v2/overview',{recursive:true});
  const browser=await chromium.launch({channel:'chrome',headless:true});
  try{
    const p=await browser.newPage({viewport:{width:1244,height:948}});
    const errors=[];
    p.on('pageerror',e=>errors.push(e.message));
    p.on('request',r=>{if(/^https?:/.test(r.url()))errors.push(r.url());});
    await p.goto(pathToFileURL(resolve(__dirname,'../../build/Gangji-Equipment-Blender.html')).href);
    await p.waitForSelector('.card');
    await p.evaluate(()=>Promise.all([...document.querySelectorAll('.card img')].slice(0,12).map(im=>im.decode())));
    await p.screenshot({path:'build/Gangji-Equipment-Preview.png'});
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
      for(const node of [...cards,$('#detail')]){
        node.click();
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
        $('#viewer .close').click();
      }
      return {items:cards.length,models,photos};
    });
    assert.deepEqual(counts,{items:95,models:256,photos:34});
    const n=()=>p.locator('.card').count();
    await p.check('#paired');
    assert.equal(await n(),31);
    await p.check('#photos');
    assert.equal(await n(),8);
    await p.uncheck('#paired');
    assert.equal(await n(),34);
    await p.uncheck('#photos');
    await p.fill('#search','不存在的器材');
    await p.click('#reset');
    assert.equal(await n(),95);
    await p.locator('.card').filter({hasText:'平板推胸机'}).first().click();
    await p.waitForSelector('#compare .enlarge');
    await p.screenshot({path:'build/gear-v2/overview/compare.png'});
    await p.keyboard.press('ArrowRight');
    await p.keyboard.press('ArrowLeft');
    assert.equal(await p.textContent('#title'),'平板推胸机');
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
    await p.screenshot({path:'build/gear-v2/overview/compact.png'});
    assert.deepEqual(errors,[]);
    console.log('Offline equipment catalog passed',counts);
  }finally{await browser.close();}
})();
