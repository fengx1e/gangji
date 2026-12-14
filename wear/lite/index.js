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
    tag:'杠迹', title:'读取中', value:'', left:'', unit:'', right:'', main:'', foot:'',
    color:'#C8FF2E', ink:'#080B08', running:false
  },
  onInit() {
    const boot = raw => {
      link = open(frame=>{ if (controller) controller.receive(frame) })
      controller = createWatch(raw,save,link ? link.send : null,p=>{
        if (link && !p.linked) link.close()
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
  tapTag() { if(controller)controller.tap('tag') },
  tapLeft() { if(controller)controller.tap('left') },
  tapRight() { if(controller)controller.tap('right') },
  tapUnit() { if(controller)controller.tap('unit') },
  tapMain() { if(controller)controller.tap('main') },
  tapFoot() { if(controller)controller.tap('foot') }
}
