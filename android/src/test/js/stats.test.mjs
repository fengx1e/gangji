import test from 'node:test';
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';

const require = createRequire(import.meta.url);
const S = require('../../main/assets/stats.js');

const CATALOG = [
  { k: 'ex_0025', p: '胸部', m: { chest: 1, triceps: 0.5, deltoids: 0.5 } },
  { k: 'ex_0043', p: '腿部', m: { quadriceps: 1, gluteal: 0.75, hamstring: 0.5 } },
  { k: 'ex_0662', p: '胸部', m: { chest: 1, triceps: 0.5 } },
];

let seq = 0;
/** groups: [[key, [[kg, reps, done?, type?, rpe?], ...]], ...] */
function workout(date, groups, minutes = 60) {
  const start = date.getTime();
  const marks = {}, moves = [];
  let id = 1;
  for (const [key, rows] of groups) {
    moves.push({ key, name: key, sets: rows.map(([kg, reps, done = 1, type, rpe]) => {
      if (type || rpe) marks[id] = Object.assign(type ? { t: type } : {}, rpe ? { rpe } : {});
      return [id++, Math.round(kg * 10), reps, done];
    }) });
  }
  return { session: 's' + (++seq), name: '训练', startedAt: start, endedAt: start + minutes * 60000, moves, kept: [], marks };
}
const at = (y, m, d, h = 18) => new Date(y, m - 1, d, h);

test('warm-up sets count toward volume but not toward sets, muscle load or records', () => {
  const w = workout(at(2026, 3, 2), [['ex_0025', [[20, 10, 1, 'warmup'], [60, 5, 1, 'warmup'], [100, 5], [100, 5, 0], [80, 10, 1, 'drop', 9]]]]);
  const sum = S.summary(w, CATALOG);
  assert.equal(sum.sets, 2);
  assert.equal(sum.warmups, 2);
  // 200 + 300 warm-up + 500 + 800 working; the unfinished set never counts
  assert.equal(sum.volume, 1800);
  assert.equal(sum.exercises[0].volume, 1800);
  assert.equal(sum.duration, 3600000);
  assert.deepEqual(sum.muscles, { chest: 2, triceps: 1, deltoids: 1 });
  assert.equal(sum.best.e1rm, 116.7);
  const rec = S.records([w]).ex_0025;
  assert.equal(rec.maxWeight.value, 100);
  assert.equal(rec.bestSet.value, 800);
  assert.equal(rec.repMax[5].value, 100);
  assert.equal(rec.repMax[10].value, 80);
  assert.equal(rec.repMax[12], undefined);
});

test('muscle shading follows absolute working-set levels', () => {
  assert.deepEqual(S.muscleLevels({ chest: 12, triceps: 6, deltoids: 3, abs: 1, neck: 0 }),
    { chest: 4, triceps: 3, deltoids: 2, abs: 1 });
  const sets = Array.from({ length: 4 }, () => [100, 5]);
  const w = workout(at(2026, 3, 2), [['ex_0043', sets]]);
  assert.deepEqual(S.muscleLevels(S.muscleLoad(w, CATALOG)), { quadriceps: 2, gluteal: 2, hamstring: 1 });
});

test('epley estimate is only trusted up to 12 reps', () => {
  assert.equal(S.e1rm(100, 1), 100);
  assert.equal(S.e1rm(100, 10), 133.3);
  assert.equal(S.e1rm(100, 13), 0);
  assert.equal(S.e1rm(0, 5), 0);
});

test('new records compare with earlier workouts only, and a first attempt sets none', () => {
  const a = workout(at(2026, 3, 2), [['ex_0025', [[100, 5]]], ['ex_0662', [[0, 20]]]]);
  const b = workout(at(2026, 3, 5), [['ex_0025', [[105, 3], [90, 10]]], ['ex_0662', [[0, 25]]], ['ex_0043', [[140, 5]]]]);
  assert.deepEqual(S.newRecords(a, [a, b]), []);
  const prs = S.newRecords(b, [a, b]);
  const kinds = prs.map(p => p.key + ':' + p.kind).sort();
  assert.deepEqual(kinds, ['ex_0025:bestSession', 'ex_0025:bestSet', 'ex_0025:e1rm', 'ex_0025:maxWeight', 'ex_0662:maxReps']);
  assert.equal(prs.find(p => p.kind === 'maxWeight').previous, 100);
  assert.deepEqual(S.recordsBySession([b, a])[b.session].length, 5);
});

