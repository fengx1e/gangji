// Exercise the public UI without starting a real workout or touching a user's browser profile.
const assert=require('node:assert/strict');
const {chromium}=require('playwright');
const {pathToFileURL}=require('node:url');
const {resolve}=require('node:path');
const file=name=>pathToFileURL(resolve('build/LaiYingDe-'+name+'.html')).href;
(async()=>{
  const browser=await chromium.launch({channel:'chrome'});
  try {
    const errors=[];
    const page=async()=>{
      const p=await browser.newPage({viewport:{width:390,height:844},hasTouch:true,reducedMotion:'reduce'});
      p.setDefaultTimeout(3500);
      p.on('pageerror',e=>{errors.push(e.message); console.error(e.message);});
      p.on('request',r=>{if(/^https?:/.test(r.url()))errors.push(r.url());});
      return p;
    };
    const p=await page();
    const tap=s=>p.locator(s).first().tap();
    const go=id=>tap('[data-guide="'+id+'"]');
    const about=async()=>{await tap('[data-tab=profile]');await tap('[data-act=openAbout]');};
    const lesson=key=>tap('#learn-menu [data-ref="'+key+'"]');
    const highlighted=p.locator('[data-guided]');
    const doStep=async()=>{
      await p.waitForSelector('[data-guided],.missing');
      assert.equal(await p.locator('.missing').count(),0);
      assert.equal(await highlighted.count(),1);
      await p.waitForTimeout(260);
      const {name,tag,valid,box}=await highlighted.evaluate(x=>{
        const r=x.getBoundingClientRect(),card=document.querySelector('.guide-card').getBoundingClientRect();
        const ring=document.querySelector('.guide-ring').getBoundingClientRect();
        const inside=r.top>=ring.top-1&&r.bottom<=ring.bottom+1&&r.left>=ring.left-1&&r.right<=ring.right+1;
        return {tag:x.tagName,name:x.id||x.dataset.act||x.dataset.tool||x.dataset.gym,
          valid:inside&&!x.closest('#walkthrough')&&card.top>=0&&card.bottom<=innerHeight+1&&card.right<=innerWidth+1&&
            (card.top>=r.bottom||card.bottom<=r.top),box:[r.toJSON(),card.toJSON(),ring.toJSON()]};
      });
      assert.ok(valid,[name,await p.locator('#guide-hint').innerText(),JSON.stringify(box)].join(' '));
      const hint=await p.locator('#guide-hint').innerText();
      if(name==='toggleDone'){
        assert.deepEqual(await p.evaluate(()=>LaiyingdeTools.work().moves[0].sets[0].slice(1,3)),[200,8]);
        assert.equal(await p.locator('[data-field=weight]').first().innerText(),'20');
        assert.equal(await p.locator('[data-field=reps]').first().innerText(),'8');
      }
      if(name==='review-text')assert.match(await highlighted.inputValue(),/近 7 天/);
      if(await p.locator('[data-guide=next]').count())await go('next');
      else if(tag==='SELECT')await highlighted.selectOption(name==='t-count'?'2':'8');
      else if(tag==='path'){
        const r=await highlighted.boundingBox();await p.touchscreen.tap(r.x+r.width/2,r.y+r.height/2);
      }else await highlighted.tap();
      await p.waitForFunction(old=>document.querySelector('#guide-hint')?.innerText!==old,hint);
    };
    const walk=async()=>{
      for(let i=0;i<65&&!await p.locator('.learn-medal').count();i++)await doStep();
      assert.match(await p.locator('#walkthrough h1').innerText(),/完成/);
    };
    const raw=()=>p.evaluate(()=>localStorage.getItem('laiyingde.browser.phone.v1'));
    await p.goto(file('Phone'));
    assert.equal(await p.locator('.learn-hero').count(),1);
    const before=await raw();assert.equal(before,null);
    await go('start');
    await p.locator('[data-act=openCreate]').evaluate(b=>b.click());
    assert.equal(await highlighted.getAttribute('data-act'),'startBlank');
    await walk();
    await go('advanced');await go('start');
    while(await p.locator('.guide-card h3').innerText()==='按场地筛选动作')await doStep();
    await go('exit');await p.reload();
    assert.equal(await p.locator('#walkthrough').count(),0);
    await about();assert.match(await p.locator('#learn-menu').innerText(),/已完成/);
    await lesson('advanced');await go('start');
    assert.match(await p.locator('.guide-card h3').innerText(),/模板/);
    await p.setViewportSize({width:320,height:640});
    await walk();await go('train');
    assert.equal(await raw(),before);
    assert.equal(await p.locator('.tab-btn.active').getAttribute('data-tab'),'train');
    await about();await lesson('basic');await go('step:3');await doStep();
    await p.evaluate(()=>strengthBack());assert.equal(await p.locator('.learn-directory').count(),1);
    await go('exit');
    await p.goto(file('Experience'));assert.equal(await p.locator('#walkthrough').count(),0);
    const sample=()=>p.evaluate(()=>localStorage.getItem('laiyingde.browser.experience.v1'));
    const initial=await sample();
    assert.ok(initial);
    await tap('#guide');await tap('[data-tool=tutorial][data-ref=advanced]');await go('step:8');await doStep();await go('exit');
    assert.equal(await sample(),initial);
    await p.goto(file('Tutorial'));assert.equal(await p.locator('.learn-hero').count(),1);
    await go('exit');assert.equal(await sample(),initial);
    // Android-style native frames. Never let a resumed or incoming workout hide below the walkthrough.
    const q=await page();
    await q.addInitScript(()=>{
      window.sent=[];
      window.Strength={ready:()=>{},send:text=>window.sent.push(JSON.parse(text))};
      window.frame={app:{version:'test'},workout:null,personal:{},history:[],templates:[],photos:[]};
      window.running={session:'active',epoch:'phone',rev:1,startedAt:Date.now(),endedAt:0,name:'进行中',marks:{},kept:[],moves:[]};
    });
    await q.goto(pathToFileURL(resolve('android/src/main/assets/phone.html')).href);
    await q.evaluate(()=>strengthUpdate({...frame,workout:running}));
    assert.equal(await q.locator('#walkthrough').count(),0);
    await q.reload();await q.evaluate(()=>strengthUpdate({...frame,personal:{name:'测试用户'}}));
    assert.equal(await q.locator('#walkthrough').count(),0);
    await q.reload();await q.evaluate(()=>strengthUpdate({...frame,personal:{tools:{tutorial:{seen:true,basic:3}}}}));
    assert.equal(await q.locator('#walkthrough').count(),0);
    await q.reload();await q.evaluate(()=>strengthUpdate(frame));
    await q.locator('[data-guide=start]').tap();await q.locator('[data-act=startBlank]').tap();
    await q.locator('[data-guided][data-act=openPicker]').waitFor();
    await q.evaluate(()=>strengthPatch({status:'online'}));
    await q.locator('[data-guided][data-act=openPicker]').tap();
    await q.locator('[data-guided][data-act=pickPart]').waitFor();
    assert.deepEqual(await q.evaluate(()=>sent.map(c=>[c.action,c.key])),[['preference','tutorial']]);
    await q.evaluate(()=>strengthUpdate({...frame,workout:running}));
    assert.ok(await q.locator('[data-act=openFinish]').isVisible());
    assert.equal(await q.locator('#walkthrough').count(),0);
    assert.equal(await q.locator('#body').evaluate(e=>e.inert),false);
    assert.deepEqual(errors,[]);
    console.log('All tutorial chapters, navigation, progress, record isolation, offline use and workout interruption passed.');
  }finally{await browser.close();}
})();
