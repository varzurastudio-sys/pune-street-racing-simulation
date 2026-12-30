"""City bus GLB from the four-view electric bus sheet: one mesh, one texture. usage: build_bus.py ref.webp out.glb
9.5 x 2.5 x 3.33 m, proportions measured on the sheet. The sheet shows the door (left) side only; the right side is the same picture with the
doors replaced by windows and the lettering turned round. Texture alpha 0 = cut away (wheel arches)."""
import sys,json,struct,io
import numpy as np
from PIL import Image
from scipy.ndimage import label,distance_transform_edt,binary_dilation
im=np.asarray(Image.open(sys.argv[1]).convert('RGB')).astype(float)/255
L,W,H=9.5,2.5,3.35;S=825/L;FX,RX=(291-62)/S,(721-62)/S;WR=.5;ARCH=.575
# grey backdrop -> nearest bus pixel, so slightly loose outlines never show grey
lum=im.mean(-1);sat=im.max(-1)-im.min(-1);bg=np.zeros(lum.shape,bool)
for y0,y1,x0,x1 in((0,487,0,896),(0,487,900,1672),(490,941,0,896),(490,941,900,1672)):
    c=(lum[y0:y1,x0:x1]>.36)&(lum[y0:y1,x0:x1]<.80)&(sat[y0:y1,x0:x1]<.05);l,_=label(c);e=np.unique(np.r_[l[0],l[:,0],l[:,-1],l[-1]]);bg[y0:y1,x0:x1]=np.isin(l,e[e>0])
bg=binary_dilation(bg,iterations=2);bg[485:492]=1;bg[:,894:902]=1;i=distance_transform_edt(bg,return_distances=False,return_indices=True);im=im[i[0],i[1]]
off=im.copy()
for x0 in(110,573): off[622:735,x0:x0+85]=im[622:735,478:563];off[735:832,x0:x0+85]=im[735:832,440:525]
for x0,x1,y0,y1 in((318,406,625,641),(741,822,627,643),(713,861,705,735)): off[y0:y1,x0:x1]=off[y0:y1,x0:x1][:,::-1]
def samp(a,px,py):
    px=np.clip(px,0,1670.9);py=np.clip(py,0,939.9);x=px.astype(int);y=py.astype(int);u=(px-x)[...,None];v=(py-y)[...,None];return (a[y,x]*(1-u)+a[y,x+1]*u)*(1-v)+(a[y+1,x]*(1-u)+a[y+1,x+1]*u)*v
E0=.05;AW,AH=2048,2620;z1=H+E0
grid=lambda w,h,u0,u1,v0,v1:np.meshgrid(np.linspace(u0,u1,w),np.linspace(v1,v0,h))
sx,sz=grid(2048,640,-E0,L+E0,-E0,z1);fy,fz=grid(600,800,-W/2-E0,W/2+E0,-E0,z1);tx,ty=grid(2048,540,-E0,L+E0,-W/2-E0,W/2+E0)
at=np.zeros((AH,AW,4));at[...,3]=1;at[:640,:,:3]=samp(im,62+sx*S,853-sz*S);at[640:1280,:,:3]=samp(off,62+sx*S,853-sz*S)
at[1280:2080,:600,:3]=samp(im,433+fy*130.4,np.interp(fz,[0,.22,2.8,3.35],[452,421,57,14]));at[1280:2080,600:1200,:3]=samp(im,1285-fy*139,np.interp(fz,[0,.3,2.8,3.35],[455,415,74,13]))[:,::1]
at[2080:,:,:3]=samp(im,945+tx*700/L,715.5-ty*70)
v,u=np.mgrid[-1:1:512j,-1:1:512j];at[1280:1792,1200:1712,:3]=samp(im,291+u*47,807+v*47)
COL={'BLK':(1760,1300,[.03,.03,.035]),'WHT':(1830,1300,[.9,.9,.9]),'GRN':(1900,1300,[.05,.72,.08]),'GRY':(1970,1300,[.35,.36,.38])}
for x,y,c in COL.values(): at[y-15:y+15,x-30:x+30,:3]=c
BLK,WHT,GRN,GRY=[COL[k][:2] for k in('BLK','WHT','GRN','GRY')]
hole=(np.minimum(np.hypot(sx-FX,sz-WR),np.hypot(sx-RX,sz-WR))<ARCH)|((np.minimum(abs(sx-FX),abs(sx-RX))<ARCH)&(sz<WR));at[:640][hole]=[.03,.03,.03,0];at[640:1280][hole]=[.03,.03,.03,0]
OP,ON,OU,OI=[],[],[],[];n0=0
def put(p,n,uv,t):
    global n0;OP.append(np.asarray(p,float));ON.append(np.asarray(n,float));OU.append(np.asarray(uv,float)/[AW,AH]);OI.append(np.asarray(t)+n0);n0+=len(p)
