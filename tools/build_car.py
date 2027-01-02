"""Builds the hatchback GLB (static + skinned) from the four-view reference sheet. usage: build_car.py ref01 outdir  (needs bpy, see vehicle_kit.py)
Metric targets (published): 3.990 x 1.755 x 1.523 m, wheelbase 2.501 m, 16in wheels."""
import sys,json,struct,io
import numpy as np
from PIL import Image,ImageFilter
from scipy.ndimage import gaussian_filter,gaussian_filter1d
from relief import Relief,normal_map,mirror,ribbon,soft_mask,level
import vehicle_kit as K
from vehicle_kit import Kit,box,prism,tube,lathe,ball,rot
from shapely.geometry import Polygon,Point
src,out=sys.argv[1:3]; im=np.asarray(Image.open(src).convert('RGB')).astype(float)/255
L,W,H=3.99,1.755,1.523; FX,RX=.80,3.301; WR=.315; TW=.195; TRACK=1.505
# metric -> pixel for each view
side=lambda x,z:(np.interp(x,[0,FX,RX,L],[31,184,709,817]),868-z*(868-545)/H)
front=lambda y,z:(419+y*(668-170)/W,440-z*(440-38)/H)     # y>0 = car's left = image right
rear=lambda y,z:(1255.5-y*(1492-1019)/W,438-z*(438-42)/H)
top=lambda x,y:(890+x*(1621-890)/L,694.5-(-y)*(862-527)/W)
FZ=[-1,.1,.29,.396,.6365,.773,.83,.90,1.05,H,9],[-1,.1,.28,.386,.665,.805,.872,.96,1.07,H,9]   # height on the car -> height in the front picture: lines its lamps up with the side view
front2=lambda y,z:front(y,np.interp(z,*FZ))
rear2=lambda y,z:rear(y,np.interp(z,[-1,.80,.943,1.075,1.25,9],[-1,.80,.972,1.10,1.25,9]))
AW,AH=2048,2560
# atlas rows: side 2048x800 | front 1024x880 , rear 1024x880 | top 2048x880    margins built in
E0=.06
def samp(px,py):
    px=np.clip(px,0,im.shape[1]-1.01);py=np.clip(py,0,im.shape[0]-1.01);x0=px.astype(int);y0=py.astype(int);fx=(px-x0)[...,None];fy=(py-y0)[...,None]
    return (im[y0,x0]*(1-fx)+im[y0,x0+1]*fx)*(1-fy)+(im[y0+1,x0]*(1-fx)+im[y0+1,x0+1]*fx)*fy
def samp2(a,px,py):
    x=np.clip(px,0,a.shape[1]-1.01);y=np.clip(py,0,a.shape[0]-1.01);i=x.astype(int);j=y.astype(int);u=(x-i)[...,None];v=(y-j)[...,None];return (a[j,i]*(1-u)+a[j,i+1]*u)*(1-v)+(a[j+1,i]*(1-u)+a[j+1,i+1]*u)*v
def grid(w,h,u0,u1,v0,v1): return np.meshgrid(np.linspace(u0,u1,w),np.linspace(v1,v0,h))
sx,sz=grid(2048,800,-E0,L+E0,-E0,H+E0);X0=lambda p:np.interp(p,[31,184,709,817],[0,FX,RX,L]); S=samp(*side(sx,sz))
fy,fz=grid(1024,880,-W/2-E0,W/2+E0,-E0,H+E0); F=samp(*front2(fy,fz)); B=samp(*rear2(fy,fz))
tx,ty=grid(2048,880,-E0,L+E0,-W/2-E0,W/2+E0); T=samp(*top(tx,ty))
def fix(I,lamps):
    mx=I.max(-1);mn=I.min(-1);sat=(mx-mn)/(mx+1e-4);red=(I[...,0]-np.maximum(I[...,1],I[...,2]))
    paint=np.clip((sat-.45)/.2,0,1)*np.clip((red-.06)/.08,0,1)
    for x0,x1,y0,y1 in lamps: paint[int(y0):int(y1),int(x0):int(x1)]=0
    paint=gaussian_filter(paint,1)
    lum=I@np.array([.5,.3,.2]);w=gaussian_filter(paint,14)+1e-3
    w8=gaussian_filter(paint,8)+1e-3;lo8=gaussian_filter(lum*paint,8)/w8;lo=gaussian_filter(lum*paint,14)/w; _d=1-np.clip(lum/(lo8+.02),.25,1.12);det=1-np.where(_d>0,_d*np.clip((_d-.10)/.22,0,1),_d*.3)        # shut lines, badges
    lo2=gaussian_filter(lum*paint,60)/(gaussian_filter(paint,60)+1e-3);form=np.clip(lo/(lo2+.02),.7,1.25)**.12 # sculpted creases
    g=np.clip(det*form*.72,0,1)
    return I,paint,g
