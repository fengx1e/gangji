import { test } from 'node:test';
import assert from 'node:assert/strict';
import { runInNewContext } from 'node:vm';
import { readFileSync, readdirSync } from 'node:fs';

const window = {};
for (const file of ['catalog','stats','gym-catalog','gear-art','gear-guide','gear-photos','gyms','review']) {
  const url = new URL('../../main/assets/' + file + '.js', import.meta.url);
  runInNewContext(readFileSync(url, 'utf8'), {window});
}
const { GangjiReview:review, GangjiGyms:gyms, GangjiEquipment:equipment } = window;

test('every built-in movement has exactly one rule and every requirement exists', () => {
  const known = new Set(Object.values(equipment.groups).flatMap(group => Object.keys(group)));
  const ids = Object.values(equipment.exercises).flat();
  assert.equal(ids.length, new Set(ids).size);
  assert.deepEqual(ids.sort(), Array.from(window.EXERCISE_LIST, ex => ex.k).sort());
  for (const codes of gyms.requirements.values()) for (const code of codes) assert.ok(known.has(code), code);
});

test('no filter, bodyweight, combinations, bench variants and custom movements', () => {
  const has = (k,...equipment) => gyms.filter({equipment})({k});
  assert.ok(gyms.filter(null)({custom:true}));
  assert.ok(has('push-up'));
  assert.ok(!has('pull-ups'));
  assert.ok(has('pull-ups','pull'));
  assert.ok(!has('barbell-bench-press','bb','bench'));
  assert.ok(has('barbell-bench-press','bb','rack','incline'));
  assert.ok(!has('dumbbell-incline-bench-press','db','bench'));
  assert.ok(has('dumbbell-bench-press','db','incline'));
  assert.ok(!gyms.filter({equipment:[]})({custom:true,k:'push-up'}));
  assert.ok(!has('missing'));
});

const now = new Date(2026,0,4,18).getTime();
function session(days) {
  const startedAt = new Date(2026,0,4-days).getTime();
  return {startedAt, endedAt:startedAt+3600000, name:'私密', notes:{x:'私密'},
    moves:[{name:'哑铃卧推',key:'press',load:'per_hand',sets:[[1,100,15,1],[2,185,8,1],[3,185,8,1],[4,180,6,0]]}],
    kept:[{name:'跑步',key:'run',log:'distance_time',sets:[[5,0,300,1]]}],
    marks:{1:{t:'warmup'},5:{d:1000}}};
}
test('local calendar ranges include today, ignore unfinished and future sessions, retain replaced sets', () => {
  const history = [7,6,0,30,29,-1].map(session).concat({...session(0),endedAt:0});
  const data = review.report(history,'last',now);
  assert.equal(data.range,'2026-01-04');
  assert.equal(data.count,3);
  assert.equal(data.duration,60);
  assert.equal(review.report(history,'week',now).rows.length,2);
  assert.equal(review.report(history,'month',now).rows.length,4);
  const text = review.prompt(data,{period:'last',mode:'review'});
  assert.match(text,/每手18.5kg×8次×2组/);
  assert.match(text,/1000米·300秒/);
  assert.doesNotMatch(text,/15次|6次|私密|安排恢复|身体记录/);
});
test('include only chosen measurements, equipment labels and optional targets', () => {
  const latest = review.latest({measurements:[
    {day:'2025-12-30',weight:70,height:180},{day:'2026-01-04',weight:71.2},{day:'2026-01-05',weight:72}
  ]},{height:{label:'身高',unit:'cm'},weight:{label:'体重',unit:'kg'}},now);
  assert.equal(latest.height,'身高 180cm（2025-12-30）');
  const text = review.prompt(review.report([],'week',now),{mode:'plan',period:'week',days:3,minutes:45,
    template:{name:'私密',moves:[{key:'a',name:'划船',sets:[[0,100,10,0,'warmup'],[0,300,8,0]]}]},
    body:[latest.weight],gear:gyms.names({name:'私密',equipment:['db']})});
  assert.match(text,/体重 71.2kg（2026-01-04）/);
  assert.match(text,/3 天.*\n.*45 分钟/);
  assert.match(text,/可用器材：哑铃/);
  assert.match(text,/暂无已保存训练/);
  assert.match(text,/划船 30kg×8次/);
  assert.doesNotMatch(text,/10kg|私密|身高/);
});
test('log formats distinguish assistance, sides, RPE, timed holds, distance and bodyweight', () => {
  for (const [log,expected] of Object.entries({assisted_reps:'辅助5kg×12次',weight_time:'5kg·12秒',
    time:'5kg·12秒',weight_distance:'5kg·40米',bw_reps:'自重+5kg×12次',reps:'12次'})) {
    assert.equal(review.setText({log,weight:5,reps:12,distance:40,side:'R',rpe:8}), '右'+expected+' RPE8');
  }
});
test('long prompts stop at movement boundaries and disclose omitted detail', () => {
  const text = review.prompt(review.report(Array.from({length:600},()=>session(0)),'week',now),{period:'week'});
  assert.ok(text.length <= 20000);
  assert.match(text,/共 600 次/);
  assert.match(text,/部分明细因篇幅省略/);
});

