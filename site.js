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
  watch.src = resting ? 'assets/timer.png' : 'assets/watch.png';
  phone.src = resting ? 'assets/rest.png' : 'assets/wrist-start.png';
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
    preview.querySelector('h3').textContent = button.closest('article').querySelector('h3').textContent;
    preview.showModal();
  };
}
