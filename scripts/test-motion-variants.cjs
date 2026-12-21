const assert = require('node:assert/strict')
const {createHash} = require('node:crypto')
const {readFileSync, existsSync, mkdirSync} = require('node:fs')
const {join} = require('node:path')

function inspect(folder, snapshot) {
  const manifest = join(folder, 'motions/variants.json')
  if (!existsSync(manifest)) {
    assert.ok(!snapshot.alternatives, 'Missing packaged motion variants')
    return null
  }
  const variants = JSON.parse(readFileSync(manifest, 'utf8'))
  assert.equal(variants.version, 1)
  const primary = new Map(snapshot.files.map(f => [f.key,f.sha256]))
  assert.equal(Object.keys(variants.items).length, snapshot.alternatives)
  for (const [key,item] of Object.entries(variants.items)) {
    assert.equal(primary.get(key), item.primarySha256, key)
    assert.deepEqual([item.primary,item.alternative].sort(), ['pin','plate'], key)
    assert.notEqual(item.primarySha256, item.sha256)
    const bytes = readFileSync(join(folder, 'motions', item.alternative, key+'.webp'))
    assert.equal(createHash('sha256').update(bytes).digest('hex'), item.sha256, key)
  }
  return variants
}

async function checkPairs(page, variants, host, files) {
  if (!variants) {
    assert.equal(await page.locator('.motion-choice').count(), 0)
    return
  }
  const shots = process.env.GANGJI_MOTION_SCREENSHOTS
  if (shots) mkdirSync(shots, {recursive:true})
  const close = () => page.locator('button[data-act=closeOverlay]').first().evaluate(el=>el.click())
  await close()
  const cases = await page.evaluate(items => {
    const index = window.GangjiGymIndex
    return window.EXERCISE_LIST.filter(ex => index.requirements.get(ex.k).some(c=>index.weighted.has(c)))
      .map(ex => ({key:ex.k, name:ex.n, allowed:index.needsType.get(ex.k), item:items[ex.k]}))
  }, Object.fromEntries(Object.entries(files).map(([id,file])=>[id, variants.items[file]])))
  assert.equal(cases.filter(row=>!row.allowed).length, Object.keys(variants.items).length)
  for (const {key,name,allowed,item} of cases) {
    const list = allowed ? [allowed] : [item.alternative,item.primary]
    assert.equal(!!item, !allowed, key)
    for (const type of list) {
      const expected = style => 'motions/'+(item && style === item.alternative ? style+'/' : '')+files[key]+'.webp'
      await page.evaluate(({key,type,name}) => {
        const ix = window.GangjiGymIndex
        const station = ix.requirements.get(key).find(id=>ix.weighted.has(id))
        const gym = {name:'回归测试场地', id:'pair-test', equipment:Object.keys(ix.labels), loading:{[station]:type}}
        strengthUpdate({app:{version:'test'},workout:null,personal:{name:'测试用户',gyms:{active:gym.id,items:[gym]}},
          history:[],templates:[],photos:[]})
        const field = document.querySelector('#lib-search')
        field.value = name
        field.dispatchEvent(new Event('input', {bubbles:true}))
      }, {key,type,name})
      const entry = page.locator('.lib-item[data-act=exDetail][data-key="'+key+'"]')
      assert.equal(await entry.locator('img').getAttribute('src'),expected(type),key)
      await entry.evaluate(row=>row.click())
      const detail = page.locator('.detail-stage')
      const image = detail.locator('img[data-motion]')
      const check = async style => {
        assert.equal(await image.getAttribute('src'),expected(style),key)
        await image.evaluate(img=>img.decode())
        assert.equal(await image.evaluate(img=>img.naturalWidth),360,key)
        const active = detail.locator('[data-act="motionType"][aria-pressed=true].on')
        if (allowed) assert.equal(await detail.locator('.motion-choice').count(),0,key)
        else assert.equal(await active.getAttribute('data-kind'),style,key)
      }
      await check(type)
      if (item) {
        if (shots && ['machine-seated-calf-raises','incline-machine-chest-press','machine-pec-fly'].includes(files[key])) {
          await page.waitForTimeout(400)
          await page.screenshot({path:join(shots,host+'-'+key+'-'+type+'.png')})
        }
        // Preview the other type. A preview must not modify the gym or the grid.
        const next = type === 'pin' ? 'plate' : 'pin'
        const other = detail.locator('[data-act=motionType][data-kind='+next+']')
        if (files[key] === 'incline-machine-chest-press') await other.click()
        else await other.evaluate(button=>button.click())
        await check(next)
        assert.equal(await entry.locator('img').getAttribute('src'),expected(type),key)
      }
      await close()
    }
  }
  await checkDragAndFallback(page, variants, host, shots, files)
  console.log(host, Object.keys(variants.items).length, 'dual exercises, both defaults and switches OK,',
    cases.filter(row=>row.allowed).length, 'restricted exercises OK')
}

