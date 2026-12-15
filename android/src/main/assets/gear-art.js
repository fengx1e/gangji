'use strict';
// Each slot is reviewed separately. A dash retires a misleading image without reassigning neighbouring cells.
window.GangjiGearArt=(()=>{
  const sheets=[
    'db bb plate ez kb trap - landmine bench incline decline rack smith preacher pull dip',
    'captain roman box cable lowrow assisted legpress hack - pendulum sissy - band wheel ball med',
    'trx rings roller massage stick slide wrist weight nordic towel bag rope battle climb sled sand',
    'tire hammer ladder wallbars hurdle treadmill bike bicycle air rower elliptical climber stairs - ski pool',
    '- - - - - - press-plate press-pin - - - - - fly-pin - -',
    '- - lateral-plate lateral-pin curl-plate - - - dips-plate - - - - - - seatedpress-pin',
    '- quad-pin - - lyingcurl-plate - - - - - - - - - - -',
    '- calf-pin seatcalf-plate - - - hinge-plate - - - - - - - detail-plate detail-pin',
    '- pulldown-pin row-pin lowerpress-plate upperpress-plate - extension-pin - curl-pin',
    'adduct-pin abduct-pin - hip-plate kneelcurl-plate donkey-pin belt twist-pin ghd',
    'tbar-plate kickback-plate shoulder-pin reverse-pin hip-pin pullover-plate safety back-pin arc',
    'shoulder-plate pulldown-plate row-plate seatedcurl-pin quad-plate lyingcurl-pin crunch-pin dips-pin shrug-plate',
  ];
  const positions=new Map(),variants=new Set();
  sheets.forEach((sheet,i)=>{
    const slots=sheet.split(' '),side=Math.sqrt(slots.length);
    slots.forEach((key,j)=>{
      if(key==='-')return;
      positions.set(key,[i,j,side]);
      const [id,style]=key.split('-');
      if(style&&id!=='detail')variants.add(id);
    });
  });
  const paired=id=>positions.has(id+'-plate')&&positions.has(id+'-pin');
  function example(id,type){
    if(!variants.has(id))return '';
    if(!paired(id))return positions.has(id+'-pin')?'pin':'plate';
    if(type==='pin'||type==='plate')return type;
    return id==='row'||id==='hip'?'plate':'pin';
  }
  function photo(id,type){
    const style=example(id,type),key=style?id+'-'+style:id;
    const [sheet,slot,side]=positions.get(key);
    const x=slot%side*100/(side-1),y=Math.floor(slot/side)*100/(side-1);
    return '<i class="gear-photo gear-'+sheet+'" data-image="'+key+'" aria-hidden="true" style="background-size:'+
      side*100+'% '+side*100+'%;background-position:'+x+'% '+y+'%"></i>';
  }
  const detail=type=>'<div class="gear-closeup">'+photo('detail-'+type)+'</div>';
  return {photo,variants,detail,paired,example};
})();
