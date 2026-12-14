const {chromium}=require('playwright')
const {pathToFileURL}=require('node:url')
const assert=require('node:assert/strict')
async function run(){
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    const page=await browser.newPage({viewport:{width:1130,height:784},deviceScaleFactor:1})
    const errors=[]
    page.on('pageerror',error=>errors.push(error.message))
    await page.goto(pathToFileURL('build/wear/preview.html').href)
    const frames=page.frames().slice(1)
    assert.equal(frames.length,3)
    assert.deepEqual(errors,[])
    for(const [i,f] of frames.entries()){
      const button=f.locator('#main')
      assert.equal(await button.innerText(),['腕上开始','完成这组','跳过休息'][i])
      for(const id of ['main','left','right','title','tag','value','unit','foot']){
        assert.ok(await f.locator('#'+id).evaluate(el=>el.scrollWidth<=el.clientWidth+1),i+' '+id)
      }
    }
    await page.screenshot({path:'build/wear/preview.png',fullPage:true})
    for(const f of frames)await f.locator('#main').click()
    assert.equal(await frames[0].locator('#value').innerText(),'40 kg')
    assert.equal(await frames[1].locator('#title').innerText(),'组间休息')
    assert.equal(await frames[2].locator('#value').innerText(),'50 kg')
    await page.locator('button').click()
    await page.frameLocator('iframe').first().getByText('腕上开始').waitFor({timeout:3000})
    assert.deepEqual(errors,[])
    console.log('PASS 3 interactive layouts')
  }finally{await browser.close()}
}
run().catch(err=>{ console.error(err);process.exitCode=1 })
