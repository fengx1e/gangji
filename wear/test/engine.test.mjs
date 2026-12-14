import test from 'node:test'
import assert from 'node:assert/strict'
import createWatch from '../../build/wear/engine.mjs'

function fixture({peer=false,async=false,seed=''}={}) {
  const f={raw:seed,out:[],writes:[],saved:0}
  f.boot=()=>{
    f.w=createWatch(f.raw,(data,done)=>{
      const save=ok=>{ if(ok){ f.raw=data; f.saved++ } done(ok) }
      if(async)f.writes.push(save)
      else save(true)
    },peer?raw=>f.out.push(JSON.parse(raw)):null,p=>f.page=p)
    f.w.tick()
  }
  f.read=()=>JSON.parse(f.raw)
  f.tap=(...keys)=>keys.forEach(k=>f.w.tap(k))
  f.receive=(params={})=>f.w.receive(JSON.stringify(state(params)))
  f.boot()
  if(peer)f.tap('foot')
  return f
}
function state({ack,rev=4,epoch='abc',session='active',weight=300,endedAt=0}={}) {
  return {v:2,type:'state',at:Date.now(),ack,state:{
    epoch,session,rev,startedAt:1000,endedAt,selected:1,restUntil:0,restSeconds:90,
    moves:[{name:'卧推',sets:[[1,weight,8,0],[2,300,8,0]]}],finishSupported:true
  }}
}
test('single exercise, edit and recover absolute deadline, skip, finish, inspect', t=>{
  t.mock.timers.enable({apis:['Date'],now:1700000000000})
  const f=fixture()
  f.tap('right','main','right','unit','left','main')
  assert.equal(f.page.value,'01:30')
  f.tap('right')
  t.mock.timers.tick(15000)
  f.boot()
  assert.equal(f.page.value,'01:25')
  f.tap('main','main','main','main','main','main')
  assert.equal(f.page.value,'3 / 3 组')
  assert.equal(f.read().archive.length,1)
  f.tap('main')
  assert.equal(f.page.value,'30.5×7')
})
test('can jump to another set and cancel a discard',()=>{
  const f=fixture()
  f.tap('main','foot','right','main')
  assert.equal(f.read().local.selected,2)
  f.tap('plan','slot4','foot','slot0')
  assert.ok(f.read().local)
  f.tap('plan','slot4','main')
  assert.equal(f.read().local,null)
  assert.equal(f.read().archive.length,0)
})
test('keeps only latest five on-watch records',()=>{
  const f=fixture()
  for(let i=0;i<6;i++) {
    for(let j=0;j<i;j++)f.tap('right')
    f.tap('main','main','foot','foot','main','foot')
  }
  f.boot()
  assert.equal(f.read().archive.length,5)
  f.tap('foot')
  assert.equal(f.page.title,'引体向上')
})
test('broken storage never gets overwritten',()=>{
  for (const seed of ['bad','{}',JSON.stringify({...fixtureRecord(),queue:[null]})]) {
    const f=fixture({seed})
    f.tap('main','foot')
    assert.equal(f.saved,0)
    assert.equal(f.page.title,'读取记录失败')
  }
  function fixtureRecord() { const f=fixture(); f.tap('main'); return f.read() }
})
test('storage is a barrier for ack, editing and sends, failed writes roll back',()=>{
  const f=fixture({peer:true,async:true})
  f.receive()
  assert.equal(f.out.length,1)
  f.writes.shift()(true)
  f.tap('right','right')
  assert.equal(f.writes.length,1)
  assert.ok(!f.out.some(x=>x.type==='event'))
  f.writes.shift()(false)
  assert.match(f.page.tag,/写入失败/)
  assert.equal(f.page.value,'30 kg')
  f.tap('right')
  f.receive({rev:3})
  f.receive({rev:5,weight:500})
  f.writes.shift()(true)
  f.writes.shift()(true)
  assert.equal(f.page.value,'50 kg')
  assert.equal(f.read().queue.length,1)
})
test('reassembly out of order, duplicate parts and unchanged frames',()=>{
  const f=fixture({peer:true})
  const chunks=JSON.stringify(state()).match(/.{1,60}/gu)
  for(const i of [2,2,...chunks.map((_,i)=>i).reverse()]) {
    f.w.receive({v:2,type:'part',id:7,index:i,total:chunks.length,data:chunks[i]})
  }
  assert.equal(f.page.title,'卧推')
  f.receive()
  assert.equal(f.saved,1)
  assert.equal(f.out.at(-1).receipt,true)
})
test('replay survives reboot and only matching head ACK is accepted',()=>{
  const f=fixture({peer:true})
  f.receive()
  f.tap('right','right')
  const [head,tail]=f.read().queue
  f.boot()
  f.receive({ack:{client:head.client,seq:tail.seq,result:'ok'}})
  assert.equal(f.read().queue.length,2)
  assert.deepEqual(f.out.at(-1),head)
  f.receive({rev:5,weight:305,ack:{client:head.client,seq:head.seq,result:'ok'}})
  assert.deepEqual(f.out.at(-1),tail)
  f.receive({rev:6,weight:310,ack:{client:head.client,seq:tail.seq,result:'duplicate'}})
  assert.equal(f.read().queue.length,0)
  assert.equal(f.page.value,'31 kg')
})
test('retire old phone epochs, ignore stale revisions and expose conflicts',()=>{
  const f=fixture({peer:true})
  f.receive()
  f.tap('main')
  f.receive({rev:3,weight:900})
  assert.equal(f.read().phone.rev,4)
  f.receive({rev:1,epoch:'new',session:'fresh',weight:500})
  f.receive({rev:10})
  assert.equal(f.read().queue.length,0)
  assert.match(f.page.tag,/未采纳/)
  assert.equal(f.page.value,'50 kg')
})
test('remote finish stays pending until the authoritative state arrives',()=>{
  const f=fixture({peer:true})
  f.receive()
  f.tap('foot','foot','main')
  const e=f.read().queue[0]
  assert.equal(e.op,'finish')
  assert.equal(f.page.title,'等待手机确认')
  f.receive({rev:5,endedAt:Date.now(),ack:{client:e.client,seq:e.seq,result:'ok'}})
  f.tap('foot')
  assert.equal(f.page.main,'腕上开始')
  assert.deepEqual(f.read().archive,[])
})

