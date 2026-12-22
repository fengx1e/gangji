'use strict';

// Browsing a model, switching angle and opening a credit do not change the gym draft.
window.LaiyingdeGearViewer = (() => {
  const art=window.LaiyingdeGearArt, photos=window.LaiyingdeGearPhotos, guide=window.LaiyingdeGearGuide;
  const titles={model:'建模图',plate:'挂片款',pin:'插片款',real:'实拍'};
  const expand='<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M4 9V4h5m6 0h5v5M4 15v5h5m6 0h5v-5"/></svg>';
  const rotate='<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 8c2-1 4-1.4 6-1.4 5.5 0 10 2.5 10 5.6s-4.5 5.6-10 5.6S2 15.3 2 12.2M6 4v4l4 1"/></svg>';

  const {styles,types,actions,others}=window.LaiyingdeGymIndex;

  function movementList(id,type,esc){
    const matches=actions(id,type==='real'?undefined:type);
    return matches.map(x=>{
      const extra=others(id,x.k).map(path=>path.join(' ＋ ')).join(' 或 ');
      return '<li><b>'+esc(x.n)+'</b>'+(extra?'<small>还需 '+esc(extra)+'</small>':'')+'</li>';
    }).join('');
  }
  function attribution(source,esc){
    return '<summary>摄影 · '+esc(source.author)+'　'+esc(source.license)+'</summary>'+
      '<div>Wikimedia Commons · 已缩放并转换为 WebP，保留原许可。<br>'+esc(source.url)+'<br>'+esc(source.terms)+'</div>';
  }
  function active(container,key,id){
    for(const tab of container.querySelectorAll('[data-'+key+']')){
      const on=tab.dataset[key]===id;
      tab.classList.toggle('on',on);
      tab.setAttribute('aria-pressed',String(on));
    }
  }
  function segmented(field,labels,caption){
    return '<div class="gear-views gear-'+field+' ins-seg" role="group" aria-label="'+caption+'">'+
      Object.entries(labels).map(([key,name])=>'<button type="button" data-'+field+'="'+key+
        '" class="ins-seg-btn">'+name+'</button>').join('')+'</div>';
  }
  function open({sheet,station,initial,selected,loading,realOnly,esc,choose,dismiss}){
    const {title,codes,combined,functions}=station;
    const kinds=types(station.id), variant=kinds.length===2;
    const previous=loading[station.id];
    const legacy=kinds.length===1&&selected.length&&previous&&previous!=='both'&&previous!==kinds[0];
    const mixed=selected.length>1&&loading[selected[0]]!==loading[selected[1]];
    const sourceCode=codes.find(code=>photos.source(code));
    const source=photos.source(sourceCode);
    let id=realOnly&&source?sourceCode:initial;
    let mode=realOnly&&source?'real':art.example(id,loading[id])||'model';
    let angle='main',full=false,zoomed=false,previousScroll=0,touch=null;
    let scope=selected.length===1?selected[0]:'both';
    const previews=Object.fromEntries((variant?kinds:['model']).map(k=>[k,titles[k]]));
    if(source)previews.real='实拍';
    const tabs=Object.keys(previews).length>1?segmented('preview',previews,'预览器材'):'';
    const directions=combined?segmented('function',functions,'切换功能示意'):'';
    const scopes=combined?segmented('scope',Object.assign({both:'两项都选'},
      Object.fromEntries(codes.map(code=>[code,'仅'+functions[code]]))),'登记的功能'):'';
    const choice=(type,hint)=>'<button type="button" data-type="'+type+'">'+(hint?art.detail(type):'')+
      '<span><b>'+(styles[type]||'不区分')+'</b>'+(hint?'<small>'+hint+'</small>':'')+'</span></button>';
    const warn=legacy?'<p class="gear-legacy">原记录为'+styles[previous]+'，总表暂无对应动作。当前示意为'+styles[kinds[0]]+'，关闭后保留原记录。</p>':'';
    const controls=variant?
      '<div class="gear-register">'+(mixed?'<p class="gear-legacy">两项原有配重不同，选择配重才会更新。</p>':'')+
        scopes+'<h4></h4><div class="gear-types">'+choice('plate','加减杠铃片')+choice('pin','插销选重量')+
        choice('both')+choice('')+'</div>'+
        (combined?'':'<p class="gear-hint">看配重怎样随动作移动。只存放杠铃片的挂杆不计入挂片式。</p>')+'</div>':
      warn+(legacy?'<button type="button" class="btn btn-primary" data-correct>改登'+styles[kinds[0]]+'</button>':'')+
      '<button type="button" class="btn '+(legacy?'btn-ghost':'btn-primary')+'" data-toggle>'+
      (selected.length?'取消勾选':kinds.length?'添加'+styles[kinds[0]]+'到场地':'添加到场地')+'</button>';
    const box=document.createElement('div');
    box.className='gear-inspect'+(variant?' has-loading':'')+(combined?' gear-dual':'');
    box.setAttribute('role','dialog');
    box.setAttribute('aria-modal','true');
    box.innerHTML='<div class="sheet-head"><h3 class="sheet-title">'+esc(title)+'</h3>'+
      '<button type="button" class="icon-btn" data-dismiss>×</button></div>'+directions+tabs+
      '<div class="gear-stage"><button type="button" class="gear-open-photo" data-enlarge></button></div>'+
      '<div class="gear-tools"><span class="gear-index" aria-live="polite"></span><button type="button" data-zoom>放大 2×</button>'+
      '<button type="button" data-angle>'+rotate+'换个角度</button></div>'+
      '<p class="gear-cue"></p>'+(source?'<details class="gear-credit">'+attribution(source,esc)+'</details>':'')+
      '<details class="gear-movements"><summary></summary><ul></ul></details>'+controls;
    const children=[...sheet.children];
    children.forEach(n=>n.inert=true);
    const $=selector=>box.querySelector(selector);
    const hero=$('[data-enlarge]'),close=$('[data-dismiss]'),stage=$('.gear-stage');
    const movements=$('.gear-movements');
    function updateList(){
      if(movements.open)movements.querySelector('ul').innerHTML=movementList(id,mode,esc);
    }
    movements.ontoggle=updateList;
    function zoom(next,event){
      const rect=hero.getBoundingClientRect();
      const x=event?.detail?(event.clientX-rect.left)/rect.width:.5;
      const y=event?.detail?(event.clientY-rect.top)/rect.height:.5;
      zoomed=next;
      hero.classList.toggle('is-zoomed',zoomed);
      $('[data-zoom]').textContent=zoomed?'恢复原图':'放大 2×';
      if(zoomed){
        stage.scrollLeft=x*hero.offsetWidth-stage.clientWidth/2;
        stage.scrollTop=y*hero.offsetHeight-stage.clientHeight/2;
      }else stage.scrollLeft=stage.scrollTop=0;
    }
    function registration(){
      if(!variant)return;
      if(combined)active(box,'scope',scope);
      const target=scope==='both'?codes:[scope];
      $('.gear-register h4').textContent=combined?'选配重，登记'+(scope==='both'?'两项功能':functions[scope]):'登记这台器械的配重';
      for(const b of box.querySelectorAll('[data-type]')){
        const saved=target.length===selected.length&&target.every(code=>
          selected.includes(code)&&(loading[code]||'')===b.dataset.type);
        b.setAttribute('aria-pressed',String(saved));
      }
    }
    function paint(){
      const real=mode==='real';
      box.classList.toggle('showing-photo',real);
      box.classList.toggle('gear-full',full);
      const label=real?'实拍':(kinds.length?titles[mode]+' · ':'')+(angle==='main'?'主视图':'第二视角');
      const caption=functions[id]+' · '+label;
      box.setAttribute('aria-label',caption);
      close.setAttribute('aria-label',full?'返回器材详情':'返回器材列表');
      active(box,'preview',real||variant?mode:'model');
      if(combined)active(box,'function',id);
      if(combined&&source)$('[data-preview=real]').hidden=sourceCode!==id;
      hero.innerHTML=(real?photos.image(sourceCode):art.photo(id,mode,angle))+
        '<span class="gear-expand">'+expand+'</span>';
      zoom(false);
      hero.setAttribute('aria-label',(full?'切换局部放大':'放大')+caption);
      $('[data-zoom]').hidden=!full;
      $('[data-angle]').hidden=real;
      $('.gear-index').textContent=real?'实拍':(kinds.length===1?styles[kinds[0]]:'建模示意')+'　'+(angle==='main'?'1':'2')+' / 2';
      const prefix=real&&combined?'实拍仅示意'+functions[sourceCode]+'，请核对现场标牌。':real&&variant?'实拍仅供识别外形，配重以现场为准。':'';
      $('.gear-cue').textContent=prefix+(guide[id+'-'+mode]||guide[id]||'');
      if(source)$('.gear-credit').hidden=!real;
      const n=actions(id,real?undefined:mode).length;
      movements.querySelector('summary').textContent=(combined?functions[id]+' · ':'')+'对应 '+n+' 个动作';
      updateList();
      registration();
    }
    function changeFunction(code){
      id=code;
      if(mode==='real'&&sourceCode!==id)mode=art.example(id,loading[id])||'model';
      paint();
    }
    function flip(){
      if(mode==='real')return;
      angle=angle==='main'?'side':'main';
      paint();
    }
    function enlarge(){
      if(!full)previousScroll=box.scrollTop;
      full=!full;
      paint();
      box.scrollTop=full?0:previousScroll;
      (full?close:hero).focus({preventScroll:true});
    }
    function back(){
      if(full){enlarge();return;}
      box.remove();
      children.forEach(n=>n.inert=false);
      dismiss();
    }
    box.onclick=e=>{
      const b=e.target.closest('button');
      if(!b)return;
      if(b===close)return back();
      if(b===hero)return full?zoom(!zoomed,e):enlarge();
      if(b.hasAttribute('data-zoom'))return zoom(!zoomed);
      if(b.hasAttribute('data-angle'))return flip();
      if(b.hasAttribute('data-function'))return changeFunction(b.dataset.function);
      if(b.hasAttribute('data-preview')){
        mode=b.dataset.preview;
        if(mode==='model')mode=art.example(id)||mode;
        return paint();
      }
      if(full)return;
      if(b.hasAttribute('data-scope')){
        scope=b.dataset.scope;
        if(scope!=='both')return changeFunction(scope);
        return registration();
      }
      if(b.hasAttribute('data-type')){
        choose(scope==='both'?codes:[scope],b.dataset.type);
        back();
      }else if(b.hasAttribute('data-toggle')||b.hasAttribute('data-correct')){
        choose(selected.length&&!b.hasAttribute('data-correct')?[]:codes,kinds[0]);
        back();
      }
    };
    stage.addEventListener('touchstart',e=>{
      touch=!zoomed&&e.touches.length===1?e.touches[0]:null;
    },{passive:true});
    stage.addEventListener('touchcancel',()=>{touch=null;});
    stage.addEventListener('touchend',e=>{
      if(!touch||mode==='real')return;
      const point=e.changedTouches[0];
      const dx=Math.abs(point.clientX-touch.clientX),dy=Math.abs(point.clientY-touch.clientY);
      touch=null;
      if(dx>38&&dx>dy*1.55){
        if(e.cancelable)e.preventDefault();
        flip();
      }
    },{passive:false});
    paint();
    sheet.append(box);
    close.focus({preventScroll:true});
    return back;
  }
  return {open};
})();