test('equipment illustrations cover the inventory and explicit loading rules keep generic moves',()=>{
  const art=window.GangjiGearArt;
  const codes=Object.values(equipment.groups).flatMap(Object.keys);
  const drawings=codes.map(id=>art.photo(id));
  assert.equal(new Set(drawings).size,codes.length);
  for(const photo of drawings)assert.match(photo,/class="gear-photo model-[a-z-]+"/);
  for(const [id,type] of gyms.needsType){
    const codes=gyms.requirements.get(id);
    assert.equal(codes.length,1);
    const code=codes[0];
    assert.ok(art.variants.has(code),id);
    assert.ok(window.GangjiGearGuide[code]);
    const allowed=choice=>gyms.filter({equipment:codes,loading:{[code]:choice}})({k:id});
    for(const v of ['both',undefined,type])assert.ok(allowed(v),id);
    assert.equal(allowed(type==='pin'?'plate':'pin'),false,id);
  }
  const gym={equipment:['shoulder'],loading:{shoulder:'pin'}};
  assert.ok(gyms.filter(gym)({k:'gj_0124'}));
  assert.match(gyms.names(gym)[0],/插片式/);
});

test('inventory explains baseline, single-equipment and combined matches',()=>{
  const count=equipment=>gyms.coverage({equipment});
  assert.deepEqual({...count([])},{base:238,additional:0,matched:238,total:1068});
  assert.equal(count(['db']).matched,339);
  assert.equal(count(['db','bench']).matched,399);
  assert.equal(count(Object.values(equipment.groups).flatMap(Object.keys)).matched,1068);
});

test('machine anatomy and loading options are independent',()=>{
  const art=window.GangjiGearArt;
  assert.equal(art.variants.size,31);
  for(const code of art.variants){
    assert.ok(window.GangjiGearGuide[code]);
    for(const type of ['pin','plate']){
      const shown=art.example(code,type);
      assert.ok(art.paired(code));
      assert.equal(shown,type);
      assert.ok(art.photo(code,type).includes('data-image="'+code+'-'+shown+'"'));
      assert.ok(art.detail(type).includes('data-image="detail-'+type+'"'));
    }
  }
});

test('Blender views and thumbnails cover every machine, loading system and close-up exactly once',()=>{
  const art=window.GangjiGearArt, guide=window.GangjiGearGuide;
  const assets=new URL('../../main/assets/',import.meta.url);
  const manifest=JSON.parse(readFileSync(new URL('../../../../tools/gear-studio/models.json',import.meta.url)));
  const codes=Object.values(equipment.groups).flatMap(Object.keys);
  assert.equal(codes.length,95);
  const keys=codes.flatMap(id=>art.paired(id)?[id+'-pin',id+'-plate']:[id]);
  keys.push('detail-pin','detail-plate');
  assert.deepEqual(manifest.map(x=>x.key).sort(),keys.sort());
  const css=readFileSync(new URL('gear-models.css',assets),'utf8');
  const files=[];
  for(const row of manifest){
    const {id,key,type}=row;
    assert.match(row.reference,/^https:\/\//);
    assert.ok(row.check && row.primary.length===3 && row.secondary.length===3,key);
    assert.notDeepEqual(row.primary,row.secondary);
    if(id!=='detail')assert.ok(guide[id],id);
    for(const [view,suffix] of [['main',''],['side','-side'],['thumb','-thumb']]){
      const style='model-'+key+suffix;
      const file=key+suffix+'.webp';
      const html=art.photo(id==='detail'?key:id,type,view);
      assert.ok(html.includes('class="gear-photo '+style+'"'),key);
      assert.ok(html.includes('data-image="'+key+'"'),key);
      assert.ok(css.includes('.'+style+' { background-image:url("gear-models/'+file+'"); }'),file);
      const data=readFileSync(new URL('gear-models/'+file,assets));
      assert.equal(data.toString('ascii',8,12),'WEBP',file);
      files.push(file);
    }
  }
  assert.deepEqual(readdirSync(new URL('gear-models/',assets)).sort(),files.sort());
  assert.ok(!readdirSync(assets).some(f=>/^gear-\d+\.webp$/.test(f)));
});

test('real equipment photos ship with local credits and a license for each source',()=>{
  const photos=window.GangjiGearPhotos;
  const asset=file=>readFileSync(new URL('../../main/assets/'+file,import.meta.url));
  const credits=asset('licenses/gear-photos.txt').toString(),css=asset('gyms.css').toString();
  const ids=Object.values(equipment.groups).flatMap(Object.keys).filter(id=>photos.source(id));
  assert.equal(ids.length,34);
  for(const id of ids){
    const src=photos.source(id),path='gear-photos/'+id+'.webp';
    assert.equal(asset(path).toString('ascii',8,12),'WEBP');
    assert.ok(css.includes('url("'+path+'")'));
    assert.ok(photos.image(id).includes('real-'+id+'"'));
    assert.ok(src.url.startsWith('https://commons.wikimedia.org/wiki/File:'));
    const record=credits.split('\n\n').find(row=>row.includes(path));
    for(const value of [src.author,src.license,src.url,src.terms])assert.ok(value && record.includes(value),id);
  }
});
