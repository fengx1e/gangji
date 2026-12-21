import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { test } from 'node:test'
import { DEFAULT_FORM, FORMS, detectForm } from '../src/common/form.js'
import { WHEEL, wheelPad } from '../src/common/wheel.js'
import { DEFAULT_HEIGHT, EDGE, edgeGeometry } from '../src/common/edge.js'

const ux = readFileSync(new URL('../src/pages/index/index.ux', import.meta.url), 'utf8')
const manifest = JSON.parse(readFileSync(new URL('../src/manifest.json', import.meta.url), 'utf8'))
const block = tag => ux.match(new RegExp('<' + tag + '>([\\s\\S]*?)</' + tag + '>'))[1]
const template = block('template')
const script = block('script')
const style = block('style')

function parseCssRules(css) {
  const rules = {}
  const cleaned = css.replace(/\/\*[\s\S]*?\*\//g, '')
  for (const [, sel, body] of cleaned.matchAll(/([^{}]+)\{([^}]+)\}/g)) {
    const props = {}
    for (const [, k, v] of body.matchAll(/([\w-]+)\s*:\s*([^;]+);?/g)) props[k.trim()] = v.trim()
    for (const part of sel.split(',')) {
      const name = part.trim()
      if (!name) continue
      rules[name] = Object.assign(rules[name] || {}, props)
    }
  }
  return rules
}

const css = parseCssRules(style)
const px = (base, form, prop) => {
  const merged = Object.assign({}, css['.' + base], form !== 'round' ? css['.' + base + '-' + form] : null)
  const raw = merged[prop]
  assert.ok(raw !== undefined, `missing ${prop} on .${base} (${form})`)
  return Number(String(raw).replace('px', ''))
}

test('manifest declares universal watch package with system.device and designWidth 466', () => {
  assert.equal(manifest.package, 'com.strengthvela.training')
  assert.deepEqual(manifest.deviceTypeList, ['watch'])
  assert.equal(manifest.config.designWidth, 466)
  assert.ok(manifest.features.some(f => f.name === 'system.device'), 'manifest must declare system.device')
})

test('detectForm classifies all 4 Xiaomi Vela wearable form factors and falls back safely', () => {
  assert.equal(detectForm({ screenShape: 'circle', screenWidth: 466, screenHeight: 466 }), 'round')
  assert.equal(detectForm({ screenShape: 'circle', screenWidth: 480, screenHeight: 480 }), 'round')
  assert.equal(detectForm({ screenShape: 'rect', screenWidth: 432, screenHeight: 514 }), 'rect')
  assert.equal(detectForm({ screenShape: 'rect', screenWidth: 336, screenHeight: 480 }), 'compact')
  assert.equal(detectForm({ screenShape: 'pill-shaped', screenWidth: 192, screenHeight: 490 }), 'pill')
  assert.equal(detectForm({ screenShape: 'pill-shaped', screenWidth: 212, screenHeight: 520 }), 'pill')
  // Ratio fallback when screenShape is omitted by firmware
  assert.equal(detectForm({ screenWidth: 466, screenHeight: 466 }), 'round')
  assert.equal(detectForm({ screenWidth: 432, screenHeight: 514 }), 'rect')
  assert.equal(detectForm({ screenWidth: 336, screenHeight: 480 }), 'compact')
  assert.equal(detectForm({ screenWidth: 192, screenHeight: 490 }), 'pill')
  // Safe fallback
  assert.equal(detectForm(null), DEFAULT_FORM)
  assert.equal(detectForm({}), DEFAULT_FORM)
})

test('style uses only flat Vela single-class selectors (zero descendant combinators)', () => {
  for (const selector of Object.keys(css)) {
    assert.match(selector, /^\.[A-Za-z0-9_-]+$/, 'unsupported Vela selector: ' + selector)
  }
})

