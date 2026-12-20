'use strict';
/*
 * English interface. The page is written in Chinese; when the language is English this layer translates what is
 * shown: text nodes, placeholders, aria-labels and titles, as they are added or changed (a MutationObserver), so
 * no page script has to know about languages. Canvas images call GangjiLang.t() themselves.
 *
 * The table (i18n-en.js, keys from scripts/i18n-extract.mjs) holds Chinese with numbers written as #. A text is
 * looked up whole first; then against keys whose # stands for any value (a name, a date); then piece by piece
 * around separators ( · ，：…) and finally around spaces. Exercise names come from the exercise table's English
 * names. What has no English stays as it is: user content such as plan names and notes is never touched.
 * Android shares the table and the same rules (Lang.java) for toasts, notifications and widgets.
 */
(function (root) {
  const CJK = /[㐀-鿿]/;
  const NUM = /\d+(?:\.\d+)?/g;
  const PUNCT = { '：': ': ', '；': '; ', '。': '. ', '，': ', ', '、': ', ', '（': ' (', '）': ')', '！': '! ', '？': '? ', '「': '"', '」': '"', '《': '"', '》': '"' };
  // Coarse first, so a name with brackets in it, such as an exercise, is still found whole.
  const SPLIT = /(\s·\s|\s*\n\s*|[：；。，、！？]|\s\/\s|\s→\s|\s›|‹\s)/;
  const BRACKETS = /([（）「」《》])/;

  function create(table, names) {
    const exact = new Map(), cache = new Map();
    let wild = null;
    for (const [k, v] of Object.entries(table || {})) {
      exact.set(k, v);
      // Text that follows a separator in the source ("· 含 # 周周期") is also shown on its own.
      const bare = k.replace(/^[·，、]\s*/, '');
      if (bare !== k && bare && !(bare in table)) exact.set(bare, v.replace(/^[·,]\s*/, ''));
    }
    for (const [k, v] of Object.entries(names || {})) if (!exact.has(k)) exact.set(k, v);
    const fill = (value, args) => {
      if (/#\d/.test(value)) return value.replace(/#(\d)/g, (_, i) => args[+i - 1] ?? '');
      let i = 0;
      return value.replace(/#/g, () => args[i++] ?? '');
    };
    function whole(s) {
      if (exact.has(s) && !s.includes('#')) return exact.get(s);
      const nums = s.match(NUM) || [];
      const v = exact.get(s.replace(NUM, '#'));
      return v == null ? null : fill(v, nums);
    }
    // Keys with # standing for any text, longest literal first so the most specific key wins.
    function wildcard(s) {
      if (!wild) {
        wild = [];
        for (const [k, v] of exact) if (k.includes('#') && CJK.test(k)) {
          const lit = k.split('#').reduce((a, b) => (b.length > a.length ? b : a), '');
          if (k.replace(/[^\u3400-\u9fff]/g, '').length < 2) continue;
          wild.push({ lit, v, re: new RegExp('^' + k.split('#').map(p => p.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('(.+?)') + '$') });
        }
        wild.sort((a, b) => b.lit.length - a.lit.length);
      }
      for (const w of wild) {
        if (!s.includes(w.lit)) continue;
        const m = w.re.exec(s);
        if (m) return fill(w.v, m.slice(1).map(x => (CJK.test(x) ? t(x) : x)));
      }
      return null;
    }
    function pieces(s, re) {
      const parts = s.split(re);
      if (parts.length < 2) return null;
      let changed = false;
      const out = parts.map((p, i) => {
        if (i % 2) return PUNCT[p.trim()] ?? (/\n/.test(p) ? '\n' : p);
        if (!CJK.test(p)) return p;
        const v = t(p);
        if (v !== p) changed = true;
        return v;
      }).join('');
      return changed ? out.replace(/ {2,}/g, ' ').replace(/ ([,.;:!?)])/g, '$1') : null;
    }
    function t(text) {
      if (typeof text !== 'string' || !CJK.test(text)) return text;
      const hit = cache.get(text);
      if (hit != null) return hit;
      const lead = /^\s*/.exec(text)[0], tail = /\s*$/.exec(text)[0], s = text.trim();
      const out = whole(s) ?? wildcard(s) ?? pieces(s, SPLIT) ?? pieces(s, BRACKETS) ?? pieces(s, /( )/) ?? s;
      const result = lead + out + tail;
      if (cache.size > 5000) cache.clear();
      cache.set(text, result);
      return result;
    }
    return { t };
  }

  // ---- the page ----------------------------------------------------------------------------------------------------

  const ATTRS = ['placeholder', 'aria-label', 'title'];
  const SKIP = 'textarea,script,style,[contenteditable],[data-no-i18n],.review-preview';
  let lang = 'zh', engine = null, observer = null, booted = false;

  function namesFromCatalog() {
    const out = {};
    for (const x of [...(root.EXERCISE_LIST || []), ...(root.RETIRED_EXERCISES || [])]) if (x.en && x.n && !out[x.n]) out[x.n] = x.en;
    return out;
  }
  // Only writes what changed: a write is itself a mutation, and text with no English would come round forever.
  function attrs(el) {
    for (const a of ATTRS) {
      const v = el.getAttribute(a);
      if (v == null || !CJK.test(v)) continue;
      const next = engine.t(v);
      if (next !== v) el.setAttribute(a, next);
    }
  }
  function translateNode(node) {
    if (node.nodeType === 3) {
      const p = node.parentElement;
      if (!p || p.closest(SKIP) || !CJK.test(node.nodeValue)) return;
      const v = engine.t(node.nodeValue);
      if (v !== node.nodeValue) node.nodeValue = v;
      return;
    }
    if (node.nodeType !== 1 || node.closest(SKIP)) return;
    attrs(node);
    const walker = document.createTreeWalker(node, NodeFilter.SHOW_TEXT | NodeFilter.SHOW_ELEMENT);
    for (let n = walker.nextNode(); n; n = walker.nextNode()) {
      if (n.nodeType === 1) {
        if (n.matches(SKIP)) continue;
        attrs(n);
      } else translateNode(n);
    }
  }
  function start() {
    if (observer || !root.document) return;
    engine = engine || create(root.GANGJI_EN, namesFromCatalog());
    document.documentElement.lang = 'en';
    translateNode(document.body);
    observer = new MutationObserver(list => {
      for (const m of list) {
        if (m.type === 'characterData') translateNode(m.target);
        else if (m.type === 'attributes') translateNode(m.target);
        else m.addedNodes.forEach(translateNode);
      }
    });
    observer.observe(document.body, { subtree: true, childList: true, characterData: true, attributes: true, attributeFilter: ATTRS });
  }
  function stop() {
    if (!observer) return;
    observer.disconnect(); observer = null;
    document.documentElement.lang = 'zh-CN';
  }
  /** 'zh' | 'en' | 'auto' (the system language). Switching back to Chinese needs a redraw, which the next frame does. */
  function set(choice) {
    const next = (choice === 'auto' ? (/^zh/i.test(root.navigator?.language || 'zh') ? 'zh' : 'en') : choice) === 'en' ? 'en' : 'zh';
    try { root.localStorage?.setItem('gangji-lang', choice || 'zh'); } catch (ignored) { /* private mode */ }
    if (next === lang) return false;
    lang = next;
    if (lang === 'en') start();
    else { stop(); if (root.document && document.readyState === 'complete' && booted) root.location.reload(); }
    return true;
  }

  const api = {
    create, set,
    get lang() { return lang; },
    /** For canvas text and other strings that never reach the DOM. */
    t: s => (lang === 'en' ? (engine = engine || create(root.GANGJI_EN, namesFromCatalog())).t(s) : s),
  };
  root.GangjiLang = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  // Share images are drawn on canvas: text is translated where it is measured and drawn, so layouts stay consistent.
  const C2D = root.CanvasRenderingContext2D && root.CanvasRenderingContext2D.prototype;
  if (C2D) for (const name of ['fillText', 'strokeText', 'measureText']) {
    const original = C2D[name];
    C2D[name] = function (text, ...rest) { return original.call(this, lang === 'en' ? api.t(String(text)) : text, ...rest); };
  }
  // The last choice, so the first paint is already in the right language; the saved setting confirms it per frame.
  if (root.document) {
    let saved = 'zh';
    try { saved = root.localStorage?.getItem('gangji-lang') || 'zh'; } catch (ignored) { /* private mode */ }
    const go = () => { set(saved); booted = true; };
    if (document.body) go(); else document.addEventListener('DOMContentLoaded', go);
  }
})(typeof window !== 'undefined' ? window : globalThis);
