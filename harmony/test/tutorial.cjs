// Exercise the public UI without starting a real workout or touching a user's browser profile.
const assert=require('node:assert/strict');
const {chromium}=require('playwright');
const {pathToFileURL}=require('node:url');
const {resolve}=require('node:path');
const file=name=>pathToFileURL(resolve('build/Gangji-'+name+'.html')).href;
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
    const go=id=>tap('[data-guide="'+id+'"]'), act=id=>tap('[data-try="'+id+'"]');
    const about=async()=>{await tap('[data-tab=profile]');await tap('[data-act=openAbout]');};
    const lesson=key=>tap('#learn-menu [data-ref="'+key+'"]');
    const assertScene=async()=>{
      assert.ok(await p.evaluate(()=>[...document.querySelectorAll('#walkthrough,.learn-stage,.learn-scroll,#learn-scene,.learn-bottom')].every(n=>
        n.scrollWidth<=n.clientWidth+1 && n.getBoundingClientRect().right<=innerWidth+1)));
    };
    async function advance(){
      await assertScene();
      const next=p.locator('[data-guide=next]');
      assert.ok(await next.isEnabled(),await p.locator('#learn-feedback').innerText());
      await go('next');
    }
    const raw=()=>p.evaluate(()=>localStorage.getItem('gangji.browser.phone.v1'));
    await p.goto(file('Phone'));
    assert.equal(await p.locator('.learn-hero').count(),1);
    const before=await raw();
    assert.equal(before,null); // A clean first run has not written a training database yet.
    await go('start');await act('blank');await advance();
    await go('back');await act('template');await advance();
    await act('pick');await act('move:2');await advance();
    const weight=p.getByLabel('示例重量'),reps=p.getByLabel('示例次数');
    await weight.fill('-5');await act('record');
    assert.ok(await p.locator('[data-guide=next]').isDisabled());
    await weight.fill('25.5');await reps.fill('7');await act('record');
    assert.match(await p.locator('#learn-feedback').innerText(),/178.5/);
    await act('record');assert.ok(await p.locator('[data-guide=next]').isDisabled());await act('record');
    await advance();await act('rest:10');
    assert.match(await p.locator('.learn-timer').innerText(),/01:40/);
    await act('rest:0');await advance();
    await act('finish');await act('resume');await act('finish');await act('save');await advance();
    await go('back');await act('finish');await act('save');await advance();
    await tap('.learn-week .marked');
    assert.match(await p.locator('.learn-result').innerText(),/杠铃深蹲.*25.5.*7/);
    await advance();assert.match(await p.locator('#walkthrough h1').innerText(),/完成/);
    await go('advanced');await go('start');await act('gear:plate');await advance();
    await go('exit');await p.reload();
    assert.equal(await p.locator('#walkthrough').count(),0);
    await about();
    assert.match(await p.locator('#learn-menu').innerText(),/已完成/);
    await lesson('advanced');await go('start');
    assert.match(await p.locator('#walkthrough h1').innerText(),/模板/);
    await p.setViewportSize({width:320,height:640});
    await act('storePlan');assert.ok(await p.locator('[data-guide=next]').isDisabled());
    await p.locator('.learn-field input').fill('周三训练');await act('append');await act('storePlan');await advance();
    await act('week:0');await act('schedule:rotate');await act('turn');await advance();
    await act('rpe:8');await advance();
    await act('size:3');await act('cycle');await advance();
    for(const target of [40,60,75]){
      await act('load:'+target);
      const side=(await p.locator('.learn-line b').innerText()).match(/\d+(?:\.\d+)?/g).map(Number);
      assert.equal(20+2*side.reduce((a,b)=>a+b,0),target);
      assert.equal(new Set(side).size,side.length);
    }
    await advance();
    await act('adjust');await advance();
    await p.locator('#walkthrough path[data-ref=chest]').first().press('Enter');
    assert.equal(await p.locator('.tool-panel').count(),0);
    await act('muscle:quadriceps');await advance();
    await act('period:month');await act('generate');
    assert.match(await p.locator('.learn-prompt').innerText(),/近 30 天/);
    await advance();assert.match(await p.locator('#walkthrough h1').innerText(),/进阶教程已完成/);
    await go('train');assert.equal(await raw(),before);
    assert.equal(await p.locator('.tab-btn.active').getAttribute('data-tab'),'train');
    await about();await lesson('basic');await go('step:3');await act('rest:-10');
    await p.evaluate(()=>strengthBack());assert.match(await p.locator('#walkthrough h1').innerText(),/记下/);
    await go('list');await go('exit');
    await p.goto(file('Experience'));assert.equal(await p.locator('#walkthrough').count(),0);
    const sample=()=>p.evaluate(()=>localStorage.getItem('gangji.browser.experience.v1'));
    const initial=await sample();
    assert.ok(initial);
    await tap('#guide');await tap('[data-tool=tutorial][data-ref=advanced]');await go('step:8');await act('generate');await go('exit');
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
    await q.locator('[data-guide=start]').tap();await q.locator('[data-try=blank]').tap();
    assert.deepEqual(await q.evaluate(()=>sent.map(c=>[c.action,c.key])),[['preference','tutorial']]);
    await q.evaluate(()=>strengthUpdate({...frame,workout:running}));
    assert.ok(await q.locator('[data-act=openFinish]').isVisible());
    assert.equal(await q.locator('#walkthrough').count(),0);
    assert.equal(await q.locator('#body').evaluate(e=>e.inert),false);
    assert.deepEqual(errors,[]);
    console.log('All tutorial chapters, navigation, progress, record isolation, offline use and workout interruption passed.');
  }finally{await browser.close();}
})();
