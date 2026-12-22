'use strict';
const root = document.documentElement;
const $ = (s, el = document) => el.querySelector(s), $$ = (s, el = document) => [...el.querySelectorAll(s)];
const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
const part = (p, a, b) => clamp((p - a) / (b - a));
const ease = t => t * t * (3 - 2 * t);
const outQ = t => 1 - (1 - t) ** 4;
const small = matchMedia('(max-width:820px)');

/* ---------- motion preference: system setting, or the footer switch ---------- */
const reduce = matchMedia('(prefers-reduced-motion:reduce)');
let saved = null;
try { saved = localStorage.getItem('calm'); } catch {}
let calm = saved === null ? reduce.matches : saved === '1';
root.classList.toggle('calm', calm);
const calmButton = $('.calm-toggle');
calmButton.setAttribute('aria-pressed', calm);
calmButton.textContent = calm ? '开启动效' : '减少动效';
calmButton.onclick = () => { try { localStorage.setItem('calm', calm ? '0' : '1'); } catch {} location.reload(); };

/* ---------- links, dialogs, in-app browsers ---------- */
$('.notice').hidden = !/MicroMessenger|QQ\/|XiaoHongShu|BytedanceWebview/i.test(navigator.userAgent);
for (const b of $$('.copy-url')) b.onclick = async () => {
  const url = location.href.split('#')[0], label = b.textContent;
  try { await navigator.clipboard.writeText(url); b.textContent = '已复制'; setTimeout(() => b.textContent = label, 1800); }
  catch { prompt('复制网页地址', url); }
};
// The FAQ moved to its own page. Keep old shared links such as ./#models working.
function route() {
  const moved = { '#help': '', '#models': '#models' }[location.hash];
  if (moved !== undefined) location.replace('help.html' + moved);
  if (location.hash === '#upgrade') $('#upgrade').open = true;
}
addEventListener('hashchange', route); route();
for (const a of $$('a[href="#upgrade"]')) a.addEventListener('click', () => $('#upgrade').open = true);
const film = $('#film'), movie = $('video', film);
for (const d of $$('dialog')) { $('.close', d).onclick = () => d.close(); d.onclick = e => { if (e.target === d) d.close(); }; }
for (const b of $$('.qr')) b.onclick = () => $('#qr').showModal();
for (const b of $$('.film-open')) b.onclick = () => { const v = tallFilm() ? 'assets/film/ep01-tall.mp4' : 'assets/film/ep01.mp4'; if (!movie.src.endsWith(v)) { movie.src = v; movie.poster = reelVideo.poster; film.classList.toggle('tall', tallFilm()); } film.showModal(); movie.play().catch(() => {}); };
film.addEventListener('close', () => movie.pause());

