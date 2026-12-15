import { readdirSync, readFileSync, cpSync, mkdirSync, writeFileSync } from 'node:fs'
import { resolve, dirname } from 'node:path'
export function android(here,out,engine,styles) {
  const main=resolve(here,'../android/src/main')
  const dest=resolve(out,'phone')
  const pkg='java/com/strengthvela/training'
  const write=(path,value)=>{ mkdirSync(dirname(path),{recursive:true});writeFileSync(path,value) }
  const html=readFileSync(resolve(here,'face.html'),'utf8')
    .replace('/*VELA*/',()=>styles)
    .replace('/*ENGINE*/',()=>engine.replace('export default function createWatch','function createWatch'))
  write(resolve(out,'apk/index.html'),html)
  const simulator=readFileSync(resolve(here,'probe/authority.js'),'utf8').replace('export function createProbe','function createProbe')
  const previewFace=html.replace('/*SIMULATOR*/',()=>simulator)
  const demo=readFileSync(resolve(here,'preview.html'),'utf8')
    .replace('__ICON__',readFileSync(resolve(here,'../vela/src/icon.png')).toString('base64'))
    .replace('__FACE__',()=>JSON.stringify(previewFace).replaceAll('<','\\u003c'))
  write(resolve(out,'preview.html'),demo)
  mkdirSync(resolve(out,'watch-res/drawable'),{recursive:true})
  cpSync(resolve(here,'../vela/src/icon.png'),resolve(out,'watch-res/drawable/gangji.png'))
  const isolate=s=>s.replace(/com\.strengthvela\.training\.(camera|share)/g,'com.strengthvela.gangjilab.$1')
  for (const name of readdirSync(resolve(main,pkg))) {
    if (!name.endsWith('.java') || name==='XiaomiLink.java') continue
    const src=readFileSync(resolve(main,pkg,name),'utf8')
    const lab=isolate(src).replaceAll('XiaomiLink','LabLink')
      .replace(/case "companion" -> \{[\s\S]*?\n            \}/,
        'case "companion" -> startActivity(new Intent(this, LabActivity.class).putExtra("choose",true));')
      .replace('手表节点在线但没有应用消息 · 可在系统设置强行停止小米运动健康，重新打开后再连接',
        '请在配对的手表打开来硬的腕上，点顶部重新连接')
    if (/小米运动健康|com\.xiaomi\.wearable/.test(lab)) throw Error('Review lab phone prompts in '+name)
    write(resolve(dest,pkg,name),lab)
  }
  const manifest=readFileSync(resolve(main,'AndroidManifest.xml'),'utf8')
  if (!manifest.includes('<activity android:name=".MainActivity"')) throw Error('Recheck launcher for lab phone')
  write(resolve(dest,'AndroidManifest.xml'),isolate(manifest)
    .replace('android:label="杠迹"','android:label="来硬的联调"')
    .replace('<activity android:name=".MainActivity"','<activity android:name=".MainActivity" android:exported="false" android:windowSoftInputMode="adjustResize" />\n        <activity android:name=".LabActivity"'))
  for(const name of readdirSync(resolve(main,'assets'))) {
    if (name==='phone.js') {
      const ui=readFileSync(resolve(main,'assets',name),'utf8')
        .replace(/const WATCH_VERSION = .*;/,"const WATCH_VERSION = '0.5.0';")
        .replace(/const WATCH_DEVICES = .*;/,"const WATCH_DEVICES = 'Android 蓝牙测试设备';")
        .replace('Vela 快应用','来硬的腕上 APK')
        .replace('首次使用或手表连不上时，先授权杠迹访问手表，再到小米运动健康确认手表在线。',
          '联调仅用模拟数据。先在来硬的腕上点连接手机，再从这里选择同一对已配对设备。')
        .replace('打开小米运动健康','重新选择手表')
      write(resolve(dest,'assets',name),ui)
      continue
    }
    if (name==='licenses'||/\.(css|js|html)$/.test(name))
      cpSync(resolve(main,'assets',name),resolve(dest,'assets',name),{recursive:true})
  }
}
