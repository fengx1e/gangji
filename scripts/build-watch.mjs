// Builds the single universal signed Vela RPK into vela/dist/LaiYingDe-Vela-<version>-watch.rpk.
// Auto-adapts at runtime across round watches (S4/S3/S5), square watches (Redmi Watch 6),
// Pro bands (Band 9 Pro), and narrow pill bands (Band 9/10).
// Usage: node scripts/build-watch.mjs [--expect <apk signer sha256>]
import { copyFileSync, existsSync, mkdirSync, readFileSync, readdirSync, rmSync } from 'node:fs'
import { execFileSync } from 'node:child_process'
import { join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const root = resolve(fileURLToPath(new URL('..', import.meta.url)))
const vela = join(root, 'vela')
const args = process.argv.slice(2)
const expectAt = args.indexOf('--expect')
const expected = expectAt >= 0 ? args.splice(expectAt, 2)[1].toLowerCase() : ''

if (!existsSync(join(vela, 'sign/release/private.pem'))) {
  throw new Error('vela/sign/release is missing (local signing pems)')
}

const toolkit = join(vela, 'node_modules/aiot-toolkit')
const bin = JSON.parse(readFileSync(join(toolkit, 'package.json'), 'utf8')).bin
const aiot = join(toolkit, typeof bin === 'string' ? bin : bin.aiot)
const manifest = JSON.parse(readFileSync(join(vela, 'src/manifest.json'), 'utf8'))
const version = manifest.versionName
const dist = join(vela, 'dist')
mkdirSync(dist, { recursive: true })

// Clean stale raw package output before compiling so we always pick up the freshly built RPK.
for (const name of readdirSync(dist)) {
  if (name.endsWith('.rpk') && !name.startsWith('LaiYingDe-Vela-')) {
    rmSync(join(dist, name), { force: true })
  }
}

execFileSync(process.execPath, [aiot, 'release'], { cwd: vela, stdio: ['ignore', 'ignore', 'inherit'] })
const built = readdirSync(dist).find(name => name.endsWith('.rpk') && !name.startsWith('LaiYingDe-Vela-'))
if (!built) throw new Error('aiot release produced no RPK in vela/dist')

const out = join(dist, 'LaiYingDe-Vela-' + version + '-watch.rpk')
copyFileSync(join(dist, built), out)
rmSync(join(dist, built), { force: true })

const signer = execFileSync(process.execPath, [join(root, 'scripts/check-rpk.mjs'), out], { encoding: 'utf8' }).trim()
if (expected && signer !== expected) {
  throw new Error('RPK signer ' + signer + ' differs from ' + expected)
}
console.log('watch (universal) · designWidth ' + manifest.config.designWidth + ' · signer ' + signer + '\n  ' + out)