/* ---------- watch faces: the layout comes from the watch app itself ---------- */
const FORMS = { round: [466, 466], rect: [466, 554.5], compact: [466, 665.7], pill: [466, 1143] };
function face(form, view, s = {}) {
  const c = n => `${n} ${n}-${form}`, pill = form === 'pill', t = s.title || '杠铃卧推';
  const body = view === 'rest'
    ? `<span class="${c('restBadge')}" style="background:#211a38;color:#d2c4ff">组间休息</span><span class="${c('clock')}">${s.timer || '01:13'}</span><span class="${c('next')}">下一组 · ${t}</span><span class="${c('subLabel')}">第 2 组 · 45kg × 10次</span>` +
      (pill ? '<div class="restActionsPill"><span class="pillSkipBtn" style="background:#a88bff;color:#180f33">跳过</span><div class="pillAdjRow"><span class="pillAdjBtn" style="background:#1d2027">−10</span><span class="pillAdjBtn" style="background:#1d2027">+10</span></div></div>'
        : `<div class="${c('restActions')}"><span class="${c('smallBtn')}">−10</span><span class="${c('smallBtn')}">+10</span><span class="${c('smallBtn')} ${c('restPrimary')}" style="background:#a88bff;color:#180f33">跳过</span></div>`)
    : `<span class="${c('heading')}">${t}</span><span class="${c('subLabel')}">第 ${s.set || 1} / 4 组</span><div class="${c('metrics')} metricsTwo">` +
      [['重量', '45', 'kg'], ['次数', '10', '次']].map(m => `<div class="${c('metric')}"><span class="${c('caption')}">${m[0]}</span><span class="${c('value')}">${m[1]}</span><span class="${c('unit')}" style="color:#9a9da5">${m[2]}</span></div>`).join('') + '</div>' +
      `<div class="actions actions-${form}">` + (pill ? `<span class="btn btn-pill primary done">完成</span><span class="btn btn-pill">总览</span>` : `<span class="${c('btn')}">总览</span><span class="${c('btn')} primary done">完成</span>`) + '</div>';
  const left = s.left ?? .81;
  const ring = view !== 'rest' ? '' : form === 'round'
    ? `<svg class="wring" viewBox="0 0 466 466" style="position:absolute;inset:0;width:100%;height:100%;transform:rotate(-90deg)"><circle cx="233" cy="233" r="219" stroke="#2c2349" stroke-width="13"/><circle class="wrun" cx="233" cy="233" r="219" stroke="#a88bff" stroke-width="13" stroke-linecap="butt" pathLength="1" stroke-dasharray="${left} 1"/></svg>`
    : `<svg viewBox="0 0 466 ${FORMS[form][1]}" style="position:absolute;inset:0;width:100%;height:100%">${['#2c2349', '#a88bff'].map((k, i) => `<rect x="9" y="9" width="448" height="${FORMS[form][1] - 18}" rx="${{ rect: 78, compact: 66, pill: 190 }[form]}" stroke="${k}" stroke-width="13" stroke-linecap="butt" pathLength="1" ${i ? `stroke-dasharray="${left} 1"` : ''}/>`).join('')}</svg>`;
  return `<div class="wf" style="height:${FORMS[form][1]}px">${ring}<div class="screen screen-${form}" style="position:relative"><div class="${c('topMeta')}"><span class="${c('clockText')}">19:23 · ${view === 'rest' ? '03:03' : '02:43'}</span></div><div class="${c('panel')}">${body}</div></div></div>`;
}
function fitDevices() {
  const col = small.matches ? Math.min(158, innerWidth * .4) : Math.min(290, innerWidth * .2);
  for (const d of $$('.dev')) {
    const f = d.dataset.form, k = { round: 1, rect: .86, compact: .7, pill: .48 }[f], w = col * k;
    d.style.setProperty('--w', w); d.style.setProperty('--rad', { round: 400, rect: w * .24, compact: w * .2, pill: w * .47 }[f] + 'px'); d.style.setProperty('--pad', Math.max(7, w * .045) + 'px'); d.style.borderRadius = f === 'round' ? '50%' : `calc(var(--rad))`;
    if (!d.firstChild) d.innerHTML = `<div class="fit">${face(f, d.dataset.view)}</div>`;
    const fit = d.firstChild, s = w / 466; fit.style.cssText = `width:${w}px;height:${FORMS[f][1] * s}px`; $('.wf', d).style.transform = `scale(${s})`;
  }
}
fitDevices(); addEventListener('resize', fitDevices);

/* ---------- hero: barbell, three questions, plate becomes watch ---------- */
const hero = $('.hero'), heroWatch = $('#hero-watch'), dial = $('.face', heroWatch);
let bar = null, vw = innerWidth, vh = innerHeight, resting = 0, restTimer = 0;
dial.innerHTML = face('round', 'group');
function toggleRest() {
  clearInterval(restTimer);
  if (resting) { resting = 0; dial.innerHTML = face('round', 'group', { set: 2 }); return; }
  resting = 90; const draw = () => { dial.innerHTML = face('round', 'rest', { timer: `0${Math.floor(resting / 60)}:${String(resting % 60).padStart(2, '0')}`, left: resting / 90 }); };
  draw(); $('.answer p').textContent = '倒计时开始了。再点一下，回到记组。';
  restTimer = setInterval(() => { if (--resting <= 0) toggleRest(); else draw(); }, 1000);
}
heroWatch.tabIndex = 0; heroWatch.setAttribute('role', 'button'); heroWatch.setAttribute('aria-label', '试着在手表上完成一组');
heroWatch.onclick = toggleRest; heroWatch.onkeydown = e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); toggleRest(); } };
heroWatch.style.cursor = 'pointer';

// position, target, vertical field of view
const WIDE = [
  [0, [25, 6, 5], [4, 0.2, 4], 30], [.2, [1.2, 1.5, 9.8], [4.7, -.2, 0], 40], [.36, [8.4, 8.2, 8], [9.6, .3, 0], 34],
  [.52, [17.6, 1.5, 6.6], [4.4, .1, 1.1], 36], [.68, [23.5, .6, .9], [8, .6, 0], 27], [1, [23.5, .72, 0], [8, .72, 0], 27]];
