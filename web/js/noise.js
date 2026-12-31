// Procedural noise: one small tiling texture made in code (four independent patterns), read by world position so stains never line up with texture tiles.
import * as T from 'three'; import { tileNoise } from './textures.js';
const N = 256, uN = { value: null };
export function noiseTex() {
  if (uN.value) return uN; const c = [[[4, 8, 16, 32, 64], 201], [[5, 11, 23, 47, 96], 202], [[32, 64, 128], 203], [[3, 7, 13, 29], 204]].map(([o, s]) => { const a = tileNoise(N, o, s); let lo = 1, hi = 0; for (const v of a) { lo = Math.min(lo, v); hi = Math.max(hi, v); } return a.map(v => (v - lo) / (hi - lo)); }), d = new Uint8Array(N * N * 4);
  for (let i = 0; i < N * N; i++) for (let k = 0; k < 4; k++) d[i * 4 + k] = c[k][i] * 255; const t = new T.DataTexture(d, N, N); t.wrapS = t.wrapT = T.RepeatWrapping; t.magFilter = T.LinearFilter; t.minFilter = T.LinearMipmapLinearFilter; t.generateMipmaps = true; t.anisotropy = 1; t.needsUpdate = true; uN.value = t; return uN;
}
const hook = (m, key, vs, head, body, extra) => {          // runs after whatever shader patch the material already has
  const before = m.onBeforeCompile, k0 = Object.hasOwn(m, 'customProgramCacheKey') ? m.customProgramCacheKey() : before.toString();
  m.onBeforeCompile = (s, r) => { before.call(m, s, r); s.uniforms.uN = noiseTex(); Object.assign(s.uniforms, extra); s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 nP,nD;').replace('#include <begin_vertex>', '#include <begin_vertex>\n' + vs); s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 nP,nD;uniform sampler2D uN;' + head).replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\n' + body); };
  m.customProgramCacheKey = () => key + k0; return m;
};
const WORLD = `mat4 nM=modelMatrix;
#ifdef USE_INSTANCING
nM=modelMatrix*instanceMatrix;
#endif
nP=(nM*vec4(position,1.)).xyz;nD=mat3(nM)*normal;`;
// walls, roofs, kerbs, posts: blotches, fine grain, rain streaks, splashed dirt near the ground, uneven sheen
export const cfg = { lite: false };      // low quality at load: walls stay plain
export const weather = (m, k = 1) => cfg.lite ? m : hook(m, 'weather', WORLD, 'uniform float uK;', `{vec3 g=normalize(nD);bool up=abs(g.y)>.7;vec2 q=up?nP.xz:vec2(abs(g.x)>abs(g.z)?nP.z:nP.x+57.,nP.y);
float big=texture2D(uN,q*.043).r,fin=texture2D(uN,q*.47).b,run=up?0.:smoothstep(.48,.80,texture2D(uN,vec2(q.x*.31,q.y*.017+big*.02)).g),low=up?0.:smoothstep(1.3,.05,nP.y+(big-.5)*1.5);
float d=uK*min(.7,run*.5+low*.5*(.5+fin)+smoothstep(.52,.85,big)*(up?.45:.26));diffuseColor.rgb*=1.+uK*((big-.5)*.42+(fin-.5)*.3);if(nP.y<.22){float w=texture2D(uN,nP.xz*.83+nP.y).b*.6+texture2D(uN,nP.xz*.19).r*.4;diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.17,.16,.145)*(.7+.6*fin),uK*smoothstep(.53,.66,w)*.8);}diffuseColor.rgb=mix(diffuseColor.rgb,diffuseColor.rgb*vec3(.52,.44,.35)+vec3(.018,.014,.01),d);roughnessFactor=clamp(roughnessFactor+uK*((big-.5)*.3+d*.25),.04,1.);}`, { uK: { value: k } });
// tree trunks: vertical bark ridges with paler lichen
export const bark = m => hook(m, 'bark', `nP=(instanceMatrix*vec4(position,1.)).xyz;nD=mat3(instanceMatrix)*normal;`, '', `{vec3 g=abs(normalize(nD));vec2 a=vec2(nP.z*1.1,nP.y*.13),b=vec2(nP.x*1.1,nP.y*.13);float w=smoothstep(.35,.65,g.x/(g.x+g.z+1e-4)),r=mix(texture2D(uN,b).b,texture2D(uN,a).b,w),l=mix(texture2D(uN,b*.6+.37).r,texture2D(uN,a*.6+.37).r,w);
diffuseColor.rgb*=.42+1.15*smoothstep(.22,.74,r);diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.30,.29,.23),smoothstep(.6,.85,l)*.55);}`);
// vehicles: road dust, heavier towards the sills and wheels; fixed to the body so it does not slide while driving
export const dust = (m, k = 1) => hook(m, 'dust', 'nP=position;nD=vec3(0.);\n#ifdef USE_INSTANCING_COLOR\nnD=vec3(fract(dot(instanceColor,vec3(3.7,9.1,5.3))));\n#endif', 'uniform float uK;', `{vec2 q=vec2(nP.z+nP.x*.8,nP.y)*.33+nD.x;float a=texture2D(uN,q).r,f=texture2D(uN,q*4.3).b,d=uK*clamp(smoothstep(.95,.12,nP.y+(a-.5)*.7)*.5*(.45+f)+smoothstep(.6,.95,a)*.14,0.,.6);diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.33,.265,.195),d);roughnessFactor=clamp(roughnessFactor+d*.75+uK*(a-.5)*.1,.04,1.);}`, { uK: { value: k } });
