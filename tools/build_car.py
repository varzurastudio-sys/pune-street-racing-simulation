"""Builds the hatchback GLB (static + skinned) from the four-view reference sheet. usage: build_car.py ref01 outdir
Metric targets (published): 3.990 x 1.755 x 1.523 m, wheelbase 2.501 m, 16in wheels."""
import sys,json,struct,io
import numpy as np
from PIL import Image,ImageFilter
from scipy.ndimage import gaussian_filter,gaussian_filter1d
from relief import Relief,normal_map,mirror
src,out=sys.argv[1:3]; im=np.asarray(Image.open(src).convert('RGB')).astype(float)/255
L,W,H=3.99,1.755,1.523; FX,RX=.80,3.301; WR=.315; TW=.195; TRACK=1.505
# metric -> pixel for each view
side=lambda x,z:(np.interp(x,[0,FX,RX,L],[31,184,709,817]),868-z*(868-545)/H)
front=lambda y,z:(419+y*(668-170)/W,440-z*(440-38)/H)     # y>0 = car's left = image right
rear=lambda y,z:(1255.5-y*(1492-1019)/W,438-z*(438-42)/H)
top=lambda x,y:(890+x*(1621-890)/L,694.5-(-y)*(862-527)/W)
AW,AH=2048,2560
# atlas rows: side 2048x800 | front 1024x880 , rear 1024x880 | top 2048x880    margins built in
E0=.06
def samp(px,py):
    px=np.clip(px,0,im.shape[1]-1.01);py=np.clip(py,0,im.shape[0]-1.01);x0=px.astype(int);y0=py.astype(int);fx=(px-x0)[...,None];fy=(py-y0)[...,None]
    return (im[y0,x0]*(1-fx)+im[y0,x0+1]*fx)*(1-fy)+(im[y0+1,x0]*(1-fx)+im[y0+1,x0+1]*fx)*fy
def grid(w,h,u0,u1,v0,v1): return np.meshgrid(np.linspace(u0,u1,w),np.linspace(v1,v0,h))
sx,sz=grid(2048,800,-E0,L+E0,-E0,H+E0); S=samp(*side(sx,sz))
fy,fz=grid(1024,880,-W/2-E0,W/2+E0,-E0,H+E0); F=samp(*front(fy,fz)); B=samp(*rear(fy,fz))
tx,ty=grid(2048,880,-E0,L+E0,-W/2-E0,W/2+E0); T=samp(*top(tx,ty))
def fix(I,lamps):
    mx=I.max(-1);mn=I.min(-1);sat=(mx-mn)/(mx+1e-4);red=(I[...,0]-np.maximum(I[...,1],I[...,2]))
    paint=np.clip((sat-.45)/.2,0,1)*np.clip((red-.06)/.08,0,1)
    for x0,x1,y0,y1 in lamps: paint[int(y0):int(y1),int(x0):int(x1)]=0
    paint=gaussian_filter(paint,1)
    lum=I@np.array([.5,.3,.2]);w=gaussian_filter(paint,14)+1e-3
    lo=gaussian_filter(lum*paint,14)/w; det=np.clip(lum/(lo+.02),.25,1.25)        # shut lines, badges
    lo2=gaussian_filter(lum*paint,60)/(gaussian_filter(paint,60)+1e-3);form=np.clip(lo/(lo2+.02),.7,1.25) # sculpted creases
    g=np.clip(det*form*.72,0,1)
    return I,paint,g
