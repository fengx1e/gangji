'use strict';

/*
 * Photo wall: an album of progress photos grouped by month (newest first), and a full-screen viewer that
 * shows them as a sideways stack of cards: newer photos wait on the left, earlier ones on the right.
 * Swipe right to bring the newer one forward, left for the earlier one, to see how the body changed. Photos live in the app's private storage (ProgressPhotos.java) and are
 * served from https://appassets.androidplatform.net/photos/; phone.js only adds entry points.
 */
(function () {
  const BASE = 'https://appassets.androidplatform.net/photos/';
  const WEEKDAY = ['周日', '周一', '周二', '周三', '周四', '周五', '周六'];
  const DAY = 86400000;
  const SWIPE = 70;

  const viewerEl = document.getElementById('photo-viewer');
  let ctx = null;
  const state = { open: false, id: '', index: 0, confirm: false, drag: null, sig: '', compare: null };

  function esc(s) { return ctx.esc(s); }

  /** All photos, oldest first: the viewer walks forward in time. */
  function photos() {
    return (ctx.model().photos || []).filter(p => p && typeof p.id === 'string' && p.takenAt > 0)
      .slice().sort((a, b) => a.takenAt - b.takenAt || (a.id < b.id ? -1 : 1));
  }
  function full(p) { return BASE + encodeURIComponent(p.id) + '.jpg'; }
  function thumb(p) { return BASE + encodeURIComponent(p.id) + '-t.jpg'; }
  function dateText(t) { const d = new Date(t); return d.getFullYear() + '年' + (d.getMonth() + 1) + '月' + d.getDate() + '日'; }
  function startOfDay(t) { const d = new Date(t); d.setHours(0, 0, 0, 0); return d.getTime(); }
  function sinceText(prev, cur) {
    if (!prev) return '第一张';
    const days = Math.round((startOfDay(cur.takenAt) - startOfDay(prev.takenAt)) / DAY);
    return days === 0 ? '与上一张同一天' : '距上一张 ' + days + ' 天';
  }
  function spanText(list) {
    if (list.length < 2) return '';
    const days = Math.round((startOfDay(list[list.length - 1].takenAt) - startOfDay(list[0].takenAt)) / DAY);
    return days > 0 ? '跨越 ' + days + ' 天' : '';
  }

  // ---------------------------------------------------------------- album page

  function pageHtml(header) {
    const list = photos();
    let html = header('照片墙') + '<div class="scroll-pane profile-pane photo-pane">' +
      '<section class="card profile-card photo-actions"><div class="photo-buttons">' +
      '<button type="button" class="btn btn-primary" data-act="photoTake">' +
      '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 8h3l2-3h6l2 3h3v11H4z"/><circle cx="12" cy="13" r="3.5"/></svg>拍照</button>' +
      '<button type="button" class="btn" data-act="photoPick">从相册导入</button></div>' +
      (list.length >= 2 ? '<button type="button" class="btn btn-accent-soft photo-compare-btn" data-act="photoCompare">前后对比 · 第一张和最新一张</button>' : '') +
      '<p class="profile-note">照片按拍摄时间自动标注日期，只保存在本机，不会进入数据备份或 ChatGPT 同步。' +
      (list.length ? '共 ' + list.length + ' 张' + (spanText(list) ? '，' + spanText(list) : '') + '。' : '') + '</p></section>';
    if (!list.length) {
      return html + '<section class="card photo-empty"><div class="photo-empty-icon">' +
        '<svg width="34" height="34" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="5" width="18" height="14" rx="3"/><circle cx="9" cy="10" r="1.6"/><path d="M21 16l-5-5-8 8"/></svg></div>' +
        '<b>还没有照片</b><span>定期在同一位置、同样光线下拍一张，翻看时更容易看出变化。</span></section></div>';
    }
    const months = new Map();
    for (const p of list.slice().reverse()) {
      const d = new Date(p.takenAt);
      const key = d.getFullYear() + '年' + (d.getMonth() + 1) + '月';
      if (!months.has(key)) months.set(key, []);
      months.get(key).push(p);
    }
    for (const [month, items] of months) {
      html += '<section class="photo-month"><div class="photo-month-head"><h2>' + month + '</h2><span>' + items.length + ' 张</span></div>' +
        '<div class="photo-grid">' + items.map(p =>
          '<button type="button" class="photo-cell" data-act="photoOpen" data-id="' + esc(p.id) + '" aria-label="' + esc(dateText(p.takenAt)) + '">' +
          '<img loading="lazy" decoding="async" alt="" src="' + thumb(p) + '">' +
          '<span class="photo-day">' + new Date(p.takenAt).getDate() + '日</span></button>').join('') + '</div></section>';
    }
    return html + '</div>';
  }

  // ---------------------------------------------------------------- stacked viewer

  function current(list) { return list[state.index]; }

  function headHtml(list) {
    const p = current(list);
    if (!p) return '';
    const d = new Date(p.takenAt);
    return '<div class="pv-date"><b>' + dateText(p.takenAt) + '</b><span>' + WEEKDAY[d.getDay()] + ' · ' +
      String(d.getHours()).padStart(2, '0') + ':' + String(d.getMinutes()).padStart(2, '0') + ' · ' +
      (state.index + 1) + ' / ' + list.length + ' · ' + sinceText(list[state.index - 1], p) + '</span></div>';
  }

  function shell() {
    viewerEl.innerHTML =
      '<div class="pv-top"><button type="button" class="icon-btn pv-btn" data-act="photoClose" aria-label="关闭">✕</button>' +
      '<div class="pv-head"></div>' +
      '<button type="button" class="icon-btn pv-btn" data-act="photoCompareHere" aria-label="和另一张对比">' +
      '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><rect x="3" y="5" width="18" height="14" rx="2"/><path d="M12 3v18"/></svg></button>' +
      '<button type="button" class="icon-btn pv-btn" data-act="photoDelete" aria-label="删除这张照片">' +
      '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M4 7h16M10 11v6M14 11v6M6 7l1 13h10l1-13M9 7V4h6v3"/></svg></button></div>' +
      '<div class="pv-stage"></div>' +
      '<div class="pv-bottom"><button type="button" class="btn pv-nav" data-act="photoNext">‹ 更新</button>' +
      '<div class="pv-track"><i></i></div>' +
      '<button type="button" class="btn pv-nav" data-act="photoPrev">更早 ›</button></div>' +
      '<div class="pv-confirm" hidden><span>删除这张照片？删除后无法恢复。</span>' +
      '<button type="button" class="btn btn-sm" data-act="photoKeep">取消</button>' +
      '<button type="button" class="btn btn-sm btn-danger" data-act="photoConfirmDelete">删除</button></div>';
    const stage = viewerEl.querySelector('.pv-stage');
    stage.addEventListener('pointerdown', dragStart);
    stage.addEventListener('pointermove', dragMove);
    stage.addEventListener('pointerup', dragEnd);
    stage.addEventListener('pointercancel', dragEnd);
  }

  function cardHtml(p) {
    const portrait = p.h && p.w ? p.h / p.w >= 1.15 : true;
    const d = new Date(p.takenAt);
    return '<div class="pv-card-date"><b>' + (d.getMonth() + 1) + '月' + d.getDate() + '日</b><span>' + d.getFullYear() + '</span></div>' +
      '<div class="pv-photo' + (portrait ? '' : ' fit') + '"><img alt="' + esc(dateText(p.takenAt)) + '" decoding="async" src="' + full(p) + '"></div>';
  }

  function role(depth) {
    if (depth === 0) return 'top';
    return (depth > 0 ? 'newer' : 'older') + Math.min(3, Math.abs(depth));
  }

  /**
   * Keeps one element per photo near the current one and moves it between roles, so CSS transitions
   * animate every change: the front card slides to its side of the stack and the next one comes forward.
   */
  function layout() {
    const list = photos();
    if (!list.length) { close(); return; }
    const found = list.findIndex(p => p.id === state.id);
    state.index = found >= 0 ? found : Math.max(0, Math.min(state.index, list.length - 1));
    state.id = list[state.index].id;
    const stage = viewerEl.querySelector('.pv-stage');
    const wanted = new Map();
    for (let i = Math.max(0, state.index - 3); i <= Math.min(list.length - 1, state.index + 3); i++) wanted.set(list[i].id, i);
    stage.querySelectorAll('.pv-card').forEach(el => { if (!wanted.has(el.dataset.id)) el.remove(); });
    for (const [id, i] of wanted) {
      let el = stage.querySelector('.pv-card[data-id="' + CSS.escape(id) + '"]');
      if (!el) {
        el = document.createElement('div');
        el.className = 'pv-card';
        el.dataset.id = id;
        el.innerHTML = cardHtml(list[i]);
        // A new card starts at the far end of its side, so it fades in from there instead of popping up.
        el.dataset.role = i < state.index ? 'older3' : 'newer3';
        stage.appendChild(el);
        void el.offsetWidth;
      }
      const depth = i - state.index;
      el.dataset.role = role(depth);
      el.style.zIndex = String(30 - Math.abs(depth));
      el.style.transform = '';
      el.style.opacity = '';
      el.classList.remove('dragging');
    }
    viewerEl.querySelector('.pv-head').innerHTML = headHtml(list);
    viewerEl.querySelector('[data-act="photoPrev"]').disabled = state.index === 0;
    viewerEl.querySelector('[data-act="photoNext"]').disabled = state.index === list.length - 1;
    // The track reads like the stack: newest at the left end, earliest at the right.
    viewerEl.querySelector('.pv-track i').style.width = (list.length > 1 ? (list.length - 1 - state.index) / (list.length - 1) * 100 : 0) + '%';
    viewerEl.querySelector('.pv-confirm').hidden = !state.confirm;
  }

  function open(id) {
    const list = photos();
    const i = list.findIndex(p => p.id === id);
    if (i < 0) return;
    state.open = true;
    state.id = id;
    state.index = i;
    state.confirm = false;
    shell();
    viewerEl.classList.remove('hidden');
    viewerEl.setAttribute('aria-hidden', 'false');
    layout();
  }

  function close() {
    state.open = false;
    state.compare = null;
    state.confirm = false;
    state.drag = null;
    viewerEl.classList.add('hidden');
    viewerEl.setAttribute('aria-hidden', 'true');
    viewerEl.innerHTML = '';
  }

  function step(delta) {
    const list = photos();
    const next = state.index + delta;
    if (next < 0 || next >= list.length) { bounce(delta); return; }
    state.index = next;
    state.id = list[next].id;
    state.confirm = false;
    layout();
  }

  function bounce(delta) {
    const top = viewerEl.querySelector('.pv-card[data-role="top"]');
    if (!top) return;
    top.classList.remove('bounce-left', 'bounce-right');
    void top.offsetWidth;
    top.classList.add(delta > 0 ? 'bounce-right' : 'bounce-left');
  }

  // ---------------------------------------------------------------- before / after

  /**
   * Two photos over each other with a divider to drag (滑动), or side by side (并排). `a` is the earlier one.
   * Thumbnail rows below pick each side; the divider position is kept while photos change.
   */
  function compare(aId, bId) {
    const list = photos();
    if (list.length < 2) return;
    let a = list.findIndex(p => p.id === aId), b = list.findIndex(p => p.id === bId);
    if (a < 0) a = 0;
    if (b < 0 || b === a) b = a === list.length - 1 ? 0 : list.length - 1;
    if (a > b) [a, b] = [b, a];
    state.compare = { a: list[a].id, b: list[b].id, mode: state.compare ? state.compare.mode : 'slide', pos: state.compare ? state.compare.pos : 50 };
    state.open = true;
    state.confirm = false;
    viewerEl.classList.remove('hidden');
    viewerEl.setAttribute('aria-hidden', 'false');
    paintCompare();
  }

  function paintCompare() {
    const list = photos(), c = state.compare;
    const A = list.find(p => p.id === c.a), B = list.find(p => p.id === c.b);
    if (!A || !B) { if (list.length >= 2) compare('', ''); else close(); return; }
    const days = Math.round((startOfDay(B.takenAt) - startOfDay(A.takenAt)) / DAY);
    const short = p => { const d = new Date(p.takenAt); return d.getFullYear() + '.' + (d.getMonth() + 1) + '.' + d.getDate(); };
    const img = (p, cls) => '<img class="' + cls + '" alt="' + esc(dateText(p.takenAt)) + '" decoding="async" src="' + full(p) + '">';
    const strip = (side, chosen) => '<div class="pc-strip" role="group" aria-label="' + (side === 'a' ? '之前' : '之后') + '"><b>' + (side === 'a' ? '之前' : '之后') + '</b><div>' +
      list.map(p => '<button type="button" class="pc-thumb' + (p.id === chosen ? ' on' : '') + '" data-act="photoSide" data-side="' + side + '" data-id="' + esc(p.id) + '">' +
        '<img loading="lazy" alt="' + esc(dateText(p.takenAt)) + '" src="' + thumb(p) + '"><span>' + (new Date(p.takenAt).getMonth() + 1) + '/' + new Date(p.takenAt).getDate() + '</span></button>').join('') + '</div></div>';
    viewerEl.innerHTML =
      '<div class="pv-top"><button type="button" class="icon-btn pv-btn" data-act="photoClose" aria-label="关闭">✕</button>' +
      '<div class="pv-head"><div class="pv-date"><b>前后对比</b><span>' + short(A) + ' → ' + short(B) + ' · ' + (days > 0 ? '相隔 ' + days + ' 天' : '同一天') + '</span></div></div>' +
      '<span class="pv-btn pc-gap"></span></div>' +
      '<div class="pc-seg ins-seg">' + [['slide', '滑动对比'], ['side', '并排']].map(([k, l]) =>
        '<button type="button" class="ins-seg-btn' + (c.mode === k ? ' on' : '') + '" data-act="photoMode" data-mode="' + k + '">' + l + '</button>').join('') + '</div>' +
      (c.mode === 'slide'
        ? '<div class="pc-stage pc-slide" style="--pos:' + c.pos + '%">' + img(B, 'pc-after') + '<div class="pc-before">' + img(A, '') + '</div>' +
          '<div class="pc-line"><i></i></div><span class="pc-tag pc-tag-a">之前 ' + short(A) + '</span><span class="pc-tag pc-tag-b">之后 ' + short(B) + '</span></div>'
        : '<div class="pc-stage pc-side"><figure>' + img(A, '') + '<figcaption>之前 ' + short(A) + '</figcaption></figure>' +
          '<figure>' + img(B, '') + '<figcaption>之后 ' + short(B) + '</figcaption></figure></div>') +
      '<div class="pc-pick">' + strip('a', c.a) + strip('b', c.b) + '</div>';
    const stage = viewerEl.querySelector('.pc-slide');
    if (stage) {
      const move = ev => {
        const r = stage.getBoundingClientRect();
        c.pos = Math.max(0, Math.min(100, Math.round((ev.clientX - r.left) / r.width * 100)));
        stage.style.setProperty('--pos', c.pos + '%');
      };
      stage.addEventListener('pointerdown', ev => { stage.setPointerCapture?.(ev.pointerId); stage.dataset.drag = '1'; move(ev); });
      stage.addEventListener('pointermove', ev => { if (stage.dataset.drag) move(ev); });
      const end = () => { delete stage.dataset.drag; };
      stage.addEventListener('pointerup', end);
      stage.addEventListener('pointercancel', end);
    }
    for (const side of ['a', 'b']) viewerEl.querySelector('.pc-thumb.on[data-side="' + side + '"]')?.scrollIntoView({ block: 'nearest', inline: 'center' });
  }

  // ---------------------------------------------------------------- swipe

  function dragStart(ev) {
    const top = ev.target.closest('.pv-card[data-role="top"]');
    if (!top || state.confirm) return;
    state.drag = { el: top, x: ev.clientX, y: ev.clientY, dx: 0, id: ev.pointerId, horizontal: null };
    try { top.setPointerCapture(ev.pointerId); } catch (ignored) { /* The pointer already ended. */ }
  }

  function dragMove(ev) {
    const d = state.drag;
    if (!d || ev.pointerId !== d.id) return;
    const dx = ev.clientX - d.x, dy = ev.clientY - d.y;
    if (d.horizontal === null && Math.abs(dx) + Math.abs(dy) > 8) d.horizontal = Math.abs(dx) > Math.abs(dy);
    if (!d.horizontal) return;
    d.dx = dx;
    d.el.classList.add('dragging');
    d.el.style.transform = 'translateX(' + dx + 'px)';
    d.el.style.opacity = String(Math.max(0.4, 1 - Math.abs(dx) / 500));
  }

  function dragEnd(ev) {
    const d = state.drag;
    if (!d || ev.pointerId !== d.id) return;
    state.drag = null;
    d.el.classList.remove('dragging');
    d.el.style.transform = '';
    d.el.style.opacity = '';
    // Dragging right pulls in the newer photo waiting on the left; dragging left, the earlier one.
    if (d.dx >= SWIPE) step(1);
    else if (d.dx <= -SWIPE) step(-1);
  }

  // ---------------------------------------------------------------- shell hooks

  function handle(act, btn) {
    switch (act) {
      case 'photoTake': ctx.bridge('takePhoto'); return;
      case 'photoPick': ctx.bridge('pickPhotos'); return;
      case 'photoOpen': open(btn.dataset.id); return;
      case 'photoClose': close(); return;
      case 'photoCompare': { const list = photos(); compare(list[0]?.id, list[list.length - 1]?.id); return; }
      case 'photoCompareHere': {
        // From the stack: the photo in front against the first one (or the latest, when the front one is the first).
        const list = photos(), p = current(list);
        if (!p || list.length < 2) return;
        compare(state.index ? list[0].id : p.id, state.index ? p.id : list[list.length - 1].id);
        return;
      }
      case 'photoMode': state.compare.mode = btn.dataset.mode; paintCompare(); return;
      case 'photoSide': {
        const c = state.compare, other = btn.dataset.side === 'a' ? c.b : c.a;
        if (btn.dataset.id === other) return;
        if (btn.dataset.side === 'a') compare(btn.dataset.id, c.b); else compare(c.a, btn.dataset.id);
        return;
      }
      case 'photoPrev': step(-1); return;
      case 'photoNext': step(1); return;
      case 'photoDelete': state.confirm = true; layout(); return;
      case 'photoKeep': state.confirm = false; layout(); return;
      case 'photoConfirmDelete': {
        const list = photos();
        const p = current(list);
        state.confirm = false;
        if (!p) return;
        // Show the neighbour at once; the native list confirms the deletion in the next frame.
        const neighbour = list[state.index + 1] || list[state.index - 1];
        ctx.model().photos = (ctx.model().photos || []).filter(x => x.id !== p.id);
        ctx.bridge('deletePhoto', { id: p.id });
        if (!neighbour) { close(); ctx.render(); return; }
        state.id = neighbour.id;
        layout();
        ctx.render();
        return;
      }
      default:
    }
  }

  /** Called after every model update: the viewer follows additions and deletions. */
  function sync() {
    if (!state.open) return;
    if (state.compare) {
      const sig = 'c' + photos().map(p => p.id).join(',');
      if (sig !== state.sig) { state.sig = sig; paintCompare(); }
      return;
    }
    const sig = photos().map(p => p.id).join(',');
    if (sig === state.sig) return;
    state.sig = sig;
    layout();
  }

  function back() {
    if (!state.open) return false;
    if (state.compare) { close(); return true; }
    if (state.confirm) { state.confirm = false; layout(); return true; }
    close();
    return true;
  }

  window.LaiyingdePhotos = {
    init(c) { ctx = c; },
    pageHtml, handle, sync, back, close,
    isOpen: () => state.open,
    count: () => photos().length,
  };
})();