test('every static and form-suffixed class in template is styled, and handlers/bindings exist', () => {
  for (const [, raw] of template.matchAll(/class="([^"]+)"/g)) {
    // Whole-binding classes (the wheel's on/off slots) are checked in the wheel test below.
    const normalized = raw.replace(/\{\{\s*form\s*\}\}/g, '{FORM}').replace(/\{\{[^}]*\}\}/g, '')
    for (const token of normalized.split(/\s+/)) {
      if (!token) continue
      if (token.includes('{FORM}')) {
        const prefix = token.replace('{FORM}', '')
        for (const form of FORMS) {
          if (form === 'round') continue
          if ((prefix === 'restActions-' || prefix === 'smallBtn-' || prefix === 'restPrimary-') && form === 'pill') continue
          const full = '.' + prefix + form
          assert.ok(css[full], 'missing CSS class ' + full)
        }
      } else {
        assert.ok(css['.' + token], 'missing CSS class .' + token)
      }
    }
  }
  for (const [, handler] of template.matchAll(/onclick="(\w+)"/g)) {
    assert.match(script, new RegExp('\\n  ' + handler + '\\('), 'missing onclick handler ' + handler)
  }
})

test('all 5 target Xiaomi Vela devices fit vertically and horizontally under designWidth 466', () => {
  const devices = [
    { name: 'Watch S4', form: 'round', w: 466, h: 466 },
    { name: 'Watch S5', form: 'round', w: 480, h: 480 },
    { name: 'Redmi Watch 6', form: 'rect', w: 432, h: 514 },
    { name: 'Band 9 Pro', form: 'compact', w: 336, h: 480 },
    { name: 'Band 9', form: 'pill', w: 192, h: 490 },
    { name: 'Band 10', form: 'pill', w: 212, h: 520 }
  ]
  const dw = manifest.config.designWidth
  for (const d of devices) {
    const logicalH = d.h / (d.w / dw)
    const padTop = px('screen', d.form, 'padding-top')
    const padBottom = px('screen', d.form, 'padding-bottom')
    const topMeta = px('topMeta', d.form, 'height')
    const panel = px('panel', d.form, 'height')
    const status = px('status', d.form, 'height')
    const padPanel = px('padPanel', d.form, 'height')
    assert.ok(padTop + topMeta + panel + status + padBottom <= logicalH,
      `${d.name} (${d.form}) normal view overflows: ${padTop + topMeta + panel + status + padBottom} > ${logicalH.toFixed(1)}`)
    assert.ok(padTop + padPanel + padBottom <= logicalH,
      `${d.name} (${d.form}) pad view overflows: ${padTop + padPanel + padBottom} > ${logicalH.toFixed(1)}`)
    assert.ok(px('panel', d.form, 'width') <= dw, `${d.name} panel width > ${dw}`)
    assert.ok(px('padPanel', d.form, 'width') <= dw, `${d.name} padPanel width > ${dw}`)
  }
})

test('rest screen cannot scroll: ring sits on the unpadded root and stays inside the round screen', () => {
  const root = template.match(/<div class="root">\s*<progress[^>]*class="restRing"/)
  assert.ok(root, 'restRing must be the first child of the unpadded .root, outside the padded .screen')
  assert.equal(css['.root'].padding, undefined)
  assert.equal(css['.root']['padding-top'], undefined)
  const bottom = px('restRing', 'round', 'top') + px('restRing', 'round', 'height')
  const right = px('restRing', 'round', 'left') + px('restRing', 'round', 'width')
  assert.ok(bottom <= 466 && right <= 466, `restRing spills out of the 466px screen: ${right}x${bottom}`)
})

test('rest panel content fits its panel on every form', () => {
  const m = (base, form, prop) => {
    const merged = Object.assign({}, css['.' + base], form !== 'round' ? css['.' + base + '-' + form] : null)
    return Number(String(merged[prop] || '0').replace('px', ''))
  }
  const box = (base, form) => m(base, form, 'height') + m(base, form, 'margin-top') + m(base, form, 'margin-bottom')
  for (const form of FORMS) {
    const used0 = box('restBadge', form) + box('clock', form) + box('next', form) + box('subLabel', form)
    let used = used0
    used += form === 'pill' ? box('restActionsPill', form) : box('restActions', form)
    const panel = px('panel', form, 'height')
    assert.ok(used <= panel, `${form} rest view needs ${used}px but the panel is ${panel}px`)
  }
})