const TALL = [
  [0, [16, 4.2, 13], [4.6, .9, 0], 46], [.2, [3.4, 1.8, 11.5], [6.6, 1.1, 0], 48], [.36, [7, 11, 9], [7.2, -.8, 0], 42],
  [.52, [19, 1.6, 9.5], [6.9, -.7, 0], 44], [.68, [26, .3, 1], [8, .3, 0], 34], [1, [26, .4, 0], [8, .4, 0], 34]];
function view(p) {
  const K = vw / vh >= .8 ? WIDE : vh < 720 ? [[0, [16, 4.2, 13], [4, -.7, 0], 60], ...TALL.slice(1)] : TALL; let i = 0; while (i < K.length - 2 && p > K[i + 1][0]) i++;
  const a = K[i], b = K[i + 1], t = ease(part(p, a[0], b[0])), mix = (x, y) => x + (y - x) * t;
  return [a[1].map((v, j) => mix(v, b[1][j])), a[2].map((v, j) => mix(v, b[2][j])), mix(a[3], b[3])];
}
let started = 0, sway = [0, 0], aim = [0, 0];
function drawHero(now) {
  const box = hero.getBoundingClientRect();
  if (box.bottom < 0) return false;
  const p = calm ? 0 : clamp(-box.top / (box.height - vh)), copy = $('.hero-copy');
  if (!calm) {
    const out = part(p, .03, .13); copy.style.opacity = 1 - out; copy.style.transform = `translateY(${-out * 70}px)`; copy.style.visibility = out >= 1 ? 'hidden' : 'visible';
    [[.15, .29], [.33, .43], [.49, .62]].forEach(([a, b], i) => {
      const el = $('.a' + (i + 1)), q = part(p, a, b), show = Math.min(part(q, 0, .18), 1 - part(q, .82, 1));
      el.style.opacity = show; el.style.transform = `translate3d(${(i === 1 ? 1 : -1) * (1 - outQ(part(q, 0, .3))) * 90 + (.5 - q) * 60 * (i === 1 ? 1 : -1)}px,0,0)`;
    });
    const w = part(p, .7, .82); $('.answer').style.opacity = part(p, .74, .84);
    heroWatch.style.visibility = w > 0 ? 'visible' : 'hidden'; heroWatch.style.opacity = w;
    root.style.setProperty('--fadebar', 1 - w);
  }
  if (!bar) return !calm && p > 0 && p < 1;
  const intro = calm ? 1 : clamp((now - started) / 1500), load = [0, 1, 2, 3].map(i => outQ(part(intro, i * .14, .55 + i * .14)));
  sway = sway.map((v, i) => v + (aim[i] - v) * .06);
  const [pos, at, fov] = view(p), free = 1 - part(p, .5, .68), thud = intro < 1 ? Math.sin(intro * 40) * .03 * (1 - intro) : 0;
  bar.load(load);
  bar.look([pos[0] + sway[0] * 1.3 * free, pos[1] - sway[1] * .8 * free + thud, pos[2]], at, fov);
  bar.at?.(p); bar.render();
  if (p > .64) {
    const d = bar.disc(vw, vh), s = d.r * 2 / 510; // case is 534 wide, plate rim meets the bezel
    heroWatch.style.transform = `translate(${d.x - 233 * s}px,${d.y - 233 * s}px) scale(${s})`;
    bar.renderer.domElement.style.opacity = 1 - part(p, .8, .86);
  } else bar.renderer.domElement.style.opacity = '';
  return intro < 1 || Math.hypot(sway[0] - aim[0], sway[1] - aim[1]) > .004;
}
function placeWatchWithoutBar() {
  const s = Math.min(vw, vh) * .56 / 534; heroWatch.style.transform = `translate(${vw / 2 - 233 * s}px,${vh * .58 - 233 * s}px) scale(${s})`;
}
placeWatchWithoutBar();
/* No WebGL: the same camera move from pre-rendered frames. Exposes the calls the 3D bar has. */
const DISC = {"wide": [0.502, 0.5828, 0.3066], "tall": [0.5041, 0.5279, 0.207]}; // logo plate x, y, r in the last frame
async function filmBar() {
  const cv = $('#bar'), g = cv.getContext('2d'), sets = {}, SIZE = { wide: [1280, 800], tall: [640, 1280] }; let kind, now = 0, w, h;
  const cover = () => { const [a, b] = SIZE[kind], k = Math.max(w / a, h / b); return [k, (w - a * k) / 2, (h - b * k) / 2, a, b]; };
  const pull = k => sets[k] ??= Array.from({ length: 80 }, (_, i) => { const im = new Image(); im.src = `assets/bar/${k}-${String(i).padStart(2, '0')}.webp`; im.onload = kick; return im; });
  const api = {
    renderer: { domElement: cv }, load() {}, look() {}, at(p) { now = Math.round(clamp(p / .7) * 79); },
    size(a, b) { w = a; h = b; kind = w / h < .8 ? 'tall' : 'wide'; pull(kind); const r = Math.min(devicePixelRatio, 1.5); cv.width = w * r; cv.height = h * r; g.setTransform(r, 0, 0, r, 0, 0); },
    render() { const f = sets[kind], [k, x, y, a, b] = cover(); let n = now; while (n && !f[n].naturalWidth) n--; if (f[n].naturalWidth) g.drawImage(f[n], x, y, a * k, b * k); },
    disc() { const [k, x, y, a, b] = cover(), d = DISC[kind]; return { x: x + d[0] * a * k, y: y + d[1] * b * k, r: d[2] * b * k }; },
  };
  api.size(vw, vh); await sets[kind][0].decode(); return api;
}
const canDraw3D = () => { try { return !!document.createElement('canvas').getContext('webgl2'); } catch { return false; } };
const barReady = b => { bar = b; started = performance.now(); drawHero(started); hero.classList.add('live'); kick(); };
function loadBar() {
  if (!canDraw3D()) { filmBar().then(barReady, e => console.warn('Hero frames unavailable, using the still image', e)); return; }
  const s = document.createElement('script'); s.src = 'assets/js/barbell.js?v=1';
  s.onload = async () => {
    try {
      await Promise.race([document.fonts.load('900 40px "Lyd Sans"', '来硬的').then(() => document.fonts.load('900 40px "Lyd Num"', '20')), new Promise(r => setTimeout(r, 1500))]);
      bar = LydBar.createBarbell($('#bar'), { dpr: small.matches ? 1.6 : 1.75 });
      bar.size(vw, vh); barReady(bar);
    } catch (e) { bar = null; console.warn('3D view unavailable, using the still image', e); }
  };
  document.head.append(s);
}
if (!calm) loadBar();
if (matchMedia('(hover:hover)').matches) addEventListener('pointermove', e => { aim = [e.clientX / vw * 2 - 1, e.clientY / vh * 2 - 1]; if (scrollY < vh * 3) kick(); }, { passive: true });

