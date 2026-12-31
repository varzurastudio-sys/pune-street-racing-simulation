"""Traffic hatchback GLB from the four-view Kwid sheet: one mesh, one texture. usage: build_kwid.py ref.webp out.glb
Published size 3.731 x 1.579 x 1.474 m, wheelbase 2.422 m. Outlines are traced by hand (white car on a grey backdrop).
Texture alpha: 0 = cut away (wheel arches), 0.4 = fixed colour, 1.0 = body paint, tinted per car in the game."""
import sys,json,struct,io
import numpy as np
from PIL import Image,ImageDraw
from scipy.ndimage import gaussian_filter,binary_dilation
from relief import Relief,normal_map,webp,mirror,tube,rbox,ribbon
im8=Image.open(sys.argv[1]).convert('RGB');im=np.asarray(im8).astype(float)/255
L,W,H=3.731,1.579,1.474;FX,RX=.70,3.122;WR=.29;E0=.05;Z0=887;SK=[60,206,711,801],[0,FX,RX,L];KZ=(887-549)/H
side=lambda x,z:(np.interp(x,SK[1],SK[0]),Z0-z*KZ);front=lambda y,z:(421+y*(424/W),431-z*(431-60)/H);rear=lambda y,z:(1255-y*(410/W),432-z*(432-58)/H);top=lambda x,y:(898+x*(1615-898)/L,695+y*(322/W))
inv=lambda px,py:(np.interp(px,*SK),(Z0-py)/KZ)
def samp(px,py):
    px=np.clip(px,0,1670.9);py=np.clip(py,0,939.9);x=px.astype(int);y=py.astype(int);a=(px-x)[...,None];b=(py-y)[...,None];return (im[y,x]*(1-a)+im[y,x+1]*a)*(1-b)+(im[y+1,x]*(1-a)+im[y+1,x+1]*a)*b
# paint mask in source pixels: bright and neutral, minus traced glass, lamps, plates
lum=im@np.array([.3,.5,.2]);sat=im.max(-1)-im.min(-1);pm=np.clip((lum-.24)/.16,0,1)*np.clip((.13-sat)/.05,0,1)
ex=Image.new('L',im8.size,0);gl=Image.new('L',im8.size,0);d=ImageDraw.Draw(ex);g=ImageDraw.Draw(gl)
G=[[(262,162),(293,74),(551,74),(584,162)],[(1112,152),(1143,80),(1368,80),(1402,152)],[(336,664),(352,634),(392,588),(432,566),(640,556),(676,604),(676,626),(640,650),(500,658)],[(270,650),(300,606),(350,582),(392,570),(340,612),(300,650)],[(1062,800),(1062,590),(1100,556),(1215,580),(1215,808),(1100,834)],[(1530,575),(1590,590),(1600,695),(1590,800),(1530,812)],[(1120,556),(1310,545),(1480,552),(1500,572),(1160,574)],[(1120,834),(1160,814),(1500,816),(1480,836),(1310,842)]]
for p in G: d.polygon(p,fill=255);g.polygon(p,fill=255)
for b in [(236,270,312,316),(532,270,608,316),(352,291,492,328),(1186,291,1324,328),(322,366,356,382),(486,366,524,382),(1134,338,1188,356),(1320,338,1374,356),(68,738,114,786),(1268,578,1494,588),(1268,788,1494,798),(596,546,662,560),(400,212,442,268)]: d.rectangle(b,fill=255)
for p in [[(232,216),(248,212),(314,227),(318,246),(238,242)],[(1069,170),(1096,163),(1147,175),(1136,207),(1074,212)],[(1255,167),(1271,187),(1255,209),(1238,187)]]:
    d.polygon(p,fill=255);a=842 if p[0][0]<900 else 2510;d.polygon([(a-x,y) for x,y in p],fill=255)
