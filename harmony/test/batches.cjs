const {chromium}=require('playwright'),assert=require('node:assert/strict');
(async()=>{const b=await chromium.launch({channel:'chrome'});try{
const p=await b.newPage({viewport:{width:390,height:844}});
p.setDefaultTimeout(2800);
const error=[];p.on('pageerror',e=>{console.error(e);error.push(e.message)});p.on('console',m=>{if(m.type()==='error')console.log(m.text())});
const tap=s=>p.locator(s).first().click(),tool=id=>tap('[data-tool="'+id+'"]'),tab=id=>tap('[data-tab="'+id+'"]');
const state=()=>p.evaluate(()=>JSON.parse(localStorage.getItem('gangji.browser.phone.v1'))),shot=name=>p.screenshot({path:'build/'+name+'.png'});
await p.goto(require('node:url').pathToFileURL(require('node:path').resolve('build/Gangji-Phone.html')).href);
await tab('history');await tool('logDay');await p.fill('#t-keyword','杠铃卧推');await tap('[data-tool=appendEntry][data-ref=barbell-bench-press]');await p.fill('#t-w1','60');await tap('#t-ok');
assert.equal((await state()).history.length,1);
await tool('dashboard');await tool('yearMap');assert.ok(await p.locator('.dates button').count()>=365);await tool('close');
await tool('dashboard');await tool('radar');await shot('radar');await tool('close');
await tool('dashboard');await tool('recovery');await tool('targetMuscle');await p.fill('#t-high','10');await tap('#t-ok');
await tab('train');await tool('schedule');await p.selectOption('#t-method','rotate');await tap('#t-ok');
await tool('presets');await shot('courses');await tool('close');
await tool('folders');await tool('editFolder');await p.fill('#t-folder','健身房');await tap('#t-ok');
await tap('[data-act=startTpl]');await p.waitForTimeout(350);await shot('active');
await tool('fill');await tap('#t-ok');assert.deepEqual((await state()).workout.moves[0].sets[0].slice(1,3),[600,10]);
await tool('rests');await p.fill('#t-secs','17');await tap('#t-ok');assert.equal((await state()).workout.moves[0].rest,17);
await tool('effort');await p.selectOption('#t-effort','8');await tap('#t-ok');
assert.equal((await state()).workout.marks[1].rpe,8);
await tool('pause');await tool('pause');
await tool('extras');await tool('plates');await tap('#t-ok');
await tool('sessionNote');await p.fill('#t-note','合成笔记');await tap('#t-ok');assert.equal((await state()).workout.notes._session,'合成笔记');
await tool('ramp');await tap('#t-ok');assert.equal((await state()).workout.marks['21'].t,'warmup');
assert.deepEqual(error,[]);console.log('OK');
}finally{await b.close()}})()
