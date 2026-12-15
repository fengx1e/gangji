// Build the review index from the same IDs and reference links as the phone and Blender.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync,writeFileSync} from 'node:fs';
import {join,resolve} from 'node:path';
import {runInNewContext} from 'node:vm';
import {fileURLToPath} from 'node:url';

const here=fileURLToPath(new URL('.',import.meta.url));
const root=resolve(here,'../..'), assets=join(root,'android/src/main/assets'), build=join(root,'build');
const json=file=>JSON.parse(readFileSync(file,'utf8'));
const models=json(join(here,'models.json')), fixes=json(join(here,'review.json'));
const window={};
for(const name of ['gym-catalog','gear-art','gear-photos','gear-guide']){
  runInNewContext(readFileSync(join(assets,name+'.js'),'utf8'),{window});
}
const {GangjiEquipment:{groups},GangjiGearArt:art,GangjiGearPhotos:photos,GangjiGearGuide:guides}=window;
function linkName(url){
  const {hostname,hash}=new URL(url);
  if(hostname==='www.fitnessbrands.com')return 'LF / HS · PDF '+hash.slice(6);
  if(hostname==='www.lifefitness.com.au')return 'Life Fitness · PDF '+hash.slice(6);
  if(hostname.includes('amazonaws.com'))return 'Life Fitness · MTSDP';
  return hostname.replace(/^www\./,'');
}
const rows=[];
for(const [group,names] of Object.entries({...groups,配重特写:{detail:'配重特写'}})){
  for(const [id,title] of Object.entries(names)){
    const paired=art.paired(id)||id==='detail';
    const expected=paired?[id+'-plate',id+'-pin']:[id];
    const found=models.filter(m=>m.id===id);
    assert.deepEqual(found.map(m=>m.key).sort(),expected.toSorted());
    const variants=expected.map(key=>{
      const {type,check,reference}=found.find(m=>m.key===key);
      assert.equal(new URL(reference).protocol,'https:');
      return {key,type,check,reference,label:linkName(reference),fix:fixes[key]||fixes[id]||''};
    });
    const guide=guides[id]||'挂片式通过增减杠铃片调节重量，插片式用插销选择要提起的配重块。';
    rows.push({id,title,group,guide,variants,photo:photos.source(id),primary:art.example(id,'')});
  }
}
assert.equal(rows.flatMap(r=>r.variants).length,models.length);
for(const key of Object.keys(fixes))assert(models.some(m=>m.key===key||m.id===key),'Unknown review key '+key);

if(process.argv.includes('--groups')){
  const groupsByKey=Object.fromEntries(rows.flatMap(r=>r.variants.map(v=>[v.key,r.group])));
  writeFileSync(join(build,'gear-v2/catalog.json'),JSON.stringify(groupsByKey,null,2)+'\n');
}else if(process.argv.includes('--docs')||process.argv.includes('--check')){
  const path=join(root,'docs/equipment-review.md');
  const previous=readFileSync(path,'utf8').replace(/\r\n/g,'\n');
  const marker='## 分类索引';
  assert(previous.includes(marker));
  const lines=[previous.split(marker)[0]+marker,'',
    '下表按手机目录列出每个场景。LF / HS 指 Life Fitness 和 Hammer Strength，PDF 页码按文件顺序计算。实拍链接指向原始文件，照片中的品牌、款式和配重可与模型不同。',''];
  let section;
  for(const r of rows){
    if(section!==r.group){
      section=r.group;
      lines.push('### '+section,'','| 器材 | 场景 | 识别与核对要点 | 结构参考 | 实拍 |','| --- | --- | --- | --- | --- |');
    }
    for(const v of r.variants){
      const p=r.photo?'[原图]('+r.photo.url+')':'—';
      lines.push('| '+r.title+({pin:' · 插片式',plate:' · 挂片式'}[v.type]||'')+' | `'+v.key+'` | '+v.check+' | ['+v.label+']('+v.reference+') | '+p+' |');
    }
    if(rows[rows.indexOf(r)+1]?.group!==section)lines.push('');
  }
  const content=lines.join('\n');
  if(process.argv.includes('--check'))assert(previous===content,'Regenerate the review index with gallery.mjs --docs');
  else writeFileSync(path,content);
  console.log('Equipment review index · '+models.length+' scenes');
}else{
  const out=join(build,'gear-v2');
  const verified=new Map(json(join(out,'verified.json')).map(row=>[row.key,row]));
  const proof=json(join(out,'encoded.json'));
  const hash=buf=>createHash('sha256').update(buf).digest('hex');
  assert.equal(proof.models,hash(readFileSync(join(here,'models.json'))));
  assert.equal(proof.verified,hash(readFileSync(join(out,'verified.json'))));
  const data=file=>{
    const bytes=readFileSync(join(assets,file+'.webp'));
    if(file.startsWith('gear-models/'))assert.equal(hash(bytes),proof.images[file.split('/')[1]]);
    return 'data:image/webp;base64,'+bytes.toString('base64');
  };
  for(const r of rows){
    for(const v of r.variants){
      const report=json(join(out,'audit',v.key+'.json')), result=verified.get(v.key);
      assert(result&&!result.errors.length&&!report.issues.length&&!report.ends.length,v.key);
      Object.assign(v,{objects:report.objects,views:[data('gear-models/'+v.key),data('gear-models/'+v.key+'-side')]});
      if(report.counts['Stack plate'])v.fix+='调整配重塔护板与配重片之间的间隙。';
    }
    if(r.photo)r.photo.image=data('gear-photos/'+r.id);
  }
  // Keep the gallery self-contained. Do not copy product images or auto-fetch reference URLs.
  const template=readFileSync(join(here,'gallery.html'),'utf8');
  const html=template.replace('/* CATALOG */',()=>JSON.stringify(rows).replaceAll('<','\\u003c'));
  writeFileSync(join(build,'Gangji-Equipment-Blender.html'),html);
  console.log(models.length+' editable scenes · '+rows.filter(r=>r.photo).length+' licensed photos · '+Buffer.byteLength(html)+' bytes');
}
