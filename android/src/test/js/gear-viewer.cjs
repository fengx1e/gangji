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
        LaiyingdeGyms.mount(root,saved?{gyms:saved}:{},String,()=>{},next=>{saved=next;});
        if(saved)$('[data-gym^="edit:"]').click();
        else $('#gym-name').value='图库验证';
      }
      mount();
      const inputs=[...root.querySelectorAll('.gear-grid input')],ids=inputs.map(i=>i.value);
      const art=LaiyingdeGearArt,photos=LaiyingdeGearPhotos,ix=LaiyingdeGymIndex;
      check(ids.join()===ix.stations.map(s=>s.id).join(),'one tile per station');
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
        const station=ix.owner.get(id);
        check(!!tile.querySelector('.gear-badge')===station.combined,'badge for '+id);
        for(const code of station.codes){
          if(station.combined){
            $('[data-function="'+code+'"]').click();
            await Promise.resolve();
            const track=$('.gear-preview');
            const a=track.querySelector('button.on').getBoundingClientRect();
            const b=track.querySelector('.glass-lens').getBoundingClientRect();
            check(Math.abs(a.left-b.left)<1&&Math.abs(a.width-b.width)<1,code+' photo tab resize');
          }
          const kinds=ix.types(code);
          for(const type of kinds.length?kinds:['']){
            if(kinds.length>1)$('[data-preview="'+type+'"]').click();
            const key=type?code+'-'+type:code;
            for(const suffix of ['','-side']){
              await checkUrl('.gear-stage .gear-photo','gear-models/'+key+suffix,640);
              $('[data-angle]').click();
              tally.models++;
            }
            const info=$('.gear-movements');
            info.open=true;
            info.ontoggle();
            const names=[...info.querySelectorAll('b')].map(b=>b.textContent);
            check(names.length&&names.join()===ix.actions(code,type).map(x=>x.n).join(),key+' movements');
            info.open=false;
          }
          if(photos.source(code)){
            $('[data-preview=real]').click();
            check(!$('[data-angle]').offsetWidth,code+' photo controls');
            await checkUrl('.gear-stage .gear-photo','gear-photos/'+code);
            check($('.gear-credit').textContent.includes(photos.source(code).url),code+' credit');
            tally.real++;
          }else if(station.combined)check($('[data-preview=real]').hidden,code+' different photo');
        }
        if(station.combined){
          $('[data-preview=pin]').click();
          for(const direction of station.codes.concat(station.codes[0])){
            $('[data-function="'+direction+'"]').click();
            await Promise.resolve();
            const active=$('.gear-preview button.on').getBoundingClientRect();
            const lens=$('.gear-preview .glass-lens').getBoundingClientRect();
            check(Math.abs(active.left-lens.left)<1&&Math.abs(active.width-lens.width)<1,direction+' active style after change');
          }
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
        for(const id of ids.filter(id=>art.paired(id))){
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
      $('[data-gym=clear]').click();
      for(const station of ix.stations.filter(s=>s.combined)){
        const [a,b]=station.codes;
        $('.gear-grid input[value="'+a+'"]').click();
        check($('.gym-count b').textContent.includes('已选 1 种'),a+' counted once');
        open(a);
        $('[data-function="'+b+'"]').click();
        $('[data-preview=pin]').click();
        check($('[data-scope=both]').getAttribute('aria-pressed')==='true','passive preview');
        $('[data-scope="'+b+'"]').click();
        $('[data-type=pin]').click();
        $('[data-gym=save]').click();
        const gym=saved.items[0];
        check(gym.equipment.join()===b&&gym.loading[b]==='pin',b+' only');
        mount();
        open(a);
        check($('[data-function="'+b+'"]').getAttribute('aria-pressed')==='true',b+' reopens in saved mode');
        back();
        $('[data-gym=clear]').click();
      }
      saved.items[0].equipment=['fly','reverse','shrug','extension'];
      saved.items[0].loading={fly:'plate',reverse:'pin',shrug:'pin',extension:'pin'};
      const original=JSON.stringify(saved.items[0]);
      mount();
      open('fly');
      check($('.gear-legacy')&&!$('[data-type][aria-pressed=true]'),'preserved mixed record');
      back();
      open('shrug');
      check($('.gear-legacy')&&$('[data-correct]'),'retired machine notice');
      back();
      $('[data-gym=save]').click();
      check(JSON.stringify(saved.items[0])===original,'editing unrelated fields preserved old IDs');
      mount();
      open('shrug');
      $('[data-correct]').click();
      $('[data-gym=save]').click();
      check(saved.items[0].loading.shrug==='plate','explicit correction');
      return tally;
    });
    assert.deepEqual(counts,{codes:94,models:250,real:34,registered:100});
    assert.deepEqual(errors,[]);
    console.log('Android offline equipment gallery passed',counts);
  }finally{await browser.close();}
})();
