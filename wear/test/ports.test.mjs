import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import createWatch from '../../build/wear/engine.mjs'

function moduleWithMocks(file, mocks, ux=false) {
  let code=readFileSync(new URL(file,import.meta.url),'utf8')
  if(ux)code=code.split('<script>')[1].split('</script>')[0]
  code=code.replace(/^import .*$/gm,'').replace('export default ','return ')
  return new Function(...Object.keys(mocks),code)(...Object.values(mocks))
}
const frame={v:2,type:'hello',pending:0}
const identity={bundleName:'com.example.app',fingerprint:'F'.repeat(64)}
test('BlueXLink uses objects, drops files and ignores old callbacks after close',()=>{
  const link={send:x=>assert.deepEqual(x.data,frame),close(){this.closed=true}}
  const interconnect={instance:args=>{
    assert.equal(args.package,identity.bundleName)
    assert.equal(args.fingerprint,identity.fingerprint)
    return link
  }}
  const got=[]
  const p=moduleWithMocks('../vendor/blueos.js',{...identity,interconnect})(x=>got.push(x))
  assert.equal(link.onMessage,undefined)
  p.send(JSON.stringify(frame))
  link.onMessage({data:frame})
  link.onMessage({data:frame,isFileType:true})
  p.close()
  link.onMessage({data:frame})
  assert.equal(link.closed,true)
  assert.deepEqual(got,[frame])
})
test('Wear Engine JS waits for registration and unregisters on hide',()=>{
  let receiver,closed=false,description
  class P2pClient {
    setPeerPkgName(v){assert.equal(v,identity.bundleName)}
    setPeerFingerPrint(v){assert.equal(v,identity.fingerprint)}
    registerReceiver(callback){receiver=callback}
    send(message){description=message.builder.raw}
    unregisterReceiver(){closed=true}
  }
  class Builder {setDescription(raw){this.raw=raw}}
  class Message {}
  const got=[]
  const p=moduleWithMocks('../vendor/lite.js',{...identity,P2pClient,Builder,Message})(x=>got.push(x))
  const raw=JSON.stringify(frame)
  p.send(raw)
  assert.equal(description,undefined)
  receiver.onSuccess()
  assert.equal(description,raw)
  receiver.onReceiveMessage(raw)
  receiver.onReceiveMessage({isFileType:true})
  p.close()
  receiver.onReceiveMessage(raw)
  assert.ok(closed)
  assert.deepEqual(got,[raw])
})
for(const path of ['vivo/src/pages/index/index.ux','glyphix/src/main/index.ux','lite/entry/src/main/js/default/pages/index/index.js']){
  test('page lifecycle with mocked platform storage · '+path,()=>{
    let cache=''
    const storage=path.startsWith('glyphix')?{set:(k,v)=>cache=v,get:()=>cache}:
      {get:x=>x.success(cache),set:x=>{cache=x.value;x.success()}}
    function mount(){
      const mod=moduleWithMocks('../../build/wear/'+path,{createWatch,storage,open:()=>null,
        brightness:{setKeepScreenOn(){}},setInterval:()=>1,clearInterval(){}},path.endsWith('ux'))
      Object.assign(mod,mod.data)
      mod.onInit()
      mod.onShow()
      return mod
    }
    const face=mount()
    assert.equal(face.title,'深蹲')
    face.tapMain()
    face.tapRight()
    face.onDestroy()
    const restored=mount()
    assert.equal(restored.value,'40.5 kg')
    restored.tapMain()
    assert.equal(restored.title,'组间休息')
    restored.onDestroy()
  })
}
