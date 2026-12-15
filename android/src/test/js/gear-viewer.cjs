// Exercise Android's own file URLs and CSS without requiring a device or network.
const { chromium }=require('playwright');
const assert=require('node:assert/strict');
const { pathToFileURL }=require('node:url');
const { resolve }=require('node:path');

(async()=>{
  const browser=await chromium.launch({channel:'chrome',headless:true});
  try{
    const p=await browser.newPage({viewport:{width:320,height:618},hasTouch:true,reducedMotion:'reduce'});
    const errors=[];
    p.on('pageerror',e=>errors.push(e.message));
    p.on('requestfailed',r=>errors.push(r.url()));
    p.on('request',r=>{if(/^https?:/.test(r.url()))errors.push(r.url());});
    await p.addInitScript(()=>{window.Strength={send(){},ready(){}};});
    await p.goto(pathToFileURL(resolve(__dirname,'../../main/assets/phone.html')).href);
    const counts=await p.evaluate(async()=>{
      const root=document.getElementById('overlay');
      const $=s=>root.querySelector(s);
      const check=(ok,context)=>{if(!ok)throw Error('Equipment UI: '+context);};
      let saved;
      function mount(){
        root.replaceChildren();
        root.classList.remove('hidden');
        GangjiGyms.mount(root,saved?{gyms:saved}:{},String,()=>{},next=>{saved=next;});
        if(saved)$('[data-gym^="edit:"]').click();
        else $('#gym-name').value='图库验证';
      }
      mount();
      const inputs=[...root.querySelectorAll('.gear-grid input')],ids=inputs.map(i=>i.value);
      const art=GangjiGearArt,photos=GangjiGearPhotos;
      const tally={codes:ids.length,models:0,real:0,registered:0};
      const open=id=>$('[data-gym="picture:'+id+'"]').click();
      const back=()=>$('.gym-sheet').back();
      async function checkUrl(selector,path,size){
        const node=$(selector);
        const url=getComputedStyle(node).backgroundImage.slice(5,-2);
        check(url.endsWith('/'+path+'.webp'),path);
        const im=new Image();
        im.src=url;
        await im.decode();
        check(size?im.width===size&&im.height===size:Math.max(im.width,im.height)>=720,path);
      }
      for(const id of ids){
        const count=$('.gym-count').innerText;
        const tile=$('[data-gym="picture:'+id+'"]').closest('.gear-tile');
        const primary=tile.querySelector('.gear-photo').dataset.image;
        await checkUrl('.gear-grid [data-image="'+primary+'"]','gear-models/'+primary+'-thumb',216);
        open(id);
        const dlg=$('.gear-inspect');
        check(dlg.clientWidth>=dlg.scrollWidth && $('.gear-stage').clientHeight>=150,id+' layout');
        check($('.gear-cue').textContent.trim(),id+' guide');
        for(const type of art.paired(id)?['plate','pin']:['']){
          if(type)$('[data-preview="'+type+'"]').click();
          const key=type?id+'-'+type:id;
          for(const suffix of ['','-side']){
            await checkUrl('.gear-stage .gear-photo','gear-models/'+key+suffix,640);
            $('[data-angle]').click();
            tally.models++;
          }
        }
        if(photos.source(id)){
          $('[data-preview=real]').click();
          check(! $('[data-angle]').offsetWidth,id+' photo controls');
          await checkUrl('.gear-stage .gear-photo','gear-photos/'+id);
          check($('.gear-credit').textContent.includes(photos.source(id).url),id+' credit');
          tally.real++;
        }
        $('[data-enlarge]').click();
        $('[data-zoom]').click();
        check($('.gear-stage').scrollWidth>$('.gear-stage').clientWidth*1.95,id+' zoom');
        back();
        check(!$('.gear-full')&&$('.gear-inspect')&&$('[data-enlarge]')===document.activeElement,id+' nested back');
        back();
        check(!$('.gear-inspect')&&$('.gym-count').innerText===count,id+' preview changed registration');
      }
      open('press');
      const stage=$('.gear-stage'), hero=$('[data-enlarge]');
      const swipe=(dx,dy)=>{
        const move=(name,x,y)=>{
          const point=new Touch({identifier:1,target:hero,clientX:x,clientY:y});
          hero.dispatchEvent(new TouchEvent(name,{bubbles:true,cancelable:true,
            touches:name==='touchend'?[]:[point],changedTouches:[point]}));
        };
        move('touchstart',180,180);
        move('touchend',180+dx,180+dy);
      };
      const angle=()=>stage.querySelector('.gear-photo').dataset.view;
      swipe(-82,2);
      check(angle()==='side'&&!$('.gear-full'),'horizontal swipe only changes the angle');
      swipe(1,-106);
      check(angle()==='side','vertical scrolling must keep the angle');
      hero.click();
      $('[data-zoom]').click();
      swipe(110,3);
      check(angle()==='side'&&hero.classList.contains('is-zoomed'),'pan must keep the angle');
      back();
      back();
      for(const option of ['plate','pin','both','']){
        for(const id of art.variants){
          open(id);
          $('[data-type="'+option+'"]').click();
          tally.registered++;
        }
        $('[data-gym=save]').click();
        const gym=saved.items[0];
        check(gym.equipment.length===art.variants.size,'inventory after '+option);
        for(const id of art.variants)check((gym.loading?.[id]||'')===option,id+' '+option);
        mount();
      }
      $('#gear-real-only').click();
      check(root.querySelectorAll('.gear-tile:not(.hidden)').length===34,'photo filter');
      $('#gear-real-only').click();
      check(!root.querySelector('.gear-grid [data-real]'),'restore models');
      return tally;
    });
    assert.deepEqual(counts,{codes:95,models:252,real:34,registered:124});
    assert.deepEqual(errors,[]);
    console.log('Android offline equipment gallery passed',counts);
  }finally{await browser.close();}
})();