fs=lambda p,o=0:np.c_[(p[:,0]+E0)/(L+2*E0)*2048,(z1-p[:,2])/(z1+E0)*640+o]
ff=lambda p:np.c_[(p[:,1]+W/2+E0)/(W+2*E0)*600,(z1-p[:,2])/(z1+E0)*800+1280];fr=lambda p:np.c_[(p[:,1]+W/2+E0)/(W+2*E0)*600+600,ff(p)[:,1]];ft=lambda p:np.c_[fs(p)[:,0],(W/2+E0-p[:,1])/(W+2*E0)*540+2080]
def shell(levels,df,pf,dr,pr,xm,cap):   # stacked plan outlines (z, front x, rear x, half width), bowed front and rear, closed on top
    a=np.sin(np.linspace(-1,1,17)*np.pi/2);b=np.sin(np.linspace(1,-1,11)*np.pi/2);R=[]
    for z,x0,x1,w in levels:
        q=[(x0+df*abs(s)**pf,s*w) for s in a];q+=[(x,w) for x in xm if x0+df+.02<x<x1-dr-.02 or 1];q=[(min(max(x,x0),x1),y) for x,y in q];q+=[(x1-dr*abs(s)**pr,s*w) for s in b];q+=[(x,-w) for x in xm[::-1]];R.append([(x,y,z) for x,y in q])
    R=np.array(R);nz,m=R.shape[:2];p=R.reshape(-1,3);t=[]
    for i in range(nz-1):
        for j in range(m): k=(j+1)%m;t+=[(i*m+j,i*m+k,(i+1)*m+j),(i*m+k,(i+1)*m+k,(i+1)*m+j)]
    o=(nz-1)*m;c=len(p);p=np.r_[p,[[np.mean(R[-1,:,0]),0,cap]]];t+=[(o+j,o+(j+1)%m,c) for j in range(m)];t=np.array(t)
    fn=np.cross(p[t[:,1]]-p[t[:,0]],p[t[:,2]]-p[t[:,0]]);ce=p[t].mean(1)
    if (fn[:,1]*ce[:,1]).sum()<0:t=t[:,::-1];fn=-fn
    k=np.linalg.norm(fn,axis=1)>1e-9;t,fn,ce=t[k],fn[k],ce[k];n=np.zeros_like(p);[np.add.at(n,t[:,k],fn) for k in range(3)];n/=np.linalg.norm(n,axis=1)[:,None]+1e-9;fn/=np.linalg.norm(fn,axis=1)[:,None]
    ch=np.where(fn[:,2]>.72,4,np.where(fn[:,0]<-.5,2,np.where(fn[:,0]>.55,3,np.where(fn[:,1]>0,0,1))))
    for q,f in enumerate((lambda p:fs(p),lambda p:fs(p,640),ff,fr,ft)):
        s=t[ch==q]
        if len(s): un,iv=np.unique(s,return_inverse=True);put(p[un],n[un],f(p[un]),iv.reshape(-1,3))
xf=lambda z:np.interp(z,[.24,1.3,1.88,2.45,2.66,2.83],[0,0,.15,.33,.38,.6]);xr=lambda z:L-np.interp(z,[.24,1.4,2.6,2.8],[0,.02,.2,.3])
wd=lambda z:np.interp(z,[.24,.4,1.4,2.5,2.62,2.72,2.79],[1.2,1.25,1.25,1.21,1.19,1.12,.98])
zs=[.24,.32,.5,.8,1.1,1.3,1.5,1.7,1.9,2.1,2.3,2.45,2.56,2.64,2.72,2.79];xm=np.linspace(.9,9.1,22)
shell([(z,xf(z),xr(z),wd(z)) for z in zs],.42,3.2,.16,6,xm,2.83)
shell([(2.7,1.5,5.48,.96),(2.86,1.57,5.45,.96),(3.05,1.7,5.36,.93),(3.2,1.88,5.27,.87),(3.3,2.1,5.12,.76)],.25,3,.12,5,np.linspace(2.5,4.9,9),3.33)
shell([(2.7,7.85,9.0,.7),(2.88,7.88,8.97,.69),(2.95,7.95,8.9,.62)],.05,5,.05,5,np.linspace(8.05,8.75,4),2.96)
def box(ce,h,uv,yaw=0):
    ce=np.array(ce,float);c,s=np.cos(yaw),np.sin(yaw);M=np.array([[c,-s,0],[s,c,0],[0,0,1]])
    for ax in range(3):
        for g in(-1,1):
            o=[i for i in range(3) if i!=ax];p=[];n=np.zeros(3);n[ax]=g
            for a,b in((-1,-1),(1,-1),(1,1),(-1,1)): v=np.zeros(3);v[ax]=g*h[ax];v[o[0]]=a*h[o[0]];v[o[1]]=b*h[o[1]];p.append(ce+M@v)
            put(p,[M@n]*4,[uv]*4,[(0,1,2),(0,2,3)])
