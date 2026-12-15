import open from '../../common/link.js'
import createWatch from '../../common/engine.js'
import storage from '@system.storage'
import brightness from '@system.brightness'

const key = 'gangji01'
let controller
let visible = false
let ticker
function save(value, done) {
  storage.set({ key: key, value: value, success: () => done(true), fail: () => done(false) })
}
let link
function light(enabled) {
  try { brightness.setKeepScreenOn({keepScreenOn: enabled}) } catch (_) {}
}
export default {
  data: {
    tag:'来硬的', title:'读取中', value:'', left:'', unit:'', right:'', main:'', foot:'',
    wheel:false,previousItem:'',currentItem:'',nextItem:'',itemColor:'#FFFFFF',cancel:'取消',
    confirm:false,status:'',group:false,edit:false,rest:false,pad:false,panel:true,actions:false,showMeta:false,
    meta:'',weight:'',count:'',detail:'',next:'',progressWidth:0,dot:'.',
    card:'#141820',edge:'#2B3340',btn:'#1C212A',badge:'#2B1F0B',
    color:'#C8FF2E', ink:'#080B08', running:false
  },
  onInit() {
    const boot = raw => {
      link = open(frame=>{ if (controller) controller.receive(frame) })
      controller = createWatch(raw,save,link ? link.send : null,p=>{
        if (link && !p.linked) link.close()
        this.wheel=p.kind==='wheel'
        if(this.wheel) {
          const index=p.focus
          const items=p.slots
          const active=items[index]
          this.previousItem=items[(index+items.length-1)%items.length].label
          this.currentItem=active.label
          this.nextItem=items[(index+1)%items.length].label
          this.itemColor=active.type==='discard'?p.danger:p.color
        }
        this.group=p.kind==='group'
        this.cancel=this.group?'取消':p.foot
        this.rest=p.kind==='rest'
        this.panel=p.kind==='panel'
        this.edit=p.kind==='edit'
        this.pad=p.kind==='pad'
        this.confirm=p.kind==='confirm'
        this.status=p.status
        this.actions=this.group||this.edit||this.pad||this.confirm
        this.showMeta=this.group||this.edit||this.rest||this.wheel||this.confirm
        this.meta=p.meta
        this.weight=p.weight
        this.count=p.count
        this.detail=p.detail
        this.next=p.next
        this.card=p.card
        this.edge=p.edge
        this.btn=p.btn
        this.badge=p.badge
        this.progressWidth=Math.round(p.percent*2.52)
        this.dot=p.unit==='编辑重量 · 0.5 kg'?'.':''
        this.tag=p.tag
        this.title=p.title
        this.value=p.value
        this.left=p.left
        this.unit=p.unit
        this.right=p.right
        this.main=p.main
        this.foot=p.foot
        this.color=p.color
        this.ink=p.ink
        if (visible && this.running!==p.running) light(p.running)
        this.running=p.running
      })
      controller.tick()
    }
    storage.get({ key: key, default:'', success: boot, fail: () => boot('invalid') })
  },
  onShow() {
    visible=true
    if (this.running) light(true)
    if (!ticker) ticker=setInterval(()=>{ if(controller)controller.tick() },500)
  },
  onHide() {
    visible=false
    if (link) link.close()
    clearInterval(ticker)
    ticker=null
    light(false)
  },
  onDestroy() { this.onHide(); controller=null },
  key1() { if(controller)controller.tap('1') },
  key2() { if(controller)controller.tap('2') },
  key3() { if(controller)controller.tap('3') },
  key4() { if(controller)controller.tap('4') },
  key5() { if(controller)controller.tap('5') },
  key6() { if(controller)controller.tap('6') },
  key7() { if(controller)controller.tap('7') },
  key8() { if(controller)controller.tap('8') },
  key9() { if(controller)controller.tap('9') },
  keydot() { if(controller)controller.tap('dot') },
  key0() { if(controller)controller.tap('0') },
  keyback() { if(controller)controller.tap('back') },
  tapWeight() { if(controller)controller.tap('weight') },
  tapCount() { if(controller)controller.tap('count') },
  tapPlan() { if(controller)controller.tap('plan') },
  tapCancel() { if(controller)controller.tap(this.group?'plan':'foot') },
  tapTag() { if(controller)controller.tap('tag') },
  tapLeft() { if(controller)controller.tap('left') },
  tapRight() { if(controller)controller.tap('right') },
  tapUnit() { if(controller)controller.tap('unit') },
  tapMain() { if(controller)controller.tap('main') },
  tapFoot() { if(controller)controller.tap('foot') }
}
