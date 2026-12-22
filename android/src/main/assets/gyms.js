'use strict';

(function () {
  const {stations, owner, searchKey, searchText, styles, types, names, filter, coverage, requirements, needsType, lacking} = window.LaiyingdeGymIndex;
  const {groups} = window.LaiyingdeEquipment;
  const defaults = { active:'', items:[] };
  const inventory = personal => personal?.gyms || defaults;
  const current = personal => inventory(personal).items.find(g => g.id === inventory(personal).active);
  const art = window.LaiyingdeGearArt, photos = window.LaiyingdeGearPhotos;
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
      let onlyPhotos=false;
      const selected = s=>s.codes.filter(code=>picked.has(code));
      const source = s=>s.codes.find(code=>photos.source(code));
      const main = s=>onlyPhotos&&source(s) || selected(s)[0] || s.id;
      const tile = s=>{
        const {id,title,combined}=s, chosen=selected(s), code=main(s);
        const kinds=types(id), variant=kinds.length>1;
        const mixed=chosen.length>1 && loading[chosen[0]]!==loading[chosen[1]];
        const old=kinds.length===1 && chosen.length && loading[id] && loading[id]!=='both' && loading[id]!==kinds[0];
        let action;
        if(combined) action=chosen.length===1?'仅'+s.functions[chosen[0]]:mixed?'分别登记':styles[loading[code]]||'功能与配重';
        else if(variant) action=styles[loading[id]]||'配重对照';
        else if(old) action='旧款 · 待核对';
        else if(kinds.length) action=styles[kinds[0]]+'详情';
        else action=onlyPhotos?'看实拍':source(s)?'实拍对照':'查看细节';
        const image=onlyPhotos&&source(s)?photos.image(source(s)):art.photo(code,loading[code],'thumb');
        const badge=combined?'<em class="gear-badge">'+(onlyPhotos&&source(s)?s.functions[source(s)]+'实拍':'两用')+'</em>':'';
        const name=combined?title.split('／').map(esc).join('<br>'):esc(title);
        return '<div class="gear-tile"><label><input type="checkbox" value="'+id+'" aria-label="'+esc(title+(combined?' 两用机':''))+'"'+
          (chosen.length?' checked':'')+'><span>'+image+badge+'<b>'+name+'</b></span></label>'+
          btn('picture:'+id,action,'gear-zoom'+(variant?' compare':'')+(old?' pending':''))+'</div>';
      };
      const sections=Object.keys(groups).map(title=>
        '<section class="gear-section"><h4>'+title+'</h4><div class="gear-grid">'+
        stations.filter(s=>s.group===title).map(tile).join('')+'</div></section>').join('');
      header(gym ? '编辑健身房' : '添加健身房',
        '<label class="gym-name">场地名称<input maxlength="24" id="gym-name" placeholder="例如 公司楼下、家里" value="' + esc(draft.name) + '"></label>' +
        '<div class="gear-search"><input type="search" id="gear-find" class="search-input" placeholder="查找器材，如史密斯、腿举" aria-label="查找器材">' +
        '<button type="button" id="gear-real-only" aria-pressed="false">只看实拍</button></div>' +
        '<div class="gym-count"><div aria-live="polite"><b></b><small></small></div>' + btn('clear','清空','btn btn-sm btn-ghost') + '</div>' +
        '<div class="sheet-body"><div class="profile-note">点图勾选器材。两用机默认登记两项功能，点图下方可改成单项、选配重或查看对应动作。</div>' +
        sections + '<div class="profile-note" id="gear-rules">组合动作需选齐一组器材，每个动作只计一次。可调凳兼作平凳，杠铃套装含杠铃片。</div>' +
        '<div class="profile-note hidden" id="gear-empty">未找到匹配器材，请换个关键词。</div></div>' +
        '<div role="status" class="gym-error"></div><div class="gym-actions">' +
        (gym ? btn('delete','删除','btn btn-danger') : '') + btn('save','保存并使用','btn btn-primary') + '</div>', '');
      const name = root.querySelector('#gym-name'), search = root.querySelector('#gear-find');
      const sheet = root.querySelector('.gym-sheet');
      function count() {
        const {matched,base,additional,total}=coverage({equipment:[...picked],loading});
        const n=stations.filter(s=>selected(s).length).length;
        sheet.querySelector('.gym-count b').textContent='已选 '+n+' 种 · 可做 '+matched+' / '+total+' 个动作';
        sheet.querySelector('.gym-count small').textContent='无需专用器材 '+base+' 个 · '+(n?'器材新增 '+additional+' 个':'勾选器材可增加动作');
      }
      function repaint(s) {
        sheet.querySelector('.gear-grid input[value="'+s.id+'"]').closest('.gear-tile').outerHTML=tile(s);
      }
      const realOnly=sheet.querySelector('#gear-real-only');
      realOnly.onclick=()=>{
        onlyPhotos=!onlyPhotos;
        realOnly.setAttribute('aria-pressed',String(onlyPhotos));
        for(const s of stations)if(source(s))repaint(s);
        search.oninput();
      };
      function searchedFunction(s) {
        const terms=search.value.trim().toLowerCase().split(/\s+/).filter(Boolean);
        const matches=s.codes.filter(code=>terms.some(q=>searchKey(code).includes(q)));
        return matches.length===1?matches[0]:null;
      }
      function preview(s) {
        if (onlyPhotos) return source(s)||main(s);
        return searchedFunction(s)||main(s);
      }
      search.oninput=()=>{
        const terms=search.value.trim().toLowerCase().split(/\s+/);
        for(const section of sheet.querySelectorAll('.gear-section')){
          for(const input of section.querySelectorAll('input')){
            const s=owner.get(input.value), el=input.closest('.gear-tile');
            const required=s.combined&&onlyPhotos?searchedFunction(s):null;
            const noPhoto=onlyPhotos&&(!source(s)||(required&&source(s)!==required));
            const text=searchText(s),hidden=noPhoto||!terms.every(q=>text.includes(q));
            el.classList.toggle('hidden',hidden);
            if(!hidden&&s.combined&&!onlyPhotos){
              const code=preview(s);
              el.querySelector('.gear-photo').outerHTML=art.photo(code,loading[code],'thumb');
            }
          }
          section.classList.toggle('hidden',!section.querySelector('.gear-tile:not(.hidden)'));
        }
        const results=!!sheet.querySelector('.gear-section:not(.hidden)');
        sheet.querySelector('#gear-empty').classList.toggle('hidden',results);
        sheet.querySelector('#gear-rules').classList.toggle('hidden',!results);
      };
      function setSelection(s,codes,type) {
        for(const code of s.codes){
          picked.delete(code);
          delete loading[code];
        }
        for(const code of codes){
          picked.add(code);
          if(type)loading[code]=type;
        }
        repaint(s);
        if(s.combined&&search.value)search.oninput();
        count();
      }
      function inspect(s) {
        closePicture=window.LaiyingdeGearViewer.open({
          sheet,station:s,initial:preview(s),esc,realOnly:onlyPhotos,
          selected:selected(s),loading:{...loading},
          choose(codes,type){setSelection(s,codes,type);},
          dismiss(){
            closePicture=null;
            sheet.querySelector('[data-gym="picture:'+s.id+'"]').focus({preventScroll:true});
          }
        });
      }
      count();
      sheet.addEventListener('click',e=>{
        const id=e.target.closest('.gear-zoom')?.dataset.gym.split(':')[1];
        if(id)inspect(owner.get(id));
      });
      sheet.onchange=e=>{
        const input=e.target;
        if(input.type!=='checkbox')return;
        const s=owner.get(input.value), kinds=types(s.id), focused=document.activeElement===input;
        setSelection(s,input.checked?s.codes:[],kinds.length===1?kinds[0]:undefined);
        if(focused)sheet.querySelector('input[value="'+s.id+'"]').focus({preventScroll:true});
      };
      sheet.querySelector('[data-gym=clear]').onclick=()=>{
        const dirty=stations.filter(s=>selected(s).length);
        picked.clear();
        for(const id of Object.keys(loading))delete loading[id];
        for(const s of dirty)repaint(s);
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

  window.LaiyingdeGyms = { current, names, filter, coverage, selector, mount, requirements, needsType, lacking };
})();
