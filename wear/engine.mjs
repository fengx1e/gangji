import { VERSION, LIMIT, active, rows, current, readState, eventFor, preview, PartReceiver } from '../vela/src/common/protocol.js'
import { resolveWatchTheme } from '../vela/src/common/theme.js'

// One portable watch controller. Native shells own storage and transport.
// The shared Vela protocol supplies the wire format, optimistic preview and reassembly.
const presets = ['深蹲', '卧推', '硬拉', '划船', '推举', '引体向上']
const loads = [400, 300, 500, 200, 150, 0]
function fresh() {
  return { schema: 1, client: 'watch-' + Date.now().toString(36) + '-' + Math.random().toString(36).slice(2,10),
    seq: 0, local: null, archive: [], phone: null, queue: [], retired: [], offset: 0,
    palette: null, theme: 'volt', conflict: false }
}

function validate(raw) {
  const data = JSON.parse(raw)
  if (!data || data.schema !== 1 || !/^watch-[a-z0-9-]+$/.test(data.client) ||
      !Number.isSafeInteger(data.seq) || !Array.isArray(data.queue) || data.queue.length > LIMIT ||
      !Array.isArray(data.retired) || !Array.isArray(data.archive) || !Number.isFinite(data.offset)) throw Error('cache')
  for (const state of [data.local, data.phone].concat(data.archive)) {
    if (state && !readState({v:VERSION, type:'state', at:0, state})) throw Error('record')
  }
  if (data.archive.length>5 || data.archive.some(s=>!s || !s.endedAt) ||
      (data.local && (!active(data.local) || data.queue.length)) ||
      data.queue.some(q=>!q || !active(data.phone) || q.type!=='event' || q.client!==data.client ||
        !Number.isSafeInteger(q.seq) || q.seq>data.seq || q.session!==data.phone.session ||
        q.epoch!==data.phone.epoch || q.v!==VERSION)) throw Error('queue')
  return data
}

function start(index, at) {
  const sets = [1,2,3].map(i => [i,loads[index],8,0])
  return {epoch:'local',session:'local-'+at,rev:1,startedAt:at,endedAt:0,selected:1,
    name:presets[index],moves:[{name:presets[index],sets}],restSeconds:90,restStarted:0,
    restUntil:0,restToken:0,restSet:0,finishSupported:true}
}
function timeText(seconds) {
  return Math.floor(seconds/60) + ':' + ('0'+seconds%60).slice(-2)
}
function summary(state) {
  const all = rows(state)
  return all.filter(x=>x.row[3]).length + ' / ' + all.length + ' 组'
}

