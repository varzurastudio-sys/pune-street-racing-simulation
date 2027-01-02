"""Traffic hatchback GLB from the four-view Kwid sheet: one mesh, one texture. usage: build_kwid.py ref.webp out.glb  (needs bpy, see vehicle_kit.py)
Published size 3.731 x 1.579 x 1.474 m, wheelbase 2.422 m. Outlines are traced by hand (white car on a grey backdrop).
Texture alpha: 0 = cut away (wheel arches), 0.4 = fixed colour, 1.0 = body paint, tinted per car in the game."""
import sys,json,struct,io
import numpy as np
from PIL import Image,ImageDraw
from scipy.ndimage import gaussian_filter,binary_dilation
from relief import Relief,normal_map,mirror,ribbon,soft_mask,level
import vehicle_kit as K
from vehicle_kit import Kit,box,prism,tube,lathe,ball,rot
im8=Image.open(sys.argv[1]).convert('RGB');im=np.asarray(im8).astype(float)/255
L,W,H=3.731,1.579,1.474;FX,RX=.70,3.122;WR=.29;E0=.05;Z0=887;SK=[60,206,711,801],[0,FX,RX,L];KZ=(887-549)/H
side=lambda x,z:(np.interp(x,SK[1],SK[0]),Z0-(z+np.clip((.8-x)/.35,0,1)*(np.interp(z,[.1,.32,.42,.663,.735,.87,1.],[.1,.35,.449,.637,.742,.826,1.])-z))*KZ);front=lambda y,z:(421+y*(424/W),431-z*(431-60)/H);rear=lambda y,z:(1255-y*(410/W),432-z*(432-58)/H);top=lambda x,y:(898+x*(1615-898)/L,695+y*(322/W))
inv=lambda px,py:(np.interp(px,*SK),(Z0-py)/KZ)
def samp(px,py):
    px=np.clip(px,0,1670.9);py=np.clip(py,0,939.9);x=px.astype(int);y=py.astype(int);a=(px-x)[...,None];b=(py-y)[...,None];return (im[y,x]*(1-a)+im[y,x+1]*a)*(1-b)+(im[y+1,x]*(1-a)+im[y+1,x+1]*a)*b
# paint mask in source pixels: bright and neutral, minus traced glass, lamps, plates
lum=im@np.array([.3,.5,.2]);sat=im.max(-1)-im.min(-1);pm=np.clip((lum-.24)/.16,0,1)*np.clip((.13-sat)/.05,0,1)
EX=[]
G=[[(262,162),(293,74),(551,74),(584,162)],[(1112,152),(1143,80),(1368,80),(1402,152)],[(336,664),(352,634),(392,588),(432,566),(640,556),(676,604),(676,626),(640,650),(500,658)],[(270,650),(300,606),(350,582),(392,570),(340,612),(300,650)],[(1062,800),(1062,590),(1100,556),(1215,580),(1215,808),(1100,834)],[(1530,575),(1590,590),(1600,695),(1590,800),(1530,812)],[(1120,556),(1310,545),(1480,552),(1500,572),(1160,574)],[(1120,834),(1160,814),(1500,816),(1480,836),(1310,842)]]
RC=[(236,270,312,316),(532,270,608,316),(352,291,492,328),(1186,291,1324,328),(322,366,356,382),(486,366,524,382),(1134,338,1188,356),(1320,338,1374,356),(68,738,114,786),(1268,578,1494,588),(1268,788,1494,798),(596,546,662,560),(400,212,442,268)]
for p in [[(232,216),(248,212),(314,227),(318,246),(238,242)],[(1069,170),(1096,163),(1147,175),(1136,207),(1074,212)],[(1255,167),(1271,187),(1255,209),(1238,187)]]:
    a=842 if p[0][0]<900 else 2510;EX+=[p,[(a-x,y) for x,y in p]]
