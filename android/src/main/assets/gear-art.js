'use strict';
// Original side-view pictograms. The same frame is used for both loading diagrams.
window.GangjiGearArt=(()=>{
  const path=(d,w=4,c='currentColor')=>'<path d="'+d+'" stroke="'+c+'" stroke-width="'+w+'"/>';
  const ink='var(--ink-soft)',pad='var(--muted)',base='var(--surface)',lime='var(--accent)',gold='var(--rest)';
  const round=(x,y,r,fill=base,c=ink,w=3)=>'<circle cx="'+x+'" cy="'+y+'" r="'+r+'" stroke="'+c+'" stroke-width="'+w+'" fill="'+fill+'"/>';
  const bar=d=>path(d,6,ink)+path(d,2,pad);
  const seat=d=>path(d,10,base)+path(d,8,pad)+path(d,2,ink);
  const grip=d=>path(d,6,lime);
  const light=d=>path(d,3,lime);
  const joint=(x,y)=>round(x,y,3.5,base,lime,2);
  const disc=(x,y,r)=>round(x,y,r,base,ink,3)+round(x,y,r*.74,base,pad,2)+round(x,y,r*.27,lime,lime,1);
  const repeat=(n,draw)=>Array.from({length:n},(_,i)=>draw(i)).join('');
  const rect=(x,y,w,h,r=3,fill=base,c=ink)=>'<rect x="'+x+'" y="'+y+'" width="'+w+'" height="'+h+'" rx="'+r+'" fill="'+fill+'" stroke="'+c+'" stroke-width="3"/>';
  const tower=(x,y=12)=>bar('M'+x+' 74V'+y+'h20V74')+path('M'+(x+10)+' '+y+'V68',2,pad)+
    repeat(7,i=>path('M'+(x+4)+' '+(68-i*4.5)+'h12',3,pad))+path('M'+(x+10)+' 50h14',4,gold)+round(x+21,50,3,gold,gold,1);
  const feet=bar('M12 75H106');
  const pivot=bar('M45 73V52h27')+seat('M43 48h23');
  const chair=pivot+seat('M44 43l-5-25');
  const low=feet+bar('M44 74V49M83 74V49');
  const frame=feet+bar('M22 74V11H98V74');
  const arrows=(out)=>light(out?'M53 38H25l8-7m-8 7 8 7M67 38h28l-8-7m8 7-8 7':'M25 38H53l-8-7m8 7-8 7M95 38H67l8-7m-8 7 8 7');
  const core={
    db:bar('M16 43H104')+seat('M32 21v44M88 21v44')+grip('M23 28v30M97 28v30')+path('M46 43h28',7,ink),
    bb:bar('M6 43H114')+seat('M27 14v58M93 14v58')+grip('M18 20v46M102 20v46')+path('M40 43h10m20 0h10',4,lime),
    plate:disc(60,43,33)+grip('M44 36l4-5m24 0 4 5M56 61h8'),
    ez:bar('M8 44h23l13-12 9 12h14l9-12 13 12h23')+seat('M24 23v42M96 23v42')+grip('M37 38l7-6M76 32l7 6'),
    kb:path('M44 37Q25 3 60 9Q95 3 76 37',8)+round(60,52,25,base,ink,5)+grip('M48 72h24')+light('M46 52q0-9 9-11'),
    trap:bar('M6 43h22l17-23h30l17 23-17 23H45L28 43M92 43h22')+grip('M41 35v16M79 35v16'),
    safety:bar('M8 49h17V33h70v16h17')+seat('M43 33h34M43 34l-4 20M77 34l4 20')+grip('M39 54v9M81 54v9'),
    landmine:feet+bar('M24 68L95 15M15 75l9-12 10 12')+disc(80,27,17)+joint(24,68),
    bench:low+seat('M23 44h79')+joint(44,54),
    incline:low+bar('M45 50l22-2M44 68l3-39')+seat('M31 13l31 32M72 45h25')+joint(65,49),
    decline:feet+bar('M32 74V36L90 56V74M32 37L21 20')+seat('M32 32l64 23')+grip('M15 20h14'),
    rack:frame+bar('M45 73V14M75 73V14')+path('M12 37h97',4)+grip('M38 42h9M73 42h9')+path('M45 52h30',5,pad),
    smith:frame+bar('M37 73V13M83 73V13')+path('M11 40h98',4)+disc(35,40,12)+disc(85,40,12)+grip('M50 40h20'),
    preacher:feet+bar('M38 75V51M66 74V25M67 49h25V31')+seat('M26 49h24M54 18l26 21')+grip('M86 30h12'),
    pull:frame+grip('M14 16l17-5M89 11l17 5M48 11h24'),
    dip:feet+bar('M27 74V31h24M72 74V17h24')+grip('M37 31h15M82 17h15'),
    captain:feet+bar('M36 74V14M83 74V14M36 46H84')+seat('M36 26h47M24 43h18M77 43h18')+grip('M24 43V32M95 43V32'),
    roman:feet+bar('M22 72l54-48M53 48l31 26M30 65V49')+seat('M66 37l18-16')+grip('M22 47h17M79 42h17'),
    box:rect(22,33,60,42,3,base)+path('M22 33l16-17h60L82 33M98 16v42L82 75')+grip('M43 48h16'),
    cable:frame+tower(13)+tower(87)+path('M26 15l21 29M96 15L73 44',2)+grip('M41 50l10-9M68 41l10 9'),
    lowrow:feet+tower(11)+bar('M39 69h64M78 68V54M56 66L45 48')+seat('M68 52h25')+path('M21 15v19h41',2)+grip('M62 27v14'),
    assisted:frame+tower(16)+bar('M61 75V52h27M95 35H72')+seat('M55 49h23')+grip('M60 11h15M64 35h15'),
    legpress:feet+bar('M31 75l67-60M66 45l27 30M79 31l-12-16')+seat('M20 40l15 24 18-11')+path('M65 12l22 34',8)+disc(88,36,13),
    hack:feet+bar('M19 74L80 13l20 61M15 57l20 17')+seat('M39 42l28-28M50 14h24')+disc(66,36,15),
    belt:feet+bar('M16 73V54H76M98 74V21H78M64 56L90 70')+path('M34 22q16 19 32 0M50 32v23',4)+disc(87,60,12)+grip('M72 21h14'),
    pendulum:feet+bar('M23 72V14h65L59 62M28 75l21-14')+disc(81,28,14)+seat('M49 49l11-22')+grip('M46 27h20'),
    sissy:feet+bar('M32 74V31M32 56h44l7-15')+seat('M32 20v28')+grip('M74 43h17'),
    ghd:feet+bar('M28 74V25M72 74V42M28 41h45')+seat('M21 24h15M21 38h15')+round(79,35,14,pad)+grip('M87 49h12'),
    band:path('M21 53C-1 6 49 15 67 54S127 47 91 24S37 93 21 53Z',6)+light('M26 52C13 22 40 17 55 47'),
    wheel:disc(60,43,29)+bar('M13 43h94')+grip('M13 43h25M82 43h25'),
    ball:round(60,43,34,base,ink,4)+path('M30 28q30 13 60 0M27 42q33 12 66 0M31 57q29 11 58 0',3,pad)+light('M41 25q5-6 14-7'),
    med:round(60,43,28,base,ink,4)+path('M35 32q32-5 37 35M49 18q-1 30 34 39',5,pad)+light('M50 66q-7-28 20-46'),
    trx:path('M60 10L32 59h20l-20 0M60 10l28 49H68',5)+grip('M32 59l10 12 10-12M68 59l10 12 10-12'),
    rings:bar('M36 9v32M84 9v32')+round(36,55,15,base,lime,5)+round(84,55,15,base,lime,5),
    roller:rect(24,24,72,38,11)+path('M40 26v34M54 26v34M68 26v34',5,pad)+round(89,43,18)+round(89,43,10,base,lime,4),
    massage:round(60,44,20)+repeat(10,i=>round(60+19*Math.cos(i*.628),44+19*Math.sin(i*.628),3,pad,pad,1))+light('M51 41l5-5'),
    stick:bar('M15 63L105 21')+grip('M15 63l12-6M93 27l12-6'),
    slide:rect(17,32,45,25,12)+rect(55,45,45,25,12)+light('M26 44h26M65 57h25'),
    wrist:bar('M20 19H100')+grip('M22 19h25M73 19h25')+path('M60 19V58',3)+disc(60,61,14),
    weight:path('M23 22Q60 4 97 22v21Q60 26 23 43Z',5)+path('M23 43q37 48 74 0',3,pad)+disc(60,62,13),
    nordic:feet+bar('M30 75V41M30 45h30')+seat('M57 70h36M42 38h24')+joint(30,55),
    towel:rect(28,16,52,53,4)+rect(48,26,45,44,4,pad)+light('M49 59h43M49 64h43'),
    bag:rect(47,10,26,15,6)+rect(32,18,56,57,14,pad)+rect(39,43,42,24,7)+light('M46 50h27'),
    rope:path('M27 32C1 92 119 92 93 32',3)+grip('M27 32l11-17M93 32L82 15'),
    battle:path('M12 54Q24 8 36 45T60 45T84 45T108 45M12 66Q24 20 36 57T60 57T84 57T108 57',5)+grip('M101 32l7 13M101 44l7 13'),
    climb:path('M60 9Q44 23 60 37T60 65v11M63 9Q79 23 63 37T63 65v11',6)+grip('M53 70h16'),
    sled:bar('M17 74H98l12-9M24 72L15 20M44 72L35 20M73 72V29')+seat('M54 64h37M54 54h37')+grip('M15 17l3 17M35 17l3 17'),
    sand:rect(19,23,82,43,14,pad)+path('M37 24v40M83 24v40',7)+light('M47 31v-8h26v8'),
    tire:round(60,44,32,pad,ink,6)+round(60,44,16)+repeat(12,i=>'<g transform="rotate('+30*i+' 60 44)">'+path('M56 12l6 7',4,base)+'</g>'),
    hammer:bar('M24 72L80 28')+path('M66 12l28 33',15)+grip('M24 72l12-9'),
    ladder:bar('M16 75L43 12M104 75L77 12')+light('M23 61h74M29 47h62M35 33h50M41 19h38'),
    wallbars:bar('M29 76V10M91 76V10')+repeat(6,i=>path('M30 '+(12+i*12)+'h60',4,i===0?lime:pad)),
    hurdle:bar('M15 74h20V32h56v42H71')+grip('M36 32h54'),
    treadmill:feet+bar('M24 70L96 59V25L83 14M96 37H66')+seat('M23 64l66-10')+grip('M78 14l14 9'),
    bike:feet+bar('M34 70l39-18 13-32M37 30l20 40M44 44h31')+seat('M25 26h20')+disc(79,57,16)+grip('M71 19h23'),
    bicycle:round(29,56,21)+round(91,56,21)+light('M29 56l18-26 15 26H29M62 56l18-29H47M91 56L74 15h14')+seat('M33 25h16'),
    air:feet+bar('M31 73V29M32 46h40L59 11M22 72l43-9')+seat('M23 28h17')+disc(79,50,24)+light('M59 50h40M79 30v40M64 35l30 30M94 35L64 65'),
    rower:feet+bar('M23 72V55h65M90 70L78 21')+seat('M32 50h18')+disc(91,47,16)+light('M49 30L79 44')+grip('M46 26l5 10'),
    elliptical:feet+bar('M25 53l56 8L62 10M42 61l54-20L80 11')+disc(27,52,17)+grip('M62 10l5 17M80 11l8 16M56 58h20'),
    climber:feet+bar('M27 72L40 10M72 72L85 10M72 72L41 36')+grip('M24 56h19M67 44h19M28 28h19M76 15h19'),
    stairs:feet+bar('M26 75V62H42V49H58V36H74V15M74 36l19 39M23 46L64 19')+grip('M66 12h19'),
    arc:feet+bar('M24 73V15l17 47M25 17l60 32M86 74L69 12')+disc(87,54,17)+light('M35 59q25 14 50-10')+grip('M38 61h18'),
    ski:feet+bar('M41 74V10H79V74')+path('M41 10L21 51M79 10l20 41',2)+disc(60,58,14)+grip('M17 48l9 7M94 55l9-7'),
    pool:bar('M41 52V20q0-14 13-7M74 52V20q0-14 13-7M41 25H74M41 39H74')+light('M12 57q12 11 24 0t24 0t24 0t24 0M12 70q12 11 24 0t24 0t24 0t24 0')
  };
  const chest=(h,angle)=>pivot+seat('M44 43L'+angle+' 18')+bar('M36 14L86 '+h)+grip('M86 '+(h-4)+'v12')+joint(36,14);
  const arms=(d,h)=>chair+bar(d)+grip(h);
  const lever=(d,h)=>chair+bar(d)+seat(h)+joint(70,50);
  const front=bar('M67 74V16')+seat('M51 49h32M67 42V22');
  const machines={
    tbar:bar('M32 35l64 36M63 74L58 40M43 75l-7-26')+seat('M49 43l18-16')+grip('M34 24h18'),
    pulldown:pivot+bar('M40 74V12H80')+path('M80 12V24',2)+grip('M55 28l12-4h25l12 4')+seat('M56 38h12'),
    row:pivot+bar('M64 74V29M83 74L70 36')+seat('M63 23V37')+grip('M76 33v13'),
    press:chest(34,39),upperpress:chest(14,31),lowerpress:chest(54,45),
    fly:front+bar('M38 26V12H96V26')+seat('M39 24v21M95 24v21')+light('M49 34h10l-4-4m30 4H75l4-4'),
    reverse:front+bar('M67 14L39 26M67 14L95 26')+grip('M39 27v12M95 27v12')+light('M60 31H47l4-4m23 4h13l-4-4'),
    shoulder:arms('M42 30L79 11H99','M75 12h20')+joint(42,30),
    lateral:front+bar('M67 23L42 47M67 23L92 47')+grip('M36 42l11 10M86 52l11-10'),
    curl:arms('M63 74L72 43l18-16','M84 25h13')+seat('M59 28l16 12')+joint(72,43),
    extension:arms('M64 74L75 37l21 18','M90 57h12')+seat('M57 34h17')+joint(75,37),
    dips:arms('M40 25L76 39H91','M73 39h18')+joint(40,25),
    pullover:arms('M44 33l15-22 30 10','M83 21v11')+joint(44,33),
    shrug:bar('M44 73V39L98 52M87 49V35')+grip('M76 34h21')+joint(44,39),
    seatedpress:chair+bar('M38 65H102V35')+seat('M98 23l5 26')+joint(85,65),
    quad:lever('M69 49L88 65','M82 64h14'),
    seatedcurl:lever('M69 49L97 44','M90 43h12M59 38h12'),
    lyingcurl:low+seat('M32 39l36-10 22 7')+bar('M84 53L99 24')+seat('M91 23h13'),
    kneelcurl:bar('M44 74V23M66 74V46L95 28')+seat('M34 24h20M56 46h19M89 25h11')+joint(66,46),
    hip:bar('M40 74V36M42 38L82 51M92 73L101 55')+seat('M32 34h19M65 46l19 6')+joint(42,38),
    adduct:front+bar('M69 48L49 68M64 48L84 68')+seat('M53 52v9M80 52v9')+'<g transform="translate(16 0) scale(.83 1)">'+arrows(false)+'</g>',
    abduct:front+bar('M64 48L39 66M70 48L96 66')+seat('M39 48v10M96 48v10')+'<g transform="translate(16 0) scale(.83 1)">'+arrows(true)+'</g>',
    kickback:bar('M45 74V23M64 74V48L98 25')+seat('M40 21l13 12M93 19l9 12')+grip('M52 45h16'),
    calf:bar('M39 74V13H88M59 73V65H85')+seat('M53 17h27')+grip('M87 16v16'),
    seatcalf:pivot+bar('M45 70H93M75 70V36H60')+seat('M59 36h18')+grip('M83 66h15'),
    donkey:bar('M41 74V19h41M97 74V43M61 71h14')+seat('M60 23h21M86 42h18'),
    hinge:bar('M39 72L97 40M79 49V34')+grip('M66 34h26')+disc(93,44,13)+joint(40,70),
    crunch:arms('M45 13L70 22l9 14','M68 21h13')+seat('M68 34h15'),
    twist:front+bar('M43 30V19H92V30')+grip('M43 29v10M92 29v10')+light('M46 61q19 12 43 0l-8-2'),
    back:arms('M47 47L33 20M68 51l17 12','M74 63h19')+seat('M33 16v16')+joint(47,47)
  };
  const variants=new Set(Object.keys(machines));
  function svg(id,type){
    const stack=type==='pin'||(!type&&!['tbar','row','hip','shrug','donkey','seatcalf','hinge','kneelcurl'].includes(id));
    const loading=stack?tower(9)+path('M19 37V12h20l5 11',2,pad):
      bar('M14 74L38 24M16 45L46 29')+disc(19,45,15)+round(19,45,11,base,lime,2)+round(19,45,4,ink);
    const art=core[id]||(variants.has(id)?feet+machines[id]+loading:'');
    return '<svg class="gear-art" viewBox="0 0 120 86" fill="none" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'+art+'</svg>';
  }
  // Close-ups emphasize the adjustment point independently of the seat or frame.
  function detail(type){
    const peg=bar('M9 61L26 11M18 34L55 39')+
      '<g transform="translate(48 37) scale(.72 1)">'+disc(0,0,26)+'</g>'+
      '<g transform="translate(58 38) scale(.72 1)">'+disc(0,0,26)+'</g>'+
      path('M58 38L101 44',10,pad)+path('M58 36L101 42',3,ink)+round(102,44,5,base,lime,2);
    const stack=path('M31 4v61M71 4v61',5,pad)+
      repeat(5,i=>rect(13,10+i*11,76,9,2,pad,base)+round(51,14+i*11,2,base,base,1))+
      path('M50 36h40',4,gold)+path('M86 36h15',10,gold)+round(102,36,5,base,gold,2);
    return '<svg class="gear-art gear-closeup" aria-hidden="true" viewBox="0 0 120 72" fill="none" stroke-linecap="round" stroke-linejoin="round">'+
      (type==='pin'?stack:peg)+'</svg>';
  }
  return {svg,variants,detail};
})();