d.polygon([(78,718),(94,699),(148,694),(130,717),(84,723)],fill=255);d.polygon([(745,648),(776,644),(787,660),(787,685),(758,686)],fill=255)
exa=np.asarray(ex)/255.;gla=np.asarray(gl)/255.;pm*=1-exa;pm=gaussian_filter(pm,.7)
bright=np.clip(lum/.86,.35,1.12);col=im*(1-.62*gla[...,None]);col=col*(1-pm[...,None])+pm[...,None]*np.minimum(bright,1)[...,None]*.93
src=np.dstack([col,pm]);_i=im;im=src
AW,AH=2048,3072
# ---------- bevels traced on the sheet: glass, lamps, grille, trim, body creases, shut lines
R=Relief(_i[...,:3])
for p in([(356,658),(372,628),(408,598),(450,582),(498,573),(494,653)],[(523,650),(528,574),(612,577),(636,605),(636,632)]): R.panel(p,-.012,3)
R.panel([(319,792),(420,769),(597,766),(599,776),(560,796),(322,805)],.012,3.5)
for a,b,c,d in((453,683,488,699),(633,671,667,687)): R.rect(a,b,c,d,-.014,4,7);R.rect(a+6,b+3,c-2,d-6,.018,3,3)
R.crease([(150,676),(290,672),(450,664),(620,652),(745,640)],.012,12);R.crease([(306,768),(430,750),(560,738),(630,712)],.012,10);R.panel([(76,718),(94,698),(142,694),(132,716),(84,724)],.01,3);R.panel([(68,744),(114,738),(110,778),(74,784)],-.014,4);R.panel([(746,648),(776,644),(787,660),(787,685),(758,686)],.014,4);R.grooves(130,560,790,832,.005,.6)
c=421.5
for m in(0,1):
    f=lambda p:mirror(p,c) if m else p
    R.panel(f([(233,213),(248,212),(314,227),(318,246),(238,240)]),.014,4);R.panel(f([(228,264),(298,262),(324,293),(290,325),(238,323),(224,300)]),-.022,5);R.disc(2*c-252 if m else 252,287,14,.014,5);R.crease(f([(300,166),(322,190),(334,222)]),.012,7);R.crease(f([(214,250),(222,320),(290,345)]),.012,7);R.rect(*((492,371,530,380) if m else (313,371,351,380)),.012,3,4)
R.panel([(318,226),(400,238),(443,238),(525,226),(531,232),(505,268),(478,283),(365,283),(338,268),(312,232)],-.016,4);R.panel([(421,215),(441,228),(438,250),(421,266),(404,250),(401,228)],.022,5);R.rect(353,292,491,327,.012,3,3);R.panel([(320,326),(524,326),(556,352),(288,352)],-.018,4);[R.crease([(300,y),(545,y)],.008,2) for y in(333,340,347)];R.panel([(218,344),(290,356),(554,356),(626,344),(618,374),(560,384),(284,384),(228,374)],.012,4)
R.panel([(262,162),(293,76),(551,76),(582,162)],-.01,4)
c=1255
for m in(0,1):
    f=lambda p:mirror(p,c) if m else p
    R.panel(f([(1069,170),(1096,162),(1147,175),(1136,208),(1074,212)]),.02,6);R.rect(*((1398,319,1438,331) if m else (1072,319,1112,331)),.01,3,3);R.rect(*((1320,340,1374,354) if m else (1136,340,1190,354)),.012,3,5)
R.panel([(1114,150),(1134,90),(1150,81),(1360,81),(1376,90),(1396,150),(1370,154),(1140,154)],-.014,4);R.crease([(1060,232),(1140,240),(1370,240),(1450,232)],.014,9);R.panel([(1062,322),(1126,272),(1384,272),(1448,322),(1440,352),(1370,357),(1140,357),(1070,352)],.018,5);R.rect(1187,292,1322,328,.01,3,3);R.panel([(1255,168),(1271,187),(1255,208),(1239,187)],.014,4);R.grooves(1062,155,1450,275,.005,.6)
R.panel([(1092,568),(1112,570),(1214,582),(1207,690),(1214,798),(1112,811),(1092,812),(1076,690)],-.01,4);R.panel([(1530,580),(1588,592),(1600,690),(1588,788),(1530,800)],-.01,4)
for m in(0,1):
    f=lambda p:[(x,1390-y) for x,y in p] if m else p
    R.crease(f([(940,634),(1000,622),(1070,602)]),.014,8);R.crease(f([(1235,628),(1530,628)]),.006,6)