test('exercise history gives one point per workout in date order', () => {
  const a = workout(at(2026, 3, 9), [['ex_0025', [[100, 5], [100, 4]]]]);
  const b = workout(at(2026, 3, 2), [['ex_0025', [[95, 5]]]]);
  const h = S.exerciseHistory([a, b], 'ex_0025');
  assert.deepEqual(h.points.map(p => p.top.weight), [95, 100]);
  assert.equal(h.points[1].volume, 900);
  assert.equal(h.records.sessions, 2);
  const w = workout(at(2026, 3, 12), [['ex_0025', [[40, 10, 1, 'warmup'], [102.5, 5]]]]);
  const withWarmup = S.exerciseHistory([a, b, w], 'ex_0025').points[2];
  assert.deepEqual(withWarmup.detail.map(s => s.type), ['warmup', '']);
  assert.equal(withWarmup.sets, 1);
  assert.equal(withWarmup.top.weight, 102.5);
});

test('periods compare with the previous period and with the same elapsed span', () => {
  const history = [
    workout(at(2026, 2, 3), [['ex_0025', [[100, 5]]]]),
    workout(at(2026, 2, 20), [['ex_0025', [[100, 5]]]]),
    workout(at(2026, 3, 4), [['ex_0025', [[100, 5], [100, 5]]]]),
  ];
  const p = S.period(history, 'month', at(2026, 3, 10, 12).getTime(), CATALOG);
  assert.equal(p.current.workouts, 1);
  assert.equal(p.previous.workouts, 2);
  assert.equal(p.sameSpan.workouts, 1);
  assert.equal(p.change.volume.diff, 0);
  assert.equal(p.changeSameSpan.volume.ratio, 100);
  assert.deepEqual(p.current.parts, { 胸部: 2 });
  const week = S.period(history, 'week', at(2026, 3, 4).getTime(), CATALOG);
  assert.equal(new Date(week.start).getDay(), 1);
  assert.equal(S.period(history, 'all', Date.now(), CATALOG).current.workouts, 3);
});

test('week streak counts Monday-based weeks and tolerates an open current week', () => {
  const history = [at(2026, 2, 16), at(2026, 2, 25), at(2026, 3, 1, 21), at(2026, 3, 5), at(2026, 1, 5)]
    .map(d => workout(d, [['ex_0025', [[50, 5]]]]));
  // weeks of 16 Feb, 23 Feb (25 Feb and Sunday 1 Mar), 2 Mar; Monday 9 Mar has nothing yet
  assert.deepEqual(S.streakWeeks(history, at(2026, 3, 10).getTime()), { current: 3, longest: 3, thisWeek: false });
  assert.equal(S.streakWeeks(history, at(2026, 3, 18).getTime()).current, 0);
  assert.equal(S.restDays(history, at(2026, 3, 10, 8).getTime()), 5);
  assert.equal(S.restDays([], Date.now()), -1);
});

test('review windows open on the agreed dates', () => {
  const kinds = d => S.reportWindows(d.getTime()).map(w => w.kind + ':' + w.year + (w.month ? '-' + w.month : ''));
  assert.deepEqual(kinds(at(2026, 3, 1)), ['month:2026-2']);
  assert.deepEqual(kinds(at(2026, 3, 8)), []);
  assert.deepEqual(kinds(at(2026, 1, 3)), ['month:2025-12', 'year:2025']);
  assert.deepEqual(kinds(at(2026, 6, 24)), []);
  assert.deepEqual(kinds(at(2026, 6, 25)), ['half:2026']);
  assert.deepEqual(kinds(at(2026, 7, 6)), ['month:2026-6', 'half:2026']);
  assert.deepEqual(kinds(at(2026, 7, 16)), []);
  assert.deepEqual(kinds(at(2026, 12, 15)), ['year:2026']);
  assert.deepEqual(kinds(at(2026, 1, 16)), []);
});

test('the year review needs ten workouts and lists records, favourites and extremes', () => {
  const history = [];
  for (let i = 0; i < 9; i++) history.push(workout(at(2026, 1 + i, 6, 7 + i), [['ex_0025', [[80 + i * 2.5, 5]]]], 45 + i));
  history.push(workout(at(2025, 12, 1), [['ex_0025', [[70, 5]]]]));
  let open = S.availableReports(history, at(2026, 12, 20).getTime(), CATALOG);
  assert.equal(open.length, 1);
  assert.equal(open[0].available, false);
  history.push(workout(at(2026, 11, 2, 21), [['ex_0025', [[110, 3]]]], 90));
  open = S.availableReports(history, at(2026, 12, 20).getTime(), CATALOG);
  assert.equal(open[0].available, true);
  const r = open[0].report;
  assert.equal(r.current.workouts, 10);
  assert.equal(r.previous.workouts, 1);
  assert.equal(r.heaviest.weight, 110);
  assert.equal(r.longest.duration, 90 * 60000);
  assert.equal(r.earliest.minutes, 7 * 60);
  assert.equal(r.latest.minutes, 21 * 60);
  assert.equal(r.prExercises, 1);
  assert.ok(r.prs.length >= 10);
  assert.equal(r.firstTimeInPeriod, false);
});

