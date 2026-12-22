#!/usr/bin/env node
// Lists the Chinese text of the phone page and the Android shell, as the English table (assets/i18n-en.js) keys it:
// numbers become #, string pieces joined with + around a value become one key with # in its place, HTML tags split.
//   node scripts/i18n-extract.mjs            prints keys that have no English yet
//   node scripts/i18n-extract.mjs --json     prints every key as JSON
//   node scripts/i18n-extract.mjs --check    exits 1 when keys are missing or an English value still has Chinese
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import vm from 'node:vm';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const assets = path.join(root, 'android/src/main/assets');
const java = path.join(root, 'android/src/main/java/com/strengthvela/training');
// Data that is not interface text: the exercise table (it has its own English names), pinyin initials for search.
const SKIP = new Set(['catalog.js', 'initials.js', 'i18n-en.js', 'i18n.js', 'body-paths.js', 'gear-photos.js', 'gear-art.js']);
const CJK = /[㐀-鿿]/;

function literals(src) {
  const out = [];
  for (let i = 0; i < src.length; i++) {
    const c = src[i];
    if (c === '/' && src[i + 1] === '/') { const e = src.indexOf('\n', i); i = e < 0 ? src.length : e; continue; }
    if (c === '/' && src[i + 1] === '*') { const e = src.indexOf('*/', i + 2); i = e < 0 ? src.length : e + 1; continue; }
    if (c !== "'" && c !== '"' && c !== '`') continue;
    let j = i + 1, value = '';
    while (j < src.length && src[j] !== c) {
      if (src[j] === '\\') { value += src[j + 1] === 'n' ? '\n' : src[j + 1]; j += 2; continue; }
      if (c === '`' && src[j] === '$' && src[j + 1] === '{') {
        let depth = 1; j += 2;
        while (j < src.length && depth) { if (src[j] === '{') depth++; else if (src[j] === '}') depth--; j++; }
        value += '#'; continue;
      }
      if (c !== '`' && src[j] === '\n') break;
      value += src[j++];
    }
    out.push({ value, start: i, end: j + 1 });
    i = j;
  }
  return out;
}

const GLUE = /^\s*\+\s*(?:[^'"`;,?:{}]|\?\.)*?\s*\+\s*$/;
function chains(src) {
  const lits = literals(src), keys = [];
  for (let i = 0; i < lits.length; i++) {
    let text = (/[\w)\]]\s*\+\s*$/.test(src.slice(Math.max(0, lits[i].start - 40), lits[i].start)) ? '#' : '') + lits[i].value;
    let k = i;
    while (k + 1 < lits.length) {
      const gap = src.slice(lits[k].end, lits[k + 1].start);
      if (/^\s*\+\s*$/.test(gap)) text += lits[k + 1].value;
      else if (GLUE.test(gap) && gap.length < 90) text += '#' + lits[k + 1].value;
      else break;
      k++;
    }
    if (/^\s*\+\s*[\w(]/.test(src.slice(lits[k].end, lits[k].end + 40))) text += '#';
    if (CJK.test(text)) keys.push(text);
    i = k;
  }
  return keys;
}

export function normalize(s) {
  return s.replace(/&nbsp;/g, ' ').replace(/&amp;/g, '&').replace(/\d+(?:\.\d+)?/g, '#').replace(/#(?:\s*#)+/g, m => m).trim();
}

const ATTR = /(?:placeholder|aria-label|title)=(?:\\?["'])([^"'\\]*)/g;
export function keysOf(text) {
  const attrs = [...text.matchAll(ATTR)].map(m => m[1]);
  return [...text.split(/<[^>]*>|<[^>]*$|^[^<]*>/), ...attrs].map(normalize).filter(s => CJK.test(s) && !/[<>="]/.test(s) || CJK.test(s) && attrs.includes(s));
}

const all = new Set();
for (const f of fs.readdirSync(assets).filter(f => f.endsWith('.js') && !SKIP.has(f)).sort())
  for (const t of chains(fs.readFileSync(path.join(assets, f), 'utf8'))) for (const k of keysOf(t)) all.add(k);
// The exercise table's body parts, equipment and target muscles are shown as labels; its names have English already.
{
  const box = { window: {} };
  vm.runInNewContext(fs.readFileSync(path.join(assets, 'catalog.js'), 'utf8'), box);
  for (const x of box.window.EXERCISE_LIST) for (const v of [x.p, x.e, x.t]) if (v && CJK.test(v)) all.add(normalize(v));
}
for (const t of chains(fs.readFileSync(path.join(root, 'harmony/web/host.js'), 'utf8'))) for (const k of keysOf(t)) all.add(k);
for (const f of ['phone.html']) for (const t of fs.readFileSync(path.join(assets, f), 'utf8').split(/<[^>]*>/)) for (const k of keysOf(t)) all.add(k);
for (const f of fs.readdirSync(java).filter(f => f.endsWith('.java')).sort())
  for (const t of chains(fs.readFileSync(path.join(java, f), 'utf8'))) for (const k of keysOf(t)) all.add(k);

const skipped = new Set();
const table = (() => {
  const file = path.join(assets, 'i18n-en.js');
  if (!fs.existsSync(file)) return {};
  const box = { window: {} };
  vm.runInNewContext(fs.readFileSync(file, 'utf8'), box);
  for (const k of box.window.LAIYINGDE_EN_SKIP || []) skipped.add(k);
  return box.window.LAIYINGDE_EN || {};
})();

const keys = [...all].sort();
const missing = keys.filter(k => !(k in table) && !skipped.has(k));
// Values may keep Chinese only where it is a name the user has to find as written, or the language picker itself.
const bad = Object.entries(table).filter(([, v]) => CJK.test(v.replace(/来硬的训练|语言|跟随系统/g, ''))).map(([k]) => k);
const arg = process.argv[2];
if (arg === '--json') console.log(JSON.stringify(keys, null, 1));
else if (arg === '--check') {
  console.log(keys.length + ' keys · ' + (keys.length - missing.length) + ' translated · ' + missing.length + ' missing · ' + bad.length + ' values with Chinese');
  if (bad.length) console.log('Chinese left in:', bad.slice(0, 20));
  process.exit(bad.length || missing.length ? 1 : 0);
} else for (const k of missing) console.log(JSON.stringify(k));
