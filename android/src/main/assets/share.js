'use strict';

/**
 * Plans shared as text: a readable summary for the chat app, then one line the app reads back.
 *   GANGJI-PLAN-1:<base64url of UTF-8 JSON>
 * JSON: {n: name, r: rest seconds, m: [[key, name, [[weight×10, reps(, type)], …]], …], c: [[key, name, part, equipment], …]}
 * `c` carries the sender's own exercises the plan uses, so they appear in the receiver's library.
 * Also the key for those exercises: "cx_" + FNV-1a of the loose name, the same as the ChatGPT plugin.
 * Loaded by phone.html as window.GangjiShare and by node tests through module.exports.
 */
(function (root) {
  const MARK = 'GANGJI-PLAN-1:';
  const PATTERN = /GANGJI-PLAN-1:([A-Za-z0-9_-]{8,60000})/;
  const KEY = /^[a-z][a-z0-9_-]{0,23}$/;
  const CUSTOM_KEY = /^cx_[0-9a-f]{8}$/;
  const PARTS = ['胸部', '背部', '下肢', '肩部', '手臂', '核心', '有氧'];
  const EQUIPS = ['杠铃', '哑铃', '绳索', '固定器械', '自重', '其他'];
  const TYPES = ['warmup', 'drop', 'failure'];
  const MAX_MOVES = 24, MAX_SETS = 30;

  function loose(name) {
    return String(name).trim().normalize('NFKC').toLowerCase().replace(/\s+/g, '')
      .replace(/v\.?\d+$/, '').replace(/[()（）\[\]【】{}<>《》_\-－—·・,，.。、/\\|:：;；'"“”‘’!！?？+＋*×]/g, '');
  }

  function customKey(name) {
    let hash = 0x811c9dc5;
    for (const ch of loose(name)) { hash ^= ch.codePointAt(0); hash = Math.imul(hash, 0x01000193) >>> 0; }
    return 'cx_' + hash.toString(16).padStart(8, '0');
  }

  function toBase64Url(text) {
    const bytes = new TextEncoder().encode(text);
    let binary = '';
    for (let i = 0; i < bytes.length; i++) binary += String.fromCharCode(bytes[i]);
    return btoa(binary).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
  }

  function fromBase64Url(text) {
    const binary = atob(text.replace(/-/g, '+').replace(/_/g, '/'));
    const bytes = new Uint8Array(binary.length);
    for (let i = 0; i < binary.length; i++) bytes[i] = binary.charCodeAt(i);
    return new TextDecoder('utf-8', { fatal: true }).decode(bytes);
  }

  function kgText(tenths) {
    const v = tenths / 10;
    return Number.isInteger(v) ? String(v) : v.toFixed(1);
  }

  /** One line per exercise: name, then sets as "4×10 60kg" when they are all the same. */
  function moveLine(move) {
    const work = move.sets.filter(s => s[4] !== 'warmup');
    const rows = work.length ? work : move.sets;
    const same = rows.every(s => s[1] === rows[0][1] && s[2] === rows[0][2]);
    const sets = same
      ? rows.length + '×' + rows[0][2] + (rows[0][1] > 0 ? ' ' + kgText(rows[0][1]) + 'kg' : '')
      : rows.map(s => (s[1] > 0 ? kgText(s[1]) + 'kg×' : '') + s[2]).join(' / ');
    const warm = move.sets.length - work.length;
    return '· ' + move.name + '  ' + sets + (warm && work.length ? '（另 ' + warm + ' 组热身）' : '');
  }

  /**
   * The text to copy. `plan` is a phone template ({name, restSeconds, moves: [{key, name, sets: [[id, w, r, done(, type)]]}]});
   * `customOf(key)` returns the user's own exercise for a key, or null.
   */
  function encode(plan, customOf) {
    const moves = plan.moves.map(m => [m.key, m.name, m.sets.map(s => TYPES.includes(s[4]) ? [s[1], s[2], s[4]] : [s[1], s[2]])]);
    const custom = [];
    for (const m of plan.moves) {
      const own = customOf ? customOf(m.key) : null;
      if (own && !custom.some(c => c[0] === own.k)) custom.push([own.k, own.n, own.p, own.e]);
    }
    const payload = { n: plan.name, r: plan.restSeconds, m: moves };
    if (custom.length) payload.c = custom;
    const total = plan.moves.reduce((n, m) => n + m.sets.length, 0);
    return '【杠迹训练计划】' + plan.name + '\n' +
      plan.moves.length + ' 个动作 · 共 ' + total + ' 组 · 组间休息 ' + (plan.restSeconds ? plan.restSeconds + ' 秒' : '关闭') + '\n' +
      plan.moves.map(moveLine).join('\n') + '\n\n' +
      '复制整段文字后打开杠迹，即可导入这个计划。\n' +
      MARK + toBase64Url(JSON.stringify(payload));
  }

  function int(value, min, max) { return Number.isSafeInteger(value) && value >= min && value <= max; }
  function text(value, max) { return typeof value === 'string' && value.trim().length > 0 && value.length <= max; }

  /**
   * The plan in a copied text, ready for the phone ({name, restSeconds, moves, custom}), or null when the text holds
   * none or it is damaged. Values are checked against the phone's limits; the phone checks them again when saving.
   */
  function decode(input) {
    const found = PATTERN.exec(String(input || ''));
    if (!found) return null;
    let data;
    try { data = JSON.parse(fromBase64Url(found[1])); } catch (ignored) { return null; }
    if (!data || typeof data !== 'object' || !text(data.n, 30) || !int(data.r, 0, 900) ||
        !Array.isArray(data.m) || data.m.length < 1 || data.m.length > MAX_MOVES) return null;
    const moves = [];
    for (const m of data.m) {
      if (!Array.isArray(m) || typeof m[0] !== 'string' || !KEY.test(m[0]) || !text(m[1], 64) ||
          !Array.isArray(m[2]) || m[2].length < 1 || m[2].length > MAX_SETS) return null;
      const sets = [];
      for (const s of m[2]) {
        if (!Array.isArray(s) || !int(s[0], 0, 5000) || !int(s[1], 0, 999)) return null;
        sets.push(TYPES.includes(s[2]) ? [0, s[0], s[1], 0, s[2]] : [0, s[0], s[1], 0]);
      }
      moves.push({ key: m[0], name: m[1].trim(), sets });
    }
    const custom = [];
    for (const c of Array.isArray(data.c) ? data.c.slice(0, MAX_MOVES) : []) {
      if (Array.isArray(c) && CUSTOM_KEY.test(c[0]) && text(c[1], 30) && PARTS.includes(c[2]) && EQUIPS.includes(c[3])) {
        custom.push({ k: c[0], n: c[1].trim(), p: c[2], e: c[3] });
      }
    }
    return { name: data.n.trim(), restSeconds: data.r, moves, custom };
  }

  /** `name`, or "name 2", "name 3"… when the phone already has a plan called that. */
  function freeName(name, taken) {
    if (!taken.includes(name)) return name;
    for (let n = 2; n < 100; n++) {
      const tail = ' ' + n, candidate = name.slice(0, 30 - tail.length) + tail;
      if (!taken.includes(candidate)) return candidate;
    }
    return name;
  }

  const api = { MARK, PARTS, EQUIPS, loose, customKey, encode, decode, freeName, has: value => PATTERN.test(String(value || '')) };
  root.GangjiShare = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})(typeof window !== 'undefined' ? window : globalThis);