test('overview wheel: CSS matches the slot table, slots fit the panel, and on/off classes exist', () => {
  for (const form of FORMS) {
    const w = WHEEL[form]
    assert.equal(px('slot', form, 'height'), w.slot, form + ' slot height')
    assert.equal(px('wheel', form, 'height'), w.view, form + ' wheel height')
    assert.equal(px('wheelPad', form, 'height'), wheelPad(form), form + ' wheel pad')
    const title = form === 'round' ? 0 : px('planTitle', form, 'height')
    assert.ok(title + w.view <= px('panel', form, 'height'), form + ' wheel overflows its panel')
    assert.ok(px('wheel', form, 'width') <= px('panel', form, 'width'), form + ' wheel wider than panel')
    for (const on of ['wCardOn', 'wBtnOn']) {
      assert.ok(px(on, form, 'height') <= w.slot, `${form} ${on} taller than its slot`)
      assert.ok(px(on, form, 'width') <= px('wheel', form, 'width'), `${form} ${on} wider than the wheel`)
    }
    // The middle slot is visibly larger than its neighbours.
    assert.ok(px('wCardOff', form, 'height') < px('wCardOn', form, 'height'))
    assert.ok(px('wNameOff', form, 'font-size') < px('wNameOn', form, 'font-size'))
    for (const base of ['wCard', 'wCardOn', 'wCardOff', 'wName', 'wNameOn', 'wNameOff', 'wCount', 'wCountOn', 'wCountOff', 'wBtn', 'wBtnOn', 'wBtnOff']) {
      assert.ok(css['.' + base], 'missing .' + base)
      if (form !== 'round') assert.ok(css['.' + base + '-' + form], `missing .${base}-${form}`)
      assert.ok(script.includes("cls('" + base + "')"), 'wheelClasses does not build ' + base)
    }
  }
  for (const form of FORMS) {
    // Capsules: every card and button has half-circle ends.
    for (const b of ['wCardOn', 'wCardOff', 'wBtnOn', 'wBtnOff']) {
      assert.equal(px(b, form, 'border-radius'), px(b, form, 'height') / 2, `${form} .${b} is not a capsule`)
    }
    // Row cards: name + count fit between the paddings and the 3px border.
    if (form !== 'pill') {
      for (const [card, name, count] of [['wCardOn', 'wNameOn', 'wCountOn'], ['wCardOff', 'wNameOff', 'wCountOff']]) {
        const inner = px(card, form, 'width') - px(card, form, 'padding-left') - px(card, form, 'padding-right') - 6
        assert.ok(px(name, form, 'width') + px(count, form, 'width') <= inner, `${form} ${card} content overflows`)
      }
    }
  }
  // Vela does not reset a property the new class leaves out: On and Off must declare the same properties,
  // or a slot that was dimmed once stays dim after it scrolls back to the middle.
  for (const pair of ['wCard', 'wName', 'wCount', 'wBtn']) {
    for (const suffix of ['', '-rect', '-compact', '-pill']) {
      const on = Object.keys(css['.' + pair + 'On' + suffix] || {}).sort()
      const off = Object.keys(css['.' + pair + 'Off' + suffix] || {}).sort()
      assert.deepEqual(on, off, `.${pair}On${suffix} and .${pair}Off${suffix} declare different properties`)
    }
  }
  // Round: the small slots above and below the middle must fit the circle.
  const r = 233
  const dy = WHEEL.round.slot + px('wCardOff', 'round', 'height') / 2
  const chord = 2 * Math.sqrt(r * r - dy * dy)
  assert.ok(px('wCardOff', 'round', 'width') <= chord, `round side slot ${px('wCardOff', 'round', 'width')} > chord ${chord.toFixed(0)}`)
})

test('overview list is a natively scrolled <scroll>, so the crown can turn it', () => {
  assert.match(template, /<scroll id="wheel"[^>]*scroll-y="true"[^>]*onscroll="wheelScroll"/)
  assert.doesNotMatch(template, /<list[ >]/)
  assert.match(script, /\n  tapSlot\(index\)/)
})

test('group view keeps its content inside the round panel', () => {
  const box = (base, form) => px(base, form, 'height') +
    Number(String(css['.' + base]['margin-top'] || '0').replace('px', '')) +
    Number(String(css['.' + base]['margin-bottom'] || '0').replace('px', ''))
  const used = box('heading', 'round') + box('subLabel', 'round') + box('metrics', 'round') + box('actions', 'round')
  assert.ok(used <= px('panel', 'round', 'height'), `round group view needs ${used}px`)
})