EX+=[[(78,718),(94,699),(148,694),(130,717),(84,723)],[(745,648),(776,644),(787,660),(787,685),(758,686)]]
gla=soft_mask(im8.size,G);exa=np.maximum(gla,soft_mask(im8.size,EX,RC));pm*=1-exa;pm=gaussian_filter(pm,.7)
_w=gaussian_filter(pm,9)+1e-3;_lo=gaussian_filter(lum*pm,9)/_w;bright=np.clip(lum/(_lo+.01),.25,1.06)*np.clip(_lo/.84,.5,1.05)**.4   # the photo's own highlights go: the game's reflections light the paint
col=im*(1-.62*gla[...,None]);col=col*(1-pm[...,None])+pm[...,None]*np.minimum(bright,1)[...,None]*.9
_m=Image.new('L',im8.size,0);ImageDraw.Draw(_m).polygon([(296,652),(314,628),(350,627),(361,640),(361,662),(330,672),(300,668)],fill=255);_m=gaussian_filter(np.asarray(_m)/255.,.6)[...,None]*(np.arange(941)<661+0)[:,None,None];col=col*(1-_m)+_m*np.array([.055,.06,.065]);pm=pm*(1-_m[...,0]);gla=np.maximum(gla,_m[...,0])   # the photographed mirror goes from the window, a modelled one replaces it
src=np.dstack([col,pm,gla,exa]);_i=im;im=src
AW,AH=2048,3072
# ---------- bevels traced on the sheet: glass, lamps, grille, trim, body creases, shut lines
R=Relief(_i[...,:3])
for p in([(356,658),(372,628),(408,598),(450,582),(498,573),(494,653)],[(523,650),(528,574),(612,577),(636,605),(636,632)]): R.panel(p,-.012,3)
R.panel([(319,792),(420,769),(597,766),(599,776),(560,796),(322,805)],.012,3.5)
for a,b,c,d in((453,683,488,699),(633,671,667,687)): R.rect(a,b,c,d,-.014,4,7);R.rect(a+6,b+3,c-2,d-6,.018,3,3)
R.crease([(150,676),(290,672),(450,664),(620,652),(745,640)],.012,12);R.crease([(306,768),(430,750),(560,738),(630,712)],.012,10);R.panel([(76,718),(94,698),(142,694),(132,716),(84,724)],.01,3);R.panel([(68,744),(114,738),(110,778),(74,784)],-.014,4);R.panel([(746,648),(776,644),(787,660),(787,685),(758,686)],.014,4);R.grooves(130,560,790,832,.005,.6)
for q in([(287,664),(286,700),(291,760),(299,822)],[(512,566),(508,650),(501,722),(497,822)],[(672,606),(681,644),(680,706)],[(299,822),(497,822)],[(497,822),(612,816)]): R.gap(q)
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
at=np.zeros((AH,AW,6));at[:800]=samp(*side(sx,sz));at[800:1680,:1024]=samp(*front(fy,fz));at[800:1680,1024:]=samp(*rear(fy,fz))[:,::-1];at[1680:2560]=samp(*top(tx,ty))
for p in([(233,213),(248,212),(314,227),(318,246),(238,240)],[(228,264),(298,262),(324,293),(290,325),(238,323),(224,300)],[(1069,170),(1096,162),(1147,175),(1136,208),(1074,212)]): R.flutes(p);R.flutes(mirror(p,421 if p[0][0]<800 else 1255))
R.mesh([(318,226),(400,238),(443,238),(525,226),(531,232),(505,268),(478,283),(365,283),(338,268),(312,232)],4.5,.003);R.mesh([(320,326),(524,326),(556,352),(288,352)],5)
hh=np.zeros((AH,AW));hh[:800]=R(*side(sx,sz));hh[800:1680,:1024]=R(*front(fy,fz));hh[800:1680,1024:]=R(*rear(fy,fz))[:,::-1];hh[1680:2560]=R(*top(tx,ty));hd=np.zeros((AH,AW));hd[:800]=R.fine(*side(sx,sz));hd[800:1680,:1024]=R.fine(*front(fy,fz));hd[800:1680,1024:]=R.fine(*rear(fy,fz))[:,::-1];hd[1680:2560]=R.fine(*top(tx,ty));MX=np.full((AH,1),(L+2*E0)/2048);MX[800:1680]=(W+2*E0)/1024;MY=np.full((AH,1),(H+2*E0)/800);MY[800:1680]=(H+2*E0)/880;MY[1680:2560]=(W+2*E0)/880
# ---------- outline
P=lambda *a:np.array(a,float)
tpx=P((60,762),(63,735),(70,712),(80,694),(100,676),(150,661),(200,654),(245,647),(270,631),(300,608),(350,582),(385,567),(425,558),(470,553),(560,550),(640,553),(690,562),(714,571),(722,584),(740,606),(762,633),(784,656),(792,682),(797,715),(801,752));bpx=P((60,822),(100,832),(140,836),(300,838),(620,832),(740,824),(775,808),(801,785));hpx=P((898,52),(905,88),(918,112),(938,133),(965,148),(1000,156),(1080,160),(1400,161),(1500,159),(1555,151),(1585,134),(1602,110),(1615,72));fpx=P((60,96),(75,128),(100,146),(130,158),(165,172),(200,185),(235,197),(270,205),(300,208),(345,208),(400,205))
xs=np.unique(np.r_[np.linspace(0,.12,5),np.linspace(.12,.75,9),np.linspace(.75,3.0,20),np.linspace(3.0,3.6,10),np.linspace(3.6,L,5),.35,1.05,2.77,3.47])
xt,zt=inv(tpx[:,0],tpx[:,1]);xb,zb=inv(bpx[:,0],bpx[:,1]);T=np.interp(xs,xt,zt);Bz=np.interp(xs,xb,zb);HW=np.interp(xs,(hpx[:,0]-898)*L/717,hpx[:,1]/161*W/2)
pz=((431-fpx[:,0])*H/371)[::-1];ph=(fpx[:,1]/208)[::-1];prof=lambda z:np.interp(z,pz,ph)
NS,NC=13,7;R_=R;R=[]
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
ch=np.c_[abs(fn[:,1]),np.maximum(-fn[:,0],0)*1.05,np.maximum(fn[:,0],0)*1.05,abs(fn[:,2])*.97].argmax(1);ch[(c[:,0]<.36)&(c[:,2]<.90)&(abs(c[:,1])<.73)&(fn[:,2]<.8)]=1;ch[(c[:,0]>3.42)&(abs(c[:,1])<.62)&(c[:,2]<1.3)]=2;ch[fn[:,2]<-.5]=4
ch[(c[:,0]>2.95)&(c[:,2]>.9)&(fn[:,0]>.45)]=2
al=.4+.6*at[...,3];hole=(np.minimum(np.hypot(sx-FX,sz-WR),np.hypot(sx-RX,sz-WR))<.325)|((np.minimum(abs(sx-FX),abs(sx-RX))<.325)&(sz<WR));al[:800][hole]=0
_t=at[1680:2560];_n=(tx<.43)&(abs(ty)<.76);_t[_n]=[.9,.9,.9,1,0,0]   # lamps and grille belong to the front picture only
rl=(tx>1.8)&(tx<3.2)&(abs(abs(ty)-.515)<.095)|(tx>2.9)&(tx<3.42)&(abs(abs(ty)-.6)<.13);at[1680:2560][rl]=np.r_[np.median(at[1680:2560][(tx>1.9)&(tx<2.9)&(abs(ty)<.4)][:,:3],0),0,0,0];rs=(sx>2.5)&(sx<3.3)&(sz>1.36);at[:800][rs&(at[:800,:,:3].mean(-1)>.12)]=[.05,.052,.055,0,0,0];al[:800][rs]=np.minimum(al[:800][rs],.4);al[1680:2560][rl]=.4   # rails are modelled, so their picture goes from the roof
rb=np.tile((fz>1.27)&(abs(fy)>.5),(1,2))&(at[800:1680,:,:3].mean(-1)>.2);at[800:1680][rb]=[.05,.052,.055,0,0,0];al[800:1680][rb]=.4   # backdrop beside the roof
bk=np.zeros((AH,AW),bool);bk[:800]=(sz<.23);bk[800:1680]=np.tile(fz<.2,(1,2));at[bk,:3]=.03;al[bk&(al>0)]=.4
sd=np.zeros((AH,AW));sd[:800]=R_.gaps(*side(sx,sz));at[...,:3]*=(1-.8*sd)[...,None]
# palette for the modelled parts sits in the free bottom strip
pa,po=K.pal_img();n=512;at[2560:,:,:]=0;al[2560:]=.4
_p=np.clip((al-.4)/.6,0,1);_l=at[...,:3].mean(-1);at[...,:3]*=(level(_l,_p)/np.maximum(_l,.02))[...,None]
base=Image.fromarray((np.clip(np.dstack([at[...,:3],al]),0,1)*255).round().astype('uint8'));base.paste(Image.fromarray(pa).resize((n,n),Image.NEAREST),(0,2560))
paint=np.clip((al-.4)/.6,0,1);gl_=np.clip(at[...,4],0,1);lm=np.clip(at[...,5]-at[...,4],0,1);coat=np.clip(paint+gl_+lm,0,1);rough=.60*(1-coat)+paint*.30+gl_*.05+lm*.14;orm=Image.fromarray((np.clip(np.dstack([coat,rough,paint*.12+lm*.15]),0,1)*255).round().astype('uint8'));orm.paste(Image.fromarray(po).resize((n,n),Image.NEAREST),(0,2560))
class Car(Kit):
    def __init__(s): super().__init__();s.uv=lambda m:K.pal_uv(m)*[n/AW,n/AH]+[0,2560/AH]
