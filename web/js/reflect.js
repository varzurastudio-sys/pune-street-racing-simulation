// Live reflections for the vehicles: the street as seen from the player's car, drawn into a small cube a face at a time. A finished cube fades in over the one before it while the next is drawn, so nothing pops.
// The shader corrects for the distance between cube and car (road plane, and walls about a street's half width away), so reflections slide along the panels as a vehicle moves.
import * as T from 'three';
const LAYER = 3, one = new T.CubeTexture([0, 1, 2, 3, 4, 5].map(() => { const t = new T.DataTexture(new Uint8Array([0, 0, 0, 255]), 1, 1); t.needsUpdate = true; return t; })); one.needsUpdate = true; one.isRenderTargetTexture = true;
export const refl = { pA: { value: one }, pB: { value: one }, pPA: { value: new T.Vector3 }, pPB: { value: new T.Vector3 }, pK: { value: new T.Vector4(0, 0, 256, 1) } };      // pK: fade from A to B, strength, size in pixels, brightness
export const REFL = `uniform samplerCube pA,pB;uniform vec3 pPA,pPB;uniform vec4 pK;
vec3 rDir(vec3 P,vec3 R,vec3 C){vec3 o=P-C;o.xz*=min(1.,6./max(length(o.xz),1e-3));float t=min(16./max(length(R.xz),.05),60.);if(R.y<-.01)t=min(t,max(P.y,.05)/-R.y);return o+R*t;}
vec3 street(vec3 P,vec3 V,vec3 n,float rough){vec3 r=reflect(-V,normalize(n));r=normalize(mix(r,n,pow4(rough)));r=transformDirectionByInverseViewMatrix(r,viewMatrix);float l=max(log2(max(rough*rough*pK.z*1.1,1.)),log2(max(length(fwidth(r))*pK.z*.45,1.)));
vec3 a=pK.x<.999?textureLod(pA,rDir(P,r,pPA),l).rgb:vec3(0.),b=pK.x>.001?textureLod(pB,rDir(P,r,pPB),l).rgb:vec3(0.);return min(mix(a,b,pK.x),vec3(12.))*pK.w;}`;
export class Reflections {
  constructor(renderer, scene, env) { this.r = renderer; this.scene = scene; this.env = env; this.cam = new T.CubeCamera(.4, 260, null); this.cam.layers.set(LAYER); this.cam.coordinateSystem = renderer.coordinateSystem; this.cam.updateCoordinateSystem(); this.step = 0; this.tick = 0; this.rt = []; }
  // everything standing still is reflected; vehicles, people and effects are not. Lights join so that materials compile once for both views
  include(root, skip) { const go = (o, on) => { on = on && !skip.includes(o); if (o.isLight || on && (o.isMesh || o.isLine) && !/_LOD|^Ground_/.test(o.name)) o.layers.enable(LAYER); for (const c of o.children) go(c, on); }; go(root, true); }
  // size in pixels, faces drawn each picture (may be a fraction); size 0 = off
  quality(size, faces) { this.faces = faces; for (const t of this.rt) t.dispose(); this.rt = size ? [0, 1, 2].map(() => new T.WebGLCubeRenderTarget(size, { type: T.HalfFloatType, generateMipmaps: true, minFilter: T.LinearMipmapLinearFilter, magFilter: T.LinearFilter })) : []; for (const t of this.rt) this.r.initRenderTarget(t);      // storage with all mip levels now: below they are only filled once per cube
    this.at = [new T.Vector3, new T.Vector3, new T.Vector3]; refl.pA.value = refl.pB.value = one; refl.pK.value.set(0, 0, size || 1, 1); this.step = 0; this.fresh = true; }
  reset() { this.fresh = true; }
  face(i) {
    const { r, env } = this, rt = r.getRenderTarget(), auto = r.shadowMap.autoUpdate, bake = env.u.bake.value; r.shadowMap.autoUpdate = false; env.u.bake.value = 1; const dome = env.dome.position.clone(); env.dome.position.copy(this.cam.position);      // no sun disc: the lamp itself already makes that highlight
    const t = this.rt[2].texture; t.generateMipmaps = i === 5; r.setRenderTarget(this.rt[2], i); r.render(this.scene, this.cam.children[i]); r.setRenderTarget(rt); r.shadowMap.autoUpdate = auto; env.u.bake.value = bake; env.dome.position.copy(dome);
  }
  swap() { const [a, b, c] = this.rt, [p, q, s] = this.at; this.rt = [b, c, a]; this.at = [q, s, p]; refl.pA.value = b.texture; refl.pB.value = c.texture; refl.pPA.value.copy(q); refl.pPB.value.copy(s); refl.pK.value.x = 0; }
  aim(p) { this.cam.position.set(p.x, p.y + .9, p.z); this.cam.updateMatrixWorld(); this.at[2].copy(this.cam.position); }
  update(p) {
    if (!this.rt.length) return; const k = refl.pK.value; k.w = Math.max(1.3, this.env.p.env * 1.4);
    if (this.fresh || this.cam.position.distanceToSquared(p) > 900) { this.fresh = false; this.aim(p); for (let i = 0; i < 6; i++) this.face(i); this.swap(); k.x = 1; k.y = 1; this.step = 0; return; }
    for (this.tick += this.faces; this.tick >= 1; this.tick--) { if (this.step === 6) { this.swap(); this.step = 0; } if (!this.step) this.aim(p); this.face(this.step++); k.x = Math.min(1, this.step / 6); }
  }
}
