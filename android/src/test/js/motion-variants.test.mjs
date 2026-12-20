import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync, mkdtempSync, rmSync, mkdirSync, writeFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {runInNewContext} from 'node:vm';
import {copyVariants} from '../../../../harmony/variants.mjs';

const window = {};
for (const file of ['catalog', 'gym-catalog', 'gym-index', 'motion-variants']) {
  const url = new URL('../../main/assets/' + file + '.js', import.meta.url);
  runInNewContext(readFileSync(url, 'utf8'), {window});
}
const {GangjiGymIndex:index, GangjiMotionVariants:{create}} = window;
const keys = new Set(window.EXERCISE_LIST.map(e => e.k));
const routes = [...index.requirements].flatMap(([key, codes]) =>
  codes.filter(code => index.weighted.has(code)).map(station => [key, station]));
const options = routes.filter(([key, station]) =>
  index.types(station).length === 2 && !index.needsType.has(key));
const pair = station => ({station, primary:'pin', alternative:'plate'});
const manifest = items => ({version:1, items});
const fixture = manifest(Object.fromEntries(routes.map(([key, station]) => [key, pair(station)])));
const key = 'machine-pec-fly';
const gym = {equipment:['fly', 'reverse'], loading:{fly:'plate', reverse:'pin'}};

test('all dual routes select from the current gym without editing it', () => {
  assert.equal(routes.length, 63);
  assert.equal(options.length, 41);
  for (const [primary, alternative] of [['pin', 'plate'], ['plate', 'pin']]) {
    const api = create(keys, index, manifest(Object.fromEntries(options.map(([id, station]) =>
      [id, {station, primary, alternative}]))));
    for (const [id, station] of options) {
      const item = Object.freeze({equipment:Object.freeze([station]), loading:Object.freeze({[station]:alternative})});
      assert.equal(api.select(id, item), alternative, id);
      assert.equal(api.source(id, alternative), 'motions/' + alternative + '/' + id + '.webp');
      assert.equal(api.source(id, primary), 'motions/' + id + '.webp');
      assert.match(api.controls(id, item), new RegExp('data-kind="' + alternative + '" aria-pressed="true"'));
      for (const profile of [undefined, {}, {equipment:[],loading:item.loading}, {equipment:[station]},
          {equipment:[station], loading:{[station]:'both'}}, {equipment:[station], loading:{[station]:primary}}]) {
        assert.equal(api.select(id, profile), primary, id);
      }
    }
  }
});

test('the two functions of a combination machine can have different saved styles', () => {
  const api = create(keys, index, fixture);
  for (const [a, b, first, second] of [['fly','reverse',key,'reverse-pec-deck'],
      ['curl','extension','machine-preacher-curl','machine-tricep-extension'],
      ['adduct','abduct','machine-hip-adduction','machine-hip-abduction']]) {
    const profile = {equipment:[a,b],loading:{[a]:'plate',[b]:'pin'}};
    assert.equal(api.select(first, profile), 'plate');
    assert.equal(api.select(second, profile), 'pin');
  }
});

test('a stale alternative cannot bypass the required machine type or point to another station', () => {
  const api = create(keys, index, fixture);
  for (const [id] of routes.filter(([id]) => index.needsType.has(id))) {
    assert.equal(api.controls(id, gym), '', id);
    assert.equal(api.source(id, 'plate'), 'motions/' + id + '.webp');
  }
  for (const entry of [null, pair('press'), {...pair('fly'),alternative:'pin'},
      {...pair('fly'),alternative:'../invalid'}, {...pair('fly'),primary:'both'}]) {
    assert.equal(create(keys, index, manifest({[key]:entry})).select(key, gym), '');
  }
  for (const id of ['../bad','ex_0025','USER-1','__proto__']) {
    assert.equal(api.source(id, 'plate'), '');
  }
  assert.equal(create(new Set(),index,fixture).controls(key,gym),'');
});

test('older hosts have no switch and invalid native data falls back to the main file', () => {
  for (const host of [undefined, {}, {motionVariants:()=>'{bad'}, {motionVariants(){throw Error('bridge');}}]) {
    window.Strength = host;
    const api = create(keys, index);
    assert.equal(api.controls(key, gym), '');
    assert.equal(api.source(key, 'plate'), 'motions/' + key + '.webp');
  }
  window.Strength = {motionVariants:()=>JSON.stringify(fixture)};
  assert.equal(create(keys,index).select(key,gym), 'plate');
  window.LaiyingdeMotionVariants = fixture;
  delete window.Strength;
  assert.equal(create(keys,index).select(key,gym), 'plate');
  delete window.LaiyingdeMotionVariants;
});

test('a missing second file tries the main demo once, then offers text without retrying', () => {
  const api = create(keys,index,fixture);
  const caption = {};
  let removed = 0, fallback;
  const stage = {querySelector:css=>css === '.motion-caption' ? caption : {remove(){removed++;}}};
  const target = {tagName:'IMG',dataset:{motion:key},src:api.source(key,'plate'),closest:()=>stage,
    getAttribute(){return this.src;},parentElement:{classList:{add:name=>assert.equal(name,'gif-empty')}},
    replaceWith:text=>{fallback=text;}};
  api.recover({target});
  assert.equal(target.src,api.source(key));
  assert.equal(removed,1);
  assert.match(caption.textContent,/已显示插片式/);
  api.recover({target});
  assert.equal(fallback,'—');
  assert.match(caption.textContent,/动作要领/);
  api.recover({target:{tagName:'IMG'}});
});

test('the Harmony staging step checks both copies and rejects unsafe paths', t => {
  const root = mkdtempSync(join(tmpdir(),'gangji-variants-'));
  t.after(()=>rmSync(root, {recursive:true,force:true}));
  const target = join(root,'target');
  mkdirSync(target);
  mkdirSync(join(root,'plate'));
  assert.equal(copyVariants(root,target,keys),null);
  const hash = value=>createHash('sha256').update(value).digest('hex');
  const good = {...pair('fly'),primarySha256:hash('main'),sha256:hash('second')};
  writeFileSync(join(target,key+'.webp'),'main');
  writeFileSync(join(root,'plate',key+'.webp'),'second');
  const stage = (id,entry)=>{
    writeFileSync(join(root,'variants.json'),JSON.stringify(manifest({[id]:entry})));
    return copyVariants(root,target,keys);
  };
  assert.deepEqual(stage(key,good),manifest({[key]:good}));
  assert.equal(readFileSync(join(target,'plate',key+'.webp'),'utf8'),'second');
  assert.throws(()=>stage('../outside',good));
  for (const changed of [{sha256:hash('stale')},{primarySha256:hash('other')},{alternative:'..'},
    {alternative:'pin'},{station:'invalid/path'},{sha256:good.primarySha256}]) {
    assert.throws(()=>stage(key,{...good,...changed}));
  }
});
