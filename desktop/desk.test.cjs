const { chromium } = require('playwright');
const assert = require('node:assert/strict');
const { pathToFileURL } = require('node:url');
const { resolve } = require('node:path');
(async () => {
  const browser = await chromium.launch({channel:'chrome'});
  try {
    const p=await browser.newPage({viewport:{width:1240,height:880}});
    p.setDefaultTimeout(2400);
    const errors=[];
    p.on('pageerror',e=>{errors.push(e.message);console.error(e.message)});
    p.on('request',r=>{if(/^https?:/.test(r.url()))errors.push(r.url())});
    await p.goto(pathToFileURL(resolve('build/LaiYingDe-Desktop.html')).href);
    await p.click('#sample');
    assert.equal(await p.locator('#recent article').count(),8);
    const source=await p.evaluate(()=>JSON.stringify(data));
    await p.setInputFiles('#file',{name:'test.json',mimeType:'application/json',buffer:Buffer.from(source)});
    await p.waitForFunction(()=>document.querySelector('#status').textContent.includes('test.json'));
    await p.fill('[data-v="0,0,1"]','62.5');
    await p.click('#export');
    const t=await p.evaluate(()=>LaiyingdeShare.decode(document.getElementById('output').value));
    assert.equal(t.moves[0].sets[0][1],625);
    await p.screenshot({path:'build/desktop.png'});
    const [dl]=await Promise.all([p.waitForEvent('download'),p.click('#csv')]);
    assert.equal(dl.suggestedFilename(),'LaiYingDe.csv');
    assert.deepEqual(errors,[]);
    console.log('Desktop offline import, template edit, share code and CSV passed.');
  } finally {await browser.close();}
})();