R.grooves(905,545,1090,840,.005,.6)
grid=lambda w,h,u0,u1,v0,v1:np.meshgrid(np.linspace(u0,u1,w),np.linspace(v1,v0,h))
sx,sz=grid(2048,800,-E0,L+E0,-E0,H+E0);fy,fz=grid(1024,880,-W/2-E0,W/2+E0,-E0,H+E0);tx,ty=grid(2048,880,-E0,L+E0,-W/2-E0,W/2+E0)
at=np.zeros((AH,AW,4));at[:800]=samp(*side(sx,sz));at[800:1680,:1024]=samp(*front(fy,fz));at[800:1680,1024:]=samp(*rear(fy,fz))[:,::-1];at[1680:2560]=samp(*top(tx,ty))
hh=np.zeros((AH,AW));hh[:800]=R(*side(sx,sz));hh[800:1680,:1024]=R(*front(fy,fz));hh[800:1680,1024:]=R(*rear(fy,fz))[:,::-1];hh[1680:2560]=R(*top(tx,ty));MX=np.full((AH,1),(L+2*E0)/2048);MX[800:1680]=(W+2*E0)/1024;MY=np.full((AH,1),(H+2*E0)/800);MY[800:1680]=(H+2*E0)/880;MY[1680:2560]=(W+2*E0)/880
v,u=np.mgrid[-1:1:512j,-1:1:512j];at[2560:,:512]=samp(711+u*64,821+v*65);at[2560:,:512,3]=0
at[2560:,512:768]=[.035,.035,.04,0];at[2560:,768:1024]=[.93,.93,.93,1];at[2560:,1024:1280]=[.72,.73,.75,0]
# ---------- outline
P=lambda *a:np.array(a,float)
tpx=P((60,762),(63,735),(70,712),(80,694),(100,676),(150,661),(200,654),(245,647),(270,631),(300,608),(350,582),(385,567),(425,558),(470,553),(560,550),(640,553),(690,562),(714,571),(722,584),(740,606),(762,633),(784,656),(792,682),(797,715),(801,752));bpx=P((60,822),(100,832),(140,836),(300,838),(620,832),(740,824),(775,808),(801,785));hpx=P((898,52),(905,88),(918,112),(938,133),(965,148),(1000,156),(1080,160),(1400,161),(1500,159),(1555,151),(1585,134),(1602,110),(1615,72));fpx=P((60,96),(75,128),(100,146),(130,158),(165,172),(200,185),(235,197),(270,205),(300,208),(345,208),(400,205))
xs=np.unique(np.r_[np.linspace(0,.12,5),np.linspace(.12,.75,9),np.linspace(.75,3.0,20),np.linspace(3.0,3.6,10),np.linspace(3.6,L,5),.35,1.05,2.77,3.47])
xt,zt=inv(tpx[:,0],tpx[:,1]);xb,zb=inv(bpx[:,0],bpx[:,1]);T=np.interp(xs,xt,zt);Bz=np.interp(xs,xb,zb);HW=np.interp(xs,(hpx[:,0]-898)*L/717,hpx[:,1]/161*W/2)
pz=((431-fpx[:,0])*H/371)[::-1];ph=(fpx[:,1]/208)[::-1];prof=lambda z:np.interp(z,pz,ph)
NS,NC=13,7;R=[]
for x,t,b,hw in zip(xs,T,Bz,HW):
    t=max(t,b+.1);r=min(.075,(t-b)*.35);zs=t-r;q=[(0,b),(hw*.5,b)]
    for i in range(NS): z=b+(zs-b)*i/(NS-1);q.append((hw*prof(z)*(1-.07*max(0,1-(z-b)/.1)**2),z))
    y=q[-1][0]
    for i in range(1,NC+1): a=i/NC*np.pi/2;q.append((y*np.cos(a)**.6 if i<NC else 0,zs+r*np.sin(a)**.8))
    R.append(q)
R=np.array(R);nx,nr=R.shape[:2];Q=np.zeros((nx,2*nr-1,3));Q[...,0]=xs[:,None];Q[:,:nr,1:]=R;Q[:,nr:,1]=-R[:,::-1,0][:,1:];Q[:,nr:,2]=R[:,::-1,1][:,1:]
m=2*nr-1;pos=Q.reshape(-1,3);tri=[]
for i in range(nx-1):
    for j in range(m-1): a,b,c,e=i*m+j,i*m+j+1,(i+1)*m+j,(i+1)*m+j+1;tri+=[(a,b,c),(b,e,c)]
for i in(0,nx-1):
    for j in range(nr-1): a,b,c,e=i*m+j,i*m+j+1,i*m+m-1-j,i*m+m-2-j;q=[(a,c,b),(b,c,e)];tri+=[k[::-1] for k in q] if i else q
