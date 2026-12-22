#!/usr/bin/env node
// Runs every automated test in the repository with one command and prints which ones failed.
//   node scripts/test-all.mjs              Node.js and Python tests, data checks and the version check (no SDK needed)
//   node scripts/test-all.mjs --gradle     also Android JVM tests + lintRelease, the HarmonyOS core and what needs them
//   node scripts/test-all.mjs --browser    also the browser regressions (local Chrome + Playwright)
//   node scripts/test-all.mjs --all        everything above
//   node scripts/test-all.mjs --list       list the steps without running them
// Every step runs even after a failure; the exit code is 1 when any step failed.
// Real devices (watch pairing, Bluetooth reconnect, lock screen, notifications) still need the release checklist
// in docs/shared-core.md.
import { spawnSync } from 'node:child_process';
import { readFileSync, readdirSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const args = new Set(process.argv.slice(2));
const known = ['--gradle', '--browser', '--all', '--list', '--help', '-h'];
for (const a of args) if (!known.includes(a)) { console.error('Unknown option ' + a); process.exit(2); }
if (args.has('--help') || args.has('-h')) {
  console.log(readFileSync(fileURLToPath(import.meta.url), 'utf8').split('\n').slice(1, 9).map(l => l.slice(3)).join('\n'));
  process.exit(0);
}
const gradle = args.has('--gradle') || args.has('--all');
const browser = args.has('--browser') || args.has('--all');
const windows = process.platform === 'win32';

const node = (...a) => [process.execPath, a];
const tests = (dir, pattern) => readdirSync(path.join(root, dir)).filter(f => pattern.test(f)).sort().map(f => dir + '/' + f);
const gradlew = (...a) => [windows ? 'gradlew.bat' : './gradlew', a];
const python = (...a) => [windows ? 'python' : 'python3', a];

// The watch version shown on the phone's About page must be the version of the watch package being shipped, and
// the watch's manifest, package.json and lock file must agree. Phone and watch versions differing is only reported.
function versions() {
  const read = f => readFileSync(path.join(root, f), 'utf8');
  const phone = read('android/build.gradle').match(/versionName = '([^']+)'/)?.[1];
  const manifest = JSON.parse(read('vela/src/manifest.json')).versionName;
  const pkg = JSON.parse(read('vela/package.json')).version;
  const lock = JSON.parse(read('vela/package-lock.json'));
  const shown = read('android/src/main/assets/phone.js').match(/const WATCH_VERSION = '([^']+)'/)?.[1];
  const problems = [];
  if (pkg !== manifest) problems.push(`vela/package.json ${pkg} ≠ manifest ${manifest}`);
  if (lock.version !== manifest || lock.packages?.['']?.version !== manifest)
    problems.push(`vela/package-lock.json ${lock.version} / ${lock.packages?.['']?.version} ≠ manifest ${manifest}`);
  if (shown !== manifest) problems.push(`phone.js WATCH_VERSION ${shown} ≠ watch manifest ${manifest}`);
  console.log(`Phone ${phone} · watch ${manifest}`);
  if (phone !== manifest) console.log(`Note: phone ${phone} and watch ${manifest} differ.`);
  for (const p of problems) console.error(p);
  return problems.length === 0;
}

