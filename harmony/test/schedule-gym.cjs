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
    const read=()=>p.evaluate(()=>JSON.parse(localStorage.getItem('laiyingde.browser.experience.v1')).personal);
    const schedule=()=>tap('[data-tool=schedule]');
    const ok=()=>tap('#t-ok');
    const date=d=>tap('[data-sc=date][data-date="'+d+'"]');
    await p.goto(pathToFileURL(resolve('build/LaiYingDe-Experience.html')).href);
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
    assert.equal(await p.locator('.gear-tile .gear-photo').count(),94);
    assert.deepEqual(await p.evaluate(async()=>{
      const art=window.LaiyingdeGearArt, photos=window.LaiyingdeGearPhotos;
      const probe=document.createElement('div');
      document.body.append(probe);
      const urls=new Map();
      function add(html,size){
        probe.innerHTML=html;
        const url=getComputedStyle(probe.firstElementChild).backgroundImage.slice(5,-2);
        if(!url.startsWith('data:image/webp;base64,'))throw Error('Expected an embedded WebP');
        urls.set(url,size);
      }
      const ids=[...window.LaiyingdeGymIndex.owner.keys()];
      for(const id of [...ids,'detail-pin','detail-plate']){
        for(const type of art.paired(id)?['pin','plate']:['']){
          for(const view of ['main','side','thumb'])add(art.photo(id,type,view),view==='thumb'?216:640);
        }
        if(photos.source(id))add(photos.image(id),0);
      }
      probe.remove();
      const totals={photo:0,view:0,thumb:0};
      for(const [url,size] of urls){
        const image=new Image();image.src=url;await image.decode();
        if(!size){
          if(Math.max(image.width,image.height)<720)throw Error('Small photo');
          totals.photo++;
        }else{
          if(image.width!==size||image.height!==size)throw Error('Unexpected model dimensions');
          totals[size===216?'thumb':'view']++;
        }
      }
      return totals;
    }),{photo:34,view:254,thumb:127});
    assert.equal(await p.locator('.gear-tile [data-view=thumb]').count(),94);
    await tap('#gear-real-only');
    assert.equal(await p.locator('.gear-tile:visible').count(),34);
    await p.fill('#gear-find','腿屈伸');
    await tap('[data-gym="picture:quad"]');
    assert.equal(await p.locator('.gear-stage [data-real=quad]').count(),1);
    assert.ok(!await p.locator('[data-angle]').isVisible());
    await tap('[data-enlarge]');await tap('.gear-full .gear-credit summary');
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
    assert.equal(await p.locator('.gear-stage [data-image=adduct-pin]').count(),1);
    assert.match(await p.locator('.gear-cue').innerText(),/大腿内侧/);
    assert.equal(await p.locator('.gear-types .gear-closeup').count(),2);
    await p.evaluate(()=>strengthBack());
    await p.fill('#gear-find','反向飞鸟');
    assert.equal(await p.locator('.gear-tile:visible').count(),1);
    await tap('[data-gym="picture:fly"]');
    assert.equal(await p.locator('[data-function=reverse][aria-pressed=true]').count(),1);
    await tap('.gear-movements summary');
    assert.match(await p.locator('.gear-movements li').first().innerText(),/反向蝴蝶/);
    await tap('[data-function=fly]');
    assert.match(await p.locator('.gear-movements li').first().innerText(),/夹胸/);
    await tap('[data-scope=reverse]');
    await tap('[data-type=plate]');
    await p.fill('#gear-find','推肩 插销');
    assert.equal(await p.locator('.gear-tile:visible').count(),1);
    await tap('[data-gym="picture:shoulder"]');
    assert.equal(await p.locator('.gear-closeup').count(),2);
    await tap('[data-preview=pin]');
    assert.equal(await p.locator('[data-image=shoulder-pin][data-view=main]').count(),1);
    await tap('[data-angle]');
    assert.equal(await p.locator('[data-image=shoulder-pin][data-view=side]').count(),1);
    await tap('[data-preview=plate]');
    assert.equal(await p.locator('[data-image=shoulder-plate][data-view=side]').count(),1);
    await tap('[data-enlarge]');await tap('[data-zoom]');
    assert.ok(await p.locator('.gear-stage').evaluate(el=>el.scrollWidth>=el.clientWidth*1.99));
    await p.evaluate(()=>strengthBack());
    assert.equal(await p.locator('[data-image=shoulder-plate][data-view=side]').count(),1);
    await tap('[data-type=plate]');await tap('[data-gym=save]');
    const gymRecord=(await read()).gyms.items[0];
    assert.equal(gymRecord.loading.shoulder,'plate');
    assert.ok(gymRecord.equipment.includes('reverse')&&!gymRecord.equipment.includes('fly'));
    assert.equal(gymRecord.loading.reverse,'plate');
    await p.reload();await gym();
    assert.match(await p.locator('[data-gym="picture:shoulder"]').innerText(),/挂片/);
    await p.fill('#gear-find','推肩');await tap('[data-gym="picture:shoulder"]');await tap('[data-type=pin]');
    await tap('[data-gym=save]');
    assert.equal((await read()).gyms.items[0].loading.shoulder,'pin');
    await gym();await tap('[data-gym=clear]');assert.match(await p.locator('.gym-count').innerText(),/239 \/ 1072/);
    await tap('.gear-grid input[value=db]');
    assert.match(await p.locator('.gym-count').innerText(),/337 \/ 1072/);
    await tap('[data-gym=clear]');await tap('[data-gym=save]');
    assert.equal((await read()).gyms.items[0].loading,undefined);
    assert.deepEqual(errors,[]);
    console.log('Schedule navigation, year boundary, cancel, conflicting dates, rotation, gym art and saved loading types passed.');
  }finally{await b.close();}
})();
