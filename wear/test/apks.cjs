/** Local release-pair smoke test. Chrome stands in for WebView, in-memory streams for Bluetooth. */
const { chromium } = require('playwright')
const { execFileSync, spawn } = require('node:child_process')
const { globSync, readFileSync } = require('node:fs')
const { homedir } = require('node:os')
const { delimiter, join } = require('node:path')
const { createInterface } = require('node:readline')
const assert = require('node:assert/strict')

async function run(){
  const phone='android/build/outputs/apk/release/android-release.apk'
  const wrist='wear/android/watch/build/outputs/apk/release/wrist-release.apk'
  const entry=(apk,key)=>execFileSync('tar',['-xOf',apk,'assets/'+key],{encoding:'utf8',maxBuffer:8*1024*1024})
  const phoneJs=entry(phone,'phone.js')
  for (const cmd of ['androidWatch','xiaomiWatch','authorize']) assert.ok(phoneJs.includes('data-cmd="'+cmd+'"'))
  const html=entry(wrist,'index.html')
  assert.equal(html,readFileSync('build/wear/apk/index.html','utf8'))
  const jar=globSync('caches/modules-2/files-2.1/com.vaadin.external.google/android-json/*/*/*.jar',
    {cwd:process.env.GRADLE_USER_HOME || join(homedir(),'.gradle'),withFileTypes:true})[0]
  assert.ok(jar,'Run Android unit tests first to cache android-json')
  const classes='/build/intermediates/javac/release/compileReleaseJavaWithJavac/classes'
  const codec=classes+'/com/strengthvela/testlink/WristFrames.class'
  assert.deepEqual(readFileSync('android'+codec),readFileSync('wear/android/watch'+codec))
  const cp=['android'+classes,join(jar.parentPath,jar.name)].join(delimiter)
  const dir='build/wear/apk-jvm'
  execFileSync('javac',['-encoding','UTF-8','-cp',cp,'-d',dir,'wear/test/Phone.java'])
  const browser=await chromium.launch({channel:process.env.WEAR_BROWSER||'chrome',headless:true})
  const java=spawn('java',['-Dstdout.encoding=UTF-8','-cp',dir+delimiter+cp,'com.strengthvela.training.Phone'],
    {stdio:['pipe','pipe','inherit']})
  try {
    const page=await browser.newPage({viewport:{width:466,height:466}})
    const errors=[]
    page.setDefaultTimeout(4000)
    page.on('pageerror',e=>errors.push(e.message))
    const lines=createInterface({input:java.stdout})[Symbol.asyncIterator]()
    await page.evaluate(()=>{
      window.sent=[]
      window.Wrist={
        read:()=>'',write:raw=>{window.cache=JSON.parse(raw);return true},
        connect:()=>{window.chosen=true},disconnect:()=>{window.chosen=false},light(){},
        send:raw=>{if(window.ready)window.sent.push(JSON.parse(raw))}
      }
    })
    await page.setContent(html)
    const tap=key=>page.locator('section:visible [data-op="'+key+'"]:visible').click()
    async function exchange(action) {
      const packet=await page.evaluate(op=>window.sent.splice(0).find(p=>op==='hello'?
        p.type==='hello'&&!p.receipt:p.type==='event'&&p.op===op),action)
      assert.ok(packet,'missing '+action)
      java.stdin.write(JSON.stringify(packet)+'\n')
      const {value}=await lines.next()
      const parts=JSON.parse(value)
      assert.ok(parts.length>1)
      await page.evaluate(parts=>parts.reverse().forEach(p=>window.receive(p)),parts)
      const cache=await page.evaluate(()=>window.cache)
      assert.deepEqual(cache.queue,[])
      assert.equal(cache.conflict,false)
    }
    await tap('foot')
    assert.equal(await page.evaluate(()=>window.chosen),true)
    await page.evaluate(()=>{window.ready=true;window.connected()})
    await exchange('hello')
    await tap('weight'); await tap('right'); await tap('main'); await exchange('weight')
    assert.equal(await page.locator('[data-text=weight]').innerText(),'40.5')
    await tap('count'); await tap('left'); await tap('main'); await exchange('reps')
    assert.equal(await page.locator('[data-text=count]').innerText(),'9')
    await tap('main'); await exchange('done')
    await page.locator('#rest:visible').waitFor()
    await tap('main'); await exchange('rest')
    await tap('plan'); await tap('slot11'); await tap('right'); await tap('main'); await exchange('select')
    await tap('plan'); await tap('slot12'); await tap('main'); await exchange('finish')
    assert.ok(await page.evaluate(()=>window.cache.phone.endedAt>0))
    assert.deepEqual(errors,[])
    console.log('PASS packaged watch page + Android release classes: 7 protocol exchanges')
  } finally { java.stdin.end();java.kill();await browser.close() }
}
run().catch(error=>{console.error(error);process.exitCode=1})
