'use strict';
// Generated from themes/themes.json via scripts/sync-themes.mjs.
// The saved choice is a preference: "auto" follows the system's light or dark mode, or one theme id.

(function () {
  const STORAGE_KEY = 'laiyingde.theme';
  const DEFAULT_ID = "light";
  const AUTO = 'auto';

  const LIST = [
    {
      id: "light",
      name: "浅色",
      sub: "暖灰底 · 白卡片",
      bg: "#F2F1EE",
      card: "#FFFFFF",
      ink: "#17181C",
      accent: "#2F5BD3",
      rest: "#5B3FC2"
    },
    {
      id: "dark",
      name: "深色",
      sub: "近黑底 · 深灰卡片",
      bg: "#0E0F11",
      card: "#18191C",
      ink: "#F2F2F4",
      accent: "#7C9DFF",
      rest: "#A88BFF"
    }
  ];

  const BY_ID = Object.create(null);
  for (let i = 0; i < LIST.length; i++) BY_ID[LIST[i].id] = LIST[i];
  let night = null;

  /** A saved preference: a theme id, or "auto" for anything else (including retired theme ids). */
  function preference(id) {
    return id && BY_ID[id] ? id : AUTO;
  }

  function systemDark() {
    if (night !== null) return night;
    try { return matchMedia('(prefers-color-scheme: dark)').matches; } catch (ignored) { return false; }
  }

  /** The theme shown now. Android reports the system mode; browsers and previews fall back to the media query. */
  function resolve(id) {
    const pref = preference(id);
    if (pref !== AUTO) return pref;
    return systemDark() && BY_ID.dark ? 'dark' : (BY_ID.light ? 'light' : DEFAULT_ID);
  }

  function normalize(id) { return preference(id); }

  function find(id) {
    return BY_ID[resolve(id)];
  }

  function setNight(value) {
    night = typeof value === 'boolean' ? value : null;
  }

  function apply(id) {
    const pref = preference(id);
    const shown = resolve(pref);
    if (shown === DEFAULT_ID) document.documentElement.removeAttribute('data-theme');
    else document.documentElement.setAttribute('data-theme', shown);
    try { localStorage.setItem(STORAGE_KEY, pref); } catch (ignored) {}
    return pref;
  }

  function label(id) {
    const pref = preference(id);
    return pref === AUTO ? '跟随系统' : BY_ID[pref].name;
  }

  function swatchBadge(id) {
    const t = find(id);
    return '<span class="theme-dot-pair">' +
      '<span class="theme-dot-swatch" style="background:' + t.bg + ';"></span>' +
      '<span class="theme-dot-swatch" style="background:' + t.accent + ';"></span>' +
    '</span>' + label(id);
  }

  function preview(t) {
    return '<div class="theme-preview" style="background:' + t.bg + ';">' +
      '<span class="theme-preview-card" style="background:' + t.card + ';"><i style="background:' + t.ink + ';"></i></span>' +
      '<span class="theme-preview-pills"><i style="background:' + t.accent + ';"></i><i style="background:' + t.rest + ';"></i></span>' +
    '</div>';
  }

  function card(id, name, sub, body, active) {
    return '<button type="button" class="theme-card' + (active ? ' active' : '') + '" data-act="chooseTheme" data-theme="' + id + '" aria-pressed="' + active + '">' +
      body +
      '<div class="theme-meta">' +
        '<div><div class="theme-name">' + name + '</div><div class="theme-sub">' + sub + '</div></div>' +
        (active ? '<span class="theme-check">✓</span>' : '') +
      '</div>' +
    '</button>';
  }

  function sheetHtml(currentId) {
    const pref = preference(currentId);
    const split = '<div class="theme-split">' + LIST.map(preview).join('') + '</div>';
    const cards = card(AUTO, '跟随系统', '白天浅色，夜间深色', split, pref === AUTO) +
      LIST.map(t => card(t.id, t.name, t.sub, preview(t), pref === t.id)).join('');
    return (
      '<div class="overlay-backdrop" data-act="closeOverlay"></div>' +
      '<div class="sheet">' +
        '<div class="sheet-handle"></div>' +
        '<div class="sheet-head">' +
          '<div><h3 class="sheet-title">外观</h3><div class="page-sub">手机界面、通知栏休息条与手表配色一起生效</div></div>' +
          '<button type="button" class="icon-btn" data-act="closeOverlay">✕</button>' +
        '</div>' +
        '<div class="sheet-body"><div class="theme-grid">' + cards + '</div></div>' +
      '</div>'
    );
  }

  // Fast boot paint from the cached preference before native strengthUpdate arrives.
  try { apply(localStorage.getItem(STORAGE_KEY)); } catch (ignored) {}

  window.LaiyingdeThemes = { LIST, DEFAULT_ID, AUTO, preference, resolve, normalize, find, setNight, apply, label, swatchBadge, sheetHtml };
})();
