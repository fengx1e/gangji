// The original 1072-key index remains valid when there are no additional clips.
import {createHash} from 'node:crypto';
import {existsSync, mkdirSync, readFileSync, writeFileSync} from 'node:fs';
import {join} from 'node:path';

function checked(file, expected) {
  const bytes = readFileSync(file);
  if (!/^[a-f0-9]{64}$/.test(expected) ||
      createHash('sha256').update(bytes).digest('hex') !== expected) {
    throw Error('Motion hash mismatch for ' + file);
  }
  return bytes;
}

export function copyVariants(root, target, keys) {
  const file = join(root, 'variants.json');
  if (!existsSync(file)) return null;
  const manifest = JSON.parse(readFileSync(file, 'utf8'));
  if (manifest?.version !== 1 || !manifest.items || Array.isArray(manifest.items) ||
      typeof manifest.items !== 'object') throw Error('Invalid motion variants');
  const indexed = new Set(keys);
  const clean = {version:1, items:{}};
  for (const [key, item] of Object.entries(manifest.items)) {
    const {station, primary, alternative, primarySha256, sha256} = item || {};
    if (!indexed.has(key) || !/^[a-z][a-z0-9_-]{0,63}$/.test(key) ||
        typeof station !== 'string' || !/^[a-z]+$/.test(station) ||
        !['plate', 'pin'].includes(primary) || !['plate', 'pin'].includes(alternative) ||
        primary === alternative || primarySha256 === sha256) {
      throw Error('Invalid motion variant for ' + key);
    }
    checked(join(target, key + '.webp'), primarySha256);
    const data = checked(join(root, alternative, key + '.webp'), sha256);
    mkdirSync(join(target, alternative), {recursive:true});
    writeFileSync(join(target, alternative, key + '.webp'), data);
    clean.items[key] = {station, primary, alternative, primarySha256, sha256};
  }
  writeFileSync(join(target, 'variants.json'), JSON.stringify(clean));
  return clean;
}