test('anniversary and milestones', () => {
  const first = workout(at(2024, 2, 29), [['ex_0043', [[100, 10]]]]);
  assert.equal(S.anniversary([first], at(2025, 2, 28).getTime()).today, true);
  assert.equal(S.anniversary([first], at(2026, 3, 1).getTime()).today, false);
  assert.equal(S.anniversary([first], at(2026, 2, 28).getTime()).years, 2);
  assert.equal(S.anniversary([], Date.now()), null);

  const history = [];
  for (let i = 0; i < 12; i++) history.push(workout(new Date(2026, 0, 1 + i, 18), [['ex_0043', [[100, 10]]]]));
  const m = S.milestones(history);
  assert.deepEqual(m.reached.map(r => r.kind + r.value), ['workouts10', 'tonnes10']);
  assert.equal(m.reached[0].session, history[9].session);
  assert.deepEqual(m.next, { workouts: 50, tonnes: 50 });
  assert.equal(m.tonnes, 12);
  assert.deepEqual(S.milestonesOf(history[9], history).map(r => r.kind), ['workouts', 'tonnes']);
  assert.deepEqual(S.milestonesOf(history[10], history), []);
});

test('warm-up ramp and plate maths', () => {
  assert.deepEqual(S.warmup(100), [{ weight: 20, reps: 10 }, { weight: 40, reps: 5 }, { weight: 60, reps: 3 }, { weight: 80, reps: 2 }]);
  assert.deepEqual(S.warmup(40), [{ weight: 20, reps: 10 }, { weight: 25, reps: 3 }, { weight: 32.5, reps: 2 }]);
  assert.deepEqual(S.warmup(20), []);
  assert.deepEqual(S.warmup(30, { bar: 0 }), [{ weight: 15, reps: 8 }, { weight: 20, reps: 4 }, { weight: 25, reps: 2 }]);
  assert.deepEqual(S.plates(102.5), { perSide: [25, 15, 1.25], achieved: 102.5, remainder: 0 });
  assert.deepEqual(S.plates(101), { perSide: [25, 15], achieved: 100, remainder: 1 });
  assert.deepEqual(S.plates(15), { perSide: [], achieved: 20, remainder: 0 });
  assert.deepEqual(S.plates(60, { bar: 15, plates: [10, 5] }), { perSide: [10, 10], achieved: 55, remainder: 5 });
});

test('exercise sets keep workout order, warm-ups and set types', () => {
  const w = workout(at(2026, 3, 2), [
    ['ex_0025', [[20, 10, 1, 'warmup'], [100, 5], [100, 5, 0], [80, 10, 1, 'drop']]],
    ['ex_0043', [[140, 5], [140, 4, 1, 'failure']]],
  ]);
  assert.deepEqual(S.exerciseSets(w), [
    { key: 'ex_0025', name: 'ex_0025', working: 2, sets: [
      { weight: 20, reps: 10, type: 'warmup' }, { weight: 100, reps: 5, type: '' }, { weight: 80, reps: 10, type: 'drop' }] },
    { key: 'ex_0043', name: 'ex_0043', working: 2, sets: [
      { weight: 140, reps: 5, type: '' }, { weight: 140, reps: 4, type: 'failure' }] },
  ]);
});

test('the week of a workout spans Monday to Sunday and shades by weekly working sets', () => {
  const list = [
    workout(at(2026, 3, 1), [['ex_0025', [[100, 5], [100, 5]]]]), // Sunday, previous week
    workout(at(2026, 3, 2), [['ex_0025', [[100, 5], [100, 5], [100, 5], [100, 5], [100, 5], [100, 5]]]]),
    workout(at(2026, 3, 4), [['ex_0662', [[30, 10], [30, 10], [30, 10], [30, 10], [20, 10, 1, 'warmup']]]]),
    workout(at(2026, 3, 8, 20), [['ex_0043', [[140, 5]]]]), // Sunday, same week
    workout(at(2026, 3, 9), [['ex_0043', [[140, 5]]]]), // next Monday
  ];
  const week = S.weekOf(list, at(2026, 3, 4).getTime(), CATALOG);
  assert.equal(week.start, at(2026, 3, 2, 0).getTime());
  assert.equal(week.end, at(2026, 3, 9, 0).getTime());
  assert.equal(week.totals.workouts, 3);
  assert.equal(week.totals.muscles.chest, 10);
  assert.equal(week.levels.chest, 4);
  assert.equal(week.levels.triceps, 2); // 6 × 0.5 + 4 × 0.5 = 5 sets
  assert.equal(week.levels.quadriceps, 1);
});

