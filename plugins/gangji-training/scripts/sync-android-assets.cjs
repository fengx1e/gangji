const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const android = path.resolve(__dirname, '../../../android/src/main/assets');
const vendor = path.resolve(__dirname, '../server/vendor');
const window = {};
vm.runInNewContext(fs.readFileSync(path.join(android, 'catalog.js'), 'utf8'), { window });

// The registry is append-only. Keep retired numbers reserved, with no external identifiers.
const registry = JSON.parse(fs.readFileSync(path.resolve(android, '../../../../scripts/exercise-ids.json'), 'utf8'));
require('../../../scripts/exercise-ids.cjs').nextId(registry);
const keys = new Set(window.EXERCISE_LIST.map(e => e.k));
if (keys.size !== window.EXERCISE_LIST.length ||
    Object.values(registry).some(value => value !== null) ||
    [...keys].some(k => !Object.hasOwn(registry,k)) ||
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
  exercises: window.EXERCISE_LIST.map(project),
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