def px(fn,a,b,w,h,u0,u1,v0,v1): return None
def rs(fn): return fn
# ---------- bevels traced on the sheet: glass, lamps, grille, body creases, shut lines
R=Relief(im)
for p in([(332,655),(386,600),(440,576),(492,563),(482,640),(420,650)],[(516,641),(520,563),(620,566),(655,581),(655,628)]): R.panel(p,-.003,4)
R.crease([(40,716),(120,690),(200,676),(300,674),(480,655),(600,638),(690,628),(740,640)],.014,11);R.crease([(276,796),(400,784),(520,776),(618,775)],.014,9);R.crease([(268,742),(420,730),(560,712),(640,680),(700,650)],.012,11);R.crease([(560,742),(600,706),(650,676),(720,668),(790,690)],.012,9)
arc=lambda x,y,r,a,b:[(x+r*np.cos(t),y-r*np.sin(t)) for t in np.radians(np.linspace(a,b,40))]
for x in(184,709): R.crease(arc(x,801,70,-8,188),.016,4);R.crease(arc(x,801,92,10,165),.01,8)
R.rect(426,674,478,692,-.016,5,8);R.rect(430,678,474,686,.02,3,3);R.panel([(40,716),(88,678),(160,672),(128,700),(62,716)],.012,4);R.panel([(50,744),(88,733),(74,784),(60,776)],-.02,4);R.panel([(724,650),(800,640),(810,668),(752,672)],.016,5);R.disc(741,690,19,-.006,3);R.crease([(740,752),(790,742),(812,700)],.012,7)
for m in(0,1):
    f=lambda p:mirror(p,419) if m else p
    R.panel(f([(200,184),(286,230),(276,248),(240,244),(200,226),(196,204)]),.014,5);R.panel(f([(188,262),(238,294),(216,336),(192,338)]),-.024,5);R.crease(f([(288,154),(262,184),(246,204)]),.016,7);R.crease(f([(172,250),(240,268),(300,275)]),.012,8);R.crease(f([(176,366),(232,376),(280,380)]),.012,5)
R.panel([(286,222),(552,222),(560,240),(500,260),(419,265),(338,260),(278,240)],-.016,4);R.disc(419,245,19,.02,4);R.panel([(262,322),(576,322),(606,350),(588,374),(250,374),(232,350)],-.024,5);[R.crease([(246,y),(592,y)],.01,2.5) for y in(334,346,358)];R.panel([(244,148),(272,56),(566,56),(594,148)],-.01,4)
for m in(0,1):
    f=lambda p:mirror(p,1255.5) if m else p
    R.panel(f([(1040,186),(1062,162),(1146,160),(1138,182),(1090,188),(1050,198)]),.018,5);R.panel(f([(1060,292),(1122,290),(1116,302),(1066,302)]),-.012,3);R.crease(f([(1022,300),(1050,270),(1080,262)]),.014,8);R.panel(f([(1084,356),(1100,338),(1114,340),(1108,358)]),.012,3)
R.panel([(1076,140),(1112,78),(1140,70),(1370,70),(1398,78),(1434,140),(1400,146),(1110,146)],-.012,4);R.crease([(1080,262),(1130,268),(1380,268),(1430,262)],.016,9);R.panel([(1090,372),(1128,332),(1382,332),(1420,372)],.014,4);R.disc(1255.5,175,18,.016,4);R.crease([(1100,212),(1180,206),(1330,206),(1410,212)],.012,6);R.grooves(1040,205,1470,330,.004,.12)
R.panel([(1086,566),(1218,574),(1212,694),(1218,804),(1086,822),(1070,694)],-.01,4);R.panel([(1560,570),(1600,590),(1608,694),(1600,800),(1560,812)],-.01,4)
for m in(0,1): f=lambda p:[(x,1389-y) for x,y in p] if m else p;R.crease(f([(915,612),(980,586),(1062,572)]),.016,9);R.crease(f([(1222,590),(1530,584)]),.008,5)
HA=np.zeros((AH,AW));HA[:800]=R(*side(sx,sz));HA[800:1680,:1024]=R(*front(fy,fz));HA[800:1680,1024:]=R(*rear(fy,fz))[:,::-1];HA[1680:]=R(*top(tx,ty));MX=np.full((AH,1),(L+2*E0)/2048);MX[800:1680]=(W+2*E0)/1024;MY=np.full((AH,1),(H+2*E0)/800);MY[800:1680]=(H+2*E0)/880;MY[1680:]=(W+2*E0)/880
nrm=normal_map(gaussian_filter(HA,1.2),MX,MY)
def ibox(view,x0,x1,y0,y1): # source pixel box -> atlas-local box
    if view=='S': return ((np.interp(x0,[31,184,709,817],[0,FX,RX,L])+E0)/(L+2*E0)*2048,(np.interp(x1,[31,184,709,817],[0,FX,RX,L])+E0)/(L+2*E0)*2048,(H+E0-(868-y0)*H/323)/(H+2*E0)*800,(H+E0-(868-y1)*H/323)/(H+2*E0)*800)
    c,k=(1255.5,W/473);f=lambda p:(p-c)*k
    return ((f(x0)+W/2+E0)/(W+2*E0)*1024,(f(x1)+W/2+E0)/(W+2*E0)*1024,(H+E0-(438-y0)*H/396)/(H+2*E0)*880,(H+E0-(438-y1)*H/396)/(H+2*E0)*880)
