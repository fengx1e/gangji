import { readFileSync, writeFileSync, mkdirSync, readdirSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

// Bundle only local, committed UI sources and the generated training core.
// The desktop lab is never copied into the HAP.
export function makeDemo(markup, resources, output) {
  const here = fileURLToPath(new URL('.', import.meta.url));
  const read = path => readFileSync(path, 'utf8');
  const app = markup.replace('<html ', '<html data-demo ')
    .replace(/<meta http-equiv="Content-Security-Policy"[^>]+>/, '')
    .replace(/<link rel="stylesheet" href="([^"]+)">/g,
      (_, name) => '<style>' + read(join(resources, name)) + '</style>')
    .replace(/<script src="([^"]+)"><\/script>/g,
      (_, name) => '<script>' + read(join(resources, name)).replace(/<\/script/gi, '<\\/script') + '</script>');
  const shared = ['protocol', 'form', 'theme'].map(name =>
    read(join(here, '../../vela/src/common', name + '.js')).replace(/^export /gm, '')).join('\n');
  const licenses = readdirSync(join(resources,'licenses')).map(file =>
    read(join(resources,'licenses',file))).join('\n\n');
  const html = read(join(here,'index.html'))
    .replace('<!--NOTICES-->', () => licenses.replaceAll('&','&amp;').replaceAll('<','&lt;'))
    .replace('/*SHARED*/', () => shared)
    .replace('/*WATCH*/', () => read(join(here, 'watch.js')))
    .replace('/*APP*/', () => JSON.stringify(app).replaceAll('<','\\u003c'));
  mkdirSync(output, {recursive:true});
  writeFileSync(join(output, 'Gangji-Demo.html'), html);
  // A single-file phone preview has its own storage and no simulated watch.
  const phone = app.replace('<html data-demo ', '<html data-phone-preview ')
    .replace('</head>', '<style>body{max-width:460px;margin:auto} .app-shell{position:relative}</style></head>')
    .replace('</body>', () => '<template>' + licenses.replaceAll('&','&amp;').replaceAll('<','&lt;') + '</template></body>');
  writeFileSync(join(output, 'Gangji-Phone.html'), phone);
}
