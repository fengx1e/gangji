'use strict';
const sections = [...document.querySelectorAll('.reading > section')];
const links = [...document.querySelectorAll('.toc a')];
const toc = document.querySelector('.toc');
const sidebar = document.querySelector('aside');
const phoneLayout = matchMedia('(max-width:900px)');
let active = -1;
let pending = false;
function highlight() {
  pending = false;
  const anchorOffset = parseFloat(getComputedStyle(document.documentElement).scrollPaddingTop) || 0;
  const boundary = Math.max(anchorOffset + 2, phoneLayout.matches ? sidebar.offsetHeight + 58 : 105);
  let selected = -1;
  sections.forEach((el, i) => {
    if (!el.hidden && (selected === -1 || el.getBoundingClientRect().top <= boundary)) selected = i;
  });
  if (active === selected) return;
  active = selected;
  links.forEach((link, i) => {
    if (i === active) link.setAttribute('aria-current', 'location');
    else link.removeAttribute('aria-current');
  });
  if (active < 0) return;
  const a = links[active];
  if (phoneLayout.matches) {
    toc.scrollLeft = a.offsetLeft - (toc.clientWidth - a.offsetWidth) / 2;
  } else if (sidebar.scrollHeight > sidebar.clientHeight) {
    sidebar.scrollTop = a.offsetTop - sidebar.clientHeight / 2;
  }
}
function scheduleHighlight() {
  if (!pending) requestAnimationFrame(highlight);
  pending = true;
}
window.addEventListener('scroll', scheduleHighlight, {passive:true});
window.addEventListener('resize', () => { active = -1; scheduleHighlight(); });
highlight();

const query = document.querySelector('#query');
if (query) {
  query.parentElement.hidden = false;
  const normalize = text => text.toLowerCase().replace(/\s+/g, '');
  const index = sections.map(el => normalize(el.textContent));
  const clearSearch = () => {
    query.value = '';
    query.dispatchEvent(new Event('input'));
  };
  query.addEventListener('input', () => {
    const term = normalize(query.value);
    let count = 0;
    sections.forEach((el,i) => {
      el.hidden = links[i].hidden = !index[i].includes(term);
      if (!el.hidden) count++;
    });
    document.querySelector('#empty').hidden = count !== 0;
    document.querySelector('.frontnote').hidden = !!term;
    document.querySelector('#count').textContent = term ? '找到 ' + count + ' 个章节' : '功能目录';
    window.scrollTo({top:document.querySelector('main').offsetTop, behavior:'instant'});
    active = -1;
    highlight();
  });
  query.addEventListener('keydown', e => {
    if (e.key === 'Escape') clearSearch();
    if (e.key === 'Enter') query.blur();
  });
  window.addEventListener('hashchange', () => {
    const target = sections.find(el => '#' + el.id === location.hash);
    if (target?.hidden) { clearSearch(); target.scrollIntoView(); }
  });
}
const zoom = document.querySelector('#zoom');
for (const button of document.querySelectorAll('[data-zoom]')) {
  button.onclick = () => {
    const img = button.querySelector('img');
    if (!zoom.showModal) { location.href = img.src; return; }
    zoom.querySelector('img').src = img.src;
    zoom.querySelector('img').alt = img.alt;
    zoom.querySelector('p').textContent = img.alt;
    zoom.showModal();
  };
}
zoom.querySelector('button').onclick = () => zoom.close();
zoom.onclick = e => { if (e.target === zoom) zoom.close(); };
for (const gallery of document.querySelectorAll('.gallery')) {
  const options = gallery.querySelectorAll('[data-src]');
  const shot = gallery.querySelector('.shot');
  const img = shot.querySelector('img');
  options.forEach(button => button.onclick = () => {
    options.forEach(el => el.setAttribute('aria-pressed', String(el === button)));
    img.src = button.dataset.src;
    img.alt = button.textContent;
    shot.classList.toggle('round', /\/(timer|watch)\.webp$/.test(button.dataset.src));
  });
}

// The release workflow updates index.html. Keep the regular download-center
// links as fallbacks for local copies, offline visits and unexpected markup.
async function loadRelease() {
  const downloads = document.querySelectorAll('[data-package]');
  if (!downloads.length || location.protocol === 'file:') return;
  try {
    const response = await fetch('./index.html', {cache:'no-cache', credentials:'omit'});
    if (!response.ok) return;
    const doc = new DOMParser().parseFromString(await response.text(), 'text/html');
    for (const link of downloads) {
      const device = link.dataset.package;
      const src = doc.querySelector('[data-file="' + device + '"]')?.getAttribute('href');
      if (!src) continue;
      const url = new URL(src);
      const watch = device === 'vela';
      const ext = watch ? 'rpk' : 'apk';
      if (url.origin !== 'https://cnb.cool' || !url.pathname.startsWith('/laiyingde/downloads/-/releases/download/') || !url.pathname.endsWith('.' + ext)) continue;
      link.href = url.href;
      link.textContent = device === 'wrist' ? '下载手表 APK' : watch ? '下载 RPK' : '下载手机 APK';
      if (watch) document.querySelector('[data-filename]').textContent = url.pathname.split('/').pop();
    }
  } catch { /* Visitors can still use the homepage download cards. */ }
}
loadRelease();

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
