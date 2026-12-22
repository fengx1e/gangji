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
  if(peer)f.tap('main')
  return f
}
function state({ack,rev=4,epoch='abc',session='active',weight=300,endedAt=0}={}) {
  return {v:2,type:'state',at:Date.now(),ack,state:{
    epoch,session,rev,startedAt:1000,endedAt,selected:1,restUntil:0,restSeconds:90,
    moves:[{name:'卧推',sets:[[1,weight,8,0],[2,300,8,0]]}],finishSupported:true
  }}
}
test('watch cannot start or archive a workout without the phone',()=>{
  const f=fixture()
  f.tap('right','main','unit','foot','main')
  assert.equal(f.page.main,'连接手机')
  assert.equal(f.page.running,false)
  assert.equal(f.saved,0)
  const paired=fixture({peer:true})
  assert.equal(paired.page.running,false)
  paired.receive()
  assert.equal(paired.page.running,true)
  assert.ok(!('local' in paired.read()) && !('archive' in paired.read()))
})
test('broken storage never gets overwritten',()=>{
  for (const seed of ['bad','{}',JSON.stringify({...fixtureRecord(),queue:[null]})]) {
    const f=fixture({seed})
    f.tap('main','foot')
    assert.equal(f.saved,0)
    assert.equal(f.page.title,'读取记录失败')
  }
  function fixtureRecord() { const f=fixture({peer:true}); f.receive(); return f.read() }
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
test('taps of an earlier workout survive the next one, a reboot, and its end',()=>{
  const f=fixture({peer:true})
  f.receive()
  f.tap('main')
  f.tap('foot','foot','main')
  const [done,finish]=f.read().queue
  assert.deepEqual([done.op,finish.op],['done','finish'])
  // The phone finished that workout out of reach and has started another.
  f.receive({rev:9,session:'next',weight:500})
  assert.deepEqual(f.read().queue,[done,finish])
  assert.equal(f.read().conflict,false)
  // The old finish neither hides nor ends the new workout, and old taps do not mark its sets.
  assert.equal(f.page.title,'卧推')
  assert.equal(f.page.value,'50 kg')
  f.boot()
  assert.equal(f.page.title,'卧推')
  f.receive({rev:10,session:'next',endedAt:Date.now()})
  assert.deepEqual(f.read().queue,[done,finish])
  f.boot()
  assert.notEqual(f.page.title,'读取记录失败')
  f.receive({rev:10,session:'next',endedAt:Date.now(),ack:{client:done.client,seq:done.seq,result:'ok'}})
  assert.deepEqual(f.out.at(-1),finish)
  // Phones that cannot add late sets answer "closed": the queue still drains and the loss is shown.
  f.receive({rev:10,session:'next',endedAt:Date.now(),ack:{client:finish.client,seq:finish.seq,result:'closed'}})
  assert.equal(f.read().queue.length,0)
  assert.equal(f.read().conflict,true)
})
test('a finished workout still drops its own queue, and another phone data set drops all',()=>{
  for (const params of [{rev:9,endedAt:Date.now()},{rev:1,epoch:'other',session:'next'}]) {
    const f=fixture({peer:true})
    f.receive()
    f.tap('main')
    f.receive(params)
    assert.equal(f.read().queue.length,0)
    assert.equal(f.read().conflict,true)
  }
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
  assert.equal(f.page.main,'连接手机')
  assert.equal(f.read().archive,undefined)
})

// LateSets on the phone relies on this. vela/test/sync.test.mjs has the same check.
test('a question at the shown revision is answered at once with the queue size and leaves the queue alone',()=>{
  const f=fixture({peer:true})
  f.receive()
  const ask=request=>{
    const frame=state({endedAt:Date.now()})
    frame.request=request
    frame.state.moves=[]
    const from=f.out.length
    f.w.receive(JSON.stringify(frame))
    return f.out.slice(from).filter(x=>x.receipt).map(x=>[x.request,x.pending])
  }
  assert.deepEqual(ask(50),[[50,0]])
  f.tap('main')
  assert.deepEqual(ask(51),[[51,1]])
  assert.deepEqual(ask(52),[[52,1]])
  assert.equal(f.read().queue.length,1)
  assert.equal(f.read().conflict,false)
  assert.equal(f.read().phone.endedAt,0)
})
test('a finished state arriving before the finish receipt is not reported as a loss',()=>{
  const f=fixture({peer:true})
  f.receive()
  f.tap('foot','foot','main')
  f.receive({rev:5,endedAt:Date.now()})
  assert.equal(f.read().queue.length,0)
  assert.equal(f.read().conflict,false)
})
test('card edits stay local until confirmed, decimal pad rejects extra precision and supports undo',()=>{
  const f=fixture({peer:true})
  f.receive()
  f.tap('weight','right','unit','4','2','dot','5','8')
  assert.equal(f.page.value,'42.5 kg')
  assert.equal(f.read().phone.moves[0].sets[0][1],300)
  f.tap('back','7','main','count','unit','1','dot','2','main')
  assert.equal(f.page.weight,'42.7')
  assert.equal(f.page.count,'12')
  f.tap('count','right','foot')
  assert.equal(f.page.count,'12')
})
test('wheel uses Vela labels and requires explicit confirmation before discarding',()=>{
  const f=fixture({peer:true})
  f.receive()
  f.tap('plan')
  assert.deepEqual(f.page.slots.map(s=>s.label),['继续本组','卧推  0/2','切换组次','完成训练','放弃训练','断开联动'])
  f.tap('slot4')
  assert.equal(f.page.kind,'confirm')
  f.tap('foot','slot0')
  assert.equal(f.read().queue.length,0)
  f.tap('plan','slot4','main')
  assert.equal(f.read().queue[0].op,'finish')
  assert.equal(f.read().queue[0].value,0)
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
  assert.equal(f.page.main,'连接手机')
})
