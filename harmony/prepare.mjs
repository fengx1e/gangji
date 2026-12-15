import { readFileSync as read, writeFileSync as write, mkdirSync, copyFileSync, cpSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = dirname(fileURLToPath(import.meta.url));
const assets = resolve(root, '../android/src/main/assets');
const out = join(root, 'entry/src/main/resources/rawfile/phone');
const media = join(root, 'AppScope/resources/base/media');
mkdirSync(out, {recursive:true});
mkdirSync(media, {recursive:true});
copyFileSync(resolve(root, '../docs/brand/laiyingde.png'), join(media, 'icon.png'));
const source = read(join(assets, 'phone.html'), 'utf8');
const files = [...source.matchAll(/(?:src|href)="([\w.-]+\.(?:css|js))"/g)].map(m => m[1]);
if (!files.includes('phone.js') || !files.includes('catalog.js')) throw Error('Missing phone entry or catalog');
for (const file of files) copyFileSync(join(assets, file), join(out, file));
// Inline the credited photographs and Blender renders for packaged and single-file previews.
for (const file of ['gyms.css','gear-models.css']) {
  write(join(out,file),read(join(assets,file),'utf8').replace(/url\("((?:gear-models|gear-photos)\/[a-z-]+\.webp)"\)/g,
    (_,image)=>'url("data:image/webp;base64,'+read(join(assets,image)).toString('base64')+'")'));
}
cpSync(join(assets, 'licenses'), join(out, 'licenses'), {recursive:true});
copyFileSync(resolve(root,'../LICENSE'), join(out,'licenses/Gangji.txt'));
copyFileSync(join(root,'web/Apache-2.0.txt'), join(out,'licenses/Apache-2.0.txt'));
write(join(out,'licenses/core.txt'), 'TeaVM 0.14.1 (https://teavm.org/) and android-json 0.0.20131108.vaadin1 (Android Open Source Project) are used in the compiled JS core under Apache-2.0.');
for (const file of ['host.js','phone-local.css']) copyFileSync(join(root,'web',file),join(out,file));
copyFileSync(join(root,'core/build/web/core.js'),join(out,'core.js'));
const markup = source
  .replace(/<meta http-equiv="Content-Security-Policy"[^>]+>/,
    `<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'self' resource:; style-src 'self' 'unsafe-inline' resource:; img-src data: resource:; base-uri 'none'">`)
  .replace('<main id="body" class="app-body"></main>',
    '<main id="body" class="app-body"><p class="launch">正在加载来硬的…</p></main>')
  .replace('</head>', '<link rel="stylesheet" href="phone-local.css"></head>')
  .replace('<script src="phone.js">', '<aside hidden role="status" id="notice"></aside>\n  <script src="core.js"></script>\n  <script src="host.js"></script>\n  <script src="phone.js">');
write(join(out,'phone.html'),markup);
console.log('Staged phone UI from',files.length,'assets in',out);
if (process.argv.includes('--project')) {
  const { packProject } = await import('./project.mjs');
  packProject(root, files);
}
if (process.argv.includes('--demo')) {
  const { makeDemo } = await import('./preview/build.mjs');
  makeDemo(markup, out, resolve(root,'../build'));
}
