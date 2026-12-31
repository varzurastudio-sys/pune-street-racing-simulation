// Original low-poly traffic: auto-rickshaw (auto.js), scooter, motorcycle, pedestrians. The car and the bus are textured GLBs.
import * as T from 'three'; import { buildAuto } from './auto.js'; import { GLTFLoader } from '../lib/addons/loaders/GLTFLoader.js'; import { mergeVertices } from '../lib/addons/utils/BufferGeometryUtils.js'; import { dust } from './noise.js';
const cache = {};
class G {
  constructor() { this.p = []; this.c = []; }
  tri(a, b, c, k) { this.p.push(...a, ...b, ...c); for (let i = 0; i < 3; i++) this.c.push(...k); }
  quad(a, b, c, d, k) { this.tri(a, b, c, k); this.tri(a, c, d, k); }
  box(x, y, z, hx, hy, hz, k, tx = 1, tz = 1) { const P = (i, j, l) => { const s = j > 0 ? tx : 1, t = j > 0 ? tz : 1; return [x + i * hx * s, y + j * hy, z + l * hz * t]; }; for (const [a, b, c, d] of [[[1, -1, 1], [1, -1, -1], [1, 1, -1], [1, 1, 1]], [[-1, -1, -1], [-1, -1, 1], [-1, 1, 1], [-1, 1, -1]], [[-1, -1, 1], [1, -1, 1], [1, 1, 1], [-1, 1, 1]], [[1, -1, -1], [-1, -1, -1], [-1, 1, -1], [1, 1, -1]], [[-1, 1, 1], [1, 1, 1], [1, 1, -1], [-1, 1, -1]], [[-1, -1, -1], [1, -1, -1], [1, -1, 1], [-1, -1, 1]]]) this.quad(P(...a), P(...b), P(...c), P(...d), k); return this; }
  add(g, k, x = 0, y = 0, z = 0) { const q = g.index ? g.toNonIndexed() : g, a = q.attributes.position; for (let i = 0; i < a.count; i++) { this.p.push(a.getX(i) + x, a.getY(i) + y, a.getZ(i) + z); this.c.push(...k); } return this; }
  wheel(x, y, z, r, w) { const c = new T.CylinderGeometry(r, r, w, 16).rotateZ(Math.PI / 2); this.add(c, [.02, .02, .022], x, y, z); this.add(new T.CylinderGeometry(r * .62, r * .62, w * 1.04, 10).rotateZ(Math.PI / 2), [.42, .43, .45], x, y, z); return this; }
  // stations: [z, bottom, belt, roof, halfwidth, roof halfwidth]
  loft(S, body, glass, side = glass) { const ring = ([z, b, t, r, w, q]) => [[w * .86, b], [w, b + .16], [w * 1.01, (b + t) / 2], [w * .97, t - .04], [w * .95, t], [q, Math.max(t, r - .06)], [q * .82, Math.max(t, r)], [0, Math.max(t, r) + .02]].map(p => [p[0], p[1], z]); const R = S.map(ring);
    for (let i = 1; i < R.length; i++) for (let j = 1; j < 8; j++) for (const s of [1, -1]) { const m = p => [p[0] * s, p[1], p[2]], A = m(R[i - 1][j - 1]), B = m(R[i][j - 1]), C = m(R[i][j]), D = m(R[i - 1][j]), up = S[i][3] - S[i][2] > .25 && S[i - 1][3] - S[i - 1][2] > .25, sl = Math.abs(S[i][3] - S[i - 1][3]) / Math.abs(S[i][0] - S[i - 1][0]); const k = j === 5 && (up || sl > .28) ? side : j > 5 && sl > .28 && Math.max(S[i][3], S[i - 1][3]) > S[i][2] + .2 ? glass : body; s > 0 ? this.quad(A, D, C, B, k) : this.quad(A, B, C, D, k); }
    for (const [i, s] of [[0, 1], [R.length - 1, -1]]) for (let j = 1; j < 8; j++) { const a = R[i][j - 1], b = R[i][j], q = [[-a[0], a[1], a[2]], [a[0], a[1], a[2]], [b[0], b[1], b[2]], [-b[0], b[1], b[2]]]; this.quad(...(s > 0 ? q : q.reverse()), body); } return this; }
  done() { let g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(this.p, 3)); g.computeVertexNormals(); const n = g.attributes.normal, d = new Map(), P = this.p; // smooth only across shallow creases
    const key = i => P[i * 3].toFixed(3) + ',' + P[i * 3 + 1].toFixed(3) + ',' + P[i * 3 + 2].toFixed(3); for (let i = 0; i < n.count; i++) { const k = key(i); (d.get(k) || d.set(k, []).get(k)).push(i); } const o = new Float32Array(n.count * 3); for (let i = 0; i < n.count; i++) { let x = 0, y = 0, z = 0; for (const j of d.get(key(i))) if (n.getX(i) * n.getX(j) + n.getY(i) * n.getY(j) + n.getZ(i) * n.getZ(j) > .72) { x += n.getX(j); y += n.getY(j); z += n.getZ(j); } const l = Math.hypot(x, y, z) || 1; o.set([x / l, y / l, z / l], i * 3); }
    g.setAttribute('normal', new T.BufferAttribute(o, 3)); g.setAttribute('color', new T.Float32BufferAttribute(this.c, 3)); return mergeVertices(g, 1e-4); }
}
const W = [1, 1, 1], GL = [.018, .024, .028], BK = [.02, .02, .022], HL = [.95, .95, .95], TL = [.5, .015, .01], CR = [.5, .5, .52];
const rider = (g, y, z, sh, hel, pill) => { g.box(0, y + .32, z - .02, .19, .30, .12, sh, .95, .9).box(-.24, y + .36, z + .16, .05, .05, .22, sh).box(.24, y + .36, z + .16, .05, .05, .22, sh); for (const s of [1, -1]) g.box(s * .13, y + .02, z + .18, .08, .08, .24, [.06, .07, .12]).box(s * .15, y - .22, z + .38, .06, .22, .07, [.06, .07, .12]); g.add(new T.SphereGeometry(.15, 10, 8), hel, 0, y + .8, z + .02); if (pill) { g.box(0, y + .36, z - .36, .18, .28, .11, pill, .95).add(new T.SphereGeometry(.12, 10, 8), [.22, .13, .09], 0, y + .80, z - .36); } };
const scoot = (g, col) => { g.wheel(0, .23, .58, .23, .09).wheel(0, .23, -.55, .23, .1).box(0, .62, .5, .17, .36, .05, col, .7).box(0, .95, .47, .11, .1, .09, col).box(0, 1.03, .42, .34, .02, .02, BK).box(0, .3, .1, .15, .04, .34, BK).box(0, .55, -.38, .15, .2, .36, col, .85, .95).box(0, .79, -.3, .13, .05, .38, BK).box(0, .93, .57, .07, .05, .02, HL).box(0, .62, -.76, .1, .05, .03, TL); };
const make = {
  auto: () => { const g = new G(); buildAuto(g, true); return g.done(); },
  autoParked: () => { const g = new G(); buildAuto(g, false); return g.done(); },
  scooterOnly: () => { const g = new G(); scoot(g, W); return g.done(); },
  scooter: () => { const g = new G(); scoot(g, W); rider(g, .84, -.2, [.25, .34, .5], BK, [.55, .18, .3]); return g.done(); },
  moto: () => { const g = new G(); g.wheel(0, .3, .66, .3, .09).wheel(0, .3, -.62, .3, .11).box(0, .48, 0, .14, .18, .3, [.12, .12, .13]).box(0, .8, .16, .14, .12, .26, W, .8, .9).box(0, .82, -.34, .13, .05, .4, BK).box(0, .7, .62, .05, .36, .05, CR).box(0, .98, .56, .33, .02, .02, BK).box(0, .9, .68, .1, .09, .05, HL).box(0, .78, -.76, .08, .04, .04, TL).box(.15, .4, -.4, .05, .05, .34, CR); rider(g, .86, -.14, [.62, .6, .55], [.35, .03, .03]); return g.done(); },
  body: () => { const g = new G(); g.box(0, 1.15, 0, .15, .31, .1, W, 1.2).box(.215, 1.13, .02, .042, .3, .05, W).box(-.215, 1.13, -.02, .042, .3, .05, W).box(.215, .8, .03, .035, .05, .04, [.32, .19, .12]).box(-.215, .8, -.03, .035, .05, .04, [.32, .19, .12]).add(new T.SphereGeometry(.115, 10, 8), [.32, .19, .12], 0, 1.64, .01).add(new T.SphereGeometry(.122, 10, 6, 0, 6.3, 0, 1.5), [.015, .012, .01], 0, 1.665, -.012); return g.done(); },
  leg: () => { const g = new G(); g.box(0, -.4, 0, .075, .42, .085, [.09, .1, .15]).box(0, -.8, .05, .07, .04, .13, BK); return g.done(); },
};
// Traffic car: textured GLB built from the owner's sheet. Texture alpha marks body paint, which takes the per-instance colour.
export let kwidMat; export async function loadKwid() {
  const o = (await new GLTFLoader().loadAsync('assets/kwid.glb')).scene.getObjectByName('Kwid'); cache.kwid = o.geometry; o.material.map.anisotropy = 4;
  kwidMat = new T.MeshStandardMaterial({ name: 'M_Kwid', map: o.material.map, normalMap: o.material.normalMap, normalScale: o.material.normalScale, roughness: .3, metalness: .1, side: T.DoubleSide, alphaTest: .2 });
  kwidMat.onBeforeCompile = s => { s.fragmentShader = s.fragmentShader.replace('#include <color_fragment>', `float pm = clamp((diffuseColor.a - .4) / .55, 0., 1.);
#if defined(USE_COLOR) || defined(USE_INSTANCING_COLOR)
diffuseColor.rgb *= mix(vec3(1.), vColor.rgb, pm);
#endif`).replace('#include <alphatest_fragment>', '#include <alphatest_fragment>\ndiffuseColor.a = 1.;'); }; dust(kwidMat, .8);
}
// City bus: textured GLB built from the owner's sheet (tools/build_bus.py)
export let busMat; export async function loadBus() {
  const o = (await new GLTFLoader().loadAsync('assets/bus.glb')).scene.getObjectByName('Bus'); cache.bus = o.geometry; o.material.map.anisotropy = 8;
  busMat = new T.MeshStandardMaterial({ name: 'M_Bus', map: o.material.map, normalMap: o.material.normalMap, normalScale: o.material.normalScale, roughness: .32, metalness: .1, side: T.DoubleSide, alphaTest: .3 }); dust(busMat, .8);
}
export const matFor = (k, plain) => k === 'kwid' ? kwidMat : k === 'bus' ? busMat : plain;
export const vehicleGeo = k => cache[k] ||= make[k]();
export const DIM = { kwid: [1.87, .79], auto: [1.32, .66], scooter: [.8, .35], moto: [.9, .35], bus: [4.75, 1.25] };
export function lampGeo(k) { const [l, w] = DIM[k], o = w * .68, g = []; const y = { kwid: .84, bus: .85, scooter: .93, moto: .9, auto: .83 }[k] || .7; const add = (x, z, s, c, f) => { const q = new T.PlaneGeometry(s, s); if (!f) q.rotateY(Math.PI); q.translate(x, y, z); g.push([q, c]); }; const xs = w < .5 ? [0] : [-o, o]; for (const x of xs) { add(x, l + .06, .95, [1, .93, .78], 1); add(x, -l - .06, .6, [1, .05, .03], 0); }
  const p = [], u = [], c = []; for (const [q, k] of g) { const n = q.toNonIndexed(); p.push(...n.attributes.position.array); u.push(...n.attributes.uv.array); for (let i = 0; i < 6; i++) c.push(...k); } const r = new T.BufferGeometry(); r.setAttribute('position', new T.Float32BufferAttribute(p, 3)); r.setAttribute('uv', new T.Float32BufferAttribute(u, 2)); r.setAttribute('color', new T.Float32BufferAttribute(c, 3)); return r; }
