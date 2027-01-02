// Traffic vehicles: textured GLBs with three levels of detail each (tools/build_*.py). The people on the footpaths are in people.js.
import * as T from 'three'; import { GLTFLoader } from '../lib/addons/loaders/GLTFLoader.js'; import { mergeGeometries, deinterleaveGeometry } from '../lib/addons/utils/BufferGeometryUtils.js'; import { finish } from './noise.js'; import { groundFor } from './ground.js';
const cache = {};
// One material per file: base colour (alpha marks body paint, which takes the per-instance colour), normal map, and a packed map with clear coat, roughness and metalness.
const mats = {}, NODE = { kwid: ['kwid', 'Kwid'], bus: ['bus', 'Bus'], auto: ['light', 'Auto'], autoParked: ['light', 'AutoParked'], scooter: ['light', 'Scooter'], scooterOnly: ['light', 'ScooterOnly'], moto: ['light', 'Moto'] };
export async function loadVehicles(q = 'high') {
  if (q === 'low') LOD_AT.splice(0, 2, 0, 20); else if (q === 'medium') LOD_AT.splice(0, 2, 9, 30);
  await Promise.all(['kwid', 'bus', 'light'].map(async f => {
    const s = (await new GLTFLoader().loadAsync(`assets/${f}.glb`)).scene; for (const k in NODE) if (NODE[k][0] === f) for (const l of [0, 1, 2, 3]) cache[k + (l || '')] = s.getObjectByName(NODE[k][1] + (l ? '_LOD' + l : ''))?.geometry;
    const g = s.getObjectByName({ kwid: 'Kwid', bus: 'Bus', light: 'Auto' }[f]).material, o = { name: 'M_' + f[0].toUpperCase() + f.slice(1), map: g.map, roughnessMap: g.roughnessMap, metalnessMap: g.metalnessMap, metalness: 1, roughness: 1, side: T.DoubleSide }; if (g.normalMap) { o.normalMap = g.normalMap; o.normalScale = g.normalScale; g.map.anisotropy = 8; }
    const m = mats[f] = q === 'low' ? new T.MeshStandardMaterial(o) : new T.MeshPhysicalMaterial({ ...o, clearcoat: 1, clearcoatMap: g.roughnessMap, clearcoatRoughness: .04 });
    if (f !== 'bus') m.onBeforeCompile = s => { s.fragmentShader = s.fragmentShader.replace('#include <color_fragment>', `float pm = clamp((diffuseColor.a - .4) / .55, 0., 1.);
#if defined(USE_COLOR) || defined(USE_INSTANCING_COLOR)
diffuseColor.rgb *= mix(vec3(1.), vColor.rgb, pm);
#endif
diffuseColor.a = 1.;`); }; finish(m, { dirt: f === 'bus' ? .8 : 1, flake: f === 'bus' ? .25 : f === 'light' ? .4 : .55, parts: f === 'light' });
  }));
}
export const matFor = k => mats[NODE[k][0]];
export const vehicleGeo = (k, lod = 0) => cache[k + (lod || '')];
// A detailed shape that casts the shadow of a light one: both live in one buffer and the draw range is switched for the shadow pass
const joined = new Map; export function shadowed(mesh, light) {
  const g = mesh.geometry; let j = joined.get(g); if (!j) { const a = [g, light].map(x => { x = x.clone(); deinterleaveGeometry(x); return x; }); j = mergeGeometries(a); if (!j) return mesh; j.setDrawRange(0, g.index.count); j.userData = { n: g.index.count, m: light.index.count }; joined.set(g, j); }
  mesh.geometry = j; mesh.onBeforeShadow = (r, o, c, sc, k) => { if (k.userData.m) k.setDrawRange(k.userData.n, k.userData.m); }; mesh.onAfterShadow = (r, o, c, sc, k) => { if (k.userData.m) k.setDrawRange(0, k.userData.n); }; return mesh;
}
// Instanced vehicles of one kind, each drawn in the level of detail its distance asks for
export const LOD_AT = [14, 42];
export class Fleet {
  constructor(parent, k, max) { this.max = max; this.r = k === 'scooterOnly' ? .5 : k === 'bus' ? 1.5 : 1; this.m = [0, 1, 2, 3].filter(l => l < 3 || cache[k + 3]).map(l => { const m = new T.InstancedMesh(vehicleGeo(k, l), matFor(k), max); m.castShadow = l < 3; m.receiveShadow = true; m.frustumCulled = false; m.setColorAt(0, new T.Color(1, 1, 1)); m.count = 0; m.visible = false; m.name = k + '_LOD' + l; if (l < 2) shadowed(m, vehicleGeo(k, 2)); parent.add(m); return m; }); this.gr = groundFor(parent, k, max); }
  begin() { for (const m of this.m) m.count = 0; this.gr.count = 0; }
  put(M, c, d) { d /= this.r; const m = this.m[d < LOD_AT[0] ? 0 : d < LOD_AT[1] ? 1 : d < 130 || !this.m[3] ? 2 : 3]; if (m.count >= this.max) return; m.setMatrixAt(m.count, M); m.setColorAt(m.count++, c); if (d * this.r < 150) this.gr.setMatrixAt(this.gr.count++, M); }
  end() { if ((this.gr.visible = this.gr.count > 0)) this.gr.instanceMatrix.needsUpdate = true; for (const m of this.m) if ((m.visible = m.count > 0)) m.instanceMatrix.needsUpdate = m.instanceColor.needsUpdate = true; }
}
export const DIM = { kwid: [1.87, .79], auto: [1.32, .66], scooter: [.8, .35], moto: [.9, .35], bus: [4.75, 1.25] };
export function lampGeo(k) { const [l, w] = DIM[k], o = w * .68, g = []; const y = { kwid: .84, bus: .85, scooter: .93, moto: .9, auto: .83 }[k] || .7; const add = (x, z, s, c, f) => { const q = new T.PlaneGeometry(s, s); if (!f) q.rotateY(Math.PI); q.translate(x, y, z); g.push([q, c]); }; const xs = w < .5 ? [0] : [-o, o]; for (const x of xs) { add(x, l + .06, .95, [1, .93, .78], 1); add(x, -l - .06, .6, [1, .05, .03], 0); }
  const p = [], u = [], c = []; for (const [q, k] of g) { const n = q.toNonIndexed(); p.push(...n.attributes.position.array); u.push(...n.attributes.uv.array); for (let i = 0; i < 6; i++) c.push(...k); } const r = new T.BufferGeometry(); r.setAttribute('position', new T.Float32BufferAttribute(p, 3)); r.setAttribute('uv', new T.Float32BufferAttribute(u, 2)); r.setAttribute('color', new T.Float32BufferAttribute(c, 3)); return r; }
