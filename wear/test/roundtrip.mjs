import { spawn, execFileSync } from 'node:child_process'
import { createInterface } from 'node:readline'
import { globSync, existsSync } from 'node:fs'
import { homedir } from 'node:os'
import { delimiter } from 'node:path'
import assert from 'node:assert/strict'
import createWatch from '../../build/wear/engine.mjs'

const jar=globSync('caches/modules-2/files-2.1/com.vaadin.external.google/android-json/*/*/*.jar',
  {cwd:process.env.GRADLE_USER_HOME || homedir()+'/.gradle',withFileTypes:true})[0]
assert.ok(jar,'Run :android:testDebugUnitTest first to cache android-json.')
const cp=jar.parentPath+'/'+jar.name
const dest='build/wear/jvm'
const files=['Workout','Wire','PlanSet','TrainingOrder','SessionTools']
  .map(n=>'android/src/main/java/com/strengthvela/training/'+n+'.java').filter(f=>existsSync(f))
execFileSync('javac',['-encoding','UTF-8','-cp',cp,'-d',dest,...files,'wear/android/common/WristFrames.java','wear/test/Phone.java'])
const java=spawn('java',['-Dstdout.encoding=UTF-8','-cp',cp+delimiter+dest,'com.strengthvela.training.Phone'],
  {stdio:['pipe','pipe','inherit']})
try {
  const lines=createInterface({input:java.stdout})[Symbol.asyncIterator]()
  const out=[]
  let page,cache
  const watch=createWatch('',(raw,done)=>{cache=JSON.parse(raw);done(true)},raw=>{
    if(!JSON.parse(raw).receipt)out.push(raw)
  },p=>page=p)
  async function exchange(op) {
    const raw=out.shift()
    assert.ok(raw,op)
    assert.equal(JSON.parse(raw).op,op)
    java.stdin.write(raw+'\n')
    const parts=JSON.parse((await lines.next()).value)
    assert.ok(parts.length>1)
    for(const part of parts.reverse())watch.receive(part)
    assert.deepEqual(cache.queue,[])
    assert.equal(cache.conflict,false)
  }
  watch.tick()
  watch.tap('main')
  await exchange()
  assert.equal(page.title,'杠铃卧推')
  watch.tap('weight')
  watch.tap('right')
  watch.tap('main')
  await exchange('weight')
  assert.equal(page.value,'40.5 kg')
  watch.tap('count')
  watch.tap('left')
  watch.tap('main')
  await exchange('reps')
  watch.tap('main')
  await exchange('done')
  assert.equal(page.title,'组间休息')
  watch.tap('main')
  await exchange('rest')
  watch.tap('plan')
  watch.tap('slot11')
  watch.tap('right')
  watch.tap('main')
  await exchange('select')
  watch.tap('plan')
  watch.tap('slot12')
  watch.tap('main')
  await exchange('finish')
  assert.ok(cache.phone.endedAt)
  assert.equal(page.title,'训练已结束')
  console.log('PASS Android Workout + Wire ↔ wrist · 7 round trips including fragmented state')
} finally { java.stdin.end(); java.kill() }
