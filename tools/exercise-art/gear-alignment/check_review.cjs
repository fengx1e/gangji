// Smoke-test the generated, fully local audit alongside the ordinary phone tests.
const {chromium} = require('playwright')
const {readFileSync, existsSync, mkdirSync} = require('node:fs')
const {join, resolve} = require('node:path')
const {pathToFileURL} = require('node:url')
const assert = require('node:assert/strict')

async function main() {
  if (!process.argv[2]) throw Error('Pass the release folder')
  const root = resolve(process.argv[2])
  const db = JSON.parse(readFileSync(join(root, 'audit/relations.json'), 'utf8'))
  const path = pathToFileURL(join(root, '核查对照.html')).href
  const shots = join(root, 'audit/screenshots')
  mkdirSync(shots,{recursive:true})
  assert.equal(db.scenes.filter(s=>s.issue).length,19)
  assert.equal(db.scenes.filter(s=>s.match).length,35)
  assert.equal(db.scenes.filter(s=>s.tests.length).length,33)
  assert.equal(db.scenes.filter(s=>s.camera).length,2)
  assert.equal(db.motions.length,128)
  assert.equal(db.motions.filter(s=>db.media[s.key].in01).length,16)
  let total = 0
  for (const row of db.scenes) {
    for (const suffix of ["","-side"]) {
      assert(existsSync(join(root,"audit/models/"+row.key+suffix+row.ext)),row.key)
      if(row.prior) assert(existsSync(join(root,"audit/before/"+row.key+suffix+".webp")),row.key)
    }
    for (const key of row.media) {
      const entry = db.media[key]
      assert(entry.gear.includes(row.key), key)
      const kind = entry.other && entry.other === row.kind ? row.kind+'/' : ''
      assert(existsSync(join(root,'assets/motions/'+kind+key+'.webp')), key)
      total++
    }
  }
  assert.equal(total,db.meta.pairs)
  const browser = await chromium.launch({channel:'chrome'})
  const page = await browser.newPage({viewport:{width:1260, height:928}})
  const errors = []
  page.on('pageerror',err=>errors.push(err.message))
  page.on('requestfailed',r=>{if(r.failure()?.errorText!=='net::ERR_ABORTED')errors.push(r.url())})
  page.on('request',r=>{if(!r.url().startsWith('file:'))errors.push(r.url())})
  const shot = async name=>{
    await page.locator('main img').evaluateAll(images=>Promise.all(images.map(i=>i.decode())))
    await page.screenshot({path:join(shots,name+'.png')})
  }
  try {
    await page.goto(path)
    assert.equal(await page.locator('.entry').count(),131)
    await shot('calf')
    await page.locator('[data-gear="seatcalf-pin"]').click()
    assert.match(await page.locator('main .plate img').last().getAttribute('src'),/motions\/pin\//)
    await page.locator('[data-view="side"]').click()
    await page.locator('[data-version="old"]').click()
    await page.locator('[data-filter="issue"]').click()
    assert.equal(await page.locator('.entry').count(),19)
    await page.locator('[data-entry="seatedcurl-plate"]').click()
    await page.locator('[data-view="prior"]').click()
    await shot('seat-before')
    await page.locator('[data-view="front"]').click()
    await page.locator('main .checks summary').click()
    assert.match(await page.locator('main .checks').innerText(),/36\.17 mm/)
    await shot('seat-after')
    await page.locator('[data-entry="donkey-plate"]').click()
    await page.locator('[data-view="priorSide"]').click()
    assert.match(await page.locator('main .plate img').first().getAttribute('src'),/before\/donkey-plate-side.webp/)
    await page.locator('[data-view="side"]').click()
    await shot('donkey-side')
    await page.locator('[data-filter=all]').click()
    await page.locator('#q').fill('离心北欧挺')
    await page.locator('[data-entry="nordic"]').click()
    assert.equal(await page.locator('#select option[value="eccentric-nordic-assisted"]').count(),0)
    assert.equal(await page.locator('a[href="assets/motions/eccentric-nordic-assisted.webp"]').count(),1)
    await page.locator('[data-tab=motions]').click()
    await page.locator('[data-filter=critical]').click()
    assert.equal(await page.locator('.entry').count(),13)
    await page.locator('[data-filter=all]').click()
    await page.locator('#q').fill('上斜器械推胸')
    await page.locator('[data-entry="incline-machine-chest-press"]').click()
    await shot('motion')
    await page.locator('[data-gear="upperpress-plate"]').click()
    await shot('press')
    await page.locator('#help').click()
    await page.locator('#done').click()
    for (const width of [320, 390, 768, 860, 1260]) {
      await page.setViewportSize({width,height:844})
      if(width===390) await shot('mobile')
      const result=await page.evaluate(()=>{
        const bad = []
        const verify = item=>{
          if(document.documentElement.scrollWidth>innerWidth+1) bad.push(item.key)
          for(const image of document.querySelectorAll('main .plate img')) {
            if(!image.getAttribute('src')||image.getAttribute('src').includes('undefined'))bad.push(item.key)
          }
        }
        for (const group of ['scenes','motions']) {
          tab=group;mode='all';document.querySelector('#q').value='';rebuild()
          for(const item of db[group]) {
            reset(item.key)
            detail()
            verify(item)
            if(group==='scenes' && item.media.length>0) {
              const last=item.media.at(-1)
              if(!document.querySelector('main select') || document.querySelectorAll('main .plate img').length!==2)bad.push(item.key)
              selected=last;detail()
              const src=document.querySelectorAll('main .plate img')[1]?.getAttribute('src')
              if(!src?.endsWith('/'+last+'.webp'))bad.push(item.key)
            }
          }
        }
        return [...new Set(bad)]
      })
      assert.deepEqual(result,[],String(width)+'px '+result.join(','))
    }
    if(db.meta.player) {
      await page.setViewportSize({width:1260, height:904})
      await page.goto(path+'#key=machine-back-extension&variant')
      await page.locator('[data-entry="back-pin"][aria-current="true"]').waitFor()
      const link=page.locator('.frames[href$="&variant"]')
      assert.match(await link.getAttribute('href'),/#key=machine-back-extension&variant$/)
      const [player]=await Promise.all([page.waitForEvent('popup'),link.click()])
      await player.waitForLoadState()
      await player.waitForFunction(()=>document.querySelector('#frame')?.textContent.includes('/ 90'))
      assert.match(await player.locator('body').innerText(),/坐姿器械背伸/)
      await player.close()
      await page.goto(path+'#key=lyd_0967')
      await page.locator('[data-entry="lyd_0967"][aria-current="true"]').waitFor()
      assert.equal(await page.locator('.frames').count(),1)
      const problems=await page.evaluate(()=>{
        const invalid=[]
        for(const [k,item] of Object.entries(db.media)){
          for(const variant of [false,true]){
            if(variant?!item.other:!item.decision)continue
            history.replaceState(null,'','#key='+k+(variant?'&variant':''))
            openLink()
            if(k==='eccentric-nordic-assisted') {
              if(focus!=='nordic')invalid.push(k)
              continue
            }
            const matches=[...document.querySelectorAll('main a.frames')].some(anchor=>
              anchor.hash==='#key='+k+(variant?'&variant':''))
            const group=variant||!item.flagged?'scenes':'motions'
            if(selected!==k||tab!==group||!matches)invalid.push(k)
            if(variant && gear[focus].kind!==item.primary)invalid.push(k)
          }
        }
        return invalid
      })
      assert.deepEqual(problems,[])
    }
    assert.deepEqual(errors,[])
    console.log('Review OK:',db.scenes.length,'scenes,',db.motions.length,'decisions,',total,'links, 5 viewports')
  } finally {
    await browser.close()
  }
}
main().catch(err=>{console.error(err);process.exitCode=1})
