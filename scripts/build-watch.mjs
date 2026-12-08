// Builds one signed RPK per watch target into vela/dist/StrengthVela-<version>-<target>.rpk.
// Usage: node scripts/build-watch.mjs [--expect <apk signer sha256>] [target ...]
// Needs vela/node_modules (npm ci) and the local signing pems in vela/sign/release.
import { cpSync, existsSync, mkdirSync, readFileSync, readdirSync, rmSync, symlinkSync, writeFileSync, copyFileSync } from 'node:fs'
import { execFileSync } from 'node:child_process'
import { join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { targets, page, manifest } from '../vela/targets/compose.mjs'

const root = resolve(fileURLToPath(new URL('..', import.meta.url)))
const vela = join(root, 'vela')
const args = process.argv.slice(2)
const expectAt = args.indexOf('--expect')
const expected = expectAt >= 0 ? args.splice(expectAt, 2)[1].toLowerCase() : ''
const wanted = args.length ? targets.filter(t => args.includes(t.id)) : targets
if (!wanted.length) throw new Error('unknown target: ' + args.join(', '))
if (!existsSync(join(vela, 'sign/release/private.pem'))) throw new Error('vela/sign/release is missing (local signing pems)')

const toolkit = join(vela, 'node_modules/aiot-toolkit')
const bin = JSON.parse(readFileSync(join(toolkit, 'package.json'), 'utf8')).bin
const aiot = join(toolkit, typeof bin === 'string' ? bin : bin.aiot)
const version = JSON.parse(readFileSync(join(vela, 'src/manifest.json'), 'utf8')).versionName
const dist = join(vela, 'dist')
mkdirSync(dist, { recursive: true })

for (const target of wanted) {
  const stage = join(vela, '.targets', target.id)
  rmSync(join(vela, '.targets'), { recursive: true, force: true })
  mkdirSync(stage, { recursive: true })
  cpSync(join(vela, 'src'), join(stage, 'src'), { recursive: true })
  cpSync(join(vela, 'sign'), join(stage, 'sign'), { recursive: true })
  copyFileSync(join(vela, 'package.json'), join(stage, 'package.json'))
  symlinkSync(join(vela, 'node_modules'), join(stage, 'node_modules'), 'junction')
  writeFileSync(join(stage, 'src/pages/index/index.ux'), page(target))
  writeFileSync(join(stage, 'src/manifest.json'), manifest(target))
  execFileSync(process.execPath, [aiot, 'release'], { cwd: stage, stdio: ['ignore', 'ignore', 'inherit'] })
  const built = readdirSync(join(stage, 'dist')).find(name => name.endsWith('.rpk'))
  if (!built) throw new Error(target.id + ': aiot produced no RPK')
  const out = join(dist, 'StrengthVela-' + version + '-' + target.id + '.rpk')
  copyFileSync(join(stage, 'dist', built), out)
  const signer = execFileSync(process.execPath, [join(root, 'scripts/check-rpk.mjs'), out], { encoding: 'utf8' }).trim()
  if (expected && signer !== expected) throw new Error(target.id + ': RPK signer ' + signer + ' differs from ' + expected)
  console.log(target.id.padEnd(14) + ' ' + target.name + ' · designWidth ' + target.designWidth + ' · signer ' + signer + '\n  ' + out)
}
rmSync(join(vela, '.targets'), { recursive: true, force: true })