tri=np.array(tri);fn=np.cross(pos[tri[:,1]]-pos[tri[:,0]],pos[tri[:,2]]-pos[tri[:,0]])
if (fn[:,1]*pos[tri].mean(1)[:,1]).sum()<0: tri=tri[:,::-1];fn=-fn
k=np.linalg.norm(fn,axis=1)>1e-9;tri=tri[k];fn=fn[k];N=np.zeros_like(pos);[np.add.at(N,tri[:,k],fn) for k in range(3)];N/=np.linalg.norm(N,axis=1)[:,None]+1e-9
fn/=np.linalg.norm(fn,axis=1)[:,None];c=pos[tri].mean(1)
fs=lambda p:np.c_[(p[:,0]+E0)/(L+2*E0)*2048,(H+E0-p[:,2])/(H+2*E0)*800];ff=lambda p:np.c_[(p[:,1]+W/2+E0)/(W+2*E0)*1024,(H+E0-p[:,2])/(H+2*E0)*880+800];fr=lambda p:np.c_[(-p[:,1]+W/2+E0)/(W+2*E0)*1024+1024,ff(p)[:,1]];ft=lambda p:np.c_[fs(p)[:,0],(W/2+E0-p[:,1])/(W+2*E0)*880+1680]
ch=np.c_[abs(fn[:,1]),np.maximum(-fn[:,0],0)*1.05,np.maximum(fn[:,0],0)*1.05,abs(fn[:,2])*.97].argmax(1);ch[(c[:,0]<.24)&(c[:,2]<.78)&(abs(c[:,1])<.64)]=1;ch[(c[:,0]>3.42)&(abs(c[:,1])<.62)&(c[:,2]<1.3)]=2;ch[fn[:,2]<-.5]=4
ch[(c[:,0]>2.95)&(c[:,2]>.9)&(fn[:,0]>.45)]=2
al=.4+.6*at[...,3];hole=(np.minimum(np.hypot(sx-FX,sz-WR),np.hypot(sx-RX,sz-WR))<.325)|((np.minimum(abs(sx-FX),abs(sx-RX))<.325)&(sz<WR));al[:800][hole]=0
rl=(tx>1.8)&(tx<3.2)&(abs(abs(ty)-.515)<.095)|(tx>2.9)&(tx<3.42)&(abs(abs(ty)-.6)<.13);at[1680:2560][rl]=np.r_[np.median(at[1680:2560][(tx>1.9)&(tx<2.9)&(abs(ty)<.4)][:,:3],0),0];rs=(sx>2.5)&(sx<3.3)&(sz>1.36);at[:800][rs&(at[:800,:,:3].mean(-1)>.12)]=[.05,.052,.055,0];al[:800][rs]=np.minimum(al[:800][rs],.4);al[1680:2560][rl]=.4   # rails are modelled, so their picture goes from the roof
rb=np.tile((fz>1.27)&(abs(fy)>.5),(1,2))&(at[800:1680,:,:3].mean(-1)>.2);at[800:1680][rb]=[.05,.052,.055,0];al[800:1680][rb]=.4   # backdrop beside the roof
bk=np.zeros((AH,AW),bool);bk[:800]=(sz<.23);bk[800:1680]=np.tile(fz<.2,(1,2));at[bk,:3]=.03;al[bk&(al>0)]=.4
OP,ON,OU,OI=[],[],[],[];n0=0
def put(p,n,uv,t):
    global n0;OP.append(np.asarray(p,float));ON.append(np.asarray(n,float));OU.append(np.asarray(uv,float)/[AW,AH]);OI.append(np.asarray(t)+n0);n0+=len(p)
flat=lambda n,c:np.full((n,2),c,float);BLK,WHT,SIL=(640,2800),(896,2800),(1152,2800)
for q,f in enumerate((fs,ff,fr,ft,None)):
    s=ch==q
    if q==4: s&=~((abs(c[:,1])>.45)&(np.minimum(abs(c[:,0]-FX),abs(c[:,0]-RX))<.33))
    t=tri[s];un,iv=np.unique(t,return_inverse=True);put(pos[un],N[un],f(pos[un]) if f else flat(len(un),BLK),iv.reshape(-1,3))
