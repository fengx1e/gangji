'use strict';

/**
 * Coaching rules that run on the phone without any service. Pure functions: the page wires them in coach-tools.js,
 * node tests load them through module.exports.
 *
 *   loads      the weights a gym can actually load, so a suggestion never names one the plates cannot make
 *   progress   what to change in a plan move after the last sessions (weight, reps, sets or nothing, with the reason)
 *   nextSet    a suggestion for the next set while training, from the set just done
 *   fit        which plan moves the current gym cannot do, with replacements to choose from; adapt applies the choice
 *   estimate / trim   how long a plan takes, and the plan cut down to the minutes available today
 *   cycleWeek / applyCycle   multi-week plans: this week's load and set changes, and sets written as % of 1RM
 *
 * Weights in plan rows are tenths of a kg (row[1]); every function here takes and returns kg unless it says otherwise.
 */
(function (root) {
  const DAY = 86400000;
  const r1 = n => Math.round(n * 10) / 10;
  const FEELS = ['轻松', '适中', '吃力', '疲惫'];

  // ---- reachable loads ---------------------------------------------------------------------------------------------

  /**
   * `machine`: {step, pin, bar} as equipment.js resolves it for one exercise; `stock`: [[plate kg, pairs], …] of the gym.
   * Barbells with a plate inventory get the exact list of totals; pin stacks use their list; the rest move by `step`.
   */
  function loads(machine, stock) {
    const step = machine && machine.step > 0 ? machine.step : 2.5;
    let list = null;
    if (machine && machine.pin && machine.pin.length) list = machine.pin.slice().sort((a, b) => a - b);
    else if (machine && machine.bar > 0 && Array.isArray(stock) && stock.length) {
      const cap = Math.round((500 - machine.bar) / 2 * 100);
      let sums = new Set([0]);
      for (const [plate, pairs] of stock) {
        const p = Math.round(plate * 100);
        for (let i = 0; i < pairs && p > 0; i++) {
          const next = new Set(sums);
          for (const v of sums) if (v + p <= cap) next.add(v + p);
          sums = next;
        }
      }
      list = [...sums].map(v => r1(machine.bar + v / 50)).sort((a, b) => a - b);
      list = list.filter((v, i) => !i || v !== list[i - 1]);
    }
    const up = w => list ? list.find(v => v > w + 1e-9) ?? null : r1(w + step);
    const down = w => list ? [...list].reverse().find(v => v < w - 1e-9) ?? null : Math.max(0, r1(w - step));
    const floor = w => list ? [...list].reverse().find(v => v <= w + 1e-9) ?? (list[0] <= w ? list[0] : 0) : r1(Math.floor(w / step + 1e-9) * step);
    // A jump the plan step was not meant for: 60 → 70 kg when the step is 2.5 kg.
    const tooFar = (from, to) => to - from > Math.max(step * 2, from * 0.1, 2.5) + 1e-9;
    return { list, step, up, down, floor, tooFar };
  }

  // ---- progression -------------------------------------------------------------------------------------------------

  const top = s => (s[7] && s[7].max) || s[2];
  const bottom = s => (s[7] && s[7].min) || s[2];
  const total = sess => sess.sets.reduce((n, s) => n + s.reps, 0);

  /**
   * `g`: the plan move. `sessions`: the latest sessions of this plan for this move, newest first, each
   * {sets: [{weight, reps, rpe}], feel} with working sets only. `load`: loads() for the move.
   * Returns {kind, weights, reps, sets, reason}: kind is up | reps | down | deload | sets | hold.
   * RPE is used when it was recorded; without it the reps alone decide.
   */
  function progress(g, sessions, load) {
    const targets = g.sets.filter(s => s[4] !== 'warmup');
    const planned = targets.map(s => s[1] / 10);
    const hold = reason => ({ kind: 'hold', weights: planned, reason });
    if (!targets.length) return hold('');
    const rule = parseRule(g.rule);
    if (rule.kind === 'hold') return hold('这个动作设为不自动调整。');
    if (rule.kind !== 'auto') return byRule(rule, targets, planned, sessions, load, hold);
    if (sessions.length < 2) return hold('已记录 ' + sessions.length + ' 次。完成两次同计划训练后再看。');
    const matches = sess => sess.sets.length === targets.length && sess.sets.every((s, j) => Math.abs(s.weight - planned[j]) < 0.05);
    const hit = sess => matches(sess) && sess.sets.every((s, j) => s.reps >= top(targets[j]) && (!s.rpe || s.rpe <= 8));
    const miss = sess => matches(sess) && sess.sets.every((s, j) => s.reps < bottom(targets[j]) && (!s.rpe || s.rpe >= 9));
    const [a, b, c] = sessions;
    const tired = f => f === '吃力' || f === '疲惫';
    if (hit(a) && hit(b)) {
      if (tired(a.feel)) return hold('两次都达到目标，但上次练后感受为「' + a.feel + '」，这次先保持。');
      const next = planned.map(w => load.up(w));
      const blocked = next.findIndex((v, j) => v == null || load.tooFar(planned[j], v));
      if (blocked < 0) return { kind: 'up', weights: next, reason: '连续两次达到每组目标次数' + (a.sets.some(s => s.rpe) ? '，RPE ≤ 8' : '') };
      const reps = targets.map(s => Math.min(30, top(s) + 2));
      const v = next[blocked];
      return { kind: 'reps', weights: planned, reps,
        reason: (v == null ? '当前场地配不出更重的 ' : '下一档 ' + v + ' kg 跳幅过大，') + '先把每组次数目标加 2，做满再加重。' };
    }
    if (miss(a) && miss(b)) {
      const next = planned.map(w => load.down(w) ?? w);
      return { kind: 'down', weights: next, reason: '连续两次低于目标下限' + (a.sets.some(s => s.rpe) ? '，RPE ≥ 9' : '') };
    }
    if (c && matches(a) && matches(b) && matches(c) && total(a) <= total(c) && !hit(a)) {
      const next = planned.map(w => load.floor(w * 0.9));
      if (next.some((v, j) => v < planned[j])) return { kind: 'deload', weights: next, reason: '连续三次重量相同、总次数没有增加。减约 10% 重新爬坡。' };
    }
    if (a.feel === '疲惫' && b.feel === '疲惫' && targets.length > 2)
      return { kind: 'sets', weights: planned.slice(0, -1), sets: -1, reason: '连续两次练后感受为「疲惫」，先减一组。' };
    const ranged = targets.some(s => s[7] && s[7].max > s[7].min);
    if (!matches(a)) return hold('上次的组数或重量与计划不同，按计划完成两次后再判断。');
    return hold(ranged ? '在目标区间内继续加次数，每组都做到上限后再加重。' : '还没有连续两次做满每组目标次数。');
  }

  // ---- the user's own rule for one move -----------------------------------------------------------------------------

  /**
   * A plan move's `rule`: '' (自动), 'hold', or 'linear|double:step kg:failures in a row:drop %'.
   *   linear  每次每组都做满目标次数就加 step kg
   *   double  每组都做到区间上限才加 step kg，加重后次数回到下限
   * Both lower the weight by drop % after `fails` sessions in a row below the target. Unknown text means 自动.
   */
  function parseRule(text) {
    if (text === 'hold') return { kind: 'hold' };
    const m = /^(linear|double):(\d{1,2}(?:\.\d{1,2})?):([1-5]):(\d{1,2})$/.exec(text || '');
    if (!m || +m[2] < 0.25 || +m[2] > 50 || +m[4] < 5 || +m[4] > 30) return { kind: 'auto' };
    return { kind: m[1], step: +m[2], fails: +m[3], drop: +m[4] };
  }
  function formatRule(r) {
    return !r || r.kind === 'auto' ? '' : r.kind === 'hold' ? 'hold' : r.kind + ':' + r.step + ':' + r.fails + ':' + r.drop;
  }
  /** Short label for a rule: 自动 · 不自动调整 · 做满 +2.5 kg · 双重渐进 +2.5 kg. */
  function ruleLabel(text) {
    const r = parseRule(text);
    return r.kind === 'auto' ? '自动判断' : r.kind === 'hold' ? '不自动调整' : (r.kind === 'linear' ? '做满 +' : '双重渐进 +') + r.step + ' kg';
  }

  function byRule(rule, targets, planned, sessions, load, hold) {
    const [a] = sessions;
    if (!a) return hold('按你的规则：还没有这个计划的记录。');
    const matches = sess => sess.sets.length === targets.length && sess.sets.every((s, j) => Math.abs(s.weight - planned[j]) < 0.05);
    if (!matches(a)) return hold('上次的组数或重量与计划不同，按计划完成一次后再判断。');
    const done = sess => sess.sets.every((s, j) => s.reps >= top(targets[j]));
    const failed = sess => sess.sets.some((s, j) => s.reps < bottom(targets[j]));
    let misses = 0;
    while (misses < sessions.length && matches(sessions[misses]) && failed(sessions[misses])) misses++;
    if (misses >= rule.fails) {
      const next = planned.map(w => { const v = load.floor(w * (1 - rule.drop / 100)); return v < w ? v : load.down(w) ?? w; });
      return { kind: 'deload', weights: next, reason: '按你的规则：连续 ' + misses + ' 次没完成目标，降 ' + rule.drop + '%。' };
    }
    if (done(a)) {
      const next = planned.map(w => { const v = load.floor(w + rule.step + 1e-9); return v > w ? v : load.up(w); });
      if (next.some(v => v == null)) return hold('按你的规则该加 ' + rule.step + ' kg，但当前场地配不出更重的重量。');
      const range = targets.some(s => s[7] && s[7].max > s[7].min);
      return { kind: 'up', weights: next, reset: rule.kind === 'double' && range,
        reason: '按你的规则：上次每组都做到' + (rule.kind === 'double' ? '区间上限' : '目标次数') + '，加 ' + rule.step + ' kg' +
          (rule.kind === 'double' && range ? '，次数回到下限重新爬' : '') + '。' };
    }
    if (misses) return hold('按你的规则：上次没完成，下次同重量再试；连续 ' + rule.fails + ' 次没完成才降重。');
    return hold(rule.kind === 'double' ? '按你的规则：每组都做到区间上限后再加重。' : '按你的规则：每组都做满目标次数后再加重。');
  }

  /** The feel the user marked after a workout, from the session note 「【感受 · 吃力】 …」. */
  function feelOf(record) {
    const m = /^【感受 · (轻松|适中|吃力|疲惫)】/.exec((record && record.notes && record.notes._session) || '');
    return m ? m[1] : '';
  }

  // ---- next set while training -------------------------------------------------------------------------------------

  /**
   * `done`: {weight, reps, rpe} of the set just finished; `next`: the next planned row of the same move; `load`: loads().
   * Returns {weight, text} or null when the plan should stand.
   */
  function nextSet(done, next, load) {
    if (!done || !next || Math.abs(next[1] / 10 - done.weight) > 0.05 || !(done.weight > 0)) return null;
    const hi = top(next), lo = bottom(next);
    if (done.reps >= hi && ((done.rpe && done.rpe <= 7) || (!done.rpe && done.reps >= hi + 2))) {
      const v = load.up(done.weight);
      if (v == null || load.tooFar(done.weight, v)) return null;
      return { weight: v, text: done.rpe ? 'RPE ' + done.rpe + ' 还有余力' : '比目标多做 ' + (done.reps - hi) + ' 次' };
    }
    if (done.reps < lo && (!done.rpe || done.rpe >= 9)) {
      const v = load.down(done.weight);
      if (v == null) return null;
      return { weight: v, text: '上一组少于 ' + lo + ' 次' };
    }
    return null;
  }

  // ---- fitting a plan to the gym -----------------------------------------------------------------------------------

  /**
   * Moves the gym cannot do. `lacking(key)`: missing equipment names ([] fits, null unknown, e.g. own exercises);
   * `recommend(key, used)`: replacements the gym can do. Returns [{i, key, name, lacking, options}].
   */
  function fit(plan, lacking, recommend) {
    const used = plan.moves.map(g => g.key);
    const out = [];
    plan.moves.forEach((g, i) => {
      const miss = lacking(g.key);
      if (!miss || !miss.length) return;
      out.push({ i, key: g.key, name: g.name, lacking: miss, options: recommend(g.key, used).slice(0, 3) });
    });
    return out;
  }

  /**
   * The plan with each problem resolved: choice = {i: 'keep' | 'drop' | exercise}. A replacement keeps the set
   * count, set types and rep targets; its weight comes from `last(key)` (the new exercise's own history) or stays blank.
   */
  function adapt(plan, choices, meta, last) {
    const p = JSON.parse(JSON.stringify(plan));
    const drop = new Set();
    for (const [i, choice] of Object.entries(choices)) {
      if (choice === 'drop') { drop.add(+i); continue; }
      if (!choice || choice === 'keep') continue;
      const g = p.moves[i], x = choice, m = meta(x), prev = last(x.k);
      const timed = /time/.test(m.log), distance = m.log === 'weight_distance';
      const sameLog = (g.log || 'weight_reps') === m.log;
      const kg = prev && /weight|bw|assisted/.test(m.log) ? Math.round(prev.weight * 10) : 0;
      const sets = g.sets.filter(s => s[6] !== 'R').map(s => {
        const row = [0, kg, sameLog ? s[2] : timed ? 30 : distance ? 0 : x.r || 10, 0, s[4] || '', s[5] || 0];
        if (s[7]) row.push('', s[7]);
        return row;
      });
      p.moves[i] = { key: x.k, name: x.n, ...m, sets, circuit: g.circuit, rest: g.rest };
      if (p.moves[i].circuit == null) delete p.moves[i].circuit;
      if (p.moves[i].rest == null) delete p.moves[i].rest;
    }
    p.moves = p.moves.filter((_, i) => !drop.has(i));
    return p;
  }

  // ---- time ----------------------------------------------------------------------------------------------------------

  const restOf = (plan, g, s) => (s[7] && s[7].rest != null ? s[7].rest : g.rest != null ? g.rest : plan.restSeconds || 0);
  const workOf = (g, s) => /time/.test(g.log || '') ? s[2] : Math.max(20, (s[2] || 8) * 3);

  const CHANGE = 60;
  /**
   * Seconds a plan takes: each set's work, the rest after it except the very last, and a minute to set up each next
   * exercise (a circuit counts once: its moves are set up together).
   */
  function estimate(plan) {
    let sec = 0;
    const rows = plan.moves.flatMap(g => g.sets.map(s => [g, s]));
    rows.forEach(([g, s], i) => { sec += workOf(g, s) + (i < rows.length - 1 ? restOf(plan, g, s) : 0); });
    const blocks = plan.moves.filter((g, i) => !g.circuit || !i || plan.moves[i - 1].circuit !== g.circuit).length;
    return sec + Math.max(0, blocks - 1) * CHANGE;
  }

  /**
   * The plan cut to about `minutes`: sets come off the last unkept moves first, a move goes when it is down to one set,
   * and kept moves (indices in `keep`) lose sets only down to two. Returns {plan, removed: [{name, sets, whole}], seconds}.
   */
  function trim(plan, minutes, keep) {
    const p = JSON.parse(JSON.stringify(plan)), budget = minutes * 60, removed = new Map();
    const tag = (i, whole) => { const r = removed.get(i) || { name: p.moves[i].name, sets: 0, whole: false }; r.sets++; r.whole = whole; removed.set(i, r); };
    const work = g => g.sets.filter(s => s[4] !== 'warmup').length;
    const alive = new Set(p.moves.map((_, i) => i));
    const view = () => ({ ...p, moves: p.moves.filter((_, i) => alive.has(i)) });
    while (estimate(view()) > budget) {
      const order = [...alive].reverse();
      let i = order.find(j => !keep.has(j) && work(p.moves[j]) > 1);
      if (i != null) { const g = p.moves[i]; g.sets.splice(g.sets.map(s => s[4] !== 'warmup').lastIndexOf(true), 1); tag(i, false); continue; }
      i = order.find(j => !keep.has(j));
      if (i != null && alive.size > 1) { alive.delete(i); tag(i, true); continue; }
      i = order.find(j => work(p.moves[j]) > 2);
      if (i == null) break;
      const g = p.moves[i]; g.sets.splice(g.sets.map(s => s[4] !== 'warmup').lastIndexOf(true), 1); tag(i, false);
    }
    const out = view();
    return { plan: out, removed: [...removed.entries()].sort((x, y) => x[0] - y[0]).map(([, r]) => r), seconds: estimate(out) };
  }

  // ---- cycles and % of 1RM -------------------------------------------------------------------------------------------

  /** {index, week, count} for `now`, or null without a cycle. Week 1 starts on the day the cycle was set. */
  function cycleWeek(cycle, now) {
    if (!cycle || !Array.isArray(cycle.weeks) || !cycle.weeks.length || !(cycle.since > 0)) return null;
    const n = Math.max(0, Math.floor((now - cycle.since) / (7 * DAY)));
    const index = n % cycle.weeks.length;
    return { index, week: cycle.weeks[index], count: cycle.weeks.length, round: Math.floor(n / cycle.weeks.length) + 1 };
  }

  /**
   * The plan as this week asks: working-set weights × week.load %, a set added (a copy of the last working set) or
   * removed per week.sets, the week's target RPE on every working set, and rows with target.pct written as that % of
   * `e1rm(key)`. `floor(kg, g)` rounds to what
   * the gym can load. Warm-ups stay as planned. Without a week only % rows change.
   */
  function applyCycle(plan, week, e1rm, floor) {
    const p = JSON.parse(JSON.stringify(plan));
    const load = week ? (week.load || 100) / 100 : 1, delta = week ? week.sets || 0 : 0;
    for (const g of p.moves) {
      const max = e1rm(g.key);
      for (const s of g.sets) {
        if (s[4] === 'warmup') continue;
        let kg = s[1] / 10;
        if (s[7] && s[7].pct && max > 0) kg = max * s[7].pct / 100;
        if (kg > 0 && (load !== 1 || (s[7] && s[7].pct && max > 0))) s[1] = Math.round(floor(kg * load, g) * 10);
        if (week && week.rpe) {
          while (s.length < 7) s.push(s.length === 5 ? 0 : '');
          s[7] = { ...(s[7] || { min: s[2], max: s[2] }), effort: week.rpe };
        }
      }
      const work = g.sets.map((s, i) => [s, i]).filter(([s]) => s[4] !== 'warmup');
      if (delta > 0 && work.length) for (let k = 0; k < delta && g.sets.length < 30; k++) g.sets.push(JSON.parse(JSON.stringify(work.at(-1)[0])));
      if (delta < 0) for (let k = 0; k < -delta && g.sets.filter(s => s[4] !== 'warmup').length > 1; k++)
        g.sets.splice(g.sets.map(s => s[4] !== 'warmup').lastIndexOf(true), 1);
    }
    return p;
  }

  /** Best estimated 1RM of `key` in the last `days` days of history, from working sets. */
  function bestE1rm(history, key, stats, now, days) {
    const since = (now || Date.now()) - (days || 120) * DAY;
    let best = 0;
    for (const w of history || []) {
      if ((w.startedAt || 0) < since) continue;
      for (const s of stats.working(w)) if (s.key === stats.canonicalKey(key) && s.log === 'weight_reps')
        best = Math.max(best, stats.e1rm(s.weight, s.reps, s.log) || 0);
    }
    return r1(best);
  }

  // ---- strength level -------------------------------------------------------------------------------------------

  /**
   * Thresholds for 入门, 新手, 中级, 进阶, 精英: multiples of bodyweight for an estimated 1RM, strict reps for pull-ups.
   * Rounded from the bodyweight-ratio standards lifting communities commonly share; a rough reference, not a test.
   */
  const STRENGTH = [
    { id: 'squat', name: '深蹲', keys: ['barbell-squat'], male: [0.75, 1.25, 1.5, 2.25, 2.75], female: [0.5, 0.75, 1.25, 1.5, 2] },
    { id: 'bench', name: '卧推', keys: ['barbell-bench-press'], male: [0.5, 0.75, 1, 1.5, 2], female: [0.25, 0.5, 0.75, 1, 1.5] },
    { id: 'deadlift', name: '硬拉', keys: ['barbell-deadlift', 'sumo-deadlift'], male: [1, 1.5, 2, 2.5, 3], female: [0.5, 1, 1.25, 1.75, 2.5] },
    { id: 'press', name: '推举', keys: ['barbell-overhead-press'], male: [0.35, 0.55, 0.75, 1, 1.3], female: [0.2, 0.35, 0.5, 0.75, 1] },
    { id: 'row', name: '划船', keys: ['barbell-bent-over-row-overhand', 'barbell-bent-over-row', 'pendlay-row'],
      male: [0.5, 0.75, 1, 1.5, 1.75], female: [0.25, 0.4, 0.65, 0.9, 1.2] },
    { id: 'pullup', name: '引体向上', keys: ['pull-ups'], reps: true, male: [1, 5, 10, 18, 25], female: [1, 2, 6, 12, 18] }
  ];
  const LEVELS = ['入门', '新手', '中级', '进阶', '精英'];

  /**
   * Where a value sits: level 0 (below 入门) … 5 (精英), and what the next band needs. The scale has five bands,
   * 入门 from t[0] to t[1] … 精英 from t[4]; pos 0…1 places the marker inside its band (0 below 入门).
   */
  function standing(value, t) {
    const level = t.filter(x => value >= x).length;
    const lo = t[Math.max(0, level - 1)], hi = level >= 5 ? t[4] * 2 - t[3] : t[level];
    const pos = level ? (level - 1 + Math.min(1, (value - lo) / (hi - lo || 1))) / 5 : 0;
    return { level, pos, next: level < 5 ? { name: LEVELS[level], at: t[level] } : null };
  }

  /**
   * Best estimated 1RM (or pull-up reps) of each standard lift in the last `days`, against bodyweight and sex.
   * Lifts never trained are left out; weighted lifts without a bodyweight come back with level null.
   */
  function strength(history, stats, bodyweight, sex, now, days) {
    const since = (now || Date.now()) - (days || 180) * DAY, female = sex === 'female', out = [];
    for (const lift of STRENGTH) {
      const keys = new Set(lift.keys.map(stats.canonicalKey));
      let best = 0, key = '';
      for (const w of history || []) {
        if ((w.startedAt || 0) < since) continue;
        for (const s of stats.working(w)) {
          if (!keys.has(s.key)) continue;
          const v = lift.reps ? (s.weight > 0 ? 0 : s.reps) : stats.e1rm(s.weight, s.reps, s.log) || 0;
          if (v > best) { best = v; key = s.key; }
        }
      }
      if (!best) continue;
      const t = female ? lift.female : lift.male, row = { id: lift.id, name: lift.name, key, value: r1(best), reps: !!lift.reps };
      if (lift.reps) Object.assign(row, standing(best, t), { need: null });
      else if (bodyweight > 0) {
        const st = standing(best / bodyweight, t);
        Object.assign(row, st, { ratio: Math.round(best / bodyweight * 100) / 100 });
        if (st.next) st.next.at = Math.ceil(st.next.at * bodyweight * 2) / 2;
      } else Object.assign(row, { level: null });
      if (row.next) row.need = r1(row.next.at - best);
      out.push(row);
    }
    return out;
  }

  const api = { loads, progress, parseRule, formatRule, ruleLabel, feelOf, nextSet, fit, adapt, estimate, trim, cycleWeek, applyCycle, bestE1rm, FEELS,
    STRENGTH, LEVELS, standing, strength };
  root.GangjiCoach = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})(typeof window !== 'undefined' ? window : globalThis);
