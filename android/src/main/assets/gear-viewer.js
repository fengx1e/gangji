'use strict';

// Browsing a model, switching angle and opening a credit do not change the gym draft.
window.GangjiGearViewer = (() => {
  const art=window.GangjiGearArt, photos=window.GangjiGearPhotos, guide=window.GangjiGearGuide;
  const titles={model:'建模图',plate:'挂片款',pin:'插片款',real:'实拍'};
  const expand='<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M4 9V4h5m6 0h5v5M4 15v5h5m6 0h5v-5"/></svg>';
  const rotate='<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 8c2-1 4-1.4 6-1.4 5.5 0 10 2.5 10 5.6s-4.5 5.6-10 5.6S2 15.3 2 12.2M6 4v4l4 1"/></svg>';

  function open({sheet,id,title,styles,selected,loading,realOnly,esc,choose,dismiss}){
    const source=photos.source(id),variant=art.variants.has(id);
    let mode=realOnly&&source?'real':art.example(id,loading)||'model';
    let angle='main',full=false,zoomed=false,previousScroll=0,touch=null;
    const modes=variant?['plate','pin']:['model'];
    if(source)modes.push('real');
    const tabs=modes.length<2?'':'<div class="gear-views ins-seg" role="group" aria-label="预览器材">'+
      modes.map(m=>'<button type="button" class="ins-seg-btn" data-preview="'+m+'">'+titles[m]+'</button>').join('')+'</div>';
    const credit=source?'<details class="gear-credit"><summary>摄影 · '+esc(source.author)+'　'+esc(source.license)+
      '</summary><div>Wikimedia Commons · 已缩放并转换为 WebP，保留原许可。<br>'+esc(source.url)+'<br>'+esc(source.terms)+'</div></details>':'';
    const choice=(type,hint)=>'<button type="button" data-type="'+type+'" aria-pressed="'+(selected&&(loading||'')===type)+'">'+
      (hint?art.detail(type):'')+'<span><b>'+(styles[type]||'不区分')+'</b>'+(hint?'<small>'+hint+'</small>':'')+'</span></button>';
    const controls=variant?
      '<div class="gear-register"><h4>登记这台器械的配重</h4><div class="gear-types">'+
        choice('plate','加减杠铃片')+choice('pin','插销选重量')+choice('both')+choice('')+
        '</div><p class="gear-hint">看配重怎样随动作移动。只存放杠铃片的挂杆不计入挂片式。</p></div>':
      '<button type="button" class="btn btn-primary" data-toggle>'+(selected?'取消勾选':'添加到场地')+'</button>';
    const box=document.createElement('div');
    box.className='gear-inspect'+(variant?' has-loading':'');
    box.setAttribute('role','dialog');
    box.setAttribute('aria-modal','true');
    box.innerHTML='<div class="sheet-head"><h3 class="sheet-title">'+esc(title)+'</h3>'+
      '<button type="button" class="icon-btn" data-dismiss>×</button></div>'+tabs+
      '<div class="gear-stage"><button type="button" class="gear-open-photo" data-enlarge></button></div>'+
        '<div class="gear-tools"><span class="gear-index" aria-live="polite"></span><button type="button" data-zoom>放大 2×</button>'+
        '<button type="button" data-angle>'+rotate+'换个角度</button></div>'+
      '<p class="gear-cue"></p>'+credit+controls;
    const children=[...sheet.children];
    children.forEach(n=>n.inert=true);
    const $=selector=>box.querySelector(selector);
    const hero=$('[data-enlarge]'),close=$('[data-dismiss]'),stage=$('.gear-stage');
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
    function paint(){
      const real=mode==='real';
      box.classList.toggle('showing-photo',real);
      box.classList.toggle('gear-full',full);
      const label=real?'实拍':(variant?titles[mode]+' · ':'')+(angle==='main'?'主视图':'第二视角');
      const caption=title+' · '+label;
      box.setAttribute('aria-label',caption);
      close.setAttribute('aria-label',full?'返回器材详情':'返回器材列表');
      for(const tab of box.querySelectorAll('[data-preview]')){
        const active=tab.dataset.preview===mode;
        tab.classList.toggle('on',active);
        tab.setAttribute('aria-pressed',String(active));
      }
      hero.innerHTML=(real?photos.image(id):art.photo(id,mode,angle))+
        '<span class="gear-expand">'+expand+'</span>';
      zoom(false);
      hero.setAttribute('aria-label',(full?'切换局部放大':'放大')+caption);
      $('[data-zoom]').hidden=!full;
      $('[data-angle]').hidden=real;
      $('.gear-index').textContent=real?'实拍':'建模示意　'+(angle==='main'?'1':'2')+' / 2';
      $('.gear-cue').textContent=(real&&variant?'实拍仅供识别外形，配重以现场为准。':'')+
        (guide[id+'-'+mode]||guide[id]||'');
      if(source)$('.gear-credit').hidden=!real;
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
      if(b.hasAttribute('data-preview')){
        mode=b.dataset.preview;
        paint();
        return;
      }
      if(!full&&(b.hasAttribute('data-type')||b.hasAttribute('data-toggle'))){
        choose(b.dataset.type);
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
