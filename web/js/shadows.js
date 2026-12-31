// Soft sun shadows: the edge widens with the distance between the caster and the surface, as with the real sun, so a kerb or tyre is crisp and a tower's edge is blurred.
import * as T from 'three';
const DEPTH = 419;       // metres covered by the shadow camera (near 1, far 420)
// k: metres of blur radius per metre of height; el: sun height in degrees. The light's own uniforms carry both numbers to the shader:
// radius = blur in map widths per unit of depth, intensity = 1 + the steepest slope to correct for (flat ground plus a margin; more lets light leak past edges)
export const softness = (shadow, k, span, el) => { shadow.radius = k * DEPTH / (2 * span); shadow.intensity = 1 + 1.3 / Math.tan(el * Math.PI / 180) * 2 * span / DEPTH; };
const BODY = `vec2 tx=1./shadowMapSize;float phi=interleavedGradientNoise(gl_FragCoord.xy)*PI2,mpu=1./${DEPTH}.,rmin=1.25*tx.x,rmax=max(rmin,min(shadowRadius*60.*mpu,.0125));
// slope of the lit surface in the map, so a wide blur does not make flat ground shadow itself
float det=sdx.x*sdy.y-sdx.y*sdy.x;vec2 gr=abs(det)>1e-14?vec2(sdy.y*sdx.z-sdx.y*sdy.z,sdx.x*sdy.z-sdy.x*sdx.z)/det:vec2(0.);float edge=min(1.,(shadowIntensity-1.)/max(length(gr),1e-5));gr*=edge;edge*=edge*edge;      // edge < 1: surface steeper to the sun than the ground, so blur less
// how far away is whatever blocks the sun? ask at four distances, each over the blur that distance would give
vec4 far=vec4(0.,3.,10.,28.)*mpu,rad=clamp(shadowRadius*vec4(3.,10.,28.,60.)*mpu*.85,rmin,rmax),oc=vec4(0.);
for(int i=0;i<4;i++){float a=0.;for(int j=0;j<3;j++){vec2 o=vogelDiskSample(j,3,phi+float(i)*1.7)*rad[i];a+=1.-texture(shadowMap,vec3(shadowCoord.xy+o,shadowCoord.z+dot(gr,o)-far[i]));}oc[i]=a/3.;}
float any=max(max(oc.x,oc.y),max(oc.z,oc.w));
if(any>0.){float dist=(oc.x*1.2+oc.y*5.+oc.z*12.+oc.w*20.)/max(any,.34)*mpu,r=mix(rmin,clamp(shadowRadius*dist,rmin,rmax),edge);shadow=0.;for(int i=0;i<12;i++){vec2 o=vogelDiskSample(i,12,phi)*r;shadow+=texture(shadowMap,vec3(shadowCoord.xy+o,shadowCoord.z+dot(gr,o)));}shadow/=12.;
vec2 e=abs(shadowCoord.xy-.5)*2.;shadow=mix(shadow,1.,smoothstep(.86,1.,max(e.x,e.y)));}      // fade out at the edge of the covered area instead of a hard line`;
const C = T.ShaderChunk, src = C.shadowmap_pars_fragment, i0 = src.indexOf('float getShadow( sampler2DShadow'), a = src.indexOf('if ( frustumTest ) {', i0), b = src.indexOf('return mix( 1.0, shadow', a), d = src.indexOf('bool inFrustum', i0);
if (i0 < 0 || a < 0 || b < 0 || d > a) console.warn('Soft shadows: three.js shader changed, using its own filter');
else C.shadowmap_pars_fragment = src.slice(0, d) + 'vec3 sdx=dFdx(shadowCoord.xyz),sdy=dFdy(shadowCoord.xyz);\n' + src.slice(d, a) + 'if ( frustumTest ) {\n' + BODY + '\n}\n' + src.slice(b).replace('mix( 1.0, shadow, shadowIntensity )', 'shadow');