def px(fn,a,b,w,h,u0,u1,v0,v1): return None
def rs(fn): return fn
# ---------- bevels traced on the sheet: glass, lamps, grille, body creases, shut lines
R=Relief(im)
for p in([(331,655),(337,632),(357,608),(385,589),(415,576),(447,568),(492,562),(482,640),(420,650)],[(516,641),(520,563),(620,566),(655,581),(655,628)]): R.panel(p,-.003,4)
R.crease([(40,716),(120,690),(200,676),(300,674),(480,655),(600,638),(690,628),(740,640)],.014,11);R.crease([(276,796),(400,784),(520,776),(618,775)],.014,9);R.crease([(268,742),(420,730),(560,712),(640,680),(700,650)],.012,11);R.crease([(560,742),(600,706),(650,676),(720,668),(790,690)],.012,9)
for q in([(268,664),(266,690),(270,740),(276,804)],[(503,560),(497,650),(488,690),(487,806)],[(699,640),(697,662),(680,690),(640,740),(613,802)],[(276,804),(487,806),(613,802)],[(161,674),(185,668),(205,655),(213,646)],[(123,698),(132,714),(140,731)],[(777,677),(772,700),(752,735)],[(741+19*np.cos(t),690+19*np.sin(t)) for t in np.linspace(0,6.29,40)],[(1088,208),(1090,240),(1101,256),(1255,261),(1409,256),(1420,240),(1423,208)]): R.gap(q)
arc=lambda x,y,r,a,b:[(x+r*np.cos(t),y-r*np.sin(t)) for t in np.radians(np.linspace(a,b,40))]
for x in(184,709): R.crease(arc(x,801,70,-8,188),.016,4);R.crease(arc(x,801,92,10,165),.01,8)
R.rect(426,674,478,692,-.016,5,8);R.rect(430,678,474,686,.02,3,3);R.panel([(40,716),(88,678),(160,672),(128,700),(62,716)],-.02,4);R.panel([(50,744),(88,733),(74,784),(60,776)],-.02,4);R.panel([(724,650),(800,640),(810,668),(752,672)],-.02,4);R.disc(741,690,19,-.006,3);R.crease([(740,752),(790,742),(812,700)],.012,7)
for m in(0,1):
    f=lambda p:mirror(p,419) if m else p
    R.panel(f([(200,184),(286,230),(276,248),(240,244),(200,226),(196,204)]),-.02,4);R.panel(f([(188,262),(238,294),(216,336),(192,338)]),-.024,5);R.crease(f([(288,154),(262,184),(246,204)]),.016,7);R.crease(f([(172,250),(240,268),(300,275)]),.012,8);R.crease(f([(176,366),(232,376),(280,380)]),.012,5)
R.panel([(286,222),(552,222),(560,240),(500,260),(419,265),(338,260),(278,240)],-.016,4);R.disc(419,245,19,.02,4);R.panel([(262,322),(576,322),(606,350),(588,374),(250,374),(232,350)],-.024,5);[R.crease([(246,y),(592,y)],.01,2.5) for y in(334,346,358)];R.panel([(244,148),(272,56),(566,56),(594,148)],-.01,4)
for m in(0,1):
    f=lambda p:mirror(p,1255.5) if m else p
    R.panel(f([(1040,186),(1062,162),(1146,160),(1138,182),(1090,188),(1050,198)]),-.02,4);R.panel(f([(1060,292),(1122,290),(1116,302),(1066,302)]),-.012,3);R.crease(f([(1022,300),(1050,270),(1080,262)]),.014,8);R.panel(f([(1084,356),(1100,338),(1114,340),(1108,358)]),.012,3)