test('history lists every trained month and year; running ones report up to now against the same span', () => {
  const history = [
    workout(at(2025, 11, 3), [['ex_0025', [[60, 5]]]]),
    workout(at(2025, 12, 2), [['ex_0025', [[60, 5]]]]),
    workout(at(2025, 12, 20), [['ex_0025', [[60, 5]]]]),
    workout(at(2026, 1, 2), [['ex_0025', [[62.5, 5]]]]),
    workout(at(2026, 1, 3), [['ex_0025', [[62.5, 5]]]]),
  ];
  const now = at(2026, 1, 4, 12).getTime();
  const list = S.reportList(history, now);
  assert.deepEqual(list.months.map(m => m.year + '-' + m.month + (m.current ? '*' : '') + ':' + m.workouts),
    ['2026-1*:2', '2025-12:2', '2025-11:1']);
  assert.deepEqual(list.years.map(y => y.year + (y.current ? '*' : '') + ':' + y.workouts), ['2026*:2', '2025:3']);

  const running = S.report(history, { kind: 'month', year: 2026, month: 1 }, CATALOG, now);
  assert.equal(running.partial, true);
  assert.equal(running.current.workouts, 2);
  assert.equal(running.sameSpan.workouts, 1); // 1–4 December
  assert.deepEqual(running.change, running.changeSameSpan);
  const closed = S.report(history, { kind: 'month', year: 2025, month: 12 }, CATALOG, now);
  assert.equal(closed.partial, false);
  assert.equal(closed.previous.workouts, 1);

  assert.deepEqual(S.homeReports(history, now).map(r => r.kind + ':' + r.year + (r.month ? '-' + r.month : '')), ['year:2025', 'month:2025-12']);
  assert.deepEqual(S.homeReports(history, at(2026, 1, 8).getTime()), []);
  assert.deepEqual(S.homeReports(history, at(2026, 3, 1).getTime()), []); // nothing trained in February
});

test('review series cover six months up to a month report and the twelve months of a year', () => {
  const history = [workout(at(2025, 9, 3), [['ex_0025', [[60, 5]]]]), workout(at(2026, 1, 2), [['ex_0025', [[60, 5], [60, 5]]]])];
  const months = S.reportSeries(history, { kind: 'month', year: 2026, month: 1 }, CATALOG);
  assert.deepEqual(months.map(m => m.month), [8, 9, 10, 11, 12, 1]);
  assert.deepEqual(months.map(m => m.workouts), [0, 1, 0, 0, 0, 1]);
  assert.equal(months[5].current, true);
  assert.equal(months[5].sets, 2);
  const year = S.reportSeries(history, { kind: 'year', year: 2025 }, CATALOG);
  assert.equal(year.length, 12);
  assert.equal(year[8].workouts, 1);
});

test('a review knows when training happens, the longest run of days and progress on the main lifts', () => {
  const history = [
    workout(at(2025, 12, 1, 19), [['ex_0025', [[60, 5]]]]),
    workout(at(2026, 1, 5, 7), [['ex_0025', [[62.5, 5]]]]),
    workout(at(2026, 1, 6, 19), [['ex_0025', [[65, 3]]]]),
    workout(at(2026, 1, 7, 20), [['ex_0025', [[65, 5]]]]),
    workout(at(2026, 1, 20, 19), [['ex_0025', [[50, 10]]]]),
  ];
  const r = S.report(history, { kind: 'month', year: 2026, month: 1 }, CATALOG, at(2026, 2, 3).getTime());
  assert.deepEqual(r.slots, [1, 0, 0, 0, 3, 0]);
  assert.equal(r.streakDays.days, 3);
  assert.equal(r.streakDays.from, at(2026, 1, 5, 0).getTime());
  assert.equal(r.progress[0].key, 'ex_0025');
  assert.deepEqual([r.progress[0].best.weight, r.progress[0].best.reps, r.progress[0].before], [65, 5, 60]);
  assert.deepEqual([r.progress[0].previous.weight, r.previousStreakDays.days], [60, 1]);
});

test('volume is compared per exercise with its last session and in total with the same plan', () => {
  const a = workout(at(2026, 3, 2), [['ex_0025', [[100, 5], [100, 5]]], ['ex_0043', [[120, 5]]]]);
  a.name = '推';
  const b = workout(at(2026, 3, 4), [['ex_0043', [[140, 5]]]]);
  b.name = '腿';
  const now = workout(at(2026, 3, 6), [['ex_0025', [[20, 10, 1, 'warmup'], [110, 5], [110, 5, 0]]], ['ex_0043', [[150, 5]]], ['ex_0662', [[50, 10]]]]);
  now.name = '推';
  const vs = S.compareVolumes(now, [a, b, now]);
  // total: against the last 推 (a = 1000 + 600), warm-ups in and unfinished sets left out (200 + 550 + 750 + 500)
  assert.equal(vs.total.previous, 1600);
  assert.equal(vs.total.now, 2000);
  assert.equal(vs.total.pct, 25);
  // bench: last done in a; squat: last done in b (another plan); new exercise: nothing to compare with
  assert.deepEqual([vs.byKey.ex_0025.previous, vs.byKey.ex_0025.now, vs.byKey.ex_0025.pct], [1000, 750, -25]);
  assert.deepEqual([vs.byKey.ex_0043.previous, vs.byKey.ex_0043.pct], [700, 7]);
  assert.equal(vs.byKey.ex_0662.pct, null);
  // the first workout has nothing before it
  assert.equal(S.compareVolumes(a, [a, b, now]).total.pct, null);
});

