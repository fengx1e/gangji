// Real-time barbell. The outermost plate is the app logo, so the bar seen end-on is the brand mark.
import {
  WebGLRenderer, Scene, PerspectiveCamera, Group, Mesh, MeshStandardMaterial, MeshPhysicalMaterial, MeshBasicMaterial,
  LatheGeometry, CylinderGeometry, CircleGeometry, PlaneGeometry, RingGeometry, Vector2, Vector3, CanvasTexture, SRGBColorSpace,
  NeutralToneMapping, DirectionalLight, PMREMGenerator, RepeatWrapping, PCFShadowMap, ShadowMaterial, Color,
} from 'three';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';

const LOGO = 'M64 41 C53 58 59 69 73 74 Q128 38 183 74 C197 69 203 58 192 41 Q189 36 195 38 C220 49 232 80 212 100 C222 112 227 130 227 147 C227 194 183 228 128 228 C73 228 29 194 29 147 C29 130 34 112 44 100 C24 80 36 49 61 38 Q67 36 64 41 Z M67 106 Q67 101 72 103 L111 122 Q118 126 111 128 C80 133 71 128 67 106 Z M141 125 C148 115 173 103 181 101 Q190 99 189 112 Q189 119 182 119 Q159 121 144 130 Q136 133 141 125 Z M54 142 Q56 137 61 139 Q66 140 64 146 L55 170 Q53 175 48 173 Q43 171 45 166 Z M202 142 Q200 137 195 139 Q190 140 192 146 L201 170 Q203 175 208 173 Q213 171 211 166 Z M69 140 Q71 134 77 136 L80 137 Q86 139 84 145 L80 156 Q128 184 176 156 L172 145 Q170 139 176 137 L179 136 Q185 134 187 140 L199 173 Q201 179 195 181 L192 182 Q186 184 184 178 L181 169 Q128 198 75 169 L72 178 Q70 184 64 182 L61 181 Q55 179 57 173 Z';
const R = 2.25; // plate radius, 45 cm
const LIME = '#c8ff2e', INK = '#15161b';

function canvas(size, draw) {
  const c = document.createElement('canvas'); c.width = c.height = size;
  draw(c.getContext('2d'), size);
  const t = new CanvasTexture(c); t.colorSpace = SRGBColorSpace; t.anisotropy = 8; return t;
}
function arcText(g, text, r, mid, size, spread, flip) {
  g.font = `900 ${size}px "Lyd Num","Archivo","Lyd Sans","Noto Sans CJK SC",sans-serif`;
  g.textAlign = 'center'; g.textBaseline = 'middle';
  const chars = [...text], step = spread / r;
  chars.forEach((ch, i) => {
    const a = mid + (i - (chars.length - 1) / 2) * step * (flip ? -1 : 1);
    g.save(); g.rotate(a); g.translate(0, -r); if (flip) g.rotate(Math.PI); g.fillText(ch, 0, 0); g.restore();
  });
}
function plateFace(kg, ink, fill) {
  return canvas(1024, (g, s) => {
    g.fillStyle = fill; g.fillRect(0, 0, s, s); g.translate(s / 2, s / 2); g.fillStyle = ink;
    arcText(g, String(kg), 330, 0, 190, 128); arcText(g, String(kg), 330, Math.PI, 190, 128);
    arcText(g, '来硬的', 335, Math.PI / 2, 96, 112); arcText(g, 'KILOGRAM', 335, -Math.PI / 2, 62, 58);
  });
}
function logoFace() {
  return canvas(1024, (g, s) => {
    g.fillStyle = LIME; g.fillRect(0, 0, s, s); g.translate(s / 2, s / 2); g.rotate(-Math.PI / 2); g.translate(-s / 2, -s / 2);
    const k = s / 256 * .82; g.translate(s / 2 - 128 * k, s / 2 - 133 * k); g.scale(k, k);
    g.fillStyle = '#0b090a'; g.fill(new Path2D(LOGO), 'evenodd');
  });
}
/** Turned profile of one bumper plate, axis along Y before it is laid on the bar. */
function plate(kg, width, color, ink, logo) {
  const g = new Group(), w = width / 2, hub = logo ? 0 : .27;
  const p = [[hub, -w * .72], [.62, -w * .72], [.68, -w * .5], [1.12, -w * .5], [1.2, -w], [R - .1, -w], [R - .03, -w + .03], [R, -w + .1],
    [R, w - .1], [R - .03, w - .03], [R - .1, w], [1.2, w], [1.12, w * .5], [.68, w * .5], [.62, w * .72], [hub, w * .72]];
  const lp = [[0, -w], [R - .1, -w], [R - .03, -w + .03], [R, -w + .1], [R, w - .1], [R - .03, w - .03], [R - .1, w], [0, w]];
  const body = new Mesh(new LatheGeometry((logo ? lp : p).map(a => new Vector2(...a)), 128),
    new MeshPhysicalMaterial({ color, roughness: logo ? .5 : .62, clearcoat: logo ? .5 : .12, clearcoatRoughness: .5 }));
  body.castShadow = body.receiveShadow = true; g.add(body);
  if (logo) {
    const face = new Mesh(new CircleGeometry(R - .1, 128), new MeshPhysicalMaterial({ map: logoFace(), roughness: .42, clearcoat: .5, clearcoatRoughness: .5 }));
    face.rotation.x = -Math.PI / 2; face.position.y = w + .004; g.add(face); g.userData.face = face;
  } else {
    const map = plateFace(kg, ink, color);
    for (const side of [1, -1]) {
      const face = new Mesh(new RingGeometry(1.22, R - .11, 128), new MeshStandardMaterial({ map, roughness: .6 }));
      face.rotation.x = -side * Math.PI / 2; face.position.y = side * (w + .004); g.add(face);
    }
    const steel = new Mesh(new CylinderGeometry(.6, .6, width * .8, 64), new MeshStandardMaterial({ color: '#c9ced4', metalness: 1, roughness: .26 }));
    g.add(steel);
  }
  g.rotation.z = -Math.PI / 2; g.userData.width = width; return g;
}

