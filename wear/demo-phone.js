// Appended to the same module as the portable watch. Synthetic single-movement
// fixture only. The lab has one selected watch and never opens a user database.
export function createProbe(raw, persist, preset=1) {
  let saved = raw ? JSON.parse(raw) : null
  if (saved && (!readState({v:VERSION,type:'state',at:0,state:saved.state}) ||
      !saved.receipt || !Number.isSafeInteger(saved.receipt.seq))) throw Error('cache')
  function save(next) {
    if (!persist(JSON.stringify(next))) throw Error('write')
    saved=next
  }
  function reset() {
    const name=preset===0?'深蹲':'卧推'
    const sets=[1,2,3].map(i=>[i,preset===0?400:300,8,0])
    const state={rev:1,startedAt:Date.now(),endedAt:0,selected:1,name,moves:[{name,sets}],
      restSeconds:90,restStarted:0,restUntil:0,restToken:0,restSet:0,finishSupported:true}
    state.epoch='probe-'+Date.now().toString(36)+'-'+Math.random().toString(36).slice(2)
    state.session='sample-'+Date.now()
    save({state,receipt:{client:'',seq:0,result:''}})
  }
  if (!saved) reset()
  function snapshot(ack) {
    return JSON.stringify({v:VERSION,type:'state',at:Date.now(),state:saved.state,theme:'dark',ack:ack||null})
  }
  function apply(event) {
    const s=saved.state
    if (!active(s) || event.epoch!==s.epoch || event.session!==s.session) return null
    if (!Number.isSafeInteger(event.at) || !Number.isSafeInteger(event.value)) return null
    const op=event.op
    if (!['weight','reps','select','done','rest','finish'].includes(op)) return null
    if ((op==='weight'&&(event.value<0||event.value>5000)) ||
        (op==='reps'&&(event.value<0||event.value>999)) || (op==='done'&&event.value!==1)) return null
    const expected=eventFor(s,event.client,event.seq,op,event.value,event.at,event.i)
    if (!expected || !Object.keys(expected).every(k=>expected[k]===event[k])) return null
    const next=preview(s,[expected])
    if (op==='finish') next.endedAt=Date.now()
    next.rev++
    return next
  }
  function receive(raw) {
    let e
    try {e=JSON.parse(raw)} catch (_) {return ''}
    if (!e || e.v!==VERSION) return ''
    if (e.type==='hello') return e.receipt?'':snapshot()
    if (e.type!=='event' || typeof e.client!=='string' || !/^[a-z0-9-]{8,48}$/.test(e.client) ||
        !Number.isSafeInteger(e.seq) || e.seq<1) return ''
    const prev=saved.receipt
    if (prev.client && e.client!==prev.client)
      return snapshot({client:e.client,seq:e.seq,result:'conflict'})
    if (e.seq<=prev.seq)
      return snapshot(e.seq===prev.seq?prev:{client:e.client,seq:e.seq,result:'duplicate'})
    const next=apply(e)
    const receipt={client:e.client,seq:e.seq,result:next?'ok':'conflict'}
    save({state:next||saved.state,receipt})
    return snapshot(receipt)
  }
  function adjust() {
    const s=saved.state
    const item=current(s)
    if (!active(s) || !item || item.row[1]>=5000) return
    const edit=eventFor(s,'phone-lab',1,'weight',item.row[1]+5,Date.now())
    const state=preview(s,[edit])
    state.rev++
    save({state,receipt:saved.receipt})
  }
  function label() {
    const s=saved.state
    const item=current(s)
    return s.name+'  ·  '+summary(s)+'  ·  v'+s.rev+'\n'+
      (!active(s)?'已结束':item?item.row[1]/10+' kg × '+item.row[2]+' 次':'全部完成')
  }
  return {label,reset,adjust,receive,snapshot}
}
