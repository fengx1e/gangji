const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const android = path.resolve(__dirname, '../../../android/src/main/assets');
const vendor = path.resolve(__dirname, '../server/vendor');
const window = {};
vm.runInNewContext(fs.readFileSync(path.join(android, 'catalog.js'), 'utf8'), { window });

const keys = new Set(window.EXERCISE_LIST.map(e => e.k));
if (keys.size !== window.EXERCISE_LIST.length ||
    [...keys].some(k => !/^[a-z][a-z0-9_-]{0,63}$/.test(k)) ||
    Object.values(window.LEGACY_EXERCISE_KEYS).some(k => !keys.has(k)) ||
    window.EXERCISE_LIST.some(e => e.al?.some(k => !keys.has(k)))) throw Error('Invalid exercise catalog');
const project = ({ k, n, en, p, e, m, lt, sd, ld, rc, al }) => ({ k, n, en, p, e, m, lt, sd, ld, rc, al });
const catalog = JSON.stringify({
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
