'use strict';
// Generated from themes/themes.json via scripts/sync-themes.mjs.

(function () {
  const STORAGE_KEY = 'gangji.theme';
  const DEFAULT_ID = "volt";

  const LIST = [
    {
      id: "volt",
      name: "暗夜电光",
      sub: "经典纯黑 · 荧光绿",
      bg: "#050608",
      card: "#12151B",
      ink: "#F5F7FA",
      accent: "#C8FF2E",
      rest: "#FF9F0A"
    },
    {
      id: "titanium",
      name: "钛金极光",
      sub: "钛灰黑 · 国际橙",
      bg: "#090B0E",
      card: "#14171D",
      ink: "#F5F7FA",
      accent: "#FF5E1A",
      rest: "#38BDF8"
    },
    {
      id: "cobalt",
      name: "深海钴蓝",
      sub: "午夜蓝 · 电光钴",
      bg: "#060912",
      card: "#101626",
      ink: "#F1F5FF",
      accent: "#4F9CFF",
      rest: "#F59E0B"
    },
    {
      id: "emerald",
      name: "墨玉松绿",
      sub: "深松墨 · 冷翡翠",
      bg: "#050A08",
      card: "#0F1915",
      ink: "#EFFBF5",
      accent: "#34D399",
      rest: "#FB923C"
    },
    {
      id: "crimson",
      name: "熔岩绯红",
      sub: "碳黑 · 竞技绯红",
      bg: "#080607",
      card: "#161113",
      ink: "#FAF4F5",
      accent: "#FF3B5C",
      rest: "#FFB020"
    },
    {
      id: "ceramic",
      name: "陶瓷晨白",
      sub: "浅色瓷白 · 宝石蓝",
      bg: "#F4F5F7",
      card: "#FFFFFF",
      ink: "#111827",
      accent: "#0958D9",
      rest: "#C2410C"
    }
  ];

  const BY_ID = Object.create(null);
  for (let i = 0; i < LIST.length; i++) BY_ID[LIST[i].id] = LIST[i];

  function normalize(id) {
    return id && BY_ID[id] ? id : DEFAULT_ID;
  }

  function find(id) {
    return BY_ID[normalize(id)];
  }

  function apply(id) {
    const valid = normalize(id);
    if (valid === DEFAULT_ID) {
      document.documentElement.removeAttribute('data-theme');
    } else {
      document.documentElement.setAttribute('data-theme', valid);
    }
    try { localStorage.setItem(STORAGE_KEY, valid); } catch (ignored) {}
    return valid;
  }

  function label(id) {
    return find(id).name;
  }

  function swatchBadge(id) {
    const t = find(id);
    return '<span class="theme-dot-pair">' +
      '<span class="theme-dot-swatch" style="background:' + t.accent + ';"></span>' +
      '<span class="theme-dot-swatch" style="background:' + t.rest + ';"></span>' +
    '</span>' + t.name;
  }

  function sheetHtml(currentId) {
    const activeId = normalize(currentId);
    const cards = LIST.map(t => {
      const isCur = t.id === activeId;
      return (
        '<button type="button" class="theme-card' + (isCur ? ' active' : '') + '" data-act="chooseTheme" data-theme="' + t.id + '" aria-pressed="' + isCur + '">' +
          '<div class="theme-preview" style="background:' + t.bg + ';">' +
            '<div class="theme-preview-top">' +
              '<span class="theme-preview-bar" style="background:' + t.ink + ';"></span>' +
              '<span style="width:14px;height:7px;border-radius:999px;background:' + t.card + ';border:1px solid rgba(127,127,127,0.3);"></span>' +
            '</div>' +
            '<div class="theme-preview-pills">' +
              '<span class="theme-pill-primary" style="background:' + t.accent + ';"></span>' +
              '<span class="theme-pill-rest" style="background:' + t.rest + ';"></span>' +
            '</div>' +
          '</div>' +
          '<div class="theme-meta">' +
            '<div><div class="theme-name">' + t.name + '</div><div class="theme-sub">' + t.sub + '</div></div>' +
            (isCur ? '<span class="theme-check">✓</span>' : '') +
          '</div>' +
        '</button>'
      );
    }).join('');
    return (
      '<div class="overlay-backdrop" data-act="closeOverlay"></div>' +
      '<div class="sheet">' +
        '<div class="sheet-handle"></div>' +
        '<div class="sheet-head">' +
          '<div><h3 class="sheet-title">界面主题</h3><div class="page-sub">手机界面、通知栏休息条与手表配色同步生效</div></div>' +
          '<button type="button" class="icon-btn" data-act="closeOverlay">✕</button>' +
        '</div>' +
        '<div class="sheet-body"><div class="theme-grid">' + cards + '</div></div>' +
      '</div>'
    );
  }

  // Fast boot paint from cached theme before native strengthUpdate arrives
  try {
    const cached = localStorage.getItem(STORAGE_KEY);
    if (cached && BY_ID[cached]) apply(cached);
  } catch (ignored) {}

  window.GangjiThemes = { LIST, DEFAULT_ID, normalize, find, apply, label, swatchBadge, sheetHtml };
})();