test('template volume counts every planned set, warm-ups included', () => {
  const tpl = { moves: [{ key: 'ex_0025', sets: [[0, 400, 10, 0, 'warmup'], [0, 1000, 5, 0], [0, 1000, 5, 0]] },
    { key: 'ex_0043', sets: [[0, 1225, 8, 0]] }] };
  assert.equal(S.templateVolume(tpl), 2380);
  assert.equal(S.templateVolume({ moves: [] }), 0);
});

/** Helper for v2 workouts with log/sides/load and optional distance/side marks. */
function workoutV2(date, movesSpec, minutes = 45) {
  const start = date.getTime();
  const marks = {}, moves = [];
  let id = 1;
  for (const m of movesSpec) {
    const sets = m.sets.map(s => {
      const rowId = id++;
      const mark = {};
      if (s.t) mark.t = s.t;
      if (s.rpe) mark.rpe = s.rpe;
      if (s.d) mark.d = s.d;
      if (s.side) mark.side = s.side;
      if (Object.keys(mark).length) marks[rowId] = mark;
      return [rowId, Math.round((s.kg || 0) * 10), s.reps || 0, s.done === undefined ? 1 : s.done];
    });
    const g = { key: m.key, name: m.name || m.key, sets };
    if (m.log) g.log = m.log;
    if (m.sides) g.sides = m.sides;
    if (m.load) g.load = m.load;
    moves.push(g);
  }
  return { session: 'v2-' + (++seq), name: '训练', startedAt: start, endedAt: start + minutes * 60000, moves, kept: [], marks };
}

test('unilateral and dumbbell load factors follow the exact mechanical work formula', () => {
  const cases = [
    [{ log: 'weight_reps', sides: 'both', load: 'total', kg: 60, reps: 10 }, 600],
    [{ log: 'weight_reps', sides: 'both', load: 'per_hand', kg: 20, reps: 10 }, 400],
    [{ log: 'weight_reps', sides: 'both', load: 'one', kg: 20, reps: 10 }, 200],
    [{ log: 'weight_reps', sides: 'single', load: 'one', kg: 20, reps: 10 }, 400],
    [{ log: 'weight_reps', sides: 'single', load: 'total', kg: 60, reps: 10 }, 1200],
    [{ log: 'weight_reps', sides: 'single', load: 'per_hand', kg: 20, reps: 10 }, 800],
    [{ log: 'weight_reps', sides: 'alternating', load: 'one', kg: 15, reps: 10 }, 300],
    [{ log: 'weight_reps', sides: 'alternating', load: 'per_hand', kg: 15, reps: 10 }, 600],
    [{ log: 'bw_reps', sides: 'both', load: 'added', kg: 0, reps: 12 }, 0],
    [{ log: 'bw_reps', sides: 'both', load: 'added', kg: 15, reps: 8 }, 120],
    [{ log: 'bw_reps', sides: 'single', load: 'added', kg: 10, reps: 8 }, 160],
    [{ log: 'assisted_reps', sides: 'both', load: 'assist', kg: 20, reps: 10 }, 0],
    [{ log: 'reps', sides: 'both', load: 'none', kg: 0, reps: 20 }, 0],
    [{ log: 'time', sides: 'both', load: 'added', kg: 10, reps: 60 }, 0],
    [{ log: 'weight_time', sides: 'both', load: 'total', kg: 40, reps: 45 }, 0],
    [{ log: 'distance_time', sides: 'both', load: 'none', kg: 0, reps: 1800 }, 0],
    [{ log: 'weight_distance', sides: 'both', load: 'per_hand', kg: 24, reps: 0 }, 0],
  ];
  for (const [c, expected] of cases) {
    assert.equal(S.setVolume({ weight: c.kg, reps: c.reps, log: c.log, sides: c.sides, load: c.load, side: '' }), expected);
  }
  // L/R split rows do not double-count sides
  const split = workoutV2(at(2026, 4, 1), [{
    key: 'ex_row', log: 'weight_reps', sides: 'single', load: 'one',
    sets: [{ kg: 20, reps: 10, side: 'L' }, { kg: 17.5, reps: 10, side: 'R' }],
  }]);
  assert.equal(S.summary(split, CATALOG).volume, 375);
  assert.equal(S.summary(split, CATALOG).reps, 20);

  // Template volume respects per_hand, single, bw_reps added weight, and ignores timed/assisted
  const tpl = {
    moves: [
      { key: 'db_bench', log: 'weight_reps', sides: 'both', load: 'per_hand', sets: [[0, 200, 10, 0]] },
      { key: 'db_bss', log: 'weight_reps', sides: 'single', load: 'per_hand', sets: [[0, 200, 10, 0]] },
      { key: 'pullup', log: 'bw_reps', sides: 'both', load: 'added', sets: [[0, 0, 10, 0], [0, 100, 8, 0]] },
      { key: 'assist', log: 'assisted_reps', sides: 'both', load: 'assist', sets: [[0, 200, 10, 0]] },
      { key: 'plank', log: 'time', sides: 'both', load: 'added', sets: [[0, 0, 60, 0]] },
    ],
  };
  assert.equal(S.templateVolume(tpl), 400 + 800 + 80);
});