R.panel([(1076,140),(1112,78),(1140,70),(1370,70),(1398,78),(1434,140),(1400,146),(1110,146)],-.012,4);R.crease([(1080,262),(1130,268),(1380,268),(1430,262)],.016,9);R.panel([(1090,372),(1128,332),(1382,332),(1420,372)],.014,4);R.disc(1255.5,175,18,.016,4);R.crease([(1100,212),(1180,206),(1330,206),(1410,212)],.012,6);R.grooves(1040,205,1470,330,.004,.12)
R.panel([(1086,566),(1218,574),(1212,694),(1218,804),(1086,822),(1070,694)],-.01,4);R.panel([(1560,570),(1600,590),(1608,694),(1600,800),(1560,812)],-.01,4)
for m in(0,1): f=lambda p:[(x,1389-y) for x,y in p] if m else p;R.crease(f([(915,612),(980,586),(1062,572)]),.016,9);R.crease(f([(1222,590),(1530,584)]),.008,5)
for p in([(200,184),(286,230),(276,248),(240,244),(200,226),(196,204)],[(1040,186),(1062,162),(1146,160),(1138,182),(1090,188),(1050,198)]): c=419 if p[0][0]<800 else 1255.5;R.flutes(p);R.flutes(mirror(p,c))
for p in([(40,716),(88,678),(160,672),(128,700),(62,716)],[(724,650),(800,640),(810,668),(752,672)]): R.flutes(p)
R.mesh([(262,322),(576,322),(606,350),(588,374),(250,374),(232,350)],6);R.mesh([(286,222),(552,222),(560,240),(500,260),(419,265),(338,260),(278,240)],4,.0025)
HA=np.zeros((AH,AW));HA[:800]=R(*side(sx,sz));HA[800:1680,:1024]=R(*front2(fy,fz));HA[800:1680,1024:]=R(*rear2(fy,fz))[:,::-1];HA[1680:]=R(*top(tx,ty));MX=np.full((AH,1),(L+2*E0)/2048);MX[800:1680]=(W+2*E0)/1024;MY=np.full((AH,1),(H+2*E0)/800);MY[800:1680]=(H+2*E0)/880;MY[1680:]=(W+2*E0)/880
GP=np.zeros((AH,AW));GP[:800]=R.gaps(*side(sx,sz));GP[800:1680,1024:]=R.gaps(*rear2(fy,fz))[:,::-1]
LP=soft_mask((im.shape[1],im.shape[0]),[[(200,184),(286,230),(276,248),(240,244),(200,226),(196,204)],mirror([(200,184),(286,230),(276,248),(240,244),(200,226),(196,204)],419),[(40,716),(88,678),(160,672),(128,700),(62,716)],[(1040,186),(1062,162),(1146,160),(1138,182),(1090,188),(1050,198)],mirror([(1040,186),(1062,162),(1146,160),(1138,182),(1090,188),(1050,198)],1255.5),[(724,650),(800,640),(810,668),(752,672)]])[...,None];sl=lambda a,b:samp2(LP,a,b)[...,0];LM=np.zeros((AH,AW));LM[:800]=sl(*side(sx,sz));LM[800:1680,:1024]=sl(*front2(fy,fz));LM[800:1680,1024:]=sl(*rear2(fy,fz))[:,::-1]
HA[762:800,0:40]=0
HD=np.zeros((AH,AW));HD[:800]=R.fine(*side(sx,sz));HD[800:1680,:1024]=R.fine(*front2(fy,fz));HD[800:1680,1024:]=R.fine(*rear2(fy,fz))[:,::-1];HD[1680:]=R.fine(*top(tx,ty))
nrm=normal_map(gaussian_filter(HA,1.2)+HD,MX,MY)
def ibox(view,x0,x1,y0,y1): # source pixel box -> atlas-local box
    if view=='S': return ((np.interp(x0,[31,184,709,817],[0,FX,RX,L])+E0)/(L+2*E0)*2048,(np.interp(x1,[31,184,709,817],[0,FX,RX,L])+E0)/(L+2*E0)*2048,(H+E0-(868-y0)*H/323)/(H+2*E0)*800,(H+E0-(868-y1)*H/323)/(H+2*E0)*800)
    c,k=(1255.5,W/473);f=lambda p:(p-c)*k
    return ((f(x0)+W/2+E0)/(W+2*E0)*1024,(f(x1)+W/2+E0)/(W+2*E0)*1024,(H+E0-(438-y0)*H/396)/(H+2*E0)*880,(H+E0-(438-y1)*H/396)/(H+2*E0)*880)
B=B[:,::-1]   # store rear as seen from behind: atlas u grows to image right
RL=[(1040,1148,158,206),(1362,1472,158,206),(1062,1120,288,302),(1390,1446,288,302),(1078,1116,336,362),(1394,1432,336,362),(1210,1300,58,72)]
SL=[(722,812,630,678)]
Sp=fix(S,[ibox('S',*b) for b in SL]);Fp=fix(F,[]);Bp=fix(B,[ibox('B',*b) for b in RL])
Tp=fix(T,[(1960,2048,0,880)]);_n=((tx<.50)&(abs(ty)<.86))|((tx<.80)&(abs(ty)>.48)&(abs(ty)<.86));_tl=_n;Tp[1][_n]=1;Tp[2][_n]=.72   # lamps and grille belong to the front picture only
at=np.zeros((AH,AW,3));pm=np.zeros((AH,AW));gm=np.zeros((AH,AW))
for (I,p,g),(x,y) in zip((Sp,Fp,Bp,Tp),((0,0),(0,800),(1024,800),(0,1680))):
    h,w=p.shape;at[y:y+h,x:x+w]=I;pm[y:y+h,x:x+w]=p;gm[y:y+h,x:x+w]=g
# lamps: R = tail/brake, G = head/DRL
em=np.zeros((AH,AW,3))
def lamp(I,oy,ox,boxes,ch,thr):
    for x0,x1,y0,y1 in boxes:
        a=slice(int(y0),int(y1)),slice(int(max(x0,0)),int(x1));q=I[a]
        v=np.clip((q[...,0]-np.maximum(q[...,1],q[...,2])-thr)/.35,0,1) if ch==0 else np.clip((q.min(-1)-thr)/.25,0,1)
        em[a[0].start+oy:a[0].start+oy+v.shape[0],a[1].start+ox:a[1].start+ox+v.shape[1],ch]=v
