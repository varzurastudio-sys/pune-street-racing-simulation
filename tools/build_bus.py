"""City bus GLB from the four-view electric bus sheet: one mesh, one texture. usage: build_bus.py ref.webp out.glb  (needs bpy, see vehicle_kit.py)
9.5 x 2.5 x 3.33 m, proportions measured on the sheet. The sheet shows the door (left) side only; the right side is the same picture with the
doors replaced by windows and the lettering turned round. Texture alpha 0 = cut away (wheel arches)."""
import sys,json,struct,io
import numpy as np
from PIL import Image
from relief import Relief,normal_map,mirror,resample,ribbon
import vehicle_kit as K
from vehicle_kit import Kit,box,prism,tube,lathe,ball,rot
from shapely.geometry import Polygon,Point
from scipy.ndimage import label,distance_transform_edt,binary_dilation,gaussian_filter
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
for q in([(196,738),(196,830)],[(343,740),(343,830)],[(455,740),(455,830)],[(570,740),(570,830)],[(658,740),(658,822)],[(780,740),(780,826)],[(780,768),(870,768)]): R.gap(q)
OR=R.h.copy();OG=R.g.copy()
for x0 in(110,573): OR[2*622:2*735,2*x0:2*x0+170]=R.h[2*622:2*735,2*478:2*563];OR[2*735:2*832,2*x0:2*x0+170]=R.h[2*735:2*832,2*440:2*525]
RO=Relief(im);RO.h=OR;RO.g=OG
for x0 in(110,573): RO.g[2*735:2*832,2*x0:2*x0+170]=0
def samp(a,px,py):
    px=np.clip(px,0,1670.9);py=np.clip(py,0,939.9);x=px.astype(int);y=py.astype(int);u=(px-x)[...,None];v=(py-y)[...,None];return (a[y,x]*(1-u)+a[y,x+1]*u)*(1-v)+(a[y+1,x]*(1-u)+a[y+1,x+1]*u)*v
