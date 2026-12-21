import * as steps from '../src/common/steps.js'
import * as wheel from '../src/common/wheel.js'
import * as form from '../src/common/form.js'
import * as edge from '../src/common/edge.js'
import * as standalone from '../src/common/standalone.js'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { test } from 'node:test'
import * as protocol from '../src/common/protocol.js'
import * as theme from '../src/common/theme.js'

// Replace only the device adapters. The watch coordinator and wire format run unchanged.
const functionBody = readFileSync(new URL('../src/common/sync.js', import.meta.url), 'utf8')
  .replace(/^import .*$/gm, '')
  .replace('export default new Sync()', 'return new Sync()')

function fixture() {
  let incoming, closed, opens = 0
  const sent = []
  const open = (receive, _onOpen, fail) => {
    incoming = receive
    closed = fail
    opens++
    return {}
  }
  const disk = { save: (_cache, done) => done(), saveLibrary: (_data, done) => done() }
  const sync = new Function('eventFor', 'LIMIT', 'PartReceiver', 'preview', 'VERSION', 'paletteSignature', 'sanitizeWatchPalette',
    'open', 'send', 'disk', 'standalone', functionBody)(
    protocol.eventFor, protocol.LIMIT, protocol.PartReceiver, protocol.preview, protocol.VERSION,
    theme.paletteSignature, theme.sanitizeWatchPalette, open, (_channel, frame, fail, done) => { sent.push(frame); if (done) done() }, disk, standalone)
  sync.loaded = true
  sync.connect()
  return { sync, sent, disk, receive: (frame) => incoming(frame), close: () => closed(1006), opens: () => opens }
}

test('a reconnect verifies an already-cached state by echoing the request id', () => {
  const { sync, sent, receive } = fixture()
  const state = { epoch: 'phone', rev: 18, session: 'workout', endedAt: 0, selected: 1,
    moves: [{ name: '卧推', sets: [[1, 425, 8, 0]] }] }
  sync.cache.state = state
  const frame = { v: 2, type: 'state', at: Date.now(), request: 731, state }
  receive(frame)
  assert.deepEqual(sent.at(-1), { v: 2, type: 'hello', epoch: 'phone', seen: 18, receipt: true, request: 731, pending: 0 })
  const count = sent.length
  receive({ ...frame, state: { ...state, rev: 17 } })
  assert.equal(sent.length, count)
  assert.equal(sync.state().rev, 18)
})

test('a closed channel is reopened and requests state again', () => {
  const { sync, sent, close, opens } = fixture()
  close()
  sync.pulse()
  assert.equal(opens(), 1)
  assert.equal(sync.channel, null)
  sync.nextConnectAt = 0
  sync.pulse()
  assert.equal(opens(), 2)
  assert.equal(sent.at(-1).type, 'hello')
  assert.equal(sent.at(-1).receipt, false)
})

test('finishing waits for phone authority and survives an offline request', () => {
  const { sync, sent, receive } = fixture()
  const state = { epoch: 'phone', rev: 18, session: 'workout', endedAt: 0, selected: 1, finishSupported: true,
    moves: [{ name: '卧推', sets: [[1, 425, 8, 0]] }] }
  sync.cache.state = state
  sync.mutate('finish', 1)
  sync.mutate('finish', 0)
  assert.equal(sync.cache.pending.length, 1)
  assert.equal(sync.finishPending(), true)
  assert.equal(protocol.active(sync.state()), true)
  assert.equal(sent.length, 0)

  const at = Date.now()
  receive({ v: 2, type: 'state', at, state })
  assert.equal(sent.at(-1).op, 'finish')
  assert.equal(sent.at(-1).value, 1)
  receive({ v: 2, type: 'state', at, state: { ...state, rev: 19, endedAt: at } })
  assert.equal(sync.cache.pending.length, 0)
  assert.equal(sync.finishPending(), false)
  assert.equal(protocol.active(sync.state()), false)
  assert.equal(sent.at(-1).receipt, true)
})

test('watch only offers a finish event when the phone supports it', () => {
  const state = { epoch: 'phone', session: 'workout', endedAt: 0, moves: [] }
  const at = Date.now()
  assert.equal(protocol.eventFor(state, 'watch-test', 1, 'finish', 0, at), null)
  const compatible = { ...state, finishSupported: true }
  assert.equal(protocol.eventFor(compatible, 'watch-test', 1, 'finish', 0, at).value, 0)
  assert.equal(protocol.eventFor(compatible, 'watch-test', 1, 'finish', 2, at), null)
})