/* ---------- one set, step by step ---------- */
const set = $('.set'), steps = $$('.steps article'), shots = $$('.set-phone img'), tap = $('.tap'), ticks = $$('.ticks i'), setPhone = $('.set-phone');
const TAPS = [[.36, .315], [.625, .555], [.89, .53], null]; // where the finger goes next, relative to the screen
let step = -1; $('.glass', setPhone).append(tap);
function goStep(n) {
  if (n === step) return; step = n;
  steps.forEach((s, i) => { s.classList.toggle('on', i === n); s.classList.toggle('past', i < n); });
  shots.forEach((s, i) => s.classList.toggle('on', i === n));
  const at = TAPS[n], roll = $('[data-roll]', steps[n]); tap.style.opacity = at ? 1 : 0; if (roll && !calm) count(roll, 900);
  if (at) { tap.style.left = at[0] * 100 + '%'; tap.style.top = at[1] * 100 + '%'; }
}
function drawSet() {
  const b = set.getBoundingClientRect(); if (calm || b.top > vh || b.bottom < 0) return;
  const p = clamp(-b.top / (b.height - vh * 2.7)), x = p * 4; goStep(Math.min(3, Math.floor(x)));
  ticks.forEach((t, i) => t.style.setProperty('--f', clamp(x - i)));
  if (!small.matches) { // the phone swings in, then gives a small turn at every step change
    const come = 1 - outQ(clamp((vh - b.top) / (vh * 1.15))), near = Math.min(3, Math.max(1, Math.round(x))), turn = Math.max(0, 1 - Math.abs(x - near) / .2);
    setPhone.style.transform = `perspective(1500px) translateY(${come * 160}px) rotateY(${-come * 34 + Math.sin((x - near) / .2 * Math.PI) * turn * 15}deg) rotateZ(${come * 5}deg)`;
  }
  const hit = x % 1 > .72 && step < 3; if (hit !== tap.classList.contains('hit')) tap.classList.toggle('hit', hit);
}

