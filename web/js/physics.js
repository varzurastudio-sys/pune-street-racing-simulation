// Rigid-body hatchback: 4 sprung wheels, combined-slip tyres, FWD open diff, 5-speed box. No rendering here.
// Local axes: +x left, +y up, +z forward. World: +x east, +y up, +z south. Fixed step 1/240 s.
export const SPEC = {
  mass: 1111,            // 1036 kg kerb (published, petrol) + driver
  wheelbase: 2.501, track: 1.505, radius: 0.315,   // published wheelbase; track estimated
  cgH: 0.54, cgZ: 0.25,  // estimated: 60 % front static load
  I: [1500, 1700, 460],  // pitch, yaw, roll (estimated)
  // 115 Nm @ 3250 rpm and 88 PS @ 6000 rpm are published; points between are interpolated by hand
  torque: [[700, 62], [1200, 84], [1800, 100], [2500, 111], [3250, 115], [4500, 112], [5500, 107], [6000, 103], [6500, 86], [6800, 0]],
  gears: [-3.42, 0, 3.55, 1.95, 1.28, 0.95, 0.76], final: 4.35, eff: 0.88,   // ratios NOT published: tuned to a ~13 s 0-100
  idle: 850, red: 6400, kF: 24500, kR: 21000, cF: 2100, cR: 1900, arbF: 15000, arbR: 9000,
  brake: 3300, bias: 0.64, hand: 1500, cda: 0.70, roll: 0.013, mu: 1.0, maxSteer: 0.56,
};
const clamp = (x, a, b) => x < a ? a : x > b ? b : x;
const lut = (t, x) => { if (x <= t[0][0]) return t[0][1]; for (let i = 1; i < t.length; i++) if (x <= t[i][0]) { const a = t[i - 1], b = t[i]; return a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0]); } return 0; };
export const DT = 1 / 240;
export class Car {
  constructor(surface, spec = SPEC) {
    this.s = spec; this.surface = surface; this.auto = true; this.wet = 1; this.engineOn = true;
    this.p = [0, 0, 0]; this.q = [0, 0, 0, 1]; this.v = [0, 0, 0]; this.w = [0, 0, 0]; this.R = new Float64Array(9);
    this.in = { thr: 0, brk: 0, steer: 0, hand: 0 };
    const h = spec.wheelbase / 2, t = spec.track / 2, N = spec.mass * 9.81;
    const fF = (h + spec.cgZ) / spec.wheelbase;
    this.wh = [[t, h, 0], [-t, h, 0], [t, -h, 1], [-t, -h, 1]].map(([x, z, r]) => ({ x, z: z - spec.cgZ, rear: r, w: 0, spin: 0, pen: 0, N: 0, slip: 0, comp: 0, x0: N * (r ? 1 - fF : fF) / 2 / (r ? spec.kR : spec.kF), type: 0 }));
    this.reset(0, 0, 0);
  }
  reset(x, z, yaw) {
    this.p = [x + Math.sin(yaw) * this.s.cgZ, this.surface(x, z).h + this.s.cgH, z + Math.cos(yaw) * this.s.cgZ]; this.q = [0, Math.sin(yaw / 2), 0, Math.cos(yaw / 2)];
    this.v = [0, 0, 0]; this.w = [0, 0, 0]; this.gear = 2; this.rpm = this.s.idle; this.steer = 0; this.shiftT = 0; this.acc = 0; this.hit = 0; this.gLat = this.gLon = 0;
    for (const w of this.wh) { w.w = 0; w.pen = 0; w.slip = 0; } this.rot();
  }
  rot() {
    const [x, y, z, w] = this.q, R = this.R;
    R[0] = 1 - 2 * (y * y + z * z); R[1] = 2 * (x * y - z * w); R[2] = 2 * (x * z + y * w);
    R[3] = 2 * (x * y + z * w); R[4] = 1 - 2 * (x * x + z * z); R[5] = 2 * (y * z - x * w);
    R[6] = 2 * (x * z - y * w); R[7] = 2 * (y * z + x * w); R[8] = 1 - 2 * (x * x + y * y);
  }
  get yaw() { return Math.atan2(this.R[2], this.R[8]); }
  get fwd() { return this.v[0] * this.R[2] + this.v[1] * this.R[5] + this.v[2] * this.R[8]; }
  get speed() { return Math.hypot(this.v[0], this.v[2]); }
  get kmh() { return Math.abs(this.fwd) * 3.6; }
  // body origin (ground, mid-wheelbase) for the mesh
  origin(o) { const s = this.s, R = this.R; o[0] = this.p[0] - R[1] * s.cgH - R[2] * s.cgZ; o[1] = this.p[1] - R[4] * s.cgH - R[5] * s.cgZ; o[2] = this.p[2] - R[7] * s.cgH - R[8] * s.cgZ; return o; }
  impulse(px, py, pz, jx, jy, jz) {
    const m = this.s.mass; this.v[0] += jx / m; this.v[1] += jy / m; this.v[2] += jz / m;
    const rx = px - this.p[0], ry = py - this.p[1], rz = pz - this.p[2];
    this.spinImpulse(ry * jz - rz * jy, rz * jx - rx * jz, rx * jy - ry * jx);
  }
  spinImpulse(tx, ty, tz) {
    const R = this.R, I = this.s.I;
    const a = (R[0] * tx + R[3] * ty + R[6] * tz) / I[0], b = (R[1] * tx + R[4] * ty + R[7] * tz) / I[1], c = (R[2] * tx + R[5] * ty + R[8] * tz) / I[2];
    this.w[0] += R[0] * a + R[1] * b + R[2] * c; this.w[1] += R[3] * a + R[4] * b + R[5] * c; this.w[2] += R[6] * a + R[7] * b + R[8] * c;
  }
  shift(d) { const g = clamp(this.gear + d, 0, 6); if (g !== this.gear && this.shiftT <= 0) { if (g === 0 && this.fwd > 1.5) return; if (g > 1 && this.fwd < -1.5) return; this.gear = g; this.shiftT = 0.28; this.onshift?.(); } }
  autobox(thr) {
    if (this.gear < 2 || this.shiftT > 0) return;
    const up = 2300 + thr * 3900, dn = 1250 + thr * 1500, k = this.s.gears;
    if (this.rpm > up && this.gear < 6 && this.wh[0].w * k[this.gear + 1] * this.s.final * 9.549 > 1300 && this.wh[0].slip < 0.2) this.shift(1);
    else if (this.rpm < dn && this.gear > 2 && this.rpm * k[this.gear - 1] / k[this.gear] < 5600) this.shift(-1);
  }
  update(dt) { this.acc = Math.min(this.acc + dt, 0.1); while (this.acc >= DT) { this.step(DT); this.acc -= DT; } }
  step(dt) {
    const s = this.s, R = this.R, inp = this.in, v = this.v, w = this.w; this.rot();
    const vf = this.fwd, av = Math.abs(vf);
    let thr = inp.thr, brk = inp.brk;
    if (this.auto) {                       // hold brake at standstill -> reverse, like most driving games
      if (this.gear === 0) { [thr, brk] = [brk, thr]; if (brk > 0.1 && av < 0.6) { this.gear = 2; this.shiftT = 0.25; this.onshift?.(); } }
      else if (brk > 0.1 && thr < 0.1 && av < 0.4) { this.gear = 0; this.shiftT = 0.25; this.onshift?.(); }
      this.autobox(thr);
    }
    if (!this.engineOn) thr = 0;
    this.braking = brk > 0.03;
    // steering: rate-limited, and capped so the front tyres stay near peak grip at speed
    const lim = Math.min(s.maxSteer, Math.atan(s.wheelbase * 9.0 * this.wet / Math.max(av * av, 1)) + 0.085);
    const tgt = inp.steer * lim, rate = (Math.abs(tgt) < Math.abs(this.steer) ? 2.8 : 1.7) * dt; this.steer += clamp(tgt - this.steer, -rate, rate);
    // driveline
    if (this.shiftT > 0) this.shiftT -= dt;
    const ratio = s.gears[this.gear] * s.final, inG = this.gear !== 1 && this.shiftT <= 0, dw = (this.wh[0].w + this.wh[1].w) / 2;
    const drv = Math.abs(dw * ratio) * 9.549, launch = s.idle + thr * 1900;
    const want = inG ? Math.max(drv, launch * (drv < launch ? 1 : 0)) : (this.gear === 1 ? s.idle + thr * 5300 : Math.max(s.idle, Math.abs(dw * ratio) * 9.549));
    this.rpm += (Math.max(want, this.engineOn ? s.idle : 0) - this.rpm) * Math.min(1, dt * (inG ? 22 : 9));
    let tq = 0;
    if (inG && this.engineOn) { if (this.rpm > s.red + 100) thr = 0; tq = lut(s.torque, this.rpm) * thr; if (drv > s.idle * 1.05) tq -= (1 - thr) * (11 + this.rpm * 0.0055); }
    const drive = tq * ratio * s.eff / 2; this.thr = thr;
    let Fx = 0, Fy = -s.mass * 9.81, Fz = 0, Tx = 0, Ty = 0, Tz = 0;
    const st = this.wh, dG = 0.14; let maxslip = 0, rough = 0;
    for (const c of st) {
      const lx = c.x, ly = -s.cgH, lz = c.z;
      const rx = R[0] * lx + R[1] * ly + R[2] * lz, ry = R[3] * lx + R[4] * ly + R[5] * lz, rz = R[6] * lx + R[7] * ly + R[8] * lz;
      c.px = this.p[0] + rx; c.pz = this.p[2] + rz; c.rx = rx; c.ry = ry; c.rz = rz;
      const g = this.surface(c.px, c.pz); c.h = g.h; c.mu = g.mu; c.rr = g.roll; c.type = g.type; rough = Math.max(rough, g.rough || 0);
      c.vx = v[0] + w[1] * rz - w[2] * ry; c.vy = v[1] + w[2] * rx - w[0] * rz; c.vz = v[2] + w[0] * ry - w[1] * rx;
      const pen = clamp(g.h - (this.p[1] + ry), -0.35, 0.3); c.pv = clamp((pen - c.pen) / dt, -2.5, 2.5); c.pen = pen;
    }
    this.rough = rough;
    for (let i = 0; i < 4; i++) {
      const c = st[i], o = st[i ^ 1], k = c.rear ? s.kR : s.kF, cc = c.rear ? s.cR : s.cF, x = c.pen + c.x0; c.comp = clamp(c.pen, -0.09, 0.09);
      let N = 0;
      if (x > 0) { N = k * x + cc * c.pv + (c.rear ? s.arbR : s.arbF) * (c.pen - o.pen) * (o.pen + o.x0 > 0 ? 1 : 0.4); const b = c.pen - 0.07; if (b > 0) N += 160000 * b; N = clamp(N, 0, 22000); }
      c.N = N; const up = R[4] > 0.3 ? 1 : 0; N *= up;
      // tyre plane
      const d = c.rear ? 0 : this.steer, cs = Math.cos(d), sn = Math.sin(d);
      let fx = R[2] * cs + R[0] * sn, fz = R[8] * cs + R[6] * sn; const n = Math.hypot(fx, fz) || 1; fx /= n; fz /= n; const sx = fz, sz = -fx;   // s = tyre's left
      const vl = c.vx * fx + c.vz * fz, vs = c.vx * sx + c.vz * sz, den = Math.max(Math.abs(vl), 2.2);
      const T = c.rear ? 0 : drive;
      let tb = brk * s.brake * (c.rear ? 1 - s.bias : s.bias) / 2 + (c.rear ? inp.hand * s.hand / 2 : 0);
      if (brk > 0 && !(c.rear && inp.hand) && av > 2 && c.kap < -0.11) tb *= 0.25;       // ABS
      const mu = s.mu * c.mu * this.wet * (1 - 0.09 * (N / 2700 - 1));
      const sl = (c.w * s.radius - vl) / den, sa = -vs / den; c.kap = sl;
      const nx = sl / 0.105, ny = sa / 0.135, rho = Math.hypot(nx, ny) + 1e-6, sh = Math.sin(1.45 * Math.atan(1.95 * rho)), F = mu * N * sh / rho;
      let fl = F * nx, fs = F * ny; const I = 1.05, dF = F / 0.105 / den * s.radius;     // implicit in wheel speed: stiff at low speed
      c.w += dt * (T - fl * s.radius - c.w * 0.05) / (I + dt * s.radius * dF);
      const bt = dt * tb / (I + dt * s.radius * dF); c.w = Math.abs(c.w) <= bt ? 0 : c.w - Math.sign(c.w) * bt;
      const rr = -N * (s.roll + c.rr) * clamp(vl * 2, -1, 1);
      fl += rr; c.spin += c.w * dt; c.slip = rho; if (N > 200) maxslip = Math.max(maxslip, Math.min(rho, 4) * Math.min(1, Math.hypot(c.vx, c.vz) / 4 + Math.abs(sl) * 0.6));
      const ax = fx * fl + sx * fs, az = fz * fl + sz * fs;
      // bumps push back along the slope of the road surface
      const gx = (this.surface(c.px + dG, c.pz).h - this.surface(c.px - dG, c.pz).h) / (2 * dG), gz = (this.surface(c.px, c.pz + dG).h - this.surface(c.px, c.pz - dG).h) / (2 * dG);
      const qx = ax - N * clamp(gx, -0.35, 0.35), qz = az - N * clamp(gz, -0.35, 0.35);
      Fx += qx; Fy += N; Fz += qz; Tx += c.ry * qz - c.rz * N; Ty += c.rz * qx - c.rx * qz; Tz += c.rx * N - c.ry * qx;
    }
    this.slip = maxslip;
    const sp = Math.hypot(v[0], v[1], v[2]), dr = -0.5 * 1.2 * s.cda * sp; Fx += dr * v[0]; Fy += dr * v[1] - 0.10 * sp * sp; Fz += dr * v[2];
    const ax = Fx / s.mass, az = Fz / s.mass; const e = 0.04;
    this.gLat += ((ax * R[0] + az * R[6]) / 9.81 - this.gLat) * e; this.gLon += ((ax * R[2] + az * R[8]) / 9.81 - this.gLon) * e;
    v[0] += ax * dt; v[1] += Fy / s.mass * dt; v[2] += az * dt; this.spinImpulse(Tx * dt, Ty * dt, Tz * dt);
    w[0] *= 1 - 0.4 * dt; w[1] *= 1 - 0.15 * dt; w[2] *= 1 - 0.4 * dt;
    if (sp < 0.12 && thr < 0.05) { v[0] *= 0.97; v[2] *= 0.97; w[1] *= 0.97; }
    this.p[0] += v[0] * dt; this.p[1] += v[1] * dt; this.p[2] += v[2] * dt;
    const q = this.q, hx = w[0] * dt / 2, hy = w[1] * dt / 2, hz = w[2] * dt / 2, [x, y, z, W] = q;
    q[0] += hx * W + hy * z - hz * y; q[1] += hy * W + hz * x - hx * z; q[2] += hz * W + hx * y - hy * x; q[3] -= hx * x + hy * y + hz * z;
    const n = 1 / Math.hypot(...q); q[0] *= n; q[1] *= n; q[2] *= n; q[3] *= n;
    if (this.hit > 0) this.hit -= dt * 3;
    if (this.p[1] < -3 || !isFinite(this.p[0])) this.reset(this.lx || 0, this.lz || 0, 0);
  }
}