# ---------- body: split at the traced detail, arches cut out, edges rolled
arch=lambda p:np.min([np.where(p[:,2]>WR,np.hypot(p[:,0]-w,p[:,2]-WR),abs(p[:,0]-w)) for w in(FX,RX)],0)-.325
BP,BN,BU,BT,BS=[],[],[],[],[];o=0;c=pos[tri].mean(1)
for q,f in enumerate((fs,ff,fr,ft)):
    t=tri[ch==q];un,iv=np.unique(t,return_inverse=True);BP.append(pos[un]);BN.append(N[un]);BU.append(f(pos[un])/[AW,AH]);BT.append(iv.reshape(-1,3)+o);BS.append(np.full(len(un),q==0));o+=len(un)
P2,N2,U2,T2,lip=K.refine(*map(np.concatenate,(BP,BN,BU,BT)),hh,(AW,AH),.0019,arch,np.concatenate(BS),lip=(None,1,.012))
m=Car();m.raw(P2,N2,U2,T2,body=1);m.add(lip,'plastic',ang=70)
u=tri[(ch==4)&~((abs(c[:,1])>.45)&(np.minimum(abs(c[:,0]-FX),abs(c[:,0]-RX))<.36))];m.raw(pos,N,np.tile(m.uv('plastic'),(len(pos),1)),u)
S=K.Surf(pos,tri);X=lambda px:np.interp(px,*SK);Zs=lambda py:(Z0-py)/KZ
sidep=lambda l,s,lift=0,step=4:S.path([(X(a),3*s,Zs(b)) for a,b in K.densify(l,step)],(0,-s,0),lift)
frontp=lambda l,lift=0,step=5:S.path([(-2,(a-421)*W/424,(431-b)*H/371) for a,b in K.densify(l,step)],(1,0,0),lift)
rearp=lambda l,lift=0,step=5:S.path([(9,(1255-a)*W/410,(432-b)*H/374) for a,b in K.densify(l,step)],(-1,0,0),lift)
topp=lambda l,lift=0,step=5:S.path([((a-898)*L/717,(b-695)*W/322,4) for a,b in K.densify(l,step)],(0,0,-1),lift)
# ---------- wheel: tyre, rim, three chevrons on a six-window dark wheel, disc and caliper (outlines from the sheet)
wh=Car();wh.lv=(0,1);rim=.205;K.tyre(wh,WR,.166,rim,64,3);K.rimset(wh,rim,.166,0,'machined','dark',56);wh.lv=(0,0);K.brake(wh,.125,.0,'iron')
from shapely.geometry import Polygon,Point
wh.lv=(0,1);disc=Point(0,0).buffer(rim*.93,32)
for a in np.arange(6)*np.pi/3+.18:
    e,g=np.array([np.sin(a),np.cos(a)]),np.array([np.cos(a),-np.sin(a)]);w=Polygon([tuple(rim*(e*r+g*x)) for r,x in((.42,-.10),(.42,.10),(.60,.21),(.80,.20),(.84,.0),(.80,-.20),(.60,-.21))]).buffer(-.006,3).buffer(.006,3);disc=disc.difference(w)
