const one = selector => document.querySelector(selector);
const qr = one('dialog');
one('.qr').onclick = () => qr.showModal();
one('.close').onclick = () => qr.close();
qr.onclick = event => { if (event.target === qr) qr.close(); };

const insideApp = /MicroMessenger|QQ\/|XiaoHongShu|BytedanceWebview/i.test(navigator.userAgent);
const notice = one('.notice');
notice.hidden = !insideApp;
for (const button of document.querySelectorAll('.copy-url')) {
  button.onclick = async () => {
    const url = location.href.split('#')[0];
    const label = button.textContent;
    try {
      await navigator.clipboard.writeText(url);
      button.textContent = '已复制';
      setTimeout(() => button.textContent = label, 1800);
    } catch { window.prompt('复制网页地址', url); }
  };
}
// The FAQ moved to its own page. Keep old shared links such as ./#models working.
function movedToHelp() {
  const moved = { '#help': '', '#models': '#models' }[location.hash];
  if (moved !== undefined) location.replace('help.html' + moved);
}
window.addEventListener('hashchange', movedToHelp);
movedToHelp();
let resting = false;
one('#watch').onclick = () => {
  resting = !resting;
  const watch = one('#watch img'), phone = one('#phone-screen');
  watch.src = resting ? 'assets/timer.webp' : 'assets/watch.webp';
  phone.src = resting ? 'assets/rest.webp' : 'assets/wrist-start.webp';
  watch.alt = resting ? '手表显示组间休息还剩 1 分 13 秒' : '手表端杠铃卧推，第 1 组';
  phone.alt = resting ? '手机同步完成第一组' : '手机端杠铃卧推训练记录，45 公斤，10 次';
  one('#watch').ariaLabel = resting ? '返回记组画面' : '模拟完成一组，查看休息倒计时';
};
const tip = one('.try');
tip.onclick = () => one('#watch').click();
one('#watch').addEventListener('click', () => {
  tip.textContent = resting ? '再点一下，返回记组' : '点手表，试试记一组';
});
const preview = one('#preview');
one('#preview .close').onclick = () => preview.close();
preview.onclick = event => { if (event.target === preview) preview.close(); };
for (const button of document.querySelectorAll('.crop')) {
  button.onclick = () => {
    const image = button.querySelector('img');
    const large = preview.querySelector('img');
    large.src = image.src;
    large.alt = image.alt;
    preview.querySelector('h3').textContent = image.alt;
    preview.showModal();
  };
}

// Keep the full walkthrough in the document for browsers without sticky positioning.
const story = one('#features');
const stage = one('.stage');
const scenes = [...story.querySelectorAll('.scene')];
const steps = [...story.querySelectorAll('.chapters button')];
const next = one('.advance');
const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');
const motionToggle = one('#motion-toggle');
const stageBar = one('.stage-bar');
const portrait = matchMedia('(max-width: 720px) and (orientation: portrait)');
const records = one('#records');
const journalLabel = records.parentElement;
let stops = [];
let lastY = window.scrollY;
let direction = 0;
let settleTimer;
let touching = false;
story.style.setProperty('--steps', scenes.length - 1);
story.style.setProperty('--journal', scenes.indexOf(one('#journal')));
let current = -1;
let frame = 0;

function showChapter(index) {
  if (current === index) return;
  current = index;
  scenes.forEach((scene, i) => {
    if (i !== index && scene.contains(document.activeElement)) {
      steps[index].focus({ preventScroll: true });
    }
    scene.classList.toggle('active', i === index);
    scene.classList.toggle('past', i < index);
    scene.inert = i !== index;
    if (i === index) steps[i].setAttribute('aria-current', 'step');
    else steps[i].removeAttribute('aria-current');
  });
  const following = scenes[index + 1];
  next.querySelector('span').textContent = following
    ? '下一步 · ' + following.querySelector('.eyebrow').textContent : '下载来硬的';
  one('.stage-foot > span').textContent = following ? '点图片可放大 · 界面数据为示例' : '安卓手机 · 小米手表和手环';
}

function updateStory() {
  frame = 0;
  if (!story.classList.contains('pinned')) return;
  const bounds = story.getBoundingClientRect();
  const distance = bounds.height - stage.offsetHeight;
  const progress = Math.max(0, Math.min(1, -bounds.top / distance));
  showChapter(Math.round(progress * (scenes.length - 1)));
  story.classList.toggle('entering', bounds.top > window.innerHeight * .78);
  one('.halo i').style.transform = 'rotate(' + (progress * 215 - 60) + 'deg)';
}

// Only finish the last few pixels in the direction of travel. Never pull
// back to a stop the visitor has just left or passed.
function settle() {
  if (!direction || touching || !stops.length || document.querySelector('dialog[open]')) return;
  if (window.visualViewport?.scale > 1) return;
  const y = window.scrollY;
  const upper = stops.findIndex(stop => stop >= y);
  if (upper <= 0) return;
  const from = stops[upper - 1], to = stops[upper];
  const target = direction > 0 ? to : from;
  const remaining = Math.abs(target - y);
  if (remaining > 1 && remaining <= Math.min(40, (to - from) * .08)) {
    window.scrollTo({ top: target, behavior: 'smooth' });
  }
}

