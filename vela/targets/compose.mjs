// Builds the watch page for one target. The S4 page (src/pages/index/index.ux) is the source of the
// script; other targets swap in their own template and style so every device runs the same logic.
import { readFileSync } from 'node:fs'

const vela = new URL('../', import.meta.url)
const read = path => readFileSync(new URL(path, vela), 'utf8')

export const targets = JSON.parse(read('targets/targets.json'))

export function block(source, tag) {
  const match = source.match(new RegExp('<' + tag + '>[\\s\\S]*?</' + tag + '>'))
  if (!match) throw new Error('missing <' + tag + '>')
  return match[0]
}

export function page(target) {
  const base = read('src/pages/index/index.ux')
  if (!target.template) return base
  return [block(read('targets/' + target.template), 'template'), block(base, 'script'),
    '<style>\n' + read('targets/' + target.style).trim() + '\n</style>', ''].join('\n\n')
}

export function manifest(target, version) {
  const json = JSON.parse(read('src/manifest.json'))
  json.config = Object.assign({}, json.config, { designWidth: target.designWidth })
  if (version) Object.assign(json, version)
  return JSON.stringify(json, null, 2) + '\n'
}
