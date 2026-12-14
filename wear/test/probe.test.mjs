import test from 'node:test'
import assert from 'node:assert/strict'
import createWatch from '../../build/wear/engine.mjs'
import {createProbe} from '../../build/wear/probe.mjs'

function bench(){
  const b={raw:'',out:[],fail:false}
  b.restore=()=>b.phone=createProbe(b.raw,raw=>{
    if(b.fail)return false
    b.raw=raw
    return true
  })
  b.restore()
  b.w=createWatch('',(raw,done)=>{b.cache=JSON.parse(raw);done(true)},raw=>{
    if(!JSON.parse(raw).receipt)b.out.push(raw)
  },p=>b.face=p)
  b.exchange=()=>{
    const reply=b.phone.receive(b.out.shift())
    b.w.receive(reply)
    return JSON.parse(reply)
  }
  b.w.tick()
  b.w.tap('foot')
  b.exchange()
  return b
}

test('HarmonyOS synthetic peer: phone edit, watch edit, duplicate delivery and restore',()=>{
  const b=bench()
  b.phone.adjust()
  b.w.receive(b.phone.snapshot())
  assert.equal(b.face.value,'30.5 kg')
  b.w.tap('right')
  const raw=b.out[0]
  const reply=b.exchange()
  assert.equal(reply.ack.result,'ok')
  b.restore()
  assert.equal(JSON.parse(b.phone.receive(raw)).state.rev,reply.state.rev)
  assert.equal(b.cache.queue.length,0)
  assert.match(b.phone.label(),/31 kg/)
  b.w.tap('main')
  assert.equal(b.exchange().ack.result,'ok')
  b.w.tap('main')
  assert.equal(b.exchange().ack.result,'ok')
  b.w.tap('foot')
  b.w.tap('foot')
  b.w.tap('main')
  assert.ok(b.exchange().state.endedAt)
  assert.equal(b.face.title,'训练已结束')
})
test('HarmonyOS synthetic peer: no confirmation on storage failure, stale edits rejected',()=>{
  const b=bench()
  b.w.tap('right')
  b.fail=true
  assert.throws(()=>b.phone.receive(b.out[0]),/write/)
  assert.equal(b.cache.queue.length,1)
  b.fail=false
  b.phone.adjust()
  assert.equal(b.exchange().ack.result,'conflict')
  assert.match(b.face.tag,/未采纳/)
  b.w.tap('main')
  b.phone.reset()
  assert.equal(b.exchange().ack.result,'conflict')
  assert.equal(b.face.value,'30 kg')
})
