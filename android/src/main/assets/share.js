'use strict';

/**
 * Plans shared as text: a readable summary for the chat app, then one line the app reads back.
 *   GANGJI-PLAN-1: (or GANGJI-PLAN-2: for split rows) <base64url of UTF-8 JSON>
 * JSON: {n: name, r: rest seconds, m: [[key, name, [[weight×10, reps(, type)], …]], …], c: [[key, name, part, equipment], …]}
 * `c` carries the sender's own exercises the plan uses, so they appear in the receiver's library.
 * Keep legacy 8-hex IDs on import and rename. New IDs are independent of names.
 * Loaded by phone.html as window.GangjiShare and by node tests through module.exports.
 */
(function (root) {
  const MARK = 'GANGJI-PLAN-1:';
  const PATTERN = /GANGJI-PLAN-[12]:([A-Za-z0-9_-]{8,60000})/;
  const PACK_MARK = 'GANGJI-PACK-1:';
  const PACK = /GANGJI-PACK-1:([A-Za-z0-9_-]{8,400000})/;
  const KEY = /^[a-z][a-z0-9_-]{0,63}$/;
  const CUSTOM_KEY = /^cx_(?:[0-9a-f]{8}|[0-9a-f]{32})$/;
  // A move's own progression rule (coach.js parseRule); the phone checks the numbers again when saving.
  const RULE = /^(hold|(linear|double):\d{1,2}(\.\d{1,2})?:[1-5]:\d{1,2})$/;
  const PARTS = ['胸部', '背部', '下肢', '肩部', '手臂', '核心', '有氧'];
  const EQUIPS = ['杠铃', '哑铃', '绳索', '固定器械', '自重', '其他'];
  const TYPES = ['warmup', 'drop', 'failure'];
  const LOG_TYPES = ['weight_reps', 'bw_reps', 'assisted_reps', 'reps', 'time', 'weight_time', 'distance_time', 'weight_distance'];
  const SIDES_TYPES = ['both', 'single', 'alternating'];
  const LOAD_TYPES = ['total', 'per_hand', 'one', 'added', 'assist', 'none'];
  const MAX_MOVES = 24, MAX_SETS = 30, MAX_TIME = 86400, MAX_DISTANCE = 500000;

  function loose(name) {
    return String(name).trim().normalize('NFKC').toLowerCase().replace(/\s+/g, '')
      .replace(/v\.?\d+$/, '').replace(/[()（）\[\]【】{}<>《》_\-－—·・,，.。、/\\|:：;；'"“”‘’!！?？+＋*×]/g, '');
  }

  function newCustomKey(taken) {
    for (let i = 0; i < 8; i++) {
      const bytes = globalThis.crypto.getRandomValues(new Uint8Array(16));
      const key = 'cx_' + Array.from(bytes, b => b.toString(16).padStart(2,'0')).join('');
      if (!taken.has(key)) return key;
    }
    throw new Error('Cannot allocate a custom exercise ID');
  }

  // Reproduce pre-registry IDs only for compatibility tests and old imports.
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

  function secText(sec) {
    const s = Math.max(0, Math.round(sec || 0));
    const h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60), r = s % 60;
    return h > 0 ? h + ':' + String(m).padStart(2, '0') + ':' + String(r).padStart(2, '0')
      : String(m).padStart(2, '0') + ':' + String(r).padStart(2, '0');
  }

  function distText(meters) {
    const m = Math.max(0, Math.round(meters || 0));
    if (m >= 1000) {
      const km = m / 1000;
      return (Number.isInteger(km) ? String(km) : km.toFixed(km < 10 ? 2 : 1).replace(/\.?0+$/, '')) + 'km';
    }
    return m + 'm';
  }

  function isTimed(log) { return log === 'time' || log === 'weight_time' || log === 'distance_time'; }

  function setBrief(log, s) {
    const w = s[1] || 0, c2 = s[2] || 0, d = s[5] || 0;
    if (log === 'bw_reps') return (w > 0 ? '+' + kgText(w) + 'kg×' : '自重×') + c2;
    if (log === 'assisted_reps') return (w > 0 ? '−' + kgText(w) + 'kg×' : '自重×') + c2;
    if (log === 'reps') return c2 + '次';
    if (log === 'time') return (w > 0 ? '+' + kgText(w) + 'kg ' : '') + secText(c2);
    if (log === 'weight_time') return (w > 0 ? kgText(w) + 'kg ' : '') + secText(c2);
    if (log === 'distance_time') return (d > 0 ? distText(d) + ' ' : '') + secText(c2);
    if (log === 'weight_distance') return (w > 0 ? kgText(w) + 'kg ' : '') + distText(d);
    return (w > 0 ? kgText(w) + 'kg×' : '') + c2;
  }

  /** One line per exercise: name, then sets as "4×10 60kg" when they are all the same. */
  function moveLine(move) {
    const log = LOG_TYPES.includes(move.log) ? move.log : 'weight_reps';
    const work = move.sets.filter(s => s[4] !== 'warmup');
    const rows = work.length ? work : move.sets;
    const same = rows.every(s => s[1] === rows[0][1] && s[2] === rows[0][2] && (s[5] || 0) === (rows[0][5] || 0));
    let sets;
    if (rows.some(s => s[6])) {
      sets = rows.map(s => (s[6] === 'L' ? '左 ' : s[6] === 'R' ? '右 ' : '') + setBrief(log, s)).join(' / ');
    } else if (log === 'weight_reps') {
      sets = same
        ? rows.length + '×' + rows[0][2] + (rows[0][1] > 0 ? ' ' + kgText(rows[0][1]) + 'kg' : '')
        : rows.map(s => (s[1] > 0 ? kgText(s[1]) + 'kg×' : '') + s[2]).join(' / ');
    } else {
      sets = same ? rows.length + '组 ' + setBrief(log, rows[0]) : rows.map(s => setBrief(log, s)).join(' / ');
    }
    const warm = move.sets.length - work.length;
    return '· ' + move.name + '  ' + sets + (warm && work.length ? '（另 ' + warm + ' 组热身）' : '');
  }

  function packMeta(obj) {
    const out = {};
    const lt = obj.log || obj.lt, sd = obj.sides || obj.sd, ld = obj.load || obj.ld;
    if (lt && lt !== 'weight_reps' && LOG_TYPES.includes(lt)) out.lt = lt;
    if (sd && sd !== 'both' && SIDES_TYPES.includes(sd)) out.sd = sd;
    if (ld && ld !== 'total' && LOAD_TYPES.includes(ld)) out.ld = ld;
    return Object.keys(out).length ? out : null;
  }

  /**
   * The text to copy. `plan` is a phone template ({name, restSeconds, moves: [{key, name, log?, sides?, load?, sets: [[id, w, r, done(, type(, dist))]]}]});
   * `customOf(key)` returns the user's own exercise for a key, or null.
   */
  function encode(plan, customOf) {
    const payload = payloadOf(plan, customOf);
    const total = plan.moves.reduce((n, m) => n + m.sets.length, 0);
    return '【来硬的训练计划】' + plan.name + '\n' +
      plan.moves.length + ' 个动作 · 共 ' + total + ' 组 · 组间休息 ' + (plan.restSeconds ? plan.restSeconds + ' 秒' : '关闭') + '\n' +
      plan.moves.map(moveLine).join('\n') + '\n\n' +
      '复制整段文字后打开来硬的，即可导入这个计划。\n' +
      (plan.moves.some(m => m.circuit||m.alternate||m.rule||m.rest!=null||m.sets.some(s => s[6]||s[7])) || payload.w ? 'GANGJI-PLAN-2:' : MARK) + toBase64Url(JSON.stringify(payload));
  }

  function payloadOf(plan, customOf) {
    const moves = plan.moves.map(m => {
      const sets = m.sets.map(s => {
        const type = TYPES.includes(s[4]) ? s[4] : null;
        const dist = int(s[5], 1, MAX_DISTANCE) ? s[5] : 0;
        if (s[7]) return [s[1],s[2],type||'',dist,s[6]||'',s[7]];
        if (s[6]) return [s[1], s[2], type || '', dist, s[6]];
        if (dist > 0) return [s[1], s[2], type || '', dist];
        return type ? [s[1], s[2], type] : [s[1], s[2]];
      });
      let meta = packMeta(m);
      if(m.rest!=null||m.circuit||m.alternate||m.rule)meta={...meta,rest:m.rest,circuit:m.circuit,alternate:m.alternate,rule:m.rule};
      return meta ? [m.key, m.name, sets, meta] : [m.key, m.name, sets];
    });
    const custom = [];
    for (const m of plan.moves) {
      const own = customOf ? customOf(m.key) : null;
      if (own && !custom.some(c => c[0] === own.k)) {
        const meta = packMeta(own);
        custom.push(meta ? [own.k, own.n, own.p, own.e, meta] : [own.k, own.n, own.p, own.e]);
      }
    }
    const payload = { n: plan.name, r: plan.restSeconds, m: moves };
    if (custom.length) payload.c = custom;
    // Weeks travel without the sender's start date; the receiver starts at week 1 on import.
    if (plan.cycle && Array.isArray(plan.cycle.weeks)) payload.w = plan.cycle.weeks.map(w => w.rpe ? [w.name, w.load, w.sets, w.rpe] : [w.name, w.load, w.sets]);
    return payload;
  }

  /**
   * A whole folder as one text: GANGJI-PACK-1:<base64url of {n: folder name, p: [plan payloads as above]}>.
   * Personal notes are not part of a plan, so nothing private travels; weights are the sender's plan weights.
   */
  function encodePack(name, plans, customOf) {
    const data = { n: name, p: plans.map(p => payloadOf(p, customOf)) };
    return '【来硬的计划合集】' + name + '\n' + plans.map(p => '· ' + p.name + ' · ' + p.moves.length + ' 个动作').join('\n') + '\n\n' +
      '复制整段文字后打开来硬的，即可导入整套 ' + plans.length + ' 个计划。\n' + PACK_MARK + toBase64Url(JSON.stringify(data));
  }

  function decodePack(input) {
    const found = PACK.exec(String(input || ''));
    if (!found) return null;
    let data;
    try { data = JSON.parse(fromBase64Url(found[1])); } catch (ignored) { return null; }
    if (!data || !text(data.n, 24) || !Array.isArray(data.p) || data.p.length < 1 || data.p.length > 20) return null;
    const plans = data.p.map(fromData);
    return plans.every(Boolean) ? { name: data.n.trim(), plans } : null;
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
    return fromData(data);
  }

  function fromData(data) {
    if (!data || typeof data !== 'object' || !text(data.n, 30) || !int(data.r, 0, 900) ||
        !Array.isArray(data.m) || data.m.length < 1 || data.m.length > MAX_MOVES) return null;
    const moves = [];
    for (const m of data.m) {
      if (!Array.isArray(m) || typeof m[0] !== 'string' || !KEY.test(m[0]) || !text(m[1], 64) ||
          !Array.isArray(m[2]) || m[2].length < 1 || m[2].length > MAX_SETS) return null;
      const meta = m[3] && typeof m[3] === 'object' ? m[3] : null;
      const log = meta && LOG_TYPES.includes(meta.lt) ? meta.lt : 'weight_reps';
      const maxC2 = isTimed(log) ? MAX_TIME : 999;
      const sets = [];
      for (const s of m[2]) {
        if (!Array.isArray(s) || !int(s[0], 0, 5000) || !int(s[1], 0, maxC2)) return null;
        const type = TYPES.includes(s[2]) ? s[2] : '';
        const dist = s.length > 3 ? s[3] : 0;
        if (s.length > 3 && !int(dist, 0, MAX_DISTANCE)) return null;
        if(s.length===6){
          const t=s[5];
          if(s[4] && (meta?.sd!=='single'||!['L','R'].includes(s[4])))return null;
          if(!t||!int(t.min,0,999)||!int(t.max,t.min,999)||!(t.effort===0||int(t.effort*2,12,20)))return null;
          if(t.rest!=null&&!int(t.rest,0,900))return null;
          if(t.pct!=null&&!int(t.pct,30,110))return null;
          sets.push([0,s[0],s[1],0,type,dist,s[4],{min:t.min,max:t.max,effort:t.effort,...(t.pct!=null?{pct:t.pct}:{}),...(t.rest!=null?{rest:t.rest}:{})}]);
        } else if (s.length > 4) {
          if (meta?.sd !== 'single' || !['L', 'R'].includes(s[4])) return null;
          sets.push([0, s[0], s[1], 0, type, dist, s[4]]);
        } else if (dist > 0) sets.push([0, s[0], s[1], 0, type, dist]);
        else sets.push(type ? [0, s[0], s[1], 0, type] : [0, s[0], s[1], 0]);
      }
      const move = { key: root.GangjiStats?.canonicalKey(m[0]) ?? m[0], name: m[1].trim(), sets };
      if (meta) {
        if(typeof meta.alternate==='string'&&KEY.test(meta.alternate))move.alternate=root.GangjiStats?.canonicalKey(meta.alternate) ?? meta.alternate;
        if(typeof meta.rule==='string'&&RULE.test(meta.rule))move.rule=meta.rule;
        if(int(meta.rest,0,900))move.rest=meta.rest;
        if(typeof meta.circuit==='string'&&/^[a-z0-9_-]{1,32}$/.test(meta.circuit))move.circuit=meta.circuit;
        if (LOG_TYPES.includes(meta.lt) && meta.lt !== 'weight_reps') move.log = meta.lt;
        if (SIDES_TYPES.includes(meta.sd) && meta.sd !== 'both') move.sides = meta.sd;
        if (LOAD_TYPES.includes(meta.ld) && meta.ld !== 'total') move.load = meta.ld;
      }
      moves.push(move);
    }
    const custom = [];
    for (const c of Array.isArray(data.c) ? data.c.slice(0, MAX_MOVES) : []) {
      if (Array.isArray(c) && CUSTOM_KEY.test(c[0]) && text(c[1], 30) && PARTS.includes(c[2]) && EQUIPS.includes(c[3])) {
        const item = { k: c[0], n: c[1].trim(), p: c[2], e: c[3] };
        const meta = c[4] && typeof c[4] === 'object' ? c[4] : null;
        if (meta) {
          if (LOG_TYPES.includes(meta.lt) && meta.lt !== 'weight_reps') item.log = meta.lt;
          if (SIDES_TYPES.includes(meta.sd) && meta.sd !== 'both') item.sides = meta.sd;
          if (LOAD_TYPES.includes(meta.ld) && meta.ld !== 'total') item.load = meta.ld;
        }
        custom.push(item);
      }
    }
    const out = { name: data.n.trim(), restSeconds: data.r, moves, custom };
    const weeks = cycleWeeks(data.w);
    if (weeks) out.cycle = { since: new Date(new Date().setHours(0, 0, 0, 0)).getTime(), weeks };
    return out;
  }

  function cycleWeeks(list) {
    if (!Array.isArray(list) || !list.length || list.length > 16) return null;
    const rpe = v => v == null || (typeof v === 'number' && v >= 6 && v <= 10 && Number.isInteger(v * 2));
    const weeks = list.map(w => Array.isArray(w) && text(w[0], 12) && int(w[1], 40, 120) && int(w[2], -5, 5) && rpe(w[3]) ?
      { name: w[0].trim(), load: w[1], sets: w[2], ...(w[3] ? { rpe: w[3] } : {}) } : null);
    return weeks.every(Boolean) ? weeks : null;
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

  const api = { MARK, PARTS, EQUIPS, loose, customKey, newCustomKey, encode, decode, encodePack, decodePack, freeName,
    has: value => PATTERN.test(String(value || '')), hasPack: value => PACK.test(String(value || '')) };
  root.GangjiShare = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})(typeof window !== 'undefined' ? window : globalThis);