B=B[:,::-1]   # store rear as seen from behind: atlas u grows to image right
RL=[(1040,1148,158,206),(1362,1472,158,206),(1062,1120,288,302),(1390,1446,288,302),(1078,1116,336,362),(1394,1432,336,362),(1210,1300,58,72)]
SL=[(722,812,630,678)]
Sp=fix(S,[ibox('S',*b) for b in SL]);Fp=fix(F,[]);Bp=fix(B,[ibox('B',*b) for b in RL])
Tp=fix(T,[(1960,2048,0,880)])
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
fb=lambda x0,x1,y0,y1:(((x0-419)*W/498+W/2+E0)/(W+2*E0)*1024,((x1-419)*W/498+W/2+E0)/(W+2*E0)*1024,(H+E0-(440-y0)*H/402)/(H+2*E0)*880,(H+E0-(440-y1)*H/402)/(H+2*E0)*880)
lamp(F,800,0,[fb(196,286,182,248),fb(552,642,182,248),fb(190,238,262,340),fb(600,652,262,340)],1,.5);lamp(S,0,0,[ibox('S',40,162,670,724)],1,.55)
# alpha: wheel openings
al=np.ones((AH,AW))
for wx in(FX,RX):
    d=np.hypot((sx-wx),(sz-WR));cut=(d<.352)|((np.abs(sx-wx)<.352)&(sz<WR-.05))
    al[:800][cut]=0
bg=(at.max(-1)-at.min(-1)<.06)&(at.mean(-1)>.42)      # studio backdrop that bleeds in at grazing texels -> dark trim
bg[:800]&=(sz<.30)|(sz>1.0)|(sx<.12)|(sx>L-.10);bg[800:1680]&=np.tile(np.abs(fy)>.70,(1,2));
from scipy.ndimage import binary_dilation
bg=binary_dilation(bg,iterations=3);pm[bg]=0;at[bg]=.03
red=np.array([.62,.012,.03])
base=at*(1-pm[...,None])*.85+pm[...,None]*red*(gm[...,None]/.72)
sr=lambda a:Image.fromarray((np.clip(a,0,1)*255).astype('uint8'))
base_img=sr(np.dstack([base,al]));blur=0
mask=sr(np.dstack([pm,gm,np.maximum(em[...,0],0)]));emi=sr(em)
rough=np.where(pm>.5,.32,.18);orm=np.dstack([np.ones_like(pm),rough,pm*.45]);orm[:800][sz<.27]=[1,.6,0]
# wheel face (rectified from side view)
wv,wu=np.mgrid[-1:1:512j,-1:1:512j];face=samp(184+wu*67.5,801+wv*66.5)
# ---------- silhouettes
def fg(a): return (a.max(-1)-a.min(-1)>.12)|(a.mean(-1)<.42)
xs=np.unique(np.concatenate([np.linspace(0,.05,5),np.linspace(.05,.6,20),np.linspace(.6,3.5,64),np.linspace(3.5,3.94,18),np.linspace(3.94,L,5)]))
sm=fg(im[471:,:835]);tp=[]
for x in xs:
    c=int(round(side(x,0)[0]));c=min(max(c,33),815);col=sm[:,c-1:c+2].all(1);r=np.where(col[60:360])[0]+60
    run=[i for i in r if col[i:i+14].all()];tp.append((868-(run[0]+471))*H/323 if run else np.nan)
tp=np.array(tp);q=np.isnan(tp);tp[q]=np.interp(xs[q],xs[~q],tp[~q]);tp=np.minimum(tp,1.523)
i1=(xs>3.62)&(xs<3.80);tp=gaussian_filter1d(tp,1.0)
bt=np.interp(xs,[0,.12,.45,3.4,3.8,L],[.30,.20,.17,.17,.24,.34])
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
# keep fascia detail on the correct view
ch[(cen[:,0]<.30)&(cen[:,2]<.80)&(np.abs(cen[:,1])<.66)&(ch!=4)]=1
ch[(cen[:,0]>3.55)&(np.abs(cen[:,1])<.62)&(ch!=4)&(cen[:,2]<1.40)]=2
fcut=(ch==4)&((np.abs(cen[:,0]-FX)<.36)|(np.abs(cen[:,0]-RX)<.36))&(np.abs(cen[:,1])>.54);ch[fcut|(ch==4)&(np.abs(cen[:,1])<.8)]=9
OP,ON,OU,OI=[],[],[],[];n0=0
for k,f in((0,uv_s),(1,uv_f),(2,uv_r),(3,uv_t),(4,None)):
    t=tri[ch==k];u,inv=np.unique(t,return_inverse=True);p=pos[u]
    OP.append(p);ON.append(N[u]);OU.append(f(p)/[AW,AH] if f else np.full((len(u),2),[.35,790/AH]));OI.append(inv.reshape(-1,3)+n0);n0+=len(u)