test('rest ring and edge countdown are not hidden behind .screen', () => {
  // 0.4.1 put the ring before .screen, whose black background then covered it on the watch.
  assert.equal(css['.screen']['background-color'], undefined, '.screen must stay transparent')
  assert.equal(css['.root']['background-color'], '#000000')
  const body = template.match(/<div class="root">([\s\S]*?)<div class="screen/)[1]
  assert.match(body, /class="restRing"/)
  assert.match(body, /class="edgeLayer"/)
  assert.ok(px('restRing', 'round', 'stroke-width') >= 12, 'round ring should be thicker')
})

test('edge countdown CSS matches edge.js and clears the rest content', () => {
  assert.equal(px('edgeArc', 'round', 'stroke-width'), EDGE.stroke)
  const band = EDGE.inset + EDGE.stroke
  for (const form of ['rect', 'compact', 'pill']) {
    const R = edgeGeometry(form, DEFAULT_HEIGHT[form]).radius
    assert.equal(px('edgeArc', form, 'radius'), R, form + ' arc radius')
    assert.equal(px('edgeArc', form, 'width'), 2 * R)
    assert.equal(px('edgeArc', form, 'center-x'), R)
    // Rest content stays inside the band, top and bottom too.
    for (const base of ['clock', 'next', 'subLabel']) assert.ok(px(base, form, 'width') <= 466 - 2 * band, `${form} .${base} under the edge`)
    assert.ok(px('screen', form, 'padding-top') >= band && px('screen', form, 'padding-bottom') >= band, form + ' padding under the edge')
  }
})

test('rest view: nothing touches the 14px rest ring on any screen (8px clearance, fonts unchanged)', async () => {
  const { makeRestLayout, collisions, CLEARANCE } = await import('./rest-layout.mjs')
  const r = css['.restRing']
  const n = v => Number(String(v).replace(/px|deg/, ''))
  const ring = { left: n(r.left), top: n(r.top), centerX: n(r['center-x']), centerY: n(r['center-y']), radius: n(r.radius), stroke: n(r['stroke-width']) }
  const layout = makeRestLayout(css)
  // Worst realistic strings: a workout past one hour, a long next set; status and next are ellipsized.
  const long = { clock: '01:30', status: '', next: '第 12 组 · 102.5 kg × 12 次' }
  const cases = [
    ['round', 466, '14:32 · 1:23:41'], ['round', 480 * 466 / 480, '14:32 · 1:23:41'],
    ['rect', 554, '14:32  ·  1:23:41'], ['compact', 666, '14:32  ·  1:23:41'],
    ['pill', 1189, '14:32 1:23:41'], ['pill', 1143, '14:32 1:23:41']
  ]
  assert.ok(CLEARANCE >= 8)
  for (const [form, H, meta] of cases) {
    const texts = Object.assign({}, long, { meta, next: form === 'pill' ? '102.5kg × 12' : long.next })
    assert.deepEqual(collisions(form, H, layout(form, H, texts), ring), [], `${form} ${H}`)
  }
  // The fonts the user reads during rest stay as they were in 0.4.2.
  assert.equal(px('clock', 'round', 'font-size'), 80)
  assert.equal(px('next', 'round', 'font-size'), 27)
  assert.equal(px('smallBtn', 'round', 'font-size'), 27)
  assert.equal(px('clockText', 'round', 'font-size'), 22)
  assert.equal(px('clock', 'pill', 'font-size'), 118)
  assert.equal(px('btn', 'pill', 'font-size'), 46)
})

test('companion idle view fits every display without step sensor access', () => {
  assert.ok(!manifest.features.some(f => f.name === 'system.sensor'))
  assert.doesNotMatch(ux, /独立训练|StepMonitor|system.sensor/)
  for (const form of FORMS) {
    const used = ['brandIcon','heading','subLabel','syncStart']
      .reduce((h,key)=>h+px(key,form,'height'),0)
    assert.ok(used <= px('panel',form,'height'), form)
    assert.ok(px('syncStart',form,'width') <= px('panel',form,'width'), form)
  }
})
