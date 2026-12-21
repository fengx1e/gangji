// Run against the phone APK and HAP. Desktop Chromium simulates only the native bridges.
const { inspect, checkPairs } = require('./test-motion-variants.cjs')
const { chromium } = require('playwright')
const { execFileSync } = require('node:child_process')
const { readFileSync, mkdtempSync, rmSync } = require('node:fs')
const { resolve, join } = require('node:path')
const { tmpdir } = require('node:os')
const { pathToFileURL } = require('node:url')
const assert = require('node:assert/strict')
async function check(browser, archive, snapshot) {
  const staged = /^(android|harmony)=/.test(archive)
  const android = archive.endsWith('.apk') || archive.startsWith('android=')
  const prefix = android ? 'assets' : 'resources/rawfile/phone'
  const temp = mkdtempSync(join(tmpdir(),'motion-ui-'))
  const folder = staged ? resolve(archive.slice(archive.indexOf('=')+1)) : join(temp,prefix)
  const errors = []
  const page = await browser.newPage({viewport:{width:390,height:844}})
  try {
    if (!staged) execFileSync('tar',['-xf',resolve(archive),'-C',temp,prefix])
    const read = name => readFileSync(join(folder,name))
    const variants = inspect(folder,snapshot)
    const keys = JSON.parse(read('motions/index.json'))
    assert.doesNotMatch(read('phone.js').toString(), /importExerciseMedia|exercise-media|localMedia|gymvisual/i)
    assert.doesNotMatch(read('phone.html').toString(), /exercise-media/)
    assert.doesNotMatch(read('catalog.js').toString(), /\.gif|gymvisual/i)
    assert.deepEqual(keys,snapshot.files.map(f => f.key))
    for (const file of snapshot.files) {
      assert.match(file.key,/^[a-z][a-z0-9_-]{0,63}$/)
      const sha = require('node:crypto').createHash('sha256')
      assert.equal(sha.update(read('motions/'+file.key+'.webp')).digest('hex'),file.sha256,file.key)
    }
    page.on('pageerror', e => errors.push(e.message))
    page.on('request', r => { if (/^https?:/.test(r.url())) errors.push(r.url()) })
    page.setDefaultTimeout(8000)
    if (android) {
      await page.addInitScript(({index, variants}) => {
        window.Strength = {motions:()=>index,ready:()=>{},send:()=>{}}
        if (variants) window.Strength.motionVariants = () => JSON.stringify(variants)
      }, {index:JSON.stringify(keys), variants})
    } else {
      await page.addInitScript(() => {
        window.GangjiDisk = {syncNotice:()=>{},read:()=>'',commit:()=>true}
      })
    }
    await page.goto(pathToFileURL(join(folder,'phone.html')).href)
    if (android) {
      // Even if an old host sends its entire GIF inventory, the catalog must use WebP.
      await page.evaluate(()=>strengthUpdate({app:{version:'test'},workout:null,personal:{name:'测试用户'},
        history:[],templates:[],photos:[],exerciseMedia:Object.keys(LEGACY_EXERCISE_KEYS)
          .filter(key=>key.startsWith('ex_')).map(key=>key.slice(3)+'.gif')}))
    } else {
      await page.locator('[data-guide=exit]').click()
      assert.deepEqual(await page.evaluate(()=>window.LaiyingdeMotions),keys)
    }
    const files = await page.evaluate(keys => Object.fromEntries(keys.map(k=>[LEGACY_EXERCISE_KEYS[k] ?? k,k])),keys)
    assert.equal(Object.keys(files).length,keys.length)
    assert.deepEqual(await page.evaluate(()=>EXERCISE_LIST.map(e=>e.k).sort()), Object.keys(files).sort())
    await page.locator('[data-tab=library]').click()
    await page.evaluate(() => {
      for (let i=0; i<EXERCISE_LIST.length; i++) {
        const more = document.querySelector('#lib-right [data-act=loadMoreLib]')
        if (!more) return
        more.click()
      }
      throw Error('Could not load the full library')
    })
    const rows = await page.locator('.lib-item[data-act=exDetail]').evaluateAll(items =>
      items.map(item=>[item.dataset.key, item.querySelector('img')?.getAttribute('src')]))
    assert.deepEqual(rows.map(([id])=>id).sort(),Object.keys(files).sort())
    for (const [id,src] of rows) assert.equal(src,'motions/'+files[id]+'.webp',id)
    const key = await page.evaluate(()=>LEGACY_EXERCISE_KEYS.ex_0025)
    assert.equal(key, 'lyd_0060')
    await page.locator('#lib-search').fill('杠铃卧推')
    const item = page.locator('.lib-item[data-act=exDetail][data-key="'+key+'"]')
    await item.waitFor()
    const url = 'motions/'+files[key]+'.webp'
    assert.equal(await item.locator('img').getAttribute('src'),url)
    await item.locator('img').evaluate(img=>img.decode())
    await item.click()
    const detail = page.locator('.detail-stage img')
    assert.equal(await detail.getAttribute('src'),url)
    await detail.evaluate(img=>img.decode())
    await checkPairs(page, variants, android ? 'android' : 'harmony', files)
    assert.deepEqual(errors,[])
    console.log(archive,keys.length,'verified, offline grid and detail OK')
  } finally {
    await page.close()
    rmSync(temp,{recursive:true,force:true})
  }
}
async function main() {
  const [manifest,...packages] = process.argv.slice(2)
  if (!packages.length) throw Error('Usage: node scripts/test-motions.cjs manifest.json phone.apk phone.hap')
  const snapshot = JSON.parse(readFileSync(manifest))
  assert.equal(snapshot.files.length,snapshot.total)
  const browser = await chromium.launch({channel:'chrome'})
  try {
    for (const archive of packages) await check(browser, archive, snapshot)
  } finally { await browser.close() }
}
main().catch(e=>{console.error(e);process.exitCode=1})
