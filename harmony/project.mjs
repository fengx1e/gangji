import { mkdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { execFileSync } from 'node:child_process';

// Collect only files needed by DevEco. Never include local IDE state or signing material.
export function packProject(root, assets) {
  const build = join(root, '../build');
  const phone = 'entry/src/main/resources/rawfile/phone/';
  const entries = [
    'AppScope/app.json5', 'AppScope/resources/base/element/string.json',
    'AppScope/resources/base/media/icon.png', 'hvigor/hvigor-config.json5',
    'hvigorfile.ts', 'build-profile.json5', 'oh-package.json5',
    'entry/hvigorfile.ts', 'entry/build-profile.json5', 'entry/oh-package.json5',
    'entry/src/main/module.json5', 'entry/src/main/ets/entryability/EntryAbility.ets',
    'entry/src/main/ets/pages/Index.ets', 'entry/src/main/ets/pages/WorkoutNotice.ets', 'entry/src/main/resources/base/element/color.json',
    'entry/src/main/resources/base/profile/main_pages.json',
    ...[...assets, 'phone.html', 'phone-local.css', 'host.js', 'core.js',
      'licenses/Apache-2.0.txt', 'licenses/core.txt', 'licenses/LaiYingDe.txt',
      'licenses/exercises-dataset.txt', 'licenses/movekit.txt', 'licenses/gear-photos.txt',
      'licenses/react-native-body-highlighter.txt'].map(name => phone + name)
  ];
  for (const path of entries.filter(name => name.endsWith('build-profile.json5'))) {
    const profile = JSON.parse(readFileSync(join(root, path), 'utf8'));
    if (profile.app?.signingConfigs?.length || /signingConfig|storePassword|keyPassword|storeFile/.test(JSON.stringify(profile))) {
      throw Error('Export only from an unsigned project without local credentials');
    }
  }
  mkdirSync(build, {recursive:true});
  const archive = join(build, 'LaiYingDe-DevEco.zip');
  execFileSync('tar', ['-acf', archive, ...entries], {cwd:root});
  console.log('DevEco project:', archive);
}
