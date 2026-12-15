// Materialise independent, unsigned DevEco projects. No phone files or signing material.
import { mkdirSync, readFileSync, writeFileSync, copyFileSync, cpSync } from 'node:fs'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const here = dirname(fileURLToPath(import.meta.url))
const out = resolve(here, '../build/wear')
const source = file => readFileSync(resolve(here, file), 'utf8')
const write = (path, data) => {
  mkdirSync(dirname(path), {recursive:true})
  writeFileSync(path, typeof data === 'string' ? data : JSON.stringify(data, null, 2))
}
const icon = resolve(here, '../vela/src/icon.png')
const name = '来硬的'
const strings = {string:[{name:'app_name',value:name}]}
const bundle = process.env.GANGJI_PHONE_BUNDLE || 'com.strengthvela.gangjilab'
const sha = (process.env.GANGJI_PHONE_SHA256 || '').toUpperCase()
if (!/^[a-zA-Z][a-zA-Z0-9_.]+$/.test(bundle) || (sha && !/^[0-9A-F]{64}$/.test(sha))) throw Error('Check peer identity')
const partner = "export const bundleName = '"+bundle+"'\nexport const fingerprint = '"+sha+"'\n"
const offline = 'export default function open() { return null }\n'
const app = {versionCode:5,versionName:'0.5.0',vendor:'Gangji',icon:'$media:icon',label:'$string:app_name'}
// Use the production protocol and palette as-is. One JS module for all renderers.
import { readLayout, webLayout, arkLayout, lightLayout } from './layout.mjs'
const layout=readLayout(source('../vela/src/pages/index/index.ux'))
const lightCss=lightLayout(source('lite/index.css'),layout)
const common=['protocol.js','theme.js','form.js','wheel.js'].map(f=>source('../vela/src/common/'+f).replace(/^export /gm,'')).join('\n')
const engine=common+'\n'+source('engine.mjs').replace(/^import .*$/gm,'')
import { android } from './android.mjs'
import { ux } from './ux.mjs'
android(here,out,engine,webLayout(layout))
ux({out,source,engine,write,icon,partner,sha,offline,lightCss})
write(resolve(out,'engine.mjs'),engine)
const lab = engine+'\n'+source('probe/authority.js')
write(resolve(out,'probe.mjs'),lab)
for (const target of ['watch','lite','probe']) {
  const lite = target==='lite'
  const phone = target==='probe'
  const root = resolve(out,target)
  const put = (path,value) => write(resolve(root,path),value)
  const bundleName = 'com.strengthvela.' + (lite ? 'gangjilite' : phone ? 'gangjiprobe' : 'gangjiwatch')
  const modelVersion='5.0.0'
  put('oh-package.json5',{modelVersion,name:'gangji',version:'1.0.0',dependencies:{}})
  put('entry/oh-package.json5',{name:'entry',version:'1.0.0',dependencies:{}})
  put('hvigor/hvigor-config.json5',{modelVersion,dependencies:{}})
  put('build-profile.json5',{
    app:{products:[{name:'default',compatibleSdkVersion:'5.0.0(12)',targetSdkVersion:'5.0.0(12)',runtimeOS:'HarmonyOS'}],
      buildModeSet:[{name:'debug'},{name:'release'}]},
    modules:[{name:'entry',srcPath:'./entry',targets:[{name:'default',applyToProducts:['default']}]}]})
  for (const [path,task] of [['',lite?'legacyAppTasks':'appTasks'],['entry/',lite?'legacyHapTasks':'hapTasks']]) {
    put(path+'hvigorfile.ts', "import { "+task+" } from '@ohos/hvigor-ohos-plugin';\nexport default { system: "+task+", plugins: [] };\n")
  }
  put('entry/build-profile.json5',{apiType:lite?'faMode':'stageMode',targets:[{name:'default'}]})
  const scope=lite?'entry/src/main/':'AppScope/'
  put(scope+'resources/base/element/string.json',phone ? {string:[{name:'app_name',value:'来硬的联调'}]} : strings)
  mkdirSync(resolve(root,scope+'resources/base/media'),{recursive:true})
  copyFileSync(icon,resolve(root,scope+'resources/base/media/icon.png'))
  if (lite) {
    put('entry/src/main/config.json',{
      app:{bundleName,vendor:'Gangji',version:{code:5,name:'0.5.0'}},
      deviceConfig:{},module:{deviceType:['liteWearable'],
        distro:{deliveryWithInstall:true,moduleName:'entry',moduleType:'entry'},
        abilities:[{name:'default',label:'$string:app_name',icon:'$media:icon',
          type:'page',visible:true,srcLanguage:'js',
          skills:[{entities:['entity.system.home'],actions:['action.system.home']}]}],
        js:[{name:'default',pages:['pages/index/index'],window:{designWidth:466,autoDesignWidth:false}}]}})
    const js='entry/src/main/js/default/'
    put(js+'common/engine.js',engine)
    const sdk = process.env.GANGJI_WEAR_JS
    put(js+'common/link.js',sha && sdk ? source('vendor/lite.js') : offline)
    if (sha && sdk) {
      put(js+'common/partner.js',partner)
      copyFileSync(sdk,resolve(root,js+'common/wearengine.js'))
    }
    put(js+'app.js','export default {}\n')
    for (const ext of ['js','hml']) put(js+'pages/index/index.'+ext,source('lite/index.'+ext))
    put(js+'pages/index/index.css',lightCss.replace(/font-weight: bold;/g,''))
  } else {
    put('AppScope/app.json5',{app:{...app,bundleName}})
    put('entry/src/main/module.json5',{module:{
      name:'entry',type:'entry',mainElement:'EntryAbility',deviceTypes:[phone?'phone':'wearable'],
      deliveryWithInstall:true,installationFree:false,pages:'$profile:main_pages',
      abilities:[{name:'EntryAbility',srcEntry:'./ets/EntryAbility.ets',exported:true,
        launchType:'singleton',startWindowIcon:'$media:icon',startWindowBackground:'$color:background',label:'$string:app_name',icon:'$media:icon',
        skills:[{entities:['entity.system.home'],actions:['ohos.want.action.home']}]}]}})
    put('entry/src/main/resources/base/element/color.json',{color:[{name:'background',value:'#050608'}]})
    put('entry/src/main/resources/base/profile/main_pages.json',{src:['pages/Index']})
    const id = process.env.GANGJI_WEAR_PEER_ID || ''
    const identity = process.env.GANGJI_HARMONY_APP_ID || sha
    const ets='entry/src/main/ets/'
    const remote=phone?(process.env.GANGJI_WATCH_BUNDLE || 'com.strengthvela.gangjiwatch'):bundle
    const fingerprint=phone?(process.env.GANGJI_WATCH_APP_ID || ''):identity
    put(ets+'Partner.ets','export const bundleName = '+JSON.stringify(remote)+'\n'+
      'export const fingerprint = '+JSON.stringify(fingerprint)+'\n'+
      (phone?'':'export const peerId = '+JSON.stringify(id)+'\n'))
    put(ets+'engine.js',phone?lab:engine+'\nexport { detectForm }\n')
    if (!phone) put(ets+'Layout.ets',arkLayout(layout))
    cpSync(resolve(here,target),resolve(root,ets),{recursive:true,filter:file=>!file.endsWith('authority.js')})
    if (phone) for (const file of ['EntryAbility.ets','Store.ets']) {
      copyFileSync(resolve(here,'watch',file),resolve(root,ets,file))
    }
  }
}
