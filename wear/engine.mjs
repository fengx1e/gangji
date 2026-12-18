import { VERSION, LIMIT, active, rows, current, readState, eventFor, preview, PartReceiver } from '../vela/src/common/protocol.js'
import { wheelRows } from '../vela/src/common/wheel.js'
import { resolveWatchTheme } from '../vela/src/common/theme.js'

// One portable watch controller. Native shells own storage and transport.
// The shared Vela protocol supplies the wire format, optimistic preview and reassembly.
const presets = ['深蹲', '卧推', '硬拉', '划船', '推举', '引体向上']
const loads = [400, 300, 500, 200, 150, 0]
function fresh() {
  return { schema: 1, client: 'watch-' + Date.now().toString(36) + '-' + Math.random().toString(36).slice(2,10),
    seq: 0, local: null, archive: [], phone: null, queue: [], retired: [], offset: 0,
    palette: null, theme: 'dark', conflict: false }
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
  const min=Math.floor(seconds/60)
  return (min<10?'0':'')+min+':'+two(seconds%60)
}
function two(n) { return ('0'+n).slice(-2) }
function metaText(state, at) {
  const clock=new Date(at)
  const sec=Math.max(0,Math.floor((at-(state.startedAt||at))/1000))
  const elapsed=(sec>=3600?Math.floor(sec/3600)+':':'')+two(Math.floor(sec/60)%60)+':'+two(sec%60)
  return two(clock.getHours())+':'+two(clock.getMinutes())+' · '+elapsed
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
  let draft=0, digits='', field='weight', recordIndex=0
  let page = null
  let lastReceipt = ''
  let focus = 0
  function now() { return Date.now() + (mode === 'phone' ? data.offset : 0) }
  function view() { return mode === 'local' ? data.local : preview(data.phone,data.queue) }
  function show() {
    const remote = mode === 'phone'
    const s = view()
    const cur = current(s)
    const p = resolveWatchTheme(remote ? data.theme : 'dark', remote ? data.palette : null)
    const status = message || (writing ? '写入中' : remote ?
      (data.conflict ? '部分操作未采纳' : data.queue.length ? '待同步 · '+data.queue.length :
        online ? '手机已同步' : '等待手机') : '腕上独立')
    const meta = active(s)?metaText(s,now()):status
    const panel = (tag,title,value,left,unit,right,main,foot,color,ink) =>
      ({tag,title,value,left,unit,right,main,foot,color:color || p.accent,ink:ink || p.accentInk,
        kind:'panel',meta,status,slots:[],focus:0,danger:p.danger,weight:'',count:'',detail:'',next:'',percent:0,
        card:p.card,edge:p.cardBorder,btn:p.btn,track:p.restTrack,badge:p.restBg,
        soft:p.accentSoft,text:p.accentText,muted:p.muted,
        running:mode==='local'||(remote&&active(s)),linked:remote})
    if (broken) page = panel('来硬的','读取记录失败','请重开','','保留原数据','','','',p.danger)
    else if (menu === 'history') {
      const saved = data.archive[index]
      page = saved ? panel('最近 '+data.archive.length+' 次',saved.name,summary(saved),'‹',
        new Date(saved.startedAt).getMonth()+1+' 月 '+new Date(saved.startedAt).getDate()+' 日','›','逐组查看','返回') :
        panel('腕上记录','暂无训练','—','','','','返回','')
    } else if (menu === 'record') {
      const saved = data.archive[index]
      const entry=rows(saved)[recordIndex]
      const row=entry.row
      page = panel('已保存 · kg × 次',saved.name,row[3]?(row[1]/10)+'×'+row[2]:'未完成',
        '‹','第 '+(recordIndex+1)+' 组','›','返回记录','')
    } else if (mode === 'home') {
      page = panel('来硬的  ·  单项训练',presets[index],'3 组','‹',transmit?'查看记录':'换动作','›','腕上开始',
        transmit ? '连接手机' : '查看记录')

    } else if (remote && active(s) && s.pausedAt) {
      page=panel(status,'训练已暂停','Ⅱ','','请在手机继续','','刷新',data.queue.length?'':'返回')
    } else if (menu==='wheel') {
      page=panel(status,s.name,summary(s),'‹','训练总览','›','选择','返回')
      page.kind='wheel'
      const items=wheelRows(s,!!cur)
      if (rows(s).length)items.splice((cur?1:0)+s.moves.length,0,{type:'jump',name:'切换组次'})
      if (remote && !data.queue.length)items.push({type:'disconnect',name:'断开联动'})
      page.slots=items.map(it=>({type:it.type,first:it.first||0,label:it.name+(it.count?'  '+it.count:'')}))
      page.focus=focus=Math.min(focus,items.length-1)
    } else if (menu==='finish'||menu==='discard') {
      const discard=menu==='discard'
      page=panel(status,discard?'放弃训练？':'完成训练？',summary(s),'','','','确认','返回',discard?p.danger:p.accent)
      page.kind='confirm'
      page.detail=discard?'本次训练不计入历史':(remote?'保存到手机':'保存在手表')+' · '+summary(s)
    } else if (remote && data.queue.some(q=>q.op==='finish')) {
      page = panel(status,'等待手机确认','···','','已暂存','','重试','')
    } else if (!active(s)) {
      page = panel(status,s && s.endedAt?'训练已结束':'手机联动','来硬的','','在手机开始训练','','重新连接','返回')
    } else if (menu === 'overview') {
      const list = rows(s)
      const item = list[index % list.length]
      page = panel(summary(s),item.group.name,'第 '+(item.index+1)+' 组','‹',
        remote&&!data.queue.length?'断开联动':item.row[3]?'已完成':'未完成','›',item.row[3]?'返回训练':'切换到这组','结束训练')
    } else if ((menu==='edit'||menu==='pad') && cur) {
      const kg=field==='weight'
      const value=menu==='pad' ? (digits||'0')+(kg?' kg':' 次') : String(kg?draft/10:draft)
      page=panel(status,cur.group.name,value,'−',kg?'编辑重量 · 0.5 kg':'编辑次数 · 1 次','+','确定','返回')
      page.kind=menu
    } else if (s.restUntil > now()) {
      page = panel(status,'组间休息',timeText(Math.ceil((s.restUntil-now())/1000)),'−10','秒','+10',
        '跳过','总览',p.rest,p.restInk)
      page.kind='rest'
      page.text=p.restText
      const remaining=Math.max(0,s.restUntil-now())
      page.percent=Math.min(100,Math.ceil(remaining*100/Math.max(1,s.restUntil-s.restStarted)))
      page.next=cur?'下一组 · '+cur.group.name:'训练进度'
      page.detail=cur?'第 '+(cur.index+1)+' 组 · '+cur.row[1]/10+' kg × '+cur.row[2]+' 次':summary(s)
      if (cur && cur.group.name.indexOf('（手机记）')>=0) page.detail='请在手机上记录'
    } else if (cur) {
      const row=cur.row
      const locked=cur.group.name.indexOf('（手机记）')>=0
      page = panel(status+'  ·  '+(cur.index+1)+'/'+cur.group.sets.length,cur.group.name,
        locked?'手机记':reps?row[2]+' 次':row[1]/10+' kg',locked?'':'−',
        locked?'':reps?row[1]/10+' kg':row[2]+' 次',locked?'':'+',locked?'刷新':'完成','总览')
      if (!locked) {
        page.kind='group'
        page.weight=String(row[1]/10)
        page.count=String(row[2])
        page.detail='第 '+(cur.index+1)+' / '+cur.group.sets.length+' 组'
      }
    } else page = panel(status,rows(s).length?'全部完成':'等待添加动作',summary(s),'','训练进度','','结束训练','总览')
    if (message) {page.tag=message;page.meta=message}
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
    const repaint=(frame.theme||'dark')!==data.theme || JSON.stringify(frame.watchTheme||null)!==JSON.stringify(data.palette)
    const offset=frame.at-Date.now()
    last=Date.now()
    if (!changed && !match && !repaint && Math.abs(offset-data.offset)<2000) {
      receipt(frame)
      tick()
      return
    }
    next.offset=offset;next.theme=frame.theme||'dark';next.palette=frame.watchTheme||null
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
    if (broken || writing || !page) return
    if (mode==='phone' && data.phone && data.phone.pausedAt && active(data.phone)) {
      if (key==='foot' && !data.queue.length) {mode='home';index=0;menu=''}
      else nextPing=0
      tick()
      return
    }
    if ((key==='plan' && (page.kind==='group'||page.kind==='rest')) ||
        (key==='foot' && page.running && !menu && page.kind==='panel' && page.foot)) {
      menu='wheel';focus=0;message='';show();return
    }
    if (menu==='wheel') {
      const items=page.slots
      const slot=items[Number(key.slice(4))]
      if (key==='foot') menu=''
      else if (key==='left'||key==='right') focus=(focus+items.length+(key==='left'?-1:1))%items.length
      else if (key==='main') return tap('slot'+focus)
      else if (/^slot[0-9]+$/.test(key) && slot) {
        if (slot.type==='disconnect') {mode='home';menu='';index=0}
        else if (slot.type==='move') {
          if (slot.first && slot.first!==(current(view())||{row:[]}).row[0]) return change('select',1,slot.first)
          menu=''
        } else if (slot.type==='jump') {
          const state=view()
          index=Math.max(0,rows(state).findIndex(e=>e.row===(current(state)||{}).row))
          menu='overview'
        }
        else if (slot.type==='finish'||slot.type==='discard') menu=slot.type
        else menu=''
      }
      show()
      return
    }
    if (page.kind==='group' && (key==='weight'||key==='count')) {
      const row=current(view()).row
      field=key==='weight'?'weight':'reps'
      draft=row[field==='weight'?1:2]
      menu='edit';message='';show()
      return
    }
    if (menu==='pad') {
      if (key==='back') digits=digits.slice(0,-1)
      else if (key==='dot' && field==='weight' && digits.indexOf('.')<0) digits=(digits||'0')+'.'
      else if (/^[0-9]$/.test(key)) {
        const dot=digits.indexOf('.')
        if (dot<0 && digits.length<3) digits=digits==='0'?key:digits+key
        else if (dot>=0 && digits.length===dot+1) digits+=key
      } else if (key==='foot'||(key==='main'&&!digits)) menu='edit'
      else if (key==='main') {
        draft=field==='weight'?Math.min(5000,Math.round(Number(digits)*10)):Math.min(999,Number(digits))
        menu='edit'
        return tap('main')
      }
      show()
      return
    }
    if (!page[key]) return
    if (key==='tag' && mode==='phone' && !data.queue.length) {
      menu='';mode='home';index=0;message='';tick();return
    }
    const delta=key==='left'?-1:key==='right'?1:0
    const main=key==='main',foot=key==='foot'
    const s=view()
    message=''
    if (menu==='edit') {
      const kg=field==='weight'
      if (foot) menu=''
      else if (key==='unit') { digits=''; menu='pad' }
      else if (delta) draft=Math.max(0,Math.min(kg?5000:999,draft+delta*(kg?5:1)))
      else if (main) {
        if (draft!==current(s).row[kg?1:2]) return change(field,draft)
        menu=''
      }
    } else if (menu==='record') {
      if(main)menu='history'
      if(delta) {
        const length=rows(data.archive[index]).length
        recordIndex=(recordIndex+delta+length)%length
      }
    }
    else if (menu==='history') {
      if (delta && data.archive.length) index=(index+delta+data.archive.length)%data.archive.length
      else if (main && data.archive.length) { recordIndex=0;menu='record' }
      else if (main||foot) { menu='';index=0 }
    } else if (mode==='home') {
      if (delta) index=(index+delta+presets.length)%presets.length
      else if (main) return commit(Object.assign({},data,{local:start(index,now())}),()=>{mode='local';index=0})
      else if (foot && transmit) { mode='phone';last=0;nextPing=0;index=0 }
      else if (!transmit && key==='unit') index=(index+1)%presets.length
      else { index=0;menu='history' }
    } else if (menu==='discard'||menu==='finish') {
      if(main)return change('finish',menu==='finish'?1:0)
      if(foot){ menu='wheel';focus=0 }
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
  function connected() { nextPing=0; retry=0; tick() }
  return {tap, tick, receive, connected}
}