test('taps queued while offline reach the phone after reconnect with their original time', () => {
  const { sync, sent, receive } = fixture()
  const state = { epoch: 'phone', rev: 4, session: 'workout', endedAt: 0, selected: 1, restSeconds: 90,
    restUntil: 0, restSet: 0, restToken: 0, restStarted: 0,
    moves: [{ name: '卧推', sets: [[1, 425, 8, 0], [2, 425, 8, 0]] }] }
  sync.cache.state = state
  sync.lastMessage = 0
  const at = Date.now()
  sync.mutate('done', 1)
  assert.equal(sent.filter(frame => frame.type === 'event').length, 0)
  assert.equal(sync.state().restUntil > at, true)
  sync.lastHello = 0
  sync.pulse()
  assert.equal(sent.at(-1).type, 'hello')
  assert.equal(sent.at(-1).pending, 1)
  receive({ v: 2, type: 'state', at: Date.now(), state })
  const event = sent.filter(frame => frame.type === 'event').at(-1)
  assert.equal(event.op, 'done')
  assert.equal(event.i, 1)
  assert.equal(Math.abs(event.at - at) < 1000, true)
  receive({ v: 2, type: 'state', at: Date.now(), state: { ...state, rev: 5 },
    ack: { client: event.client, seq: event.seq, result: 'ok' } })
  assert.equal(sync.cache.pending.length, 0)
})

test('independent recording survives concurrent phone state and clears only on matching archive receipt',()=>{
  const {sync,receive,sent}=fixture()
  sync.standalone()
  sync.mutate('weight',475,1)
  sync.mutate('done',1,1)
  const frame={v:protocol.VERSION,type:'state',at:Date.now(),state:{epoch:'phone',session:'another',rev:2,endedAt:0,moves:[]}}
  receive(frame)
  assert.equal(sync.state().moves[0].sets[0][1],475)
  sync.mutate('finish',1)
  assert.equal(sync.state().session,'another')
  const archive=sync.cache.archives[0]
  assert.equal(archive.moves.length,1)
  assert.deepEqual(archive.moves[0].sets,[[1,475,10,1]])
  receive({...frame,ack:{archive:'other'}})
  assert.equal(sync.cache.archives.length,1)
  receive({...frame,ack:{archive:archive.session}})
  assert.equal(sync.cache.archives.length,0)
})

function idleFrame(at, tag, names) {
  const plans = names.map(name => ({ name, restSeconds: 35, selected: 1, marks: {1:{d:2500}},
    moves: [{key:'gj_0211',name:'健走',log:'distance_time',sets:[[1,0,2100,0]]}] }))
  return {v:2, type:'state', at, state:{epoch:'phone',rev:1,session:'',moves:[]},
    library:{tag,plans,total:plans.length}}
}

test('only complete committed template snapshots replace the last usable library', () => {
  const {sync,receive,sent,disk}=fixture()
  sync.hello(false)
  assert.equal(sent.at(-1).plansTag,'')
  const now = Date.now()
  receive(idleFrame(now,'old',['旧版']))
  const next = JSON.stringify(idleFrame(now+1,'new',['新版']))
  const parts = next.match(/.{1,170}/g).map((data,index,all) => ({v:2,type:'part',id:11,index,total:all.length,data}))
  receive(parts[0])
  assert.equal(sync.library.tag,'old')
  let commit
  disk.saveLibrary = (_library, done) => { commit = done }
  parts.slice(1).forEach(receive)
  assert.equal(sync.library.tag,'old')
  commit()
  assert.equal(sync.library.tag,'new')
  sync.lastPlansRequest = 0
  sync.hello(false)
  assert.equal(sent.at(-1).plansTag,'new')
  disk.saveLibrary = (value,ok,fail) => fail()
  receive(idleFrame(now+2,'failed',[]))
  assert.equal(sync.library.tag,'new')
  disk.saveLibrary = (value,ok) => ok()
  receive(idleFrame(now+3,'deleted',[]))
  assert.deepEqual(sync.library.plans,[])
  receive(idleFrame(now+1,'stale',['旧版']))
  assert.equal(sync.library.tag,'deleted')
})