K.plate(wh,disc,.036,.026,'dark',.004,3);tr=np.array([0,1,2])*2*np.pi/3
band=Polygon([(-.47,.84),(-.12,.665),(.44,.835),(.70,.60),(.40,.40),(.47,.31),(.84,.565),(.50,.90),(.44,.92),(-.11,.755),(-.41,.90)]);pan=Polygon([(-.36,.915),(-.12,.80),(.38,.945),(.2,.985),(0,1.),(-.2,.985)])
from shapely.affinity import scale
for q in(band,pan): K.plate(wh,scale(q,rim*.955,rim*.955,origin=(0,0)),.058,.010,'machined',.0018,3,tr)
wh.add(lathe([(1e-3,.074),(.024,.073),(.030,.069),(.032,.060),(.045,.058),(.052,.052)],40),'dark',ang=50);K.plate(wh,Polygon([(0,.017),(.0115,0),(0,-.017),(-.0115,0)],[[(0,.0095),(.0062,0),(0,-.0095),(-.0062,0)]]),.0725,.004,'chrome',.0008,2);wh.lv=(0,0);K.nuts(wh,4,.050,.054,.0085)
K.farwheel(wh,WR,.166,rim)
EY=.70
for w in(FX,RX):
    for s in(1,-1): m.merge(wh,(w,s*EY,WR),np.array([[0,-s,0],[s,0,0],[0,0,1.]]))
    for s in(1,-1):
        a=np.linspace(-.3,np.pi+.3,25);q,g,t=ribbon([[(w+np.cos(i)*.335,s*y,WR+np.sin(i)*.335) for y in(.74,.6,.47)] for i in a]);m.add((q,t),'plastic');m.add(box([w,s*.46,.42],[.33,.012,.2],.004),'plastic')
        a=np.linspace(-.06,np.pi+.06,49);yb=lambda x,z:float(np.interp(x,xs,HW)*prof(z));g=[[(w+np.cos(i)*r,s*(yb(np.clip(w+np.cos(i)*r,0,L),max(WR+np.sin(i)*r,.27))+o),WR+np.sin(i)*r) for r,o in((.327,-.05),(.324,.006),(.327,.015),(.334,.022),(.348,.026),(.38,.027),(.412,.023),(.427,.016),(.436,.006),(.44,-.008))] for i in a];q,g,t=ribbon(g);g*=np.sign((g[:,1]*s).sum());m.raw(q,g,np.tile(m.uv('plastic'),(len(q),1)),t)
