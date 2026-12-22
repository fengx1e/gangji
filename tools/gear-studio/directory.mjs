// Build the review index from the same IDs and reference links as the phone and Blender.
import assert from 'node:assert/strict';
import {mkdirSync,readFileSync,writeFileSync} from 'node:fs';
import {join,resolve} from 'node:path';
import {runInNewContext} from 'node:vm';
import {fileURLToPath} from 'node:url';

export const here=fileURLToPath(new URL('.',import.meta.url));
export const root=resolve(here,'../..'), assets=join(root,'android/src/main/assets'), build=join(root,'build');
export const json=file=>JSON.parse(readFileSync(file,'utf8'));
export const models=json(join(here,'models.json')), fixes=json(join(here,'review.json'));
const window={};
for(const name of ['catalog','gym-catalog','gym-index','gear-art','gear-photos','gear-guide']){
  runInNewContext(readFileSync(join(assets,name+'.js'),'utf8'),{window});
}
const {LaiyingdeGymIndex:ix,EXERCISE_LIST:exercises,LaiyingdeGearArt:art,LaiyingdeGearPhotos:photos,LaiyingdeGearGuide:guides}=window;
function linkName(url){
  const {hostname,hash}=new URL(url);
  if(hostname==='www.fitnessbrands.com')return 'LF / HS · PDF '+hash.slice(6);
  if(hostname==='www.lifefitness.com.au')return 'Life Fitness · PDF '+hash.slice(6);
  if(hostname.includes('amazonaws.com'))return 'Life Fitness · MTSDP';
  return hostname.replace(/^www\./,'');
}

export const out=join(build,'gear-v3');
export const reserve='备用机型';
export const rows=[];
const groupsByKey={},mapping={};
const special={detail:'配重特写'};
const typeName=type=>ix.styles[type]||'';
const states=new Map(models.map(v=>[v.key,v]));
assert.equal(states.size,models.length);
for(const key of Object.keys(fixes))assert(models.some(m=>m.key===key||m.id===key),'Unknown review key '+key);
const csvCell=value=>'"'+String(value).replaceAll('"','""')+'"';
const csv=lines=>'\ufeff'+lines.map(line=>line.map(csvCell).join(',')).join('\r\n')+'\r\n';

function mode(station,id,types){
  const {parked,group,title,functions}=station;
  const detail=id==='detail';
  const variants=types.map(type=>{
    const key=type?id+'-'+type:id;
    const model=states.get(key);
    assert(model&&model.id===id&&model.type===type,key);
    assert.equal(!!model.parked,!!parked,'Review matching rules for '+key);
    const {check,reference,supportReference,handholds}=model;
    assert.equal(new URL(reference).protocol,'https:');
    if(supportReference)assert.equal(new URL(supportReference).protocol,'https:');
    assert(!Object.hasOwn(groupsByKey,key),'Duplicate scene '+key);
    groupsByKey[key]=group;
    const actions=ix.actions(id,type).map(x=>({
      k:x.k,n:x.n,extra:ix.others(id,x.k).map(path=>path.join(' ＋ ')).join(' 或 ')
    }));
    assert.equal(actions.length===0,!!parked||detail,'Action availability '+key);
    mapping[key]={station:title,code:id,mode:functions[id],status:parked?'备用':detail?'特写':'在用',actions};
    return {key,type,check,reference,supportReference,handholds,label:linkName(reference),
      fix:fixes[key]||fixes[id]||'',actions,tip:guides[key]};
  });
  const guide=parked?'总表中暂时没有这款器械对应的动作，未放入健身房选项。':
    detail?'挂片式通过增减杠铃片调节重量，插片式用插销选择要提起的配重块。':guides[id]||'';
  return {id,name:functions[id],aliases:ix.searchKey(id),guide,variants,photo:parked?null:photos.source(id),
    primary:parked?types[0]:art.example(id,'')};
}
for(const s of ix.stations){
  const kinds=ix.types(s.id);
  for(const code of s.codes)assert.deepEqual(ix.types(code),kinds,'Combined station '+s.id);
  const modes=s.codes.map(code=>mode(s,code,kinds.length?kinds:['']));
  const matched=new Set(modes.flatMap(m=>m.variants.flatMap(v=>v.actions.map(x=>x.k))));
  rows.push({id:s.id,title:s.title,group:s.group,combined:s.combined,paired:art.paired(s.id),modes,
    photo:modes.some(m=>m.photo),text:ix.searchText(s),matched:matched.size});
}
for(const v of models.filter(m=>m.parked)){
  const owner=ix.owner.get(v.id);
  assert(owner);
  const s={id:v.key,title:v.title,group:reserve,functions:owner.functions,parked:true};
  rows.push({...s,modes:[mode(s,v.id,[v.type])],text:owner.title,matched:0});
}
const detail={id:'detail',title:special.detail,functions:special,group:special.detail,paired:true};
rows.push({...detail,modes:[mode(detail,'detail',['plate','pin'])]});
assert.equal(Object.keys(groupsByKey).length,models.length);
assert.equal(ix.options.size,exercises.length);
assert.equal(ix.coverage({equipment:[...ix.owner.keys()]}).matched,exercises.length);
for(const x of exercises)for(const path of ix.options.get(x.k)){
  const style=ix.needsType.get(x.k);
  const loading=Object.fromEntries(path.filter(id=>ix.weighted.has(id)).map(id=>[id,style]));
  assert(ix.filter({equipment:path,loading})(x),'Cannot equip '+x.k);
  for(const id of path){
    assert(ix.owner.has(id),x.k+' / '+id);
    const types=ix.types(id);
    const keys=(types.length?types:['']).filter(t=>!style||!t||t===style).map(t=>t?id+'-'+t:id);
    assert(keys.length&&keys.every(k=>mapping[k]?.actions.some(a=>a.k===x.k)),x.k+' / '+id);
  }
}

export function exportDirectory(){
  mkdirSync(out,{recursive:true});
  const save=(name,data)=>writeFileSync(join(out,name+'.json'),JSON.stringify(data,null,2)+'\n');
  save('catalog',groupsByKey);
  save('mapping',mapping);
  const pathName=path=>path.map(id=>{
    const owner=ix.owner.get(id);
    return owner.combined?owner.title+'（'+owner.functions[id]+'）':ix.labels[id];
  }).join(' ＋ ')||'无需专用器材';
  const lines=[['动作编号','总表名称','英文名','所需器材（满足一组即可）','其他可用组合','机型限制','优先组合代码','其他组合代码']];
  for(const x of exercises){
    const [first,...others]=ix.options.get(x.k);
    lines.push([x.k,x.n,x.en||'',pathName(first),others.map(pathName).join(' 或 '),typeName(ix.needsType.get(x.k)),
      first.join(' '),others.map(p=>p.join(' ')).join(' | ')]);
  }
  writeFileSync(join(build,'LaiYingDe-Equipment-Actions.csv'),csv(lines));
  console.log(ix.stations.length+' stations · '+exercises.length+' actions · '+models.length+' scenes');
}