test('cold offline start edits a separate copy and a large session survives a retry until acknowledgement', () => {
  const {sync,sent,disk,receive}=fixture()
  const now = Date.now()
  const saved = idleFrame(now,'saved',['断网训练'])
  const plan = saved.library.plans[0]
  for (let i=2;i<=18;i++) {
    plan.moves[0].sets.push([i,0,1200,0])
    plan.marks[i]={ d:2000,rest:60,target:{min:0,max:0,effort:0} }
  }
  sync.loaded=false
  disk.loadLibrary = done => done({...saved.library,epoch:'phone'})
  disk.load = done => done(null)
  sync.load()
  sync.standalone('bar',false,sync.library.plans[0])
  assert.equal(sync.state().restSeconds,35)
  sync.mutate('distance',2750,1)
  sync.mutate('reps',2150,1)
  for (let i=1;i<=18;i++) sync.mutate('done',1,i)
  assert.equal(plan.moves[0].sets[0][2],2100)
  assert.equal(plan.marks[1].d,2500)
  sync.mutate('finish',1)
  assert.equal(sent.filter(p=>p.type==='archivePart').length,0)
  receive(idleFrame(now+20,'removed',[]))
  const parts = sent.filter(p=>p.type==='archivePart')
  assert.ok(parts.length>1)
  const item = JSON.parse(parts.map(p=>p.data).join(''))
  assert.equal(item.moves[0].sets[0][2],2150)
  assert.equal(item.marks[1].d,2750)
  assert.equal(item.moves[0].sets.length,18)
  sync.nextEventAt=0
  sync.sendPending()
  assert.equal(sent.filter(p=>p.type==='archivePart').length,parts.length*2)
  receive({...saved,ack:{archive:item.session}})
  assert.equal(sync.cache.archives.length,0)
})

// Exercise the page handlers together, with device-only adapters replaced.
function pageFor(sync) {
  const source = readFileSync(new URL('../src/pages/index/index.ux', import.meta.url), 'utf8')
    .split('<script>')[1].split('</script>')[0].replace(/^import .*$/gm, '').replace('export default {', 'return {')
  const bindings = { ...steps, ...standalone, ...protocol, ...theme, ...form, ...edge, ...wheel,
    sync, brightness:{setKeepScreenOn() {}}, vibrator:{vibrate() {}} }
  const page = new Function(...Object.keys(bindings),source)(...Object.values(bindings))
  Object.assign(page,page.private,{shown:true})
  sync.render = (...args) => page.paint(...args)
  sync.update()
  return page
}

test('page selects an offline phone plan and edits distance and time without mutating its template', () => {
  const {sync,receive}=fixture()
  receive(idleFrame(Date.now(),'p',['晨练']))
  const page=pageFor(sync)
  page.solo()
  assert.equal(page.wheelRows[0].name,'晨练')
  page.tapSlot(0)
  assert.equal(page.view,'group')
  assert.equal(page.leftUnit,'m')
  assert.equal(page.rightUnit,'秒')
  page.editWeight()
  for(const k of '3120') page.key(k)
  page.confirmPad()
  page.editReps()
  for(const k of '2005') page.key(k)
  page.confirmPad()
  page.complete()
  assert.equal(page.view,'overview')
  page.tapSlot(page.wheelRows.findIndex(r=>r.type==='finish'))
  page.confirmFinish()
  assert.equal(page.view,'idle')
  const item=sync.cache.archives[0]
  assert.equal(item.name,'晨练')
  assert.equal(item.moves[0].sets[0][2],2005)
  assert.equal(item.marks[1].d,3120)
  assert.equal(sync.library.plans[0].marks[1].d,2500)
})

test('page timer pauses, accepts a manual total, supports cancel and returns to idle after save', () => {
  const {sync}=fixture()
  const page=pageFor(sync)
  page.solo()
  page.tapSlot(page.wheelRows.findIndex(r=>r.id==='walk'&&!r.estimate))
  assert.equal(page.view,'cardio')
  sync.cardio().running-=30000
  sync.cache.solo.startedAt-=30000
  page.toggleTimer()
  page.editSteps()
  for(const k of '15432') page.key(k)
  page.confirmPad()
  assert.match(page.stepLabel,/手填 15432/)
  page.askDiscard()
  page.overview()
  page.saveCardio()
  page.confirmFinish()
  assert.equal(page.view,'idle')
  assert.equal(sync.cache.archives[0].notes.lyd_1032,'手填 15432 步')
})

test('watch only uses banter after opt-in and keeps discard explicit', () => {
  const {sync,receive}=fixture()
  const page=pageFor(sync)
  const frame=idleFrame(Date.now(),'demo',[])
  assert.equal(page.banter,false)
  receive({...frame,banter:true})
  assert.equal(page.banter,true)
  sync.standalone()
  page.complete()
  assert.equal(page.restLabel,'挺能干啊')
  sync.cache.solo.restStarted-=3000
  sync.update()
  assert.equal(page.restLabel,'喘口气')
  page.skipRest()
  page.overview()
  page.askDiscard()
  assert.equal(page.finishTitle,'放弃训练？')
  page.confirmFinish()
  assert.equal(page.view,'idle')
  receive({...frame,banter:false})
  assert.equal(page.banter,false)
  receive({...frame,banter:true})
  receive(frame)
  assert.equal(page.banter,false)
})