lamp(B,800,1024,[ibox('B',*b) for b in RL[:2]+RL[-1:]],0,.12);lamp(S,0,0,[ibox('S',*b) for b in SL],0,.12)
iz=lambda y:np.interp((440-y)*H/402,FZ[1],FZ[0]);fb=lambda x0,x1,y0,y1:(((x0-419)*W/498+W/2+E0)/(W+2*E0)*1024,((x1-419)*W/498+W/2+E0)/(W+2*E0)*1024,(H+E0-iz(y0))/(H+2*E0)*880,(H+E0-iz(y1))/(H+2*E0)*880)
lamp(F,800,0,[fb(196,286,182,248),fb(552,642,182,248),fb(190,238,262,340),fb(600,652,262,340)],1,.5);lamp(S,0,0,[ibox('S',40,162,670,724)],1,.55)
bg=(at.max(-1)-at.min(-1)<.06)&(at.mean(-1)>.42)      # studio backdrop that bleeds in at grazing texels -> dark trim
bg[:800]&=(sz<.30)|(sz>1.0)|(sx<.12)|(sx>L-.10);bg[800:1680]&=np.tile(np.abs(fy)>.70,(1,2));
from scipy.ndimage import binary_dilation
bg=binary_dilation(bg,iterations=3);pm[bg]=0;at[bg]=.03
_b=np.interp(sx,X0([20,31,45,88,110,160,213,240]),(868-np.array([716,712,698,679,671,658,648,640]))*H/323);_n=(sz>_b-.006)&(sx<1.0);pm[:800][_n]=1;gm[:800][_n]=.72   # above the bonnet line the side picture shows only backdrop
_n=(sx>X0(274))&(sx<X0(338))&(sz>(868-694)*H/323)&(sz<(868-655)*H/323)&(pm[:800]>.5);gm[:800][_n]=.72;pm[1680:][_tl]=1;gm[1680:][_tl]=.72;red=np.array([.62,.012,.03]);gm=np.clip(level(gm,pm*(gm>.2),to=.72),0,1);gm*=1-.8*GP;at*=(1-.8*GP)[...,None];pm[762:800,0:40]=1;gm[762:800,0:40]=.72
base=at*(1-pm[...,None])*.85+pm[...,None]*red*(gm[...,None]/.72)
sr=lambda a:Image.fromarray((np.clip(a,0,1)*255).astype('uint8'))
base_img=sr(base)
mask=sr(np.dstack([pm,gm,np.maximum(em[...,0],0)]));emi=sr(em)
lu=at.mean(-1);tyr=np.zeros((AH,AW));tyr[:800]=sz<.27;tyr[800:1680]=np.tile(fz<.40,(1,2));tyr*=1-pm;rough=pm*.28+(1-pm)*(.10+.5*tyr);coat=np.clip(1-tyr,0,1);orm=np.dstack([coat,rough,pm*.55])   # R clear coat, G roughness, B metal flake
# ---------- silhouettes
def fg(a): return (a.max(-1)-a.min(-1)>.12)|(a.mean(-1)<.42)
xs=np.unique(np.concatenate([np.linspace(0,.05,5),np.linspace(.05,.6,20),np.linspace(.6,3.5,64),np.linspace(3.5,3.94,18),np.linspace(3.94,L,5)]))
sm=fg(im[471:,:835]);tp=[]
for x in xs:
    c=int(round(side(x,0)[0]));c=min(max(c,33),815);col=sm[:,c-1:c+2].all(1);r=np.where(col[60:360])[0]+60
    run=[i for i in r if col[i:i+14].all()];tp.append((868-(run[0]+471))*H/323 if run else np.nan)
tp=np.array(tp);q=np.isnan(tp);tp[q]=np.interp(xs[q],xs[~q],tp[~q]);tp=np.minimum(tp,1.523)
i1=(xs>3.62)&(xs<3.80);tp=gaussian_filter1d(tp,1.0)
bt=np.interp(xs,[0,.12,.45,3.4,3.8,L],[.222,.195,.17,.17,.24,.34])
tm=fg(im[471:,836:]);hwp=[]
for x in xs:
    c=int(round(top(x,0)[0]-836));c=min(max(c,57),783);r=np.where(tm[56:392,c])[0];hwp.append((r[-1]-r[0])/2*W/335 if len(r) else .2)
hwp=np.array(hwp);bad=(xs>1.2)&(xs<1.75);hwp[bad]=np.interp(xs[bad],xs[~bad],hwp[~bad]);hwp=np.minimum(gaussian_filter1d(hwp,1.2),W/2);hwp=np.maximum(hwp,.12)
hwp[0]=min(hwp[0],.45)
zz=np.linspace(.15,H,60);fm=fg(im[:470,:835]);S0=[]
for z in zz:
    r=int(round(front(0,z)[1]));c=np.where(fm[min(r,469),160:680])[0]+160
    c=c[(c>168)&(c<670)];S0.append((c[-1]-c[0])/2*W/498 if len(c) else np.nan)
