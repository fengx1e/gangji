'use strict';
// Keep the original interactive node in place, including in scrolling sheets and animated tool panels.
function guideControl(root,step,advance){
  let target,description,animation,timeout,closing=false;
  const scope=new AbortController(),capture={capture:true,signal:scope.signal};
  const beam=root.querySelector('.guide-ring'),card=root.querySelector('.guide-card');
  const block=e=>{e.stopImmediatePropagation();if(e.cancelable)e.preventDefault();};
  function layout(){
    if(!target?.isConnected)return;
    const a=root.getBoundingClientRect(),r=target.getBoundingClientRect();
    const left=Math.max(4,r.left-a.left-5),top=Math.max(4,r.top-a.top-5);
    const right=Math.min(a.width-4,r.right-a.left+5),bottom=Math.min(a.height-4,r.bottom-a.top+5);
    const radius=Math.min(22,Math.max(10,(parseFloat(getComputedStyle(target).borderRadius)||7)+5));
    Object.assign(beam.style,{left:left+'px',top:top+'px',width:right-left+'px',height:bottom-top+'px',borderRadius:radius+'px'});
    const w=card.offsetWidth,h=card.offsetHeight,below=a.height-bottom>=h+28&&(top<h+28||top<a.height-bottom);
    const x=(a.width-w)/2,y=below?bottom+18:top-18-h;
    card.classList.toggle('below',below);
    card.style.left=x+'px';
    card.style.top=Math.max(6,Math.min(a.height-h-6,y))+'px';
    card.style.setProperty('--tip',Math.max(22,Math.min(w-22,(left+right)/2-x))+'px');
  }
  function next(){
    if(closing)return;
    closing=true;
    // Normal app listeners and any queued view updates must run before resolving the next control.
    timeout=setTimeout(advance,45);
  }
  function guard(e){
    if(root.contains(e.target))return;
    // A paired muscle path has an empty seam down the middle. The full highlighted area is tappable.
    if(!closing&&target?.matches('.rm-region')&&!target.contains(e.target)&&e.type==='click'){
      const r=beam.getBoundingClientRect();
      if(e.clientX>=r.left&&e.clientX<=r.right&&e.clientY>=r.top&&e.clientY<=r.bottom){
        block(e);target.dispatchEvent(new MouseEvent('click',{bubbles:true,cancelable:true}));return;
      }
    }
    if(e.key==='Escape'){block(e);return root.querySelector('[data-guide=list]').click();}
    if(e.type==='keydown'&&e.key==='Tab'){
      if(!target?.contains(e.target))return;
      block(e);root.querySelector('[data-guide=list]').focus();return;
    }
    if(closing||!target?.contains(e.target)||step.read)return block(e);
    if(step.change){
      if(e.type==='change'&&+target.value>0)next();
    }else if(e.type==='click')next();
    else if(e.type==='keydown'&&['Enter',' '].includes(e.key)&&target.matches('.rm-region,[data-act=historyDetail]')){
      block(e);target.dispatchEvent(new MouseEvent('click',{bubbles:true,cancelable:true}));
    }
  }
  for(const type of ['pointerdown','click','keydown','change','submit'])window.addEventListener(type,guard,capture);
  for(const type of ['wheel','touchmove'])window.addEventListener(type,e=>{
    if(!root.contains(e.target)&&!e.target.closest('#review-text'))block(e);
  },{...capture,passive:false});
  window.addEventListener('resize',layout,capture);
  window.addEventListener('scroll',layout,capture);
  const started=performance.now();
  function locate(){
    const found=[...document.querySelectorAll(step.selector)].find(x=>x.getClientRects().length&&!x.closest('[inert]'));
    if(!found){
      if(performance.now()-started<1200){animation=requestAnimationFrame(locate);return;}
      root.classList.add('missing');
      card.querySelector('p').textContent='当前页面已变化，请从目录重新进入这一节。';
      return;
    }
    if(found!==target){
      target=found;
      target.setAttribute('data-guided','');
      description=target.getAttribute('aria-describedby');
      target.setAttribute('aria-describedby','guide-hint');
      if(!step.read)target.focus?.({preventScroll:true});
      target.scrollIntoView({block:'nearest',inline:'nearest',behavior:'instant'});
    }
    layout();
    if(performance.now()-started<550)animation=requestAnimationFrame(locate);
  }
  locate();
  return ()=>{
    scope.abort();cancelAnimationFrame(animation);clearTimeout(timeout);
    target?.removeAttribute('data-guided');
    if(description)target?.setAttribute('aria-describedby',description);else target?.removeAttribute('aria-describedby');
  };
}
