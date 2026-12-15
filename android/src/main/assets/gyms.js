'use strict';

(function () {
  const { groups, exercises } = window.GangjiEquipment;
  const labels = Object.assign({}, ...Object.values(groups));
  const requirements = new Map();
  for (const [codes, keys] of Object.entries(exercises)) {
    const needs = codes ? codes.split(' ') : [];
    for (const key of keys) requirements.set(key, needs);
  }
  const defaults = { active:'', items:[] };
  const inventory = personal => personal?.gyms || defaults;
  const current = personal => inventory(personal).items.find(g => g.id === inventory(personal).active);
  const art = window.GangjiGearArt, guide = window.GangjiGearGuide, photos = window.GangjiGearPhotos;
  const styles = {plate:'挂片式', pin:'插片式', both:'两种都有'};
  const names = gym => gym.equipment.filter(code => labels[code]).map(code => {
    const kind = styles[gym.loading?.[code]];
    return labels[code] + (kind ? '（' + kind + '）' : '');
  });
  // Only constrain variants specified by a stable catalog ID or explicit movement name.
  const needsType = new Map();
  for (const x of window.EXERCISE_LIST) {
    const text = [x.k, x.n, x.en].join(' ');
    if (/plate[- ]loaded|挂片式/i.test(text)) needsType.set(x.k,'plate');
    else if (/selectorized|weight[- ]stack|插片式|插销式/i.test(text)) needsType.set(x.k,'pin');
  }

  const aliases = { incline:'可调凳 上斜凳', rack:'卧推架 深蹲架', cable:'龙门架 绳索站', legpress:'腿举机 倒蹬机',
    pull:'引体向上', trx:'TRX', bb:'杠铃', bike:'动感单车', db:'哑铃', fly:'夹胸机' };

  // No selection keeps the entire catalog. Explicitly selecting an empty room
  // keeps only moves known to work without specialized equipment.
  function filter(gym) {
    if (!gym) return () => true;
    const have = new Set(gym.equipment);
    if (have.has('incline')) have.add('bench');
    if (have.has('bb')) have.add('plate');
    return ex => {
      if (ex.custom) return false; // A broad equipment category cannot certify a custom exercise.
      const needs = requirements.get(ex.k);
      const type = needsType.get(ex.k);
      return !!needs && needs.every(id => {
        const kind = gym.loading?.[id];
        return have.has(id) && (!type || !kind || kind === 'both' || kind === type);
      });
    };
  }

  const catalog=window.EXERCISE_LIST;
  const base=catalog.filter(filter({equipment:[]})).length;
  function coverage(gym){
    const matched=catalog.filter(filter(gym)).length;
    return {base,additional:matched-base,matched,total:catalog.length};
  }

  function selector(personal, esc) {
    const gym = current(personal);
    return '<button type="button" class="gym-selector' + (gym ? ' chosen' : '') +
      '" data-act="openGyms" aria-label="切换训练场地">' +
      '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M2 10v4m3-8v12m3-10v8m0-4h8m0-4v8m3-10v12m3-8v4"/></svg>' +
      '<span>' + esc(gym ? gym.name : '不限场地') + '</span>⌄</button>';
  }

  function mount(root, personal, esc, exit, save) {
    if (root.querySelector('.gym-sheet')) return;
    const {items, active} = inventory(personal);
    let draft, closePicture;
    const btn = (act, title, cls = 'btn') => '<button type="button" class="' + cls + '" data-gym="' + act + '">' + title + '</button>';
    const header = (title, body, foot) => {
      root.innerHTML = '<div class="overlay-backdrop" data-gym="back"></div><section class="sheet gym-sheet">' +
        '<div class="sheet-handle"></div><div class="sheet-head"><h3 class="sheet-title">' + title + '</h3>' +
        btn('back', '×', 'icon-btn') + '</div>' + body + foot + '</section>';
      root.querySelector('.gym-sheet').back = back;
      bind();
      root.querySelector('[data-gym=back].icon-btn').setAttribute('aria-label', '关闭');
    };
    function back() { if (closePicture) closePicture(); else if (draft && items.length) list(); else exit(); }
    function list() {
      draft = null;
      const option = (id, name, hint) => '<div class="gym-option' + (active === id ? ' chosen' : '') + '">' +
        btn('use:' + id, '<span>' + (active === id ? '✓' : '○') + '</span><span><b>' + esc(name) +
          '</b><small>' + esc(hint) + '</small></span>', 'gym-pick') +
        (id ? btn('edit:' + id, '编辑', 'btn btn-sm') : '') + '</div>';
      header('我的健身房', '<div class="sheet-body">' + option('', '不限场地', '显示完整动作库') +
        items.map(g => option(g.id, g.name, (names(g).length ? names(g).length + ' 种器材' : '无需专用器材') + ' · 可做 ' + coverage(g).matched + ' 个动作')).join('') +
        '<div class="profile-note">场地筛选会影响选动作、课表库和动作推荐。选择「不限场地」可查看和添加自定义动作。场地仅保存在本机和本地备份中。</div></div>',
        items.length < 20 ? btn('new', '＋ 添加健身房', 'btn btn-primary') : '');
    }
    function edit(gym) {
      draft = gym || { id:'g_' + Date.now().toString(36), name:'', equipment:[] };
      const picked = new Set(draft.equipment);
      const loading = {...draft.loading};
      const tile = (id,title) => {
        const active = picked.has(id), variant = art.variants.has(id);
        return '<div class="gear-tile"><label><input type="checkbox" value="' + id + '"' +
          (active ? ' checked' : '') + '><span>' + (photos.source(id)?photos.image(id):art.photo(id,loading[id])) + '<b>' + title + '</b></span></label>' +
          btn('picture:'+id, variant ? styles[loading[id]] || '配重对照' : photos.source(id)?'看实拍':'看示意', 'gear-zoom' + (variant?' compare':'')) + '</div>';
      };
      const sections = Object.entries(groups).map(([title, group]) =>
        '<section class="gear-section"><h4>' + title + '</h4><div class="gear-grid">' +
        Object.entries(group).map(([id,title])=>tile(id,title)).join('') + '</div></section>').join('');
      header(gym ? '编辑健身房' : '添加健身房',
        '<label class="gym-name">场地名称<input maxlength="24" id="gym-name" placeholder="例如 公司楼下、家里" value="' + esc(draft.name) + '"></label>' +
        '<div class="gear-search"><input type="search" id="gear-find" class="search-input" placeholder="查找器材，如史密斯、腿举" aria-label="查找器材">' +
        '<button type="button" id="gear-real-only" aria-pressed="false">只看实拍</button></div>' +
        '<div class="gym-count"><div aria-live="polite"><b></b><small></small></div>' + btn('clear','清空','btn btn-sm btn-ghost') + '</div>' +
        '<div class="sheet-body"><div class="profile-note">点图勾选，需多种器材的动作选齐才计入。可调凳兼作平凳，杠铃套装含杠铃片。白底图为 AI 示意，实拍可放大核对。</div>' +
        sections + '<div class="profile-note hidden" id="gear-empty">未找到匹配器材，请换个关键词。</div></div>' +
        '<div role="status" class="gym-error"></div><div class="gym-actions">' +
        (gym ? btn('delete','删除','btn btn-danger') : '') + btn('save','保存并使用','btn btn-primary') + '</div>', '');
      const name = root.querySelector('#gym-name'), search = root.querySelector('#gear-find');
      const count = () => {
        const {matched,base,additional,total}=coverage({equipment:[...picked],loading});
        root.querySelector('.gym-count b').textContent = '已选 '+picked.size+' 种 · 可做 '+matched+' / '+total+' 个动作';
        root.querySelector('.gym-count small').textContent = '无需专用器材 '+base+' 个 · '+(picked.size?'器材新增 '+additional+' 个':'勾选器材可增加动作');
      };
      count();
      const realOnly = root.querySelector('#gear-real-only');
      realOnly.onclick = () => {
        realOnly.setAttribute('aria-pressed',String(realOnly.getAttribute('aria-pressed')!=='true'));
        search.oninput();
      };
      search.oninput = () => {
        const onlyPhotos = realOnly.getAttribute('aria-pressed')==='true';
        const terms = search.value.trim().toLowerCase().split(/\s+/);
        for (const section of root.querySelectorAll('.gear-section')) {
          for (const input of section.querySelectorAll('input')) {
            const text = labels[input.value] + ' ' + (aliases[input.value] || '') +
              (art.variants.has(input.value)?' 挂片式 杠铃片 插片式 插销式 配重块':'');
            input.closest('.gear-tile').classList.toggle('hidden', (onlyPhotos&&!photos.source(input.value)) || !terms.every(q=>text.toLowerCase().includes(q)));
          }
          section.classList.toggle('hidden', !section.querySelector('.gear-tile:not(.hidden)'));
        }
        root.querySelector('#gear-empty').classList.toggle('hidden', !!root.querySelector('.gear-section:not(.hidden)'));
      };
      const sheet = root.querySelector('.gym-sheet');
      function repaint(id) {
        sheet.querySelector('.gear-grid input[value="'+id+'"]').closest('.gear-tile').outerHTML = tile(id, labels[id]);
      }
      function inspect(id) {
        const variant = art.variants.has(id), box = document.createElement('div');
        box.className = 'gear-inspect';
        box.setAttribute('role','dialog');
        box.setAttribute('aria-label',labels[id]);
        box.setAttribute('aria-modal','true');
        const source=photos.source(id);
        const pair=variant&&!source&&art.paired(id);
        const real=source?'<button class="gear-open-photo" type="button" data-enlarge aria-label="查看完整实拍与来源">'+
          photos.image(id)+'<span>放大实拍 ↗</span></button>':'';
        const credit=source?'<details class="gear-credit"><summary>摄影 · '+esc(source.author)+'　'+esc(source.license)+
          '</summary><div>Wikimedia Commons · 已缩放并转换为 WebP，保留原许可。<br>'+esc(source.url)+'<br>'+esc(source.terms)+'</div></details>':'';
        const cue=guide[id]?'<p class="gear-cue">'+esc(guide[id])+'</p>':'';
        const example=variant&&!pair?'<div class="gear-example">'+(real||art.photo(id))+'<div><b>'+
          (source?'实拍 · 辨认要点':styles[art.example(id)]+'示意')+'</b>'+cue+'</div></div>'+credit:cue;
        const choice = (type,desc) => '<button type="button" data-type="'+type+'" aria-pressed="'+
          (picked.has(id)&&(loading[id]||'')===type)+'">'+(desc?(pair?art.photo(id,type):'')+art.detail(type):'')+
          '<b>'+(styles[type]||'不区分')+'</b>'+(desc?'<small>'+desc+'</small>':'')+'</button>';
        box.innerHTML = '<div class="sheet-head"><h3 class="sheet-title">'+labels[id]+'</h3>'+
          '<button type="button" class="icon-btn" aria-label="返回器材列表">×</button></div>'+
          (variant?example+'<div class="gear-types'+(pair?'':' single')+'">'+
            choice('plate','在活动挂杆上加减杠铃片')+choice('pin','用插销选择成叠的配重块')+
            choice('both')+choice('')+'</div><p class="gear-hint">配重特写为 AI 示意。请按实际配重选择，存放杠铃片的挂杆不算挂片式。</p>':
            (real||art.photo(id))+cue+credit+'<button type="button" class="btn btn-primary" data-toggle>'+ (picked.has(id)?'取消勾选':'添加到场地')+'</button>');
        const children = [...sheet.children];
        children.forEach(node=>node.inert=true);
        sheet.append(box);
        closePicture = () => {
          box.remove(); children.forEach(node=>node.inert=false); closePicture=null;
          sheet.querySelector('[data-gym="picture:'+id+'"]').focus({preventScroll:true});
        };
        box.onclick = e => {
          const b=e.target.closest('button');
          if (!b) return;
          if (b.hasAttribute('data-enlarge')) {
            const dismiss=closePicture, view=document.createElement('div');
            view.className='gear-inspect gear-full';
            view.setAttribute('role','dialog');
            view.setAttribute('aria-modal','true');
            view.setAttribute('aria-label',labels[id]+'实拍');
            view.innerHTML='<div class="sheet-head"><h3 class="sheet-title">'+labels[id]+' · 实拍</h3>'+
              '<button class="icon-btn" type="button" aria-label="返回器材详情">×</button></div>'+photos.image(id)+credit;
            box.inert=true;
            sheet.append(view);
            closePicture=()=>{view.remove();box.inert=false;closePicture=dismiss;b.focus({preventScroll:true});};
            view.querySelector('button').onclick=closePicture;
            view.querySelector('button').focus({preventScroll:true});
            return;
          }
          if (b.hasAttribute('data-type')||b.hasAttribute('data-toggle')) {
            if (!variant && picked.has(id)) picked.delete(id); else picked.add(id);
            if (b.dataset.type) loading[id]=b.dataset.type; else delete loading[id];
            repaint(id); count();
          }
          closePicture();
        };
        box.querySelector('button').focus({preventScroll:true});
      }
      sheet.addEventListener('click',e=>{
        const id=e.target.closest('.gear-zoom')?.dataset.gym.split(':')[1];
        if(id)inspect(id);
      });
      sheet.onchange = e => {
        if (e.target.type !== 'checkbox') return;
        if (e.target.checked) picked.add(e.target.value); else picked.delete(e.target.value);
        count();
      };
      root.querySelector('[data-gym=clear]').onclick = () => {
        picked.clear();
        for (const id of Object.keys(loading)) {
          delete loading[id];
          if (labels[id]) repaint(id);
        }
        root.querySelectorAll('input[type=checkbox]').forEach(i => { i.checked = false; });
        search.oninput();
        count();
      };
      root.querySelector('[data-gym=save]').onclick = () => {
        const value = name.value.trim();
        if (!value || items.some(g => g.id !== draft.id && g.name === value)) {
          root.querySelector('.gym-error').textContent = value ? '已有同名场地，请换一个名称' : '请填写场地名称';
          name.focus();
          return;
        }
        const next = {id:draft.id, name:value, equipment:[...picked]};
        const types = Object.fromEntries(Object.entries(loading).filter(([id])=>picked.has(id)));
        if (Object.keys(types).length) next.loading=types;
        save({ active:next.id, items:gym ? items.map(g => g.id === next.id ? next : g) : items.concat(next) });
      };
      if (gym) root.querySelector('[data-gym=delete]').onclick = () => {
        const actions = root.querySelector('.gym-actions');
        actions.hidden = true;
        actions.insertAdjacentHTML('afterend', '<div class="gym-actions">' + btn('cancelDelete','取消') + btn('confirm','确认删除场地','btn btn-danger') + '</div>');
      };
    }
    function bind() {
      const sheet = root.querySelector('.gym-sheet');
      root.querySelector('.overlay-backdrop').onclick = back;
      sheet.addEventListener('click', e => {
        const button = e.target.closest('[data-gym]');
        if (!button) return;
        const [act, id] = button.dataset.gym.split(':');
        if (act === 'back') back();
        if (act === 'use') { if (active === id) exit(); else save({active:id, items}); }
        if (act === 'new') edit();
        if (act === 'edit') edit(items.find(g => g.id === id));
        if (act === 'confirm') save({items:items.filter(g => g.id !== draft.id),active:active === draft.id ? '' : active});
        if (act === 'cancelDelete') { button.parentElement.remove(); sheet.querySelector('.gym-actions').hidden = false; }
      });
    }
    if (items.length) list(); else edit();
  }

  window.GangjiGyms = { current, names, filter, coverage, selector, mount, requirements, needsType };
})();