hwp=np.nan_to_num(hwp,nan=.4);S0=np.array(S0);b=(zz>.96)&(zz<1.24);b|=np.isnan(S0);S0[b]=np.interp(zz[b],zz[~b],S0[~b]);S0=gaussian_filter1d(S0,1.2)
prof=lambda z:np.interp(z,zz,S0)/S0.max()
print('top z',np.round(tp[::9],2),'\nhalf w',np.round(hwp[::9],2),'\nprofile',np.round(S0[::6],2))
# ---------- loft: ring = bottom centre -> sill -> side -> crown -> top centre (left half), mirrored
NS,NC,NB=26,14,3;rings=[]
for x,zt,zb,hw in zip(xs,tp,bt,hwp):
    zt=max(zt,zb+.12);r=min(.10,(zt-zb)*.35);zs=zt-r
    ring=[(hw*prof(max(zb,.3))*.92*i/NB,zb) for i in range(NB)]
    for i in range(NS):
        t=i/(NS-1);z=zb+(zs-zb)*t;y=hw*prof(max(z,.3))*(1-.10*max(0,1-(z-zb)/.12)**2);ring.append((y,z))
    ys=ring[-1][0]
    for i in range(1,NC+1):
        a=i/NC*np.pi/2;ring.append((ys*np.cos(a)**.62 if i<NC else 0,zs+r*np.sin(a)**.8))
    rings.append(ring)
V=np.array(rings);nx,nr=V.shape[:2]
P=np.zeros((nx,2*nr-1,3))
for i in range(nx):
    P[i,:nr,0]=xs[i];P[i,:nr,1]=V[i,:,0];P[i,:nr,2]=V[i,:,1]
    P[i,nr:,0]=xs[i];P[i,nr:,1]=-V[i,::-1,0][1:];P[i,nr:,2]=V[i,::-1,1][1:]
nm=P.shape[1];pos=P.reshape(-1,3);idx=lambda i,j:i*nm+j
tri=[]
for i in range(nx-1):
    for j in range(nm-1): a,b,c,d=idx(i,j),idx(i,j+1),idx(i+1,j),idx(i+1,j+1);tri+=[(a,b,c),(b,d,c)]
# end caps
for i,s in((0,0),(nx-1,1)):
    for j in range(nr-1):
        a,b,c,d=idx(i,j),idx(i,j+1),idx(i,nm-1-j),idx(i,nm-2-j);q=[(a,c,b),(b,c,d)];tri+=[t[::-1] for t in q] if s else q
tri=np.array(tri)
def fnorm(p,t): return np.cross(p[t[:,1]]-p[t[:,0]],p[t[:,2]]-p[t[:,0]])
fnv=fnorm(pos,tri)
if (fnv[:,1]*pos[tri].mean(1)[:,1]).sum()<0: tri=tri[:,::-1];fnv=-fnv
N=np.zeros_like(pos);[np.add.at(N,tri[:,k],fnv) for k in range(3)]
N/=np.linalg.norm(N,axis=1)[:,None]+1e-9
# per-face planar projection
fq=np.repeat(fnv[::2]+fnv[1::2],2,0);fn=fq/(np.linalg.norm(fq,axis=1)[:,None]+1e-12);cen=pos[tri].mean(1);cen=np.repeat((cen[::2]+cen[1::2])/2,2,0)   # whole quads share a view: no saw-tooth seams
uv_s=lambda p:np.c_[(p[:,0]+E0)/(L+2*E0)*2048,(H+E0-p[:,2])/(H+2*E0)*800]
uv_f=lambda p:np.c_[(p[:,1]+W/2+E0)/(W+2*E0)*1024,(H+E0-p[:,2])/(H+2*E0)*880+800]
uv_r=lambda p:np.c_[(-p[:,1]+W/2+E0)/(W+2*E0)*1024+1024,(H+E0-p[:,2])/(H+2*E0)*880+800]
uv_t=lambda p:np.c_[(p[:,0]+E0)/(L+2*E0)*2048,(W/2+E0-p[:,1])/(W+2*E0)*880+1680]
sc=np.c_[np.abs(fn[:,1])*1.0,np.where(fn[:,0]<0,-fn[:,0],0)*1.05,np.where(fn[:,0]>0,fn[:,0],0)*1.05,np.abs(fn[:,2])*.95]
ch=sc.argmax(1);ch[(fn[:,2]<-.5)]=4
ch[(ch==0)&(cen[:,0]<1.0)&(cen[:,2]>.80)&(fn[:,2]>.45)]=3   # bonnet shoulder: the side picture would smear over it
ch[(cen[:,0]<np.where(cen[:,2]>.70,.31,.44))&(cen[:,2]<.94)&(np.abs(cen[:,1])<.80)&(ch!=4)&(fn[:,2]<.985)]=1
ch[(cen[:,0]>3.55)&(np.abs(cen[:,1])<.62)&(ch!=4)&(cen[:,2]<1.40)]=2
fcut=(ch==4)&((np.abs(cen[:,0]-FX)<.36)|(np.abs(cen[:,0]-RX)<.36))&(np.abs(cen[:,1])>.54);ch[fcut|(ch==4)&(np.abs(cen[:,1])<.8)]=9
OP,ON,OU,OI,OS=[],[],[],[],[];n0=0
for k,f in((0,uv_s),(1,uv_f),(2,uv_r),(3,uv_t)):
    t=tri[ch==k];u,inv=np.unique(t,return_inverse=True);p=pos[u];OP.append(p);ON.append(N[u]);OU.append(f(p)/[AW,AH]);OI.append(inv.reshape(-1,3)+n0);OS.append(np.full(len(u),k==0));n0+=len(u)