E0=.05;AW,AH=2048,2620;z1=H+E0
grid=lambda w,h,u0,u1,v0,v1:np.meshgrid(np.linspace(u0,u1,w),np.linspace(v1,v0,h))
sx,sz=grid(2048,640,-E0,L+E0,-E0,z1);fy,fz=grid(600,800,-W/2-E0,W/2+E0,-E0,z1);tx,ty=grid(2048,540,-E0,L+E0,-W/2-E0,W/2+E0)
at=np.zeros((AH,AW,4));at[...,3]=1;at[:640,:,:3]=samp(im,62+sx*S,853-sz*S);at[640:1280,:,:3]=samp(off,62+sx*S,853-sz*S)
at[1280:2080,:600,:3]=samp(im,433+fy*130.4,np.interp(fz,[0,.22,2.8,3.35],[452,421,57,14]));at[1280:2080,600:1200,:3]=samp(im,1285-fy*139,np.interp(fz,[0,.25,2.8,3.35],[455,403,74,13]))[:,::1]
at[2080:,:,:3]=samp(im,945+tx*700/L,715.5-ty*70)
for m in(0,1): [R.flutes([(x+8*np.cos(t),y+8*np.sin(t)) for t in np.linspace(0,6.1,20)],2.6,.002) for x,y in((866-x if m else x,y) for x,y in((285,328),(295,345),(307,369),(320,391),(309,304)))]
hh=np.zeros((AH,AW));hh[:640]=R(62+sx*S,853-sz*S);hh[640:1280]=RO(62+sx*S,853-sz*S);hh[1280:2080,:600]=R(433+fy*130.4,np.interp(fz,[0,.22,2.8,3.35],[452,421,57,14]));hh[1280:2080,600:1200]=R(1285-fy*139,np.interp(fz,[0,.25,2.8,3.35],[455,403,74,13]))[:,::1];hh[2080:]=R(945+tx*700/L,715.5-ty*70)
GP=np.zeros((AH,AW));GP[:640]=R.gaps(62+sx*S,853-sz*S);GP[640:1280]=RO.gaps(62+sx*S,853-sz*S);MX=np.full((AH,1),(L+2*E0)/2048)*np.ones((1,AW));MX[1280:2080]=(W+2*E0)/600;MY=np.full((AH,1),(H+2*E0)/640);MY[1280:2080]=(H+2*E0)/800;MY[2080:]=(W+2*E0)/540
at[...,:3]*=(1-.75*GP)[...,None]
# white and green coachwork: clean paint, the photo's shading mostly removed; dark glass band; everything else satin
lum=at[...,:3].mean(-1);sat=at[...,:3].max(-1)-at[...,:3].min(-1);wh_=np.clip((lum-.55)/.15,0,1)*np.clip((.16-sat)/.06,0,1);w8=gaussian_filter(wh_,24)+1e-3;lo=gaussian_filter(lum*wh_,24)/w8;at[...,:3]*=(1+wh_*(np.clip(.86/(lo+.02),.8,1.45)**.75-1))[...,None]
gn=np.clip((at[...,1]-np.maximum(at[...,0],at[...,2])-.2)/.2,0,1);pt=np.maximum(wh_,gn);dk=(1-pt)*np.clip((.45-lum)/.2,0,1);zz_=np.zeros((AH,AW));zz_[:640]=sz;zz_[640:1280]=sz;zz_[1280:2080]=np.interp(np.arange(800),[0,800],[z1,-E0])[:,None];zz_[2080:]=1.5;low=(zz_<.45)&(dk>.4)
coat=np.clip(np.maximum(pt,dk)*(1-low),0,1);rough=np.clip(pt*.30+dk*.07+(1-pt-dk).clip(0)*.35,.05,1);rough[low]=.7;orm=np.dstack([coat,rough,np.zeros_like(coat)])
pa,po=K.pal_img();PX,PY,PS=1300,1300,256
class Bus(Kit):
    def __init__(s): super().__init__();s.uv=lambda m:(K.pal_uv(m)*PS+[PX,PY])/[AW,AH]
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
arch=lambda p:np.min([np.where(p[:,2]>WR,np.hypot(p[:,0]-w,p[:,2]-WR),abs(p[:,0]-w)) for w in(FX,RX)],0)-ARCH
Pb,Nb,Ub,Tb=map(np.concatenate,(OP,ON,OU,OI));sd_=Ub[:,1]*AH<1279.5;Tb=K.fixwind(Pb,Nb,Tb)
P2,N2,U2,T2,lip=K.refine(Pb,Nb,Ub,Tb,hh,(AW,AH),.0046,arch,sd_&(abs(Pb[:,1])>.8),fine=.012,coarse=.12,phong=.3,lip=(None,1,.016),deep=.06)
m=Bus();m.raw(P2,N2,U2,T2,body=1);m.add(lip,'plastic',ang=70);SF=K.Surf(Pb,Tb)
sidep=lambda l,s,lift=0,step=8:SF.path([((a-62)/S,3*s,(853-b)/S) for a,b in K.densify(l,step)],(0,-s,0),lift)
zf=lambda py:np.interp(py,[14,57,421,452],[3.35,2.8,.22,0]);zr=lambda py:np.interp(py,[13,74,403,455],[3.35,2.8,.25,0])
frontp=lambda l,lift=0,step=6:SF.path([(-3,(a-433)/130.4,zf(b)) for a,b in K.densify(l,step)],(1,0,0),lift);rearp=lambda l,lift=0,step=6:SF.path([(13,(1285-a)/139,zr(b)) for a,b in K.densify(l,step)],(-1,0,0),lift)
# ---------- wheel: tyre, steel disc with ten hand holes, hub, bolts
def wheel(dual):
    w=Bus();w.lv=(0,1);rim=.285;K.tyre(w,WR,.27,rim,72,5);K.rimset(w,rim,.27,0,'steel','grey',56);d=Point(0,0).buffer(rim*.94,32).difference(Point(0,0).buffer(rim*.34,24))
    for a in np.arange(10)*np.pi/5: d=d.difference(Polygon([(rim*(.735*np.sin(a)+.085*np.cos(t)),rim*(.735*np.cos(a)+.085*np.sin(t))) for t in np.linspace(0,2*np.pi,14,endpoint=False)]))
    x=-.02 if dual else .055;K.plate(w,d,x,.018,'steel',.005,3);w.add(lathe([(1e-3,x+.10),(.055,x+.098),(.068,x+.088),(.074,x+.03),(.095,x+.026),(.10,x+.012)],36),'grey',ang=40);w.lv=(0,0);K.nuts(w,10,.128,x+.014,.014,'steel',.026);w.lv=(0,1);w.add(lathe([(.105,x+.02),(.155,x+.022),(.158,x+.014)],40),'steel');K.farwheel(w,WR,.27,rim,'steel','grey')
    if dual: q=Bus();K.tyre(q,WR,.27,rim,48,5);w.merge(q,(-.33,0,0))
    return w
