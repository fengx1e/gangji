const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const android = path.resolve(__dirname, '../../../android/src/main/assets');
const vendor = path.resolve(__dirname, '../server/vendor');
const window = {};
vm.runInNewContext(fs.readFileSync(path.join(android, 'catalog.js'), 'utf8'), { window });

// The registry is append-only. A null value means no pre-registry build knew this ID.
const registry = JSON.parse(fs.readFileSync(path.resolve(android, '../../../../scripts/exercise-ids.json'), 'utf8'));
require('../../../scripts/exercise-ids.cjs').nextId(registry);
const keys = new Set(window.EXERCISE_LIST.map(e => e.k));
const previous = Object.fromEntries(Object.entries(registry).filter(([k,old]) => old && keys.has(k)));
if (Object.values(registry).some(old => old !== null && (typeof old !== 'string' || !/^[a-z][a-z0-9_-]{0,63}$/.test(old))) ||
    [...keys].some(k => !Object.hasOwn(registry,k)) ||
    new Set(Object.values(previous)).size !== Object.keys(previous).length ||
    Object.entries(previous).some(([k,old]) => k !== old && window.LEGACY_EXERCISE_KEYS[old] !== k) ||
    Object.entries(window.LEGACY_EXERCISE_KEYS).some(([old,k]) => keys.has(old) && old !== k))
  throw Error('Exercise IDs or migration aliases missing. See docs/exercise-ids.md');
if (keys.size !== window.EXERCISE_LIST.length ||
    [...keys].some(k => !/^[a-z][a-z0-9_-]{0,63}$/.test(k)) ||
    Object.values(window.LEGACY_EXERCISE_KEYS).some(k => !keys.has(k)) ||
    window.EXERCISE_LIST.some(e => e.al?.some(k => !keys.has(k)))) throw Error('Invalid exercise catalog');
// Copy the phone's explicit aliases only. Fuzzy matches never establish an ID mapping.
const search = fs.readFileSync(path.join(android, 'search.js'), 'utf8');
const literal = search.match(/const alternateNames\s*=\s*(\{[\s\S]*?\n\s*\});/)?.[1];
if (!literal) throw Error('Missing phone search aliases');
const aliases = vm.runInNewContext('(' + literal + ')');
if (Object.entries(aliases).some(([k, names]) => !keys.has(k) || !Array.isArray(names) ||
    names.some(n => typeof n !== 'string'))) throw Error('Invalid phone search aliases');
const project = ({ k, n, en, p, e, t, m, lt, sd, ld, rc, al }) =>
  ({ k, n, en, p, e, t, m, lt, sd, ld, rc, al, aliases: aliases[k] });
const catalog = JSON.stringify({
  previous,
  legacy: window.LEGACY_EXERCISE_KEYS,
  exercises: window.EXERCISE_LIST.map(project),
  retired: window.RETIRED_EXERCISES.map(project),
}).replace(/\},\{"k":/g, '},\n{"k":') + '\n';

const files = {
  'stats.js': fs.readFileSync(path.join(android, 'stats.js'), 'utf8').replace(/\r\n/g, '\n'),
  'catalog.json': catalog,
  'movekit.txt': fs.readFileSync(path.join(android, 'licenses/movekit.txt'), 'utf8').replace(/\r\n/g, '\n'),
  'exercises-dataset.txt': fs.readFileSync(path.join(android, 'licenses/exercises-dataset.txt'), 'utf8')
    .replace(/\r\n/g, '\n'),
};

if (process.argv.includes('--check')) {
  for (const [name, content] of Object.entries(files)) {
    const saved = fs.readFileSync(path.join(vendor, name), 'utf8').replace(/\r\n/g, '\n');
    if (saved !== content) {
      process.stderr.write(name + ' differs from the Android source. Run this script without --check.\n');
      process.exitCode = 1;
    }
  }
} else {
  fs.mkdirSync(vendor, { recursive: true });
  for (const [name, content] of Object.entries(files)) fs.writeFileSync(path.join(vendor, name), content);
}
