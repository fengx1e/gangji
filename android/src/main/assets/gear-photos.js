'use strict';
// Files in gear-photos/ are local WebP copies. Keep credits in licenses/gear-photos.txt in sync.
window.LaiyingdeGearPhotos=(()=>{
  const licenses={
    'CC0':'https://creativecommons.org/publicdomain/zero/1.0/',
    'CC BY-SA 3.0':'https://creativecommons.org/licenses/by-sa/3.0/',
    'CC BY-SA 4.0':'https://creativecommons.org/licenses/by-sa/4.0/',
    'CC BY 3.0':'https://creativecommons.org/licenses/by/3.0/',
    'Public domain':'https://commons.wikimedia.org/wiki/Template:PD-self',
  };
  const sources={
    db:["Singlespeedfahrer","Kurzhanteln_2_x_15_kg_2v2.jpg","CC0"],
    bb:["Tomáš Pilík","Olympic_barbell.jpg","CC BY-SA 3.0"],
    plate:["Santeri Viinamäki","Weight_plates_in_gym_20180112.jpg","CC BY-SA 4.0"],
    ez:["SAgbley","Curl_Bar_weight.jpg","CC BY-SA 4.0"],
    kb:["Knuckles","Competition_kettlebell_16_kilo.jpg","CC BY-SA 3.0"],
    trap:["Wikideas1","Hex_bar.webp","CC0"],
    safety:["RickyBennison","A_squat_safety_bar.jpg","CC0"],
    bench:["Santeri Viinamäki","Weight_lifting_bench_20180112.jpg","CC BY-SA 4.0"],
    incline:["Wikideas1","Weight_benches.webp","CC0"],
    decline:["Teemeah","Negative_bench.jpg","CC BY-SA 4.0"],
    rack:["Benjamín Núñez González","Life_Fitness,_Barbell,_Spain,_2016.JPG","CC BY-SA 4.0"],
    smith:["Wikideas1","Smith_machine.webp","CC0"],
    roman:["Wikideas1","Back_extension_bench.webp","CC0"],
    cable:["Wikideas1","Weight_machine.webp","CC0"],
    pulldown:["Aliva Sahoo","Back_Pull_down.jpg","CC BY-SA 4.0"],
    assisted:["Teemeah","Dip_and_pull-up_machine.jpg","CC BY-SA 4.0"],
    fly:["Wikideas1","Fly_machine.webp","CC0"],
    curl:["Aliva Sahoo","Bicep_curl_machine.jpg","CC BY-SA 4.0"],
    legpress:["Teemeah","Leg_press_machine.jpg","CC BY-SA 4.0"],
    quad:["Aliva Sahoo","Leg_Extension.jpg","CC BY-SA 4.0"],
    abduct:["Teemeah","Hip_abductor_machine.jpg","CC BY-SA 4.0"],
    seatcalf:["Teemeah","Seated_calf_machine.jpg","CC BY-SA 4.0"],
    sissy:["Teemeah","Sissy_squat_machine.jpg","CC BY-SA 4.0"],
    wheel:["Wikideas1","Ab_roller.webp","CC0"],
    sled:["Wikideas1","Tank_sled.webp","CC0"],
    wallbars:["Wikideas1","Wall_bars.webp","CC0"],
    hurdle:["Wikideas1","Agility_hurdles.webp","CC0"],
    treadmill:["Wikideas1","Treadmills.webp","CC0"],
    bike:["Kirk","Stationary_bicycle.jpg","Public domain"],
    rower:["Benjamín Núñez González","Life_Fitness,_waterrower,_Spain,_2016.JPG","CC BY-SA 4.0"],
    elliptical:["Dwight Burdette","Gold%27s_Gym_Stride_Trainer_300_Elliptical.JPG","CC BY 3.0"],
    stairs:["Wikideas1","Stair_stepper.webp","CC0"],
    row:["Aliva Sahoo","Back_Machine.jpg","CC BY-SA 4.0"],
    lateral:["Aliva Sahoo","Shoulder_Fly_Machine.jpg","CC BY-SA 4.0"],
  };
  function source(id){
    if(!Object.prototype.hasOwnProperty.call(sources,id))return null;
    const [author,file,license]=sources[id];
    return {author,license,terms:licenses[license],url:'https://commons.wikimedia.org/wiki/File:'+file};
  }
  function image(id){
    return '<i class="gear-photo gear-real real-'+id+'" data-real="'+id+'" aria-hidden="true"></i>';
  }
  return {source,image};
})();