for wx,dual in((FX,0),(RX,1)):
    w=wheel(dual)
    for s in(1,-1):
        m.merge(w,(wx,s*1.09,WR),np.array([[0,-s,0],[s,0,0],[0,0,1.]]))
        a=np.linspace(-.25,np.pi+.25,27);q,g,t=ribbon([[(wx+np.cos(i)*(ARCH+.012),s*y,WR+np.sin(i)*(ARCH+.012)) for y in(1.19,.9,.62)] for i in a]);m.add((q,t),'plastic');m.add(box([wx,s*.60,.75],[ARCH,.015,.4],.005),'plastic')
        a=np.linspace(-.12,np.pi+.12,45);g=[[(wx+np.cos(q)*r,s*(wd(max(WR+np.sin(q)*r,.32))+o),WR+np.sin(q)*r) for r,o in((ARCH,-.06),(ARCH-.003,.008),(ARCH+.002,.017),(ARCH+.012,.023),(ARCH+.035,.023),(ARCH+.046,.017),(ARCH+.053,.008),(ARCH+.056,-.004))] for q in a];q,g,t=ribbon(g);g*=np.sign((g[:,1]*s).sum());m.raw(q,g,np.tile(m.uv('plastic'),(len(q),1)),t)
# ---------- mirrors, lamps, seals, wipers, door rubbers, roof fittings, plates
for s in(1,-1):
    k=[(.66,1.15,2.56),(.45,1.19,2.57),(.22,1.27,2.565),(.0,1.36,2.55),(-.17,1.43,2.52),(-.27,1.465,2.45),(-.31,1.475,2.36),(-.315,1.475,2.25)];m.add(tube([(x,s*y,z) for x,y,z in k],[.03,.055,.055,.052,.05,.048,.042,.036],16,1,4),'plastic')
    Rz=rot(2,s*-.12);m.add(box([-.315,s*1.475,2.03],[.082,.125,.235],.055,5,Rz),'plastic',ang=60);m.add(box([-.229,s*1.466,2.075],[.008,.104,.150],.006,3,Rz),'mirror');m.add(box([-.229,s*1.466,1.865],[.008,.104,.045],.006,3,Rz),'mirror',lv=(0,1));m.add(tube([(-.33,s*1.475,2.27),(-.32,s*1.475,2.22)],[.05,.06],14,1,0),'plastic')
    f=lambda x:x if s>0 else 866-x
    for x,y,r,c in((285,328,.030,'amber'),(295,345,.036,'lens'),(307,369,.036,'lens'),(320,391,.036,'lens'),(309,304,.032,'lens')):
        q,g=SF.ray((-3,(f(x)-433)/130.4,zf(y)),(1,0,0));F=K.frame(g);A_=np.array([F[:,2],F[:,0],F[:,1]]).T;m.add(lathe([(r*.98,-.012),(r*1.16,-.004),(r*1.18,.010),(r*1.08,.016),(r*1.0,.010),(r*.97,.0)],24),'chrome',q-g*.006,A_,lv=(0,1));m.add(lathe([(1e-3,.012),(r*.5,.0105),(r*.85,.005),(r*.99,-.002)],20),c,q-g*.006,A_,lv=(0,1))
    for y,c in((266,'amber'),(288,'amber'),(307,'lens'),(330,'red')):
        q,g=SF.ray((13,(1285-(1125 if s>0 else 1445))/139,zr(y)),(-1,0,0));F=K.frame(g);A_=np.array([F[:,2],F[:,0],F[:,1]]).T;m.add(lathe([(.060,-.01),(.066,.0),(.066,.014),(.058,.018),(.054,.012)],24),'plastic',q-g*.004,A_,lv=(0,1));m.add(lathe([(1e-3,.022),(.03,.019),(.048,.012),(.055,.002)],20),c,q-g*.004,A_,lv=(0,1))
    q,g=SF.ray((13,(1285-(1152 if s>0 else 1417))/139,zr(83)),(-1,0,0));P_,T_=prism([(-.085,-.028),(.085,-.028),(.085,.028),(-.085,.028)],.03,.012,4);m.add((P_,T_),'red',q-g*.008,K.frame(g),lv=(0,1))
    for a in(278,360,474,(660 if s<0 else 0),734,826):
        if a: m.add(tube(sidep([(a,646),(a,722)],s,.001,40),.010,6,.5,0),'gloss',lv=(0,0))
    m.add(tube(sidep([(200,640),(570,640)] if s>0 else [(110,640),(862,640)],s,.002,60),.008,8,1,0),'plastic',lv=(0,1))
    if s>0:
        for x0,x1 in((112,190),(577,656)):
            for a in((x0+x1)/2,x0+3,x1-3): m.add(tube(sidep([(a,664),(a,820)],s,-.020,40),.011,8,1,0),'rubber',lv=(0,1))
            for a in((x0+x1)/2-9,(x0+x1)/2+9): m.add(tube(sidep([(a,722),(a,778)],s,.004,30),.010,10,1,0),'yellow',lv=(0,1))
            m.add(tube(sidep([(x0,657),(x1,657)],s,-.004,30),.016,10,1,0),'gloss')
    m.add(tube(frontp([(433-s*8,252),(433-s*70,262),(433-s*118,284)],.022,14),.011,8,1,0),'plastic',lv=(0,1));m.add(tube(frontp([(433-s*25,238),(433-s*110,262)],.018,14),.008,6,1,0),'rubber',lv=(0,1))
    m.add(tube([(1.85,s*.985,2.87),(3.4,s*.987,2.87),(5.15,s*.985,2.87)],.012,8,1,2),'plastic',lv=(0,1))
