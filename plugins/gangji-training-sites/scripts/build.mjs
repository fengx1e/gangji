import { copyFileSync, existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';

const file = relative => new URL(relative, import.meta.url);
const read = relative => readFileSync(file(relative), 'utf8');

function commonJS(source, parameters, args) {
  return [
    '(function(' + ['module', ...parameters].join(', ') + ') {',
    source,
    '  return module.exports;',
    '})(' + ['{ exports: {} }', ...args].join(', ') + ')',
  ].join('\n');
}

function upstream(name) {
  // Sites gets a self-contained source checkout. In the GitHub checkout use the nearby shared files.
  const staged = file('../upstream/' + name);
  if (existsSync(staged)) return readFileSync(staged, 'utf8');
  return read('../../gangji-training/server/' + (name.endsWith('.cjs') ? '' : 'vendor/') + name);
}

const phoneAsset = name => existsSync(file('../upstream/'+name)) ? read('../upstream/'+name) :
  read('../../../android/src/main/assets/'+name);
const coach = commonJS(phoneAsset('coach.js'), ['Date','globalThis'], ['ShanghaiDate','{}']);
const stats = commonJS(upstream('stats.js'), ['Date', 'globalThis'], ['ShanghaiDate', '{}']);
const catalog = JSON.parse(upstream('catalog.json'));
const tools = commonJS(upstream('tools.cjs'), ['require', 'Date'], ['importGangji', 'ShanghaiDate']);
const parts = ['storage', 'sync', 'plans', 'changes', 'settings', 'review', 'analysis', 'admin', 'index'];
const output = [
  read('../worker/shanghai-date.js'),
  'const format = ' + commonJS(upstream('format.cjs'), [], []) + ';',
  'const coach = ' + coach + ';',
  'const stats = ' + stats + ';',
  'const catalog = ' + JSON.stringify(catalog) + ';',
  'const catalogV1 = ' + upstream('catalog-v1.json') + ';',
  'const gymIndex = (function(window){',
  phoneAsset('gym-catalog.js'), phoneAsset('gym-index.js'),
  'return window.GangjiGymIndex;})({EXERCISE_LIST:catalog.exercises});',
  read('../worker/data-source.js'),
  'const engine = ' + tools + ';',
  ...parts.map(name => read('../worker/' + name + '.js')),
].join('\n');

mkdirSync(file('../dist/server/'), { recursive: true });
mkdirSync(file('../dist/.openai/'), { recursive: true });
writeFileSync(file('../dist/server/index.js'), output);
copyFileSync(file('../.openai/hosting.json'), file('../dist/.openai/hosting.json'));
