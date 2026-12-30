// Racing line, speed profile, progress tracking and the opponent driver (drives the same Car physics as the player).
export class Line {
  constructor(world, G = 7.2) {
    const C = world.circuit, n = C.length, half = C.map(([x, z]) => { const s = world.surface(x, z); return Math.max(1.6, -s.edge); }); this.half = half; this.C = C; this.n = n;
    let P = C.map(p => [...p]);       // elastic band kept inside the kerbs
    for (let it = 0; it < 900; it++) for (let i = 0; i < n; i++) {
      const a = P[(i + n - 1) % n], b = P[(i + 1) % n], c = C[i], m = Math.max(.3, half[i] - 1.75); let x = P[i][0] + ((a[0] + b[0]) / 2 - P[i][0]) * .8, z = P[i][1] + ((a[1] + b[1]) / 2 - P[i][1]) * .8;
      const d = Math.hypot(x - c[0], z - c[1]); if (d > m) { x = c[0] + (x - c[0]) * m / d; z = c[1] + (z - c[1]) * m / d; } P[i] = [x, z];
    }
    this.P = P; this.S = [0]; for (let i = 1; i <= n; i++) this.S.push(this.S[i - 1] + Math.hypot(P[i % n][0] - P[i - 1][0], P[i % n][1] - P[i - 1][1])); this.len = this.S[n];
    const V = P.map((p, i) => { const a = P[(i + n - 3) % n], b = P[(i + 3) % n], h1 = Math.atan2(p[0] - a[0], p[1] - a[1]), h2 = Math.atan2(b[0] - p[0], b[1] - p[1]); let d = Math.abs(h2 - h1); if (d > Math.PI) d = 2 * Math.PI - d; const k = d / (Math.hypot(b[0] - a[0], b[1] - a[1]) / 2 + .1); return Math.min(46, Math.sqrt(G / Math.max(k, 1e-4))); });
    for (const h of world.humps) { let b = 0, bd = 1e9; P.forEach((p, i) => { const d = Math.hypot(p[0] - h.x, p[1] - h.z); if (d < bd) { bd = d; b = i; } }); if (bd < 5) for (const k of [-1, 0, 1]) V[(b + k + n) % n] = Math.min(V[(b + k + n) % n], 11.5); }
    for (let r = 0; r < 2; r++) for (let i = n - 1; i >= 0; i--) V[i] = Math.min(V[i], Math.sqrt(V[(i + 1) % n] ** 2 + 2 * 6.2 * (this.S[i + 1] - this.S[i])));
    this.V = V;
  }
  nearest(x, z, hint) {
    let b = 0, d = 1e9; const n = this.n; const a = hint == null ? 0 : hint - 12, e = hint == null ? n : hint + 25;
    for (let k = a; k < e; k++) { const i = (k + n) % n, q = Math.hypot(this.P[i][0] - x, this.P[i][1] - z); if (q < d) { d = q; b = i; } } this.d = d; return b;
  }
  dir(i) { const n = this.n, a = this.P[(i + n - 1) % n], b = this.P[(i + 1) % n]; return Math.atan2(b[0] - a[0], b[1] - a[1]); }
}
export class Progress { constructor(line) { this.l = line; this.i = null; this.lap = 0; this.total = 0; }
  reset(car) { this.i = this.l.nearest(car.p[0], car.p[2]); this.total = this.i > this.l.n / 2 ? this.i - this.l.n : this.i; }
  update(car) { const n = this.l.n; let i = this.l.nearest(car.p[0], car.p[2], this.i); if (this.l.d > 30) { const j = this.l.nearest(car.p[0], car.p[2]); if (Math.abs(j - this.i) < 40) i = j; } let d = i - this.i; if (d > n / 2) d -= n; if (d < -n / 2) d += n; this.i = i; this.total += d; this.lap = Math.floor(this.total / n); return this.total; } }
export class Driver {
  constructor(car, line, skill = 1, off = 0) { this.c = car; this.l = line; this.k = skill; this.off = off; this.o = off; this.pr = new Progress(line); this.stuck = 0; }
  update(dt, others) {
    const c = this.c, l = this.l, n = l.n, v = Math.max(c.fwd, 0), i = this.pr.i; this.pr.update(c);
    let want = this.off, lim = 99; const fx = c.R[2], fz = c.R[8];
    for (const o of others) if (o !== c) { const dx = o.p[0] - c.p[0], dz = o.p[2] - c.p[2], a = dx * fx + dz * fz, s = dx * fz - dz * fx, gap = a - 4.3; if (a > 0 && a < 9 + v * .8 && Math.abs(s) < 2.1) { want = this.o + (s > 0 ? -2.3 : 2.3); if (Math.abs(s) < 1.7) lim = Math.min(lim, Math.max(0, o.fwd) + Math.max(-1, gap) * 1.4); } }
    const at = i + Math.max(2, Math.round((3.5 + v * .52) / 4)), p = l.P[at % n], h = l.dir(at % n), m = Math.max(0, l.half[at % n] - 1.6); this.o += Math.max(-dt * 2.4, Math.min(dt * 2.4, want - this.o));
    let tx = p[0] + Math.cos(h) * this.o, tz = p[1] - Math.sin(h) * this.o; const C = l.C[at % n], q = Math.hypot(tx - C[0], tz - C[1]); if (q > m) { tx = C[0] + (tx - C[0]) * m / q; tz = C[1] + (tz - C[1]) * m / q; }
    const dx = tx - c.p[0], dz = tz - c.p[2], lx = dx * c.R[0] + dz * c.R[6], lz = dx * fx + dz * fz, L2 = lx * lx + lz * lz, cur = 2 * lx / L2;
    const lock = Math.min(c.s.maxSteer, Math.atan(c.s.wheelbase * 9 * c.wet / Math.max(v * v, 1)) + .085);
    let st = lz < 0 ? Math.sign(lx) : Math.atan(cur * (c.s.wheelbase + v * v * .0035)) / lock; c.in.steer = Math.max(-1, Math.min(1, st));
    const tv = Math.min(lim, l.V[(i + Math.round(v * .12 / 4) + 1) % n] * this.k * Math.sqrt(c.wet)), e = tv - v; c.in.thr = e > 0 ? Math.min(1, e * .6 + .15) : 0; c.in.brk = e < -.6 ? Math.min(1, -e * .28) : 0; c.in.hand = 0;
    if (v < 1.2 && tv > 3) { this.stuck += dt; if (this.stuck > 2.5) { if (c.gear !== 0) c.gear = 0; c.auto = false; c.in.thr = .6; c.in.brk = 0; c.in.steer *= -1; if (this.stuck > 4.4) { c.auto = true; c.gear = 2; this.stuck = 0; } } } else if (this.stuck < 2.5) this.stuck = 0; else { this.stuck += dt; c.in.thr = .6; c.in.steer *= -1; if (this.stuck > 4.4) { c.auto = true; c.gear = 2; this.stuck = 0; } }
  }
}
