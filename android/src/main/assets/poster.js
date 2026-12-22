'use strict';
LaiyingdeTools.register(T=>{
  const {slot,btn,set,model,show,note,el,stats,esc}=T;
  slot('report',r=>model().photos?.length?btn('poster','制作照片战报',r.session):'');
  set('poster',session=>{
    const photos=model().photos;
    const base='https://appassets.androidplatform.net/photos/';
    show('选择照片',note('仅在本机合成。图中会保留照片原有内容，请检查背景和人物。')+
      '<div style="display:grid;grid-template-columns:repeat(3,1fr);gap:6px">'+photos.map((p,i)=>'<button type="button" data-tool="compose" data-ref="'+i+'"><img style="width:100%" alt="选择照片" src="'+base+encodeURIComponent(p.id)+'-t.jpg"></button>').join('')+'</div>');
    set('compose',async i=>{
      const w=T.journal.record(session),image=new Image();
      image.src=base+encodeURIComponent(photos[i].id)+'.jpg';await image.decode();
      if(!T.panel)return;
      const canvas=document.createElement('canvas');canvas.width=1080;canvas.height=1350;
      const c=canvas.getContext('2d'),scale=Math.max(1080/image.width,1350/image.height);
      c.drawImage(image,(1080-image.width*scale)/2,(1350-image.height*scale)/2,image.width*scale,image.height*scale);
      const g=c.createLinearGradient(0,760,0,1350);g.addColorStop(0,'transparent');g.addColorStop(1,'#000e');c.fillStyle=g;c.fillRect(0,760,1080,590);
      c.font='bold 52px sans-serif';c.fillStyle='#c8ff2e';c.fillText('来硬的  /  训练完成',65,1100);
      c.font='bold 74px sans-serif';c.fillStyle='white';c.fillText(Math.round(T.elapsed(w)/60000)+' 分钟    '+stats.working(w).length+' 组',65,1230);
      const url=canvas.toDataURL('image/png');
      show('战报预览','<img style="width:100%;border-radius:12px" alt="照片战报" src="'+esc(url)+'">'+note('不添加姓名、日期、体重和场地。'),'确认分享',()=>window.Strength.image(url,'share'));
    });
  });
});
