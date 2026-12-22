// Review the same physical stations, function IDs and variants as the phone.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync,writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {assets,build,exportDirectory,here,json,models,out,root,rows} from './directory.mjs';

if(process.argv.includes('--groups')){
  exportDirectory();
}else if(process.argv.includes('--docs')||process.argv.includes('--check')){
  const path=join(root,'docs/equipment-review.md');
  const previous=readFileSync(path,'utf8').replace(/\r\n/g,'\n');
  const marker='## 分类索引';
  assert(previous.includes(marker));
  const lines=[previous.split(marker)[0]+marker,'',
    '按手机目录列出场景。动作数量包含组合要求和可选替代项，同一动作可在多行出现。握段指单独检查的握持位置，空白以长横线表示。LF / HS 指 Life Fitness 和 Hammer Strength，PDF 页码按文件顺序计算。实拍链接指向原始文件，照片中的品牌、款式和配重可与模型不同。',''];
  let section;
  for(const r of rows){
    if(section!==r.group){
      section=r.group;
      lines.push('### '+section,'','| 器材与功能 | 场景 | 动作数 | 握段 | 识别与核对要点 | 参考 | 实拍 |','| --- | --- | ---: | ---: | --- | --- | --- |');
    }
    for(const m of r.modes)for(const v of m.variants){
      const p=m.photo?'[原图]('+m.photo.url+')':'—';
      const refs='['+v.label+']('+v.reference+')'+(v.supportReference?' · [补图]('+v.supportReference+')':'');
      const label=r.parked?r.title:(r.combined?'两用 · '+m.name:r.title)+({pin:' · 插片式',plate:' · 挂片式'}[v.type]||'');
      lines.push('| '+[label,'`'+v.key+'`',r.id==='detail'?'—':v.actions.length,v.handholds||'—',v.check,refs,p].join(' | ')+' |');
    }
    if(rows[rows.indexOf(r)+1]?.group!==section)lines.push('');
  }
  const content=lines.join('\n');
  if(process.argv.includes('--check'))assert(previous===content,'Regenerate the review index with gallery.mjs --docs');
  else writeFileSync(path,content);
  console.log('Equipment review index · '+models.length+' scenes');
}else{
  exportDirectory();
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
  for(const r of rows)for(const m of r.modes){
    for(const v of m.variants){
      const report=json(join(out,'audit',v.key+'.json')), result=verified.get(v.key);
      assert(result&&!result.errors.length&&!report.issues.length&&!report.ends.length,v.key);
      assert.equal(report.grips.length,v.handholds);
      v.objects=report.objects;
      v.views=['','-side'].map(suffix=>{
        if(!r.parked)return data('gear-models/'+v.key+suffix);
        const bytes=readFileSync(join(out,'renders',v.key+suffix+'.png'));
        assert.equal(hash(bytes),result.views[suffix?'secondary':'primary'].sha256);
        return 'data:image/png;base64,'+bytes.toString('base64');
      });
    }
    if(m.photo)m.photo.image=data('gear-photos/'+m.id);
  }
  // Keep the gallery self-contained. Do not fetch reference URLs.
  const template=readFileSync(join(here,'gallery.html'),'utf8');
  const html=template.replace('/* CATALOG */',()=>JSON.stringify(rows).replaceAll('<','\\u003c'));
  writeFileSync(join(build,'LaiYingDe-Equipment-Blender.html'),html);
  console.log(models.length+' editable scenes · '+rows.filter(r=>r.photo).length+' licensed photos · '+Buffer.byteLength(html)+' bytes');
}