/* ---------- rest: the page opens from the tick, scroll runs the clock ---------- */
const rest = $('.rest'), clock = $('.clock');
let lastClock = '';
function drawRest() {
  const b = rest.getBoundingClientRect(); if (calm || b.top > 0 && b.top > vh || b.bottom < 0) return;
  const p = clamp(-b.top / (b.height - vh)), st = $('.stick', rest).style, open = part(p, 0, .2);
  if (p < .25) { const g = $('.glass', setPhone).getBoundingClientRect(); st.setProperty('--ox', g.left + g.width * .89 + 'px'); st.setProperty('--oy', g.top + g.height * .53 + 'px'); }
  st.setProperty('--open', b.top > 0 ? '0px' : ease(open) * Math.hypot(vw, vh) + 'px');
  const left = Math.round(90 * (1 - part(p, .18, .82))), t = `0${Math.floor(left / 60)}:${String(left % 60).padStart(2, '0')}`;
  st.setProperty('--gone', 1 - left / 90); if (t !== lastClock) clock.textContent = lastClock = t; rest.classList.toggle('over', left === 0);
}

/* ---------- exercise wall ---------- */
const moves = JSON.parse($('#moves-data').textContent), wall = $('.wall'), track = $('.track'), belt = $('.track video'), labels = $('.labels');
let wallNear = false;
function showPart(k, first) {
  const swap = () => {
    labels.innerHTML = moves[k].map(m => `<span>${m[0]}<small>${m[1]}</small></span>`).join(''); belt.poster = `assets/wall/${k}.webp`;
    if (!calm && wallNear) { belt.src = `assets/wall/${k}.mp4`; belt.play().catch(() => {}); }
    track.classList.remove('swap');
  };
  if (first) swap(); else { track.classList.add('swap'); setTimeout(swap, 220); }
}
let current = 'chest'; showPart(current, true);
const tabs = $$('.tabs button');
tabs.forEach((b, i) => {
  b.tabIndex = i ? -1 : 0;
  b.onclick = () => { tabs.forEach(x => { x.setAttribute('aria-selected', x === b); x.tabIndex = x === b ? 0 : -1; }); current = b.dataset.part; showPart(current); };
  b.onkeydown = e => { const d = { ArrowRight: 1, ArrowLeft: -1 }[e.key]; if (d) { const n = tabs[(i + d + tabs.length) % tabs.length]; n.focus(); n.click(); } };
});
new IntersectionObserver(([e]) => {
  if (e.isIntersecting && !wallNear) { wallNear = true; showPart(current, true); } else if (wallNear && !calm) e.isIntersecting ? belt.play().catch(() => {}) : belt.pause();
}, { rootMargin: '300px' }).observe(wall);
const scrub = $('[data-scrub]'), film2 = $('.reel'), reelBox = $('.screen-box'), reelVideo = $('video', reelBox), rows = $$('.row h2'), sheets = $$('.play,.downloads');
let lastScrub = '';
function drawWall() {
  if (!calm) {
    const g = scrub.getBoundingClientRect(), v = Math.round(1072 * outQ(clamp((vh - g.top) / (vh * .62)))).toLocaleString('en-US'); if (g.top < vh * 1.5 && g.bottom > -vh && v !== lastScrub) scrub.textContent = lastScrub = v;
    // Statement lines fill with ink as they come up; coloured chapters open to full width.
    for (const r of rows) r.style.setProperty('--ink', clamp((vh * .92 - r.getBoundingClientRect().top) / (vh * .5)) * 100 + '%');
    for (const x of sheets) { const k = 1 - ease(clamp((vh - x.getBoundingClientRect().top) / (vh * .75))); x.style.clipPath = k > 0 ? `inset(0 ${k * 7}vw 0 round ${k * 64}px ${k * 64}px 0 0)` : 'none'; }
    const f = film2.getBoundingClientRect(); if (f.top < vh && f.bottom > 0) { const k = ease(clamp(-f.top / ((f.height - vh) * .62))); reelBox.style.setProperty('--k', k); film2.classList.toggle('full', k > .97); }
  }
  const b = $('.belt').getBoundingClientRect(); if (calm || b.top > vh || b.bottom < 0) return;
  track.style.transform = `translate3d(${-(track.offsetWidth - vw) * clamp((vh - b.top) / (vh + b.height))}px,0,0)`;
}

/* ---------- film: silent preview on the page, sound in the dialog ---------- */
const tallFilm = () => innerWidth / innerHeight < .8, reelSrc = () => `assets/film/loop${tallFilm() ? '-tall' : ''}.mp4`;
reelVideo.poster = `assets/film/poster${tallFilm() ? '-tall' : ''}.webp`;
new IntersectionObserver(([e]) => { if (calm) return; if (e.isIntersecting) { if (!reelVideo.src) reelVideo.src = reelSrc(); reelVideo.play().catch(() => {}); } else reelVideo.pause(); }, { rootMargin: '200px' }).observe(reelBox);

