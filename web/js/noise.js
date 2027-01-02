// Procedural noise: one small tiling texture made in code (three fractal patterns and one of Perlin noise), read by world position so stains never line up with texture tiles.
import * as T from 'three'; import { tileNoise, perlin, voronoi, rng } from './textures.js';
import { refl, REFL } from './reflect.js';
const N = 256, uN = { value: null };
export function noiseTex() {
  if (uN.value) return uN; const c = [[[4, 8, 16, 32, 64], 201], [[5, 11, 23, 47, 96], 202], [[32, 64, 128], 203], [[3, 7, 13, 29], 204, perlin]].map(([o, s, f = tileNoise]) => { const a = f(N, o, s); let lo = 1, hi = 0; for (const v of a) { lo = Math.min(lo, v); hi = Math.max(hi, v); } return a.map(v => (v - lo) / (hi - lo)); }), d = new Uint8Array(N * N * 4);
  for (let i = 0; i < N * N; i++) for (let k = 0; k < 4; k++) d[i * 4 + k] = c[k][i] * 255; const t = new T.DataTexture(d, N, N); t.wrapS = t.wrapT = T.RepeatWrapping; t.magFilter = T.LinearFilter; t.minFilter = T.LinearMipmapLinearFilter; t.generateMipmaps = true; t.anisotropy = 1; t.needsUpdate = true; uN.value = t; return uN;
}
// Detail normal maps: an array of 1024-pixel tiling layers, each with its own mip chain, made from height fields in millimetres.
// RG: slope along u and v (128 = flat, 255 = a slope of 1.5). B: darkening in grooves. Layers: 0 tyre tread, 1 tyre sidewall, 2 stitched leather, 3 lamp lens, 4 cement plaster, 5 cast concrete.
const uA = { value: null }, S = 1024, ss = (a, b, v) => { v = Math.max(0, Math.min(1, (v - a) / (b - a))); return v * v * (3 - 2 * v); };
export function surfTex() {
  if (uA.value) return uA; const d = new Uint8Array(S * S * 4 * 6).fill(255), pores = tileNoise(S, [110, 230, 420], 701), wide = tileNoise(S, [4, 9, 22, 50], 702);
  const layer = (k, mmU, mmV, f) => { const h = new Float32Array(S * S); let o = k * S * S * 4; for (let y = 0, i = 0; y < S; y++) for (let x = 0; x < S; x++, i++) { const r = f(x / S, y / S, i); h[i] = r[0]; d[o + i * 4 + 2] = Math.max(0, Math.min(1, r[1])) * 255; }
    const a = S / mmU / 2 / 1.5 * 127, b = S / mmV / 2 / 1.5 * 127, c = v => v < 1 ? 1 : v > 255 ? 255 : v; for (let y = 0, i = 0; y < S; y++) { const n = ((y + 1) % S) * S, p = ((y + S - 1) % S) * S; for (let x = 0; x < S; x++, i++, o += 4) { d[o] = c(128 + (h[y * S + (x + 1) % S] - h[y * S + (x + S - 1) % S]) * a); d[o + 1] = c(128 + (h[n + x] - h[p + x]) * b); } } };
  layer(0, 108, 190, (u, v, i) => { const x = v * 2 - 1, t = Math.abs(x), p = u * 4, fr = q => Math.abs(q - Math.floor(q) - .5), a = fr(p + t * 1.1 + (x > 0 ? .5 : 0)), b = fr(p * 2 + t * 2.6), rib = ss(.035, .055, Math.abs(t - .30)) * ss(.035, .055, Math.abs(t - .03)), side = t < .84 ? 1 - ss(.09, .05, a) * ss(.22, .32, t) : 1 - .5 * ss(.20, .10, a) * (1 - ss(.93, .98, t)), sipe = t < .84 ? 1 - .35 * ss(.05, .025, b) : 1, g = Math.min(rib, side, sipe); return [g * 5 + pores[i] * .25, .22 + .78 * g]; });
  const lc = document.createElement('canvas'); lc.width = lc.height = S; const q = lc.getContext('2d', { willReadFrequently: true }); q.fillStyle = '#fff'; q.font = '700 200px Mukta, sans-serif'; q.textAlign = 'center'; q.textBaseline = 'middle'; q.filter = 'blur(2px)'; q.save(); q.translate(S / 2, S * .52); q.scale(-1, 1); q.fillText('SAHYADRI', 0, 0, S * .74); q.restore(); const lt = q.getImageData(0, 0, S, S).data;
  layer(1, 320, 125, (u, v, i) => { const ring = c => ss(.014, .004, Math.abs(v - c)), serr = ss(.70, .72, v) * ss(.86, .84, v) * (.5 + .5 * Math.sin(u * 160 * Math.PI)), h = ring(.10) * 1.6 + ring(.15) * 1 + ring(.68) * .9 + ring(.88) * 1.2 + lt[i * 4 + 3] / 255 * .9 + serr * .8; return [h + pores[i] * .18, .86 + .14 * Math.min(1, h)]; });
  const [cell] = voronoi(S, 190, 703); layer(2, 500, 500, (u, v, i) => { const x = Math.abs(((u * 4) % 1) - .5) * 125, s = Math.abs(x - 5), y = Math.abs(((v * 84) % 1) - .5), puff = Math.sin(Math.min(1, x / 62) * Math.PI / 2), st = ss(1.1, .5, s) * ss(.42, .30, y); return [puff * 5 - ss(1.6, .3, x) * 2 + Math.min(.35, cell[i] * 1.2) * .9 + st * .9, (.55 + .45 * ss(.2, 2.4, x)) * (1 + st * .1) * (.9 + .1 * ss(0, .3, cell[i]))]; });
  layer(3, 100, 100, (u, v) => [Math.abs(Math.sin(u * 12 * Math.PI)) * 2.1 + ss(.05, .02, Math.abs(((v * 4) % 1) - .5)) * .7, 1]);
  const sweep = perlin(S, [5, 11, 23, 60], 704), pit = tileNoise(S, [60, 140], 705); layer(4, 1600, 1600, (u, v, i) => [wide[i] * 7 + Math.sin((sweep[i] * 9 + wide[i] * 3) * Math.PI) * .7 + pores[i] * 2.2 - ss(.74, .84, pit[i]) * 3, 1 - ss(.72, .86, pit[i]) * .25]);
  layer(5, 2400, 2400, (u, v, i) => { const y = v * 8, e = Math.abs(y % 1 - .5), b = Math.floor(y), hx = Math.abs(((u * 4) % 1) - .5) * 600, hy = (((v * 2) % 1) - .25) * 1200, r = Math.hypot(hx, hy); return [(b * 37 % 5) * .5 - ss(.485, .498, e) * 3 + wide[i] * 5 + pores[i] * 2 - ss(.68, .78, pit[i]) * 5 - ss(14, 9, r) * 6, 1 - ss(.68, .8, pit[i]) * .3 - ss(14, 9, r) * .4]; });
  const t = new T.DataArrayTexture(d, S, S, 6); t.wrapS = t.wrapT = T.RepeatWrapping; t.magFilter = T.LinearFilter; t.minFilter = T.LinearMipmapLinearFilter; t.generateMipmaps = true; t.anisotropy = 4; t.needsUpdate = true; uA.value = t; return uA;
}
// Shader helpers. tilt: tangent-space slopes -> bent normal; the tangent frame comes from the screen derivatives of the pattern's own coordinates, so no stored tangents are needed and mirrored parts stay right.
// bump: the same for a height in metres worked out in the shader, faded out with distance.
const TILT = `vec3 tilt(vec3 n,vec2 a,vec2 b,vec2 s){vec3 p=dFdx(-vViewPosition),q=dFdy(-vViewPosition),u=cross(q,n),v=cross(n,p),t=u*a.x+v*b.x,w=u*a.y+v*b.y;float d=dot(p,u)<0.?-1.:1.;return normalize(n-d*(t*(s.x/max(length(t),1e-12))+w*(s.y/max(length(w),1e-12))));}`, SL = '.xy-.50196)*3.01';
export const BUMP = 'vec3 bump(vec3 n,float h){vec3 p=dFdx(-vViewPosition),q=dFdy(-vViewPosition),u=cross(q,n),v=cross(n,p);float d=dot(p,u);vec3 g=(u*dFdx(h)+v*dFdy(h))*(d<0.?-1.:1.)/max(abs(d),1e-10);float l=length(g);return normalize(n-g*min(1.,.6/max(l,1e-6))*smoothstep(45.,12.,vViewPosition.z));}';
const hook = (m, key, vs, head, body, extra, bump) => {          // runs after whatever shader patch the material already has
  const before = m.onBeforeCompile, k0 = Object.hasOwn(m, 'customProgramCacheKey') ? m.customProgramCacheKey() : before.toString();
  m.onBeforeCompile = (s, r) => { before.call(m, s, r); s.uniforms.uN = noiseTex(); Object.assign(s.uniforms, extra); s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 nP,nD;').replace('#include <begin_vertex>', '#include <begin_vertex>\n' + vs); s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 nP,nD;uniform sampler2D uN;' + head).replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\n' + body); if (bump) s.fragmentShader = s.fragmentShader.replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>\n' + bump); };
  m.customProgramCacheKey = () => key + k0; return m;
};
const WORLD = `mat4 nM=modelMatrix;
#ifdef USE_INSTANCING
nM=modelMatrix*instanceMatrix;
#endif
nP=(nM*vec4(position,1.)).xyz;nD=mat3(nM)*normal;`;
// walls, roofs, kerbs, posts: blotches, fine grain, rain streaks, splashed dirt near the ground, uneven sheen
export const cfg = { lite: false };      // low quality at load: walls stay plain
export const weather = (m, k = 1) => cfg.lite ? m : hook(m, k < 1 ? 'weather-' : 'weather', WORLD, 'uniform float uK;uniform sampler2D uF;uniform highp sampler2DArray uA;', `{vec3 g=normalize(nD);bool up=abs(g.y)>.7;vec2 q=up?nP.xz:vec2(abs(g.x)>abs(g.z)?nP.z:nP.x+57.,nP.y);
vec4 bg=texture2D(uN,q*.043);float big=bg.r,fin=texture2D(uN,q*.47).b,run=up?0.:smoothstep(.48,.80,texture2D(uN,vec2(q.x*.31,q.y*.017+big*.02)).g),low=up?0.:smoothstep(1.3,.05,nP.y+(big-.5)*1.5);
float d=uK*min(.7,run*.5+low*.5*(.5+fin)+smoothstep(.52,.85,big)*(up?.45:.26));diffuseColor.rgb*=1.+uK*((big-.5)*.42+(fin-.5)*.3);if(nP.y<.22){float w=texture2D(uN,nP.xz*.83+nP.y).b*.6+texture2D(uN,nP.xz*.19).r*.4;diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.17,.16,.145)*(.7+.6*fin),uK*smoothstep(.53,.66,w)*.8);}diffuseColor.rgb=mix(diffuseColor.rgb,diffuseColor.rgb*vec3(.52,.44,.35)+vec3(.018,.014,.01),d);roughnessFactor=clamp(roughnessFactor+uK*((big-.5)*.3+d*.25),.04,1.);
if(uK>.9&&roughnessFactor>.55&&metalness<.1){vec2 z=bg.ag;float cr=smoothstep(.56,.70,z.x);if(cr>0.)cr*=1.-smoothstep(.01,.055,texture2D(uF,q*.27+(big-.5)*.02).a);diffuseColor.rgb*=1.-.55*cr;diffuseColor.rgb=mix(diffuseColor.rgb,diffuseColor.rgb*vec3(.50,.56,.42),low*smoothstep(.5,.75,z.y)*.6);}}`, { uK: { value: k }, uA: surfTex(), uF: cellTex() }, k < 1 ? '' : `{vec3 g=normalize(nD);bool up=abs(g.y)>.7,ex=abs(g.x)>abs(g.z);vec2 q=up?nP.xz:vec2(ex?nP.z:nP.x+57.,nP.y),s;float cs=nP.y<.3?1.:0.;vec2 a=(texture(uA,vec3(q*mix(.625,.417,cs),4.+cs))${SL},b=(texture(uA,vec3(q.yx*2.9+.37,4.))${SL};s=(a*.55+b*.30)*uK*smoothstep(.25,.6,roughnessFactor);
normal=normalize(normal-faceDirection*mat3(viewMatrix)*(up?vec3(s.x,0.,s.y):ex?vec3(0.,s.y,s.x):vec3(s.x,s.y,0.)));}`);
// tree trunks: vertical bark ridges with paler lichen
export const bark = m => hook(m, 'bark', `nP=(instanceMatrix*vec4(position,1.)).xyz;nD=mat3(instanceMatrix)*normal;`, '', `{vec3 g=abs(normalize(nD));vec2 a=vec2(nP.z*1.1,nP.y*.13),b=vec2(nP.x*1.1,nP.y*.13);float w=smoothstep(.35,.65,g.x/(g.x+g.z+1e-4)),r=mix(texture2D(uN,b).b,texture2D(uN,a).b,w),l=mix(texture2D(uN,b*.6+.37).r,texture2D(uN,a*.6+.37).r,w);
diffuseColor.rgb*=.42+1.15*smoothstep(.22,.74,r);diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.30,.29,.23),smoothstep(.6,.85,l)*.55);}`, {}, `{vec3 g=normalize(nD);bool ex=abs(g.x)>abs(g.z);vec2 c=vec2((ex?nP.z:nP.x)*1.1,nP.y*.13);float s=(texture2D(uN,c+vec2(.008,0.)).b-texture2D(uN,c-vec2(.008,0.)).b)*1.5;normal=normalize(normal-mat3(viewMatrix)*(ex?vec3(0.,0.,s):vec3(s,0.,0.)));}`);
// Second packed texture. RG: a random tilt for each small Voronoi cell (metal flakes in paint, grain in plastic). B: hairline scratches. A: edges of large Perlin-warped Voronoi cells (cracks).
const uF = { value: null };
export function cellTex() {
  if (uF.value) return uF; const n = 512, [, id] = voronoi(n, 200, 301), [edge] = voronoi(n, 7, 302, perlin(n, [7, 16, 40, 96], 303), 1.1), R = rng(304), d = new Uint8Array(n * n * 4), sc = new Float32Array(n * n), h = (i, k) => { const v = Math.sin(i * 12.9898 + k * 78.233) * 43758.5453; return v - Math.floor(v); };
  for (let k = 0; k < 150; k++) { let x = R() * n, y = R() * n, t = R() < .7 ? (R() - .5) * .7 : R() * 6.3; const L = 20 + R() * R() * 170, v = .3 + R() * .7, b = (R() - .5) * .006; for (let i = 0; i < L; i++) { t += b; x += Math.cos(t); y += Math.sin(t); const o = ((Math.floor(y) % n + n) % n) * n + (Math.floor(x) % n + n) % n; sc[o] = Math.max(sc[o], v * Math.sin(Math.PI * i / L)); } }
  for (let i = 0; i < n * n; i++) { d[i * 4] = h(id[i], 1) * 255; d[i * 4 + 1] = h(id[i], 2) * 255; d[i * 4 + 2] = sc[i] * 255; d[i * 4 + 3] = Math.min(1, edge[i] * 2) * 255; }
  const t = new T.DataTexture(d, n, n); t.wrapS = t.wrapT = T.RepeatWrapping; t.magFilter = T.LinearFilter; t.minFilter = T.LinearMipmapLinearFilter; t.generateMipmaps = true; t.anisotropy = 4; t.needsUpdate = true; uF.value = t; return uF;
}
// Paint under its lacquer. The binder round the pigment has nearly the lacquer's own index (1.5), so the base coat loses its separate plastic-like gloss; what is left is pigment and metal. Seen edge-on the light crosses more pigment: the colour deepens. The light the old gloss film added is given back to the pigment, so the paint keeps its brightness.
const PAINT = `
#ifdef USE_CLEARCOAT
if(vPnt>.01){float nv=saturate(dot(normal,normalize(vViewPosition))),e=vPnt*.45*pow2(1.-nv);vec3 k=pow(max(diffuseColor.rgb,vec3(1e-3)),vec3(e))*(1.+.24*vPnt*(1.-max(diffuseColor.r,max(diffuseColor.g,diffuseColor.b))));material.diffuseColor*=k;material.diffuseContribution*=k;
material.specularColor*=1.-.75*vPnt;material.specularF90=mix(material.specularF90,mix(.25,1.,metalnessFactor),vPnt);material.specularColorBlended=mix(material.specularColor,diffuseColor.rgb*k,metalnessFactor);}
#endif`;
// Metal flakes: each cell of the noise is a tiny mirror with its own tilt and flashes only when it turns the sun to the eye. Scaled by the sunlight that reached the paint, so they go out in shadow.
const GLINT = `
#if NUM_DIR_LIGHTS > 0
if(vPnt*uDF.y>.01){vec3 H=normalize(directionalLights[0].direction+normalize(vViewPosition));float a=max(dot(normalize(normal+vec3(gA*1.1,0.)),H),0.),b=max(dot(normalize(normal+vec3(gB*.9,0.)),H),0.);reflectedLight.directSpecular+=(reflectedLight.directDiffuse+reflectedLight.directSpecular*.15)*vPnt*uDF.y*(pow(a,700.)*5.+pow(b,500.)*2.5);}
#endif`;
// Vehicles. The packed map (clear coat, roughness, metal) says what each spot is made of, so one shader serves paint, glass, plastic and rubber. `_det` comes from tools/vehicle_kit.py: baked occlusion, direction round the axle, place across the tread. `parts`: the map is a clean palette, so its faint metalness marks (seat, lens) can be read; on photo-textured bodies edge pixels would be mistaken for them. Everything is fixed to the body, and the fine patterns average out to nothing with distance.
export const finish = (m, { dirt = 1, flake = 1, parts = false } = {}) => {
  if (m.roughnessMap) m.metalnessMap = m.clearcoatMap = null;      // all three are one picture: read it once, and leave room for the reflections (many cards allow 16 textures)
  const before = m.onBeforeCompile, k0 = Object.hasOwn(m, 'customProgramCacheKey') ? m.customProgramCacheKey() : before.toString();
  m.onBeforeCompile = (s, r) => {
    before.call(m, s, r); const fine = !cfg.lite, rep = (a, b) => { s.fragmentShader = s.fragmentShader.replace(a, a + '\n' + b); }; Object.assign(s.uniforms, { uN: noiseTex(), uDF: { value: new T.Vector2(dirt, flake) } }); if (fine) { s.uniforms.uF = cellTex(); s.uniforms.uA = surfTex(); Object.assign(s.uniforms, refl); }
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec4 _det;varying vec4 vDet,nQ;varying vec3 nP;').replace('#include <begin_vertex>', `#include <begin_vertex>
nP=position;vDet=_det;nQ=vec4(normal,0.);
#ifdef USE_INSTANCING_COLOR
nQ.w=fract(dot(instanceColor,vec3(3.7,9.1,5.3)));
#endif`);
    rep('#include <common>', `varying vec4 vDet,nQ;varying vec3 nP;uniform sampler2D uN;${fine ? 'uniform sampler2D uF;uniform highp sampler2DArray uA;' + TILT : ''}uniform vec2 uDF;vec2 fT,sT,sA,sB,oP,gA,gB;float ccR,ccK,vPnt,ccM;`);
    if (fine) rep('#include <envmap_physical_pars_fragment>', REFL);
    rep('#include <metalnessmap_fragment>', `{vec3 g=abs(nQ.xyz);vec2 q=g.x>g.y&&g.x>g.z?nP.zy:g.y>g.z?nP.xz:nP.xy;vec3 orm=texture2D(roughnessMap,vRoughnessMapUv).rgb;metalnessFactor*=orm.b;ccM=orm.r;float ao=clamp(vDet.x,0.,1.),rg=orm.g,coat=step(.7,orm.r),pnt=coat*smoothstep(.15,.19,rg)*(1.-smoothstep(.40,.46,rg)),gls=coat*(1.-smoothstep(.09,.14,rg))*step(orm.b,.5),pls=(1.-coat)*smoothstep(.42,.5,rg)*(1.-smoothstep(.74,.78,rg))*step(orm.b,.3),rub=(1.-coat)*smoothstep(.80,.83,rg)*step(orm.b,.3);
vec4 big=texture2D(uN,q*.33+nQ.w);float low=smoothstep(.95,.1,nP.y+(big.a-.5)*.7);fT=sT=sA=sB=oP=gA=gB=vec2(0.);ccR=0.;
float d=uDF.x*clamp(low*.42*(.35+big.b)+smoothstep(.6,.95,big.r)*.10+(1.-ao)*(.10+.5*low)+g.y*step(0.,nQ.y)*.05*big.g,0.,.62)*(1.-gls*.7);
${fine ? `vec4 fin=texture2D(uF,q*1.25+nQ.w);vec2 f1=texture2D(uF,q*mix(9.,5.,pnt)).rg-.5,f2=fin.rg-.5;
float fl=pnt*uDF.y,sc=fin.b*smoothstep(.46,.70,big.a)*(pnt+.6*pls+.25*gls);
gA=f1;gB=texture2D(uF,q*2.3+.31).rg-.5;fT=fl*(f1*.10+gB*.06)+pls*(f1*.30+f2*.10);diffuseColor.rgb*=1.+fl*(f1.x*.12+gB.y*.08)+pls*(f1.y*.16+(big.r-.5)*.16);metalnessFactor=clamp(metalnessFactor+fl*max(0.,f1.y)*.5,0.,1.);
diffuseColor.rgb+=sc*.055;roughnessFactor=mix(roughnessFactor,clamp(rg,.20,.35)+(big.r-.5)*.06,pnt);roughnessFactor+=pls*(big.g-.5)*.18+sc*.15;
float sm=gls*smoothstep(.48,.80,big.a*.65+big.g*.35);ccR=pnt*big.r*.03+sc*.30+sm*.16;roughnessFactor+=sm*.14;diffuseColor.rgb+=sm*vec3(.010,.011,.011);
vec2 ax=vDet.yz*2.-1.;float ll=dot(ax,ax);if(rub>.5&&ll>.2){float x=vDet.w*2.-1.,l=sqrt(ll),p=atan(ax.y,ax.x);vec2 jx=dFdx(ax),jy=dFdy(ax);float ux=(ax.x*jx.y-ax.y*jx.x)/ll,uy=(ax.x*jy.y-ax.y*jy.x)/ll;
float tr=smoothstep(.955,.975,l),wx=dFdx(vDet.w),wy=dFdy(vDet.w),lx=dFdx(l)*2.,ly=dFdy(l)*2.;vec4 k;
if(tr>.5){sA=vec2(ux*2.8648,wx);sB=vec2(uy*2.8648,wy);k=textureGrad(uA,vec3(p*2.8648,vDet.w,0.),sA,sB);}else{sA=vec2(ux*.95493,lx);sB=vec2(uy*.95493,ly);k=textureGrad(uA,vec3(p*.95493,l*2.-1.,1.),sA,sB);}
sT=(k${SL}*.75;diffuseColor.rgb*=k.b*(.85+.5*big.b);d*=.55+.45*k.b;roughnessFactor=clamp(roughnessFactor+(big.g-.5)*.2,.6,1.);}
${parts ? `float id=step(.015,orm.b)*step(orm.b,.075),sea=id*(1.-coat)*step(.5,rg)*step(rg,.68),len=id*coat*step(rg,.14);if(sea+len>.5){sA=dFdx(q);sB=dFdy(q);vec2 m=q*(sea>.5?2.:10.);vec4 k=texture(uA,vec3(m,sea>.5?2.:3.));sT=(k${SL}*(sea>.5?.8:.55);diffuseColor.rgb*=k.b;metalnessFactor=0.;}` : ''}
oP=pnt*(texture(uA,vec3(q*3.1,4.),3.)${SL}*.05;` : ''}
diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.30,.245,.185),d)*mix(.55,1.,ao);roughnessFactor=clamp(roughnessFactor+d*.7,.04,1.);metalnessFactor*=1.-d;ccR+=d*.55;ccK=1.-.85*d;vPnt=pnt*(1.-d);}`);
    rep('#include <normal_fragment_maps>', `vec3 ccN=normal;${fine ? 'if(dot(sT,sT)>1e-6){normal=tilt(normal,sA,sB,sT);ccN=normal;}' : ''}normal=normalize(normal+vec3(fT,0.));`);
    rep('#include <clearcoat_normal_fragment_begin>', '#ifdef USE_CLEARCOAT\nclearcoatNormal=normalize(ccN+vec3(oP,0.));\n#endif');      // shut lines, lamps and grille show in the lacquer too, over a trace of orange peel
    rep('#include <lights_physical_fragment>', '#ifdef USE_CLEARCOAT\nmaterial.clearcoatRoughness=clamp(material.clearcoatRoughness+ccR,.02,1.);material.clearcoat*=ccM*ccK;\n#endif' + PAINT);
    if (fine) { rep('#include <lights_fragment_maps>', `{vec3 P=-vViewPosition*mat3(viewMatrix)+cameraPosition;radiance=mix(radiance,street(P,geometryViewDir,geometryNormal,material.roughness),pK.y*.6);
#ifdef USE_CLEARCOAT
clearcoatRadiance=mix(clearcoatRadiance,street(P,geometryViewDir,geometryClearcoatNormal,material.clearcoatRoughness),pK.y);
#endif
}`); rep('#include <lights_fragment_end>', GLINT); }
    rep('#include <aomap_fragment>', 'float vA=clamp(vDet.x,0.,1.);reflectedLight.indirectDiffuse*=vA;reflectedLight.indirectSpecular*=mix(.25,1.,vA);\n#ifdef USE_CLEARCOAT\nclearcoatSpecularIndirect*=mix(.25,1.,vA);\n#endif');
  }; m.customProgramCacheKey = () => 'finish' + cfg.lite + parts + k0; return m;
};
// cockpit plastics and lining: fine grain and uneven sheen; `hide` is stitched leather for the seats
export const grain = (m, k = 1, hide = false) => { const A = hide && !cfg.lite; return hook(m, 'grain' + A + cfg.lite, 'nP=position;nD=normal;', 'uniform float uK;uniform sampler2D uF;vec2 gT;' + (A ? 'uniform highp sampler2DArray uA;vec2 gQ,gS;' + TILT : ''), `{vec3 g=abs(nD);vec2 q=g.x>g.y&&g.x>g.z?nP.zy:g.y>g.z?nP.xz:nP.xy;vec4 b=texture2D(uN,q*1.7);gT=(texture2D(uF,q*6.).rg-.5)*${A ? '.05' : '.20'}*uK;${A ? `gQ=q;vec4 k=texture(uA,vec3(q*2.,2.));gS=(k${SL};diffuseColor.rgb*=mix(.6,1.,k.b);` : ''}diffuseColor.rgb*=1.+uK*((b.r-.5)*.16+gT.x*.5);roughnessFactor=clamp(roughnessFactor+uK*(b.a-.5)*.22${A ? '-.28' : ''},.05,1.);}`, { uK: { value: k }, uF: cellTex(), ...(A ? { uA: surfTex() } : {}) }, (A ? 'normal=tilt(normal,dFdx(gQ),dFdy(gQ),gS*.8);' : '') + 'normal=normalize(normal+vec3(gT,0.));'); };
// foliage: drifts of yellower and deeper green over tens of metres and within each crown, dust on the low leaves
export const leafy = m => { if (cfg.lite) return m; const was = m.onBeforeCompile; m.onBeforeCompile = (s, r) => { was.call(m, s, r); s.vertexShader = 'uniform sampler2D uN;\n' + s.vertexShader; }; return hook(m, 'leafy', WORLD + `{float a=textureLod(uN,nP.xz*.013,0.).a,c=textureLod(uN,vec2(nP.x+nP.z,nP.y)*.11,1.).r;nD=mix(vec3(.80,.95,.92),vec3(1.24,1.06,.70),smoothstep(.25,.75,a*.6+c*.4))*(.82+.36*c);nP.x=.22*smoothstep(4.5,2.,nP.y)*a;}`, '', 'diffuseColor.rgb=mix(diffuseColor.rgb*nD,vec3(.20,.19,.12),nP.x);', {}); };
