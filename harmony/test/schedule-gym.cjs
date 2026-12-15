const {chromium}=require('playwright'),assert=require('node:assert/strict');
const {pathToFileURL}=require('node:url'), {resolve}=require('node:path');
(async()=>{
  const b=await chromium.launch({channel:'chrome'});
  try{
    const p=await b.newPage({viewport:{width:390,height:844},hasTouch:true,timezoneId:'Asia/Shanghai',reducedMotion:'reduce'});
    await p.clock.setFixedTime(new Date('2026-12-30T20:00:00+08:00'));
    p.setDefaultTimeout(3200);
    const errors=[];
    p.on('pageerror',e=>{errors.push(e.message);console.error(e.message)});
    p.on('request',r=>{if(/^https?:/.test(r.url()))errors.push(r.url())});
    const tap=s=>p.locator(s).first().tap();
    const sc=id=>tap('[data-sc="'+id+'"]');
    const read=()=>p.evaluate(()=>JSON.parse(localStorage.getItem('gangji.browser.experience.v1')).personal);
    const schedule=()=>tap('[data-tool=schedule]');
    const ok=()=>tap('#t-ok');
    const date=d=>tap('[data-sc=date][data-date="'+d+'"]');
    await p.goto(pathToFileURL(resolve('build/Gangji-Experience.html')).href);
    const original=(await read()).tools.schedule;
    await schedule();
    assert.equal(await p.locator('.sc-dates button').count(),7);
    await sc('move');
    assert.ok(await p.locator('[data-date="2026-12-30"]').isDisabled());
    await sc('next');await date('2027-01-02');await sc('cancel');await ok();
    assert.deepEqual((await read()).tools.schedule,original);
    await schedule();await sc('move');await sc('next');await date('2027-01-02');await ok();
    const moved=(await read()).tools.schedule;
    assert.equal(moved.defer,'2027-01-02');
    await schedule();await ok();
    assert.deepEqual((await read()).tools.schedule,moved);
    await schedule();await tap('[data-method=fixed]');
    await tap('[data-sc=plan][data-id="1"]');
    await date('2026-12-31');await tap('[data-sc=plan][data-id="2"]');
    await ok();
    assert.deepEqual((await read()).tools.schedule.week,[0,0,0,1,2,0,0]);
    await schedule();await sc('move');await date('2026-12-31');
    assert.match(await p.locator('.sc-warning').innerText(),/替换/);
    await sc('cancel');await sc('move');await sc('next');await date('2027-01-01');await ok();
    assert.deepEqual((await read()).tools.schedule.exceptions,{'2026-12-30':0,'2027-01-01':1});
    await p.setViewportSize({width:320,height:640});
    await schedule();await tap('[data-method=rotate]');
    await tap('[data-sc=plan][data-id="2"]');
    await ok();await schedule();await sc('skip');await ok();
    assert.deepEqual((await read()).tools.schedule.order,[3,1]);
    await schedule();await sc('expand');
    assert.ok(await p.evaluate(()=>[...document.querySelectorAll('.sc-card,.sc-modes,.sc-focus')].every(n=>n.scrollWidth<=n.clientWidth+1)));
    await tap('[data-tool=close]');
    const gym=async()=>{
      await tap('[data-tab=profile]');await tap('[data-act=openGyms]');
      await tap('[data-gym="edit:g_sample_club"]');
    };
    await gym();
    assert.equal(await p.locator('.gear-tile .gear-photo').count(),95);
    assert.deepEqual(await p.evaluate(async()=>{
      const images=[...document.querySelectorAll('.gear-tile .gear-photo')];
      const urls=new Map(images.map(x=>[getComputedStyle(x).backgroundImage.slice(5,-2),x.hasAttribute('data-real')]));
      // Some sheets only appear after changing a loading option. Decode those, too.
      const probe=document.createElement('i');
      document.body.append(probe);
      for(let i=0;i<12;i++){
        probe.className='gear-photo gear-'+i;
        urls.set(getComputedStyle(probe).backgroundImage.slice(5,-2),false);
      }
      probe.remove();
      let real=0;
      for(const [url,photo] of urls){
        if(!url.startsWith('data:image/webp;base64,'))throw Error('Expected embedded equipment assets');
        const image=new Image();image.src=url;await image.decode();
        if(photo){real++;if(Math.max(image.width,image.height)<720)throw Error('Small photo');}
        else if(image.width!==image.height||image.width<1000)throw Error('Unexpected sprite sheet geometry');
      }
      return [real,urls.size-real];
    }),[34,12]);
    await tap('#gear-real-only');
    assert.equal(await p.locator('.gear-tile:visible').count(),34);
    await p.fill('#gear-find','腿屈伸');
    await tap('[data-gym="picture:quad"]');
    assert.equal(await p.locator('.gear-example [data-real=quad]').count(),1);
    await tap('[data-enlarge]');await tap('.gear-full summary');
    assert.match(await p.locator('.gear-full').innerText(),/Aliva Sahoo.*CC BY-SA 4.0/);
    assert.ok((await p.locator('.gear-full').innerText()).includes('File:Leg_Extension.jpg'));
    await p.evaluate(()=>strengthBack());
    assert.equal(await p.locator('.gear-inspect').count(),1);
    await tap('[data-type=pin]');
    assert.ok(await p.locator('.gear-tile [data-real=quad]').isVisible());
    await p.fill('#gear-find','髋内收');assert.ok(await p.locator('#gear-empty').isVisible());
    await tap('#gear-real-only');await p.fill('#gear-find','');
    await tap('[data-gym="picture:db"]');await p.evaluate(()=>strengthBack());
    assert.ok(await p.locator('#gear-find').isVisible());
    await p.fill('#gear-find','划船');
    await tap('[data-gym="picture:row"]');
    assert.ok(await p.evaluate(()=>Number(getComputedStyle(document.querySelector('.gear-inspect')).zIndex)>
      Number(getComputedStyle(document.querySelector('.gear-grid input:checked+span'),'::before').zIndex)));
    await p.evaluate(()=>strengthBack());
    await p.fill('#gear-find','髋内收');
    await tap('[data-gym="picture:adduct"]');
    assert.equal(await p.locator('.gear-example [data-image=adduct-pin]').count(),1);
    assert.match(await p.locator('.gear-cue').innerText(),/大腿内侧/);
    assert.equal(await p.locator('.gear-types.single .gear-closeup').count(),2);
    await p.evaluate(()=>strengthBack());
    await p.fill('#gear-find','推肩 插销');
    assert.equal(await p.locator('.gear-tile:visible').count(),1);
    await tap('[data-gym="picture:shoulder"]');
    assert.equal(await p.locator('.gear-closeup').count(),2);
    assert.equal(await p.locator('[data-type=plate] [data-image=shoulder-plate]').count(),1);
    assert.equal(await p.locator('[data-type=pin] [data-image=shoulder-pin]').count(),1);
    await tap('[data-type=plate]');await tap('[data-gym=save]');
    assert.equal((await read()).gyms.items[0].loading.shoulder,'plate');
    await p.reload();await gym();
    assert.match(await p.locator('[data-gym="picture:shoulder"]').innerText(),/挂片/);
    await p.fill('#gear-find','推肩');await tap('[data-gym="picture:shoulder"]');await tap('[data-type=pin]');
    await tap('[data-gym=save]');
    assert.equal((await read()).gyms.items[0].loading.shoulder,'pin');
    await gym();await tap('[data-gym=clear]');assert.match(await p.locator('.gym-count').innerText(),/238 \/ 1068/);
    await tap('.gear-grid input[value=db]');
    assert.match(await p.locator('.gym-count').innerText(),/339 \/ 1068/);
    await tap('[data-gym=clear]');await tap('[data-gym=save]');
    assert.equal((await read()).gyms.items[0].loading,undefined);
    assert.deepEqual(errors,[]);
    console.log('Schedule navigation, year boundary, cancel, conflicting dates, rotation, gym art and saved loading types passed.');
  }finally{await b.close();}
})();