AR=.352;arch=lambda p:np.min([np.where(p[:,2]>WR,np.hypot(p[:,0]-w,p[:,2]-WR),abs(p[:,0]-w)) for w in(FX,RX)],0)-AR
P2,N2,U2,T2,lip,P0=K.refine(*map(np.concatenate,(OP,ON,OU,OI)),HA,(AW,AH),.002,arch,np.concatenate(OS),lip=(None,1,.014),base=True)
class Pal(Kit): pass
class Paint(Kit):                 # parts in body colour use a flat painted patch of the body texture
    def __init__(s): super().__init__();s.uv=lambda m:np.array([20/AW,781/AH])
body=Paint();body.raw(P2,N2,U2,T2,body=1);m=Pal();m.add(lip,'gloss',ang=70);u=tri[ch==4];m.raw(pos,N,np.tile(K.pal_uv('plastic'),(len(pos),1)),u)
lens=Pal();k=(samp2(LM[...,None],U2[:,0]*AW-.5,U2[:,1]*AH-.5)[:,0]>.5)[T2].all(1);lens.raw(P0,N2,np.zeros((len(P0),2)),T2[k],(0,1),1)
S=K.Surf(pos,tri);X=lambda px:np.interp(px,[31,184,709,817],[0,FX,RX,L]);Zs=lambda py:(868-py)*H/323;Zf=lambda py:np.interp((440-py)*H/402,FZ[1],FZ[0])
sidep=lambda l,s,lift=0,step=4:S.path([(X(a),3*s,Zs(b)) for a,b in K.densify(l,step)],(0,-s,0),lift)
frontp=lambda l,lift=0,step=5:S.path([(-2,(a-419)*W/498,Zf(b)) for a,b in K.densify(l,step)],(1,0,0),lift)
rearp=lambda l,lift=0,step=5:S.path([(9,(1255.5-a)*W/473,(438-b)*H/396) for a,b in K.densify(l,step)],(-1,0,0),lift)
topp=lambda l,lift=0,step=5:S.path([((a-890)*L/731,(b-694.5)*W/335,4) for a,b in K.densify(l,step)],(0,0,-1),lift)
# ---------- wheel: tyre, rim, five split spokes (outlines from the sheet) on a dark carrier, disc, caliper, bolts
wh=Pal();wh.lv=(0,1);rim=.2205;K.tyre(wh,WR,TW,rim,96,4);K.rimset(wh,rim,TW,0,'machined','dark',72)
A=[(-.055,.20),(.035,.20),(.022,.55),(.012,.965),(-.05,.965),(-.235,.93),(-.150,.74),(-.05,.50)];Bk=[(.055,.21),(.105,.29),(.135,.53),(.225,.72),(.40,.865),(.30,.92),(.145,.96),(.085,.62)]
sc=lambda q,k=rim:Polygon([(x*k,y*k) for x,y in q]).buffer(-.002).buffer(.004,3).buffer(-.002,3).simplify(.0003);f5=np.arange(5)*2*np.pi/5
from shapely.affinity import rotate
from shapely.ops import unary_union
car=unary_union([Point(0,0).buffer(rim*.945,48).difference(Point(0,0).buffer(rim*.86,48)),Point(0,0).buffer(rim*.27,32)]+[rotate(unary_union([sc(A),sc(Bk),sc([(-.02,.2),(.09,.2),(.12,.9),(-.02,.9)])]).buffer(.009),-np.degrees(a),origin=(0,0)) for a in f5]).buffer(-.006).buffer(.006,4).simplify(.0005)
K.plate(wh,car,.040,.030,'dark',.005,4)
for q in(A,Bk): K.plate(wh,sc(q),.064,.012,'machined',.0025,4,f5)
wh.add(lathe([(1e-3,.074),(.026,.0735),(.031,.071),(.034,.064),(.05,.062),(.058,.054)],48),'gloss',ang=50);wh.lv=(0,0);K.plate(wh,Point(0,0).buffer(.022,24).difference(Point(0,0).buffer(.018,24)),.0725,.0025,'chrome',.0006,2);K.plate(wh,Polygon([(-.013,.008),(.013,.008),(.013,.004),(.0025,.003),(.002,-.014),(-.002,-.014),(-.0025,.003),(-.013,.004)]),.0725,.0025,'chrome',.0005,2);K.nuts(wh,5,.045,.058,.0095,'steel');K.brake(wh,.130,.0,'grey');K.farwheel(wh,WR,TW,rim)
# ---------- exterior parts
def mirr(k): return lambda v:np.c_[v[:,0]+.030*(v[:,1]*k>0)*(v[:,0]<0)+.008*(v[:,1]*k>0),v[:,1],v[:,2]*np.where(v[:,1]*k>0,.74,1)+.012*(v[:,1]*k>0)]
for s in(1,-1):
    c=[1.405,s*.945,1.045];m.add(box(c,[.078,.112,.074],.052,5,warp=mirr(s)),'gloss',ang=60);m.add(box([c[0]+.004,c[1],c[2]-.062],[.074,.106,.022],.017,4,warp=mirr(s)),'plastic',ang=60);m.add(box([c[0]+.077,c[1]+s*.002,c[2]-.004],[.005,.092,.058],.004,3,warp=mirr(s)),'mirror')
    m.add(tube([(c[0]-.070,s*.90,c[2]-.028),(c[0]-.062,s*.98,c[2]-.02),(c[0]-.03,s*1.045,c[2]-.012)],[.005,.006,.004],10,1),'amber',lv=(0,0));m.add(tube([(1.41,s*.90,.985),(1.42,s*.84,.955),(1.43,s*.77,.965)],[.024,.026,.034],16,.6),'gloss')
    q,g=S.ray((X(452),3*s,Zs(680)),(0,-s,0));P_,T_=prism([(s*a*.0049,-b*.0049) for a,b in((-26,0),(-22,-3.6),(-8,-5.6),(10,-5.6),(22,-3.6),(26,-.5),(25,2.6),(12,4.2),(-10,4.2),(-22,2.8))],.026,.010,5);body.add((P_,T_),'paint',q+g*.004+[0,0,.004],K.frame(g),lv=(0,1))
    for l in([(332,655),(338,632),(358,608),(386,589),(416,576),(448,568),(490,563),(481,640),(420,649),(332,655)],[(517,641),(521,563),(620,566),(654,582),(655,627),(517,641)]): m.add(tube(sidep(l,s,.001,6),.0045,8,1,0),'gloss',lv=(0,0))
    m.add(tube(sidep([(270,818),(612,814)],s,-.004,14),.012,10,1,0),'plastic')
    for w in(FX,RX):
        a=np.linspace(-.35,np.pi+.35,33);q,g,t=ribbon([[(w+np.cos(i)*.362,s*y,WR+np.sin(i)*.362) for y in(.80,.66,.52)] for i in a]);m.add((q,t),'plastic');m.add(box([w,s*.51,.46],[.355,.012,.24],.004),'plastic')
    m.add(tube(frontp([(419-s*223,228),(419-s*180,246),(419-s*139,252),(419-s*78,262),(419,266)],.002,8),.0042,8,1,0),'chrome');m.add(tube(topp([(1066,694.5-s*104),(1080,694.5-s*8)] if s>0 else [(1062,694.5+s*70),(1072,694.5+s*4)],.012,8) if 0 else topp([(1048,590 if s>0 else 690),(1062,686 if s>0 else 792)],.013,8),.006,8,1,0),'plastic',lv=(0,1))