test('card edits stay local until confirmed, decimal pad rejects extra precision and supports undo',()=>{
  const f=fixture()
  f.tap('main','weight','right','unit','4','2','dot','5','8')
  assert.equal(f.page.value,'42.5 kg')
  assert.equal(f.read().local.moves[0].sets[0][1],400)
  f.tap('back','7','main','count','unit','1','dot','2','main')
  assert.equal(f.page.weight,'42.7')
  assert.equal(f.page.count,'12')
  f.tap('count','right','foot')
  assert.equal(f.page.count,'12')
})
test('wheel uses Vela labels and requires explicit confirmation before discarding',()=>{
  const f=fixture()
  f.tap('main','plan')
  assert.deepEqual(f.page.slots.map(s=>s.label),['继续本组','深蹲  0/3','切换组次','完成训练','放弃训练'])
  f.tap('slot4')
  assert.equal(f.page.kind,'confirm')
  f.tap('foot','slot0')
  assert.ok(f.read().local)
  f.tap('plan','slot4','main')
  assert.equal(f.read().local,null)
})
test('a phone-side revision cancels the stale edit before any watch event can be queued',()=>{
  const f=fixture({peer:true})
  f.receive()
  f.tap('weight','unit','3','5')
  f.receive({rev:5,weight:475})
  assert.equal(f.page.kind,'group')
  assert.equal(f.page.weight,'47.5')
  assert.equal(f.read().queue.length,0)
})

test('paused phone sessions cannot be edited from the wrist, including after reconnect',()=>{
  const f=fixture({peer:true})
  const frame=state()
  frame.state.pausedAt=Date.now()
  f.w.receive(frame)
  f.w.connected()
  f.tap('weight','right','main','plan')
  assert.equal(f.page.title,'训练已暂停')
  assert.ok(!f.out.some(p=>p.type==='event'))
  f.tap('foot')
  assert.equal(f.page.main,'腕上开始')
})