test('e1rm is only computed for weight_reps and timed seconds are never counted as reps', () => {
  assert.equal(S.e1rm(100, 5, 'weight_reps'), 116.7);
  assert.equal(S.e1rm(20, 8, 'bw_reps'), 0);
  assert.equal(S.e1rm(20, 8, 'assisted_reps'), 0);
  assert.equal(S.e1rm(40, 10, 'weight_time'), 0);

  const w = workoutV2(at(2026, 4, 2), [
    { key: 'plank', log: 'time', sides: 'both', load: 'added', sets: [{ kg: 0, reps: 90 }] },
    { key: 'run', log: 'distance_time', sides: 'both', load: 'none', sets: [{ kg: 0, reps: 1800, d: 5000 }] },
  ]);
  const sum = S.summary(w, CATALOG);
  assert.equal(sum.reps, 0);
  assert.equal(sum.volume, 0);
  assert.equal(sum.best, null);
});

test('per-log PRs handle lower-is-better assisted weight and pace with distance threshold', () => {
  const w1 = workoutV2(at(2026, 4, 1), [
    { key: 'assist', log: 'assisted_reps', sides: 'both', load: 'assist', sets: [{ kg: 25, reps: 10 }] },
    { key: 'run', log: 'distance_time', sides: 'both', load: 'none', sets: [{ reps: 1800, d: 5000 }] },
    { key: 'sprint', log: 'distance_time', sides: 'both', load: 'none', sets: [{ reps: 20, d: 100 }] },
    { key: 'plank', log: 'time', sides: 'both', load: 'added', sets: [{ reps: 45 }] },
    { key: 'pullup', log: 'bw_reps', sides: 'both', load: 'added', sets: [{ kg: 10, reps: 8 }] },
  ]);
  const w2 = workoutV2(at(2026, 4, 4), [
    { key: 'assist', log: 'assisted_reps', sides: 'both', load: 'assist', sets: [{ kg: 20, reps: 10 }] },
    { key: 'run', log: 'distance_time', sides: 'both', load: 'none', sets: [{ reps: 1680, d: 5000 }] },
    { key: 'sprint', log: 'distance_time', sides: 'both', load: 'none', sets: [{ reps: 15, d: 100 }] },
    { key: 'plank', log: 'time', sides: 'both', load: 'added', sets: [{ reps: 60 }] },
    { key: 'pullup', log: 'bw_reps', sides: 'both', load: 'added', sets: [{ kg: 15, reps: 8 }] },
  ]);
  const w3 = workoutV2(at(2026, 4, 8), [
    { key: 'assist', log: 'assisted_reps', sides: 'both', load: 'assist', sets: [{ kg: 30, reps: 8 }] },
  ]);

  assert.deepEqual(S.newRecords(w1, [w1, w2]), []);
  const prs2 = S.newRecords(w2, [w1, w2]);
  const map2 = Object.fromEntries(prs2.map(p => [p.key + ':' + p.kind, p]));
  assert.equal(map2['assist:minAssist'].value, 20);
  assert.equal(map2['assist:minAssist'].previous, 25);
  assert.equal(map2['run:bestPace'].value, 336);
  assert.equal(map2['run:bestPace'].previous, 360);
  assert.equal(map2['sprint:bestPace'], undefined); // < 400m never triggers pace PR
  assert.equal(map2['plank:maxTime'].value, 60);
  assert.equal(map2['plank:bestSessionTime'].value, 60);
  assert.equal(map2['pullup:maxAdded'].value, 15);

  // Higher assisted weight is NOT a PR
  assert.deepEqual(S.newRecords(w3, [w1, w2, w3]), []);
  // Assisted weight does not win heaviest lift in period report
  const rep = S.report([w1, w2, w3], { kind: 'month', year: 2026, month: 4 }, CATALOG);
  assert.equal(rep.heaviest, null);
});

