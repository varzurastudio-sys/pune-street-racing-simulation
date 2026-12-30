// Rohan Mithila: white stacked-box flats rebuilt from the owner's two photos. Footprints are OpenStreetMap; the bay-by-bay layout is a likeness, not a survey.
const D = (p, q) => Math.hypot(q[0] - p[0], q[1] - p[1]);
// One character per bay, top floor first, left to right from outside. W window, w small window, . blank, R loggia, B box balcony, P projecting room, T terrace with pergola, S stilts
const TOWER = ['TTTWRPPP', 'BBWRRPPP', 'RRWBBBRR', 'WPPRRWBB', 'BBWRR.PP', 'RRWRRW.W'], WING = ['TTTTTTTT', 'BBBRBBBR', 'WRRWWRRW', 'BBBPBBBP', 'RRRWRRRW', 'SSSSSSSS'], SIDE = ['WTTWRwPP', 'RBBWwWRB', 'wRRPPWBB', 'RBBWwWRR', 'WRRPPwBB', 'W.WW.wWW'], YARD = ['WRWw', 'RWwR', 'WRWw', 'RWwR', 'WRWw', 'W.Ww'];
const CORNER = ['WBwBW', 'WBwRW', 'WBBwW', 'WBwBW', 'WRwBW', 'WRwRW'];   // small corner block
export function buildRohan({ B, M, X, std, nightMats, mPlain, mRoof }) {
  const list = M.buildings.filter(b => b.t === 'rohan'); if (!list.length) return;
  const mWall = std({ map: X.plaster(), roughness: .9 }, { cast: 1 }), mWin = std({ ...X.flatWindows(), roughness: .22, metalness: .1, emissive: 0xffffff, emissiveIntensity: 0 }), mAwn = std({ map: X.awning(), roughness: .8 }, { cast: 1 }); nightMats.push([mWin, .6]);
  const RR = X.rng(91), white = [.97, .95, .9], shade = [.74, .72, .68], rail = [.32, .33, .34], ac = [.82, .82, .8];
  for (const bd of list) {
    const p = bd.p.slice(), n = p.length, H = bd.h, FH = H / 6; { let a = 0; for (let i = 0; i < n; i++) { const q = p[(i + 1) % n]; a += p[i][0] * q[1] - q[0] * p[i][1]; } if (a < 0) p.reverse(); }
    const turn = i => { const a = p[(i + n - 1) % n], b = p[i], c = p[(i + 1) % n]; return (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0]) > 0; }, roof = [];   // true = outside corner
    for (let i = 0; i < n; i++) {
      const a = p[i], b = p[(i + 1) % n], L = D(a, b); roof.push(a); if (L < .4) continue;
      const dx = (b[0] - a[0]) / L, dy = (b[1] - a[1]) / L, ang = -Math.atan2(dy, dx), Q = (t, k, y) => [a[0] + dx * t + dy * k, y, -(a[1] + dy * t - dx * k)];   // k = metres out from the face
      const quad = (m, t0, k0, t1, k1, y0, y1, uv, col = white) => B.quad(m, Q(t0, k0, y0), Q(t1, k1, y0), Q(t1, k1, y1), Q(t0, k0, y1), uv, col);
      const wall = (t0, k0, t1, k1, y0, y1, col) => { const l = Math.hypot(t1 - t0, k1 - k0); quad(mWall, t0, k0, t1, k1, y0, y1, [(t0 + k0) / 7, y0 / 7, (t0 + k0 + l) / 7, y1 / 7], col); };
      const flat = (t0, t1, k0, k1, y, up, col) => up ? B.quad(mWall, Q(t0, k1, y), Q(t1, k1, y), Q(t1, k0, y), Q(t0, k0, y), [t0 / 7, k1 / 7, t1 / 7, k0 / 7], col) : B.quad(mWall, Q(t0, k0, y), Q(t1, k0, y), Q(t1, k1, y), Q(t0, k1, y), [t0 / 7, k0 / 7, t1 / 7, k1 / 7], col);
      const box = (m, t0, t1, y0, y1, k0, k1, col = white, uv = .143) => { const c = Q((t0 + t1) / 2, (k0 + k1) / 2, (y0 + y1) / 2); B.box(m, ...c, ang, (t1 - t0) / 2, (y1 - y0) / 2, (k1 - k0) / 2, col, uv); };
      const win = (t, w, y0, h, k, kind) => { quad(mWin, t - w / 2, k + .03, t + w / 2, k + .03, y0, y0 + h, [kind / 4 + .002, .005, (kind + 1) / 4 - .002, .995], [1, 1, 1]); box(mPlain, t - w / 2 - .1, t + w / 2 + .1, y0 + h, y0 + h + .09, k, k + .22); };
      const cnt = Math.max(1, Math.round(L / 3.7)), w = L / cnt, outer = turn(i) && turn((i + 1) % n), tall = v => bd.front && D(v, bd.front) < .1, flip = tall(a), front = L > 35 && (flip || tall(b)), tw = Math.min(8, cnt), o0 = turn(i), o1 = turn((i + 1) % n);
      const at = (f, c0) => { const c = flip && front ? cnt - 1 - c0 : c0; let ch; if (front) ch = c >= cnt - tw ? TOWER[5 - f][c - cnt + tw] : WING[5 - f][c % 8]; else { const P = bd.corner && L > 9 ? CORNER : outer && L > 20 ? SIDE : YARD, l = P[5 - f]; ch = l[(cnt - 1 - c) % l.length]; }
        const end = (c === 0 && !front) || c === cnt - 1; if (end && !(front && 'PW'.includes(ch))) ch = 'W'; if (L < 6) ch = 'w'; if (front && c === 0 && f) ch = 'W'; return ch; };
      for (let f = 0; f < 6; f++) {
        const y0 = f * FH, y1 = y0 + FH;
        for (let c = 0; c < cnt;) {
          const ch = at(f, c); let e = c + 1; while (e < cnt && at(f, e) === ch) e++; const t0 = c * w, t1 = e * w;
          if (ch === 'W' || ch === 'w' || ch === '.') { wall(t0, 0, t1, 0, y0 - (f ? 0 : .1), y1); if (ch !== '.') for (let k = c; k < e; k++) { const t = (k + .5) * w, small = ch === 'w'; win(t, small ? 1.1 : 2.1, y0 + (small ? 1.25 : .85), small ? 1.35 : 1.95, 0, RR() < .4 ? 1 : 0); if (RR() < .16) box(mPlain, t + (small ? .7 : 1.15), t + (small ? 1.45 : 1.8), y0 + .5, y0 + 1.05, 0, .32, ac); } }
          else if (ch === 'P') { const K = front ? 2 : 1.35, z0 = t0 - (c === 0 && o0 ? K : 0), z1 = t1 + (e === cnt && o1 ? K : 0); box(mWall, z0, z1, y0 - .15, y1 + .15, 0, K); win(t0 + (t1 - t0) * .3, 2.1, y0 + .8, 2, K, RR() < .4 ? 1 : 0); if (z1 - z0 > 6) win(z1 - 1.3, 1.9, y0 + .8, 2, K, 0);
            if (z0 < t0) B.quad(mWin, Q(z0 - .03, .05, y0 + .8), Q(z0 - .03, K - .1, y0 + .8), Q(z0 - .03, K - .1, y0 + 2.8), Q(z0 - .03, .05, y0 + 2.8), [.002, .005, .248, .995]);
            if (z1 > t1) B.quad(mWin, Q(z1 + .03, K - .1, y0 + .8), Q(z1 + .03, .05, y0 + .8), Q(z1 + .03, .05, y0 + 2.8), Q(z1 + .03, K - .1, y0 + 2.8), [.002, .005, .248, .995]); }
          else if (ch === 'S') { const K = -5; wall(t0, K, t1, K, -.1, y1, shade); wall(t0, 0, t0, K, -.1, y1, shade); wall(t1, K, t1, 0, -.1, y1, shade); flat(t0, t1, K, 0, y1, 0, shade); flat(t0, t1, K, 0, .03, 1, [.55, .54, .52]); for (let k = c; k <= e; k += 2) { const t = Math.min(Math.max(k * w, t0 + .25), t1 - .25); box(mWall, t - .22, t + .22, 0, y1, -.5, -.05); box(mWall, t - .22, t + .22, 0, y1, -3.4, -3); } }
          else { const T = ch === 'T', bal = ch === 'B', K = T ? -2.4 : front ? -2.3 : -1.7, out = bal ? (front ? 1.7 : 1.25) : 0; wall(t0, K, t1, K, y0, y1, T ? white : shade); wall(t0, 0, t0, K, y0, y1); wall(t1, K, t1, 0, y0, y1); if (!T) flat(t0, t1, K, 0, y1, 0, shade); flat(t0, t1, K, 0, y0 + .02, 1, shade);
            for (let k = c; k < e; k++) { win((k + .42) * w, 2.1, y0 + .04, 2.35, K, RR() < .3 ? 3 : 2); if (!bal && !T && k > c) box(mWall, k * w - .1, k * w + .1, y0, y1, K, 0); if (RR() < .22) box(mPlain, (k + .74) * w, (k + .74) * w + .75, y0 + 2.1, y0 + 2.62, K, K + .3, ac); }
            if (bal && bd.corner && RR() < .75) { const s = [.3, .29, .28], g = [t0 - .15, t1 + .15], q = (up) => { const e = [Q(g[0], out + .35, y0 + 2.45), Q(g[1], out + .35, y0 + 2.45), Q(g[1], 0, y0 + 2.85), Q(g[0], 0, y0 + 2.85)]; return up ? e : e.reverse(); }; B.quad(mPlain, ...q(1), null, s); B.quad(mPlain, ...q(0), null, [.2, .2, .2]); for (const t of [t0 + .06, t1 - .06]) box(mPlain, t - .02, t + .02, y0 + 1.1, y0 + 2.5, out - .1, out - .06, rail); }   // tin shed over the balcony
            const solid = bal || T || (f + c) % 3; if (bal) box(mWall, t0, t1, y0 - .18, y0 + .02, 0, out); if (solid) { box(mWall, t0, t1, y0 - (bal ? .18 : 0), y0 + .95, out - .12, out); if (bal) for (const t of [t0, t1 - .12]) box(mWall, t, t + .12, y0 - .18, y0 + .95, 0, out - .12); }
            for (const y of solid ? [1.12] : [.35, .6, .85, 1.1]) { box(mPlain, t0, t1, y0 + y - .02, y0 + y + .02, out - .08, out - .04, rail); if (bal) for (const t of [t0 + .06, t1 - .06]) box(mPlain, t - .02, t + .02, y0 + y - .02, y0 + y + .02, 0, out - .06, rail); }
            for (let t = t0 + .06; t < t1; t += 1.8) box(mPlain, t - .015, t + .015, y0 + (solid ? .95 : 0), y0 + 1.1, out - .075, out - .045, rail);
            if (T) { box(mWall, t0, t1, H - .32, H + .02, -.22, 0); for (let t = t0 + .5; t < t1 - .1; t += .62) box(mPlain, t - .06, t + .06, H - .24, H - .02, K, -.22); for (let k = c + 3; k < e; k += 3) box(mWall, k * w - .12, k * w + .12, y0, H - .3, -.24, 0); roof.push([a[0] + dx * t0, a[1] + dy * t0], [a[0] + dx * t0 + dy * K, a[1] + dy * t0 - dx * K], [a[0] + dx * t1 + dy * K, a[1] + dy * t1 - dx * K], [a[0] + dx * t1, a[1] + dy * t1]); } }
          if (f === 5 && ch !== 'T') box(mWall, t0, t1, H - .02, H + .75, -.16, 0);
          c = e;
        }
      }
    }
    B.poly(mWall, [roof.filter((v, i) => D(v, roof[(i + 1) % roof.length]) > .01)], H, .14, [.7, .69, .66]);
    const m = p.reduce((s, v) => s[1] > v[1] ? s : v);   // lift and water-tank block near the north end
    const c = p.reduce((s, v) => [s[0] + v[0] / n, s[1] + v[1] / n], [0, 0]), k = [m[0] + (c[0] - m[0]) * .16, m[1] + (c[1] - m[1]) * .16]; B.box(mWall, k[0], H + 1.5, -k[1], .12, 3, 1.5, 2.4, white, .14);
  }
  // roadside fence: low wall, close white fins, planting showing over the top; collision comes from the matching line in the map's walls
  const mBush = std({ map: X.hedgeTex(), roughness: 1 }, { cast: 1 }); for (const [f0, f1] of M.rohanFences) { const L = D(f0, f1), a = Math.atan2(-(f1[1] - f0[1]), f1[0] - f0[0]), at = t => [f0[0] + (f1[0] - f0[0]) * t / L, -(f0[1] + (f1[1] - f0[1]) * t / L)], mid = at(L / 2);
  B.box(mWall, mid[0], .35, mid[1], a, L / 2, .35, .11, white); for (const y of [.95, 1.75]) B.box(mPlain, mid[0], y, mid[1], a, L / 2, .03, .03, [.7, .69, .66]); for (let t = .1; t < L; t += .26) { const q = at(t); B.box(mPlain, q[0], 1.3, q[1], a, .085, .62, .035, white); }
  const nx = -(f1[1] - f0[1]) / L, ny = (f1[0] - f0[0]) / L, s = 1; for (let t = 1; t < L - 1; t += .42) if (Math.sin(t * .21) + Math.sin(t * .083 + 1) > -.35) { const q = at(t), h = .16 + RR() * .3; B.box(mBush, q[0] + nx * s * (.2 + RR() * .3), 1.7 + RR() * .45, q[1] - ny * s * .3, RR() * 3, .2 + RR() * .3, h, .2 + RR() * .2, RR() < .14 ? [2.4, .5, 1.6] : [1.2, 1.2, 1.1], .6); } }
  // gate cabin with striped awning
  for (const g of M.buildings.filter(b => b.gate)) { const [x, y, gx, gy, face] = g.gate, a = Math.atan2(-gy, gx); B.box(mWall, x, 1.35, -y, a, 1.9, 1.35, 1.4, white); B.box(mPlain, x, 2.78, -y, a, 2.1, .09, 1.6, white);
    const c = Math.cos(a), z = Math.sin(a), P = (i, h, k) => [x + c * i - z * k, h, -y + z * i + c * k], sd = P(0, 0, 1)[0] > x === face > 0 ? 1 : -1, q = (m, A, C, uv) => sd > 0 ? B.quad(m, A[0], A[1], C[1], C[0], uv) : B.quad(m, A[1], A[0], C[0], C[1], uv);
    q(mWin, [P(-1.3, .9, sd * 1.43), P(1.3, .9, sd * 1.43)], [P(-1.3, 2.2, sd * 1.43), P(1.3, 2.2, sd * 1.43)], [.002, .005, .248, .995]); q(mAwn, [P(-2.1, 2.3, sd * 2.6), P(2.1, 2.3, sd * 2.6)], [P(-2.1, 2.75, sd * 1.5), P(2.1, 2.75, sd * 1.5)], [0, 0, 1.5, 1]); }
}
