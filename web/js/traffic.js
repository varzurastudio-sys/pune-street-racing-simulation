// Civilian traffic (left-hand, signals, right-of-way by gap), pedestrians. Active only in Free Drive.
import * as T from 'three'; import { Fleet, lampGeo, DIM } from './vehicles.js'; import { Crowd } from './people.js'; import { resolve } from './world.js'; import { glow } from './textures.js';
const MIX = [['scooter', 26], ['moto', 18], ['auto', 16], ['kwid', 36], ['bus', 4]], VM = { scooter: 11, moto: 12.5, auto: 9, kwid: 12, bus: 9 }, COL = [0xe9e9e6, 0xe9e9e6, 0xe2e2df, 0xb9bdc0, 0x2b2d31, 0x7d1015, 0x1c3f77, 0x6d7176], BIG = { trunk: 9, primary: 8, secondary: 9, tertiary: 7, residential: 1.2, living_street: .6, service: 0 };
export class Traffic {
  constructor(scene, W, max = 90) {
    this.W = W; this.max = max; this.n = 60; this.list = []; this.g = new T.Group; scene.add(this.g); this.time = 0; this.kinds = {}; this.horns = [];
    const gm = this.lm = new T.MeshBasicMaterial({ map: glow(), vertexColors: true, transparent: true, depthWrite: false, blending: T.AdditiveBlending, fog: false });
    for (const [k] of MIX) { const f = new Fleet(this.g, k, max), l = new T.InstancedMesh(lampGeo(k), gm, max); l.frustumCulled = false; this.g.add(l); this.kinds[k] = { f, l }; }
    // signals
    this.sig = new Map(); const lampM = c => new T.MeshStandardMaterial({ color: 0x111111, emissive: c, emissiveIntensity: 0 }), pole = new T.MeshStandardMaterial({ color: 0xb08a1c, roughness: .7 }), blk = new T.MeshStandardMaterial({ color: 0x111214, roughness: .6 }), sph = new T.SphereGeometry(.1, 12, 8);
    for (const [n, src] of W.M.signals) { const s = { n, src, h: [], t: Math.random() * 20 }; for (const e of W.inc[n]) { if (!['trunk', 'secondary', 'tertiary', 'primary'].includes(e.c) || e.o && e.a === n) continue; const at = e.a === n, r = Math.max(...W.inc[n].map(o => o.w)) + 4.5; if (e.L < 6) continue; const p = pt(e, at ? Math.min(r, e.L) : Math.max(0, e.L - r)), h = p.h + (at ? Math.PI : 0), lx = Math.cos(h), lz = -Math.sin(h), d = e.w + .7, x = p.x + lx * d, z = p.z + lz * d; const G = new T.Group; G.position.set(x, 0, z); G.rotation.y = h + Math.PI; const P = new T.Mesh(new T.CylinderGeometry(.07, .09, 4.2, 10), pole); P.position.y = 2.1; const B = new T.Mesh(new T.BoxGeometry(.32, 1.0, .22), blk); B.position.set(0, 4.1, 0); P.castShadow = true; G.add(P, B); const L = [0xff2010, 0xffa010, 0x20ff60].map((c, i) => { const m = new T.Mesh(sph, lampM(c)); m.position.set(0, 4.42 - i * .31, .1); G.add(m); return m.material; }); scene.add(G); s.h.push({ e, h, L, axis: Math.abs(Math.sin(h)) > .7 ? 0 : 1 }); } if (s.h.length > 2) this.sig.set(n, s); }
    // pedestrians
this.crowd = new Crowd(this.g, W);
  }
  set(n) { this.n = Math.min(n, this.max); }
  clear() { this.list.length = 0; this.crowd.clear(); }
  state(s, axis) { const t = (this.time + s.t) % 36, on = axis === 0 ? t : (t + 18) % 36; return on < 14 ? 2 : on < 17 ? 1 : 0; }
  spawn(P, first) {
    const W = this.W; for (let t = 0; t < 12; t++) {
      const e = W.edges[Math.random() * W.edges.length | 0]; if (!BIG[e.c] || Math.random() > BIG[e.c] / 9 || e.L < 9) continue; const s = Math.random() * e.L, d = e.o || Math.random() < .5 ? 1 : -1, p = pt(e, s), D = Math.hypot(p.x - P.p[0], p.z - P.p[2]); if (D > 260 || D < (first ? 28 : 110)) continue;
      if (!first) { const dx = p.x - P.p[0], dz = p.z - P.p[2]; if (D < 170 && dx * P.R[2] + dz * P.R[8] > 0) continue; }
      let r = Math.random() * 100, k = 'kwid'; for (const [q, w] of MIX) if ((r -= w) < 0) { k = q; break; } if (k === 'bus' && !['trunk', 'secondary', 'tertiary'].includes(e.c)) k = 'auto';
      const a = { k, e, d, s: d > 0 ? s : e.L - s, v: 5, vm: VM[k] * (.8 + Math.random() * .35) * (e.c === 'residential' ? .6 : 1), lane: Math.random(), c: new T.Color(k === 'auto' || k === 'bus' ? 0xffffff : COL[Math.random() * COL.length | 0]), id: this.nid = (this.nid || 0) + 1, lk: new Map, wt: 0, wait: 0, stun: 0, next: null, l: DIM[k][0], w: DIM[k][1] };
      const o = this.off(a), q = this.at(a, a.s, o); a.x = q.x; a.z = q.z; a.h = q.h; if (this.list.some(b => Math.hypot(b.x - a.x, b.z - a.z) < a.l + b.l + 2)) continue; if (W.solid.at(a.x, a.z).some(g => g.tag !== 'race' && segD(a.x, a.z, g) < a.w + g.r)) continue; this.list.push(a); return;
    }
  }
  off(a) { const e = a.e, small = a.w < .5; if (e.o) return e.w > 3.4 ? (small ? .15 + a.lane * .55 : a.lane < .5 ? .5 : -.42) * e.w - (small ? 0 : 0) : small ? e.w * .4 : 0; const r = e.c === 'tertiary' && e.w > 3.8 ? .38 : .45; return Math.max(a.w + .15, Math.min(e.w * (small ? r + .08 : r), e.w - a.w - .3)); }
  // Junction reservation: enter only when no crossing path is in use and the exit has room.
  rad(n) { this.rc ||= new Map; if (!this.rc.has(n)) this.rc.set(n, Math.max(...this.W.inc[n].map(o => o.w)) + .8); return this.rc.get(n); }
  route(a, n) { const r = this.rad(n), A = this.at(a, Math.max(a.s, a.e.L - r), this.off(a)), b = { e: a.nextE[0], d: a.nextE[1], w: a.w, l: a.l, lane: a.lane }, B = this.at(b, Math.min(b.e.L, r), this.off(b)); return { from: a.e, w: a.w, p: [0, .25, .5, .75, 1].map(t => [A.x + (B.x - A.x) * t, A.z + (B.z - A.z) * t]) }; }
  reserve(a, n) {
    const J = this.J.get(n) || [], R = this.route(a, n), old = this.Q.get(n); if (old && old !== a && old.wt > 6 && a.wt < old.wt) return false;
    for (const h of J) { const q = h.lk.get(n); if (!q || q.from === R.from) continue; for (const u of R.p) for (const v of q.p) if (Math.hypot(u[0] - v[0], u[1] - v[1]) < a.w + q.w + .5) return false; }
    const [e, d] = a.nextE, room = this.rad(n) + a.l * 2 + 1; if (a.wt < 14) for (const b of this.list) if (b !== a && b.e === e && b.d === d && b.v < 1.5 && b.s - b.l < room && Math.abs(this.off(b) - this.off({ e, d, w: a.w, l: a.l, lane: a.lane })) < a.w + b.w) return false;
    a.lk.set(n, R); J.push(a); this.J.set(n, J); return true;
  }
  clear4(a, o, l) { for (const b of this.list) { if (b === a) continue; const dx = b.x - a.x, dz = b.z - a.z, f = dx * Math.sin(a.h) + dz * Math.cos(a.h), s = dx * Math.cos(a.h) - dz * Math.sin(a.h) + this.off(a) - (a.sh || 0); if (Math.cos(b.h - a.h) < -.3 && b.v > .3 && f > -3 && f < 32 && Math.abs(s - o) < a.w + b.w + .3) return false; } return true; }
  at(a, s, o) { const p = pt(a.e, a.d > 0 ? s : a.e.L - s), h = p.h + (a.d > 0 ? 0 : Math.PI); return { x: p.x + Math.cos(h) * o, z: p.z - Math.sin(h) * o, h }; }
  pick(a) { const n = a.d > 0 ? a.e.b : a.e.a; let w = [], S = 0; for (const e of this.W.inc[n]) { if (e === a.e) continue; const d = e.a === n ? 1 : -1; if (e.o && d < 0) continue; let k = BIG[e.c]; if (e.n && e.n === a.e.n) k *= 2.5; if (!k) continue; w.push([e, d, k]); S += k; } if (!w.length) return null; let r = Math.random() * S; for (const q of w) if ((r -= q[2]) <= 0) return q; return w[0]; }
  update(dt, P, cars, night) {
    this.time += dt; const L = this.list, W = this.W; for (const s of this.sig.values()) for (const h of s.h) { const st = this.state(s, h.axis); h.L.forEach((m, i) => m.emissiveIntensity = (st === 0 ? i === 0 : st === 1 ? i === 1 : i === 2) ? 6 : .03); }
    for (let i = L.length; i--;) { const a = L[i], d = Math.hypot(a.x - P.p[0], a.z - P.p[2]); if (d > 300 || a.dead || a.wait > 25 && d > 60 || a.wait > 18 && d > 14 && (a.x - P.p[0]) * P.R[2] + (a.z - P.p[2]) * P.R[8] < -9) L.splice(i, 1); } if (L.length < this.n) this.spawn(P, false);
    this.J = new Map; this.Q = new Map; for (const a of L) { for (const n of a.lk.keys()) (this.J.get(n) || this.J.set(n, []).get(n)).push(a); if (a.wt > 0 && !(this.Q.get(a.wn)?.wt > a.wt)) this.Q.set(a.wn, a); }
    for (const a of L) {
      const fx = Math.sin(a.h), fz = Math.cos(a.h); let tv = a.vm, gap = 99, pass = 0;
      if (a.stun > 0) { a.stun -= dt; tv = 0; }
      const see = (x, z, l, w, v, isP, b) => { const dx = x - a.x, dz = z - a.z, f = dx * fx + dz * fz; if (f < 0 || f > 26) return; const s = Math.abs(dx * fz - dz * fx); if (s < a.w + w + .25 + f * .02) { let g = f - a.l - l - (a.w < .5 ? .7 : 1.4);
        if (isP && v < 1 && g < 9) { const q = this.at(a, a.s, 0), side = (x - q.x) * Math.cos(q.h) - (z - q.z) * Math.sin(q.h), need = side - w - a.w - .45, own = this.off(a); if (own - need < 5.5 && need > -a.e.w + a.w - .8 && this.clear4(a, need, l)) { pass = own - need; if (a.sh > pass - .7 || s > a.w + w - .05) return; g -= a.sh > .1 ? 0 : 2.4; if (a.sh > .1) g = Math.max(g, .9); } }   // pull out round a stopped car
        if (b && a.lk.size && Math.abs(Math.sin(b.h - a.h)) > .5 && a.wait < 30) return;   // it holds the junction
        const cross = b && b.wait > 2 && Math.abs(Math.sin(b.h - a.h)) > .5 && a.wait > 3 && (a.id < b.id || a.wait > 12);                                                            // junction stand-off: the earlier vehicle goes
        if (cross) { tv = Math.min(tv, 2.2); return; } if (!(a.wait > 6 && s > (isP ? a.w + w - .3 : .9))) { gap = Math.min(gap, g); if (isP && g < 3 && v < 1 && a.wait > 2.5 && a.wait < 2.5 + dt * 1.5) this.horns.push(a); } } };
      for (const b of L) if (b !== a) see(b.x, b.z, b.l * Math.abs(Math.cos(b.h - a.h)) + b.w * Math.abs(Math.sin(b.h - a.h)), b.w * Math.abs(Math.cos(b.h - a.h)) + b.l * Math.abs(Math.sin(b.h - a.h)), b.v, 0, b); see(P.p[0], P.p[2], 2, .9, P.speed, 1); if (pass) a.hold = 1.2; else a.hold = Math.max(0, (a.hold || 0) - dt * (a.v > .5 ? 1 : 0)); a.sh = (a.sh || 0) + Math.max(-1.6 * dt, Math.min(1.6 * dt, (pass || (a.hold ? a.sh : 0)) - (a.sh || 0)));
      const left = a.e.L - a.s, n = a.d > 0 ? a.e.b : a.e.a, sg = this.sig.get(n); if (sg && left < 30) { const st = this.state(sg, Math.abs(Math.sin(a.h)) > .7 ? 0 : 1), stop = Math.max(...W.inc[n].map(o => o.w)) + 5.5 + a.l; if (st < 2 && left > stop - 2.5 && (st === 0 || left > stop + 6)) gap = Math.min(gap, left - stop); }
      if (W.inc[n].length > 2 && !a.lk.has(n)) { const stop = this.rad(n) + .8 + a.l; if (left < stop + 8 && (a.nextE ||= this.pick(a))) { if (left < stop - 1.5) { a.lk.set(n, this.route(a, n)); a.wt = 0; } else { a.wn = n; if (gap > left - stop + .5 && this.reserve(a, n)) a.wt = 0; else { if (gap > left - stop - 1) a.wt = (a.wt || 0) + dt; gap = Math.min(gap, left - stop + .3); } } } }
      if (left < 14 && W.inc[n].length > 2) tv = Math.min(tv, a.nx && Math.abs(a.nx) > .5 ? 4.2 : 8);
      if (gap < 99) tv = Math.min(tv, Math.max(0, gap * .75)); a.v += Math.max(-7 * dt, Math.min(1.7 * dt, tv - a.v)); if (a.v < 0) a.v = 0; a.wait = a.v < .3 ? a.wait + dt : 0;
      a.s += a.v * dt; if (a.s >= a.e.L) { const q = a.nextE || this.pick(a); if (!q) { a.dead = 1; continue; } a.s -= a.e.L; a.e = q[0]; a.d = q[1]; a.nextE = null; a.nx = 0; for (const k of a.lk.keys()) if (k !== n) a.lk.delete(k); a.at = n; }
      if (a.lk.has(a.at) && a.s > this.rad(a.at) + a.l) a.lk.delete(a.at);
      const look = 2.2 + a.l * .8 + a.v * .45, off = this.off(a) - (a.sh || 0); let t; if (a.s + look <= a.e.L) t = this.at(a, a.s + look, off); else { a.nextE ||= this.pick(a); if (a.nextE) { const b = { e: a.nextE[0], d: a.nextE[1], w: a.w, l: a.l, lane: a.lane }; t = this.at(b, Math.min(b.e.L, a.s + look - a.e.L), this.off(b) - (a.sh || 0)); a.nx = Math.atan2(Math.sin(t.h - a.h), Math.cos(t.h - a.h)); } else t = this.at(a, a.e.L, off); }
      let dh = Math.atan2(t.x - a.x, t.z - a.z) - a.h; dh = Math.atan2(Math.sin(dh), Math.cos(dh)); const mr = a.v * (.9 / Math.max(1.2, a.l * .8)) * dt; a.h += Math.max(-mr, Math.min(mr, dh * Math.min(1, dt * 5))); a.x += Math.sin(a.h) * a.v * dt; a.z += Math.cos(a.h) * a.v * dt; const c = this.at(a, a.s, off), er = Math.hypot(c.x - a.x, c.z - a.z); if (er > 6) { a.x += (c.x - a.x) * dt; a.z += (c.z - a.z) * dt; if (er > 16) a.dead = 1; }
    }
    this.draw(night, P);
  }
  draw(night, P) { for (const k in this.kinds) { this.kinds[k].f.begin(); this.kinds[k].l.count = 0; } for (const a of this.list) { const K = this.kinds[a.k]; M4.makeRotationY(a.h); M4.setPosition(a.x, a.stun > 0 ? 0 : Math.sin(a.x + a.z) * .004, a.z); K.f.put(M4, a.c, Math.hypot(a.x - P.p[0], a.z - P.p[2])); K.l.setMatrixAt(K.l.count++, M4); } for (const k in this.kinds) { const { f, l } = this.kinds[k]; f.end(); if (night <= .2) l.count = 0; l.instanceMatrix.needsUpdate = true; } this.lm.opacity = night > .9 ? 1 : .5; }
  hit(P) { let hard = 0, who = null; for (const a of this.list) { const D = Math.hypot(a.x - P.p[0], a.z - P.p[2]); if (D > a.l + 3.2) continue; const fx = Math.sin(a.h), fz = Math.cos(a.h), n = Math.max(1, Math.round(a.l / a.w)); for (const k of [1.12, 0, -1.12]) { const cx = P.p[0] + P.R[2] * (k - .25), cz = P.p[2] + P.R[8] * (k - .25); for (let j = 0; j < n; j++) { const o = n > 1 ? (j / (n - 1) * 2 - 1) * (a.l - a.w) : 0, bx = a.x + fx * o, bz = a.z + fz * o, dx = cx - bx, dz = cz - bz, d = Math.hypot(dx, dz), pen = .87 + a.w - d; if (pen <= 0 || d < 1e-4) continue; const nx = dx / d, nz = dz / d, sh = a.k === 'bus' ? 1 : a.w < .5 ? .25 : .6, h = resolve(P, cx - nx * .87, cz - nz * .87, nx, nz, pen, .1, .3, fx * a.v, fz * a.v, sh); a.x -= nx * pen * (1 - sh); a.z -= nz * pen * (1 - sh); if (h > .4) { a.v = Math.max(0, a.v - h * .6); a.stun = Math.max(a.stun, h > 2 ? 4 : 1); } if (h > hard) { hard = h; who = a; } } } } this.who = who; return hard; }
  people(dt, P, cam, lite) { this.crowd.update(dt, P, cam, lite); }
}
const M4 = new T.Matrix4;
const segD = (x, z, g) => { const dx = g.b[0] - g.a[0], dz = g.b[1] - g.a[1], l = dx * dx + dz * dz, t = l ? Math.max(0, Math.min(1, ((x - g.a[0]) * dx + (z - g.a[1]) * dz) / l)) : 0; return Math.hypot(x - g.a[0] - dx * t, z - g.a[1] - dz * t); };
export function pt(e, s) { let k = 1; const S = e.s; while (k < S.length - 1 && S[k] < s) k++; const L = S[k] - S[k - 1] || 1, t = Math.max(0, Math.min(1, (s - S[k - 1]) / L)), a = e.p[k - 1], b = e.p[k]; return { x: a[0] + (b[0] - a[0]) * t, z: a[1] + (b[1] - a[1]) * t, h: Math.atan2(b[0] - a[0], b[1] - a[1]) }; }