// name, group, command ([program, args]) or function, working directory, requirement
const steps = [
  { name: '版本号一致', fn: versions },
  { name: '主题色板同步', cmd: node('scripts/sync-themes.mjs', '--check') },
  { name: '英文界面文案', cmd: node('scripts/i18n-extract.mjs', '--check') },
  { name: '预置计划生成', cmd: node('scripts/generate-starter-plans.cjs', '--check') },
  { name: '插件动作数据同步', cmd: node('plugins/laiyingde-training/scripts/sync-android-assets.cjs', '--check') },
  { name: '手机 JS', cmd: node('--test', ...tests('android/src/test/js', /\.test\.mjs$/)) },
  { name: '小米手表 Vela', cmd: node('--test'), cwd: 'vela' },
  { name: '安卓表：生成页面', cmd: node('wear/prepare.mjs') },
  { name: '安卓表', cmd: node('--test', ...tests('wear/test', /\.test\.mjs$/)) },
  { name: '只读插件', cmd: node('--test', ...tests('plugins/laiyingde-training/test', /\.test\.cjs$/)) },
  { name: 'Sites 插件：构建', cmd: node('plugins/laiyingde-training-sites/scripts/build.mjs') },
  { name: 'Sites 插件', cmd: node('--test', 'plugins/laiyingde-training-sites/test/site.test.mjs') },
  { name: '发版同步脚本', cmd: python('scripts/test_sync_release.py') },
  { name: '备份转换脚本', cmd: python('scripts/test_exercise_backup.py') },

  { name: '安卓 JVM 单元测试与 lint', group: 'gradle', cmd: gradlew(':android:testDebugUnitTest', ':android:lintRelease') },
  { name: '安卓表 JVM 往返', group: 'gradle', cmd: node('wear/test/roundtrip.mjs') },
  { name: '鸿蒙核心：构建', group: 'gradle', cmd: gradlew('-p', 'harmony/core', 'webCore') },
  { name: '鸿蒙宿主', group: 'gradle', cmd: node('--test', 'harmony/test/host.test.mjs') },

  { name: '手机页面浏览器回归', group: 'browser', cmd: node('android/src/test/js/phone-bridge.cjs') },
  { name: '玻璃效果', group: 'browser', cmd: node('android/src/test/js/glass.cjs') },
  { name: '器械演示查看器', group: 'browser', cmd: node('android/src/test/js/gear-viewer.cjs') },
  { name: '桌面工作台：构建', group: 'browser', cmd: node('scripts/build-desk.mjs') },
  { name: '桌面工作台', group: 'browser', cmd: node('desktop/desk.test.cjs') },
  { name: '安卓表四种屏幕', group: 'browser', cmd: node('wear/test/screens.cjs') },
  { name: '鸿蒙预览：准备', group: 'browser', needs: 'gradle', cmd: node('harmony/prepare.mjs', '--demo') },
  ...['demo', 'feedback', 'updates', 'batches', 'experience', 'recovery', 'schedule-gym', 'tutorial', 'banter']
    .map(n => ({ name: '鸿蒙页面 ' + n, group: 'browser', needs: 'gradle', cmd: node(`harmony/test/${n}.cjs`) })),
];

const enabled = { gradle, browser };
const skipReason = s => {
  if (s.group && !enabled[s.group]) return '加 --' + s.group;
  if (s.needs && !enabled[s.needs]) return '同时加 --' + s.needs;
  return null;
};

if (args.has('--list')) {
  for (const s of steps) {
    const why = skipReason(s);
    console.log((why ? '  跳过 ' : '  运行 ') + s.name + (s.cmd ? '  ' + [s.cmd[0] === process.execPath ? 'node' : s.cmd[0], ...s.cmd[1]].join(' ') : '') + (why ? `  (${why})` : ''));
  }
  process.exit(0);
}

const results = [];
for (const s of steps) {
  const why = skipReason(s);
  if (why) { results.push({ s, status: 'skip', why }); continue; }
  console.log(`\n=== ${s.name}`);
  const start = Date.now();
  let ok;
  if (s.fn) {
    try { ok = s.fn(); } catch (e) { console.error(e.message); ok = false; }
  } else {
    const [program, list] = s.cmd;
    // Node refuses to start .bat files without a shell on Windows.
    const r = spawnSync(program, list, { cwd: path.join(root, s.cwd || ''), stdio: 'inherit',
      shell: windows && program.endsWith('.bat') });
    if (r.error) console.error(`Could not start ${program}: ${r.error.message}`);
    ok = !r.error && r.status === 0;
  }
  results.push({ s, status: ok ? 'pass' : 'fail', ms: Date.now() - start });
}

console.log('\n=== 汇总');
for (const r of results) {
  const mark = { pass: '通过', fail: '失败', skip: '跳过' }[r.status];
  console.log(`${mark}  ${r.s.name}${r.status === 'skip' ? `（${r.why}）` : `  ${(r.ms / 1000).toFixed(1)} s`}`);
}
const failed = results.filter(r => r.status === 'fail');
const skipped = results.filter(r => r.status === 'skip').length;
console.log(`\n${results.length - failed.length - skipped} 项通过，${failed.length} 项失败，${skipped} 项跳过。`);
process.exit(failed.length ? 1 : 0);
