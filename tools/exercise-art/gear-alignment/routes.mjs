// Ask the same inventory the phone uses. Only the IDs and types cross the boundary.
import {readFileSync} from 'node:fs';
import {runInNewContext} from 'node:vm';

const window = {};
for (const file of ['catalog', 'gym-catalog', 'gym-index']) {
  const asset = new URL('../../../android/src/main/assets/' + file + '.js', import.meta.url);
  runInNewContext(readFileSync(asset, 'utf8'), {window});
}
const index = window.LaiyingdeGymIndex;
const routes = {};
const keys = window.EXERCISE_LIST.map(item => item.k);
for (const key of keys) {
  const stations = index.requirements.get(key).filter(code => index.weighted.has(code));
  if (!stations.length) continue;
  if (stations.length > 1) throw Error('Ambiguous station for ' + key);
  const station = stations[0];
  const types = index.types(station).filter(t => index.actions(station,t).some(item => item.k === key));
  if (!types.length) throw Error('No available station for ' + key);
  routes[key] = {station, types};
}
const names = Object.fromEntries(window.EXERCISE_LIST.map(item => [item.k, item.n]));
process.stdout.write(JSON.stringify({keys, routes, names}));
