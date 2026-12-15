'use strict';

// Filenames are checked against the Blender manifest in gym-review.test.mjs.
window.GangjiGearArt=(()=>{
  const variants=new Set((
    'pulldown row tbar press upperpress lowerpress fly reverse shoulder lateral curl extension dips pullover shrug '+
    'seatedpress quad seatedcurl lyingcurl kneelcurl hip adduct abduct kickback calf seatcalf donkey hinge crunch twist back'
  ).split(' '));
  const plateFirst=new Set('row tbar upperpress lowerpress pullover shrug kneelcurl hip kickback seatcalf hinge'.split(' '));
  function example(id,type){
    if(!variants.has(id))return '';
    if(type==='pin'||type==='plate')return type;
    return plateFirst.has(id)?'plate':'pin';
  }
  function photo(id,type,view='main'){
    const style=example(id,type),key=style?id+'-'+style:id;
    const suffix=view==='side'?'-side':view==='thumb'?'-thumb':'';
    return '<i class="gear-photo model-'+key+suffix+'" data-image="'+key+'" data-view="'+view+'" aria-hidden="true"></i>';
  }
  const detail=type=>'<div class="gear-closeup">'+photo('detail-'+type,'','thumb')+'</div>';
  return {photo,variants,detail,paired:id=>variants.has(id),example};
})();
