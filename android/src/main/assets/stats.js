/*
 * 杠迹 statistics: pure functions over finished workouts (the `history` frame), no DOM.
 * A workout row is [id, weight × 10, reps, done]; warm-up sets (marks[id].t === 'warmup') never count
 * toward volume, sets or records. Dates are local; weeks start on Monday.
 * Loaded by phone.html as window.GangjiStats and by node tests through module.exports.
 */
(function (root) {
  'use strict';

  const DAY = 86400000;
  const MILESTONE_WORKOUTS = [10, 50, 100, 200, 300, 500, 1000];
  const MILESTONE_TONNES = [10, 50, 100, 250, 500, 1000];
  const REP_MAX = [1, 2, 3, 4, 5, 6, 8, 10, 12, 15];
  const MAX_E1RM_REPS = 12;
  const WEEKDAYS = ['周日', '周一', '周二', '周三', '周四', '周五', '周六'];

  // ---- catalog ---------------------------------------------------------------

  let catalogCache = null;
  let customEntries = [];
  /** The user's own exercises ({k, p}), counted under their chosen body part. */
  function setCustom(list) {
    customEntries = Array.isArray(list) ? list.filter(item => item && item.k) : [];
    catalogCache = null;
  }
  /** Map key -> {p: part, m: {slug: weight}} from an array (EXERCISE_LIST), a map, or the page's catalog. */
  function catalogMap(catalog) {
    if (catalog && !Array.isArray(catalog)) return catalog;
    const list = catalog || (typeof root.EXERCISE_LIST !== 'undefined' ? root.EXERCISE_LIST : []);
    if (!catalog && catalogCache) return catalogCache;
    const map = Object.create(null);
    for (const item of list) map[item.k] = item;
    if (!catalog && root.RETIRED_EXERCISES) for (const item of root.RETIRED_EXERCISES) if (!map[item.k]) map[item.k] = item;
    const legacy = !catalog && root.LEGACY_EXERCISE_KEYS ? root.LEGACY_EXERCISE_KEYS : {};
    for (const old in legacy) if (map[legacy[old]]) map[old] = map[legacy[old]];
    if (!catalog) for (const item of customEntries) if (!map[item.k]) map[item.k] = { k: item.k, n: item.n, p: item.p, m: {} };
    if (!catalog) catalogCache = map;
    return map;
  }

  // ---- dates -----------------------------------------------------------------

  function when(w) { return w.startedAt || w.endedAt || 0; }
  function startOfDay(t) { const d = new Date(t); d.setHours(0, 0, 0, 0); return d.getTime(); }
  function dayKey(t) {
    const d = new Date(t);
    return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0');
  }
  function startOfWeek(t) {
    const d = new Date(startOfDay(t));
    d.setDate(d.getDate() - (d.getDay() + 6) % 7);
    return d.getTime();
  }
  function addDays(t, n) { const d = new Date(t); d.setDate(d.getDate() + n); return d.getTime(); }

  /** [start, end) of the week, month or year around `t`, and the one before. */
  function range(kind, t) {
    const d = new Date(t);
    let start, end, prevStart;
    if (kind === 'week') {
      start = startOfWeek(t); end = addDays(start, 7); prevStart = addDays(start, -7);
    } else if (kind === 'month') {
      start = new Date(d.getFullYear(), d.getMonth(), 1).getTime();
      end = new Date(d.getFullYear(), d.getMonth() + 1, 1).getTime();
      prevStart = new Date(d.getFullYear(), d.getMonth() - 1, 1).getTime();
    } else if (kind === 'year') {
      start = new Date(d.getFullYear(), 0, 1).getTime();
      end = new Date(d.getFullYear() + 1, 0, 1).getTime();
      prevStart = new Date(d.getFullYear() - 1, 0, 1).getTime();
    } else if (kind === 'half') {
      const h = d.getMonth() < 6 ? 0 : 6;
      start = new Date(d.getFullYear(), h, 1).getTime();
      end = new Date(d.getFullYear(), h + 6, 1).getTime();
      prevStart = new Date(d.getFullYear(), h - 6, 1).getTime();
    } else throw new Error('unknown range ' + kind);
    return { start, end, prevStart, prevEnd: start };
  }

  // ---- sets ------------------------------------------------------------------

  function markOf(w, id) { return (w.marks && w.marks[String(id)]) || {}; }

  /** Completed sets of a workout, current and replaced exercises alike, with type and RPE. */
  function sets(w) {
    const out = [];
    const groups = (w.kept || []).concat(w.moves || []);
    for (const g of groups) {
      for (const row of g.sets || []) {
        if (row[3] !== 1) continue;
        const mark = markOf(w, row[0]);
        out.push({ id: row[0], key: g.key, name: g.name, weight: row[1] / 10, reps: row[2],
          type: mark.t || '', rpe: mark.rpe || 0 });
      }
    }
    return out;
  }
  function working(w) { return sets(w).filter(s => s.type !== 'warmup'); }

  /** Completed sets per exercise in workout order, warm-ups included, for the share image. */
  function exerciseSets(w) {
    const out = [], byKey = Object.create(null);
    for (const s of sets(w)) {
      let ex = byKey[s.key];
      if (!ex) { ex = byKey[s.key] = { key: s.key, name: s.name, sets: [], working: 0 }; out.push(ex); }
      ex.sets.push({ weight: s.weight, reps: s.reps, type: s.type });
      if (s.type !== 'warmup') ex.working++;
    }
    return out;
  }

  function e1rm(weight, reps) {
    if (!(weight > 0) || !(reps >= 1) || reps > MAX_E1RM_REPS) return 0;
    return reps === 1 ? weight : round1(weight * (1 + reps / 30));
  }
  function round1(n) { return Math.round(n * 10) / 10; }

  // ---- one workout -----------------------------------------------------------

  /** Weighted working sets per body-map muscle: target 1, helpers 0.5. */
  function muscleLoad(w, catalog) {
    const map = catalogMap(catalog), load = {};
    for (const s of working(w)) {
      const m = (map[s.key] && map[s.key].m) || {};
      for (const slug in m) load[slug] = (load[slug] || 0) + m[slug];
    }
    for (const slug in load) load[slug] = round1(load[slug]);
    return load;
  }

  /** Shade levels 1..4 for 1–2, 3–5, 6–9 and 10+ working sets. */
  function muscleLevels(load) {
    const levels = {};
    for (const slug in load) {
      const v = load[slug];
      const level = v >= 10 ? 4 : v >= 6 ? 3 : v >= 3 ? 2 : v > 0 ? 1 : 0;
      if (level) levels[slug] = level;
    }
    return levels;
  }

  function summary(w, catalog) {
    const all = sets(w), work = all.filter(s => s.type !== 'warmup');
    const map = catalogMap(catalog);
    const exercises = [], byKey = Object.create(null), parts = {};
    let volume = 0, reps = 0, best = null;
    for (const s of work) {
      volume += s.weight * s.reps;
      reps += s.reps;
      let ex = byKey[s.key];
      if (!ex) {
        ex = byKey[s.key] = { key: s.key, name: s.name, sets: 0, volume: 0, top: null };
        exercises.push(ex);
      }
      ex.sets++;
      ex.volume += s.weight * s.reps;
      if (!ex.top || s.weight > ex.top.weight || (s.weight === ex.top.weight && s.reps > ex.top.reps)) ex.top = { weight: s.weight, reps: s.reps };
      const part = (map[s.key] && map[s.key].p) || '其他';
      parts[part] = (parts[part] || 0) + 1;
      if (!best || e1rm(s.weight, s.reps) > best.e1rm) best = { key: s.key, name: s.name, weight: s.weight, reps: s.reps, e1rm: e1rm(s.weight, s.reps) };
    }
    for (const ex of exercises) ex.volume = Math.round(ex.volume);
    const load = muscleLoad(w, map);
    return {
      session: w.session, name: w.name, startedAt: w.startedAt, endedAt: w.endedAt,
      duration: Math.max(0, (w.endedAt || w.startedAt) - w.startedAt),
      sets: work.length, warmups: all.length - work.length, reps, volume: Math.round(volume),
      exercises, parts, muscles: load, levels: muscleLevels(load), best: best && best.e1rm ? best : null,
    };
  }

  // ---- volume compared with last time ----------------------------------------

  /** Working-set volume (kg) of each exercise in `w`, warm-ups left out. */
  function exerciseVolumes(w) {
    const out = Object.create(null);
    for (const s of working(w)) out[s.key] = (out[s.key] || 0) + s.weight * s.reps;
    for (const k in out) out[k] = Math.round(out[k]);
    return out;
  }

  /** Whole percent change from `before` to `now`; null when there is nothing to compare with. */
  function percent(now, before) {
    return before > 0 ? Math.round((now - before) / before * 100) : null;
  }

  /**
   * How `w` compares with earlier workouts in `list`. The total is against the last workout with the same name
   * (the same plan); each exercise is against the last workout, of any plan, in which it had working volume.
   * Works for a workout still in progress: it then compares what is done so far.
   */
  function compareVolumes(w, list) {
    const t = when(w);
    const earlier = (list || []).filter(x => x && x.session !== w.session && when(x) < t).sort((a, b) => when(b) - when(a));
    const nowBy = exerciseVolumes(w);
    let total = 0;
    for (const k in nowBy) total += nowBy[k];
    const same = earlier.find(x => x.name === w.name);
    const sameTotal = same ? Object.values(exerciseVolumes(same)).reduce((a, b) => a + b, 0) : 0;
    const keys = [];
    for (const g of (w.kept || []).concat(w.moves || [])) if (g && g.key && !keys.includes(g.key)) keys.push(g.key);
    const byKey = Object.create(null);
    for (const key of keys) {
      let previous = 0, at = 0;
      for (const x of earlier) {
        const v = exerciseVolumes(x)[key];
        if (v > 0) { previous = v; at = when(x); break; }
      }
      const now = nowBy[key] || 0;
      byKey[key] = { now, previous, at, pct: percent(now, previous) };
    }
    return { total: { now: total, previous: sameTotal, at: same ? when(same) : 0, pct: percent(total, sameTotal) }, byKey };
  }

  /** Planned working volume of a template: weight × reps over its sets, warm-up rows left out. */
  function templateVolume(tpl) {
    let v = 0;
    for (const g of (tpl && tpl.moves) || []) {
      for (const row of g.sets || []) {
        if (row.length > 4 && row[4] === 'warmup') continue;
        v += (row[1] / 10) * row[2];
      }
    }
    return Math.round(v);
  }

  // ---- records ---------------------------------------------------------------

  function emptyRecord(key, name) {
    return { key, name, sessions: 0, first: 0, last: 0, maxWeight: null, e1rm: null, bestSet: null,
      bestSession: null, maxReps: null, repMax: {} };
  }

  function better(current, value) { return !current || value > current.value; }

  function addToRecords(records, w) {
    const t = when(w), touched = Object.create(null);
    for (const s of working(w)) {
      const r = records[s.key] || (records[s.key] = emptyRecord(s.key, s.name));
      r.name = s.name;
      if (!touched[s.key]) {
        touched[s.key] = { volume: 0 };
        r.sessions++;
        if (!r.first || t < r.first) r.first = t;
        if (t > r.last) r.last = t;
      }
      touched[s.key].volume += s.weight * s.reps;
      const at = { session: w.session, date: t };
      if (s.weight > 0 && better(r.maxWeight, s.weight)) r.maxWeight = Object.assign({ value: s.weight, reps: s.reps }, at);
      const est = e1rm(s.weight, s.reps);
      if (est > 0 && better(r.e1rm, est)) r.e1rm = Object.assign({ value: est, weight: s.weight, reps: s.reps }, at);
      const setVolume = round1(s.weight * s.reps);
      if (setVolume > 0 && better(r.bestSet, setVolume)) r.bestSet = Object.assign({ value: setVolume, weight: s.weight, reps: s.reps }, at);
      if (s.reps > 0 && better(r.maxReps, s.reps)) r.maxReps = Object.assign({ value: s.reps, weight: s.weight }, at);
      if (s.weight > 0) for (const n of REP_MAX) {
        if (s.reps >= n && better(r.repMax[n], s.weight)) r.repMax[n] = Object.assign({ value: s.weight, reps: s.reps }, at);
      }
    }
    for (const key in touched) {
      const v = Math.round(touched[key].volume), r = records[key];
      if (v > 0 && better(r.bestSession, v)) r.bestSession = { value: v, session: w.session, date: t };
    }
  }

  function chronological(history) { return history.slice().sort((a, b) => when(a) - when(b)); }

  /** Personal records per exercise key over the given workouts. */
  function records(history) {
    const result = Object.create(null);
    for (const w of chronological(history)) addToRecords(result, w);
    return result;
  }

  const PR_KINDS = [['maxWeight', '最大重量'], ['e1rm', '估算 1RM'], ['bestSet', '单组容量'], ['bestSession', '单次容量']];

  /**
   * Records `w` set against the workouts before it. An exercise done for the first time sets no record,
   * so the list stays meaningful. Bodyweight work (weight 0) counts its reps instead.
   */
  function newRecords(w, history) {
    const before = history.filter(h => h.session !== w.session && when(h) < when(w));
    return compareRecords(records(before), w);
  }

  /** Records of every workout against everything before it, in one pass: session -> list. */
  function recordsBySession(history) {
    const running = Object.create(null), out = Object.create(null);
    for (const w of chronological(history)) {
      out[w.session] = compareRecords(running, w);
      addToRecords(running, w);
    }
    return out;
  }

  function compareRecords(old, w) {
    const now = Object.create(null);
    addToRecords(now, w);
    const out = [];
    for (const key in now) {
      const prev = old[key], cur = now[key];
      if (!prev) continue;
      for (const [kind, label] of PR_KINDS) {
        if (cur[kind] && prev[kind] && cur[kind].value > prev[kind].value) {
          out.push({ key, name: cur.name, kind, label, value: cur[kind].value, previous: prev[kind].value,
            weight: cur[kind].weight, reps: cur[kind].reps });
        }
      }
      if (!cur.maxWeight && !prev.maxWeight && cur.maxReps && prev.maxReps && cur.maxReps.value > prev.maxReps.value) {
        out.push({ key, name: cur.name, kind: 'maxReps', label: '最多次数', value: cur.maxReps.value, previous: prev.maxReps.value });
      }
    }
    return out;
  }

  /** One exercise over time: a point per workout (top set, best e1RM, volume) plus its records. */
  function exerciseHistory(history, key) {
    const points = [];
    for (const w of chronological(history)) {
      const own = working(w).filter(s => s.key === key);
      if (!own.length) continue;
      let top = own[0], best = 0, volume = 0, reps = 0;
      for (const s of own) {
        if (s.weight > top.weight || (s.weight === top.weight && s.reps > top.reps)) top = s;
        best = Math.max(best, e1rm(s.weight, s.reps));
        volume += s.weight * s.reps;
        reps += s.reps;
      }
      points.push({ session: w.session, date: when(w), sets: own.length, reps, volume: Math.round(volume),
        top: { weight: top.weight, reps: top.reps }, e1rm: best,
        detail: sets(w).filter(s => s.key === key).map(s => ({ weight: s.weight, reps: s.reps, type: s.type, rpe: s.rpe })) });
    }
    return { key, points, records: records(history)[key] || null };
  }

  // ---- periods ---------------------------------------------------------------

  function totals(list, catalog) {
    const map = catalogMap(catalog);
    const days = Object.create(null), parts = {}, muscles = {}, exercises = Object.create(null);
    let volume = 0, setsDone = 0, reps = 0, duration = 0;
    for (const w of list) {
      days[dayKey(when(w))] = true;
      duration += Math.max(0, (w.endedAt || w.startedAt) - w.startedAt);
      for (const s of working(w)) {
        volume += s.weight * s.reps;
        setsDone++;
        reps += s.reps;
        const item = map[s.key];
        const part = (item && item.p) || '其他';
        parts[part] = (parts[part] || 0) + 1;
        const m = (item && item.m) || {};
        for (const slug in m) muscles[slug] = round1((muscles[slug] || 0) + m[slug]);
        const ex = exercises[s.key] || (exercises[s.key] = { key: s.key, name: s.name, sets: 0, volume: 0 });
        ex.sets++;
        ex.volume += s.weight * s.reps;
      }
    }
    const top = Object.keys(exercises).map(k => exercises[k]).sort((a, b) => b.sets - a.sets || b.volume - a.volume);
    for (const ex of top) ex.volume = Math.round(ex.volume);
    return { workouts: list.length, days: Object.keys(days).length, volume: Math.round(volume), sets: setsDone,
      reps, duration, parts, muscles, topExercises: top.slice(0, 5) };
  }

  function between(history, start, end) { return history.filter(w => when(w) >= start && when(w) < end); }

  /** Monday-to-Sunday totals for the week holding `t`, with absolute shade levels for the body map. */
  function weekOf(history, t, catalog) {
    const r = range('week', t);
    const total = totals(between(history, r.start, r.end), catalog);
    return { start: r.start, end: r.end, totals: total, levels: muscleLevels(total.muscles) };
  }

  function change(cur, prev) {
    const delta = {};
    for (const k of ['workouts', 'days', 'volume', 'sets', 'reps', 'duration']) {
      delta[k] = { diff: cur[k] - prev[k], ratio: prev[k] ? round1((cur[k] - prev[k]) / prev[k] * 100) : null };
    }
    return delta;
  }

  /**
   * Totals for the week, month or year around `now` (or everything for 'all'), compared with the whole
   * previous period and with the same elapsed span of it, so a half-finished month is judged fairly.
   */
  function period(history, kind, now, catalog) {
    if (kind === 'all') return { kind, current: totals(history, catalog), previous: null, sameSpan: null };
    const r = range(kind, now);
    const current = totals(between(history, r.start, r.end), catalog);
    const previous = totals(between(history, r.prevStart, r.prevEnd), catalog);
    const elapsed = Math.min(now, r.end) - r.start;
    const spanEnd = Math.min(r.prevEnd, kind === 'month' || kind === 'year' || kind === 'half'
      ? sameElapsed(kind, r.prevStart, now) : r.prevStart + elapsed);
    const sameSpan = totals(between(history, r.prevStart, spanEnd), catalog);
    return { kind, start: r.start, end: r.end, current, previous, sameSpan,
      change: change(current, previous), changeSameSpan: change(current, sameSpan) };
  }

  /** The point in the previous month/year that matches today's position (day of month, time of day). */
  function sameElapsed(kind, prevStart, now) {
    const d = new Date(now), p = new Date(prevStart);
    if (kind === 'month') {
      const last = new Date(p.getFullYear(), p.getMonth() + 1, 0).getDate();
      return new Date(p.getFullYear(), p.getMonth(), Math.min(d.getDate(), last), d.getHours(), d.getMinutes()).getTime();
    }
    if (kind === 'half') {
      const month = p.getMonth() + (d.getMonth() % 6);
      const last = new Date(p.getFullYear(), month + 1, 0).getDate();
      return new Date(p.getFullYear(), month, Math.min(d.getDate(), last), d.getHours(), d.getMinutes()).getTime();
    }
    const last = new Date(p.getFullYear(), d.getMonth() + 1, 0).getDate();
    return new Date(p.getFullYear(), d.getMonth(), Math.min(d.getDate(), last), d.getHours(), d.getMinutes()).getTime();
  }

  // ---- habits ----------------------------------------------------------------

  /** Consecutive training weeks ending this week, or last week while this one is still open. */
  function streakWeeks(history, now) {
    const weeks = new Set(history.map(w => startOfWeek(when(w))));
    let week = startOfWeek(now);
    if (!weeks.has(week)) week = addDays(week, -7);
    let current = 0;
    while (weeks.has(week)) { current++; week = addDays(week, -7); }
    const sorted = Array.from(weeks).sort((a, b) => a - b);
    let longest = 0, run = 0, prev = 0;
    for (const w of sorted) {
      run = prev && startOfWeek(addDays(prev, 7)) === w ? run + 1 : 1;
      longest = Math.max(longest, run);
      prev = w;
    }
    return { current, longest, thisWeek: weeks.has(startOfWeek(now)) };
  }

  /** Whole days since the last workout (0 = trained today), or -1 with no history. */
  function restDays(history, now) {
    if (!history.length) return -1;
    const last = Math.max.apply(null, history.map(when));
    return Math.round((startOfDay(now) - startOfDay(last)) / DAY);
  }

  // ---- reports ---------------------------------------------------------------

  /**
   * Which reviews are open on `now`: last month's report on the 1st–7th, the half-year review from
   * 25 June to 15 July, the year review from 15 December to 15 January.
   */
  function reportWindows(now) {
    const d = new Date(now), y = d.getFullYear(), m = d.getMonth() + 1, day = d.getDate();
    const out = [];
    if (day <= 7) {
      const prev = new Date(y, m - 2, 1);
      out.push({ kind: 'month', year: prev.getFullYear(), month: prev.getMonth() + 1, minWorkouts: 1 });
    }
    if ((m === 6 && day >= 25) || (m === 7 && day <= 15)) out.push({ kind: 'half', year: y, half: 1, minWorkouts: 5 });
    if (m === 12 && day >= 15) out.push({ kind: 'year', year: y, minWorkouts: 10 });
    if (m === 1 && day <= 15) out.push({ kind: 'year', year: y - 1, minWorkouts: 10 });
    return out;
  }

  /** Reviews open on `now` that have enough workouts to say something. */
  function availableReports(history, now, catalog) {
    return reportWindows(now).map(win => {
      const r = report(history, win, catalog);
      return Object.assign({}, win, { available: r.current.workouts >= win.minWorkouts, report: r });
    });
  }

  /**
   * A month, half-year or year review: totals, comparison, favourites and the records set in it. When `now`
   * falls inside the period the review runs up to now (`partial`) and compares with the same span last time.
   */
  function report(history, win, catalog, now) {
    let anchor = win.kind === 'month' ? new Date(win.year, win.month - 1, 15).getTime()
      : win.kind === 'half' ? new Date(win.year, win.half === 2 ? 9 : 3, 15).getTime()
      : new Date(win.year, 6, 1).getTime();
    const span = range(win.kind, anchor);
    const partial = now !== undefined && now >= span.start && now < span.end;
    if (partial) anchor = now;
    const p = period(history, win.kind, anchor, catalog);
    const list = chronological(between(history, p.start, p.end));
    const weekdays = [0, 0, 0, 0, 0, 0, 0];
    let longest = null, heaviest = null, earliest = null, latest = null;
    const prs = [], bySession = recordsBySession(history);
    for (const w of list) {
      const d = new Date(when(w));
      weekdays[d.getDay()]++;
      const duration = Math.max(0, (w.endedAt || w.startedAt) - w.startedAt);
      if (!longest || duration > longest.duration) longest = { session: w.session, name: w.name, date: when(w), duration };
      const minutes = d.getHours() * 60 + d.getMinutes();
      if (!earliest || minutes < earliest.minutes) earliest = { minutes, date: when(w) };
      if (!latest || minutes > latest.minutes) latest = { minutes, date: when(w) };
      for (const s of working(w)) {
        if (s.weight > 0 && (!heaviest || s.weight > heaviest.weight)) heaviest = { key: s.key, name: s.name, weight: s.weight, reps: s.reps, date: when(w) };
      }
      for (const pr of bySession[w.session] || []) prs.push(Object.assign({ date: when(w), session: w.session }, pr));
    }
    // When in the day training happens, longest run of consecutive days, top lifts against last period and all before.
    const slots = [0, 0, 0, 0, 0, 0];
    for (const w of list) {
      const h = new Date(when(w)).getHours();
      slots[h >= 5 && h < 9 ? 0 : h >= 9 && h < 12 ? 1 : h >= 12 && h < 14 ? 2 : h >= 14 && h < 18 ? 3 : h >= 18 && h < 22 ? 4 : 5]++;
    }
    const prevList = between(history, span.prevStart, span.prevEnd);
    const before = Object.create(null);
    for (const w of history) {
      if (when(w) >= p.start) continue;
      for (const s of working(w)) if (s.weight > (before[s.key] || 0)) before[s.key] = s.weight;
    }
    const cur = bestSets(list), prev = bestSets(prevList);
    const progress = (p.current.topExercises || []).slice(0, 5).map(ex => ({
      key: ex.key, name: ex.name, sets: ex.sets, best: cur[ex.key] || null, previous: prev[ex.key] || null, before: before[ex.key] || 0,
    }));
    const favourite = weekdays.indexOf(Math.max.apply(null, weekdays));
    const streak = streakWeeks(list, p.end - 1);
    const firstEver = history.length ? Math.min.apply(null, history.map(when)) : 0;
    return Object.assign(p, {
      partial, change: partial ? p.changeSameSpan : p.change,
      win, prs, prExercises: new Set(prs.map(pr => pr.key)).size, longest, heaviest, earliest, latest,
      weekdays, slots, streakDays: dayStreak(list), previousStreakDays: dayStreak(prevList), progress, favouriteWeekday: list.length ? WEEKDAYS[favourite] : '', longestStreakWeeks: streak.longest,
      firstWorkoutEver: firstEver, firstTimeInPeriod: firstEver >= p.start && firstEver < p.end,
    });
  }

  /** Heaviest working set per exercise (more reps break a tie). */
  function bestSets(list) {
    const out = Object.create(null);
    for (const w of list) for (const s of working(w)) {
      const b = out[s.key];
      if (!b || s.weight > b.weight || (s.weight === b.weight && s.reps > b.reps)) out[s.key] = { weight: s.weight, reps: s.reps, date: when(w) };
    }
    return out;
  }

  /** The longest run of consecutive training days: { days, from, to } at local midnight, or null. */
  function dayStreak(list) {
    const days = Array.from(new Set(list.map(w => { const d = new Date(when(w)); return new Date(d.getFullYear(), d.getMonth(), d.getDate()).getTime(); })))
      .sort((x, y) => x - y);
    let best = null, run = null;
    for (const t of days) {
      const next = run && new Date(run.to);
      if (next) next.setDate(next.getDate() + 1);
      run = next && next.getTime() === t ? { from: run.from, to: t, days: run.days + 1 } : { from: t, to: t, days: 1 };
      if (!best || run.days > best.days) best = run;
    }
    return best;
  }

  /** Month-by-month totals around a review: the six months up to a month, the months of a half-year or year. */
  function reportSeries(history, win, catalog) {
    const first = win.kind === 'month' ? new Date(win.year, win.month - 6, 1)
      : win.kind === 'half' ? new Date(win.year, win.half === 2 ? 6 : 0, 1) : new Date(win.year, 0, 1);
    const count = win.kind === 'year' ? 12 : 6;
    const out = [];
    for (let i = 0; i < count; i++) {
      const start = new Date(first.getFullYear(), first.getMonth() + i, 1);
      const end = new Date(first.getFullYear(), first.getMonth() + i + 1, 1);
      const t = totals(between(history, start.getTime(), end.getTime()), catalog);
      out.push({
        year: start.getFullYear(), month: start.getMonth() + 1, start: start.getTime(), end: end.getTime(),
        workouts: t.workouts, volume: t.volume, sets: t.sets, duration: t.duration,
        current: win.kind === 'month' && start.getFullYear() === win.year && start.getMonth() + 1 === win.month,
      });
    }
    return out;
  }

  /** Every month and year with a workout, newest first; the ones still running are marked `current`. */
  function reportList(history, now) {
    const months = new Map(), years = new Map();
    for (const w of history) {
      const d = new Date(when(w)), y = d.getFullYear(), m = d.getMonth() + 1;
      months.set(y * 100 + m, (months.get(y * 100 + m) || 0) + 1);
      years.set(y, (years.get(y) || 0) + 1);
    }
    const today = new Date(now), ty = today.getFullYear(), tm = today.getMonth() + 1;
    return {
      months: Array.from(months.keys()).sort((a, b) => b - a).map(k => ({
        year: Math.floor(k / 100), month: k % 100, workouts: months.get(k), current: k === ty * 100 + tm,
      })),
      years: Array.from(years.keys()).sort((a, b) => b - a).map(y => ({ year: y, workouts: years.get(y), current: y === ty })),
    };
  }

  /** Reviews for the home page: last month's in the first week of a month, last year's in the first week of January. */
  function homeReports(history, now) {
    const d = new Date(now);
    if (d.getDate() > 7) return [];
    const out = [];
    const count = (start, end) => between(history, start, end).length;
    if (d.getMonth() === 0) {
      const y = d.getFullYear() - 1;
      if (count(new Date(y, 0, 1).getTime(), new Date(y + 1, 0, 1).getTime())) out.push({ kind: 'year', year: y });
    }
    const prev = new Date(d.getFullYear(), d.getMonth() - 1, 1);
    if (count(prev.getTime(), new Date(d.getFullYear(), d.getMonth(), 1).getTime())) {
      out.push({ kind: 'month', year: prev.getFullYear(), month: prev.getMonth() + 1 });
    }
    return out;
  }

  // ---- milestones ------------------------------------------------------------

  /** Days on which the training anniversary falls, counted from the first workout. */
  function anniversary(history, now) {
    if (!history.length) return null;
    const first = Math.min.apply(null, history.map(when));
    const f = new Date(first), d = new Date(now);
    const years = d.getFullYear() - f.getFullYear();
    // 29 February anniversaries fall on 28 February in other years.
    const lastDay = new Date(d.getFullYear(), f.getMonth() + 1, 0).getDate();
    const today = years >= 1 && d.getMonth() === f.getMonth() && d.getDate() === Math.min(f.getDate(), lastDay);
    return { first, years, today, days: Math.round((startOfDay(now) - startOfDay(first)) / DAY) };
  }

  /** Workout-count and tonnage milestones reached, with the workout that reached each, and the next ones. */
  function milestones(history) {
    const reached = [];
    let count = 0, tonnes = 0, wi = 0, ti = 0;
    for (const w of chronological(history)) {
      count++;
      for (const s of working(w)) tonnes += s.weight * s.reps / 1000;
      while (wi < MILESTONE_WORKOUTS.length && count >= MILESTONE_WORKOUTS[wi]) {
        reached.push({ kind: 'workouts', value: MILESTONE_WORKOUTS[wi++], session: w.session, date: when(w) });
      }
      while (ti < MILESTONE_TONNES.length && tonnes >= MILESTONE_TONNES[ti]) {
        reached.push({ kind: 'tonnes', value: MILESTONE_TONNES[ti++], session: w.session, date: when(w) });
      }
    }
    return {
      reached, workouts: count, tonnes: round1(tonnes),
      next: {
        workouts: wi < MILESTONE_WORKOUTS.length ? MILESTONE_WORKOUTS[wi] : null,
        tonnes: ti < MILESTONE_TONNES.length ? MILESTONE_TONNES[ti] : null,
      },
    };
  }

  /** Milestones reached by this very workout, for the end-of-workout summary. */
  function milestonesOf(w, history) {
    const all = history.some(h => h.session === w.session) ? history : history.concat([w]);
    return milestones(all).reached.filter(m => m.session === w.session);
  }

  // ---- calculators -----------------------------------------------------------

  function roundTo(n, step) { return Math.round(n / step) * step; }

  /**
   * Warm-up ramp to a working weight: empty bar ×10, then about 40 %, 60 % and 80 % for 5, 3 and 2 reps,
   * rounded to `step`. With bar 0 (dumbbells, machines) the ramp starts at 50 %.
   */
  function warmup(target, opts) {
    const o = Object.assign({ bar: 20, step: 2.5 }, opts);
    if (!(target > 0)) return [];
    const plan = o.bar > 0 ? [[0, 10], [0.4, 5], [0.6, 3], [0.8, 2]] : [[0.5, 8], [0.7, 4], [0.85, 2]];
    const out = [];
    let last = 0;
    for (const [share, reps] of plan) {
      const weight = share === 0 ? o.bar : Math.max(o.bar, round1(roundTo(target * share, o.step)));
      if (weight <= last || weight >= target) continue;
      out.push({ weight, reps });
      last = weight;
    }
    return out;
  }

  /** Plates for each side of the bar, heaviest first; `achieved` is what can actually be loaded. */
  function plates(target, opts) {
    const o = Object.assign({ bar: 20, plates: [25, 20, 15, 10, 5, 2.5, 1.25] }, opts);
    const available = o.plates.slice().sort((a, b) => b - a);
    let side = Math.max(0, (target - o.bar) / 2);
    const perSide = [];
    for (const p of available) {
      while (side + 1e-9 >= p) { perSide.push(p); side = Math.round((side - p) * 1000) / 1000; }
    }
    const loaded = perSide.reduce((n, p) => n + p, 0);
    return { perSide, achieved: round1(o.bar + loaded * 2), remainder: round1(Math.max(0, target - o.bar - loaded * 2)) };
  }

  const api = {
    sets, working, exerciseSets, weekOf, e1rm, summary, muscleLoad, muscleLevels, records, newRecords, recordsBySession, exerciseHistory,
    range, period, totals, streakWeeks, restDays, reportWindows, availableReports, report, reportList, homeReports, reportSeries,
    anniversary, milestones, milestonesOf, warmup, plates, dayKey, startOfWeek, setCustom,
    exerciseVolumes, compareVolumes, templateVolume,
    MILESTONE_WORKOUTS, MILESTONE_TONNES, REP_MAX,
  };
  root.GangjiStats = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})(typeof window !== 'undefined' ? window : globalThis);
