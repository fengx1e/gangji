'use strict';

// The phone rebuilds pages and sheets on selection. Retain only the previous
// position of the same control during a synchronous DOM replacement.
(function () {
  const tracks = '.tab-bar,.muscle-rail,.equip-index,.ins-seg,.inline-timer-modes,' +
    '.keypad-unit-seg,.replace-chips,.move-menu-opts,.custom-seg,.trend-filters,.rest-grid';
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const states = new Map();
  let drag = null;

  function rect(button) {
    return { x: button.offsetLeft, y: button.offsetTop, w: button.offsetWidth, h: button.offsetHeight };
  }

  function place(state, to, animate) {
    const { lens, bar } = state;
    let from = state.position;
    if (from && from.x === to.x && from.y === to.y && from.w === to.w && from.h === to.h && !lens.hidden) return;
    state.position = to;
    lens.hidden = false;
    if (state.motion) {
      // A quick second tap should start from the visible lens, not its old destination.
      if (animate && state.motion.playState === 'running') {
        const r = lens.getBoundingClientRect(), track = bar.getBoundingClientRect();
        from = { x: r.left - track.left - bar.clientLeft + bar.scrollLeft,
          y: r.top - track.top - bar.clientTop + bar.scrollTop, w: r.width, h: r.height };
      }
      state.motion.cancel();
      state.motion = null;
    }
    const end = 'translate3d(' + to.x + 'px,' + to.y + 'px,0)';
    Object.assign(lens.style, { width: to.w + 'px', height: to.h + 'px', transform: end });
    if (!animate || !from || reduced.matches || !lens.animate) return;
    const dx = from.x - to.x + (from.w - to.w) / 2;
    const dy = from.y - to.y + (from.h - to.h) / 2;
    const horizontal = Math.abs(dx) >= Math.abs(dy);
    // Stretch in the direction of travel, then settle without stretching text.
    function frame(t, sx, sy) {
      return { transform: 'translate3d(' + (to.x + dx * t) + 'px,' + (to.y + dy * t) + 'px,0) scale(' + sx + ',' + sy + ')' };
    }
    state.motion = lens.animate([
      frame(1, from.w / to.w, from.h / to.h),
      { ...frame(.48, horizontal ? 1.16 : .96, horizontal ? .96 : 1.16), offset: .38 },
      { ...frame(0, horizontal ? .97 : 1.02, horizontal ? 1.02 : .97), offset: .82 },
      { transform: end }
    ], { duration: state.bar.matches('.equip-index') ? 180 : 310, easing: 'cubic-bezier(.25,.72,.32,1)' });
  }

  function update(state, animate) {
    const { bar, lens } = state;
    if (!bar.offsetWidth || (drag?.state === state && drag.moved)) return;
    const active = bar.querySelector('button.active, button.on, button.btn-primary, button.btn-amber');
    if (!active) { lens.hidden = true; return; }
    const pos = rect(active);
    if (!pos.w || !pos.h) return;
    if (bar.matches('.muscle-rail')) {
      bar.classList.toggle('glass-scroll', bar.scrollHeight > bar.clientHeight + 1);
      bar.scrollTop = Math.max(pos.y + pos.h - bar.clientHeight + 3, Math.min(pos.y - 3, bar.scrollTop));
    }
    if (bar.matches('.replace-chips')) {
      bar.scrollLeft = Math.max(pos.x + pos.w - bar.clientWidth + 3, Math.min(pos.x - 3, bar.scrollLeft));
    }
    for (const button of bar.querySelectorAll('button')) {
      button.setAttribute('aria-pressed', String(button === active));
    }
    place(state, pos, animate);
  }

  const resize = window.ResizeObserver && new ResizeObserver(entries => {
    for (const { target } of entries) {
      const state = states.get(target);
      if (state) update(state, false);
    }
  });

  if (!resize) window.addEventListener('resize', () => states.forEach(state => update(state, false)));

  function mount(bar) {
    if (states.has(bar) || !bar.isConnected) return;
    const button = bar.querySelector('button');
    if (!button || (bar.matches('.trend-filters') && bar.childElementCount === 1)) return;
    const key = [bar.closest('#overlay') ? 'sheet' : 'page', bar.classList[0], button.dataset.act, bar.dataset.target].join('/');
    const previous = Array.from(states.values()).find(s => s.key === key && !s.bar.isConnected);
    const lens = document.createElement('span');
    lens.hidden = true;
    lens.className = 'glass-lens';
    lens.setAttribute('aria-hidden', 'true');
    bar.classList.add('glass-track');
    bar.append(lens);
    const state = { key, bar, lens, position: previous?.position };
    states.set(bar, state);
    if (previous) {
      bar.scrollLeft = previous.scrollLeft || 0;
      bar.scrollTop = previous.scrollTop || 0;
    }
    if (bar.matches('.replace-chips,.muscle-rail')) bar.addEventListener('scroll', () => {
      state.scrollLeft = bar.scrollLeft;
      state.scrollTop = bar.scrollTop;
    }, { passive: true });
    resize?.observe(bar);
    update(state, true);
  }

  const observer = new MutationObserver(changes => {
    const changed = new Set();
    let removed = false;
    for (const m of changes) {
      if (m.type === 'attributes') {
        const bar = m.target.parentElement;
        if (states.has(bar)) changed.add(bar);
        continue;
      }
      for (const node of m.addedNodes) {
        if (node.nodeType !== 1 || node.classList.contains('glass-lens')) continue;
        if (node.matches(tracks)) mount(node);
        node.querySelectorAll(tracks).forEach(mount);
      }
      if (!removed && m.removedNodes.length) removed = Array.from(m.removedNodes).some(n => n.nodeType === 1);
    }
    for (const bar of changed) if (bar.isConnected) update(states.get(bar), true);
    if (removed) for (const bar of states.keys()) {
      if (bar.isConnected) continue;
      resize?.unobserve(bar);
      states.delete(bar);
      if (drag?.state.bar === bar) drag = null;
    }
  });
  observer.observe(document.getElementById('app'), { childList: true, subtree: true, attributes: true, attributeFilter: ['class'] });
  document.querySelectorAll(tracks).forEach(mount);

  // Keep native scrolling for overflowing strips. The equipment index already
  // provides live vertical scrubbing through the phone's grouped-list logic.
  document.addEventListener('pointerdown', e => {
    if (!e.isPrimary || e.button !== 0) return;
    const bar = e.target.closest('.glass-track');
    const state = states.get(bar);
    if (!state || bar.matches('.equip-index,.glass-scroll,.replace-chips,.custom-seg,.rest-grid,.trend-filters')) return;
    drag = { state, id: e.pointerId, x: e.clientX, y: e.clientY, vertical: bar.matches('.muscle-rail') };
  });
  document.addEventListener('pointermove', e => {
    if (!drag || e.pointerId !== drag.id) return;
    const { state, vertical } = drag;
    const { bar } = state;
    const delta = vertical ? e.clientY - drag.y : e.clientX - drag.x;
    if (!drag.moved) {
      if (Math.abs(delta) < 6) return;
      drag.moved = true;
      if (document.contains(bar) && !bar.hasPointerCapture(e.pointerId)) bar.setPointerCapture(e.pointerId);
      bar.classList.add('glass-dragging');
    }
    const bounds = bar.getBoundingClientRect();
    const pointer = vertical ? e.clientY - bounds.top - bar.clientTop : e.clientX - bounds.left - bar.clientLeft;
    const axis = vertical ? 'y' : 'x', size = vertical ? 'h' : 'w';
    const buttons = Array.from(bar.querySelectorAll('button'));
    const next = buttons.find(btn => {
      const r = rect(btn);
      return pointer <= r[axis] + r[size] + 1;
    }) || buttons[buttons.length - 1];
    if (next !== drag.over) {
      drag.over?.classList.remove('glass-hover');
      next.classList.add('glass-hover');
      drag.over = next;
    }
    const pos = rect(next);
    const extent = vertical ? bar.clientHeight : bar.clientWidth;
    pos[axis] = Math.max(3, Math.min(extent - pos[size] - 3, pointer - pos[size] / 2));
    if (!reduced.matches) place(state, pos, false);
  });
  function finish(e) {
    if (!drag || e.pointerId !== drag.id) return;
    const { state, over } = drag;
    drag = null;
    if (!over) return;
    state.bar.classList.remove('glass-dragging');
    over.classList.remove('glass-hover');
    if (e.type === 'pointerup' && !over.matches('.on,.active')) over.click();
    if (state.bar.isConnected) update(state, true);
  }
  document.addEventListener('pointerup', finish);
  document.addEventListener('pointercancel', finish);
  // Touch transfers implicit capture from the icon to the track on the first move.
  document.addEventListener('lostpointercapture', e => {
    if (e.target === drag?.state.bar) finish(e);
  });
})();