async function checkDragAndFallback(page, variants, host, shots, files) {
  const key = await page.evaluate(()=>LEGACY_EXERCISE_KEYS['machine-pec-fly'])
  if (!variants.items[files[key]]) return
  const {station, primary, alternative} = variants.items[files[key]]
  await page.setViewportSize({width:344,height:742})
  await page.evaluate(({key,station}) => {
    const gym = {id:'both',name:'两种机型',equipment:[station],loading:{[station]:'both'}}
    strengthUpdate({app:{version:'test'},workout:null,personal:{name:'测试用户',theme:'dark',
      gyms:{active:gym.id,items:[gym]}},history:[],templates:[],photos:[]})
    const input = document.querySelector('#lib-search')
    input.value = window.EXERCISE_LIST.find(e=>e.k===key).n
    input.dispatchEvent(new Event('input',{bubbles:true}))
  }, {key,station})
  await page.locator('.lib-item[data-key="'+key+'"]').click()
  const detail = page.locator('.detail-stage')
  const image = detail.locator('img[data-motion]')
  const src = 'motions/'+files[key]+'.webp'
  assert.equal(await image.getAttribute('src'),src)
  await detail.locator('.motion-choice .glass-lens').waitFor()
  const button = type=>detail.locator('button[data-kind='+type+']')
  await button(primary).scrollIntoViewIfNeeded()
  await page.waitForTimeout(350)
  for (const type of [primary, alternative]) {
    if (type !== primary) {
      const a = await button(primary).boundingBox()
      const b = await button(alternative).boundingBox()
      await page.mouse.move(a.x+a.width/2, a.y+a.height/2)
      await page.mouse.down()
      await page.mouse.move(b.x+b.width/2, b.y+b.height/2, {steps:10})
      await page.mouse.up()
      await page.waitForTimeout(420)
      assert.equal(await image.getAttribute('src'),'motions/'+alternative+'/'+files[key]+'.webp')
    }
    const active = await button(type).boundingBox()
    const lens = await detail.locator('.motion-choice .glass-lens').boundingBox()
    assert(Math.abs(active.x-lens.x)<2 && Math.abs(active.width-lens.width)<2, 'Misaligned type selector')
    await image.evaluate(img=>img.decode())
  }
  if (shots) await page.screenshot({path:join(shots,host+'-dark.png')})
  // Simulate an incomplete optional-media installation without editing either archive.
  await image.evaluate(img=>{img.src='motions/plate/missing-test-variant.webp'})
  await page.waitForFunction(src=>document.querySelector('.detail-stage img')?.getAttribute('src')===src,src)
  await image.evaluate(img=>img.decode())
  assert.match(await detail.locator('.motion-caption').textContent(), /已显示/)
  assert.equal(await detail.locator('.motion-choice').count(),0)
  assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
  if (shots) await page.screenshot({path:join(shots,host+'-fallback.png')})
}

module.exports = {inspect, checkPairs}