# ---------- mirrors, handles, rails, seals, wipers, slats, badges
for s in(1,-1):
    wp=lambda v:np.c_[v[:,0]+.02*(v[:,1]*s>0)*1-.012*(v[:,2]>0),v[:,1],v[:,2]*np.where(v[:,1]*s>0,.86,1)]
    m.add(box([1.335,s*.885,.992],[.055,.098,.062],.045,5,warp=wp),'paint',ang=60);m.add(box([1.335,s*.882,.936],[.057,.099,.022],.018,4,warp=wp),'plastic',ang=60);m.add(box([1.392,s*.888,.982],[.004,.082,.056],.0035,3),'mirror');m.add(tube([(1.345,s*.86,.93),(1.35,s*.80,.915),(1.36,s*.735,.925)],[.022,.024,.03],14,.6),'plastic')
    for px,py in((470,688),(650,676)):
        q,g=S.ray((X(px),3*s,Zs(py)),(0,-s,0));P_,T_=prism([(s*a*.0046,-b*.0046) for a,b in((-17,6),(-16,0),(-12,-5),(-5,-8),(6,-9),(14,-9),(17,-6),(17,2),(15,5),(8,6))],.026,.008,4);m.add((P_,T_),'plastic',q-g*.006+[0,0,.012],K.frame(g),lv=(0,1))
    k=np.linspace(0,1,29);XX=1.70+k*1.27;e=np.sin(np.pi*k)**.45;zt=np.interp(XX,xs,T);g=[]
    for x,z,q in zip(XX,zt,e): c_=z-.03+.058*q;h=.012+.016*q;w=.013+.009*q;g.append([(x,s*.505+w*np.sign(np.cos(a))*abs(np.cos(a))**.6,c_+h*np.sign(np.sin(a))*abs(np.sin(a))**.75) for a in np.linspace(0,2*np.pi,16,endpoint=False)+.1])
    q,g_,t=ribbon(g,True);g_*=np.sign((g_*(q-np.repeat(np.mean(g,1),16,0))).sum());v=t.min(1)//16;v=(v>=20)&(v<26)
    for a,b in((~v,'plastic'),(v,'white')): m.raw(q,g_,np.tile(m.uv(b),(len(q),1)),t[a])
    for l in([(349,663),(368,628),(406,597),(448,580),(502,571),(498,655),(349,663)],[(519,652),(524,572),(613,575),(640,605),(640,634),(519,652)]): m.add(tube(sidep(l,s,.0015,6),.0045,6,1,0),'plastic',lv=(0,0))
    q=sidep([(306,826),(610,821)],s,.0,12);m.add(tube(q,.009,8,1,0),'plastic')