export const PLATES = [ // inner to outer, both sides
  { kg: 20, width: .62, color: '#1b1d23', ink: '#c8ff2e' },
  { kg: 15, width: .5, color: '#204adb', ink: '#ffffff' },
  { kg: 5, width: .3, color: '#f1f0ec', ink: '#15161b' },
  { kg: 0, width: .3, color: LIME, ink: INK, logo: true },
];
export function createBarbell(el, { shadow = true, dpr = 2, paper = '#f4f3f0' } = {}) {
  const renderer = new WebGLRenderer({ canvas: el, antialias: true, alpha: true, preserveDrawingBuffer: false });
  renderer.toneMapping = NeutralToneMapping; renderer.toneMappingExposure = 1.14;
  renderer.shadowMap.enabled = shadow; renderer.shadowMap.type = PCFShadowMap;
  const scene = new Scene(), cam = new PerspectiveCamera(28, 1, .1, 200);
  scene.environment = new PMREMGenerator(renderer).fromScene(new RoomEnvironment(), .03).texture; scene.environmentIntensity = .7;
  const key = new DirectionalLight('#ffffff', 2.1); key.position.set(5, 11, 7); key.castShadow = shadow;
  key.shadow.mapSize.set(2048, 2048); key.shadow.radius = 9; key.shadow.blurSamples = 16;
  Object.assign(key.shadow.camera, { left: -13, right: 13, top: 9, bottom: -9, near: 1, far: 34 }); key.shadow.bias = -.0004; scene.add(key);
  const rim = new DirectionalLight('#dfe8ff', 1.4); rim.position.set(-8, 4, -7); scene.add(rim);

  const bar = new Group(); scene.add(bar);
  const chrome = new MeshStandardMaterial({ color: '#d3d7dc', metalness: 1, roughness: .2 });
  const knurl = canvas(256, (g, s) => { g.fillStyle = '#888'; g.fillRect(0, 0, s, s); g.strokeStyle = '#222'; g.lineWidth = 5;
    for (let i = -s; i < s * 2; i += 16) { g.beginPath(); g.moveTo(i, 0); g.lineTo(i + s, s); g.moveTo(i + s, 0); g.lineTo(i, s); g.stroke(); } });
  knurl.wrapS = knurl.wrapT = RepeatWrapping; knurl.repeat.set(2, 26);
  const grip = new MeshStandardMaterial({ color: '#b4bac1', metalness: 1, roughness: .42, bumpMap: knurl, bumpScale: 1.4 });
  const cyl = (r, l, x, m) => { const c = new Mesh(new CylinderGeometry(r, r, l, 48), m); c.rotation.z = Math.PI / 2; c.position.x = x; c.castShadow = true; bar.add(c); return c; };
  cyl(.14, 13.2, 0, grip);
  for (const s of [1, -1]) { cyl(.25, 1.6, s * 7.3, chrome); cyl(.4, .22, s * 6.5, chrome); }
  const plates = [];
  for (const side of [1, -1]) {
    let x = 6.62;
    for (const spec of PLATES) {
      const p = plate(spec.kg, spec.width, spec.color, spec.ink, spec.logo);
      if (side < 0) p.rotation.z = Math.PI / 2;
      x += spec.width / 2; p.userData.rest = side * x; x += spec.width / 2 + .02;
      p.userData.side = side; p.userData.index = PLATES.indexOf(spec); p.position.x = p.userData.rest; bar.add(p); plates.push(p);
    }
  }
  const floor = new Mesh(new PlaneGeometry(80, 80), new ShadowMaterial({ opacity: .15, color: '#1a1d2c' }));
  floor.rotation.x = -Math.PI / 2; floor.position.y = -R; floor.receiveShadow = true; scene.add(floor);
  const api = {
    renderer, scene, cam, bar, plates, floor, key,
    size(w, h, ratio = Math.min(devicePixelRatio, dpr)) { renderer.setPixelRatio(ratio); renderer.setSize(w, h, false); cam.aspect = w / h; cam.updateProjectionMatrix(); },
    /** load[i] 0..1: how far plate i has slid home. */
    load(list) { for (const p of plates) { const v = list[p.userData.index] ?? 1; p.position.x = p.userData.rest + p.userData.side * (1 - v) * 9; p.visible = v > .002; } },
    look(pos, at, fov) { cam.position.set(...pos); if (fov && fov !== cam.fov) { cam.fov = fov; cam.updateProjectionMatrix(); } cam.lookAt(new Vector3(...at)); },
    /** Screen-space centre and radius of the logo plate, in CSS pixels. */
    disc(w, h) { bar.updateMatrixWorld(); const p = plates[3], c = new Vector3(0, p.userData.width / 2, 0).applyMatrix4(p.matrixWorld), e = new Vector3(0, p.userData.width / 2, -R).applyMatrix4(p.matrixWorld);
      const q = v => { v.project(cam); return [(v.x + 1) / 2 * w, (1 - v.y) / 2 * h]; }; const a = q(c), b = q(e); return { x: a[0], y: a[1], r: Math.hypot(a[0] - b[0], a[1] - b[1]) }; },
    render() { renderer.render(scene, cam); },
  };
  return api;
}
if (typeof window !== 'undefined') window.createBarbell = createBarbell;