bodyP,bodyN,bodyU,bodyI=map(np.concatenate,(OP,ON,OU,OI))
# ---------- simple solids (trim material)
class M:
    def __init__(s): s.p=[];s.n=[];s.u=[];s.i=[]
    def add(s,p,t,u=None,flat=True):
        p=np.asarray(p,float);t=np.asarray(t)
        if flat:
            q=p[t].reshape(-1,3);n=np.repeat(np.cross(q[1::3]-q[::3],q[2::3]-q[::3]),3,0);n/=np.linalg.norm(n,axis=1)[:,None]+1e-9
            uu=np.asarray(u)[t].reshape(-1,2) if u is not None else np.zeros((len(q),2));t=np.arange(len(q)).reshape(-1,3);p=q
        else: 
            n=np.zeros_like(p);f=np.cross(p[t[:,1]]-p[t[:,0]],p[t[:,2]]-p[t[:,0]]);[np.add.at(n,t[:,k],f) for k in range(3)];n/=np.linalg.norm(n,axis=1)[:,None]+1e-9;uu=np.zeros((len(p),2)) if u is None else np.asarray(u)
        o=sum(map(len,s.p));s.p.append(p);s.n.append(n);s.u.append(uu);s.i.append(t+o)
    def ell(s,c,r,pw=.7,n=18,rot=0):
        a,b=np.meshgrid(np.linspace(0,2*np.pi,n+1),np.linspace(-np.pi/2,np.pi/2,n//2+1));f=lambda v:np.sign(v)*np.abs(v)**pw
        p=np.stack([f(np.cos(b))*f(np.cos(a)),f(np.cos(b))*f(np.sin(a)),f(np.sin(b))],-1).reshape(-1,3)*r;ca,sa=np.cos(rot),np.sin(rot);p=np.c_[p[:,0]*ca-p[:,1]*sa,p[:,0]*sa+p[:,1]*ca,p[:,2]]+c
        t=[];m=n+1
        for i in range(n//2):
            for j in range(n): q=i*m+j;t+=[(q,q+1,q+m),(q+1,q+m+1,q+m)]
        s.add(p,t,flat=False)
    def box(s,c,h):
        c=np.array(c);h=np.array(h);p=np.array([[x,y,z] for x in(-1,1) for y in(-1,1) for z in(-1,1)])*h+c
        s.add(p,[(0,1,3),(0,3,2),(4,6,7),(4,7,5),(0,4,5),(0,5,1),(2,3,7),(2,7,6),(0,2,6),(0,6,4),(1,5,7),(1,7,3)])
    def out(s): return [np.concatenate(x) for x in(s.p,s.n,s.u,s.i)]
tr=M()
for sg in(1,-1):
    tr.ell([1.40,sg*.975,1.02],[.075,.125,.085],.62,rot=-sg*.12);tr.box([1.42,sg*.87,.975],[.035,.05,.02])
    for wx in(FX,RX):    # wheel-well liner
        a=np.linspace(-.35,np.pi+.35,20);p=[];t=[]
        for k,q in enumerate(a):
            for y in(.84,.56): p.append([wx+np.cos(q)*.356,sg*y,WR+np.sin(q)*.356])
        for k in range(19): q=2*k;t+=[(q,q+1,q+2),(q+1,q+3,q+2)]
        tr.add(p,t if sg<0 else [x[::-1] for x in t],flat=False)
        tr.box([wx,sg*.54,.47],[.36,.01,.26])
tr.box([2,0,.32],[1.65,.54,.13])
tr.box([3.2,0,1.60],[.004,.004,.07])
trim=tr.out()
def wheel():
    m=M();n=48;a=np.linspace(0,2*np.pi,n+1);w=TW/2;R=WR
    pr=[(R*.70,w*.80),(R*.80,w*1.0),(R*.94,w*.96),(R*.99,w*.80),(R,w*.55),(R,-w*.55),(R*.99,-w*.8),(R*.94,-w*.96),(R*.8,-w),(R*.7,-w*.8)]
    p=np.array([[np.cos(q)*r,y,np.sin(q)*r] for r,y in pr for q in a]);t=[]
    for i in range(len(pr)-1):
        for j in range(n): k=i*(n+1)+j;t+=[(k,k+n+1,k+1),(k+1,k+n+1,k+n+2)]
    m.add(p,np.array(t),np.full((len(p),2),[.5,.012]),flat=False)
    if (m.n[0]*np.c_[p[:,0],0*p[:,0],p[:,2]]).sum()<0: m.i[0]=m.i[0][:,::-1];m.n[0]=-m.n[0]
    f=[[0,w*.62,0]]+[[np.cos(q)*R*.70,w*.80,np.sin(q)*R*.70] for q in a];u=[[.5,.5]]+[[.5+np.cos(q)*.35,.5-np.sin(q)*.35] for q in a]
    m.add(f,[(0,i+2,i+1) for i in range(n)],u)
    if m.n[1][0][1]<0:m.i[1]=m.i[1][:,::-1];m.n[1]=-m.n[1]
    f=[[0,-w*.4,0]]+[[np.cos(q)*R*.72,-w*.8,np.sin(q)*R*.72] for q in a];m.add(f,[(0,i+1,i+2) for i in range(n)],np.full((n+2,2),[.5,.012]))
    return m.out()
wh=wheel()
# ---------- GLB:  glTF axes  x=car left(+y) , y=up , z=forward  ; origin on ground mid-wheelbase
CX=(FX+RX)/2
cv=lambda p:np.c_[p[:,1],p[:,2],CX-p[:,0]].astype('<f4');cn=lambda n:np.c_[n[:,1],n[:,2],-n[:,0]].astype('<f4')
def png(i,fmt='PNG',**k): b=io.BytesIO();i.save(b,fmt,**k);return b.getvalue()
def glb(path,skinned):
    ue=(lambda a:np.c_[a[:,2],a[:,1],-a[:,0]].astype('<f4')) if skinned else (lambda a:a)
    buf=bytearray();views=[];acc=[];img=[]
    def view(b,tgt=None):
        while len(buf)%4: buf.append(0)
        views.append(dict(buffer=0,byteOffset=len(buf),byteLength=len(b),**({'target':tgt} if tgt else {})));buf.extend(b);return len(views)-1
    def ac(a,ct,ty,tgt=34962):
        d=dict(bufferView=view(a.tobytes(),tgt),componentType=ct,count=len(a),type=ty)
        if ty=='VEC3': d.update(min=a.min(0).tolist(),max=a.max(0).tolist())
        acc.append(d);return len(acc)-1
    for b,mt in((png(base_img.resize((AW//1,AH//1)),'PNG',optimize=True),'image/png'),(png(sr(orm).resize((512,640)),'PNG'),'image/png'),(png(emi.resize((1024,1280)),'PNG',optimize=True),'image/png'),(png(sr(face),'JPEG',quality=92),'image/jpeg'),(png(nrm,'JPEG',quality=93,subsampling=0),'image/jpeg')): img.append(dict(bufferView=view(b),mimeType=mt))
    T=lambda i:dict(index=i)
    mats=[dict(name='CarBody',alphaMode='MASK',alphaCutoff=.5,pbrMetallicRoughness=dict(baseColorTexture=T(0),metallicRoughnessTexture=T(1)),emissiveTexture=T(2),normalTexture=T(4),emissiveFactor=[0,0,0],doubleSided=True),
          dict(name='CarTrim',doubleSided=True,pbrMetallicRoughness=dict(baseColorFactor=[.012,.012,.014,1],metallicFactor=0,roughnessFactor=.35)),
          dict(name='CarWheel',pbrMetallicRoughness=dict(baseColorTexture=T(3),metallicFactor=.25,roughnessFactor=.55))]
    pr=lambda p,n,u,i,m,j=None:dict(material=m,indices=ac(i.astype('<u4').reshape(-1),5125,'SCALAR',34963),attributes=dict(POSITION=ac(p,5126,'VEC3'),NORMAL=ac(n,5126,'VEC3'),TEXCOORD_0=ac(u.astype('<f4'),5126,'VEC2'),**({} if j is None else dict(JOINTS_0=ac(np.tile(np.array([j,0,0,0],'u1'),(len(p),1)),5121,'VEC4'),WEIGHTS_0=ac(np.tile(np.array([1,0,0,0],'<f4'),(len(p),1)),5126,'VEC4')))))
    wpos=[('Wheel_FL',TRACK/2,CX-FX),('Wheel_FR',-TRACK/2,CX-FX),('Wheel_RL',TRACK/2,CX-RX),('Wheel_RR',-TRACK/2,CX-RX)]
    p,n,u,i=wh;wp,wn=np.c_[p[:,1],p[:,2],p[:,0]].astype('<f4'),np.c_[n[:,1],n[:,2],n[:,0]].astype('<f4')
    f=np.cross(wp[i[:,1]]-wp[i[:,0]],wp[i[:,2]]-wp[i[:,0]]);wi=i if (f*wn[i[:,0]]).sum()>0 else i[:,::-1]
    bi=lambda P,N,I:(lambda f:I if (f*N[I[:,0]]).sum()>0 else I[:,::-1])(np.cross(P[I[:,1]]-P[I[:,0]],P[I[:,2]]-P[I[:,0]]))
    bp,bn=ue(cv(bodyP)),ue(cn(bodyN));tpv,tn=ue(cv(trim[0])),ue(cn(trim[1]))
    if skinned:
        prims=[pr(bp,bn,bodyU,bi(bp,bn,bodyI),0,0),pr(tpv,tn,trim[2],bi(tpv,tn,trim[3]),1,0)]
        for k,(_,x,z) in enumerate(wpos):
            s=1 if x>0 else -1;prims.append(pr(ue(wp*[s,1,s]+[x,WR,z]),ue(wn*[s,1,s]),u,wi,2,k+1))
        nodes=[dict(name='Altroz',mesh=0,skin=0),dict(name='Root',children=[2,3,4,5])]+[dict(name=a,translation=[z,WR,-x]) for a,x,z in wpos]
        ib=np.array([np.eye(4)]+[[[1,0,0,0],[0,1,0,0],[0,0,1,0],[-z,-WR,x,1]] for _,x,z in wpos],'<f4').reshape(-1,16)
        J=dict(meshes=[dict(name='SK_Altroz',primitives=prims)],nodes=nodes,skins=[dict(joints=[1,2,3,4,5],skeleton=1,inverseBindMatrices=ac(ib,5126,'MAT4',None))],scenes=[dict(nodes=[0,1])])
        views[acc[-1]['bufferView']].pop('target',None)
    else:
        J=dict(meshes=[dict(name='Body',primitives=[pr(bp,bn,bodyU,bi(bp,bn,bodyI),0),pr(tpv,tn,trim[2],bi(tpv,tn,trim[3]),1)]),dict(name='Wheel',primitives=[pr(wp,wn,u,wi,2)])],
               nodes=[dict(name='Body',mesh=0)]+[dict(name=a,mesh=1,translation=[x,WR,z],**({} if x>0 else dict(rotation=[0,1,0,0]))) for a,x,z in wpos],scenes=[dict(nodes=[0,1,2,3,4])])
    J.update(asset=dict(version='2.0',generator='build_car.py'),scene=0,accessors=acc,bufferViews=views,buffers=[dict(byteLength=len(buf))],materials=mats,images=img,textures=[dict(source=k,sampler=0) for k in range(5)],samplers=[dict(magFilter=9729,minFilter=9987,wrapS=33071,wrapT=33071)])
    while len(buf)%4: buf.append(0)
    J['buffers'][0]['byteLength']=len(buf);j=json.dumps(J,separators=(',',':')).encode();j+=b' '*(-len(j)%4)
    open(path,'wb').write(struct.pack('<III',0x46546C67,2,28+len(j)+len(buf))+struct.pack('<II',len(j),0x4E4F534A)+j+struct.pack('<II',len(buf),0x004E4942)+bytes(buf))
glb(out+'/altroz.glb',False);glb(out+'/SK_Altroz.glb',True);mask.resize((1024,1280)).save(out+'/altroz_mask.png',optimize=True)
print('tris',len(bodyI)+len(trim[3])+4*len(wh[3]))