q=np.array([S.ray((-2,y,.255),(1,0,0))[0] for y in np.linspace(-.80,.80,33)]);m.add(tube(q+[.012,0,-.045],[.022]*33,12,.8,0),'plastic');q=np.array([S.ray((9,y,.36),(-1,0,0))[0] for y in np.linspace(-.72,.72,25)]);m.add(tube(q+[-.012,0,-.02],[.022]*25,12,.8,0),'plastic')   # lower lips
for y,a,b in((334,268,570),(346,250,588),(358,246,592)): m.add(tube(frontp([(a,y),(b,y)],-.006,14),.007,8,.7,0),'plastic',lv=(0,1))
def badge(q,g,k=1):
    e=lambda a,b:Polygon([(a*np.cos(t),b*np.sin(t)) for t in np.linspace(0,2*np.pi,56,endpoint=False)]);r=e(.066*k,.046*k).difference(e(.059*k,.039*k));st=Polygon([(x*k,y*k) for x,y in((-.05,.022),(-.02,.029),(.02,.029),(.05,.022),(.045,.014),(.016,.020),(.0075,.012),(.006,-.041),(-.006,-.041),(-.0075,.012),(-.016,.020),(-.045,.014))])
    for w in(r,st): P_,T_=prism(w,.008,.002,3);m.add((P_,T_),'chrome',q+g*.004,K.frame(g),lv=(0,1))
