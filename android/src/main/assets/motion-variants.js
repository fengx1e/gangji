'use strict';

// The original index still counts exercises, not files. Extra media is optional,
// local to this build and never a part of the gym profile or workout history.
window.GangjiMotionVariants = (() => {
  const kinds = ['plate', 'pin'];

  function readManifest() {
    try {
      return window.LaiyingdeMotionVariants ?? JSON.parse(window.Strength?.motionVariants?.() || '{}');
    } catch (_) {
      return {};
    }
  }

  function create(keys, index, manifest = readManifest()) {
    const entries = new Map();
    // R4 files are immutable. Resolve the physical filename only at the media boundary.
    const aliases = window.LEGACY_EXERCISE_KEYS || {};
    const canonical = k => Object.hasOwn(aliases,k) ? aliases[k] : k;
    const files = new Map();
    for (const raw of keys) {
      if (!/^[a-z][a-z0-9_-]{0,63}$/.test(raw)) continue;
      const id = canonical(raw);
      if (!files.has(id) || id === raw) files.set(id,raw);
    }
    const has = key => files.has(canonical(key));
    if (index && manifest?.version === 1 && manifest.items && typeof manifest.items === 'object') {
      for (const [raw, item] of Object.entries(manifest.items)) {
        const key = canonical(raw);
        if (files.get(key) !== raw || !item) continue;
        const {station, primary, alternative} = item;
        // A stale manifest must never broaden a restricted equipment route.
        if (!kinds.includes(primary) || !kinds.includes(alternative) || primary === alternative) continue;
        if (!index.weighted.has(station) || index.needsType.has(key) ||
            !index.requirements.get(key)?.includes(station) || index.types(station).length !== 2) continue;
        entries.set(key, {station, primary, alternative});
      }
    }

    function select(key, gym) {
      key = canonical(key);
      const pair = entries.get(key);
      if (!pair) return '';
      const type = gym?.equipment?.includes(pair.station) && gym.loading?.[pair.station];
      return type === pair.alternative ? type : pair.primary;
    }

    function source(key, type) {
      if (!files.has(key)) return '';
      const pair = entries.get(key);
      const dir = pair && type === pair.alternative ? pair.alternative + '/' : '';
      return 'motions/' + dir + files.get(key) + '.webp';
    }

    function controls(key, gym) {
      const selected = select(key, gym);
      if (!selected) return '';
      return '<div class="ins-seg motion-choice" role="group" aria-label="切换演示机型">' +
        kinds.map(type => '<button type="button" data-act="motionType" data-kind="' + type +
          '" aria-pressed="' + (selected === type) + '" class="ins-seg-btn' +
          (selected === type ? ' on' : '') + '">' + index.styles[type] + '</button>').join('') + '</div>';
    }

    function switchPreview(button) {
      const stage = button.closest('.detail-stage');
      const image = stage?.querySelector('img[data-motion]');
      const key = image?.dataset.motion;
      const type = button.dataset.kind;
      if (!entries.has(key) || !kinds.includes(type)) return;
      const src = source(key, type);
      if (image.getAttribute('src') === src) return;
      image.src = src;
      for (const b of stage.querySelectorAll('[data-act="motionType"]')) {
        const selected = b.dataset.kind === type;
        b.classList.toggle('on', selected);
        b.setAttribute('aria-pressed', String(selected));
      }
    }

    function recover(event) {
      const image = event.target;
      const key = image?.dataset?.motion;
      if (!key || image.tagName !== 'IMG') return;
      const pair = entries.get(key);
      const fallback = source(key);
      const stage = image.closest('.detail-stage');
      const caption = stage?.querySelector('.motion-caption');
      stage?.querySelector('.motion-choice')?.remove();
      if (pair && image.getAttribute('src') !== fallback) {
        image.src = fallback;
        if (caption) caption.textContent = '该演示暂不可用，已显示' + index.styles[pair.primary] + '演示';
      } else {
        image.parentElement.classList.add('gif-empty');
        image.replaceWith('—');
        if (caption) caption.textContent = '演示暂不可用，可查看下方动作要领';
      }
    }
    return {has, select, source, controls, switchPreview, recover};
  }

  return {create};
})();
