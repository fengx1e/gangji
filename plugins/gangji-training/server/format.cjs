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
function customExercises(backup) {
  const list = backup?.personal?.customExercises;
  if (!Array.isArray(list)) return [];
  return list.filter(e => typeof e?.k === 'string' && /^lyd_c_[0-9a-f]{32}$/.test(e.k)
    && typeof e.n === 'string' && e.n.trim() && typeof e.p === 'string');
}

// Inspect actual references. A backup version alone does not identify mixed snapshots.
function hasForeignIds(backup) {
  const foreign = key => typeof key === 'string' && !/^(?:lyd_\d{4,}|lyd_c_[0-9a-f]{32})$/.test(key);
  const moves = list => Array.isArray(list) && list.some(m => foreign(m?.key) || (m?.alternate && foreign(m.alternate)));
  const refs = list => Array.isArray(list) && list.some(w => moves(w?.moves) || moves(w?.kept));
  const personal = backup.personal ?? {};
  const settings = personal.trainingSettings ?? personal.tools ?? {};
  return refs(backup.history) || refs(backup.templates) ||
    (Array.isArray(personal.customExercises) && personal.customExercises.some(e => foreign(e?.k))) ||
    [personal.notes,personal.exercisePrefs,settings.units,settings.muscles]
      .some(map => map && Object.keys(map).some(foreign)) ||
    [settings.favorites,settings.excluded].some(keys => Array.isArray(keys) && keys.some(foreign));
}

module.exports = { hasForeignIds, customExercises, validMove, timed, setValues, metadata };
