'use strict';

// Filenames are checked against the Blender manifest in gym-review.test.mjs.
window.LaiyingdeGearArt=(()=>{
  const {types,weighted}=window.LaiyingdeGymIndex;
  const variants=new Set([...weighted].filter(id=>types(id).length>1));
  const plateFirst=new Set('row highrow tbar upperpress lowerpress pullover shrug kneelcurl hip kickback seatcalf hinge'.split(' '));
  function example(id,type){
    const options=types(id);
    if(options.includes(type))return type;
    if(options.length<2)return options[0]||'';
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
