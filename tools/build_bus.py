"""City bus GLB from the four-view electric bus sheet: one mesh, one texture. usage: build_bus.py ref.webp out.glb
9.5 x 2.5 x 3.33 m, proportions measured on the sheet. The sheet shows the door (left) side only; the right side is the same picture with the
doors replaced by windows and the lettering turned round. Texture alpha 0 = cut away (wheel arches)."""
import sys,json,struct,io
import numpy as np
from PIL import Image
from relief import Relief,normal_map,webp,mirror,resample,tube,rbox,ribbon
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
# ---------- bevels traced on the sheet: glass, doors, lamps, plates, vents, shut lines
R=Relief(im)
for q in((208,640,235,724),(250,640,355,724),(367,640,470,724),(479,640,563,724),(667,640,727,724),(741,640,821,724),(830,640,861,724)): R.rect(*q,-.016,2.2,4)
for x0,x1 in((112,190),(577,656)): R.rect(x0,656,x1,826,-.035,3,2);R.rect(x0+7,664,(x0+x1)//2-2,818,-.012,2,3);R.rect((x0+x1)//2+2,664,x1-7,818,-.012,2,3)
R.crease([(196,738),(576,738)],.008,2.5);R.crease([(658,738),(868,736)],.008,2.5);R.grooves(64,741,886,834,.006,.6);R.rect(100,624,866,634,.006,3,2)
wind=[(285,86),(300,79),(565,79),(580,86),(592,170),(590,246),(556,257),(433,263),(310,257),(276,246),(273,170)];R.panel(wind,-.016,4);R.rect(328,93,538,124,-.008,2,4)
for m in(0,1): R.panel(mirror([(272,307),(298,309),(341,400),(334,409),(309,404),(280,340)],433) if m else [(272,307),(298,309),(341,400),(334,409),(309,404),(280,340)],-.024,4);[R.disc(866-x if m else x,y,8,.014,4) for x,y in((285,328),(295,345),(307,369),(320,391),(309,304))]
R.rect(398,385,468,411,.012,2.5,3);R.rect(387,380,480,417,-.012,3,3);R.crease([(271,378),(330,384),(536,384),(595,378)],.012,5);R.disc(433,366,14,.01,3);R.crease([(274,255),(300,290),(360,302),(433,305),(506,302),(566,290),(592,255)],.01,4);R.grooves(272,340,594,420,.005,.6);R.rect(302,55,562,75,.014,4,8)
R.panel([(1134,92),(1436,92),(1448,190),(1440,218),(1400,232),(1172,232),(1130,218),(1122,190)],-.012,4);R.rect(1163,103,1407,185,-.014,3,8)
for x in(1113,1434): R.rect(x,247,x+23,349,-.02,3.5,4);[R.disc(x+12,y,8,.022,5) for y in(266,288,307,330)]
R.rect(1252,374,1318,398,.012,2.5,3);R.rect(1242,370,1326,402,-.01,3,3);R.crease([(1114,366),(1456,366)],-.01,3);R.grooves(1138,236,1432,410,.006,.6);R.rect(1240,20,1330,64,-.014,3,3)
for x in(1141,1406): R.rect(x,79,x+23,88,.012,2,3)
for x in(1209,1246,1284): R.disc(x,711,20,-.02,3)
R.rect(1188,684,1306,738,.012,3,3);R.rect(1547,677,1601,749,-.012,3,3);R.grooves(990,628,1640,802,.007,.6);R.rect(1002,690,1028,738,.01,3,3);R.rect(1364,702,1404,740,.012,3,5)
OR=R.h.copy()
for x0 in(110,573): OR[2*622:2*735,2*x0:2*x0+170]=R.h[2*622:2*735,2*478:2*563];OR[2*735:2*832,2*x0:2*x0+170]=R.h[2*735:2*832,2*440:2*525]
RO=Relief(im);RO.h=OR
def samp(a,px,py):
    px=np.clip(px,0,1670.9);py=np.clip(py,0,939.9);x=px.astype(int);y=py.astype(int);u=(px-x)[...,None];v=(py-y)[...,None];return (a[y,x]*(1-u)+a[y,x+1]*u)*(1-v)+(a[y+1,x]*(1-u)+a[y+1,x+1]*u)*v
E0=.05;AW,AH=2048,2620;z1=H+E0
grid=lambda w,h,u0,u1,v0,v1:np.meshgrid(np.linspace(u0,u1,w),np.linspace(v1,v0,h))
sx,sz=grid(2048,640,-E0,L+E0,-E0,z1);fy,fz=grid(600,800,-W/2-E0,W/2+E0,-E0,z1);tx,ty=grid(2048,540,-E0,L+E0,-W/2-E0,W/2+E0)
at=np.zeros((AH,AW,4));at[...,3]=1;at[:640,:,:3]=samp(im,62+sx*S,853-sz*S);at[640:1280,:,:3]=samp(off,62+sx*S,853-sz*S)
at[1280:2080,:600,:3]=samp(im,433+fy*130.4,np.interp(fz,[0,.22,2.8,3.35],[452,421,57,14]));at[1280:2080,600:1200,:3]=samp(im,1285-fy*139,np.interp(fz,[0,.25,2.8,3.35],[455,403,74,13]))[:,::1]
at[2080:,:,:3]=samp(im,945+tx*700/L,715.5-ty*70)
v,u=np.mgrid[-1:1:512j,-1:1:512j];at[1280:1792,1200:1712,:3]=samp(im,291+u*47,807+v*47)
COL={'BLK':(1760,1300,[.03,.03,.035]),'WHT':(1830,1300,[.9,.9,.9]),'GRN':(1900,1300,[.05,.72,.08]),'GRY':(1970,1300,[.35,.36,.38])}
for x,y,c in COL.values(): at[y-15:y+15,x-30:x+30,:3]=c
hh=np.zeros((AH,AW));hh[:640]=R(62+sx*S,853-sz*S);hh[640:1280]=RO(62+sx*S,853-sz*S);hh[1280:2080,:600]=R(433+fy*130.4,np.interp(fz,[0,.22,2.8,3.35],[452,421,57,14]));hh[1280:2080,600:1200]=R(1285-fy*139,np.interp(fz,[0,.25,2.8,3.35],[455,403,74,13]))[:,::1];hh[2080:]=R(945+tx*700/L,715.5-ty*70)
hh[1280:1792,1200:1712]=0;MX=np.full((AH,1),(L+2*E0)/2048)*np.ones((1,AW));MX[1280:2080]=(W+2*E0)/600;MY=np.full((AH,1),(H+2*E0)/640);MY[1280:2080]=(H+2*E0)/800;MY[2080:]=(W+2*E0)/540
BLK,WHT,GRN,GRY=[COL[k][:2] for k in('BLK','WHT','GRN','GRY')]
hole=(np.minimum(np.hypot(sx-FX,sz-WR),np.hypot(sx-RX,sz-WR))<ARCH)|((np.minimum(abs(sx-FX),abs(sx-RX))<ARCH)&(sz<WR));at[:640][hole]=[.03,.03,.03,0];at[640:1280][hole]=[.03,.03,.03,0]
OP,ON,OU,OI=[],[],[],[];n0=0
def put(p,n,uv,t):
    global n0;OP.append(np.asarray(p,float));ON.append(np.asarray(n,float));OU.append(np.asarray(uv,float)/[AW,AH]);OI.append(np.asarray(t)+n0);n0+=len(p)
fs=lambda p,o=0:np.c_[(p[:,0]+E0)/(L+2*E0)*2048,(z1-p[:,2])/(z1+E0)*640+o]
ff=lambda p:np.c_[(p[:,1]+W/2+E0)/(W+2*E0)*600,(z1-p[:,2])/(z1+E0)*800+1280];fr=lambda p:np.c_[(p[:,1]+W/2+E0)/(W+2*E0)*600+600,ff(p)[:,1]];ft=lambda p:np.c_[fs(p)[:,0],(W/2+E0-p[:,1])/(W+2*E0)*540+2080]
def shell(levels,df,rf,dr,rr,xm,cap,pod=0):   # stacked plan outlines (z, front x, rear x, half width): bowed ends, rounded corners, closed on top
    R=[];A=len(xm)
    def end(w,d,r):          # depth of the end face at each width: gentle bow, then a quarter circle into the side
        r=min(r,w*.9);y=np.linspace(-w,w,601);k=np.maximum(abs(y)-(w-r),0);return np.c_[d*(y/w)**2+r-np.sqrt(np.maximum(r*r-k*k,0)),y]
    for z,x0,x1,w in levels:
        f=resample(end(w,df,rf),19,.35);b=resample(end(w,dr,rr),19,.35);xf0,xr0=x0+f[0,0]+.03,x1-b[0,0]-.03;m=np.linspace(0,1,A)*(xr0-xf0)+xf0
        R.append([(x0+x,y,z) for x,y in f]+[(x,w,z) for x in m]+[(x1-x,y,z) for x,y in b[::-1]]+[(x,-w,z) for x in m[::-1]])
    R=np.array(R);c=R[-1].mean(0)*[1,0,0];lid=R[-1].copy();e=np.sign(lid[:,1])*np.minimum(abs(lid[:,1]),.12);lid[:,2]=cap;lid[:,1]-=e;lid[:,0]+=np.sign(c[0]-lid[:,0])*np.minimum(abs(c[0]-lid[:,0]),.12);mid=lid.copy();mid[:,1]=0;R=np.r_[R,[lid,mid]];P,n,t=ribbon(R,True);t=np.array(t)
    fn=np.cross(P[t[:,1]]-P[t[:,0]],P[t[:,2]]-P[t[:,0]]);ce=P[t].mean(1)
    if (fn[:,1]*ce[:,1]).sum()<0:t=t[:,::-1];fn=-fn;n=-n
    g=np.repeat(fn[::2]+fn[1::2],2,0);k=np.linalg.norm(fn,axis=1)>1e-9;t,fn=t[k],g[k]+1e-12;fn/=np.linalg.norm(fn,axis=1)[:,None];n[n[:,2]<-.9]*=-1;q=len(P)-2*R.shape[1];n[q:]=[0,0,1]
    if pod: ch=np.where((fn[:,2]>.6)|(abs(fn[:,1])<.8)&(fn[:,0]<0),4,np.where(fn[:,0]>.7,3,np.where(fn[:,1]>0,0,1)))
    else: ch=np.where(fn[:,2]>.72,4,np.where(fn[:,0]<-.62,2,np.where(fn[:,0]>.62,3,np.where(fn[:,1]>0,0,1))))
    for q,f in enumerate((lambda p:fs(p),lambda p:fs(p,640),ff,(lambda p:fr(p*[1,.66,1])) if pod else fr,(lambda p:ft(np.c_[c[0]+(p[:,0]-c[0])*.94,np.clip(p[:,1]*.9,-.62,.7),p[:,2]])) if pod else ft)):
        g=t[ch==q]
        if len(g): un,iv=np.unique(g,return_inverse=True);put(P[un],n[un],f(P[un]),iv.reshape(-1,3))
arc=lambda z0,z1,r,x0,x1,w,m=5,lean=0:[(z0+(z1-z0)*np.sin(a),x0+lean*np.sin(a)+r*(1-np.cos(a)),x1-r*(1-np.cos(a)),w-r*(1-np.cos(a))) for a in np.linspace(0,np.pi/2,m+1)[1:]]
xf=lambda z:np.interp(z,[.24,1.3,1.88,2.45,2.62],[0,0,.15,.33,.38]);xr=lambda z:L-np.interp(z,[.24,1.4,2.6],[0,.02,.12])
wd=lambda z:np.interp(z,[.24,1.4,2.5,2.62],[1.25,1.25,1.21,1.2])
zs=[.32,.5,.8,1.1,1.3,1.5,1.7,1.9,2.1,2.3,2.45,2.62];xm=np.linspace(0,1,14)
shell([(.24,.05,L-.05,1.19),(.265,.015,L-.015,1.235)]+[(z,xf(z),xr(z),wd(z)) for z in zs]+arc(2.62,2.8,.17,.38,L-.12,1.2,6,.06),.2,.24,.05,.15,xm,2.83)
shell([(2.72,1.5,5.5,.985),(2.95,1.56,5.47,.98),(3.05,1.68,5.45,.97)]+arc(3.05,3.31,.2,1.68,5.45,.97,6,.42),.12,.3,.03,.2,np.linspace(0,1,8),3.335,1)
shell([(2.72,7.83,9.02,.72),(2.88,7.85,9.0,.71)]+arc(2.88,2.95,.06,7.85,9.0,.71,3),.0,.12,.0,.12,np.linspace(0,1,3),2.96,1)
def box(ce,h,uv,yaw=0):
    ce=np.array(ce,float);c,s=np.cos(yaw),np.sin(yaw);M=np.array([[c,-s,0],[s,c,0],[0,0,1]])
    for ax in range(3):
        for g in(-1,1):
            o=[i for i in range(3) if i!=ax];p=[];n=np.zeros(3);n[ax]=g
            for a,b in((-1,-1),(1,-1),(1,1),(-1,1)): v=np.zeros(3);v[ax]=g*h[ax];v[o[0]]=a*h[o[0]];v[o[1]]=b*h[o[1]];p.append(ce+M@v)
            put(p,[M@n]*4,[uv]*4,[(0,1,2),(0,2,3)])
box([L/2,0,.42],[4.3,.62,.16],BLK);box([L/2,0,.5],[4.4,1.0,.05],BLK)
for s in(1,-1):
    k=[(.66,1.15,2.56),(.45,1.19,2.57),(.22,1.27,2.565),(.0,1.36,2.55),(-.17,1.43,2.52),(-.27,1.465,2.45),(-.31,1.475,2.36),(-.315,1.475,2.25)];q,m,t=tube([(x,s*y,z) for x,y,z in k],[.03,.055,.055,.052,.05,.048,.042,.036],10);put(q,m,[BLK]*len(q),t)
    q,m,t=rbox([-.315,s*1.475,2.03],[.085,.125,.235],.05,s*-.12);put(q,m,[BLK]*len(q),t);q,m,t=rbox([-.232,s*1.465,2.03],[.012,.1,.205],.011,s*-.12);put(q,m,[GRY]*len(q),t)
    for wx,yo in((FX,1.08),(RX,1.08)):
        a=np.linspace(-.25,np.pi+.25,15);p=[[wx+np.cos(q)*(ARCH+.01),s*y,WR+np.sin(q)*(ARCH+.01)] for q in a for y in(1.24,.7)];put(p,[[-np.cos(q),0,-np.sin(q)] for q in a for y in(1,0)],[BLK]*len(p),[t for i in range(14) for t in((2*i,2*i+1,2*i+2),(2*i+1,2*i+3,2*i+2))]);box([wx,s*.69,.75],[ARCH,.01,.4],BLK)
        a=np.linspace(-.12,np.pi+.12,25);g=[[(wx+np.cos(q)*r,s*(wd(max(WR+np.sin(q)*r,.32))+o),WR+np.sin(q)*r) for r,o in((ARCH,-.06),(ARCH,.012),(ARCH+.012,.022),(ARCH+.035,.022),(ARCH+.05,.012),(ARCH+.055,-.004))] for q in a];q,m,t=ribbon(g);m*=np.sign((m[:,1]*s).sum());put(q,m,[BLK]*len(q),t)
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
A=[dict(bufferView=view(a.tobytes(),34962),componentType=5126,count=len(a),type=ty,**(dict(min=a.min(0).tolist(),max=a.max(0).tolist()) if ty=='VEC3' else {})) for a,ty in((p,'VEC3'),(n,'VEC3'),(u.astype('<f4'),'VEC2'))];t=t.astype('<u2');A.append(dict(bufferView=view(t.tobytes(),34963),componentType=5123,count=t.size,type='SCALAR'));iv=view(b.getvalue());nv=view(webp(normal_map(hh,MX,MY).resize(img.size,Image.LANCZOS)))
while len(buf)%4:buf.append(0)
J=dict(asset=dict(version='2.0',generator='build_bus.py'),scene=0,scenes=[dict(nodes=[0])],nodes=[dict(name='Bus',mesh=0)],meshes=[dict(name='Bus',primitives=[dict(attributes=dict(POSITION=0,NORMAL=1,TEXCOORD_0=2),indices=3,material=0)])],materials=[dict(name='Bus',alphaMode='MASK',alphaCutoff=.2,doubleSided=True,normalTexture=dict(index=1),pbrMetallicRoughness=dict(baseColorTexture=dict(index=0),metallicFactor=.1,roughnessFactor=.32))],textures=[dict(sampler=0,extensions=dict(EXT_texture_webp=dict(source=k))) for k in(0,1)],samplers=[dict(magFilter=9729,minFilter=9987,wrapS=33071,wrapT=33071)],images=[dict(bufferView=k,mimeType='image/webp') for k in(iv,nv)],accessors=A,bufferViews=V,buffers=[dict(byteLength=len(buf))],extensionsUsed=['EXT_texture_webp'],extensionsRequired=['EXT_texture_webp'])
j=json.dumps(J,separators=(',',':')).encode();j+=b' '*(-len(j)%4);open(sys.argv[2],'wb').write(struct.pack('<III',0x46546C67,2,28+len(j)+len(buf))+struct.pack('<II',len(j),0x4E4F534A)+j+struct.pack('<II',len(buf),0x004E4942)+bytes(buf))
if len(sys.argv)>3: img.convert('RGB').save(sys.argv[3])
print('tris',len(t),'verts',len(p),'KB',(len(buf)+len(j))>>10)