badge(*S.ray((-2,0,Zf(245)),(1,0,0)));badge(*S.ray((9,0,(438-175)*H/396),(-1,0,0)),.95)
q=rearp([(1254,146),(1172,137)],.016,8);m.add(tube(q,.007,10,1,0),'plastic',lv=(0,1));m.add(ball(q[0],[.02,.024,.024],16),'plastic',lv=(0,1))
z0=S.ray((3.17,0,4),(0,0,-1))[0][2];m.add(tube([(3.13,0,z0),(3.17,0,z0+.028),(3.30,0,z0+.17)],[.022,.010,.003],12,1),'plastic')
m.add(box([2,0,.30],[1.60,.42,.10],.03),'plastic');m.add(box([3.45,.1,.27],[.24,.34,.06],.03),'iron')
CX=(FX+RX)/2;cv=lambda p,n:(np.c_[p[:,1],p[:,2],CX-p[:,0]],np.c_[n[:,1],n[:,2],-n[:,0]]);wv=lambda p,n:(np.c_[p[:,0],p[:,2],p[:,1]],np.c_[n[:,0],n[:,2],n[:,1]])
BL=K.lods(body,(62000,15000,3200),(.0002,.0015,.006),cv);ML=K.lods(m,(0,0,0),conv=cv,parts=(.7,.3,.2));WL=K.lods(wh,(0,0,0),conv=wv,parts=(.42,.13,1));LL=K.lods(lens,(4000,900,300),conv=cv) if 0 else [tuple(x) for x in (lambda p,n,u,t:[(*cv(p,n),u,t)])(*lens.out(0))]
_p,_n,_u,_t=LL[0];_t=K.simp(_p,_n,K.fixwind(_p,_n,_t),1600,.0004);LL=[(_p,_n,_u,_t)];i,j=np.unique(LL[0][3],return_inverse=True);LL=[(LL[0][0][i],LL[0][1][i],LL[0][2][i],K.fixwind(LL[0][0][i],LL[0][1][i],j.reshape(-1,3)))]
_b,_m=BL[0],ML[0];BL=K.detail(BL,body,cv,[_m]);ML=K.detail(ML,m,cv,[_b]);WL=K.detail(WL,wh,wv,ground=False)
pa,po=[Image.fromarray(x) for x in K.pal_img()];wpos=[('Wheel_FL',TRACK/2,CX-FX),('Wheel_FR',-TRACK/2,CX-FX),('Wheel_RL',TRACK/2,CX-RX),('Wheel_RR',-TRACK/2,CX-RX)]
def glb(path,skinned):
    G=K.GLB();b,o,n,e=G.image(base_img,'JPEG',93),G.image(sr(orm).resize((1024,1280),Image.LANCZOS),'JPEG',92),G.image(nrm,'JPEG',94),G.image(emi.resize((1024,1280)),'PNG');cp,co=G.image(pa.convert('RGB'),'PNG'),G.image(po,'PNG')
    G.mat=[dict(K.coat_mat('CarBody',b,o,n),emissiveTexture=e,emissiveFactor=[0,0,0]),K.coat_mat('CarTrim',cp,co),K.coat_mat('CarWheel',cp,co),dict(name='CarLens',alphaMode='BLEND',pbrMetallicRoughness=dict(baseColorFactor=[.30,.34,.38,.07],metallicFactor=0,roughnessFactor=.03))]
    if skinned:
        ue=lambda a:np.c_[a[:,2],a[:,1],-a[:,0]];q=lambda m:(ue(m[0]),ue(m[1]),m[2],m[3]);pr=[G.prim(q(BL[0]),0,0),G.prim(q(ML[0]),1,0),G.prim(q(LL[0]),3,0)]
        for k,(_,x,z) in enumerate(wpos): r=1 if x>0 else -1;p,n_,u_,t_=WL[0][:4];pr.append(G.prim((ue(p*[r,1,r]+[x,WR,z]),ue(n_*[r,1,r]),u_,t_),2,k+1))
        G.mesh=[dict(name='SK_Altroz',primitives=pr)];G.nodes=[dict(name='Altroz',mesh=0,skin=0),dict(name='Root',children=[2,3,4,5])]+[dict(name=a,translation=[z,WR,-x]) for a,x,z in wpos]
        ib=np.array([np.eye(4)]+[[[1,0,0,0],[0,1,0,0],[0,0,1,0],[-z,-WR,x,1]] for _,x,z in wpos],'<f4').reshape(-1,16);G.skins=[dict(joints=[1,2,3,4,5],skeleton=1,inverseBindMatrices=G.acc(ib,5126,'MAT4',None))];return G.save(path,'build_car.py',[0,1])
    for i in range(3): x='' if i==0 else f'_LOD{i}';G.mesh+=[dict(name='Body'+x,primitives=[G.prim(BL[i],0),G.prim(ML[i],1)]+([G.prim(LL[0],3)] if i==0 else [])),dict(name='Wheel'+x,primitives=[G.prim(WL[i],2)])]
    G.nodes=[dict(name='Body',mesh=0)]+[dict(name=a,mesh=1,translation=[x,WR,z],**({} if x>0 else dict(rotation=[0,1,0,0]))) for a,x,z in wpos]+[dict(name=G.mesh[i]['name'],mesh=i) for i in range(2,6)];return G.save(path,'build_car.py')
print('KB',glb(out+'/altroz.glb',False),glb(out+'/SK_Altroz.glb',True));mask.resize((1024,1280)).save(out+'/altroz_mask.png',optimize=True)
print('tris body',[len(x[3]) for x in BL],'trim',[len(x[3]) for x in ML],'wheel',[len(x[3]) for x in WL],'lens',len(LL[0][3]))
