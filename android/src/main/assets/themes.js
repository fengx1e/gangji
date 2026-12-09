'use strict';
// Generated from themes/themes.json via scripts/sync-themes.mjs.

(function () {
  const STORAGE_KEY = 'gangji.theme';
  const DEFAULT_ID = "volt";

  const LIST = [
    {
      id: "volt",
      name: "暗夜电光",
      sub: "经典默认 · 纯黑荧光绿",
      bg: "#050608",
      ambient: "none",
      card: "#12151B",
      ink: "#F5F7FA",
      accent: "#C8FF2E",
      rest: "#FF9F0A"
    },
    {
      id: "warm-latte",
      name: "暖木拿铁",
      sub: "奶霜燕麦 · 焦糖棕",
      bg: "#F3EEE6",
      ambient: "radial-gradient(circle at 86% 0%, rgba(140, 94, 42, 0.09), transparent 56%)",
      card: "#FBF9F5",
      ink: "#2C241E",
      accent: "#6B442A",
      rest: "#8C5E2A"
    },
    {
      id: "celadon-rain",
      name: "青瓷微雨",
      sub: "淡青瓷 · 黛绿青蓝",
      bg: "#EBF1EF",
      ambient: "radial-gradient(circle at 86% 0%, rgba(38, 92, 82, 0.08), transparent 56%)",
      card: "#F9FCFB",
      ink: "#1C2B28",
      accent: "#265C52",
      rest: "#2F5D73"
    },
    {
      id: "classic-navy",
      name: "学院墨蓝",
      sub: "象牙纸白 · 海军蓝金",
      bg: "#F6F4EE",
      ambient: "radial-gradient(circle at 88% 0%, rgba(29, 59, 99, 0.07), transparent 56%)",
      card: "#FFFFFF",
      ink: "#1B2432",
      accent: "#1D3B63",
      rest: "#8F5D1E"
    },
    {
      id: "cloud-lilac",
      name: "雾霭紫丁",
      sub: "柔雾淡紫 · 深鸢尾",
      bg: "#F1EFF6",
      ambient: "radial-gradient(circle at 86% 0%, rgba(79, 61, 138, 0.08), transparent 56%)",
      card: "#FAF9FD",
      ink: "#221E2E",
      accent: "#4F3D8A",
      rest: "#8A4B6C"
    },
    {
      id: "darkroom",
      name: "徕卡暗房",
      sub: "极简黑白灰 · 朱砂红",
      bg: "#101012",
      ambient: "none",
      card: "#1A1A1D",
      ink: "#F4F4F6",
      accent: "#F2F2F4",
      rest: "#FF6257"
    },
    {
      id: "deep-lagoon",
      name: "深海极光",
      sub: "深海蓝绿 · 湖水青",
      bg: "#0D1B22",
      ambient: "radial-gradient(circle at 82% 0%, rgba(105, 203, 203, 0.14), transparent 56%)",
      card: "#152831",
      ink: "#EDF6F8",
      accent: "#69CBCB",
      rest: "#8AC0F0"
    },
    {
      id: "sunset-glow",
      name: "晚霞微醺",
      sub: "暮紫暖灰 · 珊瑚杏",
      bg: "#1C161D",
      ambient: "radial-gradient(circle at 84% 0%, rgba(242, 162, 133, 0.16), transparent 56%)",
      card: "#28202A",
      ink: "#F8F2F4",
      accent: "#F2A285",
      rest: "#F0C47A"
    },
    {
      id: "cashmere",
      name: "羊绒灰金",
      sub: "暖羊绒褐 · 香槟金",
      bg: "#1B1917",
      ambient: "radial-gradient(circle at 84% 0%, rgba(216, 188, 142, 0.12), transparent 56%)",
      card: "#262320",
      ink: "#F5F1EC",
      accent: "#D8BC8E",
      rest: "#DC9B78"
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
    const cards = LIST.map((t, idx) => {
      const isCur = t.id === activeId;
      const isFull = LIST.length % 2 === 1 && idx === 0;
      const previewBg = t.ambient && t.ambient !== 'none' ? t.ambient + ', ' + t.bg : t.bg;
      return (
        '<button type="button" class="theme-card' + (isCur ? ' active' : '') + (isFull ? ' is-full' : '') + '" data-act="chooseTheme" data-theme="' + t.id + '" aria-pressed="' + isCur + '">' +
          '<div class="theme-preview" style="background:' + previewBg + ';">' +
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