/* ---------- watches: the resting ones keep counting while on screen ---------- */
let restLeft = 73, restTick = 0;
new IntersectionObserver(([e]) => {
  clearInterval(restTick); if (!e.isIntersecting || calm) return;
  restTick = setInterval(() => {
    restLeft = restLeft > 0 ? restLeft - 1 : 90;
    for (const d of $$('.dev[data-view=rest]')) { $('.clock', d).textContent = `0${Math.floor(restLeft / 60)}:${String(restLeft % 60).padStart(2, '0')}`; $('svg rect:last-of-type,svg circle:last-of-type', d).setAttribute('stroke-dasharray', `${restLeft / 90} 1`); }
  }, 1000);
}).observe($('.forms'));

/* ---------- chapters ---------- */
const chapters = $$('.chapters a').map(a => [a, $(a.hash)]);

/* ---------- muscle load ---------- */
const bodies = $('.bodies'), card = $('.muscle-card');
function pick(k) {
  const m = LydBody.i[k], lv = { 高负荷: 3, 中负荷: 2, 低负荷: 1 }[m[1]] || 0;
  card.innerHTML = `<h3>${m[0]}</h3><span class="lv l${lv}" style="grid-column:1">${m[1]}</span><p>${m[2] ? `上次练到：${m[2].replace('不到 1 小时前', '刚刚')}，${m[3]}` : '最近没练过'}<br>${m[7]} 个动作能练到</p><div class="wk"><b>${m[4]}</b>本周折算组<br>${m[6]}</div>`;
  $$('[data-m]', bodies).forEach(p => p.classList.toggle('sel', p.dataset.m === k));
}
function loadBodies() {
  const s = document.createElement('script'); s.src = 'assets/js/body.js?v=1';
  s.onload = () => {
    bodies.innerHTML = LydBody.v.map(([vb, ps]) => `<svg viewBox="${vb}" role="group">` + ps.map(([m, l, d]) => m ? `<path class="v${l}" data-m="${m}" d="${d}"><title>${LydBody.i[m][0]}</title></path>` : `<path d="${d}"/>`).join('') + '</svg>').join('');
    const seen = new Set();
    $$('[data-m]', bodies).forEach((p, i) => {
      p.style.transitionDelay = calm ? '' : i * 28 + 'ms'; p.onclick = () => { bodies.classList.add('used'); $$('path', bodies).forEach(x => x.style.transitionDelay = ''); pick(p.dataset.m); };
      if (!seen.has(p.dataset.m)) { seen.add(p.dataset.m); p.tabIndex = 0; p.setAttribute('role', 'button'); p.setAttribute('aria-label', LydBody.i[p.dataset.m].slice(0, 2).join('，')); p.onkeydown = e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); p.onclick(); } }; }
    });
    pick('chest'); new IntersectionObserver((es, o) => { if (es[0].isIntersecting) { bodies.classList.add('lit'); o.disconnect(); } }, { threshold: .35 }).observe(bodies);
  };
  document.head.append(s);
}

