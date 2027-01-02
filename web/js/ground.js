// Soft darkening of the road under each vehicle. For every spot of ground it is the exact share of sky hidden by a few boxes standing in for body, floor pan and tyres, so tyres sit on the road even in full shade.
import * as T from 'three';
// boxes: x half width, z from, z to, bottom, top (metres)
const tyres = (x, zs, w, r) => zs.flatMap(z => [-x, x].map(q => [q - w, q + w, z - r * .45, z + r * .45, 0, r * 1.6])), SHAPE = {
  car: [[-.82, .82, -1.93, 1.93, .20, .80], [-.66, .66, -1.35, .75, .8, 1.48], ...tyres(.72, [-1.26, 1.24], .10, .31)], kwid: [[-.74, .74, -1.80, 1.80, .20, .85], [-.62, .62, -1.5, .7, .85, 1.45], ...tyres(.66, [-1.18, 1.2], .085, .29)],
  bus: [[-1.2, 1.2, -4.7, 4.7, .34, 2.9], ...tyres(1.02, [-2.3, 2.75], .16, .48)], auto: [[-.6, .6, -1.28, .35, .24, .95], [-.3, .3, .35, 1.25, .30, .9], [-.58, .58, -1.1, .5, 1.5, 1.7], [-.05, .05, .87, 1.11, 0, .4], ...tyres(.5, [-.85], .055, .22)],
  scooter: [[-.17, .17, -.72, .55, .16, .80], [-.045, .045, -.78, -.48, 0, .42], [-.045, .045, .48, .78, 0, .42]], moto: [[-.16, .16, -.72, .55, .22, .85], [-.045, .045, -.86, -.46, 0, .55], [-.045, .045, .46, .86, 0, .55]],
}; SHAPE.scooterOnly = SHAPE.scooter; SHAPE.autoParked = SHAPE.auto;
const SIZE = { bus: [2.4, 6.2] }, W = 48, L = 96, cache = {};
function bake(k) {
  const [hx, hz] = SIZE[k] || [1.7, 2.9], d = new Uint8Array(W * L * 4), A = 32, S = SHAPE[k];
  for (let j = 0, o = 0; j < L; j++) for (let i = 0; i < W; i++, o += 4) { const x = ((i + .5) / W * 2 - 1) * hx, z = ((j + .5) / L * 2 - 1) * hz; let open = 0; for (let a = 0; a < A; a++) { const t = (a + .5) / A * 6.28318, c = Math.cos(t), s = Math.sin(t); let v = 1; for (const [x0, x1, z0, z1, y0, y1] of S) { const u = [(x0 - x) / c, (x1 - x) / c], w = [(z0 - z) / s, (z1 - z) / s], n = Math.max(0, Math.min(...u), Math.min(...w)), f = Math.min(Math.max(...u), Math.max(...w)); if (f <= n) continue; const hi = y1 * y1 / (y1 * y1 + n * n), lo = y0 * y0 / (y0 * y0 + f * f); v *= 1 - Math.max(0, hi - lo); } open += v; }
    const e = Math.min(1, (1 - Math.abs(x) / hx) * 5, (1 - Math.abs(z) / hz) * 7), B = S[0], inside = Math.min(1, Math.max(0, .5 + Math.min(B[1] - Math.abs(x), B[3] - z, z - B[2]) * 4)); d[o] = 255 * (1 - open / A) * Math.max(0, e); d[o + 1] = 255 * inside; d[o + 3] = 255; }
  const t = new T.DataTexture(d, W, L); t.minFilter = T.LinearMipmapLinearFilter; t.magFilter = T.LinearFilter; t.generateMipmaps = true; t.anisotropy = 8; t.needsUpdate = true; const g = new T.PlaneGeometry(hx * 2, hz * 2).rotateX(-Math.PI / 2); g.attributes.uv.array.forEach((v, i, a) => { if (i % 2) a[i] = 1 - v; }); return { g, t };
}
// x: strength where the sky is the main light, y: strength in the open beside a vehicle, where sunlight must not be dimmed
export const sunny = { value: new T.Vector2(.8, .4) };
const mat = (k) => { const c = cache[k] ||= bake(k); return c.m ||= new T.ShaderMaterial({ uniforms: { m: { value: c.t }, s: sunny, fogDensity: { value: 0 } }, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -14, blending: T.CustomBlending, blendSrc: T.ZeroFactor, blendDst: T.OneMinusSrcAlphaFactor, blendSrcAlpha: T.ZeroFactor, blendDstAlpha: T.OneFactor, // only darkens: leaves the light share in alpha alone
  vertexShader: `varying vec2 v;varying float z;void main(){v=uv;vec4 p=vec4(position,1.);
#ifdef USE_INSTANCING
p=instanceMatrix*p;
#endif
p=modelMatrix*p;p.y+=.014;p=viewMatrix*p;z=-p.z;gl_Position=projectionMatrix*p;}`, fragmentShader: 'uniform sampler2D m;uniform vec2 s;varying vec2 v;varying float z;void main(){vec2 t=texture2D(m,v).rg;gl_FragColor=vec4(0.,0.,0.,t.r*mix(s.y,s.x,t.g)*smoothstep(140.,70.,z));}' }); };
export const groundFor = (parent, k, max) => { const c = (mat(k), cache[k]), m = new T.InstancedMesh(c.g, c.m, max); m.frustumCulled = false; m.count = 0; m.renderOrder = -2; m.name = 'Ground_' + k; parent.add(m); return m; };
// one car whose wheels know the height of the road under them
export class CarGround {
  constructor(parent) { mat('car'); this.m = new T.Mesh(cache.car.g, cache.car.m); this.m.matrixAutoUpdate = false; this.m.renderOrder = -2; this.m.name = 'Ground_car'; parent.add(this.m); }
  sync(g, surface) { const [a, b, c, d] = P4.map(([x, z, o]) => { V.set(x, 0, z).applyQuaternion(g.quaternion).add(g.position); o.px = V.x; o.pz = V.z; o.h = surface(V.x, V.z).h; return o; }), f = F.set((a.px + b.px - c.px - d.px) / 2, (a.h + b.h - c.h - d.h) / 2, (a.pz + b.pz - c.pz - d.pz) / 2).normalize(), s = X.set((a.px + c.px - b.px - d.px) / 2, (a.h + c.h - b.h - d.h) / 2, (a.pz + c.pz - b.pz - d.pz) / 2).normalize(); U.crossVectors(f, s).normalize(); X.crossVectors(U, f); this.m.visible = Number.isFinite(f.x); this.m.matrix.makeBasis(X, U, f).setPosition((a.px + b.px + c.px + d.px) / 4, (a.h + b.h + c.h + d.h) / 4, (a.pz + b.pz + c.pz + d.pz) / 4); this.m.matrixWorldNeedsUpdate = true; }
}
const P4 = [[.72, 1.24, {}], [-.72, 1.24, {}], [.72, -1.26, {}], [-.72, -1.26, {}]], V = new T.Vector3, F = new T.Vector3, X = new T.Vector3, U = new T.Vector3;
