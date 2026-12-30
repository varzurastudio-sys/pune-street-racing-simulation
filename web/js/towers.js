// The shop-and-flats block opposite 10 Biz Park: a likeness modelled by eye from the owner's reference photo. Shop names are fictional.
const D = (p, q) => Math.hypot(q[0] - p[0], q[1] - p[1]);
export function buildTowers({ B, M, X, std, nightMats, mPlain, mFoot, mShop, mSign }) {
  const list = M.buildings.filter(b => b.t === 'towers'); if (!list.length) return;
  const mWin = std({ ...X.flatWindows(), roughness: .2, metalness: .1, emissive: 0xffffff, emissiveIntensity: 0 }), mJali = std({ map: X.jali(), roughness: .7 }, { cast: 1 }), mWall = std({ map: X.plaster(), roughness: .85 }, { cast: 1 }), mGlass = std({ roughness: .08, metalness: .1, transparent: true, opacity: .3, envMapIntensity: 1.5, depthWrite: false }), mBank = std({ map: X.bankSign(), roughness: .45, emissive: 0xffffff, emissiveIntensity: 0 }); mBank.emissiveMap = mBank.map; nightMats.push([mWin, .6], [mBank, .6]);
  const RR = X.rng(206), brown = [.4, .22, .1], grey = [.2, .215, .24], greyL = [.36, .38, .41], white = [.93, .93, .91], band = [.72, .73, .74], glass = [.72, .84, .86], steel = [.6, .62, .64], dark = [.06, .06, .065];
  const PH = 5.2, FH = 3.05, SET = 3.2, LINK = 6.2;
  for (const bd of list) {
    const p = bd.p.slice(), n = p.length, H = bd.h, FL = Math.round((H - PH) / FH); { let a = 0; for (let i = 0; i < n; i++) { const q = p[(i + 1) % n]; a += p[i][0] * q[1] - q[0] * p[i][1]; } if (a < 0) p.reverse(); }
    const fi = p.findIndex((v, i) => D(v, bd.front[0]) < .1 && D(p[(i + 1) % n], bd.front[1]) < .1), up = p.map(v => v.slice()); { const a = p[fi], b = p[(fi + 1) % n], L = D(a, b), ix = -(b[1] - a[1]) / L, iy = (b[0] - a[0]) / L; for (const v of [up[fi], up[(fi + 1) % n]]) { v[0] += ix * SET; v[1] += iy * SET; } }
    const roof = [];
    const kit = (a, b) => { const L = D(a, b), dx = (b[0] - a[0]) / L, dy = (b[1] - a[1]) / L, ang = -Math.atan2(dy, dx), Q = (t, k, y) => [a[0] + dx * t + dy * k, y, -(a[1] + dy * t - dx * k)];
      return { L, Q, pt: (t, k) => [a[0] + dx * t + dy * k, a[1] + dy * t - dx * k], quad: (m, t0, k0, t1, k1, y0, y1, uv, col) => B.quad(m, Q(t0, k0, y0), Q(t1, k1, y0), Q(t1, k1, y1), Q(t0, k0, y1), uv || [(t0 + k0) / 7, y0 / 7, (t0 + k0 + Math.hypot(t1 - t0, k1 - k0)) / 7, y1 / 7], col),
        flat: (m, t0, t1, k0, k1, y, u, col) => u ? B.quad(m, Q(t0, k1, y), Q(t1, k1, y), Q(t1, k0, y), Q(t0, k0, y), null, col) : B.quad(m, Q(t0, k0, y), Q(t1, k0, y), Q(t1, k1, y), Q(t0, k1, y), null, col),
        box: (m, t0, t1, y0, y1, k0, k1, col) => { const c = Q((t0 + t1) / 2, (k0 + k1) / 2, (y0 + y1) / 2); B.box(m, ...c, ang, (t1 - t0) / 2, (y1 - y0) / 2, (k1 - k0) / 2, col, .143); } }; };
    const kind = k => [k / 4 + .002, .005, (k + 1) / 4 - .002, .995], ONE = [1, 1, 1];
    for (let i = 0; i < n; i++) {
      const a = up[i], b = up[(i + 1) % n], { L, quad, flat, box, pt } = kit(a, b), front = i === fi, nt = Math.max(1, Math.round((L + LINK) / 29)), TW = (L - (nt - 1) * LINK) / nt, y0 = PH;
      if (!front) { quad(mWall, 0, 0, L, 0, -.1, PH, null, greyL); for (let t = 3; t < L - 2; t += 4.6) quad(mWin, t - 1, .03, t + 1, .03, 1.2, 3.2, kind(0), ONE); box(mWall, 0, L, PH - .5, PH, 0, .3, brown); }
      for (let k = 0; k < nt; k++) {
        const t0 = k * (TW + LINK), t1 = t0 + TW, wide = TW > 15; roof.push(pt(t0, 0), pt(t1, 0));
        // brown frame
        for (const [u, v] of [[t0, t0 + .5], [t1 - .5, t1]]) box(mWall, u, v, y0, H + 1.1, 0, .6, brown); box(mWall, t0 + .5, t1 - .5, H + .1, H + 1.1, 0, .6, brown); box(mWall, t0, t1, H, H + 1.1, -.2, 0, greyL);
        const bays = (wide ? 'JPWPWBBWPWPJ' : 'JPWPBPWPJ').split(''), WT = { J: 1.25, P: .85, W: 1.95, B: 2.7 }, sc = (TW - 1) / bays.reduce((s, c) => s + WT[c], 0); let t = t0 + .5;
        for (const c of bays) { const u = t, v = t + WT[c] * sc, m = (u + v) / 2; t = v;
          if (c === 'B') { const K = -1.5; quad(mWall, u, K, v, K, y0, H, null, grey); quad(mWall, u, 0, u, K, y0, H, null, greyL); quad(mWall, v, K, v, 0, y0, H, null, greyL); for (let f = 0; f < FL; f++) { const y = y0 + f * FH; flat(mPlain, u, v, K, 0, y + .03, 1, greyL); flat(mPlain, u, v, K, 0, y + FH - .12, 0, [.24, .13, .08]); quad(mWin, u + .3, K + .03, v - .3, K + .03, y + .05, y + 2.4, kind(RR() < .3 ? 3 : 2), ONE); quad(mGlass, u, .06, v, .06, y + .25, y + 1.1, null, glass); box(mPlain, u, v, y + 1.1, y + 1.15, .03, .09, steel); if (RR() < .18) box(mPlain, u + .4, v - .7, y + 1.25, y + 1.95, -.35, -.31, [[.75, .2, .12], [.2, .35, .6], [.85, .75, .3], [.8, .8, .78]][RR() * 4 | 0]); } }
          else { quad(mWall, u, 0, v, 0, y0, H, null, c === 'W' ? grey : white); if (c === 'P') box(mWall, u, v, y0, H, 0, .16, white);
            else for (let f = 0; f < FL; f++) { const y = y0 + f * FH; if (c === 'J') quad(mJali, u + .06, .1, v - .06, .1, y + .3, y + FH, [0, 0, .5, 1], ONE); else { quad(mWin, u + .12, .04, v - .12, .04, y + .8, y + 2.55, kind(RR() < .4 ? 1 : 0), ONE); box(mPlain, u + .06, v - .06, y + .68, y + .8, 0, .28, band); if (RR() < .1) box(mPlain, m - .4, m + .4, y + .32, y + .68, 0, .3, [.85, .85, .83]); } } }
        }
        for (let f = 0; f <= FL; f++) { const y = y0 + f * FH; box(mPlain, t0 + .5, t1 - .5, y - .06, y + .22, 0, .34, band); box(mPlain, t0 + .5, t1 - .5, y - .13, y - .06, 0, .37, brown); }
        { const c = pt((t0 + t1) / 2, -7); B.box(mWall, c[0], H + 1.6, -c[1], 0, 2.6, 1.6, 2.2, greyL, .143); }
        // recessed grey link with stacked balconies
        if (k < nt - 1) { const u = t1, v = t1 + LINK, K = -2.6; roof.push(pt(u, K), pt(v, K)); quad(mWall, u, K, v, K, y0 - .1, H, null, grey); quad(mWall, u, 0, u, K, y0 - .1, H + .1, null, brown); quad(mWall, v, K, v, 0, y0 - .1, H + .1, null, brown); box(mWall, u, v, H, H + .9, K - .2, K, grey);
          for (let f = 0; f < FL; f++) { const y = y0 + f * FH, o = f % 2 ? -.5 : -.9; if (f || !front) box(mPlain, u, v, y - .15, y + .12, K, o, greyL); quad(mWin, u + .6, K + .03, u + 2.8, K + .03, y + .15, y + 2.4, kind(2), ONE); quad(mWin, v - 2.2, K + .03, v - .7, K + .03, y + .9, y + 2.4, kind(0), ONE); if (f || !front) { quad(mGlass, u, o - .04, v, o - .04, y + .12, y + 1.05, null, glass); box(mPlain, u, v, y + 1.05, y + 1.1, o - .08, o, steel); box(mPlain, u + 3.1, u + 3.35, y, y + FH, K, o, grey); } } }
      }
      if (!front) continue;
      // shop podium with terrace, on the mapped outline
      const P = kit(p[fi], p[(fi + 1) % n]), N = Math.round(P.L / 4.7), w = P.L / N; P.flat(mFoot, 0, P.L, -SET, 0, PH, 1, [.8, .78, .75]); P.quad(mWall, 0, -SET, 0, 0, -.1, PH, null, greyL); P.quad(mWall, P.L, 0, P.L, -SET, -.1, PH, null, greyL);
      P.box(mWall, -.1, P.L + .1, 4.45, PH + .02, -.1, 1.3, brown); P.box(mPlain, 0, P.L, 3.1, 4.45, 0, .5, dark); P.box(mPlain, 0, P.L, 0, .3, 0, 1.5, [.4, .4, .41]);
      P.quad(mGlass, 0, 1.2, P.L, 1.2, PH, PH + 1.1, null, glass); P.box(mPlain, 0, P.L, PH + 1.1, PH + 1.15, 1.16, 1.24, steel); for (let t = 0; t <= P.L; t += 2) P.box(mPlain, t - .02, t + .02, PH, PH + 1.1, 1.17, 1.23, steel);
      const bank = N >> 1; for (let s = 0; s < N; s++) { const u = s * w, v = u + w, c = RR() * 4 | 0, cu = c % 2 * .5, cv = c < 2 ? .5 : 0; P.quad(mShop, u + .15, .04, v - .15, .04, .3, 3.1, [cu, cv, cu + .5, cv + .5], ONE); P.box(mPlain, u - .15, u + .15, 0, 3.1, 0, .3, grey);
        if (s === bank) P.quad(mBank, u + .1, .55, u + 2 * w - .1, .55, 3.15, 4.4, [0, 0, 1, 1], ONE); else if (s !== bank + 1) { const g = (s * 5 + 3) % 16, gu = g % 4 / 4, gv = 1 - ((g / 4 | 0) + 1) / 4; P.quad(mSign, u + .15, .55, v - .15, .55, 3.15, 4.4, [gu, gv, gu + .25, gv + .25], ONE); } }
      const bt = (bank + 1) * w; for (let k = 0; k < 4; k++) { P.box(mPlain, bt - .45, bt + .45, .35 + k * .68, .95 + k * .68, .1, .5, [.86, .86, .84]); P.quad(mPlain, bt - .38, .51, bt + .1, .51, .4 + k * .68, .9 + k * .68, null, [.1, .1, .1]); }
      for (const y of [.75, 1.2]) P.box(mPlain, bank * w, bt + w, y, y + .05, 1.42, 1.47, steel); for (let t = bank * w; t <= bt + w; t += 1.5) P.box(mPlain, t - .025, t + .025, .3, 1.25, 1.42, 1.47, steel);
      P.box(mPlain, bt + w + .4, bt + w + 3, .1, 1.75, 1.7, 2.9, [.02, .3, .24]); P.box(mPlain, bt + w + .5, bt + w + 2.9, 1.75, 1.85, 1.8, 2.8, [.02, .22, .18]);   // generator set
      { const c = P.Q(bt + w * 2.4, 3.2, 0), r = 1.9; for (let k = 0; k < 8; k++) { const g = k / 8 * 6.2832, h = (k + 1) / 8 * 6.2832; B.quad(mPlain, [c[0] + Math.cos(h) * r, 2.5, c[2] + Math.sin(h) * r], [c[0] + Math.cos(g) * r, 2.5, c[2] + Math.sin(g) * r], [c[0], 3.15, c[2]], [c[0], 3.15, c[2]], null, [.78, .7, .54]); } B.box(mPlain, c[0], 1.5, c[2], 0, .035, 1.5, .035, dark); B.box(mPlain, c[0], .75, c[2], 0, .5, .03, .5, [.3, .17, .09]); }
      const mBush = std({ map: X.hedgeTex(), roughness: 1 }, { cast: 1 }); for (let k = 0; k < 16; k++) { const t = k < 6 ? bt + w * 1.8 + k * .9 : (RR() * P.L), c = P.Q(t, 1.9 + RR() * .5, 0); if (k > 5 && Math.abs(t - bt) < w * 2.5) continue; B.box(mPlain, c[0], .25, c[2], RR(), .22, .25, .22, [.45, .2, .12]); for (let j = 0; j < 3; j++) B.box(mBush, c[0] + (RR() - .5) * .3, .7 + j * .22, c[2] + (RR() - .5) * .3, RR() * 3, .3 - j * .06, .2, .28 - j * .06, [1.2, 1.3, 1.1], .8); }
      // paved forecourt out to the footpath
      B.poly(mFoot, [bd.court], .03, 1 / 2.4); const e = kit(bd.court[0], bd.court[1]); e.quad(mPlain, 0, .02, e.L, .02, 0, .15, null, [.5, .49, .46]);
    }
    B.poly(mWall, [roof], H, .14, [.6, .59, .57]);
  }
}
