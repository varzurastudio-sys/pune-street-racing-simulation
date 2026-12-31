// Sky, sun, image-based lighting, fog and weather presets.
import * as T from 'three'; import { softness } from './shadows.js';
export const PRESETS = {
  day: { label: 'Clear afternoon', soft: .012, el: 48, az: 215, sun: 0xfff0dc, si: 3.6, top: 0x2f6fbe, hor: 0xc7d6e0, cloud: .46, cc: 0xffffff, env: .75, fog: 0xc3cfd6, fd: .00085, exp: .78, wet: 0, night: 0 },
  sunset: { label: 'Golden hour', soft: .016, el: 9, az: 262, sun: 0xffa35c, si: 3.4, top: 0x3d5f94, hor: 0xf6b27a, cloud: .5, cc: 0xffb98a, env: .62, fog: 0xe0b48f, fd: .0013, exp: .85, wet: 0, night: .25 },
  night: { label: 'Night', soft: .022, el: 42, az: 150, sun: 0x8fa8d8, si: .5, top: 0x0c1322, hor: 0x4d4650, cloud: .4, cc: 0x2f323d, env: 1.5, fog: 0x15161b, fd: .0022, exp: 1.05, wet: 0, night: 1 },
  rain: { label: 'Monsoon rain', soft: .08, el: 55, az: 200, sun: 0xcdd6de, si: .55, top: 0x59646e, hor: 0x9aa4aa, cloud: .95, cc: 0x79838b, env: .95, fog: 0x8d979c, fd: .0036, exp: .82, wet: 1, night: .3 },
};
export class Env {
  constructor(scene, renderer) {
    this.scene = scene; this.r = renderer; this.U = { uWet: { value: 0 }, uNight: { value: 0 }, uTime: { value: 0 } };
    this.u = { top: { value: new T.Color }, hor: { value: new T.Color }, sun: { value: new T.Vector3 }, sc: { value: new T.Color }, cc: { value: new T.Color }, cloud: { value: 0 }, night: { value: 0 }, t: { value: 0 }, bake: { value: 0 } };
    const m = new T.ShaderMaterial({ side: T.BackSide, depthWrite: false, fog: false, uniforms: this.u, vertexShader: 'varying vec3 d;void main(){d=position;vec4 p=projectionMatrix*mat4(mat3(modelViewMatrix))*vec4(position,1.);gl_Position=p.xyww;}',
      fragmentShader: `varying vec3 d;uniform vec3 top,hor,sun,sc,cc;uniform float cloud,night,t,bake;
      float h(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}float n(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+1.),f.x),f.y);}
      float fb(vec2 p){float a=.5,s=0.;for(int i=0;i<5;i++){s+=a*n(p);p=p*2.03+vec2(1.7,9.2);a*=.5;}return s;}
      void main(){vec3 v=normalize(d);float y=max(v.y,0.);vec3 c=mix(hor,top,pow(y,.45));float s=max(dot(v,sun),0.);c+=sc*(pow(s,6.)*.10+pow(s,60.)*.25)*(1.-night*.9);
      if(v.y>.01){vec2 p=v.xz/(v.y+.12)*1.15+t*.004;float f=fb(p*1.3+fb(p*2.)*.6);float k=smoothstep(1.-cloud-.12,1.-cloud+.30,f+.12);float l=fb(p*1.3+sun.xz*.35);c=mix(c,cc*(1.08-.45*smoothstep(.3,.8,l)),k*smoothstep(.0,.22,v.y)*.92);
        if(night>.9){vec2 g=floor(v.xz/(v.y+.3)*180.);c+=step(.9975,h(g))*(1.-k)*.5;}}
      c+=sc*smoothstep(.99965,.9999,s)*14.*(1.-bake)*(1.-cloud*.7);if(v.y<0.)c=mix(hor,hor*vec3(.42,.38,.33),smoothstep(0.,-.12,v.y));gl_FragColor=vec4(c,1.);}` });
    this.dome = new T.Mesh(new T.SphereGeometry(1, 48, 24), m); this.dome.frustumCulled = false; this.dome.renderOrder = -10; scene.add(this.dome);
    this.bs = new T.Scene(); this.bs.add(new T.Mesh(this.dome.geometry, m)); this.pm = new T.PMREMGenerator(renderer);
    this.sun = new T.DirectionalLight(0xffffff, 3); this.sun.castShadow = true; const s = this.sun.shadow; s.camera.near = 1; s.camera.far = 420; s.bias = -.0004; s.normalBias = .06; scene.add(this.sun, this.sun.target); this.span(70, 2048);
    scene.fog = new T.FogExp2(0xffffff, .001);
    // rain
    const N = 5200, p = new Float32Array(N * 6); for (let i = 0; i < N; i++) { const x = Math.random() * 40 - 20, y = Math.random() * 16, z = Math.random() * 40 - 20; p.set([x, y, z, x, y, z], i * 6); } const g = new T.BufferGeometry(); g.setAttribute('position', new T.BufferAttribute(p, 3)); g.setAttribute('e', new T.BufferAttribute(Float32Array.from({ length: N * 2 }, (_, i) => i % 2), 1));
    this.ru = { t: { value: 0 }, c: { value: new T.Vector3 }, v: { value: new T.Vector3 } }; this.rain = new T.LineSegments(g, new T.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: this.ru, vertexShader: 'uniform float t;uniform vec3 c,v;attribute float e;varying float a;void main(){vec3 vel=vec3(1.5,-13.,.8);vec3 p=position+vel*t-c;p=mod(p+vec3(20.,8.,20.),vec3(40.,16.,40.))-vec3(20.,8.,20.);p+=c+(vel-v*.8)*e*.028;a=.30*(1.-e*.7);gl_Position=projectionMatrix*viewMatrix*vec4(p,1.);}', fragmentShader: 'varying float a;void main(){gl_FragColor=vec4(.78,.83,.88,a);}' })); this.rain.frustumCulled = false; this.rain.visible = false; scene.add(this.rain);
  }
  span(s, res) { const c = this.sun.shadow.camera; c.left = c.bottom = -s; c.right = c.top = s; c.updateProjectionMatrix(); this.sp = s; softness(this.sun.shadow, this.p?.soft ?? .012, s, this.p?.el ?? 48); this.sun.shadow.mapSize.set(res, res); this.sun.shadow.map?.dispose(); this.sun.shadow.map = null; }
  set(k) {
    const p = PRESETS[k], u = this.u; this.k = k; this.p = p; const e = p.el * Math.PI / 180, a = p.az * Math.PI / 180; this.dir = new T.Vector3(Math.sin(a) * Math.cos(e), Math.sin(e), -Math.cos(a) * Math.cos(e));
    u.top.value.set(p.top); u.hor.value.set(p.hor); u.sun.value.copy(this.dir); u.sc.value.set(p.sun).multiplyScalar(p.si / 3.6); u.cc.value.set(p.cc); u.cloud.value = p.cloud; u.night.value = p.night;
    softness(this.sun.shadow, p.soft, this.sp, p.el); this.sun.color.set(p.sun); this.sun.intensity = p.si; this.scene.fog.color.set(p.fog); this.scene.fog.density = p.fd; this.scene.environmentIntensity = p.env; this.r.toneMappingExposure = p.exp; this.U.uWet.value = p.wet; this.U.uNight.value = p.night; this.rain.visible = !!p.wet;
    u.bake.value = 1; const old = this.rt; this.rt = this.pm.fromScene(this.bs, 0, .1, 10); u.bake.value = 0; this.scene.environment = this.rt.texture; old?.dispose(); this.onset?.(p, k);
  }
  update(dt, cam, focus, vel) {
    this.u.t.value += dt; this.U.uTime.value += dt; this.dome.position.copy(cam.position); const tx = this.sp * 2 / this.sun.shadow.mapSize.x * 4, f = focus.clone(); f.x = Math.round(f.x / tx) * tx; f.z = Math.round(f.z / tx) * tx; f.y = 0; this.sun.target.position.copy(f); this.sun.position.copy(f).addScaledVector(this.dir, 200);
    if (this.rain.visible) { this.ru.t.value += dt; this.ru.c.value.copy(cam.position); this.ru.v.value.copy(vel); }
  }
}
