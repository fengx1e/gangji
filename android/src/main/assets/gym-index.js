'use strict';

// Keep the saved function IDs independent of the physical stations displayed in the gym.
window.GangjiGymIndex = (() => {
  const {groups, exercises, alternatives} = window.GangjiEquipment;
  const labels = Object.assign({}, ...Object.values(groups));
  const styles = {plate:'挂片式', pin:'插片式', both:'两种都有'};
  const dual = {
    fly: {title:'蝴蝶机／反向飞鸟', functions:{fly:'蝴蝶夹胸', reverse:'反向飞鸟'}},
    curl: {title:'二头弯举／三头伸展', functions:{curl:'二头弯举', extension:'三头伸展'}},
    adduct: {title:'髋内收／髋外展', functions:{adduct:'髋内收', abduct:'髋外展'}}
  };
  const stations = [], owner = new Map();
  for (const [group, entries] of Object.entries(groups)) {
    for (const [id, title] of Object.entries(entries)) {
      if (owner.has(id)) continue;
      const item = dual[id] || {title, functions:{[id]:title}};
      const codes = Object.keys(item.functions);
      const station = {...item, id, group, codes, combined:codes.length>1};
      stations.push(station);
      for (const code of codes) owner.set(code, station);
    }
  }

  const aliases = {
    decline:'下斜卷腹凳 下斜仰卧起坐凳 腹肌板',
    incline:'可调凳 上斜凳', rack:'卧推架 深蹲架', cable:'龙门架 绳索站', legpress:'腿举机 倒蹬机',
    pull:'引体向上', trx:'TRX', bb:'杠铃', bike:'动感单车', db:'哑铃', fly:'夹胸机 蝴蝶夹胸 pec fly',
    reverse:'反向蝴蝶机 后束 rear delt', curl:'肱二头肌 牧师凳弯举 二头机 biceps',
    extension:'肱三头肌 三头机 triceps', adduct:'内收机 夹腿机', abduct:'外展机 开腿机',
    press:'器械推胸 平板推胸机 水平推胸机 坐姿推胸机', lyingpress:'平躺卧推机 器械卧推',
    row:'器械划船机 分动式划船 坐姿划船', highrow:'高位分动划船 分动式高位划船 high row',
    dips:'坐姿下压 双杠臂屈伸', pendulum:'悍马机深蹲 V 字深蹲 V-Squat', hinge:'硬拉机'
  };
  const searchKey = code=>(labels[code]+' '+(aliases[code]||'')).toLowerCase();
  function searchText(station) {
    const kinds = types(station.id);
    return [station.title, ...station.codes.map(searchKey), ...Object.values(station.functions),
      station.combined?'两用机 双功能':'', kinds.includes('plate')?'挂片式 杠铃片':'',
      kinds.includes('pin')?'插片式 插销式 配重块':''].join(' ').toLowerCase();
  }

  const requirements = new Map(), options = new Map(), needsType = new Map();
  const parse = codes => codes ? codes.split(' ') : [];
  for (const [codes, keys] of Object.entries(exercises)) {
    const needs = parse(codes);
    for (const key of keys) {
      requirements.set(key, needs);
      options.set(key, [needs, ...(alternatives[key] || []).map(parse)]);
    }
  }

  const weighted = new Set((
    'pulldown row highrow tbar press lyingpress upperpress lowerpress fly reverse shoulder lateral curl extension dips pullover shrug '+
    'seatedpress quad seatedcurl lyingcurl kneelcurl hip adduct abduct kickback calf seatcalf donkey hinge crunch twist back'
  ).split(' '));
  // These distinctions depend on the particular mechanisms in the illustrated inventory.
  // E.g. a detachable V bar cannot be fitted to the two independent levers in pulldown-plate.
  const mechanisms = {
    'lever-lateral-wide-pulldown':'plate',
    'single-arm-lat-pulldown':'pin', gj_0112:'pin', 'wide-grip-lat-pulldown':'pin',
    'neutral-grip-lat-pulldown':'pin', 'narrow-pulldown':'pin', gj_0120:'pin',
    'machine-pulldown':'pin', 'lat-pulldown':'pin',
    'hammer-strength-iso-lateral-bench-press':'plate'
  };
  const catalog = window.EXERCISE_LIST;
  const indexed = new Map(Object.keys(labels).map(id=>[id,[]]));
  for (const x of catalog) {
    const text = [x.k,x.n,x.en].join(' ');
    if (/plate[- ]loaded|挂片式/i.test(text)) needsType.set(x.k,'plate');
    else if (/selectorized|weight[- ]stack|插片式|插销式/i.test(text)) needsType.set(x.k,'pin');
    else if (mechanisms[x.k]) needsType.set(x.k,mechanisms[x.k]);
    for (const id of new Set(options.get(x.k)?.flat())) indexed.get(id).push(x);
  }

  function compatible(key,type) {
    const required = needsType.get(key);
    return !required || !type || type==='both' || type===required;
  }
  // No style enters the picker without at least one real matching action.
  function actions(id,type) {
    const rows = indexed.get(id) || [];
    return !weighted.has(id) || !type ? rows : rows.filter(x=>compatible(x.k,type));
  }
  const available = new Map([...weighted].map(id=>[id,['plate','pin'].filter(type=>actions(id,type).length)]));
  const types = id=>available.get(id) || [];
  function others(id,key) {
    const qualifying = options.get(key).filter(path=>path.includes(id));
    const list = qualifying.map(path=>path.filter(code=>code!==id).map(code=>labels[code]));
    return list.some(rest=>!rest.length) ? [] : list;
  }
  function filter(gym) {
    if (!gym) return ()=>true;
    const have = new Set(gym.equipment);
    if (have.has('incline')) have.add('bench');
    if (have.has('bb')) have.add('plate');
    return ex=>!ex.custom && !!options.get(ex.k)?.some(path=>path.every(id=>
      have.has(id) && (!weighted.has(id) || compatible(ex.k,gym.loading?.[id]))));
  }
  // Equipment a gym lacks for an exercise, from its cheapest way to do it: [] when it fits, null when unknown.
  function lacking(gym, key) {
    if (!gym) return [];
    const paths = options.get(key);
    if (!paths) return null;
    const have = new Set(gym.equipment);
    if (have.has('incline')) have.add('bench');
    if (have.has('bb')) have.add('plate');
    let best = null;
    for (const path of paths) {
      const miss = path.filter(id=>!have.has(id) || (weighted.has(id) && !compatible(key,gym.loading?.[id])));
      if (!best || miss.length < best.length) best = miss;
    }
    return (best || []).map(id=>labels[id] + (have.has(id) ? '（' + styles[needsType.get(key)] + '）' : ''));
  }
  const base = catalog.filter(filter({equipment:[]})).length;
  function coverage(gym) {
    const matched = catalog.filter(filter(gym)).length;
    return {base, additional:matched-base, matched, total:catalog.length};
  }
  function names(gym) {
    const have = new Set(gym.equipment);
    const entries = new Set(gym.equipment.map(code=>owner.get(code)).filter(Boolean));
    return [...entries].map(station=>{
      const selected = station.codes.filter(code=>have.has(code));
      const kind = code=>{
        const type=gym.loading?.[code], allowed=types(code);
        if (allowed.length===1) {
          if (type && type!=='both' && type!==allowed[0]) return styles[type]+'，总表暂无对应动作';
          return styles[allowed[0]];
        }
        return styles[type] || '';
      };
      const withKind = (name,type)=>name+(type?'（'+type+'）':'');
      if (selected.length===1) return withKind(labels[selected[0]],kind(selected[0]));
      // Old profiles may have recorded the two directions with different resistance systems.
      if (kind(selected[0])!==kind(selected[1]))
        return selected.map(id=>withKind(labels[id],kind(id))).join('、');
      return withKind(station.title,['两用',kind(selected[0])].filter(Boolean).join(' · '));
    });
  }
  return {stations, owner, labels, styles, searchKey, searchText, requirements, options, needsType, weighted, types, actions, lacking,
    others, filter, coverage, names};
})();
