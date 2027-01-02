// Procedural noise: one small tiling texture made in code (three fractal patterns and one of Perlin noise), read by world position so stains never line up with texture tiles.
import * as T from 'three'; import { tileNoise, perlin, voronoi, rng } from './textures.js';
const N = 256, uN = { value: null }, uB = { value: null };
export function noiseTex() {
  if (uN.value) return uN; const c = [[[4, 8, 16, 32, 64], 201], [[5, 11, 23, 47, 96], 202], [[32, 64, 128], 203], [[3, 7, 13, 29], 204, perlin]].map(([o, s, f = tileNoise]) => { const a = f(N, o, s); let lo = 1, hi = 0; for (const v of a) { lo = Math.min(lo, v); hi = Math.max(hi, v); } return a.map(v => (v - lo) / (hi - lo)); }), d = new Uint8Array(N * N * 4);
  for (let i = 0; i < N * N; i++) for (let k = 0; k < 4; k++) d[i * 4 + k] = c[k][i] * 255; const t = new T.DataTexture(d, N, N); t.wrapS = t.wrapT = T.RepeatWrapping; t.magFilter = T.LinearFilter; t.minFilter = T.LinearMipmapLinearFilter; t.generateMipmaps = true; t.anisotropy = 1; t.needsUpdate = true; uN.value = t; return uN;
}
// a normal map with no home texture: slopes of fine noise along two world axes, so plain painted walls, concrete and kerbs catch the light unevenly
function grainTex() {
  if (uB.value) return uB; const a = tileNoise(N, [10, 24, 60, 128], 205), d = new Uint8Array(N * N * 4), q = v => Math.max(0, Math.min(255, 128 + v * 900));
  for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) { const o = (y * N + x) * 4; d[o] = q(a[y * N + (x + 1) % N] - a[y * N + (x + N - 1) % N]); d[o + 1] = q(a[((y + 1) % N) * N + x] - a[((y + N - 1) % N) * N + x]); d[o + 2] = d[o + 3] = 255; }
  const t = new T.DataTexture(d, N, N); t.wrapS = t.wrapT = T.RepeatWrapping; t.magFilter = T.LinearFilter; t.minFilter = T.LinearMipmapLinearFilter; t.generateMipmaps = true; t.needsUpdate = true; uB.value = t; return uB;
}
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
export const weather = (m, k = 1) => cfg.lite ? m : hook(m, k < 1 ? 'weather-' : 'weather', WORLD, 'uniform float uK;uniform sampler2D uB,uF;', `{vec3 g=normalize(nD);bool up=abs(g.y)>.7;vec2 q=up?nP.xz:vec2(abs(g.x)>abs(g.z)?nP.z:nP.x+57.,nP.y);
vec4 bg=texture2D(uN,q*.043);float big=bg.r,fin=texture2D(uN,q*.47).b,run=up?0.:smoothstep(.48,.80,texture2D(uN,vec2(q.x*.31,q.y*.017+big*.02)).g),low=up?0.:smoothstep(1.3,.05,nP.y+(big-.5)*1.5);
float d=uK*min(.7,run*.5+low*.5*(.5+fin)+smoothstep(.52,.85,big)*(up?.45:.26));diffuseColor.rgb*=1.+uK*((big-.5)*.42+(fin-.5)*.3);if(nP.y<.22){float w=texture2D(uN,nP.xz*.83+nP.y).b*.6+texture2D(uN,nP.xz*.19).r*.4;diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.17,.16,.145)*(.7+.6*fin),uK*smoothstep(.53,.66,w)*.8);}diffuseColor.rgb=mix(diffuseColor.rgb,diffuseColor.rgb*vec3(.52,.44,.35)+vec3(.018,.014,.01),d);roughnessFactor=clamp(roughnessFactor+uK*((big-.5)*.3+d*.25),.04,1.);
if(uK>.9&&roughnessFactor>.55&&metalness<.1){vec2 z=bg.ag;float cr=smoothstep(.56,.70,z.x);if(cr>0.)cr*=1.-smoothstep(.02,.10,texture2D(uF,q*.21+(big-.5)*.03).a);diffuseColor.rgb*=1.-.55*cr;diffuseColor.rgb=mix(diffuseColor.rgb,diffuseColor.rgb*vec3(.50,.56,.42),low*smoothstep(.5,.75,z.y)*.6);}}`, { uK: { value: k }, uB: grainTex(), uF: cellTex() }, k < 1 ? '' : `{vec3 g=normalize(nD);bool up=abs(g.y)>.7,ex=abs(g.x)>abs(g.z);vec2 q=up?nP.xz:vec2(ex?nP.z:nP.x+57.,nP.y),s=(texture2D(uB,q*.62).xy-.502)*.26;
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
// Vehicles. The packed map (clear coat, roughness, metal) says what each spot is made of, so one shader serves paint, glass, plastic and rubber. `_det` comes from tools/vehicle_kit.py: baked occlusion, direction round the axle, place across the tread. Everything is fixed to the body, and the fine patterns average out to nothing with distance.
export const finish = (m, { dirt = 1, flake = 1 } = {}) => {
  const before = m.onBeforeCompile, k0 = Object.hasOwn(m, 'customProgramCacheKey') ? m.customProgramCacheKey() : before.toString();
  m.onBeforeCompile = (s, r) => {
    before.call(m, s, r); const fine = !cfg.lite, rep = (a, b) => { s.fragmentShader = s.fragmentShader.replace(a, a + '\n' + b); }; Object.assign(s.uniforms, { uN: noiseTex(), uDF: { value: new T.Vector2(dirt, flake) } }); if (fine) s.uniforms.uF = cellTex();
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec4 _det;varying vec4 vDet,nQ;varying vec3 nP;').replace('#include <begin_vertex>', `#include <begin_vertex>
nP=position;vDet=_det;nQ=vec4(normal,0.);
#ifdef USE_INSTANCING_COLOR
nQ.w=fract(dot(instanceColor,vec3(3.7,9.1,5.3)));
#endif`);
    rep('#include <common>', `varying vec4 vDet,nQ;varying vec3 nP;uniform sampler2D uN;${fine ? 'uniform sampler2D uF;' : ''}uniform vec2 uDF;vec2 fT;float ccR,ccK;`);
    rep('#include <metalnessmap_fragment>', `{vec3 g=abs(nQ.xyz);vec2 q=g.x>g.y&&g.x>g.z?nP.zy:g.y>g.z?nP.xz:nP.xy;vec3 orm=texture2D(roughnessMap,vRoughnessMapUv).rgb;float ao=clamp(vDet.x,0.,1.),rg=orm.g,coat=step(.7,orm.r),pnt=coat*smoothstep(.15,.19,rg)*(1.-smoothstep(.40,.46,rg)),gls=coat*(1.-smoothstep(.09,.14,rg))*step(orm.b,.5),pls=(1.-coat)*smoothstep(.42,.5,rg)*(1.-smoothstep(.74,.78,rg))*step(orm.b,.3),rub=(1.-coat)*smoothstep(.80,.83,rg)*step(orm.b,.3);
vec4 big=texture2D(uN,q*.33+nQ.w);float low=smoothstep(.95,.1,nP.y+(big.a-.5)*.7);fT=vec2(0.);ccR=0.;
float d=uDF.x*clamp(low*.42*(.35+big.b)+smoothstep(.6,.95,big.r)*.10+(1.-ao)*(.10+.5*low)+g.y*step(0.,nQ.y)*.05*big.g,0.,.62)*(1.-gls*.7);
${fine ? `vec4 fin=texture2D(uF,q*1.25+nQ.w);vec2 f1=texture2D(uF,q*mix(9.,5.,pnt)).rg-.5,f2=fin.rg-.5;
float fl=pnt*uDF.y,sc=fin.b*smoothstep(.46,.70,big.a)*(pnt+.6*pls+.25*gls);
fT=fl*(f1*.30+f2*.14)+pls*(f1*.30+f2*.10);diffuseColor.rgb*=1.+fl*(f1.x*.30+f2.y*.15)+pls*(f1.y*.16+(big.r-.5)*.16);metalnessFactor=clamp(metalnessFactor+fl*max(0.,f1.y)*.5,0.,1.);
diffuseColor.rgb+=sc*.055;roughnessFactor+=pnt*(big.r-.5)*.08+pls*(big.g-.5)*.18+sc*.15;
float sm=gls*smoothstep(.48,.80,big.a*.65+big.g*.35);ccR=pnt*((big.r-.5)*.05+.01)+sc*.30+sm*.16;roughnessFactor+=sm*.14;diffuseColor.rgb+=sm*vec3(.010,.011,.011);
vec2 ax=vDet.yz*2.-1.;if(rub>.5&&dot(ax,ax)>.4){float x=vDet.w*2.-1.,t=abs(x),p=atan(ax.y,ax.x)*11.459,fade=1.-smoothstep(.25,1.1,length(fwidth(ax))*11.459);
float a1=abs(fract(p+t*1.1+step(0.,x)*.5)-.5),a2=abs(fract(p*2.+t*2.6)-.5),slit=t<.84?max(smoothstep(.09,.05,a1)*smoothstep(.22,.32,t),smoothstep(.09,.04,a2)*.55*(1.-smoothstep(.16,.24,t))):smoothstep(.20,.10,a1)*.30*(1.-smoothstep(.93,.98,t));
diffuseColor.rgb*=(1.-.82*slit*fade)*(.85+.5*big.b);d*=1.-.45*slit;roughnessFactor=clamp(roughnessFactor+(big.g-.5)*.2,.6,1.);}` : ''}
diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.30,.245,.185),d)*mix(.55,1.,ao);roughnessFactor=clamp(roughnessFactor+d*.7,.04,1.);metalnessFactor*=1.-d;ccR+=d*.55;ccK=1.-.85*d;}`);
    rep('#include <normal_fragment_maps>', 'normal=normalize(normal+vec3(fT,0.));');
    rep('#include <lights_physical_fragment>', '#ifdef USE_CLEARCOAT\nmaterial.clearcoatRoughness=clamp(material.clearcoatRoughness+ccR,.02,1.);material.clearcoat*=ccK;\n#endif');
    rep('#include <aomap_fragment>', 'float vA=clamp(vDet.x,0.,1.);reflectedLight.indirectDiffuse*=vA;reflectedLight.indirectSpecular*=mix(.25,1.,vA);\n#ifdef USE_CLEARCOAT\nclearcoatSpecularIndirect*=mix(.25,1.,vA);\n#endif');
  }; m.customProgramCacheKey = () => 'finish' + cfg.lite + k0; return m;
};
// cockpit plastics, leather and lining: fine grain and uneven sheen
export const grain = (m, k = 1) => hook(m, 'grain' + cfg.lite, 'nP=position;nD=normal;', 'uniform float uK;uniform sampler2D uF;vec2 gT;', `{vec3 g=abs(nD);vec2 q=g.x>g.y&&g.x>g.z?nP.zy:g.y>g.z?nP.xz:nP.xy;vec4 b=texture2D(uN,q*1.7);gT=(texture2D(uF,q*6.).rg-.5)*.20*uK;diffuseColor.rgb*=1.+uK*((b.r-.5)*.16+gT.x*.5);roughnessFactor=clamp(roughnessFactor+uK*(b.a-.5)*.22,.05,1.);}`, { uK: { value: k }, uF: cellTex() }, 'normal=normalize(normal+vec3(gT,0.));');
// foliage: drifts of yellower and deeper green over tens of metres and within each crown, dust on the low leaves
export const leafy = m => { if (cfg.lite) return m; const was = m.onBeforeCompile; m.onBeforeCompile = (s, r) => { was.call(m, s, r); s.vertexShader = 'uniform sampler2D uN;\n' + s.vertexShader; }; return hook(m, 'leafy', WORLD + `{float a=textureLod(uN,nP.xz*.013,0.).a,c=textureLod(uN,vec2(nP.x+nP.z,nP.y)*.11,1.).r;nD=mix(vec3(.80,.95,.92),vec3(1.24,1.06,.70),smoothstep(.25,.75,a*.6+c*.4))*(.82+.36*c);nP.x=.22*smoothstep(4.5,2.,nP.y)*a;}`, '', 'diffuseColor.rgb=mix(diffuseColor.rgb*nD,vec3(.20,.19,.12),nP.x);', {}); };
