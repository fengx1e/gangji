// Both the local reader and Sites compile this module. A missing log always means legacy kg/reps.
const timed = log => ['time', 'weight_time', 'distance_time'].includes(log);
const int = (n, max) => Number.isSafeInteger(n) && n >= 0 && n <= max;
function validMove(move, version, marks = {}, plan = false) {
  if (!move || typeof move.key !== 'string' || typeof move.name !== 'string' || !Array.isArray(move.sets)) return false;
  if (version === 2 && (!/^[a-z][a-z0-9_-]{0,63}$/.test(move.key) ||
      (move.log !== undefined && !timed(move.log) && !['weight_reps','bw_reps','assisted_reps','reps','weight_distance'].includes(move.log)) ||
      (move.sides !== undefined && !['both','single','alternating'].includes(move.sides)) ||
      (move.load !== undefined && !['total','one','per_hand','added','assist','none'].includes(move.load)))) return false;
  return move.sets.every(row => {
    if (!Array.isArray(row) || row.length < 4 || !Number.isSafeInteger(row[0]) || row[0] < (plan ? 0 : 1) ||
        !int(row[1],5000) || !int(row[2],version === 2 && timed(move.log) ? 86400 : 999) || !int(row[3],1)) return false;
    const mark = marks[row[0]];
    const distance = plan ? row[5] : mark?.d;
    const side = plan ? row[6] : mark?.side;
    return (distance === undefined || int(distance,500000)) &&
      (side === undefined || side === '' || side === 'L' || side === 'R');
  });
}
function setValues(move, row, mark) {
  const result = { weightKg: row[1] / 10 };
  if (timed(move.log)) result.durationSeconds = row[2];
  else if (move.log !== 'weight_distance') result.reps = row[2];
  if (mark?.d) result.distanceMeters = mark.d;
  if (mark?.side) result.side = mark.side;
  return result;
}
function metadata(move) {
  const out = {};
  for (const field of ['log','sides','load']) if (move[field]) out[field] = move[field];
  return out;
}
// Only official correspondences supply old catalog names. Never infer identity from text.
function withNames(current, v1) {
  const names = new Map();
  for (const old of v1.exercises) {
    const key = current.legacy[old.k];
    if (!key) continue;
    if (!names.has(key)) names.set(key, []);
    names.get(key).push(old.n, old.en);
  }
  return {...current, exercises:current.exercises.map(ex => {
    const extra = ex.k === 'lyd_0261' ? ['面拉', 'face pull', 'facepull'] : [];
    const aliases = [...(ex.aliases ?? []), ...(names.get(ex.k) ?? []), ...extra].filter(Boolean);
    return aliases.length ? {...ex,aliases:[...new Set(aliases)]} : ex;
  })};
}

// Do not send a newly allocated ID to a phone that only knows the old v2 table.
// The old view is built once from the frozen correspondence, not from list positions.
const oldViews = new WeakMap(), namedViews = new WeakMap();
function catalogFor(backup, current, v1) {
  if (backup?.version !== 2) return v1;
  if (!namedViews.has(current)) namedViews.set(current, withNames(current, v1));
  current = namedViews.get(current);
  if (backup.app?.exerciseIds === 1) return current;
  if (!oldViews.has(current)) {
    const ids = current.previous;
    const exercises = current.exercises.filter(e => ids[e.k]).map(e => ({
      ...e, k: ids[e.k], al: e.al?.map(k => ids[k]).filter(Boolean),
    }));
    const legacy = Object.create(null);
    for (const [old,k] of Object.entries(current.legacy)) if (ids[k]) legacy[old] = ids[k];
    Object.assign(legacy, ids);
    oldViews.set(current, {legacy, exercises, retired:current.retired});
  }
  return oldViews.get(current);
}

function customExercises(backup) {
  const list = backup?.personal?.customExercises;
  if (!Array.isArray(list)) return [];
  return list.filter(e => typeof e?.k === 'string' && /^cx_(?:[0-9a-f]{8}|[0-9a-f]{32})$/.test(e.k)
    && typeof e.n === 'string' && e.n.trim() && typeof e.p === 'string');
}

module.exports = { catalogFor, customExercises, validMove, timed, setValues, metadata };
