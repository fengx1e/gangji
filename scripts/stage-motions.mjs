// Freeze a local, untracked snapshot. The artist's live review tree is never modified.
import { readFileSync, writeFileSync, mkdirSync, existsSync, realpathSync } from 'node:fs'
import { join, resolve, dirname, sep } from 'node:path'
import { createHash } from 'node:crypto'
import { fileURLToPath } from 'node:url'
import { runInNewContext } from 'node:vm'

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const [base, dest] = process.argv.slice(2)
if (!base || !dest) throw Error('Usage: node scripts/stage-motions.mjs <art-root> <fresh-output>')
const art = realpathSync(base)
const dir = resolve(dest)
if (existsSync(dir)) throw Error('Use a new output directory to avoid mixing revisions')
const json = file => JSON.parse(readFileSync(join(art, 'motion-coverage', file), 'utf8'))
const review = json('review-status.json')
const reports = new Map(json('validation/series-report.json').results.map(r => [r.key, r]))
// Use new versions of these four existing demonstrations without inheriting old votes.
const replacements = new Set(['crunches','decline-crunch','bodyweight-russian-twist','machine-face-pulls'])
const supplement = join(art, 'personal-six', 'manifest.json')
const extras = new Map()
if (existsSync(supplement)) {
  for (const row of JSON.parse(readFileSync(supplement, 'utf8')).results) {
    if (extras.has(row.key)) throw Error('Duplicate supplemental motion '+row.key)
    extras.set(row.key,row)
  }
}
const window = {}
runInNewContext(readFileSync(join(root, 'android/src/main/assets/catalog.js'), 'utf8'), {window})
const catalog = window.EXERCISE_LIST
const previous = JSON.parse(readFileSync(join(root,'scripts/exercise-ids.json'),'utf8'))
const hash = data => createHash('sha256').update(data).digest('hex')
const keys = new Set()
const files = []
const ready = []
const missing = []
const target = join(dir, 'assets/motions')
mkdirSync(target, {recursive:true})
for (const {k:key, n:name} of catalog) {
  if (!/^[a-z][a-z0-9_-]{0,63}$/.test(key) || keys.has(key)) throw Error('Invalid key '+key)
  keys.add(key)
  // The review package and Blender output may predate the public ID registry.
  const sourceKey = review.entries[key] || reports.has(key) || extras.has(key) ? key : previous[key] || key
  let item = review.entries[sourceKey], report = reports.get(sourceKey)
  const supplemental = extras.has(sourceKey) && ((!item && !report) || replacements.has(sourceKey))
  if (supplemental) {
    report = extras.get(sourceKey)
    if (!report.passed || report.frames !== 90 || report.name !== name) throw Error('Invalid supplemental render '+key)
    item = {source:join('personal-six','outputs',sourceKey,sourceKey+'-720.mp4'), decode:true, stage:'queued'}
  }
  if (!item?.source || !report?.playable || !item.decode) { missing.push(key); continue }
  const h = report.sha256
  const digest = hash('{'+Object.keys(h).sort().map(k=>JSON.stringify(k)+': '+JSON.stringify(h[k])).join(', ')+'}')
  const reviewed = item.stage === 'ready' && item.pass && item.vote === '通过' && report.passed &&
    !item.errors.length && !item.notes.length && digest.startsWith(item.rev)
  const file = sourceKey+'-360.webp'
  const source = realpathSync(resolve(art, dirname(item.source), file))
  if (!source.startsWith(art+sep)) throw Error('File outside render tree')
  const data = readFileSync(source)
  const sha256 = hash(data)
  if (data.toString('ascii',0,4) !== 'RIFF' || data.toString('ascii',8,12) !== 'WEBP' ||
      data.readUInt32LE(4)+8 !== data.length || !data.includes('ANMF')) {
    missing.push(key)
    continue
  }
  if (supplemental && h[file] !== sha256) throw Error('Stale supplemental render '+key)
  const approved = reviewed && h[file] === sha256
  if (approved) ready.push(key)
  const path = 'assets/motions/' + key + '.webp'
  writeFileSync(join(dir,path),data)
  files.push({key,name,path,approved,sha256,bytes:data.length})
}
if (!keys.size) throw Error('Missing catalog')
const list = {time:review.time, total:keys.size, bundled:files.length, approved:ready.length, pending:files.length-ready.length, missing}
if (!missing.length) writeFileSync(join(target,'index.json'),JSON.stringify(files.map(f=>f.key)))
writeFileSync(join(dir,'manifest.json'),JSON.stringify({...list,files},null,2))
console.log(list)
if (missing.length) process.exitCode=1