wl=[(285,88),(300,81),(565,81),(580,88),(591,170),(589,244),(556,256),(433,262),(310,256),(277,244),(275,170),(285,88)];m.add(tube(frontp(wl,.002,7),.012,8,1,0),'gloss',lv=(0,1))
wr=[(1136,94),(1434,94),(1446,190),(1438,216),(1400,230),(1172,230),(1132,216),(1124,190),(1136,94)];m.add(tube(rearp(wr,.002,8),.010,8,1,0),'gloss',lv=(0,1))
for p_,w_,hh_,at_ in((frontp,.235,.082,(433,398)),(rearp,.21,.072,(1285,386))): q=p_([at_,(at_[0]+1,at_[1])],0,1)[0];d=-1 if p_ is frontp else 1;P_,T_=prism([(-w_,-hh_),(w_,-hh_),(w_,hh_),(-w_,hh_)],.016,.006,3);m.add((P_,T_),'green',q+[d*.004,0,0],K.frame([d,0,0]),lv=(0,1))
m.add(box([L/2,0,.42],[4.25,.62,.15],.04),'plastic');m.add(box([L/2,0,.52],[4.3,.98,.04],.02),'plastic');m.add(box([4.9,.55,.42],[.9,.35,.16],.05),'iron');m.add(box([6.2,-.5,.42],[.5,.35,.15],.05),'iron')
cv=lambda p,n:(np.c_[p[:,1],p[:,2],L/2-p[:,0]],np.c_[n[:,1],n[:,2],-n[:,0]]);D=K.detail(K.lods(m,(42000,11000,2600),(.0003,.0014,.004),conv=cv,parts=(.42,.12,.12)),m,cv)
sr=lambda a,n:Image.fromarray((np.clip(a[...,:n],0,1)*255).round().astype('uint8'));base,om=sr(at,3),sr(orm,3);base.paste(Image.fromarray(pa[...,:3]).resize((PS,PS),Image.NEAREST),(PX,PY));om.paste(Image.fromarray(po).resize((PS,PS),Image.NEAREST),(PX,PY));hd=np.zeros((AH,AW));hd[:640]=R.fine(62+sx*S,853-sz*S);hd[640:1280]=RO.fine(62+sx*S,853-sz*S);hd[1280:2080,:600]=R.fine(433+fy*130.4,np.interp(fz,[0,.22,2.8,3.35],[452,421,57,14]));hd[1280:2080,600:1200]=R.fine(1285-fy*139,np.interp(fz,[0,.25,2.8,3.35],[455,403,74,13]))[:,::1];hd[2080:]=R.fine(945+tx*700/L,715.5-ty*70);nm=normal_map(hh+hd,MX,MY)
G=K.GLB();G.mat=[K.coat_mat('Bus',G.image(base,q=90),G.image(om.resize((1024,1310),Image.LANCZOS),q=88),G.image(nm,'JPEG',91))]
for i,d in enumerate(D): G.mesh.append(dict(name='Bus'+f'_LOD{i}'*(i>0),primitives=[G.prim(d,0)]));G.nodes.append(dict(name=G.mesh[-1]['name'],mesh=i))
print('LODs',[len(d[3]) for d in D],'KB',G.save(sys.argv[2],'build_bus.py'))
if len(sys.argv)>3: base.save(sys.argv[3])
