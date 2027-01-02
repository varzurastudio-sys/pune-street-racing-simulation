// Sun shadows: percentage-closer soft shadows over two maps. The near map is fine (a few centimetres) and follows the camera; the far map covers the street and is redrawn less often.
// The edge widens with the distance between caster and surface, as with the real sun: a kerb or tyre is crisp, a tower's edge is blurred.
import * as T from 'three';
export const DEPTH = 419;       // metres covered by the shadow cameras (near 1, far 420)
// What the lights' own uniforms carry to the shader. intensity: width of the map in metres. radius: near light = metres of blur per metre of distance, far light = steepest slope to correct for.
export const tune = (near, far, k, el) => { near.radius = k; far.radius = 1.3 / Math.tan(el * Math.PI / 180); near.intensity = near.camera.right * 2; far.intensity = far.camera.right * 2; };
const FN = `
#if NUM_DIR_LIGHT_SHADOWS > 1 && defined(SHADOWMAP_TYPE_PCF)
#ifndef SUN_TAPS
#define SUN_TAPS 16
#endif
#define SUN_FIND (SUN_TAPS<12?4:SUN_TAPS<16?6:8)
// slope of the lit surface inside the map, so a wide blur does not make flat ground shadow itself; edge < 1: steeper than the limit, blur less
vec3 sunPlane(vec3 dx,vec3 dy,float W,float lim){float det=dx.x*dy.y-dx.y*dy.x;vec2 g=abs(det)>1e-16?vec2(dy.y*dx.z-dx.y*dy.z,dx.x*dy.z-dy.x*dx.z)/det:vec2(0.);float e=min(1.,lim*W/${DEPTH}./max(length(g),1e-6));return vec3(g*e,e);}
// mean distance (m) to whatever blocks the sun, 0 = nothing. "Is something at least t metres nearer to the sun?" is asked at four distances, each over the blur that distance gives; the answers add up to the distance
float sunBlocker(sampler2DShadow m,vec3 c,vec2 g,float W,float k,float lo,float phi){vec4 t=vec4(0.,3.,10.,28.)/${DEPTH}.,r=max(k*vec4(3.,10.,28.,60.)*.85/W,lo),o=vec4(0.);
for(int i=0;i<4;i++){float a=0.;for(int j=0;j<SUN_FIND;j++){vec2 v=vogelDiskSample(j,SUN_FIND,phi+float(i)*1.7)*r[i];a+=1.-texture(m,vec3(c.xy+v,c.z+dot(g,v)-t[i]));}o[i]=a/float(SUN_FIND);}
float any=max(max(o.x,o.y),max(o.z,o.w));return any>0.?max(.01,(o.x*1.2+o.y*5.+o.z*12.+o.w*20.)/max(any,.34)):0.;}
float sunFilter(sampler2DShadow m,vec3 c,vec2 g,float r,float phi){float s=0.;for(int i=0;i<SUN_TAPS;i++){vec2 v=vogelDiskSample(i,SUN_TAPS,phi)*r;s+=texture(m,vec3(c.xy+v,c.z+dot(g,v)));}return s/float(SUN_TAPS);}
float sunShadow(vec3 ax,vec3 ay,vec3 bx,vec3 by){
vec3 a=vDirectionalShadowCoord[0].xyz,b=vDirectionalShadowCoord[1].xyz;float Wa=directionalLightShadows[0].shadowIntensity,Wb=directionalLightShadows[1].shadowIntensity,k=directionalLightShadows[0].shadowRadius,lim=directionalLightShadows[1].shadowRadius,phi=interleavedGradientNoise(gl_FragCoord.xy)*PI2;
vec2 ea=abs(a.xy-.5)*2.,eb=abs(b.xy-.5)*2.;float w=smoothstep(.84,.97,max(ea.x,ea.y)),s=1.;
if(w<1.){float tx=1./directionalLightShadows[0].shadowMapSize.x;vec3 p=sunPlane(ax,ay,Wa,lim);a.z+=directionalLightShadows[0].shadowBias-dot(abs(p.xy),vec2(tx));float d=sunBlocker(directionalShadowMap[0],a,p.xy,Wa,k,1.25*tx,phi);
if(d>0.){float r=min(k*d,.8)*mix(.25,1.,p.z*p.z*p.z);w=max(w,smoothstep(.16,.42,r));if(w<1.)s=sunFilter(directionalShadowMap[0],a,p.xy,max(r/Wa,1.25*tx),phi);}}      // a very wide blur is read from the far map, whose larger pixels make it smooth
if(w>0.){float f=1.,out_=smoothstep(.86,1.,max(eb.x,eb.y));if(out_<1.&&b.z<1.){float tx=1./directionalLightShadows[1].shadowMapSize.x;vec3 p=sunPlane(bx,by,Wb,lim);b.z+=directionalLightShadows[1].shadowBias-dot(abs(p.xy),vec2(tx));float d=sunBlocker(directionalShadowMap[1],b,p.xy,Wb,k,1.25*tx,phi);
if(d>0.)f=sunFilter(directionalShadowMap[1],b,p.xy,max(min(k*d,1.6)*mix(.25,1.,p.z*p.z*p.z)/Wb,1.25*tx),phi);}s=mix(s,mix(f,1.,out_),w);}
return s;}
#endif
`;
export const taps = n => { T.ShaderChunk.shadowmap_pars_fragment = T.ShaderChunk.shadowmap_pars_fragment.replace(/#define SUN_TAPS \d+/, '#define SUN_TAPS ' + n); };      // before the first picture
const C = T.ShaderChunk, LUM = 'vec3(.2126,.7152,.0722)';
{
  const s = C.shadowmap_pars_fragment, e = s.lastIndexOf('#endif'), l = C.lights_fragment_begin, d = l.indexOf('#if ( NUM_DIR_LIGHTS > 0 )'), f = l.indexOf('#if ( NUM_RECT_AREA_LIGHTS'), two = 'defined( USE_SHADOWMAP ) && NUM_DIR_LIGHT_SHADOWS > 1 && defined( SHADOWMAP_TYPE_PCF )';
  let q = l.slice(d, f); const old = q.match(/directLight\.color \*= [^;]*getShadow\( directionalShadowMap[^;]*;/), re = q.match(/RE_Direct\([^;]*;/);
  if (e < 0 || d < 0 || f < 0 || !old || !re) console.warn('Soft shadows: three.js shader changed, using its own filter');
  else {
    C.shadowmap_pars_fragment = s.slice(0, e) + FN + s.slice(e);       // light 1 only carries the far map: it adds no light of its own
    q = q.replace(old[0], `#if ${two}\nif(UNROLLED_LOOP_INDEX==0)directLight.color*=receiveShadow&&dot(geometryNormal,directLight.direction)>-.15?sunShadow(sAx,sAy,sBx,sBy):1.;\n#else\n${old[0]}\n#endif`).replace(re[0], `#if !(${two}) || UNROLLED_LOOP_INDEX == 0\n${re[0]}\n#endif`);
    C.lights_fragment_begin = l.slice(0, d) + `#if ${two}\nvec3 sAx=dFdx(vDirectionalShadowCoord[0].xyz),sAy=dFdy(vDirectionalShadowCoord[0].xyz),sBx=dFdx(vDirectionalShadowCoord[1].xyz),sBy=dFdy(vDirectionalShadowCoord[1].xyz);\n#endif\n` + q + l.slice(f);
  }
  // alpha of solid surfaces = share of their light that comes straight from a lamp or the sun; lightpass.js dims only the rest with occlusion
  C.opaque_fragment += `\n#if defined(OPAQUE) && defined(STANDARD)\ngl_FragColor.a=1.-clamp(dot(reflectedLight.indirectDiffuse+reflectedLight.indirectSpecular*.5,${LUM})/max(dot(outgoingLight,${LUM}),1e-4),0.,1.);\n#endif`;
}
