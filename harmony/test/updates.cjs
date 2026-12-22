// End-to-end WebView UI with a simulated Android release source. No real downloads.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const {pathToFileURL}=require('node:url');
const {resolve}=require('node:path');

(async()=>{
  const browser=await chromium.launch({channel:'chrome'});
  try {
    for(const theme of ['light','dark']){
      const p=await browser.newPage({viewport:{width:theme==='light'?390:330,height:760},colorScheme:theme,reducedMotion:'reduce'});
      const errors=[];
      p.on('pageerror',e=>errors.push(e.message));
      p.on('request',r=>{if(/^https?:/.test(r.url()))errors.push(r.url());});
      p.setDefaultTimeout(3000);
      const click=s=>p.locator(s).first().click();
      const button=op=>'[data-tool="updateAction"][data-ref="'+op+'"]';
      const cmd=async op=>{
        await click(button(op));
        if(op!=='later')assert.deepEqual(await p.evaluate(()=>sent.splice(0)),[{action:'appUpdate',op}]);
      };
      const shot=async id=>{
        assert.equal(await p.locator('#update-sheet').evaluate(e=>e.scrollWidth>e.clientWidth+1),false);
        await p.screenshot({path:'build/update-'+theme+'-'+id+'.png'});
      };
      const sample={version:'0.6.1',auto:true,bytes:0,size:405356596,checked:Date.now(),
        notes:'- 新增问题反馈与截图\n- 支持动作与器械纠错\n- 可选择附带诊断摘要'};
      const status=(phase,extra={})=>p.evaluate(s=>strengthUpdateStatus(s),{...sample,phase,...extra});
      await p.clock.install();
      await p.goto(pathToFileURL(resolve('build/LaiYingDe-Phone.html')).href);
      await click('[data-guide=exit]');
      await p.evaluate(()=>{
        window.sent=[];
        Strength.send=raw=>sent.push(JSON.parse(raw));
        window.mockChannel=channel=>{
          LaiyingdeTools.model().app={version:'0.6.0',updateChannel:channel,localOnly:channel==='appgallery'};
          const menu=LaiyingdeTools.html('profileUpdate');
          return menu.includes('update-entry');
        };
      });
      for(const ch of ['store','appgallery','preview']){
        assert.equal(await p.evaluate(c=>mockChannel(c),ch),false);
        await status('available',{prompt:true});
        assert.equal(await p.locator('#update-sheet').count(),0);
      }
      assert.equal(await p.evaluate(()=>mockChannel('open')),true);
      await p.evaluate(()=>{window.previous=LaiyingdeTools.model().workout;LaiyingdeTools.model().workout={session:'training'};});
      await status('available',{prompt:true});
      assert.equal(await p.locator('#update-sheet').count(),0);
      await p.evaluate(()=>{ LaiyingdeTools.model().workout=previous; });
      await status('available',{prompt:true});
      await shot('available');
      await p.evaluate(()=>LaiyingdeTools.html('frame',{workout:{session:'training'}},LaiyingdeTools.model()));
      assert.equal(await p.locator('#update-sheet').count(),0);
      await status('available',{prompt:true});
      await cmd('later');
      await click('[data-tab=profile]');
      assert.equal(await p.locator('[data-act=openAbout] .menu-detail').innerText(),'v0.6.0');
      assert.equal(await p.locator('.profile-root .update-entry .menu-detail').innerText(),'有新版本');
      assert.equal(await p.locator('.profile-root .update-entry .menu-title').innerText(),'检查更新');
      await click('[data-tool=updates]');
      const delta={delta:true,fullSize:405372848,patchSize:1004202,size:1004202};
      await status('available',delta);
      await shot('delta');
      assert.match(await p.locator('.update-choice').innerText(),/节省流量/);
      await cmd('useFull');
      await status('available',{...delta,delta:false,size:delta.fullSize});
      assert.match(await p.locator('.update-size').innerText(),/387 MiB/);
      await cmd('useDelta');
      await status('patchInvalid',delta);
      assert.equal(await p.locator(button('install')).count(),0);
      assert.equal(await p.locator(button('download')).count(),0);
      await cmd('useFull');
      await status('available');
      await cmd('skip');
      await status('available',{skipped:true});
      assert.equal(await p.locator('.update-entry .menu-detail').innerText(),'');
      await click('[data-tool=updates]');
      await cmd('disable');
      await status('current',{auto:false,version:null,size:0});
      await cmd('check');
      await status('offline',{version:null,size:0});
      await cmd('page');
      await status('available',{notes:'<img src=x onerror="alert(1)">'});
      assert.equal(await p.locator('#update-sheet img').count(),0);
      await cmd('download');
      await status('confirmMetered');
      await cmd('metered');
      await status('downloading',{bytes:228123456});
      await p.clock.fastForward(1000);
      await status('downloading',{bytes:234123456});
      assert.equal(await p.locator('progress').getAttribute('value'),'57');
      await shot('progress');
      await cmd('later');
      await status('ready');
      assert.deepEqual(await p.evaluate(()=>sent),[]);
      await click('[data-tool=updates]');
      await status('waiting');
      await cmd('cancel');
      await status('invalid');
      assert.equal(await p.locator(button('install')).count(),0);
      await cmd('alternate');
      await status('confirmAlternate');
      await cmd('alternateMetered');
      await status('verifying');
      await status('permission');
      await cmd('permission');
      await status('ready');
      await cmd('install');
      await status('available');
      await cmd('download');
      await status('verifying');
      await status('ready');
      assert.deepEqual(await p.evaluate(()=>sent.splice(0)),[{action:'appUpdate',op:'install'}]);
      await status('ready');
      assert.deepEqual(await p.evaluate(()=>sent),[]);
      await p.evaluate(()=>LaiyingdeLang.set('en'));
      await status('available');
      await shot('english');
      assert.deepEqual(errors,[]);
      await p.close();
      console.log('Update flow passed:',theme);
    }
  } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
