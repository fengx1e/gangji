import { copyFileSync, rmSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const project = fileURLToPath(new URL('..', import.meta.url));
const checkout = process.argv[2];
if (!checkout || !path.isAbsolute(checkout)) throw new Error('Pass the absolute path of the opened Sites checkout.');
const manifestFile = path.join(checkout, '.openai/hosting.json');
const deployed = JSON.parse(readFileSync(manifestFile, 'utf8'));
if (typeof deployed.project_id !== 'string' || !deployed.project_id.startsWith('appgprj_')) {
  throw new Error('Open the existing Sites project before staging its update.');
}

function copy(source, dest) {
  const target = path.join(checkout, dest);
  mkdirSync(path.dirname(target), { recursive: true });
  copyFileSync(path.join(project, source), target);
}

// Ship only source and schema migrations. Local state and credentials are never staged.
for (const file of [
  '.gitignore', 'README.md', 'package.json', 'scripts/build.mjs', 'drizzle/0000_sync.sql', 'drizzle/0001_changes.sql',
  'test/site.test.mjs', 'worker/admin.js', 'worker/changes.js', 'worker/plans.js', 'worker/settings.js', 'worker/review.js', 'worker/analysis.js', 'drizzle/0002_delivery.sql', 'worker/data-source.js', 'worker/index.js', 'worker/shanghai-date.js',
  'worker/storage.js', 'worker/sync.js',
]) copy(file, file);
for (const name of ['coach.js','gym-index.js','gym-catalog.js']) copy('../../android/src/main/assets/'+name, 'upstream/'+name);
copy('../laiyingde-training/server/format.cjs', 'upstream/format.cjs');
copy('../laiyingde-training/server/tools.cjs', 'upstream/tools.cjs');
for (const file of ['stats.js', 'catalog.json', 'movekit.txt', 'exercises-dataset.txt']) {
  copy('../laiyingde-training/server/vendor/' + file, 'upstream/' + file);
}

// Only remove the obsolete staged copy in this verified Sites checkout.
rmSync(path.join(checkout, 'upstream/catalog-v1.json'), {force:true});
const manifest = JSON.parse(readFileSync(path.join(project, '.openai/hosting.json'), 'utf8'));
writeFileSync(manifestFile, JSON.stringify({ ...deployed, ...manifest }, null, 2) + '\n');