// Every visible edit is persisted before it may be sent. While storage is busy,
// queue incoming state frames (including ACKs) and prevent duplicate taps.
export default function createWatch(raw, save, transmit, render) {
  let data, broken = false
  try { data = raw ? validate(raw) : fresh() } catch (_) { broken = true; data = fresh() }
  const receiver = new PartReceiver()
  let writing = false, inbox = [], message = '', menu = '', index = 0, reps = false
  let last = 0, nextPing = 0, retry = 0, online = false, previous = ''
  let mode = data.local ? 'local' : data.queue.length ? 'phone' : 'home'
  let page = null
  let lastReceipt = ''
  function now() { return Date.now() + (mode === 'phone' ? data.offset : 0) }
  function view() { return mode === 'local' ? data.local : preview(data.phone,data.queue) }
  function show() {
    const remote = mode === 'phone'
    const s = view()
    const cur = current(s)
    const p = resolveWatchTheme(remote ? data.theme : 'volt', remote ? data.palette : null)
    const status = message || (writing ? '写入中' : remote ?
      (data.conflict ? '部分操作未采纳' : data.queue.length ? '待同步 · '+data.queue.length :
        online ? '手机已同步' : '等待手机') : '腕上独立')
    const panel = (tag,title,value,left,unit,right,main,foot,color,ink) =>
      ({tag,title,value,left,unit,right,main,foot,color:color || p.accent,ink:ink || p.accentInk,
        running:mode==='local'||(remote&&active(s)),linked:remote})
    if (broken) page = panel('杠迹','读取记录失败','请重开','','保留原数据','','','',p.danger)
    else if (menu === 'history') {
      const saved = data.archive[index]
      page = saved ? panel('最近 '+data.archive.length+' 次',saved.name,summary(saved),'‹',
        new Date(saved.startedAt).getMonth()+1+' 月 '+new Date(saved.startedAt).getDate()+' 日','›','逐组查看','返回') :
        panel('腕上记录','暂无训练','—','','','','返回','')
    } else if (menu === 'record') {
      const saved = data.archive[index]
      const done = rows(saved).filter(e=>e.row[3]).map(e=>(e.row[1]/10)+'×'+e.row[2])
      page = panel('已保存 · kg × 次',saved.name,done[0] || '—','','第 1 组','','返回记录',done.slice(1).join('  ·  '))
    } else if (mode === 'home') {
      page = panel('杠迹  ·  单项训练',presets[index],'3 组','‹',transmit?'记录':'选动作','›','腕上开始',
        transmit ? '连接手机' : '查看记录')

    } else if (menu === 'finish') {
      page = panel(status,'结束训练？',summary(s),'','本次训练','','保存训练','放弃训练')
      page.left='‹';page.unit='继续练'
    } else if (menu === 'discard') {
      page = panel('操作不可撤销','放弃本次？',summary(s),'','不保存','','继续训练','确认放弃',p.danger)
    } else if (remote && data.queue.some(q=>q.op==='finish')) {
      page = panel(status,'等待手机确认','···','','已暂存','','重试','')
    } else if (!active(s)) {
      page = panel(status,s && s.endedAt?'训练已结束':'手机联动','杠迹','','在手机开始训练','','重新连接','返回')
    } else if (menu === 'overview') {
      const list = rows(s)
      const item = list[index % list.length]
      page = panel(summary(s),item.group.name,'第 '+(item.index+1)+' 组','‹',
        remote&&!data.queue.length?'断开联动':item.row[3]?'已完成':'未完成','›',item.row[3]?'返回训练':'切换到这组','结束训练')
    } else if (s.restUntil > now()) {
      page = panel(status,'组间休息',timeText(Math.ceil((s.restUntil-now())/1000)),'−10','秒','+10',
        '跳过休息','总览',p.rest,p.restInk)
    } else if (cur) {
      const row=cur.row
      const locked=cur.group.name.indexOf('（手机记）')>=0
      page = panel(status+'  ·  '+(cur.index+1)+'/'+cur.group.sets.length,cur.group.name,
        locked?'手机记':reps?row[2]+' 次':row[1]/10+' kg',locked?'':'−',
        locked?'':reps?row[1]/10+' kg':row[2]+' 次',locked?'':'+',locked?'刷新':'完成这组','总览')
    } else page = panel(status,rows(s).length?'全部完成':'等待添加动作',summary(s),'','训练进度','','结束训练','总览')
    if (message) page.tag=message
    const signature=JSON.stringify(page)
    if (signature!==previous) { previous=signature; render(page) }
  }
  function send(frame) {
    if (!transmit) return
    try { transmit(JSON.stringify(frame)) } catch (_) { online=false }
  }
  function tick() {
    if (!broken && mode==='phone' && transmit) {
      const time=Date.now()
      online=last>0 && time-last<16000
      if (time>=nextPing) {
        lastReceipt=''
        nextPing=time+5000
        send({v:VERSION,type:'hello',epoch:data.phone?data.phone.epoch:'',seen:data.phone?data.phone.rev:-1,
          pending:data.queue.length,receipt:false})
      }
      if (!writing && online && data.queue.length && time>=retry) {
        retry=time+2200
        send(data.queue[0])
      }
    }
    show()
  }
  function commit(next, after) {
    writing=true
    const done = ok => {
      if (ok) { data=next; message=''; if (after) after() }
      else message='写入失败 · 请重试'
      writing=false
      while (!writing && inbox.length) accept(inbox.shift())
      tick()
    }
    const encoded=JSON.stringify(next)
    try { save(encoded,done) } catch (_) { if (writing) done(false) }
  }
  function receipt(frame) {
    const id=JSON.stringify([frame.state.epoch,frame.state.rev,frame.request||0,data.queue.length])
    if (id===lastReceipt) return
    lastReceipt=id
    send({v:VERSION,type:'hello',epoch:frame.state.epoch,seen:frame.state.rev,receipt:true,request:frame.request||0,pending:data.queue.length})
  }
  function accept(frame) {
    const prior=data.phone, state=frame.state
    if (data.retired.indexOf(state.epoch)>=0) return
    if (writing) { if(inbox.length<8) inbox.push(frame); return }
    if (prior && prior.epoch===state.epoch && state.rev<prior.rev) return
    if (mode!=='phone') return
    const changed=!prior || prior.epoch!==state.epoch || prior.rev!==state.rev
    const next=Object.assign({},data)
    if (prior && prior.epoch!==state.epoch) next.retired=data.retired.concat(prior.epoch).slice(-4)
    const ack=frame.ack, head=data.queue[0]
    const match=!!(head && ack && head.client===ack.client && head.seq===ack.seq)
    if (match) {
      next.queue=data.queue.slice(1)
      if (ack.result!=='ok' && ack.result!=='duplicate') next.conflict=true
    }
    if (changed) {
      if (!head && prior && prior.session!==state.session) next.conflict=false
      const keep=next.queue.filter(q=>active(state)&&q.session===state.session&&q.epoch===state.epoch)
      if (keep.length!==next.queue.length) next.conflict=true
      next.queue=keep
      next.phone=state
    }
    const repaint=(frame.theme||'volt')!==data.theme || JSON.stringify(frame.watchTheme||null)!==JSON.stringify(data.palette)
    const offset=frame.at-Date.now()
    last=Date.now()
    if (!changed && !match && !repaint && Math.abs(offset-data.offset)<2000) {
      receipt(frame)
      tick()
      return
    }
    next.offset=offset;next.theme=frame.theme||'volt';next.palette=frame.watchTheme||null
    commit(next,()=>{
      if (match) retry=0
      if (changed) { menu='';reps=false }
      receipt(frame)
    })
  }
  function receive(raw) {
    if (mode!=='phone' || broken) return
    const frame=receiver.decode(raw)
    if (frame && typeof frame.state.session==='string' && Number.isFinite(frame.state.restUntil)) accept(frame)
  }
  function change(op,value,id) {
    const event=eventFor(view(),data.client,data.seq+1,op,value,now(),id)
    if (!event) { message='请在手机上操作';show();return }
    const next=Object.assign({},data,{seq:event.seq})
    if (mode==='phone') {
      if (data.queue.length>=LIMIT) { message='队列已满';show();return }
      next.queue=data.queue.concat(event)
    } else if (op==='finish') {
      if (value) next.archive=[Object.assign({},data.local,{endedAt:now()})].concat(data.archive).slice(0,5)
      next.local=null
    } else next.local=preview(data.local,[event])
    commit(next,()=>{
      menu=''
      if (op==='done'||op==='select') reps=false
      if (op==='finish' && mode==='local') { mode='home';index=0;if(value)menu='history' }
    })
  }
  function tap(key) {
    if (broken || writing || !page || !page[key]) return
    if (key==='tag' && mode==='phone' && !data.queue.length) {
      menu='';mode='home';index=0;message='';tick();return
    }
    const delta=key==='left'?-1:key==='right'?1:0
    const main=key==='main',foot=key==='foot'
    const s=view()
    message=''
    if (menu==='record') { if(main)menu='history' }
    else if (menu==='history') {
      if (delta && data.archive.length) index=(index+delta+data.archive.length)%data.archive.length
      else if (main && data.archive.length) menu='record'
      else if (main||foot) { menu='';index=0 }
    } else if (mode==='home') {
      if (delta) index=(index+delta+presets.length)%presets.length
      else if (main) return commit(Object.assign({},data,{local:start(index,now())}),()=>{mode='local';index=0})
      else if (foot && transmit) { mode='phone';last=0;nextPing=0;index=0 }
      else if (!transmit && key==='unit') index=(index+1)%presets.length
      else { index=0;menu='history' }
    } else if (menu==='discard') {
      if(foot)return change('finish',0)
      menu=''
    } else if (menu==='finish') {
      if(main)return change('finish',1)
      menu=foot?'discard':''
    } else if (mode==='phone' && (!active(s)||data.queue.some(q=>q.op==='finish'))) {
      if (foot && !data.queue.length) { mode='home';index=0 }
      else {nextPing=0;retry=0}
    } else if (menu==='overview') {
      if (key==='unit' && mode==='phone' && !data.queue.length) return tap('tag')
      const items=rows(s)
      if (delta) index=(index+delta+items.length)%items.length
      if (main) {
        const target=items[index]
        if (!target.row[3] && target.row!==(current(s)||{}).row) return change('select',1,target.row[0])
        menu=''
      }
      if (foot) menu='finish'
    } else if(foot) {
      index=Math.max(0,rows(s).findIndex(e=>e.row===(current(s)||{}).row))
      menu=rows(s).length?'overview':'finish'
    } else if (s.restUntil>now()) {
      if (main||delta) return change('rest',delta*10)
    } else if (current(s)) {
      const item=current(s)
      if (item.group.name.indexOf('（手机记）')>=0) nextPing=0
      else if (main) return change('done',1)
      else if (delta) {
        const old=item.row[reps?2:1]
        const target=Math.max(0,Math.min(reps?999:5000,old+delta*(reps?1:5)))
        if (target!==old)return change(reps?'reps':'weight',target)
      } else reps=!reps
    } else if (main) menu='finish'
    tick()
  }
  return {tap, tick, receive}
}
