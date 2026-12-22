import { readFileSync, cpSync, mkdirSync, writeFileSync } from 'node:fs'
import { resolve, dirname } from 'node:path'
export function android(here,out,engine,styles) {
  const write=(path,value)=>{ mkdirSync(dirname(path),{recursive:true});writeFileSync(path,value) }
  const html=readFileSync(resolve(here,'face.html'),'utf8')
    .replace('/*VELA*/',()=>styles)
    .replace('/*ENGINE*/',()=>engine.replace('export default function createWatch','function createWatch'))
  write(resolve(out,'apk/index.html'),html)
  const simulator=readFileSync(resolve(here,'demo-phone.js'),'utf8').replace('export function createProbe','function createProbe')
  const previewFace=html.replace('/*SIMULATOR*/',()=>simulator)
  const demo=readFileSync(resolve(here,'preview.html'),'utf8')
    .replace('__ICON__',readFileSync(resolve(here,'../vela/src/icon.png')).toString('base64'))
    .replace('__FACE__',()=>JSON.stringify(previewFace).replaceAll('<','\\u003c'))
  write(resolve(out,'preview.html'),demo)
  mkdirSync(resolve(out,'watch-res/drawable'),{recursive:true})
  cpSync(resolve(here,'../vela/src/icon.png'),resolve(out,'watch-res/drawable/laiyingde.png'))
}
