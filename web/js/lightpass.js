// Screen-space lighting, worked out from the finished picture and its depth at half size:
//  - ambient occlusion (horizon based, Jimenez 2016) that dims only sky light, never direct sun;
//  - one bounce of light: whatever blocks the sky gives its own colour instead, so corners take a tint and never go black;
//  - contact shadows: a short march towards the sun for gaps finer than the shadow maps;
//  - openness of the street to the sky (skyvis.js).
import * as T from 'three'; import { Pass, FullScreenQuad } from '../lib/addons/postprocessing/Pass.js';
const VS = 'out vec2 uv0;void main(){uv0=uv;gl_Position=vec4(position.xy,0.,1.);}', HEAD = `precision highp float;precision highp int;in vec2 uv0;
uniform highp sampler2D tD;uniform vec2 uNF,uTan,uHalf;
float lin(float d){return uNF.x*uNF.y/(uNF.y-d*(uNF.y-uNF.x));}`;
const AO = HEAD + `layout(location=0) out vec4 o0;layout(location=1) out vec4 o1;uniform sampler2D tC,tS;uniform vec2 uFull;uniform vec3 uSun,uLs;uniform vec4 uBox;uniform mat4 uInv;uniform float uR,uCS,uOpen;
float ign(vec2 p){return fract(52.9829189*fract(dot(p,vec2(.06711056,.00583715))));}
float raw(vec2 u){return texelFetch(tD,ivec2(clamp(u,0.,.99999)*uFull),0).x;}
vec3 pos(vec2 u,float z){return vec3((u*2.-1.)*uTan*z,-z);}
void main(){vec2 u=(floor(gl_FragCoord.xy)*2.+.5)/uFull;float d=raw(u);if(d>=.99999){o0=vec4(0.,0.,0.,1.);o1=vec4(1.,2000.,0.,1.);return;}
float z=lin(d);vec3 P=pos(u,z);vec2 e=1./uFull;
vec3 r=pos(u+vec2(e.x,0.),lin(raw(u+vec2(e.x,0.))))-P,l=P-pos(u-vec2(e.x,0.),lin(raw(u-vec2(e.x,0.)))),t=pos(u+vec2(0.,e.y),lin(raw(u+vec2(0.,e.y))))-P,b=P-pos(u-vec2(0.,e.y),lin(raw(u-vec2(0.,e.y))));
vec3 N=normalize(cross(abs(r.z)<abs(l.z)?r:l,abs(t.z)<abs(b.z)?t:b)),V=normalize(-P);float n1=ign(gl_FragCoord.xy),n2=ign(gl_FragCoord.yx+vec2(37.,17.));
vec3 wP=(uInv*vec4(P,1.)).xyz,wN=mat3(uInv)*N;
// --- occlusion and bounce
float vis=1.;vec3 gi=vec3(0.);float R=uR*(1.+z*.012),px=R/(z*uTan.y*2.);      // radius as a share of the picture's height
if(px*uFull.y>3.){px=min(px,.22);vis=0.;float gw=1e-4;for(int i=0;i<SLICES;i++){float a=(float(i)+n1)*3.14159265/float(SLICES);vec2 w=vec2(cos(a),sin(a));vec3 D=vec3(w,0.),O=D-dot(D,V)*V,A=normalize(cross(D,V)),pn=N-A*dot(N,A);float pl=length(pn)+1e-5,cn=clamp(dot(pn,V)/pl,-1.,1.),n=sign(dot(O,pn))*acos(cn);vec2 lo=vec2(cos(n+1.5707963),cos(n-1.5707963)),h=lo;
for(int j=0;j<STEPS;j++){float s=(float(j)+.15+.85*n2)/float(STEPS);s=s*s*px+1.5*e.y;vec2 v=w*s*vec2(uFull.y/uFull.x,1.);
for(int k=0;k<2;k++){vec2 q=k==0?u+v:u-v;if(any(lessThan(q,vec2(0.)))||any(greaterThan(q,vec2(1.))))continue;vec3 Q=pos(q,lin(raw(q)))-P;float ql=length(Q),f=clamp(1.-ql*ql/(R*R),0.,1.),c=mix(lo[k],dot(Q,V)/max(ql,1e-5),f);if(c>h[k]){
#ifdef BOUNCE
float g=c-h[k];gi+=min(texture(tC,q).rgb,vec3(3.))*g;gw+=g;
#endif
h[k]=c;}}}
float h0=-acos(clamp(h.y,-1.,1.)),h1=acos(clamp(h.x,-1.,1.));vis+=pl*((cn+2.*h0*sin(n)-cos(2.*h0-n))+(cn+2.*h1*sin(n)-cos(2.*h1-n)))*.25;}
vis=clamp(vis/float(SLICES),.03,1.);float fd=smoothstep(160.,60.,z);vis=mix(1.,vis,fd);gi=gi/gw*(1.-vis)/uLs;
#ifndef BOUNCE
gi=vec3((1.-vis)*.22);
#endif
gi=min(gi,vec3(1.-vis)*1.4);}
// --- how much sky the street sees here, read a little way out from walls
vec3 s=wP+wN*vec3(3.,1.,3.);vec2 m=(s.xz-uBox.xy)*uBox.zw;vec4 k=texture(tS,m);float y=max(s.y,0.),sky=y<9.?mix(k.x,k.y,y/9.):y<24.?mix(k.y,k.z,(y-9.)/15.):mix(k.z,1.,min(1.,(y-24.)/40.));sky=mix(uOpen,1.,sky);
// --- contact shadow
float cs=1.,nl=dot(N,uSun);if(uCS>0.&&nl>.02&&z<90.){float L=.22+.012*z,bias=.006+.0016*z;vec3 S=P+N*bias*1.5;for(int i=0;i<CSTEPS;i++){float t=(float(i)+n1)/float(CSTEPS);vec3 p=S+uSun*L*t;if(p.z>-.1)break;vec2 q=p.xy/(-p.z*uTan)*.5+.5;if(any(lessThan(q,vec2(0.)))||any(greaterThan(q,vec2(1.))))break;float g=-p.z-lin(raw(q));if(g>bias&&g<.12+.01*z){cs=smoothstep(.55,1.,t);break;}}cs=mix(1.,cs,uCS*smoothstep(90.,55.,z)*smoothstep(.02,.15,nl));}
o0=vec4(gi*sky,vis*sky);o1=vec4(cs,z,0.,1.);}`;
const BLUR = HEAD + `layout(location=0) out vec4 o0;layout(location=1) out vec4 o1;uniform sampler2D tA,tB;uniform ivec2 uDir;
void main(){ivec2 c=ivec2(gl_FragCoord.xy),m=ivec2(uHalf)-1;vec4 b0=texelFetch(tB,c,0),A=vec4(0.);float S=0.,W=0.,z=b0.y,z1=texelFetch(tB,clamp(c+uDir,ivec2(0),m),0).y,z2=texelFetch(tB,clamp(c-uDir,ivec2(0),m),0).y,g=abs(z1-z)<abs(z-z2)?z1-z:z-z2;      // follow the slope of the surface, so a road seen edge-on is still smoothed
g=clamp(g,-.08*z,.08*z);for(int i=-4;i<=4;i++){ivec2 q=clamp(c+uDir*i,ivec2(0),m);vec4 b=texelFetch(tB,q,0);float w=exp(-float(i*i)*.11)*max(0.,1.-abs(b.y-z-g*float(i))/(.03+.012*z));A+=texelFetch(tA,q,0)*w;S+=b.x*w*(abs(i)<3?1.:0.);W+=w;}
float Ws=0.;for(int i=-2;i<=2;i++){vec4 b=texelFetch(tB,clamp(c+uDir*i,ivec2(0),m),0);Ws+=exp(-float(i*i)*.11)*max(0.,1.-abs(b.y-z-g*float(i))/(.03+.012*z));}
o0=W>0.?A/W:texelFetch(tA,c,0);o1=vec4(Ws>0.?S/Ws:b0.x,z,0.,1.);}`;
const MIX = HEAD + `out vec4 o;uniform sampler2D tC,tA,tB;uniform float uFog;uniform int uShow;
void main(){vec4 c=texture(tC,uv0);float d=texelFetch(tD,ivec2(gl_FragCoord.xy),0).x;if(d>=.99999){o=vec4(c.rgb,1.);return;}float z=lin(d);
vec2 p=gl_FragCoord.xy*.5-.25,f=fract(p-.0);ivec2 i=ivec2(floor(p)),m=ivec2(uHalf)-1;vec4 A=vec4(0.);float S=0.,W=0.;for(int k=0;k<4;k++){ivec2 j=ivec2(k&1,k>>1),q=clamp(i+j,ivec2(0),m);vec4 b=texelFetch(tB,q,0);vec2 g=mix(1.-f,f,vec2(j));float w=(g.x*g.y+.02)/(.01+abs(b.y-z)/z);A+=texelFetch(tA,q,0)*w;S+=b.x*w;W+=w;}A/=W;S/=W;
float hz=exp(-uFog*uFog*z*z);vec3 amb=mix(vec3(1.),A.rgb+A.a,hz);S=mix(1.,S,hz);float dr=clamp(c.a,0.,1.);o=vec4(max(c.rgb,0.)*((1.-dr)*amb+dr*S),1.);
if(uShow==1)o.rgb=amb*.8;if(uShow==2)o.rgb=vec3(S);if(uShow==3)o.rgb=vec3(dr);}`;
export class LightPass extends Pass {
  constructor(scene, cam, env, { slices = 2, steps = 4, bounce = true, contact = 10 } = {}) {
    super(); this.cam = cam; this.env = env; this.scene = scene; const U = this.U = { tD: { value: null }, tC: { value: null }, uNF: { value: new T.Vector2 }, uTan: { value: new T.Vector2 }, uHalf: { value: new T.Vector2 }, uFull: { value: new T.Vector2 }, uSun: { value: new T.Vector3 }, uLs: { value: new T.Vector3(1, 1, 1) }, uInv: { value: cam.matrixWorld }, uR: { value: 1.5 }, uCS: { value: 1 }, uOpen: { value: .5 }, uFog: { value: 0 }, uShow: { value: 0 }, tS: env.sky.tex, uBox: env.sky.box };
    const mk = (fs, u, defines = {}) => new FullScreenQuad(new T.ShaderMaterial({ glslVersion: T.GLSL3, vertexShader: VS, fragmentShader: fs, uniforms: { ...U, ...u }, defines, depthTest: false, depthWrite: false, toneMapped: false, blending: T.NoBlending })), rt = () => new T.WebGLRenderTarget(4, 4, { count: 2, type: T.HalfFloatType, depthBuffer: false, minFilter: T.NearestFilter, magFilter: T.NearestFilter });
    this.a = rt(); this.b = rt(); this.ao = mk(AO, {}, { SLICES: slices, STEPS: steps, CSTEPS: contact, ...(bounce ? { BOUNCE: 1 } : {}) }); this.blur = mk(BLUR, { tA: { value: null }, tB: { value: null }, uDir: { value: new T.Vector2 } }); this.mix = mk(MIX, { tA: { value: null }, tB: { value: null } });
  }
  setSize(w, h) { const a = Math.ceil(w / 2), b = Math.ceil(h / 2); this.a.setSize(a, b); this.b.setSize(a, b); this.U.uHalf.value.set(a, b); this.U.uFull.value.set(w, h); }
  render(r, write, read) {
    const U = this.U, c = this.cam, p = this.env.p; U.tD.value = read.depthTexture; U.tC.value = read.texture; U.uNF.value.set(c.near, c.far); const t = Math.tan(c.fov * Math.PI / 360); U.uTan.value.set(t * c.aspect, t); U.uSun.value.copy(this.env.dir).transformDirection(c.matrixWorldInverse); U.uCS.value = p.night > .9 ? 0 : p.wet ? .3 : .9; U.uOpen.value = p.night > .9 ? .75 : .5; U.uLs.value.copy(this.env.Ls); U.uFog.value = p.fd;
    const step = (q, rt) => { r.setRenderTarget(rt); q.render(r); }, B = this.blur.material.uniforms, ac = r.autoClear; r.autoClear = false; step(this.ao, this.a);
    B.tA.value = this.a.textures[0]; B.tB.value = this.a.textures[1]; B.uDir.value.set(1, 0); step(this.blur, this.b); B.tA.value = this.b.textures[0]; B.tB.value = this.b.textures[1]; B.uDir.value.set(0, 1); step(this.blur, this.a);
    const X = this.mix.material.uniforms; X.tA.value = this.a.textures[0]; X.tB.value = this.a.textures[1]; step(this.mix, this.renderToScreen ? null : write); r.autoClear = ac;
  }
  dispose() { this.a.dispose(); this.b.dispose(); for (const q of [this.ao, this.blur, this.mix]) { q.material.dispose(); q.dispose(); } }
}