function scheduleSettle() {
  clearTimeout(settleTimer);
  if (!touching && direction) settleTimer = setTimeout(settle, 115);
}

function onScroll() {
  const y = window.scrollY;
  if (y !== lastY) direction = Math.sign(y - lastY);
  lastY = y;
  if (!frame) frame = requestAnimationFrame(updateStory);
  scheduleSettle();
}

function startTouch() {
  touching = true;
  direction = 0;
  clearTimeout(settleTimer);
}

function endTouch(event) {
  touching = event.touches.length > 0;
  // Inertial scrolling after release keeps postponing the final adjustment.
  scheduleSettle();
}

function onKey(event) {
  if (event.altKey || event.ctrlKey || event.metaKey || document.querySelector('dialog[open]')) return;
  const direction = { ArrowDown: 1, PageDown: 1, ArrowUp: -1, PageUp: -1 }[event.key];
  if (!direction) return;
  const i = stops.findIndex(stop => Math.abs(stop - window.scrollY) < 2);
  if (i < 0 || stops[i + direction] === undefined) return;
  event.preventDefault();
  window.scrollTo({ top: stops[i + direction] });
}

function fitsStage() {
  const area = one('.scenes').getBoundingClientRect();
  return [...story.querySelectorAll('.caption,.demo')].every(el => {
    const rect = el.getBoundingClientRect();
    return rect.top >= area.top + 4 && rect.bottom <= area.bottom - 4;
  });
}

function configureStory() {
  // A browser toolbar can leave a portrait phone with less than 600px.
  // Try tighter spacing before switching the whole story to normal flow.
  const available = window.innerHeight >= (portrait.matches ? 480 : 600);
  const canPin = available && CSS.supports('position', 'sticky');
  story.classList.toggle('pinned', canPin);
  story.classList.remove('compact', 'numbered');
  if (canPin && stageBar.scrollWidth > stageBar.clientWidth + 1) story.classList.add('numbered');
  if (canPin && !fitsStage()) {
    if (portrait.matches) story.classList.add('compact');
    if (!portrait.matches || !fitsStage()) story.classList.remove('pinned', 'compact');
  }
  motionToggle.hidden = !reducedMotion.matches || !story.classList.contains('pinned');
  if (reducedMotion.matches && !document.documentElement.classList.contains('allow-motion')) {
    story.classList.remove('pinned', 'compact', 'numbered');
  }
  const pinned = story.classList.contains('pinned');
  clearTimeout(settleTimer);
  if (pinned) {
    // Keep the old #records link on the fourth stop, outside the sticky stage.
    if (records.parentElement !== story) story.prepend(records);
    const previous = stops.findIndex(stop => Math.abs(stop - window.scrollY) < 2);
    const top = story.getBoundingClientRect().top + window.scrollY;
    const height = stage.offsetHeight;
    const stride = (story.offsetHeight - height) / (scenes.length - 1);
    stops = [
      Math.max(0, top - height),
      ...scenes.map((_, i) => top + i * stride),
      top + story.offsetHeight
    ].map(Math.round);
    // Keep the same chapter when resizing a desktop window or mobile toolbar.
    if (!touching && previous > 0 && previous <= scenes.length && stops[previous] !== window.scrollY) {
      window.scrollTo({ top: stops[previous], behavior: 'instant' });
    }
    lastY = window.scrollY;
    direction = 0;
    window.addEventListener('scroll', onScroll, { passive: true });
    window.addEventListener('touchstart', startTouch, { passive: true });
    window.addEventListener('touchend', endTouch, { passive: true });
    window.addEventListener('touchcancel', endTouch, { passive: true });
    window.addEventListener('keydown', onKey);
    updateStory();
  } else {
    if (records.parentElement !== journalLabel) journalLabel.prepend(records);
    stops = [];
    touching = false;
    window.removeEventListener('scroll', onScroll);
    window.removeEventListener('touchstart', startTouch);
    window.removeEventListener('touchend', endTouch);
    window.removeEventListener('touchcancel', endTouch);
    window.removeEventListener('keydown', onKey);
    current = -1;
    one('.stage-foot > span').textContent = '点图片可放大 · 界面数据为示例';
    scenes.forEach(scene => { scene.inert = false; });
  }
}

function goToChapter(index) {
  window.scrollTo({ top: stops[index + 1] });
}
steps.forEach((step, index) => {
  step.setAttribute('aria-label', scenes[index].querySelector('.eyebrow').textContent);
  step.onclick = () => goToChapter(index);
});
next.onclick = () => goToChapter(current + 1);
window.addEventListener('resize', configureStory);
window.addEventListener('pageshow', () => {
  // Land on deep links before enabling animated in-page navigation.
  configureStory();
  requestAnimationFrame(() => document.documentElement.classList.add('ready'));
});
function setMotionOverride(enabled) {
  document.documentElement.classList.toggle('allow-motion', enabled);
  motionToggle.textContent = enabled ? '关闭分屏动画' : '开启分屏动画';
  configureStory();
}
motionToggle.onclick = () => setMotionOverride(!document.documentElement.classList.contains('allow-motion'));
reducedMotion.addEventListener?.('change', () => setMotionOverride(false));
configureStory();
