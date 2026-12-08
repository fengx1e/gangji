const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const android = path.resolve(__dirname, '../../../android/src/main/assets');
const vendor = path.resolve(__dirname, '../server/vendor');
const window = {};
vm.runInNewContext(fs.readFileSync(path.join(android, 'catalog.js'), 'utf8'), { window });

const entries = window.EXERCISE_LIST.map(({ k, n, en, p, m }) => JSON.stringify({ k, n, en, p, m }));
const catalog = [
  '{',
  '  "legacy": ' + JSON.stringify(window.LEGACY_EXERCISE_KEYS) + ',',
  '  "exercises": [',
  '    ' + entries.join(',\n    '),
  '  ]',
  '}',
  '',
].join('\n');

const files = {
  'stats.js': fs.readFileSync(path.join(android, 'stats.js'), 'utf8').replace(/\r\n/g, '\n'),
  'catalog.json': catalog,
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
