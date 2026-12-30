// Every texture except the car's is generated here, so there are no third-party image assets.
import * as T from 'three';
export const rng = s => () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
const cv = (w, h = w) => { const c = document.createElement('canvas'); c.width = w; c.height = h; const x = c.getContext('2d', { willReadFrequently: true }); return [c, x]; };
let aniso = 8; export const setAniso = a => aniso = Math.min(a, 8);
export function tex(c, srgb = true, rep = true) { const t = new T.CanvasTexture(c); if (srgb) t.colorSpace = T.SRGBColorSpace; if (rep) t.wrapS = t.wrapT = T.RepeatWrapping; t.anisotropy = aniso; return t; }
export function tileNoise(n, oct, seed) {      // seamless value noise, 0..1
  const R = rng(seed), out = new Float32Array(n * n); let amp = 1, sum = 0;
  for (const f of oct) {
    const g = Float32Array.from({ length: f * f }, R);
    for (let y = 0; y < n; y++) { const v = y * f / n, j = v | 0, b = v - j, tb = b * b * (3 - 2 * b); for (let x = 0; x < n; x++) { const u = x * f / n, i = u | 0, a = u - i, ta = a * a * (3 - 2 * a), i1 = (i + 1) % f, j1 = (j + 1) % f; out[y * n + x] += amp * ((g[j * f + i] * (1 - ta) + g[j * f + i1] * ta) * (1 - tb) + (g[j1 * f + i] * (1 - ta) + g[j1 * f + i1] * ta) * tb); } }
    sum += amp; amp *= .62;
  }
  for (let i = 0; i < out.length; i++) out[i] /= sum; return out;
}
export function normalMap(hgt, n, k) {
  const [c, x] = cv(n), d = x.createImageData(n, n);
  for (let y = 0; y < n; y++) for (let i = 0; i < n; i++) { const a = (hgt[y * n + (i + 1) % n] - hgt[y * n + (i + n - 1) % n]) * k, b = (hgt[((y + 1) % n) * n + i] - hgt[((y + n - 1) % n) * n + i]) * k, l = 127 / Math.hypot(a, b, 1), o = (y * n + i) * 4; d.data[o] = 128 - a * l; d.data[o + 1] = 128 + b * l; d.data[o + 2] = 128 + l; d.data[o + 3] = 255; }
  x.putImageData(d, 0, 0); return tex(c, false);
}
const hOf = c => { const n = c.width, d = c.getContext('2d').getImageData(0, 0, n, n).data, h = new Float32Array(n * n); for (let i = 0; i < h.length; i++) h[i] = d[i * 4] / 255; return h; };
function fill(n, f) { const [c, x] = cv(n), d = x.createImageData(n, n); for (let i = 0; i < n * n; i++) { const p = f(i); d.data[i * 4] = p[0]; d.data[i * 4 + 1] = p[1]; d.data[i * 4 + 2] = p[2]; d.data[i * 4 + 3] = p[3] ?? 255; } x.putImageData(d, 0, 0); return [c, x]; }
export function asphalt() {
  const n = 1024, big = tileNoise(n, [4, 9, 21], 1), fine = tileNoise(n, [256, 512], 2), R = rng(3), st = new Float32Array(n * n);
  for (let k = 0; k < 26000; k++) { const x = R() * n | 0, y = R() * n | 0, r = 1 + R() * 2.2, h = .35 + R() * .65; for (let j = -3; j <= 3; j++) for (let i = -3; i <= 3; i++) { const d = Math.hypot(i, j) / r; if (d < 1) { const o = ((y + j + n) % n) * n + (x + i + n) % n; st[o] = Math.max(st[o], h * (1 - d * d)); } } }
  const [c, x] = fill(n, i => { const v = 74 + big[i] * 34 + fine[i] * 26 + st[i] * 34; return [v * 1.03, v, v * .95]; });
  const hg = new Float32Array(n * n); for (let i = 0; i < hg.length; i++) hg[i] = fine[i] * .5 + st[i];
  x.lineCap = 'round'; for (let k = 0; k < 9; k++) { let a = R() * n, b = R() * n, an = R() * 6.3; x.strokeStyle = 'rgba(28,27,26,.75)'; x.lineWidth = 1 + R() * 1.6; x.beginPath(); x.moveTo(a, b); for (let s = 0; s < 40; s++) { an += (R() - .5) * .9; a += Math.cos(an) * 8; b += Math.sin(an) * 8; x.lineTo(a, b); } x.stroke(); }
  return { map: tex(c), normalMap: normalMap(hg, n, 1.6) };
}
export function dirt() { const n = 512, a = tileNoise(n, [4, 9, 20, 48, 128, 256], 7), g = tileNoise(n, [6, 14, 60], 8); const [c] = fill(n, i => { const v = .72 + a[i] * .5, q = Math.max(0, Math.min(1, (g[i] - .52) * 7)) * .75; return [(150 * (1 - q) + 88 * q) * v, (128 * (1 - q) + 98 * q) * v, (98 * (1 - q) + 52 * q) * v]; }); return { map: tex(c), normalMap: normalMap(a, n, 5) }; }
export function pavers() {
  const n = 512, [c, x] = cv(n), [hc, h] = cv(n), R = rng(5), a = tileNoise(n, [5, 14, 60, 200], 6); x.fillStyle = '#6e665c'; x.fillRect(0, 0, n, n); h.fillStyle = '#000'; h.fillRect(0, 0, n, n);
  for (let j = 0; j < 16; j++) for (let i = 0; i < 9; i++) { const X = (i * 64 + (j % 2) * 32) - 32, Y = j * 32, v = 128 + R() * 44; x.fillStyle = j % 8 < 1 ? `rgb(${v + 20},${v - 30},${v - 48})` : `rgb(${v + 6},${v},${v - 12})`; x.fillRect(X + 1.5, Y + 1.5, 61, 29); h.fillStyle = `rgb(${200 + R() * 55 | 0},0,0)`; h.fillRect(X + 2, Y + 2, 60, 28); }
  const d = x.getImageData(0, 0, n, n); for (let i = 0; i < n * n; i++) { const v = .62 + a[i] * .7; for (let k = 0; k < 3; k++) d.data[i * 4 + k] *= v; } x.putImageData(d, 0, 0); return { map: tex(c), normalMap: normalMap(hOf(hc), n, 1.4) };
}
export function paint() { const n = 512, a = tileNoise(n, [6, 16, 50, 170], 11), b = tileNoise(n, [256], 12); const [c] = fill(n, i => { const v = 205 + b[i] * 30; return [v, v, v * .95, 255 * Math.max(0, Math.min(1, (a[i] - .36) * 6 + b[i] * .5 - .12))]; }); return tex(c); }
export function patch() { const n = 256, a = tileNoise(n, [8, 30, 90], 13); const [c] = fill(n, i => { const x = (i % n) / n, y = (i / n | 0) / n, e = Math.min(x, 1 - x, y, 1 - y) * 14 + (a[i] - .5) * 2, v = 38 + a[i] * 34; return [v, v, v * 1.02, 215 * Math.max(0, Math.min(1, e))]; }); return tex(c, true, false); }
export function hole() { const n = 256, a = tileNoise(n, [6, 18, 60], 14); const [c] = fill(n, i => { const x = (i % n) / n - .5, y = (i / n | 0) / n - .5, r = Math.hypot(x, y) * 2 + (a[i] - .5) * .5, q = Math.max(0, Math.min(1, (.88 - r) * 7)), v = r < .55 ? 92 + a[i] * 50 : 34 + a[i] * 30; return [v * 1.08, v * .97, v * .8, 235 * q]; }); return tex(c, true, false); }
export function manhole() { const [c, x] = cv(256); x.fillStyle = '#4a4642'; x.beginPath(); x.arc(128, 128, 120, 0, 7); x.fill(); x.fillStyle = '#2c2a28'; x.beginPath(); x.arc(128, 128, 98, 0, 7); x.fill(); x.fillStyle = '#5d5751'; for (let i = 0; i < 9; i++) for (let j = 0; j < 9; j++) if (Math.hypot(i - 4, j - 4) < 4.3) x.fillRect(38 + i * 20, 38 + j * 20, 12, 12); return tex(c, true, false); }
export function leaves() {
  const n = 512, [c, x] = cv(n), R = rng(21); x.clearRect(0, 0, n, n);
  x.strokeStyle = '#4b3b28'; for (let k = 0; k < 16; k++) { x.lineWidth = 2 + R() * 3; x.beginPath(); x.moveTo(256, 300); x.quadraticCurveTo(256 + (R() - .5) * 200, 256 + (R() - .5) * 200, 256 + (R() - .5) * 420, 250 + (R() - .5) * 420); x.stroke(); }
  for (let k = 0; k < 900; k++) { const a = R() * 6.3, r = Math.sqrt(R()) * 236 * (.78 + .22 * Math.sin(a * 5 + 1)), X = 256 + Math.cos(a) * r, Y = 256 + Math.sin(a) * r, s = 11 + R() * 13, v = .62 + .5 * (1 - Y / n) + (R() - .5) * .45; x.fillStyle = `rgb(${70 * v + 14 | 0},${104 * v + 14 | 0},${34 * v + 6 | 0})`; x.save(); x.translate(X, Y); x.rotate(R() * 6.3); x.beginPath(); x.ellipse(0, 0, s, s * .42, 0, 0, 7); x.fill(); x.restore(); }
  return tex(c, true, false);
}
// facade tile = 12.8 x 12.8 m, 4 bays x 4 floors; returns colour, normal, emissive (night windows), roughness
export function facade(kind, seed) {
  const n = 1024, u = n / 4, [c, x] = cv(n), [hc, h] = cv(n), [ec, e] = cv(n), [rc, r] = cv(n), R = rng(seed), P = [x, h, e, r];
  const rect = (cols, X, Y, W, H) => P.forEach((p, i) => { if (cols[i] != null) { p.fillStyle = cols[i]; p.fillRect(X, Y, W, H); } });
  const lit = () => { const q = R(); return q < (kind === 'glass' || kind === 'biz' ? .74 : .6) ? '#000' : ['#ffca7a', '#ffe2ad', '#dfeaff', '#ffb95e'][R() * 4 | 0]; };
  const glassy = (X, Y, W, H, base) => { const g = x.createLinearGradient(X, Y, X + W * .4, Y + H); g.addColorStop(0, base[0]); g.addColorStop(1, base[1]); rect([g, '#383838', lit(), 'rgb(0,28,0)'], X, Y, W, H); };
  if (kind === 'glass' || kind === 'biz') {
    const C = kind === 'biz' ? [['#4b8d97', '#2b6674'], ['#44828e', '#275d6b'], ['#5597a0', '#33707c']] : [['#5d8093', '#33505f'], ['#547688', '#2b4757'], ['#6b8e9e', '#3a5866']];
    rect(['#1c2b30', '#ddd', '#000', 'rgb(0,90,0)'], 0, 0, n, n); const W = kind === 'biz' ? 128 : 128, H = 128;
    for (let j = 0; j < 8; j++) for (let i = 0; i < 8; i++) { glassy(i * W + 4, j * H + 4, W - 8, H - 8, C[R() * 3 | 0]); if (kind === 'biz' && R() < .05) rect(['#10181b', '#000', '#000', 'rgb(0,140,0)'], i * W + 10, j * H + 60, W - 20, H - 74); }
    if (kind === 'glass') for (let j = 0; j < 4; j++) rect(['#b9bcb8', '#fff', '#000', 'rgb(0,120,0)'], 0, j * u + u - 44, n, 44);
  } else if (kind === 'office') {
    rect(['#d2cbbd', '#ddd', '#000', 'rgb(0,210,0)'], 0, 0, n, n); for (let j = 0; j < 4; j++) { for (let i = 0; i < 4; i++) { rect(['#8d8779', '#555', '#000', null], i * u + 18, j * u + 62, u - 36, 128); for (let k = 0; k < 3; k++) glassy(i * u + 26 + k * 70, j * u + 68, 62, 116, ['#4c5f68', '#26353c']); } rect(['#aa8f76', '#fff', '#000', null], 0, j * u + 206, n, 22); }
  } else if (kind === 'shed') { for (let i = 0; i < 64; i++) rect([i % 2 ? '#8b8f91' : '#a6aaab', i % 2 ? '#444' : '#ccc', '#000', 'rgb(0,130,0)'], i * 16, 0, 16, n); }
  else {
    rect(['#efe6d6', '#ddd', '#000', 'rgb(0,225,0)'], 0, 0, n, n);
    for (let j = 0; j < 4; j++) for (let i = 0; i < 4; i++) {
      const X = i * u, Y = j * u, bal = kind === 'flat' && (i + (seed % 2)) % 2 === 0;
      if (bal) { rect(['#6d655b', '#333', '#000', null], X + 22, Y + 38, u - 44, 186); glassy(X + 52, Y + 58, 104, 150, ['#4a5458', '#20282b']); rect(['#6a4b33', '#444', '#000', null], X + 170, Y + 66, 44, 142); }
      else { glassy(X + 70, Y + 74, 116, 104, ['#56656b', '#273237']); P[0].strokeStyle = '#e9e4da'; P[0].lineWidth = 6; P[0].strokeRect(X + 70, Y + 74, 116, 104); rect(['#d6cbb8', '#fff', '#000', null], X + 56, Y + 58, 144, 14); x.strokeStyle = 'rgba(30,30,30,.85)'; x.lineWidth = 3; for (let k = 1; k < 7; k++) { x.beginPath(); x.moveTo(X + 70 + k * 16.6, Y + 74); x.lineTo(X + 70 + k * 16.6, Y + 178); x.stroke(); } if (R() < .4) rect(['#dcdcd8', '#fff', '#000', null], X + 92, Y + 186, 62, 40); }
      rect(['#d8ccb8', '#fff', '#000', null], X, Y + u - 14, u, 14);
    }
    for (let k = 0; k < 5; k++) rect(['#c9c2b4', '#fff', '#000', null], R() * n | 0, 0, 7, n);
  }
  if (kind !== 'biz' && kind !== 'glass') { const a = tileNoise(n, [3, 8, 24, 90], seed + 50), d = x.getImageData(0, 0, n, n); for (let i = 0; i < n * n; i++) { const y = (i / n | 0) % u / u, v = .78 + a[i] * .42 - (y < .12 ? (.12 - y) * 1.6 * a[i] : 0); for (let k = 0; k < 3; k++) d.data[i * 4 + k] *= v; } x.putImageData(d, 0, 0); for (let k = 0; k < 40; k++) { const X = R() * n, Y = (R() * 4 | 0) * u, l = 30 + R() * 120, g = x.createLinearGradient(0, Y, 0, Y + l); g.addColorStop(0, 'rgba(52,46,38,.34)'); g.addColorStop(1, 'rgba(52,46,38,0)'); x.fillStyle = g; x.fillRect(X, Y, 5 + R() * 24, l); } }
  return { map: tex(c), normalMap: normalMap(hOf(hc), n, kind === 'glass' || kind === 'biz' ? .8 : 1.6), emissiveMap: tex(ec), roughnessMap: tex(rc, false) };
}
export function wallTex() { const n = 512, [c, x] = cv(n), a = tileNoise(n, [4, 10, 40, 150], 31), R = rng(32); x.fillStyle = '#d9cdb6'; x.fillRect(0, 0, n, n); x.fillStyle = '#8f5a45'; x.fillRect(0, n * .8, n, n * .2); const d = x.getImageData(0, 0, n, n); for (let i = 0; i < n * n; i++) { const v = .62 + a[i] * .62, p = a[i] > .73; for (let k = 0; k < 3; k++) d.data[i * 4 + k] = p ? [140, 120, 100][k] * v : d.data[i * 4 + k] * v; } x.putImageData(d, 0, 0); return tex(c); }
const DV = '"Mukta","Noto Sans Devanagari",sans-serif';
export const SHOPS = [['Shree Ganesh Sweets', 'श्री गणेश स्वीट्स', '#b3261e', '#ffe9a8'], ['Sahyadri Medical', 'सह्याद्री मेडिकल', '#0b6b45', '#fff'], ['Amrut Tea House', 'अमृत चहा', '#7a3b12', '#ffe2b0'], ['Vada Pav Katta', 'वडापाव कट्टा', '#e0a100', '#5b1206'], ['Deccan Salon', 'डेक्कन सलून', '#22252b', '#f3d9a4'], ['Mobile Point', 'मोबाईल पॉइंट', '#1649a0', '#fff'], ['Sai Hardware', 'साई हार्डवेअर', '#a3410e', '#fff'], ['Pustak Ghar', 'पुस्तक घर', '#5a2a6d', '#fff'], ['Nandini Kirana', 'नंदिनी किराणा', '#146a7a', '#fff3c4'], ['Misal Junction', 'मिसळ जंक्शन', '#c8371b', '#fff'], ['Orchid Cafe', 'ऑर्किड कॅफे', '#2d3a2c', '#e9e2c8'], ['Shivneri Opticals', 'शिवनेरी ऑप्टिकल्स', '#e8e4da', '#123c78'], ['Pawna Bakery', 'पवना बेकरी', '#f0c14b', '#42210b'], ['Mula Fitness', 'मुळा फिटनेस', '#17181a', '#ff5a36'], ['Rajgad Textiles', 'राजगड टेक्स्टाईल्स', '#7b1034', '#ffd9a0'], ['Krishna Dairy', 'कृष्णा डेअरी', '#e9f1f6', '#0d4f8b']];
export function signs() { const [c, x] = cv(2048, 1024); SHOPS.forEach(([a, m, bg, fg], i) => { const X = (i % 4) * 512, Y = (i / 4 | 0) * 256; x.fillStyle = bg; x.fillRect(X, Y, 512, 256); x.strokeStyle = fg; x.lineWidth = 5; x.globalAlpha = .55; x.strokeRect(X + 12, Y + 12, 488, 232); x.globalAlpha = 1; x.fillStyle = fg; x.textAlign = 'center'; x.font = `600 84px ${DV}`; fit(x, m, X + 256, Y + 118, 456); x.font = `600 58px ${DV}`; fit(x, a, X + 256, Y + 204, 440); }); return tex(c, true, false); }
export const fit = (x, s, X, Y, w) => { const m = x.measureText(s).width, k = Math.min(1, w / m); x.save(); x.translate(X, Y); x.scale(k, k); x.fillText(s, 0, 0); x.restore(); };
export function shopfront() { // 2 x 2 cells: shutter, glass display, open shop, half shutter
  const n = 1024, [c, x] = cv(n), [ec, e] = cv(n), R = rng(41); e.fillRect(0, 0, n, n);
  for (let i = 0; i < 4; i++) { const X = (i % 2) * 512, Y = (i / 2 | 0) * 512; x.fillStyle = '#80786c'; x.fillRect(X, Y, 512, 512); const sh = (h) => { for (let k = 0; k < h / 14; k++) { x.fillStyle = k % 2 ? '#7d8285' : '#a2a7a9'; x.fillRect(X + 26, Y + 20 + k * 14, 460, 14); } };
    if (i === 0) sh(476); else { const g = x.createLinearGradient(0, Y, 0, Y + 512); g.addColorStop(0, '#5a4a36'); g.addColorStop(1, '#2a221a'); x.fillStyle = g; x.fillRect(X + 26, Y + 20, 460, 476); e.fillStyle = '#c98f4a'; e.fillRect(X + 26, Y + 20, 460, 476); for (let k = 0; k < 150; k++) { const a = X + 34 + R() * 430, b = Y + 80 + (R() * 6 | 0) * 62; x.fillStyle = `hsl(${R() * 360},${15 + R() * 30}%,${22 + R() * 30}%)`; x.fillRect(a, b, 10 + R() * 24, 22 + R() * 30); } for (let k = 1; k < 7; k++) { x.fillStyle = '#6b5a44'; x.fillRect(X + 26, Y + 50 + k * 62, 460, 5); } x.fillStyle = '#5b4632'; x.fillRect(X + 60, Y + 380, 380, 116); if (i === 1) { x.fillStyle = 'rgba(150,185,195,.35)'; x.fillRect(X + 26, Y + 20, 460, 476); x.strokeStyle = '#c9ccc9'; x.lineWidth = 8; for (let k = 0; k < 3; k++) x.strokeRect(X + 26 + k * 153, Y + 20, 153, 476); } if (i === 3) sh(170); } }
  return { map: tex(c, true, false), emissiveMap: tex(ec, true, false) };
}
export function board(lines, w, h, bg, fg, border = true, S = 128) { const [c, x] = cv(w * S, h * S); x.fillStyle = bg; x.fillRect(0, 0, c.width, c.height); if (border) { x.strokeStyle = fg; x.lineWidth = S * .05; x.strokeRect(S * .08, S * .08, c.width - S * .16, c.height - S * .16); } x.fillStyle = fg; x.textAlign = 'center'; const L = lines.length; lines.forEach((l, i) => { const z = (l[1] || 1) * c.height / (L + .5) * .72; x.font = `600 ${z}px ${DV}`; fit(x, l[0], c.width / 2, c.height * (i + .5) / L * .92 + c.height * .04 + z * .34, c.width * .86); }); return tex(c, true, false); }
export function glow() { const [c, x] = cv(128), g = x.createRadialGradient(64, 64, 0, 64, 64, 64); g.addColorStop(0, 'rgba(255,255,255,1)'); g.addColorStop(.25, 'rgba(255,255,255,.42)'); g.addColorStop(1, 'rgba(255,255,255,0)'); x.fillStyle = g; x.fillRect(0, 0, 128, 128); return tex(c, true, false); }
