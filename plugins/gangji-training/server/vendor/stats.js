/*
 * 杠迹 statistics: pure functions over finished workouts (the `history` frame), no DOM.
 * A workout row is [id, weight × 10, reps, done]; warm-up sets (marks[id].t === 'warmup') count toward
 * volume (the load lifted) but never toward working sets, muscle load or records. Dates are local; weeks start on Monday.
 * Loaded by phone.html as window.GangjiStats and by node tests through module.exports.
 */
(function (root) {
  'use strict';

  const DAY = 86400000;
  const MILESTONE_WORKOUTS = [10, 50, 100, 200, 300, 500, 1000];
  const MILESTONE_TONNES = [10, 50, 100, 250, 500, 1000];
  const REP_MAX = [1, 2, 3, 4, 5, 6, 8, 10, 12, 15];
  const MAX_E1RM_REPS = 12;
  const MIN_PACE_DISTANCE = 400;
  const WEEKDAYS = ['周日', '周一', '周二', '周三', '周四', '周五', '周六'];
  const LOG_TYPES = new Set(['weight_reps', 'bw_reps', 'assisted_reps', 'reps', 'time', 'weight_time', 'distance_time', 'weight_distance']);
  const SIDES_TYPES = new Set(['both', 'single', 'alternating']);
  const LOAD_TYPES = new Set(['total', 'per_hand', 'one', 'added', 'assist', 'none']);

  // ---- catalog ---------------------------------------------------------------

  // Lookup aliases never rewrite stored history, names, template keys or load snapshots.
  let aliases = root.LEGACY_EXERCISE_KEYS || {};
  function setAliases(map) { aliases = map || {}; catalogCache = null; }
  function canonicalKey(key) {
    return Object.prototype.hasOwnProperty.call(aliases, key) ? aliases[key] : key;
  }
  function storedKey(items, key) {
    if (!items) return key;
    if (Object.hasOwn(items, key)) return key;
    const primary = canonicalKey(key);
    if (Object.hasOwn(items, primary)) return primary;
    return Object.keys(items).find(k => canonicalKey(k) === primary) || primary;
  }

  // Normalize the bridge view only, never the stored history or the row metadata.
  // Notes and per-exercise preferences use storedKey for native edits and deletion.
  function normalizeFrame(frame) {
    const remap = dict => {
      if (!dict) return;
      for (const old of Object.keys(dict)) {
        const key = canonicalKey(old);
        if (old === key) continue;
        if (!Object.hasOwn(dict,key)) dict[key] = dict[old];
        delete dict[old];
      }
    };
    const tools = frame.personal?.tools;
    if (tools) {
      for (const field of ['favorites','excluded']) if (Array.isArray(tools[field]))
        tools[field] = [...new Set(tools[field].map(canonicalKey))];
      for (const field of ['units','muscles']) remap(tools[field]);
      for (const field of Object.keys(tools)) if (field.startsWith('rack_')) remap(tools[field]?.machines);
    }
    const workout = w => {
      for (const list of [w?.moves, w?.kept]) for (const move of list || []) {
        move.key = canonicalKey(move.key);
        if (move.alternate) move.alternate = canonicalKey(move.alternate);
      }
    };
    workout(frame.workout);
    for (const t of frame.templates || []) workout(t);
    for (const w of frame.history || []) workout(w);
  }

  let catalogCache = null;
  let customEntries = [];
  /** The user's own exercises ({k, p, log?, sides?, load?}), counted under their chosen body part. */
  function setCustom(list) {
    customEntries = Array.isArray(list) ? list.filter(item => item && item.k) : [];
    catalogCache = null;
  }
  /** Map key -> {p: part, m: {slug: weight}, lt?, sd?, ld?, al?, rc?} from an array (EXERCISE_LIST), a map, or the page's catalog. */
  function catalogMap(catalog) {
    if (catalog && !Array.isArray(catalog)) return catalog;
    const list = catalog || (typeof root.EXERCISE_LIST !== 'undefined' ? root.EXERCISE_LIST : []);
    if (!catalog && catalogCache) return catalogCache;
    const map = Object.create(null);
    for (const item of list) map[item.k] = item;
    if (!catalog && root.RETIRED_EXERCISES) for (const item of root.RETIRED_EXERCISES) if (!map[item.k]) map[item.k] = item;
    const legacy = !catalog && root.LEGACY_EXERCISE_KEYS ? root.LEGACY_EXERCISE_KEYS : {};
    for (const old in legacy) if (map[legacy[old]]) map[old] = map[legacy[old]];
    if (!catalog) for (const item of customEntries) if (!map[item.k]) {
      const entry = { k: item.k, n: item.n, p: item.p, m: item.assigned ? item.m : {} };
      const lt = item.log || item.lt, sd = item.sides || item.sd, ld = item.load || item.ld;
      if (lt && LOG_TYPES.has(lt)) entry.lt = lt;
      if (sd && SIDES_TYPES.has(sd)) entry.sd = sd;
      if (ld && LOAD_TYPES.has(ld)) entry.ld = ld;
      if (item.rc || item.recovery) entry.rc = 1;
      map[item.k] = entry;
    }
    if (!catalog) catalogCache = map;
    return map;
  }

  /** Whether an exercise is a recovery/stretch/mobility move (excluded from muscle heatmaps and resistance set counts). */
  function isRecovery(key, map) {
    const item = map && map[key];
    return Boolean(item && (item.rc || item.recovery));
  }

  /** Resolve a workout/template move's logging snapshot. Missing fields always default to legacy weight_reps + both + total. */
  function groupMeta(g) {
    const log = g && LOG_TYPES.has(g.log) ? g.log : 'weight_reps';
    const sides = g && SIDES_TYPES.has(g.sides) ? g.sides : 'both';
    const load = g && LOAD_TYPES.has(g.load) ? g.load : 'total';
    return { log, sides, load };
  }

  function loadFactor(load) { return load === 'per_hand' ? 2 : 1; }
  function sideFactor(sides, side) { return (sides === 'both' || side) ? 1 : 2; }

  /** Mechanical working volume (kg) for a single set object. */
  function setVolume(s) {
    if (!s) return 0;
    const log = s.log || 'weight_reps';
    const sf = sideFactor(s.sides || 'both', s.side || '');
    if (log === 'weight_reps') return s.weight * loadFactor(s.load || 'total') * s.reps * sf;
    if (log === 'bw_reps') return s.weight > 0 ? s.weight * s.reps * sf : 0;
    return 0;
  }

  /** Effective rep count for rep-based sets (0 for timed/distance-only sets so seconds are never counted as reps). */
  function setReps(s) {
    if (!s) return 0;
    const log = s.log || 'weight_reps';
    if (log === 'weight_reps' || log === 'bw_reps' || log === 'assisted_reps' || log === 'reps') {
      return s.reps * sideFactor(s.sides || 'both', s.side || '');
    }
    return 0;
  }

  /** Duration in seconds for timed sets, 0 otherwise. */
  function setDuration(s) {
    if (!s) return 0;
    const log = s.log || 'weight_reps';
    return (log === 'time' || log === 'weight_time' || log === 'distance_time') ? (s.reps || 0) : 0;
  }

  /** Distance in meters for distance sets, 0 otherwise. */
  function setDistance(s) {
    if (!s) return 0;
    const log = s.log || 'weight_reps';
    return (log === 'distance_time' || log === 'weight_distance') ? (s.distance || 0) : 0;
  }

  /** Pace in seconds per km for distance_time sets with at least 400 m covered; 0 otherwise. */
  function setPace(s) {
    if (!s || s.log !== 'distance_time') return 0;
    const dist = s.distance || 0, sec = s.reps || 0;
    if (dist < MIN_PACE_DISTANCE || !(sec > 0)) return 0;
    return round1(sec / (dist / 1000));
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

  /** Completed sets of a workout, current and replaced exercises alike, with type, RPE, logging metadata and distance. */
  function sets(w) {
    const out = [];
    const groups = (w.kept || []).concat(w.moves || []);
    for (const g of groups) {
      const meta = groupMeta(g);
      for (const row of g.sets || []) {
        if (row[3] !== 1) continue;
        const mark = markOf(w, row[0]);
        out.push({
          id: row[0], key: canonicalKey(g.key), name: g.name, weight: row[1] / 10, reps: row[2],
          type: mark.t || '', rpe: mark.rpe || 0,
          log: meta.log, sides: meta.sides, load: meta.load,
          distance: mark.d || 0, side: mark.side || '',
        });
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
      if (!ex) {
        ex = byKey[s.key] = { key: s.key, name: s.name, sets: [], working: 0 };
        if (s.log !== 'weight_reps') ex.log = s.log;
        if (s.sides !== 'both') ex.sides = s.sides;
        if (s.load !== 'total') ex.load = s.load;
        out.push(ex);
      }
      const item = { weight: s.weight, reps: s.reps, type: s.type };
      if (s.distance > 0) item.distance = s.distance;
      if (s.side) item.side = s.side;
      ex.sets.push(item);
      if (s.type !== 'warmup') ex.working++;
    }
    return out;
  }

  function e1rm(weight, reps, log) {
    if (log && log !== 'weight_reps') return 0;
    if (!(weight > 0) || !(reps >= 1) || reps > MAX_E1RM_REPS) return 0;
    return reps === 1 ? weight : round1(weight * (1 + reps / 30));
  }
  function round1(n) { return Math.round(n * 10) / 10; }

  // ---- one workout -----------------------------------------------------------

  // Keep raw logged rows in set counts. Muscle and body-part load use paired equivalents.
  function muscleSets(s) { return s.sides === 'single' && s.side ? 0.5 : 1; }

  /** Weighted working sets per body-map muscle: target 1, helpers 0.5. Recovery/stretch/mobility exercises are excluded. */
  function muscleLoad(w, catalog) {
    const map = catalogMap(catalog), load = {};
    for (const s of working(w)) {
      if (isRecovery(s.key, map)) continue;
      const m = (map[s.key] && map[s.key].m) || {};
      for (const slug in m) load[slug] = (load[slug] || 0) + m[slug] * muscleSets(s);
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
    let volume = 0, reps = 0, resistanceSets = 0, recoverySets = 0, best = null;
    const warm = Object.create(null);
    for (const s of all) if (s.type === 'warmup') {
      const vol = setVolume(s);
      volume += vol;
      warm[s.key] = (warm[s.key] || 0) + vol;
    }
    for (const s of work) {
      const vol = setVolume(s), r = setReps(s), rec = isRecovery(s.key, map);
      volume += vol;
      reps += r;
      if (rec) recoverySets++;
      else resistanceSets++;
      let ex = byKey[s.key];
      if (!ex) {
        ex = byKey[s.key] = { key: s.key, name: s.name, log: s.log, sides: s.sides, load: s.load, sets: 0, volume: 0, top: null };
        exercises.push(ex);
      }
      ex.sets++;
      ex.volume += vol;
      const betterTop = !ex.top || (s.log === 'assisted_reps'
        ? (s.weight > 0 && (!(ex.top.weight > 0) || s.weight < ex.top.weight)) || (s.weight === ex.top.weight && s.reps > ex.top.reps)
        : s.log === 'distance_time'
          ? (s.distance > (ex.top.distance || 0)) || (s.distance === (ex.top.distance || 0) && s.reps > ex.top.reps)
          : s.log === 'weight_distance'
            ? s.weight > ex.top.weight || (s.weight === ex.top.weight && s.distance > (ex.top.distance || 0))
            : s.weight > ex.top.weight || (s.weight === ex.top.weight && s.reps > ex.top.reps));
      if (betterTop) {
        ex.top = s.distance > 0 ? { weight: s.weight, reps: s.reps, distance: s.distance } : { weight: s.weight, reps: s.reps };
      }
      if (!rec) {
        const part = (map[s.key] && map[s.key].p) || '其他';
        parts[part] = (parts[part] || 0) + muscleSets(s);
      }
      const est = e1rm(s.weight, s.reps, s.log);
      if (est > 0 && (!best || est > best.e1rm)) best = { key: s.key, name: s.name, weight: s.weight, reps: s.reps, e1rm: est };
    }
    for (const ex of exercises) ex.volume = Math.round(ex.volume + (warm[ex.key] || 0));
    const load = muscleLoad(w, map);
    return {
      session: w.session, name: w.name, startedAt: w.startedAt, endedAt: w.endedAt,
      duration: Math.max(0, (w.endedAt || w.startedAt) - w.startedAt - (w.pausedMs || 0)),
      sets: resistanceSets, recoverySets, warmups: all.length - work.length, reps, volume: Math.round(volume),
      exercises, parts, muscles: load, levels: muscleLevels(load), best: best && best.e1rm ? best : null,
    };
  }

  // ---- volume compared with last time ----------------------------------------

  /** Volume (kg) of each exercise in `w`, warm-ups included. */
  function exerciseVolumes(w) {
    const out = Object.create(null);
    for (const s of sets(w)) out[s.key] = (out[s.key] || 0) + setVolume(s);
    for (const k in out) out[k] = Math.round(out[k]);
    return out;
  }

  /** Whole percent change from `before` to `now`; null when there is nothing to compare with. */
  function percent(now, before) {
    return before > 0 ? Math.round((now - before) / before * 100) : null;
  }

  /**
   * How `w` compares with earlier workouts in `list`. The total is against the last workout with the same name
   * (the same plan); each exercise is against the last workout, of any plan, in which it had volume.
   * Works for a workout still in progress: it then compares what is done so far.
   */
  function comparisonBase(w, list) {
    const t = when(w), metrics = new Map(), volumes = new Map();
    let sameTotal = 0, found = false;
    const earlier = (list || []).filter(x => x && x.session !== w.session && when(x) < t).sort((a,b) => when(b) - when(a));
    for (const x of earlier) {
      const sums = new Map(), byKey = Object.create(null);
      for (const s of sets(x)) {
        const id = s.key + '/' + s.log;
        byKey[s.key] = (byKey[s.key] || 0) + setVolume(s);
        if (s.type === 'warmup' || metrics.has(id)) continue;
        const n = sums.get(id) || 0;
        if (s.log === 'assisted_reps') {
          if (s.weight > 0) sums.set(id, n ? Math.min(n, s.weight) : s.weight);
        } else if (s.log !== 'weight_reps') {
          sums.set(id, n + (s.log === 'distance_time' || s.log === 'weight_distance'
            ? setDistance(s) : setDuration(s) || setReps(s)));
        }
      }
      for (const [id, value] of sums) if (value > 0) metrics.set(id, value);
      for (const key in byKey) {
        const value = Math.round(byKey[key]);
        if (value > 0 && !volumes.has(key)) volumes.set(key, { value, at: when(x) });
      }
      if (!found && x.name === w.name) {
        sameTotal = Object.values(byKey).reduce((sum, v) => sum + Math.round(v), 0);
        found = true;
      }
    }
    return { sameTotal, metrics, volumes };
  }

  function compareVolumes(w, list, base = comparisonBase(w, list)) {
    const nowBy = exerciseVolumes(w), byKey = Object.create(null);
    const total = Object.values(nowBy).reduce((a,b) => a + b, 0);
    for (const g of (w.kept || []).concat(w.moves || [])) {
      if (!g || !g.key) continue;
      const key = canonicalKey(g.key), last = base.volumes.get(key);
      const previous = last?.value || 0, now = nowBy[key] || 0;
      byKey[g.key] = byKey[key] = { now, previous, at: last?.at || 0, pct: percent(now, previous) };
    }
    const previous = base.sameTotal;
    return { total: { now: total, previous, pct: percent(total, previous) }, byKey };
  }

  // Do not erase an unmatched or different right-side prescription when collapsing live rows.
  function canMergeSides(rows, marks) {
    for (let i = 0; i < rows.length; i++) {
      const row = rows[i], m = marks[row[0]];
      if (row[3] || !m?.side) continue;
      const r = rows[++i], n = r && marks[r[0]];
      if (m.side !== 'L' || !r || r[3] || n?.side !== 'R' || row[1] !== r[1] || row[2] !== r[2] ||
          m.t !== n.t || m.d !== n.d || m.rpe !== n.rpe) return false;
    }
    return true;
  }

  // A single plan row denotes both sides. Never collapse unequal or unpaired prescriptions.
  function splitPlanRows(rows, enabled) {
    const out = [];
    for (let i = 0; i < rows.length; i++) {
      const row = rows[i];
      if (enabled && !row[6] && row[4] !== 'warmup') {
        for (const side of ['L', 'R']) out.push([0, row[1], row[2], 0, row[4] || '', row[5] || 0, side]);
      } else if (!enabled && row[6]) {
        const next = rows[++i];
        if (row[6] !== 'L' || next?.[6] !== 'R' || [1, 2, 4, 5].some(k => row[k] !== next[k])) return null;
        out.push(row.slice(0, row[5] ? 6 : row[4] ? 5 : 4));
      } else out.push(row);
    }
    return out.length <= 30 ? out : null;
  }

  /** Planned volume of a template: respects log, load (per_hand ×2) and sides (single/alternating ×2); warm-ups included. */
  function templateVolume(tpl) {
    let v = 0;
    for (const g of (tpl && tpl.moves) || []) {
      const meta = groupMeta(g);
      for (const row of g.sets || []) {
        v += setVolume({ weight: row[1] / 10, reps: row[2], log: meta.log, sides: meta.sides, load: meta.load, side: row[6] || '' });
      }
    }
    return Math.round(v);
  }

  // ---- records ---------------------------------------------------------------

  function emptyRecord(key, name, log) {
    return {
      key, name, log: log || 'weight_reps', sides: 'both', load: 'total', sessions: 0, first: 0, last: 0,
      maxWeight: null, e1rm: null, bestSet: null, bestSession: null, maxReps: null, repMax: {},
      maxAdded: null, bestTotalReps: null, minAssist: null,
      maxTime: null, bestSessionTime: null, maxDistance: null, bestPace: null,
    };
  }

  function better(current, value) { return !current || value > current.value; }
  function betterLower(current, value) { return !current || value < current.value; }

  function addToRecords(records, w) {
    const t = when(w), touched = Object.create(null);
    for (const s of working(w)) {
      const r = records[s.key] || (records[s.key] = emptyRecord(s.key, s.name, s.log));
      r.name = s.name;
      r.log = s.log;
      r.sides = s.sides || 'both';
      r.load = s.load || 'total';
      if (!touched[s.key]) {
        touched[s.key] = { log: s.log, volume: 0, totalReps: 0, totalTime: 0, totalDistance: 0 };
        r.sessions++;
        if (!r.first || t < r.first) r.first = t;
        if (t > r.last) r.last = t;
      }
      const vol = setVolume(s), effReps = setReps(s), dur = setDuration(s), dist = setDistance(s);
      touched[s.key].volume += vol;
      touched[s.key].totalReps += effReps;
      touched[s.key].totalTime += dur;
      touched[s.key].totalDistance += dist;
      const at = { session: w.session, date: t };

      if (s.log === 'weight_reps') {
        if (s.weight > 0 && better(r.maxWeight, s.weight)) r.maxWeight = Object.assign({ value: s.weight, reps: s.reps }, at);
        const est = e1rm(s.weight, s.reps, s.log);
        if (est > 0 && better(r.e1rm, est)) r.e1rm = Object.assign({ value: est, weight: s.weight, reps: s.reps }, at);
        const setVol = round1(vol);
        if (setVol > 0 && better(r.bestSet, setVol)) r.bestSet = Object.assign({ value: setVol, weight: s.weight, reps: s.reps }, at);
        if (s.reps > 0 && better(r.maxReps, s.reps)) r.maxReps = Object.assign({ value: s.reps, weight: s.weight }, at);
        if (s.weight > 0) for (const n of REP_MAX) {
          if (s.reps >= n && better(r.repMax[n], s.weight)) r.repMax[n] = Object.assign({ value: s.weight, reps: s.reps }, at);
        }
      } else if (s.log === 'bw_reps') {
        if (s.weight > 0 && better(r.maxAdded, s.weight)) r.maxAdded = Object.assign({ value: s.weight, reps: s.reps }, at);
        if (s.reps > 0 && better(r.maxReps, s.reps)) r.maxReps = Object.assign({ value: s.reps, weight: s.weight }, at);
      } else if (s.log === 'assisted_reps') {
        if (s.weight > 0 && betterLower(r.minAssist, s.weight)) r.minAssist = Object.assign({ value: s.weight, reps: s.reps }, at);
        if (s.reps > 0 && better(r.maxReps, s.reps)) r.maxReps = Object.assign({ value: s.reps, weight: s.weight }, at);
      } else if (s.log === 'reps') {
        if (s.reps > 0 && better(r.maxReps, s.reps)) r.maxReps = Object.assign({ value: s.reps, weight: 0 }, at);
      } else if (s.log === 'time') {
        if (dur > 0 && better(r.maxTime, dur)) r.maxTime = Object.assign({ value: dur, weight: s.weight }, at);
      } else if (s.log === 'weight_time') {
        if (s.weight > 0 && better(r.maxWeight, s.weight)) r.maxWeight = Object.assign({ value: s.weight, duration: dur }, at);
        if (dur > 0 && better(r.maxTime, dur)) r.maxTime = Object.assign({ value: dur, weight: s.weight }, at);
      } else if (s.log === 'distance_time') {
        const pace = setPace(s);
        if (pace > 0 && betterLower(r.bestPace, pace)) r.bestPace = Object.assign({ value: pace, distance: dist, duration: dur }, at);
      } else if (s.log === 'weight_distance') {
        if (s.weight > 0 && better(r.maxWeight, s.weight)) r.maxWeight = Object.assign({ value: s.weight, distance: dist }, at);
        if (dist > 0 && better(r.maxDistance, dist)) r.maxDistance = Object.assign({ value: dist, weight: s.weight }, at);
      }
    }
    for (const key in touched) {
      const acc = touched[key], r = records[key];
      const v = Math.round(acc.volume);
      if (acc.log === 'weight_reps' && v > 0 && better(r.bestSession, v)) {
        r.bestSession = { value: v, session: w.session, date: t };
      }
      if ((acc.log === 'bw_reps' || acc.log === 'reps') && acc.totalReps > 0 && better(r.bestTotalReps, acc.totalReps)) {
        r.bestTotalReps = { value: acc.totalReps, session: w.session, date: t };
      }
      if (acc.log === 'time' && acc.totalTime > 0 && better(r.bestSessionTime, acc.totalTime)) {
        r.bestSessionTime = { value: acc.totalTime, session: w.session, date: t };
      }
      if (acc.log === 'distance_time' && acc.totalDistance > 0 && better(r.maxDistance, acc.totalDistance)) {
        r.maxDistance = { value: acc.totalDistance, session: w.session, date: t };
      }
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
  const PR_BY_LOG = {
    weight_reps: [['maxWeight', '最大重量', false], ['e1rm', '估算 1RM', false], ['bestSet', '单组容量', false], ['bestSession', '单次容量', false]],
    bw_reps: [['maxAdded', '最大附加负重', false], ['maxReps', '最多次数', false], ['bestTotalReps', '单次总次数', false]],
    assisted_reps: [['minAssist', '最少辅助', true], ['maxReps', '最多次数', false]],
    reps: [['maxReps', '最多次数', false], ['bestTotalReps', '单次总次数', false]],
    time: [['maxTime', '最长时间', false], ['bestSessionTime', '累计时长', false]],
    weight_time: [['maxWeight', '最大负重', false], ['maxTime', '最长时间', false]],
    distance_time: [['maxDistance', '最远距离', false], ['bestPace', '最快配速', true]],
    weight_distance: [['maxWeight', '最大负重', false], ['maxDistance', '最远距离', false]],
  };

  /**
   * Records `w` set against the workouts before it. An exercise done for the first time sets no record,
   * so the list stays meaningful. Legacy bodyweight work (weight 0) counts its reps instead.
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
      const rules = PR_BY_LOG[cur.log] || PR_BY_LOG.weight_reps;
      for (const [kind, label, lower] of rules) {
        if (!cur[kind] || !prev[kind]) continue;
        const improved = lower ? cur[kind].value < prev[kind].value : cur[kind].value > prev[kind].value;
        if (improved) {
          const item = { key, name: cur.name, kind, label, value: cur[kind].value, previous: prev[kind].value,
            weight: cur[kind].weight, reps: cur[kind].reps };
          if (cur.load && cur.load !== 'total') item.load = cur.load;
          if (cur.sides && cur.sides !== 'both') item.sides = cur.sides;
          out.push(item);
        }
      }
      if (cur.log === 'weight_reps' && !cur.maxWeight && !prev.maxWeight && cur.maxReps && prev.maxReps && cur.maxReps.value > prev.maxReps.value) {
        out.push({ key, name: cur.name, kind: 'maxReps', label: '最多次数', value: cur.maxReps.value, previous: prev.maxReps.value });
      }
    }
    return out;
  }

  /** One exercise over time: a point per workout (top set, best e1RM, volume, duration, distance, pace) plus its records. */
  function exerciseHistory(history, key) {
    key = canonicalKey(key);
    const points = [];
    for (const w of chronological(history)) {
      const own = working(w).filter(s => s.key === key);
      if (!own.length) continue;
      let top = own[0], best = 0, volume = 0, reps = 0, duration = 0, distance = 0, bestPace = 0, minAssist = 0;
      for (const s of own) {
        if (s.weight > top.weight || (s.weight === top.weight && s.reps > top.reps)) top = s;
        best = Math.max(best, e1rm(s.weight, s.reps, s.log));
        volume += setVolume(s);
        reps += setReps(s);
        duration += setDuration(s);
        distance += setDistance(s);
        const p = setPace(s);
        if (p > 0 && (!bestPace || p < bestPace)) bestPace = p;
        if (s.log === 'assisted_reps' && s.weight > 0 && (!minAssist || s.weight < minAssist)) minAssist = s.weight;
      }
      for (const s of sets(w)) if (s.type === 'warmup' && s.key === key) volume += setVolume(s);
      points.push({
        session: w.session, date: when(w), log: own[0].log, sets: own.length, reps, volume: Math.round(volume),
        duration, distance, bestPace, minAssist,
        top: { weight: top.weight, reps: top.reps }, e1rm: best,
        detail: sets(w).filter(s => s.key === key).map(s => {
          const d = { weight: s.weight, reps: s.reps, type: s.type, rpe: s.rpe };
          if (s.distance > 0) d.distance = s.distance;
          if (s.side) d.side = s.side;
          return d;
        }),
      });
    }
    return { key, points, records: records(history)[key] || null };
  }

  // ---- periods ---------------------------------------------------------------

  function totals(list, catalog) {
    const map = catalogMap(catalog);
    const days = Object.create(null), parts = {}, muscles = {}, exercises = Object.create(null);
    let volume = 0, setsDone = 0, recoverySets = 0, reps = 0, duration = 0;
    for (const w of list) {
      days[dayKey(when(w))] = true;
      duration += Math.max(0, (w.endedAt || w.startedAt) - w.startedAt - (w.pausedMs || 0));
      for (const s of sets(w)) {
        const vol = setVolume(s);
        volume += vol;
        if (s.type === 'warmup') {
          // Warm-ups add their volume only: no sets, reps or muscle load.
          const ex = exercises[s.key] || (exercises[s.key] = { key: s.key, name: s.name, sets: 0, volume: 0 });
          ex.volume += vol;
          continue;
        }
        const r = setReps(s), rec = isRecovery(s.key, map);
        reps += r;
        if (rec) {
          recoverySets++;
        } else {
          setsDone++;
          const item = map[s.key];
          const part = (item && item.p) || '其他';
          parts[part] = (parts[part] || 0) + muscleSets(s);
          const m = (item && item.m) || {};
          for (const slug in m) muscles[slug] = round1((muscles[slug] || 0) + m[slug] * muscleSets(s));
        }
        const ex = exercises[s.key] || (exercises[s.key] = { key: s.key, name: s.name, sets: 0, volume: 0 });
        ex.sets++;
        ex.volume += vol;
      }
    }
    const top = Object.keys(exercises).map(k => exercises[k]).sort((a, b) => b.sets - a.sets || b.volume - a.volume);
    for (const ex of top) ex.volume = Math.round(ex.volume);
    return { workouts: list.length, days: Object.keys(days).length, volume: Math.round(volume), sets: setsDone, recoverySets,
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
      const duration = Math.max(0, (w.endedAt || w.startedAt) - w.startedAt - (w.pausedMs || 0));
      if (!longest || duration > longest.duration) longest = { session: w.session, name: w.name, date: when(w), duration };
      const minutes = d.getHours() * 60 + d.getMinutes();
      if (!earliest || minutes < earliest.minutes) earliest = { minutes, date: when(w) };
      if (!latest || minutes > latest.minutes) latest = { minutes, date: when(w) };
      for (const s of working(w)) {
        const weighted = s.log === 'weight_reps' || s.log === 'weight_time' || s.log === 'weight_distance';
        if (weighted && s.weight > 0 && (!heaviest || s.weight > heaviest.weight)) {
          heaviest = { key: s.key, name: s.name, weight: s.weight, reps: s.reps, date: when(w) };
        }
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
      for (const s of sets(w)) tonnes += setVolume(s) / 1000;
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

  // ---- smart replacement recommendations -------------------------------------

  /** Latest completed working set for `key` across `history`, used to prefill weight/reps/distance on replace. */
  function lastUsedSet(history, key) {
    key = canonicalKey(key);
    if (!key || !Array.isArray(history) || !history.length) return null;
    const ordered = history.slice().sort((a, b) => when(b) - when(a));
    for (const w of ordered) {
      const own = working(w).filter(s => s.key === key);
      if (!own.length) continue;
      // Prefer the heaviest / last working set as representative reference
      const s = own[own.length - 1];
      return {
        date: when(w), weight: s.weight, reps: s.reps, distance: s.distance || 0,
        log: s.log, load: s.load, sides: s.sides,
      };
    }
    return null;
  }

  function muscleOverlap(a, b) {
    const ma = (a && a.m) || {}, mb = (b && b.m) || {};
    let dot = 0, na = 0, nb = 0;
    for (const k in ma) { na += ma[k] * ma[k]; if (mb[k]) dot += ma[k] * mb[k]; }
    for (const k in mb) nb += mb[k] * mb[k];
    return na > 0 && nb > 0 ? dot / Math.sqrt(na * nb) : 0;
  }

  /**
   * Smart replacement recommendations for `sourceKey`.
   * Every catalog entry is a candidate, so a new exercise joins as soon as it has the usual fields:
   * `p` body part, `t` main target, `m` muscle weights; `al` (hand-picked alternatives) is optional.
   * Order: same main target, then muscle overlap, with `al` position and 90-day use as bonuses.
   * `part`: '' keeps the source's body part (plus its `al` picks), '全部' drops the part limit, any other value
   * limits to that part. `equipFilter`: '' | 'other' (not the source's equipment) | equipment name.
   * Exercises in `excludeKeys` (already in the workout) only fill in when nothing else is left.
   * `allow(ex)`: optional filter, e.g. what the current gym can do.
   */
  function recommendReplacements(sourceKey, opts) {
    const o = opts || {};
    const list = Array.isArray(o.catalog) ? o.catalog : (typeof root.EXERCISE_LIST !== 'undefined' ? root.EXERCISE_LIST : []);
    const map = catalogMap(o.catalog);
    sourceKey = canonicalKey(sourceKey);
    const source = map[sourceKey];
    const now = o.now || Date.now();
    const cutoff = now - 90 * DAY;
    const exclude = new Set(Array.from(o.excludeKeys || [], canonicalKey));
    const equipFilter = o.equipFilter || '';
    const limit = o.limit || 12;
    const part = o.part === '全部' ? '' : (o.part || (source && source.p) || '');
    const ownPart = !o.part || (source && o.part === source.p);

    const recent90 = Object.create(null);
    const lastByKey = Object.create(null);
    const orderedHist = Array.isArray(o.history) ? o.history.slice().sort((a, b) => when(b) - when(a)) : [];
    for (const w of orderedHist) {
      const t = when(w);
      for (const s of working(w)) {
        if (!lastByKey[s.key]) {
          lastByKey[s.key] = { date: t, weight: s.weight, reps: s.reps, distance: s.distance || 0, log: s.log, load: s.load, sides: s.sides };
        }
        if (t >= cutoff) recent90[s.key] = (recent90[s.key] || 0) + 1;
      }
    }

    const matchesEquip = ex => {
      if (!equipFilter) return true;
      if (equipFilter === 'other') return !source || ex.e !== source.e;
      return ex.e === equipFilter;
    };
    // Custom exercises without a muscle map have no real target to compare.
    const target = source && source.t && source.t !== '自定义动作' ? source.t : '';
    const curated = Object.create(null);
    if (source && Array.isArray(source.al)) source.al.forEach((k, i) => { if (!(k in curated)) curated[k] = i; });

    const scored = [];
    const seen = new Set([sourceKey]);
    if (source) seen.add(source.k);
    list.forEach((ex, order) => {
      if (!ex || !ex.k || seen.has(ex.k) || !matchesEquip(ex) || (o.allow && !o.allow(ex))) return;
      const pick = ex.k in curated ? curated[ex.k] : -1;
      const inPart = !part || ex.p === part;
      // The source's own picks may cross parts. An explicit other part shows only that part.
      if (!inPart && !(pick >= 0 && ownPart)) return;
      const sameTarget = !!target && ex.t === target;
      const sim = source ? muscleOverlap(source, ex) : 0;
      // Outside a body part, only exercises that share muscles with the source make sense.
      if (!part && !sameTarget && !(sim > 0) && pick < 0) return;
      seen.add(ex.k);
      const isExcluded = exclude.has(canonicalKey(ex.k));
      const isRecent = !!recent90[ex.k];
      const score = (sameTarget ? 50 : 0) + sim * 40 + (pick >= 0 ? 20 + Math.max(0, 10 - pick) : 0) +
        (isRecent ? 15 : 0) + (isExcluded ? -200 : 0);
      const reasons = [];
      if (sameTarget) reasons.push('主练' + ex.t);
      else if (sim >= 0.5) reasons.push('肌群相近');
      else if (pick >= 0) reasons.push('同模式替代');
      else if (ex.p) reasons.push('同为' + ex.p + '动作');
      if (source && ex.e && ex.e !== source.e) reasons.push('换用' + ex.e);
      else if (ex.e) reasons.push(ex.e);
      scored.push({
        key: ex.k, ex, score, order, curated: pick >= 0, recent: isRecent, excluded: isExcluded,
        reason: reasons.join(' · '), last: lastByKey[ex.k] || null,
      });
    });

    scored.sort((a, b) => b.score - a.score || a.order - b.order);
    const nonExcluded = scored.filter(c => !c.excluded);
    const pool = nonExcluded.length > 0 ? nonExcluded : scored;
    return pool.slice(0, limit);
  }

  const api = {
    canonicalKey, normalizeFrame, setAliases, storedKey, comparisonBase, sets, working, exerciseSets, weekOf, e1rm, summary, muscleLoad, muscleLevels, records, compareRecords, newRecords, recordsBySession, exerciseHistory,
    range, period, totals, streakWeeks, restDays, reportWindows, availableReports, report, reportList, homeReports, reportSeries,
    anniversary, milestones, milestonesOf, warmup, plates, dayKey, startOfWeek, setCustom,
    exerciseVolumes, compareVolumes, templateVolume, splitPlanRows, canMergeSides,
    groupMeta, setVolume, setReps, setDuration, setDistance, setPace, isRecovery,
    lastUsedSet, recommendReplacements,
    MILESTONE_WORKOUTS, MILESTONE_TONNES, REP_MAX, PR_KINDS, PR_BY_LOG,
  };
  root.GangjiStats = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})(typeof window !== 'undefined' ? window : globalThis);
