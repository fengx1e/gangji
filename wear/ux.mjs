import { copyFileSync } from 'node:fs'
import { resolve } from 'node:path'

export function ux({out,source,engine,write,icon,partner,sha,offline}) {
  for (const vivo of [true,false]) {
    const entry=vivo?'pages/index':'main'
    const root=resolve(out,vivo?'vivo':'glyphix','src')
    const put=(path,value)=>write(resolve(root,path),value)
    const features=vivo ? ['blueos.storage.storage','blueos.hardware.display.brightness'] : ['system.storage']
    if (vivo && sha) features.push('blueos.bluexlink.connectionManager')
    const manifest={
      package:vivo?'com.strengthvela.gangjiblue':'com.strengthvela.gangjigx',
      name:'杠迹',versionName:'0.1.0',versionCode:1,
      features:features.map(name=>({name})),
      config:{designWidth:466},router:{entry,pages:{[entry]:{component:'index'}}}
    }
    if (vivo) {
      Object.assign(manifest,{icon:'/assets/icon.png',deviceTypeList:['watch'],appCategory:['sports']})
      put('assets/icon.png','')
      copyFileSync(icon,resolve(root,'assets/icon.png'))
    }
    put('manifest.json',manifest)
    put(vivo?'app.ux':'app.js',vivo?'<script>\nexport default {}\n</script>\n':'export default {}\n')
    put('common/engine.js',engine)
    put('common/link.js',vivo && sha ? source('vendor/blueos.js') : offline)
    if (vivo && sha) put('common/partner.js',partner)
    let script=source('lite/index.js')
    let template=source('lite/index.hml')
    let style=source('lite/index.css')
    if (vivo) {
      script=script.replace('@system.storage','@blueos.storage.storage')
        .replace('@system.brightness','@blueos.hardware.display.brightness')
    } else {
      template=template.replaceAll('<text ','<p ').replaceAll('</text>','</p>').replaceAll('onclick=', 'on:click=')
      script=script.replaceAll('../../common/','../common/').replace(/^import brightness.*$/m,'')
        .replace(/  try \{ brightness.*$/m,'  // Generic emulator has no always-on capability.')
        .replace(/  storage.set.*$/m,'  storage.set(key,value); done(storage.get(key)===value)')
        .replace(/    storage.get.*$/m,"    let raw; try {raw=storage.get(key)} catch (_) {raw='invalid'}; boot(raw)")
      style=style.replace('flex-direction: column','display: flex; flex-direction: column')
        .replace('.adjust {','.adjust { display: flex; flex-direction: row;')
    }
    put(entry+'/index.ux',['<template>',template,'</template>','<style>',style,'</style>',
      '<script>',script,'</script>',''].join('\n'))
  }
}