test('recovery exercises (rc: 1) are excluded from muscle heatmap and resistance set count', () => {
  const cat = CATALOG.concat([
    { k: 'ex_stretch', p: '下肢', m: { gluteal: 1, hamstring: 1 }, lt: 'time', ld: 'none', rc: 1 },
  ]);
  const w = workoutV2(at(2026, 4, 5), [
    { key: 'ex_0025', log: 'weight_reps', sides: 'both', load: 'total', sets: [{ kg: 80, reps: 8 }, { kg: 80, reps: 8 }] },
    { key: 'ex_stretch', log: 'time', sides: 'both', load: 'none', sets: [{ reps: 60 }, { reps: 60 }, { reps: 60 }] },
  ]);
  const sum = S.summary(w, cat);
  assert.equal(sum.sets, 2);
  assert.equal(sum.recoverySets, 3);
  assert.deepEqual(sum.muscles, { chest: 2, triceps: 1, deltoids: 1 });
  assert.equal(sum.muscles.gluteal, undefined);
  assert.equal(sum.parts['下肢'], undefined);

  const tot = S.totals([w], cat);
  assert.equal(tot.sets, 2);
  assert.equal(tot.recoverySets, 3);
  assert.equal(tot.muscles.gluteal, undefined);
});

test('smart replacement ranks curated al with 90d history boost, excludes current moves, and filters equipment', () => {
  const cat = [
    { k: 'bb_bench', n: '杠铃卧推', p: '胸部', e: '杠铃', t: '胸大肌', m: { chest: 1, triceps: 0.5 }, al: ['smith_bench', 'db_bench', 'machine_press', 'push_up'] },
    { k: 'smith_bench', n: '史密斯卧推', p: '胸部', e: '固定器械', t: '胸大肌', m: { chest: 1, triceps: 0.5 } },
    { k: 'db_bench', n: '哑铃卧推', p: '胸部', e: '哑铃', t: '胸大肌', m: { chest: 1, triceps: 0.5 }, ld: 'per_hand' },
    { k: 'machine_press', n: '坐姿推胸', p: '胸部', e: '固定器械', t: '胸大肌', m: { chest: 1 } },
    { k: 'push_up', n: '俯卧撑', p: '胸部', e: '自重', t: '胸大肌', m: { chest: 1 }, lt: 'bw_reps', ld: 'added' },
    { k: 'bb_incline', n: '上斜杠铃卧推', p: '胸部', e: '杠铃', t: '胸大肌', m: { chest: 1 } },
    { k: 'custom_chest', n: '自创推胸', p: '胸部', e: '其他', t: '自定义动作', m: {} },
  ];
  const now = at(2026, 6, 15).getTime();
  const hRecent = {
    session: 'h_recent', name: '推日', startedAt: at(2026, 6, 1).getTime(), endedAt: at(2026, 6, 1, 19).getTime(),
    moves: [{ key: 'db_bench', name: '哑铃卧推', load: 'per_hand', sets: [[1, 250, 10, 1]] }], kept: [], marks: {}
  };
  const hOld = {
    session: 'h_old', name: '推日', startedAt: at(2026, 1, 1).getTime(), endedAt: at(2026, 1, 1, 19).getTime(),
    moves: [{ key: 'machine_press', name: '坐姿推胸', sets: [[1, 500, 12, 1]] }], kept: [], marks: {}
  };

  // db_bench gets +25 recent boost and overtakes smith_bench; smith_bench excluded because already in workout
  const recs = S.recommendReplacements('bb_bench', {
    catalog: cat, history: [hOld, hRecent], excludeKeys: ['smith_bench'], now,
  });
  assert.equal(recs[0].key, 'db_bench');
  assert.equal(recs[0].recent, true);
  assert.equal(recs[0].last.weight, 25);
  assert.ok(!recs.some(r => r.key === 'smith_bench'));

  // "换器械" (equipFilter: 'other') excludes barbell moves
  const otherEq = S.recommendReplacements('bb_bench', { catalog: cat, history: [hRecent], equipFilter: 'other', now });
  assert.ok(otherEq.every(r => r.ex.e !== '杠铃'));
  assert.ok(otherEq.length >= 3);

  // Fallback when al is empty (custom exercise) still recommends same-part exercises
  const fb = S.recommendReplacements('custom_chest', { catalog: cat, history: [], now });
  assert.ok(fb.length >= 4);
  assert.ok(fb.every(r => r.ex.p === '胸部' && r.key !== 'custom_chest'));

  // lastUsedSet finds latest set even if > 90 days ago
  const lastM = S.lastUsedSet([hOld, hRecent], 'machine_press');
  assert.equal(lastM.weight, 50);
  assert.equal(lastM.reps, 12);
});

