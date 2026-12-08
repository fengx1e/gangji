import assert from 'node:assert/strict'
import { test } from 'node:test'
import { targets, page, manifest, block } from '../targets/compose.mjs'

const s4 = page(targets.find(t => t.id === 's4'))
const script = block(s4, 'script')

test('every target keeps the package and sets its own design width', () => {
  for (const target of targets) {
    const json = JSON.parse(manifest(target))
    assert.equal(json.package, 'com.strengthvela.training')
    assert.equal(json.config.designWidth, target.designWidth)
  }
})

test('rect targets run the S4 script unchanged', () => {
  for (const target of targets.filter(t => t.template)) assert.equal(block(page(target), 'script'), script)
})

test('rect templates only call handlers and bind fields the shared script defines', () => {
  for (const target of targets.filter(t => t.template)) {
    const template = block(page(target), 'template')
    for (const [, handler] of template.matchAll(/onclick="(\w+)"/g)) {
      assert.match(script, new RegExp('\\n  ' + handler + '\\('), target.id + ' calls missing ' + handler)
    }
    for (const [, expr] of template.matchAll(/\{\{\s*([^}]+?)\s*\}\}/g)) {
      const name = expr.match(/^[\w$]+/)[0]
      if (name === '$item') continue
      assert.match(script, new RegExp('\\n    ' + name + ':'), target.id + ' binds missing ' + name)
    }
  }
})

test('every class a rect template uses is styled, and the screen matches the design width', () => {
  for (const target of targets.filter(t => t.template)) {
    const built = page(target)
    const style = block(built, 'style')
    const classes = new Set([...block(built, 'template').matchAll(/class="([^"]+)"/g)].flatMap(m => m[1].split(/\s+/)))
    for (const name of classes) assert.match(style, new RegExp('\\.' + name + ' \\{'), target.id + ' lacks .' + name)
    const screen = style.match(/\.screen \{[^}]*width: (\d+)px;\s*height: (\d+)px;[^}]*padding-top: (\d+)px;\s*padding-bottom: (\d+)px;/)
    assert.equal(Number(screen[1]), target.designWidth)
    // Header, panel and status must fit between the paddings.
    const height = name => Number(style.match(new RegExp('\\.' + name + ' \\{[^}]*?\\n  height: (\\d+)px'))[1])
    assert.ok(Number(screen[3]) + height('topMeta') + height('panel') + height('status') + Number(screen[4]) <= Number(screen[2]),
      target.id + ' overflows vertically')
  }
})