box([L/2,0,.42],[4.3,.62,.16],BLK);box([L/2,0,.5],[4.4,1.0,.05],BLK)
for s in(1,-1):
    box([.16,s*1.27,2.52],[.33,.05,.045],BLK,s*-.12);box([-.2,s*1.37,2.42],[.05,.1,.13],BLK);box([-.24,s*1.43,2.06],[.075,.13,.29],BLK);box([-.16,s*1.43,2.06],[.004,.105,.25],GRY)
    for wx,yo in((FX,1.08),(RX,1.08)):
        a=np.linspace(-.25,np.pi+.25,15);p=[[wx+np.cos(q)*(ARCH+.01),s*y,WR+np.sin(q)*(ARCH+.01)] for q in a for y in(1.24,.7)];put(p,[[-np.cos(q),0,-np.sin(q)] for q in a for y in(1,0)],[BLK]*len(p),[t for i in range(14) for t in((2*i,2*i+1,2*i+2),(2*i+1,2*i+3,2*i+2))]);box([wx,s*.69,.75],[ARCH,.01,.4],BLK)
        n=28;a=np.linspace(0,2*np.pi,n+1);w=.14;pr=[(.3,.09),(.33,w),(.46,w),(WR,w*.7),(WR,-w*(.7 if wx==FX else 2.6)),(.4,-w*(1 if wx==FX else 2.8))]
        p=[[wx+np.cos(q)*r,s*(yo+y),WR+np.sin(q)*r] for r,y in pr for q in a];nn=np.array([[np.cos(q)*max(0,(r-.3)/.2),s*(1.-max(0,(r-.4)/.1))*(1 if y>0 else -1),np.sin(q)*max(0,(r-.3)/.2)] for r,y in pr for q in a]);nn/=np.linalg.norm(nn,axis=1)[:,None]+1e-9
        put(p,nn,[BLK]*len(p),[t for i in range(len(pr)-1) for j in range(n) for t in((i*(n+1)+j,i*(n+1)+j+1,(i+1)*(n+1)+j),(i*(n+1)+j+1,(i+1)*(n+1)+j+1,(i+1)*(n+1)+j))])
        f=[[wx,s*(yo+.1),WR]]+[[wx+np.cos(q)*.47,s*(yo+w+.004),WR+np.sin(q)*.47] for q in a];k=.47/.541*256;put(f,[[0,s,0]]*len(f),[[1456,1536]]+[[1456+np.cos(q)*k,1536-np.sin(q)*k] for q in a],[(0,i+1,i+2) for i in range(n)])
p,n,u,t=map(np.concatenate,(OP,ON,OU,OI));cv=lambda a,o:np.c_[a[:,1],a[:,2],o-a[:,0]].astype('<f4');p=cv(p,L/2);n=cv(n,0)
f=np.cross(p[t[:,1]]-p[t[:,0]],p[t[:,2]]-p[t[:,0]]);bad=(f*n[t].sum(1)).sum(1)<0;t[bad]=t[bad][:,::-1]
img=Image.fromarray((np.clip(at,0,1)*255).round().astype('uint8')).resize((1536,1965),Image.LANCZOS);b=io.BytesIO();img.save(b,'WEBP',quality=90,alpha_quality=100,exact=True);buf=bytearray();V=[]
def view(x,tg=None):
    while len(buf)%4:buf.append(0)
    V.append(dict(buffer=0,byteOffset=len(buf),byteLength=len(x),**({'target':tg} if tg else {})));buf.extend(x);return len(V)-1
A=[dict(bufferView=view(a.tobytes(),34962),componentType=5126,count=len(a),type=ty,**(dict(min=a.min(0).tolist(),max=a.max(0).tolist()) if ty=='VEC3' else {})) for a,ty in((p,'VEC3'),(n,'VEC3'),(u.astype('<f4'),'VEC2'))];t=t.astype('<u2');A.append(dict(bufferView=view(t.tobytes(),34963),componentType=5123,count=t.size,type='SCALAR'));iv=view(b.getvalue())
while len(buf)%4:buf.append(0)
J=dict(asset=dict(version='2.0',generator='build_bus.py'),scene=0,scenes=[dict(nodes=[0])],nodes=[dict(name='Bus',mesh=0)],meshes=[dict(name='Bus',primitives=[dict(attributes=dict(POSITION=0,NORMAL=1,TEXCOORD_0=2),indices=3,material=0)])],materials=[dict(name='Bus',alphaMode='MASK',alphaCutoff=.2,doubleSided=True,pbrMetallicRoughness=dict(baseColorTexture=dict(index=0),metallicFactor=.1,roughnessFactor=.32))],textures=[dict(sampler=0,extensions=dict(EXT_texture_webp=dict(source=0)))],samplers=[dict(magFilter=9729,minFilter=9987,wrapS=33071,wrapT=33071)],images=[dict(bufferView=iv,mimeType='image/webp')],accessors=A,bufferViews=V,buffers=[dict(byteLength=len(buf))],extensionsUsed=['EXT_texture_webp'],extensionsRequired=['EXT_texture_webp'])
j=json.dumps(J,separators=(',',':')).encode();j+=b' '*(-len(j)%4);open(sys.argv[2],'wb').write(struct.pack('<III',0x46546C67,2,28+len(j)+len(buf))+struct.pack('<II',len(j),0x4E4F534A)+j+struct.pack('<II',len(buf),0x004E4942)+bytes(buf))
if len(sys.argv)>3: img.convert('RGB').save(sys.argv[3])
print('tris',len(t),'verts',len(p),'KB',(len(buf)+len(j))>>10)