test('replacements rank every catalog entry by target and muscles, so new exercises join without al edits', () => {
  const cat = [
    { k: 'lat_pd', n: '宽握高位下拉', p: '背部', e: '绳索', t: '背阔肌', m: { 'upper-back': 1, biceps: 0.5 }, al: ['row', 'pd_close'] },
    { k: 'row', n: '杠铃划船', p: '背部', e: '杠铃', t: '菱形肌', m: { 'upper-back': 1, biceps: 0.5, 'lower-back': 0.5 } },
    { k: 'pd_close', n: '窄握高位下拉', p: '背部', e: '绳索', t: '背阔肌', m: { 'upper-back': 1, biceps: 0.5 } },
    // Added later in the same format, listed in nobody's al
    { k: 'gj_new_pulldown', n: '新加的对握下拉', p: '背部', e: '固定器械', t: '背阔肌', m: { 'upper-back': 1, biceps: 0.5 } },
    { k: 'shrug', n: '耸肩', p: '背部', e: '杠铃', t: '斜方肌', m: { trapezius: 1 } },
    { k: 'curl', n: '杠铃弯举', p: '手臂', e: '杠铃', t: '肱二头肌', m: { biceps: 1 } },
    { k: 'pushdown', n: '绳索下压', p: '手臂', e: '绳索', t: '肱三头肌', m: { triceps: 1 } },
    { k: 'squat', n: '深蹲', p: '下肢', e: '杠铃', t: '股四头肌', m: { quadriceps: 1 } },
  ];
  const keys = r => r.map(x => x.key);
  const recs = S.recommendReplacements('lat_pd', { catalog: cat, history: [] });
  // Same main target first, hand-picked order breaks the tie; the new entry outranks a curated row.
  assert.deepEqual(keys(recs).slice(0, 3), ['pd_close', 'gj_new_pulldown', 'row']);
  assert.equal(recs[1].reason, '主练背阔肌 · 换用固定器械');
  assert.ok(recs.every(r => r.ex.p === '背部'));
  assert.ok(keys(recs).includes('shrug'));
  // Another part: only that part, muscle overlap decides
  assert.deepEqual(keys(S.recommendReplacements('lat_pd', { catalog: cat, part: '手臂' })), ['curl', 'pushdown']);
  // Every part: only exercises sharing muscles or hand-picked, never unrelated ones
  const any = keys(S.recommendReplacements('lat_pd', { catalog: cat, part: '全部' }));
  assert.ok(any.includes('curl') && !any.includes('squat') && !any.includes('pushdown') && !any.includes('shrug'));
  // Equipment filter combines with the part, and exercises already in the workout fall back last
  assert.deepEqual(keys(S.recommendReplacements('lat_pd', { catalog: cat, equipFilter: '绳索' })), ['pd_close']);
  assert.equal(S.recommendReplacements('lat_pd', { catalog: cat, excludeKeys: ['pd_close'] })[0].key, 'gj_new_pulldown');
});

test('paired rows preserve total load, template volume and muscle equivalents', () => {
  const sets = S.splitPlanRows([[0,100,10,0]], true);
  const g = {key:'ex_0025',name:'测试',sides:'single',load:'one',sets};
  assert.equal(S.templateVolume({moves:[g]}), 200);
  assert.deepEqual(S.splitPlanRows(sets,false), [[0,100,10,0]]);
  sets[1][1] = 120;
  assert.equal(S.splitPlanRows(sets,false), null);
  const rec = {moves:[{...g,sets:[[1,100,10,1],[2,120,10,1]]}],marks:{1:{side:'L'},2:{side:'R'}}};
  assert.equal(S.canMergeSides(rec.moves[0].sets,rec.marks),true); // already completed
  assert.equal(S.canMergeSides([[1,100,10,0],[2,120,10,0]],rec.marks),false);
  assert.equal(S.muscleLoad(rec, {ex_0025:{m:{chest:1}}}).chest,1);
  assert.equal(S.templateVolume({moves:[g]}),S.exerciseVolumes(rec).ex_0025);
});

test('old ids and new ids share history without changing stored rows', () => {
  S.setAliases({ex_0025: 'barbell-bench-press'});
  try {
    const key = 'barbell-bench-press';
    const old = workout(new Date(1000), [['ex_0025', [[60,8]]]]);
    const current = workout(new Date(2000), [[key, [[65,8]]]]);
    const base = S.comparisonBase(current, [old]);
    assert.equal(S.compareVolumes(current, null, base).byKey[key].previous,480);
    assert.equal(S.exerciseHistory([old,current], 'ex_0025').points.length,2);
    assert.equal(S.records([old,current])[key].sessions,2);
    assert.equal(S.lastUsedSet([old], key).weight,60);
    assert.equal(S.storedKey({ex_0025:'hello'},key),'ex_0025');
    assert.equal(old.moves[0].key,'ex_0025');
  } finally { S.setAliases({}); }
});
