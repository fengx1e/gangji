import { mkdirSync, readFileSync, writeFileSync } from 'node:fs'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { readLayout, webLayout } from './layout.mjs'
import { android } from './android.mjs'

const here=dirname(fileURLToPath(import.meta.url))
const out=resolve(here,'../build/wear')
const source=file=>readFileSync(resolve(here,file),'utf8')
const layout=readLayout(source('../vela/src/pages/index/index.ux'))
const common=['protocol.js','theme.js','form.js','wheel.js'].map(f=>
  source('../vela/src/common/'+f).replace(/^export /gm,'')).join('\n')
const engine=common+'\n'+source('engine.mjs').replace(/^import .*$/gm,'')
mkdirSync(out,{recursive:true})
android(here,out,engine,webLayout(layout))
writeFileSync(resolve(out,'engine.mjs'),engine)
writeFileSync(resolve(out,'demo.mjs'),engine+'\n'+source('demo-phone.js'))