/* ---------- progress charts (sample data, one session a week) ---------- */
const TOP = [32.5, 32.5, 35, 35, 37.5, 37.5, 40, 40, 42.5, 42.5, 45, 45], BEST = [10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10];
const DAY = i => { const d = new Date(2026, 11, 22 - (11 - i) * 7); return `${d.getMonth() + 1}月${d.getDate()}日`; };
function plot() {
  const el = $('#plot'), w = el.clientWidth, h = el.clientHeight; if (!w) return;
  const L = 34, R = 74, T = 46, B = 30, x = i => L + (w - L - R) * i / 11, y = v => T + (h - T - B) * (1 - (v - 30) / 15);
  const d = TOP.map((v, i) => `${i ? 'L' : 'M'}${x(i).toFixed(1)} ${y(v).toFixed(1)}`).join('');
  el.innerHTML = `<svg role="img" aria-label="杠铃卧推最高重量，12 周从 32.5 公斤到 45 公斤">` +
    [30, 35, 40, 45].map(v => `<line class="grid" x1="${L}" x2="${w - R}" y1="${y(v)}" y2="${y(v)}"/><text x="0" y="${y(v) + 5}">${v}</text>`).join('') +
    (w < 480 ? [0, 11] : [0, 4, 8, 11]).map(i => `<text x="${x(i)}" y="${h - 4}" text-anchor="${i ? i === 11 ? 'end' : 'middle' : 'start'}">${DAY(i)}</text>`).join('') +
    `<path class="path" pathLength="1" d="${d}"/><line class="hair" y1="${T - 10}" y2="${h - B}"/><circle class="dot" r="7" cx="${x(11)}" cy="${y(45)}"/><text class="end" x="${x(11) + 14}" y="${y(45) + 14}">45</text></svg><div class="tip"></div>`;
  const tip = $('.tip', el), hair = $('.hair', el), dot = $('.dot', el);
  el.onpointermove = e => {
    const i = Math.round(clamp((e.clientX - el.getBoundingClientRect().left - L) / (w - L - R)) * 11);
    tip.innerHTML = `<b>${TOP[i]} kg</b> × ${BEST[i]}<br>${DAY(i)}`; tip.style.left = clamp(x(i), 50, w - 50) + 'px'; tip.style.top = y(TOP[i]) + 'px'; tip.style.opacity = 1;
    hair.style.opacity = .3; hair.setAttribute('x1', x(i)); hair.setAttribute('x2', x(i)); dot.setAttribute('cx', x(i)); dot.setAttribute('cy', y(TOP[i]));
  };
  el.onpointerleave = () => { tip.style.opacity = hair.style.opacity = 0; dot.setAttribute('cx', x(11)); dot.setAttribute('cy', y(45)); };
}
plot(); addEventListener('resize', plot);
{ // Mon-first weeks ending 22 Dec 2026, same schedule as the sample workouts
  const end = new Date(2026, 11, 22), wd = (end.getDay() + 6) % 7, days = {};
  for (let k = 0; k < 12; k++) { days[k * 7] = days[k * 7 + 2] = days[k * 7 + 4] = 'h'; if (k % 2 === 0) days[k * 7 + 5] = 'm'; }
  $('#cells').innerHTML = Array.from({ length: 84 }, (_, i) => { const ago = 77 - Math.floor(i / 7) * 7 + wd - i % 7, d = new Date(2026, 11, 22 - ago); return ago < 0 ? '<i style="visibility:hidden"></i>' : `<i class="${days[ago] || ''}" style="--n:${i}" title="${d.getMonth() + 1}月${d.getDate()}日 ${{ h: '力量训练', m: '跑步与核心' }[days[ago]] || '休息'}"></i>`; }).join('');
}

/* ---------- reveals and counters ---------- */
function count(el, ms = 1500) {
  const to = +(el.dataset.count || el.dataset.roll), dec = String(to).includes('.') ? 1 : 0, t0 = performance.now();
  (function run(n) { const k = outQ(clamp((n - t0) / ms)); el.textContent = (to * k).toLocaleString('en-US', { minimumFractionDigits: dec, maximumFractionDigits: dec }); if (k < 1) requestAnimationFrame(run); })(t0);
}
const seen = new IntersectionObserver(es => es.forEach(e => {
  if (!e.isIntersecting) return; seen.unobserve(e.target); e.target.classList.add('in'); if (!calm) $$('[data-count]', e.target).forEach(x => count(x));
}), { threshold: .04, rootMargin: '0px 0px -12% 0px' });
$$('.rise,.forms,.tile,.get-head,.giant').forEach(e => seen.observe(e));
new IntersectionObserver((es, o) => { if (es[0].isIntersecting) { loadBodies(); o.disconnect(); } }, { rootMargin: '1200px' }).observe(bodies);

/* ---------- try-out ---------- */
$('.play-load').onclick = e => {
  const g = $('.play-phone .glass'), f = document.createElement('iframe'); e.target.disabled = true; e.target.textContent = '载入中…';
  g.insertAdjacentHTML('beforeend', '<div class="spin">正在载入…</div>'); f.title = '来硬的网页试玩'; f.src = 'demo/';
  const s = g.clientWidth / 390; f.style.cssText = `width:390px;height:${g.clientHeight / s}px;transform:scale(${s})`;
  f.onload = () => { $('.spin', g).remove(); g.classList.add('running'); e.target.textContent = '已载入，点手机开始'; };
  g.append(f);
};