m.lv=(0,1)
q=np.array([S.ray((-2,y,.23),(1,0,0))[0] for y in np.linspace(-.70,.70,29)]);m.add(tube(q+[.004,0,-.012],[.02]*29,12,.8,0),'plastic')
for y,a,b in((333,306,538),(340,300,546),(347,296,550)): m.add(tube(frontp([(a,y),(b,y)],-.004,14),.0065,8,.7,0),'plastic')
for a,b in((313,351),(492,530)): m.add(tube(frontp([(a+4,375.5),(b-4,375.5)],.004,6),.012,10,.8,0),'steel')
for a,b in((324,398),(445,519)): q=[(a,234.5),(b,238.5)] if a<400 else [(a,238.5),(b,234.5)];m.add(tube(frontp(q,.004,8),.0055,8,.7,0),'chrome')
for a,b in((1140,1186),(1324,1370)): m.add(tube(rearp([(a,347),(b,347)],.004,6),.014,10,.8,0),'steel')
dia=lambda k:Polygon([(0,.075*k),(.05*k,0),(0,-.075*k),(-.05*k,0)],[[(0,.042*k),(.0275*k,0),(0,-.042*k),(-.0275*k,0)]])
for (px,py,k,d) in((421,243,1.,-1),(1255,187,.92,1)):
    q,g=(S.ray((-2,(px-421)*W/424,(431-py)*H/371),(1,0,0)) if d<0 else S.ray((9,0,(432-py)*H/374),(-1,0,0)));P_,T_=prism(dia(k),.014,.004,3);m.add((P_,T_),'chrome',q+g*(.02 if d<0 else .008),K.frame(g))
for (h,t_,w) in(((1066,612),(1078,706),.0),((1066,776),(1079,694),.0)): q=topp([h,t_],.012,8);m.add(tube(q,.006,8,1,0),'plastic');m.add(ball(q[0],[.016]*3,12),'plastic')
q=rearp([(1255,146),(1322,136)],.014,8);m.add(tube(q,.006,8,1,0),'plastic');m.add(ball(q[0],[.02,.02,.02],14),'plastic')
m.add(tube([(1.70,0,H-.01),(1.715,0,H+.02),(1.95,0,H+.2)],[.014,.006,.003],10,1,0),'plastic');m.lv=(0,2);m.add(box([1.9,0,.30],[1.35,.44,.10],.03),'plastic');m.add(box([3.05,0,.25],[.22,.36,.07],.03),'iron');m.add(lathe([(.016,0),(.02,.002),(.02,.10)],20),'steel',(3.52,-.42,.235),rot(2,0))
CX=(FX+RX)/2;cv=lambda a,o:np.c_[a[:,1],a[:,2],o-a[:,0]];cn=lambda p,n:(cv(p,CX),cv(n,0));D=K.detail(K.lods(m,(26000,8000,2000),conv=cn,parts=(.42,.12,.2)),m,cn)
G=K.GLB();size=(1536,2304);nm=normal_map(hh+hd,MX,MY)
G.mat=[K.coat_mat('Kwid',G.image(base.resize(size,Image.LANCZOS),q=91),G.image(orm.resize((768,1152),Image.LANCZOS),q=88),G.image(nm,'JPEG',92))]
for i,d in enumerate(D): G.mesh.append(dict(name='Kwid'+f'_LOD{i}'*(i>0),primitives=[G.prim(d,0)]));G.nodes.append(dict(name=G.mesh[-1]['name'],mesh=i))
print('LODs',[len(d[3]) for d in D],'KB',G.save(sys.argv[2],'build_kwid.py'))
