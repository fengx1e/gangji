'use strict';
// Local generated product illustrations with a separate loading detail.
window.GangjiGearArt=(()=>{
  // Four by four studio reference sheets. Keep the two styles next to each other.
  const sheets=[
    'db bb plate ez kb trap safety landmine bench incline decline rack smith preacher pull dip',
    'captain roman box cable lowrow assisted legpress hack belt pendulum sissy ghd band wheel ball med',
    'trx rings roller massage stick slide wrist weight nordic towel bag rope battle climb sled sand',
    'tire hammer ladder wallbars hurdle treadmill bike bicycle air rower elliptical climber stairs arc ski pool',
    'tbar-plate tbar-pin pulldown-plate pulldown-pin row-plate row-pin press-plate press-pin upperpress-plate upperpress-pin lowerpress-plate lowerpress-pin fly-plate fly-pin reverse-plate reverse-pin',
    'shoulder-plate shoulder-pin lateral-plate lateral-pin curl-plate curl-pin extension-plate extension-pin dips-plate dips-pin pullover-plate pullover-pin shrug-plate shrug-pin seatedpress-plate seatedpress-pin',
    'quad-plate quad-pin seatedcurl-plate seatedcurl-pin lyingcurl-plate lyingcurl-pin kneelcurl-plate kneelcurl-pin hip-plate hip-pin adduct-plate adduct-pin abduct-plate abduct-pin kickback-plate kickback-pin',
    'calf-plate calf-pin seatcalf-plate seatcalf-pin donkey-plate donkey-pin hinge-plate hinge-pin crunch-plate crunch-pin twist-plate twist-pin back-plate back-pin detail-plate detail-pin',
  ];
  const positions=new Map(),variants=new Set();
  sheets.forEach((sheet,i)=>sheet.split(' ').forEach((code,j)=>{
    positions.set(code,[i,j]);
    if(code.endsWith('-pin')&&code!=='detail-pin')variants.add(code.slice(0,-4));
  }));
  const standardPlate=new Set('tbar row hip shrug donkey seatcalf hinge kneelcurl'.split(' '));
  function photo(id,type){
    const style=type==='plate'||type==='pin'?type:standardPlate.has(id)?'plate':'pin';
    const key=variants.has(id)?id+'-'+style:id;
    const [sheet,slot]=positions.get(key);
    return '<i class="gear-photo gear-'+sheet+'" data-image="'+key+'" aria-hidden="true" style="background-position:'+
      (slot%4)*100/3+'% '+Math.floor(slot/4)*100/3+'%"></i>';
  }
  const detail=type=>'<div class="gear-closeup">'+photo('detail-'+type)+'</div>';
  return {photo,variants,detail};
})();