/* ---------- settle: when scrolling stops between two pictures, finish the move ---------- */
// Each range is a stretch of scroll where a pinned chapter is in place. Inside one the page is never touched.
function places() {
  const y = e => e.getBoundingClientRect().top + scrollY, list = [];
  const add = (from, span, ranges) => ranges.forEach(([a, b]) => list.push([from + span * a, from + span * b]));
  add(y(hero), hero.offsetHeight - vh, [[0, .03], [.176, .264], [.348, .412], [.514, .596], [.86, 1]]);
  const turn = (set.offsetHeight - vh * 2.7) / 4; add(y(set), turn, [[0, .8], [1.2, 1.8], [2.2, 2.8]]); list.push([y(set) + turn * 3.2, y(rest)]);
  add(y(rest), rest.offsetHeight - vh, [[.2, 1]]); add(y(film2), film2.offsetHeight - vh, [[0, .02], [.6, 1]]);
  return list;
}
function settleAt(y, dir) {
  const list = places(), next = list.findIndex(([, b]) => b >= y - 1); if (next < 1 || list[next][0] <= y + 1) return null;
  const back = list[next - 1][1], on = list[next][0], gap = on - back, [ahead, behind] = dir > 0 ? [on, back] : [back, on];
  if (gap <= vh * .5) return Math.abs(y - behind) > gap * .2 ? ahead : behind; // a short change inside a chapter always completes
  return Math.abs(ahead - y) <= vh * .22 ? ahead : null; // otherwise only when nearly there, and never backwards
}
if (!calm) {
  let armed = false, held = false, glide = 0, timer = 0, dir = 1, last = scrollY;
  const drop = () => { clearTimeout(timer); cancelAnimationFrame(glide); glide = 0; };
  const user = () => { drop(); armed = true; };
  const go = () => {
    if (!armed || held || glide || $('dialog[open]')) return;
    const from = scrollY, to = settleAt(from, dir); armed = false; if (to === null) return;
    const ms = 300 + Math.min(1, Math.abs(to - from) / (vh * .4)) * 320, t0 = performance.now();
    glide = requestAnimationFrame(function run(n) {
      const k = clamp((n - t0) / ms); scrollTo({ top: from + (to - from) * ease(k), behavior: 'instant' }); glide = k < 1 ? requestAnimationFrame(run) : 0;
    });
  };
  const wait = ms => { clearTimeout(timer); timer = setTimeout(go, ms); };
  addEventListener('scroll', () => { const y = scrollY; if (!glide && y !== last) { dir = y > last ? 1 : -1; if (!('onscrollend' in window)) wait(180); } last = y; }, { passive: true });
  addEventListener('scrollend', () => { if (!glide) wait(160); });
  addEventListener('wheel', e => { if (!e.ctrlKey) user(); }, { passive: true });
  addEventListener('touchstart', () => { held = true; user(); }, { passive: true });
  for (const t of ['touchend', 'touchcancel']) addEventListener(t, e => { held = e.touches.length > 0; if (!held) wait(180); }, { passive: true });
  addEventListener('pointerdown', drop, { passive: true });
  addEventListener('keydown', e => { if (/^(Arrow(Up|Down)|Page(Up|Down)|Home|End| )$/.test(e.key)) user(); else drop(); });
}
/* ---------- one loop, only while something moves ---------- */
let queued = false;
function frame(now) {
  queued = false;
  const more = drawHero(now); drawSet(); drawRest(); drawWall(); if (more) kick();
  // The bar takes the colour of whatever chapter is under it.
  const at = y => $$('main>section').findLast(x => x.getBoundingClientRect().top <= y), under = at(32), leaving = !calm && hero.getBoundingClientRect().bottom < vh - 4;
  const open = under !== rest || calm || parseFloat($('.stick', rest).style.getPropertyValue('--open')) > vw * .8;
  const tone = x => ({ wall: 'white', rest: open ? 'deep' : 'clear', play: 'blue', downloads: 'lime', hero: calm || leaving ? 'paper' : 'clear' })[x?.classList[0]] || 'paper';
  if ($('.top').dataset.tone !== tone(under)) $('.top').dataset.tone = tone(under);
  const mid = at(vh * .5), nav = $('.chapters'), here = chapters.findLast(([, x]) => x === mid || x.getBoundingClientRect().top <= vh * .5)?.[0];
  nav.classList.toggle('show', mid !== hero); nav.dataset.tone = tone(mid); chapters.forEach(([a]) => a === here ? a.setAttribute('aria-current', 'true') : a.removeAttribute('aria-current'));
  $('.top').style.setProperty('--page', scrollY / Math.max(1, root.scrollHeight - vh));
}
function kick() { if (!queued) { queued = true; requestAnimationFrame(frame); } }
addEventListener('scroll', kick, { passive: true });
addEventListener('resize', () => { const w = innerWidth, h = innerHeight; if (w === vw && Math.abs(h - vh) < 120 && small.matches) return; vw = w; vh = h; if (bar) bar.size(vw, vh); else placeWatchWithoutBar(); step = -1; kick(); });
kick();
