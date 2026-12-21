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
function openHelp() {
  if (location.hash === '#models') one('#models').open = true;
}
window.addEventListener('hashchange', openHelp);
openHelp();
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

// Let the browser handle wheel, touch, keyboard and anchor scrolling normally.
const story = one('#features');
const stage = one('.stage');
const scenes = [...story.querySelectorAll('.scene')];
const steps = [...story.querySelectorAll('.chapters button')];
const next = one('.advance');
const motion = matchMedia('(prefers-reduced-motion: no-preference) and (min-height: 600px)');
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
  next.querySelector('span').textContent = ['下一步 · 手表记组', '下一步 · 肌群负荷', '查看训练档案'][index];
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

function onScroll() {
  if (!frame) frame = requestAnimationFrame(updateStory);
}

function configureStory() {
  // Keep all content reachable on short screens, with large fonts or reduced motion.
  story.classList.toggle('pinned', motion.matches && CSS.supports('position', 'sticky'));
  if (story.classList.contains('pinned')) {
    const area = one('.scenes').getBoundingClientRect();
    const clipped = [...story.querySelectorAll('.caption,.demo')].some(el => {
      const rect = el.getBoundingClientRect();
      return rect.top < area.top - 1 || rect.bottom > area.bottom + 1;
    });
    if (clipped) story.classList.remove('pinned');
  }
  if (story.classList.contains('pinned')) {
    window.addEventListener('scroll', onScroll, { passive: true });
    updateStory();
  } else {
    window.removeEventListener('scroll', onScroll);
    current = -1;
    scenes.forEach(scene => { scene.inert = false; });
  }
}

function goToChapter(index) {
  if (index === scenes.length) {
    one('#records').scrollIntoView();
    return;
  }
  const top = story.getBoundingClientRect().top + window.scrollY;
  const length = story.offsetHeight - stage.offsetHeight;
  window.scrollTo({ top: top + length * index / (scenes.length - 1) });
}
steps.forEach((step, index) => { step.onclick = () => goToChapter(index); });
next.onclick = () => goToChapter(current + 1);
window.addEventListener('resize', configureStory);
window.addEventListener('pageshow', configureStory);
motion.addEventListener?.('change', configureStory);
configureStory();