def solid(p,t,uv):
    p=np.asarray(p,float);n=np.zeros_like(p);t=np.asarray(t);f=np.cross(p[t[:,1]]-p[t[:,0]],p[t[:,2]]-p[t[:,0]]);[np.add.at(n,t[:,k],f) for k in range(3)];n/=np.linalg.norm(n,axis=1)[:,None]+1e-9
    if (n*(p-p.mean(0))).sum()<0:n=-n
    put(p,n,flat(len(p),uv) if len(uv)==2 and np.ndim(uv[0])==0 else uv,t)
def ell(ce,r,uv,n=10,pw=.7):
    a,b=np.meshgrid(np.linspace(0,2*np.pi,n+1),np.linspace(-np.pi/2,np.pi/2,n//2+1));f=lambda v:np.sign(v)*abs(v)**pw;p=np.stack([f(np.cos(b))*f(np.cos(a)),f(np.cos(b))*f(np.sin(a)),f(np.sin(b))],-1).reshape(-1,3)*r+ce;t=[]
    for i in range(n//2):
        for j in range(n): q=i*(n+1)+j;t+=[(q,q+1,q+n+1),(q+1,q+n+2,q+n+1)]
    solid(p,t,uv)
def box(ce,h,uv):
    for ax in range(3):
        for s in(-1,1):
            o=[i for i in range(3) if i!=ax];p=[];n=np.zeros((4,3));n[:,ax]=s
            for a,b in((-1,-1),(1,-1),(1,1),(-1,1)): v=np.array(ce,float);v[ax]+=s*h[ax];v[o[0]]+=a*h[o[0]];v[o[1]]+=b*h[o[1]];p.append(v)
            put(p,n,flat(4,uv),[(0,1,2),(0,2,3)])
for s in(1,-1):
    ell([1.33,s*.875,.985],[.075,.10,.072],WHT,14,.6);ell([1.32,s*.87,.925],[.075,.092,.03],BLK,14,.6);box([1.36,s*.80,.94],[.03,.06,.018],BLK)
    k=np.linspace(0,1,13);X=1.70+k*1.27;e=np.sin(np.pi*np.clip(k,.0,1))**.45;zt=np.interp(X,xs,T);g=[]       # roof rail: one arched bar, feet blending into the roof, silver near the back
    for x,z,q in zip(X,zt,e): c=z-.03+.058*q;h=.012+.016*q;w=.013+.009*q;g.append([(x,s*.505+w*np.cos(a)*abs(np.cos(a))**-.4,c+h*np.sin(a)) for a in np.linspace(0,2*np.pi,10,endpoint=False)+.1])
    q,m,t=ribbon(g,True);m*=np.sign((m*(q-np.repeat(np.mean(g,1),10,0))).sum());t=np.array(t);r=t.min(1)//10;v=(r>=8)&(r<11);put(q,m,flat(len(q),BLK),t[~v]);put(q,m,flat(len(q),SIL),t[v])
    for wx in(FX,RX):
        a=np.linspace(-.3,np.pi+.3,13);solid([[wx+np.cos(q)*.33,s*y,WR+np.sin(q)*.33] for q in a for y in(.775,.5)],[t for i in range(12) for t in((2*i,2*i+1,2*i+2),(2*i+1,2*i+3,2*i+2))],BLK);box([wx,s*.49,.42],[.32,.01,.2],BLK)
        a=np.linspace(-.06,np.pi+.06,21);yb=lambda x,z:float(np.interp(x,xs,HW)*prof(z));g=[[(wx+np.cos(q)*r,s*(yb(np.clip(wx+np.cos(q)*r,0,L),max(WR+np.sin(q)*r,.27))+o),WR+np.sin(q)*r) for r,o in((.323,-.05),(.323,.014),(.335,.024),(.38,.026),(.418,.02),(.434,.008),(.44,-.006))] for q in a];q,m,t=ribbon(g);m*=np.sign((m[:,1]*s).sum());put(q,m,flat(len(q),BLK),t)   # raised black arch trim
        n=26;a=np.linspace(0,2*np.pi,n+1);w=.083;pr=[(.205,.066),(.235,w),(.275,w*.94),(WR,w*.6),(WR,-w*.6),(.275,-w)];ey=s*.695
        p=[[wx+np.cos(q)*r,ey+s*y,WR+np.sin(q)*r] for r,y in pr for q in a];nn=[[np.cos(q)*max(0,(r-.2)/.09)*.9,s*np.sign(y)*(1-max(0,(r-.25)/.04)*.8),np.sin(q)*max(0,(r-.2)/.09)*.9] for r,y in pr for q in a]
        put(p,np.array(nn)/(np.linalg.norm(nn,axis=1)[:,None]+1e-9),flat(len(p),BLK),[t for i in range(len(pr)-1) for j in range(n) for t in((i*(n+1)+j,i*(n+1)+j+1,(i+1)*(n+1)+j),(i*(n+1)+j+1,(i+1)*(n+1)+j+1,(i+1)*(n+1)+j))])
        f=[[wx,ey+s*.052,WR]]+[[wx+np.cos(q)*.236,ey+s*w*.98,WR+np.sin(q)*.236] for q in a];uv=[[256,2816]]+[[256+np.cos(q)*.236/.302*256,2816-np.sin(q)*.236/.302*256] for q in a];put(f,[[0,s,0]]*len(f),uv,[(0,i+1,i+2) for i in range(n)])
q,m,t=tube([(1.70,0,H-.01),(1.72,0,H+.02),(1.95,0,H+.2)],[.012,.005,.003],6);put(q,m,flat(len(q),BLK),t);box([1.9,0,.3],[1.4,.5,.12],BLK)
p,n,u,t=map(np.concatenate,(OP,ON,OU,OI));CX=(FX+RX)/2;cv=lambda a,o:np.c_[a[:,1],a[:,2],o-a[:,0]].astype('<f4');p=cv(p,CX);n=cv(n,0)
f=np.cross(p[t[:,1]]-p[t[:,0]],p[t[:,2]]-p[t[:,0]]);bad=(f*n[t].sum(1)).sum(1)<0;t[bad]=t[bad][:,::-1]
img=Image.fromarray((np.clip(np.dstack([at[...,:3],al]),0,1)*255).round().astype('uint8')).resize((1024,1536),Image.LANCZOS);b=io.BytesIO();img.save(b,'WEBP',quality=90,alpha_quality=100,exact=True);buf=bytearray();V=[]
def view(x,tg=None):
    while len(buf)%4:buf.append(0)
    V.append(dict(buffer=0,byteOffset=len(buf),byteLength=len(x),**({'target':tg} if tg else {})));buf.extend(x);return len(V)-1
A=[dict(bufferView=view(a.tobytes(),34962),componentType=5126,count=len(a),type=ty,**(dict(min=a.min(0).tolist(),max=a.max(0).tolist()) if ty=='VEC3' else {})) for a,ty in((p,'VEC3'),(n,'VEC3'),(u.astype('<f4'),'VEC2'))];t=t.astype('<u2');A.append(dict(bufferView=view(t.tobytes(),34963),componentType=5123,count=t.size,type='SCALAR'));iv=view(b.getvalue());nv=view(webp(normal_map(hh,MX,MY).resize(img.size,Image.LANCZOS)))
while len(buf)%4:buf.append(0)
J=dict(asset=dict(version='2.0',generator='build_kwid.py'),scene=0,scenes=[dict(nodes=[0])],nodes=[dict(name='Kwid',mesh=0)],meshes=[dict(name='Kwid',primitives=[dict(attributes=dict(POSITION=0,NORMAL=1,TEXCOORD_0=2),indices=3,material=0)])],materials=[dict(name='Kwid',alphaMode='MASK',alphaCutoff=.2,doubleSided=True,normalTexture=dict(index=1),pbrMetallicRoughness=dict(baseColorTexture=dict(index=0),metallicFactor=.1,roughnessFactor=.32))],textures=[dict(sampler=0,extensions=dict(EXT_texture_webp=dict(source=k))) for k in(0,1)],samplers=[dict(magFilter=9729,minFilter=9987,wrapS=33071,wrapT=33071)],images=[dict(bufferView=k,mimeType='image/webp') for k in(iv,nv)],accessors=A,bufferViews=V,buffers=[dict(byteLength=len(buf))],extensionsUsed=['EXT_texture_webp'],extensionsRequired=['EXT_texture_webp'])
j=json.dumps(J,separators=(',',':')).encode();j+=b' '*(-len(j)%4);open(sys.argv[2],'wb').write(struct.pack('<III',0x46546C67,2,28+len(j)+len(buf))+struct.pack('<II',len(j),0x4E4F534A)+j+struct.pack('<II',len(buf),0x004E4942)+bytes(buf))
print('tris',len(t),'verts',len(p),'KB',(len(buf)+len(j))>>10)
