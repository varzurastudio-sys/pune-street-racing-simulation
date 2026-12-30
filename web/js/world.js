// Map queries on the baked Overture/OSM data: surface height/grip, collision, graph. World z = -north.
const H = 20, key = (x, z) => (Math.floor(x / H) + 2000) * 4096 + Math.floor(z / H) + 2000;
export function segDist(px, pz, a, b, o) {
  const dx = b[0] - a[0], dz = b[1] - a[1], l = dx * dx + dz * dz; let t = l ? ((px - a[0]) * dx + (pz - a[1]) * dz) / l : 0; t = t < 0 ? 0 : t > 1 ? 1 : t;
  o.x = a[0] + dx * t; o.z = a[1] + dz * t; o.t = t; return Math.hypot(px - o.x, pz - o.z);
}
export class Hash {
  constructor() { this.m = new Map(); }
  add(x0, z0, x1, z1, v) { for (let x = Math.floor(x0 / H); x <= Math.floor(x1 / H); x++) for (let z = Math.floor(z0 / H); z <= Math.floor(z1 / H); z++) { const k = (x + 2000) * 4096 + z + 2000; let a = this.m.get(k); a || this.m.set(k, a = []); a.push(v); } }
  at(x, z) { return this.m.get(key(x, z)) || []; }
}
const flip = p => p.map(q => [q[0], -q[1]]);
export class World {
  constructor(M) {
    this.M = M; this.roads = new Hash(); this.solid = new Hash(); this.bumps = new Hash(); this.race = false; this.o = { x: 0, z: 0, t: 0 }; this.s = { h: 0, mu: 1, roll: 0, type: 0, rough: 0 };
    this.nodes = flip(M.nodes);
    this.edges = M.edges.map((e, i) => {
      const p = flip(e.p), s = [0]; for (let k = 1; k < p.length; k++) s.push(s[k - 1] + Math.hypot(p[k][0] - p[k - 1][0], p[k][1] - p[k - 1][1]));
      for (let k = 1; k < p.length; k++) { const r = e.w + Math.max(e.f, .5) + 1, a = p[k - 1], b = p[k]; this.roads.add(Math.min(a[0], b[0]) - r, Math.min(a[1], b[1]) - r, Math.max(a[0], b[0]) + r, Math.max(a[1], b[1]) + r, { a, b, w: e.w, f: e.f, e: i }); }
      return { i, a: e.a, b: e.b, p, s, L: s[s.length - 1], w: e.w, f: e.f, c: e.c, o: e.o, n: e.n };
    });
    this.inc = this.nodes.map(() => []); for (const e of this.edges) { this.inc[e.a].push(e); this.inc[e.b].push(e); }
    this.circuit = flip(M.circuit); this.circuitEdges = new Set(M.circuitEdges);
    const wall = (p, closed, tag, t = 0) => { for (let k = 0; k < p.length - (closed ? 0 : 1); k++) { const a = p[k], b = p[(k + 1) % p.length]; this.solid.add(Math.min(a[0], b[0]) - 1.5, Math.min(a[1], b[1]) - 1.5, Math.max(a[0], b[0]) + 1.5, Math.max(a[1], b[1]) + 1.5, { a, b, r: t, tag }); } };
    for (const b of M.buildings) wall(flip(b.p), 1, 0); { const p = M.biz.p.map(q => [...q]), dx = Math.sin(M.biz.a) * 3.4, dy = -Math.cos(M.biz.a) * 3.4; for (const k of [0, 3]) { p[k][0] += dx; p[k][1] += dy; } wall(flip(p), 1, 0); }   // footprint plus the entrance steps
    // median hedge on Airport New Road beside Symbiosis Law School, and in front of Rohan Mithila
    const hedge = (y0, y1, x0, x1) => { const H = [], wy = this.edges.filter(e => e.n === 'Airport New Road' && e.o && e.p.some(p => p[0] > x0 && p[0] < x1 && -p[1] > y0 - 30 && -p[1] < y1 + 40)); for (let y = y0; y < y1; y += 4) { const xs = wy.map(e => { for (let i = 1; i < e.p.length; i++) { const a = e.p[i - 1], b = e.p[i], u = (-y - a[1]) / (b[1] - a[1]); if (u >= 0 && u <= 1) return a[0] + (b[0] - a[0]) * u; } }).filter(v => v !== undefined); if (xs.length > 1) H.push([(Math.min(...xs) + Math.max(...xs)) / 2, -y]); } wall(H, 0, 0, .3); return H; }; this.hedges = [hedge(30, 205, -232, -190), hedge(-352, -262, -300, -230)];
    for (const w of M.walls) wall(flip(w), 0, 0, .12);
    this.barriers = M.barriers.map(flip); for (const w of this.barriers) wall(w, 0, 'race', .25);
    const B = M.meta.bounds; wall([[B[0], -B[1]], [B[2], -B[1]], [B[2], -B[3]], [B[0], -B[3]]], 1, 0, .3);
    for (const [x, y, a, w] of M.ends) { const s = Math.sin(a), c = Math.cos(a); wall([[x - s * w, -(y + c * w)], [x + s * w, -(y - c * w)]], 0, 0, .3); }
    const post = (x, y, r) => { const a = [x, -y]; this.solid.add(x - 1, -y - 1, x + 1, -y + 1, { a, b: a, r, tag: 'post' }); };
    for (const t of M.trees) post(t[0], t[1], .16 * t[2] + .05); for (const t of M.lamps) post(t[0], t[1], .1); for (const t of M.poles) post(t[0], t[1], .14);
    for (const [x, y, a, k] of M.parked) { const l = { c: 1.5, a: .9, s: .45 }[k], r = { c: .85, a: .62, s: .3 }[k], c = Math.cos(a) * l, s = Math.sin(a) * l; wall([[x - c, -(y - s)], [x + c, -(y + s)]], 0, 'free', r); }
    this.humps = M.humps.map(([x, y, a, w]) => ({ x, z: -y, c: Math.cos(a), s: -Math.sin(a), w })); for (const h of this.humps) this.bumps.add(h.x - 7, h.z - 7, h.x + 7, h.z + 7, h);
    this.potholes = M.potholes.map(([x, y, r]) => ({ x, z: -y, r, hole: 1 })); for (const h of this.potholes) this.bumps.add(h.x - 1, h.z - 1, h.x + 1, h.z + 1, h);
    this.paved = [...M.plot?.shoulder || [], ...M.west?.paved || []].map(flip);   // extra tarmac beside the roads (drawn in plot.js and westave.js)
    this.surface = this.surface.bind(this);
  }
  surface(x, z) {     // returns a shared object: copy what you keep
    let r = 1e9, f = 1e9, e = -1; const o = this.o;
    for (const g of this.roads.at(x, z)) { const d = segDist(x, z, g.a, g.b, o); if (d - g.w < r) { r = d - g.w; e = g.e; } if (g.f && d - g.w - g.f < f) f = d - g.w - g.f; }
    const s = this.s; s.edge = r; s.e = e; s.rough = 0;
    if (r <= 0) { s.h = 0; s.mu = r > -.7 ? .9 : 1; s.roll = 0; s.type = 0; }        // dusty shoulder
    else if (f <= 0) { s.h = .15 * Math.min(1, r / .22); s.mu = .92; s.roll = .004; s.type = 1; s.rough = .3; }
    else if (r < 6 && this.onPaved(x, z)) { s.h = 0; s.mu = .9; s.roll = 0; s.type = 0; }
    else { s.h = -.03 * Math.min(1, r / .3) + (Math.sin(x * 1.9) * Math.cos(z * 1.7)) * .012 * Math.min(1, r); s.mu = .66; s.roll = .05; s.type = 2; s.rough = 1; }
    if (r < 0) for (const b of this.bumps.at(x, z)) {
      const dx = x - b.x, dz = z - b.z;
      if (b.hole) { const d = Math.hypot(dx, dz) / b.r; if (d < 1) { s.h -= .045 * (1 - d * d); s.rough = .8; } }
      else { const l = dx * b.c + dz * b.s, t = -dx * b.s + dz * b.c; if (Math.abs(l) < 1 && Math.abs(t) < b.w) { s.h += .075 * Math.cos(l * Math.PI / 2) ** 2; s.rough = .5; } }
    }
    return s;
  }
  onPaved(x, z) { return this.paved.some(p => { let c = false; for (let i = 0, j = 3; i < 4; j = i++) { const a = p[i], b = p[j]; if ((a[1] > z) !== (b[1] > z) && x < (b[0] - a[0]) * (z - a[1]) / (b[1] - a[1]) + a[0]) c = !c; } return c; }); }
  onRoadName(x, z) { let best = 1e9, n = ''; for (const g of this.roads.at(x, z)) { const d = segDist(x, z, g.a, g.b, this.o); if (d < best) { best = d; n = this.edges[g.e].n; } } return n; }
  // car as 3 circles against walls; returns strongest closing speed
  collide(car, mass = 1) {
    let hard = 0; const R = car.R, o = this.o;
    for (const k of [1.12, 0, -1.12]) {
      const l = k - car.s.cgZ, cx = car.p[0] + R[2] * l, cz = car.p[2] + R[8] * l, rad = .87;
      for (const g of this.solid.at(cx, cz)) {
        if (g.tag === 'race' && !this.race || g.tag === 'free' && this.race) continue;
        const d = segDist(cx, cz, g.a, g.b, o), pen = rad + g.r - d; if (pen <= 0) continue;
        const nx = d > 1e-5 ? (cx - o.x) / d : 1, nz = d > 1e-5 ? (cz - o.z) / d : 0; hard = Math.max(hard, resolve(car, cx - nx * rad, cz - nz * rad, nx, nz, pen, .18, .35));
      }
    }
    return hard;
  }
}
export function resolve(car, px, pz, nx, nz, pen, rest, fric, vx = 0, vz = 0, share = 1) {
  const m = car.s.mass, Iy = car.s.I[1], rx = px - car.p[0], rz = pz - car.p[2];
  car.p[0] += nx * pen * share; car.p[2] += nz * pen * share;
  const ax = car.v[0] + car.w[1] * rz - vx, az = car.v[2] - car.w[1] * rx - vz, vn = ax * nx + az * nz; if (vn >= 0) return 0;
  const c = rz * nx - rx * nz, j = -(1 + (vn < -2 ? rest : 0)) * vn / (1 / m + c * c / Iy) * share;
  const tx = -nz, tz = nx, vt = ax * tx + az * tz, ct = rz * tx - rx * tz, jt = Math.max(-fric * j, Math.min(fric * j, -vt / (1 / m + ct * ct / Iy)));
  car.v[0] += (nx * j + tx * jt) / m; car.v[2] += (nz * j + tz * jt) / m; car.w[1] += (c * j + ct * jt) / Iy; car.jn = j; car.hit = Math.max(car.hit, Math.min(1, -vn / 8)); return -vn;
}
const CIRC = [1.12, 0, -1.12];
export function carVsCar(a, b) {
  if (Math.hypot(a.p[0] - b.p[0], a.p[2] - b.p[2]) > 4.6) return 0; let hard = 0;
  for (const i of CIRC) for (const k of CIRC) {
    const ax = a.p[0] + a.R[2] * (i - .25), az = a.p[2] + a.R[8] * (i - .25), bx = b.p[0] + b.R[2] * (k - .25), bz = b.p[2] + b.R[8] * (k - .25);
    const dx = ax - bx, dz = az - bz, d = Math.hypot(dx, dz), pen = 1.72 - d; if (pen <= 0 || d < 1e-4) continue;
    const nx = dx / d, nz = dz / d, mx = (ax + bx) / 2, mz = (az + bz) / 2, va = [a.v[0], a.v[2]], vb = [b.v[0], b.v[2]];
    hard = Math.max(hard, resolve(a, mx, mz, nx, nz, pen, .15, .25, vb[0], vb[1], .5)); resolve(b, mx, mz, -nx, -nz, pen, .15, .25, va[0], va[1], .5);
  }
  return hard;
}
