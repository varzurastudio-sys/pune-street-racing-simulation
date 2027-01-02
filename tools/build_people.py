"""Pedestrians: eight people of no one in particular, dressed for a street in Pune. Everything is modelled here from rounded volumes; no scans or photos.
Rest pose: standing, arms 25 degrees out. x = the person's left, y up, z forward, metres. Each has 13 joints, three levels of detail and a material number per vertex (web/js/people.js gives the colours).
Usage: python3 build_people.py out.glb [name ...]"""
import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np, vehicle_kit as K
from vehicle_kit import Kit,box,tube,ball,lathe,rot,prism,Surf
from scipy.ndimage import gaussian_filter,map_coordinates
A=lambda *v:np.array(v,float);lerp=lambda a,b,t:a+(b-a)*t
MAT=['skin','hair','top','bottom','shoe','sole','accent','eye','iris','lip','metal','bag','belt','screen','blouse','mark'];GRP=['torso','leg','arm','head','skirt','foot','rigid']
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
# ---------- smooth union of capsules, ellipsoids and round boxes ('cut' first subtracts). Each volume is worked out only near itself, which keeps fine grids quick
def dist(q,G):
    R=q[-1] if np.ndim(q[-1])==2 else None
    if q[0]=='cap': a,e=A(*q[1]),A(*q[2]);t=np.clip(((G-a)@(e-a))/((e-a)@(e-a)+1e-12),0,1);return np.linalg.norm(G-a-t[...,None]*(e-a),axis=-1)-(q[3]+(q[4]-q[3])*t)
    Q=G-A(*q[1]);Q=Q if R is None else Q@R;h=A(*q[2])
    if q[0]=='ell': l=np.linalg.norm(Q/h,axis=-1);return l*(l-1)/(np.linalg.norm(Q/h**2,axis=-1)+1e-9)
    w=abs(Q)-h+q[3];return np.linalg.norm(np.maximum(w,0),axis=-1)+np.minimum(w.max(-1),0)-q[3]
def reach(q):
    if q[0]=='cap': m=max(q[3:5]);p=np.array([q[1],q[2]],float);return p.min(0)-m,p.max(0)+m
    h=A(*q[2]);h=abs(q[-1])@h if np.ndim(q[-1])==2 else h;return A(*q[1])-h,A(*q[1])+h
def blob(S,res=.008,k=.03):        # every item may carry its own blend as ('k',value,item)
    S=[(q[1],q[2]) if q[0]=='k' else (min(k,.007) if q[0]=='cut' else k,q) for q in S];r=[reach(q) for _,q in S if q[0]!='cut'];lo=np.min([a for a,_ in r],0)-4*res;n=np.ceil((np.max([b for _,b in r],0)+4*res-lo)/res).astype(int)+1;ax=[(lo[i]+np.arange(n[i])*res) for i in range(3)];D=np.full(n,.2,np.float32)
    from skimage.measure import marching_cubes
    for k,q in S:
        neg=q[0]=='cut';q=q[1:] if neg else q;a,b=reach(q);m=k+3*res;i0=np.clip(np.floor((a-m-lo)/res).astype(int),0,n);i1=np.clip(np.ceil((b+m-lo)/res).astype(int)+1,0,n)
        if (i1<=i0).any(): continue
        w=tuple(slice(x,y) for x,y in zip(i0,i1));G=np.stack(np.meshgrid(*[ax[i][w[i]] for i in range(3)],indexing='ij'),-1).astype(np.float32);d=dist(q,G);E=D[w]
        D[w]=np.maximum(E,-d)+np.maximum(k-abs(E+d),0)**2/k*.25 if neg else np.minimum(E,d)-np.maximum(k-abs(E-d),0)**2/k*.25
    P,T,_,_=marching_cubes(D,0,spacing=(res,)*3);g=np.gradient(D,res);N=np.stack([map_coordinates(v,(P/res).T,order=1) for v in g],1);return P+lo,N/(np.linalg.norm(N,axis=1)[:,None]+1e-9),T
# ---------- small wrinkles pushed into cloth: smooth noise stretched along given directions
_r=np.random.default_rng(5);_V=gaussian_filter(_r.standard_normal((64,64,64)),1.6,mode='wrap');_V/=_V.std()
def noise(P,f): return map_coordinates(_V,(np.asarray(P)*f*64%64).T,order=1,mode='grid-wrap')
ridge=lambda v:1-np.minimum(abs(v)*1.6,1)
def ribbon(P,N,w,t,steps=5):                # strap, belt or scarf: P along it, N away from the body, w half width, t half thickness
    P,N=A(*P),A(*N);w=np.broadcast_to(w,len(P)).astype(float)
    if steps>1 and len(P)>2: P,N=K.catmull(P,steps),K.catmull(N,steps);w=np.interp(np.linspace(0,len(w)-1,len(P)),np.arange(len(w)),w)
    d=np.gradient(P,axis=0);d/=np.linalg.norm(d,axis=1)[:,None]+1e-12;N=N-d*np.einsum('ij,ij->i',N,d)[:,None];N/=np.linalg.norm(N,axis=1)[:,None]+1e-12;e=np.cross(d,N);a=np.arange(10)/10*2*np.pi;ca,sa=[np.sign(v)*abs(v)**q for v,q in((np.cos(a),.7),(np.sin(a),.5))];V=(P[:,None]+e[:,None]*(ca[None]*w[:,None])[...,None]+N[:,None]*(sa*t)[None,:,None]).reshape(-1,3);n=10;k=len(P)-1;T=[q for i in range(k) for j in range(n) for q in((i*n+j,i*n+(j+1)%n,i*n+n+j),(i*n+(j+1)%n,i*n+n+(j+1)%n,i*n+n+j))]+[(0,j+1,j) for j in range(1,n-1)]+[(k*n,k*n+j,k*n+j+1) for j in range(1,n-1)];return V,np.array(T)
def lay(S,pts,side,lift):                   # points on the cloth along a drawn line, close together so that nothing sinks in; side 1 = front, -1 = back
    p=A(*pts);l=np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))];t=np.linspace(0,l[-1],max(3,int(l[-1]/.022)));h=[S.ray([np.interp(v,l,p[:,0]),np.interp(v,l,p[:,1]),side*.5],[0,0,-side]) for v in t];h=[q for q in h if q];P=A(*[q[0] for q in h]);N=A(*[q[1] for q in h]);z=P[:,2]*side;z=np.maximum(z,np.convolve(np.pad(z,2,'edge'),np.ones(5)/5,'valid'));P[:,2]=z*side
    N=np.stack([np.convolve(np.pad(N[:,i],2,'edge'),np.ones(5)/5,'valid') for i in range(3)],1);N/=np.linalg.norm(N,axis=1)[:,None];return list(P+N*lift),list(N)
class Body:
    def __init__(s,H=1.72,female=False,build=1.,head=1.):
        s.k=k=H/1.72;s.f=female;s.b=build;s.hip=.925*k;s.hx=(.088 if female else .084)*k;s.knee=.50*k;s.ank=.085*k;s.sh=(1.372 if female else 1.388)*k;s.sx=(.150 if female else .168)*k*(.5+.5*build);s.ua=.285*k;s.fa=.25*k;s.hd=1.598*k+(head-1)*.10;s.hs=head*(.96 if female else 1.)*k**.35;s.nk=1.46*k
        a=np.radians(25);s.d=A(np.sin(a),-np.cos(a),0);s.S=A(s.sx,s.sh,-.012*k);s.E=s.S+s.d*s.ua;s.W=s.E+s.d*s.fa+A(0,0,.012);s.kit=Kit();s.kit.uv=lambda m:A(-1,-1) if isinstance(m,str) else np.array([(MAT.index(m[0])+.5)/32,(GRP.index(m[1])+.5)/16])
    def add(s,g,mat,grp,at=(0,0,0),R=None,ang=70,lv=(0,2),mir=None,body=0): s.kit.add(g,(mat,grp),at,R,ang,mir,lv,body)
    def cloth(s,S,mat,grp,fold=None,res=.0085,k=.05,lv=(0,2)):       # smooth volume, then wrinkles along its normals
        P,N,T=blob(S,res,k)
        if fold is not None: P=P+N*fold(P,N)[:,None]
        s.add((P,T),mat,grp,lv=lv,ang=180,body=1);return P,T
    # joints: 0 pelvis 1 chest 2 head | 3 4 5 left thigh shin foot | 6 7 8 right | 9 10 left upper arm, forearm | 11 12 right
    def joints(s): f=lambda v:[-v[0],v[1],v[2]];a,e=list(s.S),list(s.E);return [[0,s.hip,0],[0,s.hip+.16*s.k,-.01],[0,s.nk,-.015],[s.hx,s.hip,0],[s.hx,s.knee,.008],[s.hx,s.ank,-.012],[-s.hx,s.hip,0],[-s.hx,s.knee,.008],[-s.hx,s.ank,-.012],a,e,f(a),f(e)]
    def weights(s,P,g):
        W=np.zeros((len(P),13));k=s.k;x,y=P[:,0],P[:,1];ax=abs(x);L=ss(-.02,.02,x);hi=ss(s.hip+.02,s.hip+.26*k,y)
        for i,name in enumerate(GRP):
            m=g==i
            if not m.any(): continue
            w=np.zeros((m.sum(),13));X,Y,l,ch=x[m],y[m],L[m],hi[m]
            if name in('torso','arm'):
                Q=np.c_[ax[m],Y,P[m,2]]-s.S;u=Q@s.d;xb=.155*k*(s.sx/(.18*k))+.30*np.maximum(u,0);ar=ss(-.05,.045,u)*ss(xb-.028,xb+.022,ax[m]) if name=='torso' else np.ones(len(X));el=ss(s.ua-.045,s.ua+.045,u);w[:,0]=(1-ar)*(1-ch);w[:,1]=(1-ar)*ch;q=ss(-.01,.01,X)
                for o,c in((9,q),(11,1-q)): w[:,o]=ar*c*(1-el);w[:,o+1]=ar*c*el
            elif name=='rigid': w[:,1]=1        # bags and scarves hang from the chest
            elif name=='head': h=ss(s.nk-.03*k,s.nk+.035*k,Y);w[:,2]=h;w[:,1]=1-h
            elif name=='foot': q=(X>0)*1.;w[:,5]=q;w[:,8]=1-q
            else:
                sk=name=='skirt';l=ss(-.075*k,.075*k,X) if sk else l;t=ss(s.hip+(.03 if sk else .05)*k,s.hip-(.22 if sk else .10)*k,Y-(0 if sk else .25)*(ax[m]-s.hx));kn=ss(s.knee+.055*k,s.knee-.055*k,Y)*(.75 if sk else 1);an=0 if sk else ss(s.ank+.03,s.ank-.02,Y);w[:,0]=(1-t)*(1-ch);w[:,1]=(1-t)*ch
                for o,c in((3,l),(6,1-l)): w[:,o]=t*c*(1-kn);w[:,o+1]=t*c*kn*(1-an);w[:,o+2]=t*c*kn*an
            W[m]=w
        j=np.argsort(-W,1)[:,:4];v=np.take_along_axis(W,j,1);v/=v.sum(1)[:,None];q=np.floor(v*255+.5).astype(int);q[:,0]+=255-q.sum(1);j[q==0]=0;return j.astype('u1'),q.astype('u1')
# ---------- head and face, centred between the ears
def head(b,hair='short',brow=1.,beard=0,mous=0,age=0,bindi=False,specs=False):
    f=b.f;jw=.90 if f else 1.;s=b.hs;c=A(0,b.hd,-.005);M=lambda p:np.asarray(p,float)*s+c
    def put(g,mat,lv=(0,2),grp='head',ang=80,body=0): b.add((M(g[0]),)+tuple(g[1:]),mat,grp,lv=lv,ang=ang,body=body)
    sk=[('ell',[0,.036,-.014],[.0745,.086,.092]),('ell',[0,-.030,.020],[.059*jw,.076,.066]),('cap',[-.024*jw,-.072,.030],[.024*jw,-.072,.030],.024,.024),('ell',[0,-.093,.056],[.017*jw,.0135,.015]),('ell',[0,.045,.052],[.056,.036,.030]),('cap',[0,-.06,-.018],[0,-.155,-.030],.046 if f else .053,.050 if f else .058)]
    for q in(1,-1): sk+=[('ell',[q*.041,-.026,.056],[.021,.017,.019]),('cap',[q*.013,.0175,.0765],[q*.046,.0165,.060],.0052 if f else .0072,.0045)]
    sk+=[('ell',[0,-.060,.064],[.025,.019,.0195])]
    fine=[('cap',[0,.008,.078],[0,-.026,.0945],.0062,.0088),('ell',[0,-.031,.0965],[.0098,.0088,.0095])]
    for q in(1,-1): fine+=[('ell',[q*.0115,-.0345,.0865],[.0072,.0066,.0095])]
    for q in(1,-1): fine+=[('ell',[q*.0765,-.006,-.010],[.0065,.029,.0165],rot(1,-q*.35))]
    # broad forms blend widely, then nose, lids, ears and lips with a tighter blend
    S=[('k',.030,q) for q in sk]+[('k',b_,('cut','ell',[q*c_[0],*c_[1:]],r_)) for q in(1,-1) for b_,c_,r_ in((.014,(.0315,.0015,.0865),[.0155,.0090,.0115]),)]+[('k',.0085,q) for q in fine]
    for q in(1,-1): S+=[('k',.005,('ell',[q*.0315,.0005,.0685],[.0158,.0132,.0125])),('k',.0015,('cut','ell',[q*.0315,-.0002,.083],[.0128,.0045 if f else .0039,.012])),('k',.006,('cut','ell',[q*.0845,-.004,-.004],[.006,.019,.009],rot(1,-q*.35))),('k',.002,('cut','ell',[q*.0058,-.0395,.0915],[.0030,.0028,.0045]))]
    P,N,T=blob(S,.0029);put((P,T),'skin',body=1);F=Surf(P,T);on=lambda pts,l=0:A(*[q[0]+A(0,0,l) for q in(F.ray([x,y,.3],[0,0,-1]) for x,y in pts)])
    # hair that grows out of the skin: lift(x,y,z,angle from the front) metres; where it is below zero the skin covers it
    th=np.arctan2(abs(P[:,0]),P[:,2]);ear=ss(.0695,.0735,abs(P[:,0]))*ss(.031,.024,P[:,1])*ss(-.050,-.040,P[:,2])
    def grow(d,lv=(0,2)): k=(d[T]>-.0012).any(1);p,n,t=K.compact(P+N*d[:,None],N,T[k]);put((p,n,t),'hair',lv,body=1)
    for q in(1,-1):
        put(ball([q*.0312,0,.0672],[.0120,.0112,.0118],20),'eye',(0,1));e=lathe([(1e-4,.0006),(.0032,.0003),(.0053,-.0004),(.0058,-.0016)],18);put((e[0]@rot(1,-np.pi/2).T*[1,1,1]+[q*.0308,-.0002,.0794],e[1]),'iris',(0,1))
        put(tube(on([(q*(.0185+.026*t),.0036+.0024*np.sin(np.pi*t**.9)) for t in np.linspace(0,1,6)],.0002),[.0006,.0011,.0012,.0012,.0011,.0006],6),'hair',(0,0))         # lashes
        put(tube(on([(q*(.0125+.037*t),.0165+.0055*np.sin(np.pi*min(1,t*.85+.05))) for t in np.linspace(0,1,7)],-.0004),np.array([.0020,.0028,.0029,.0026,.0022,.0017,.0010])*brow*(.72 if f else 1),8,.5,up=(0,0,1)),'hair',(0,1))
    u=on([(x,-.0592+.0012*np.cos(x*260)) for x in np.linspace(-.0220,.0220,9)],-.0013);l=on([(x,-.0652+7*x*x) for x in np.linspace(-.0200,.0200,9)],-.0013);put(tube(on([(x,-.0620-.0006*np.cos(x*200)) for x in np.linspace(-.0225,.0225,9)],.0004),.0007,6),'belt',(0,0))
    sh=np.sin(np.linspace(.12,np.pi-.12,9))**.6;put(tube(u,.0029*sh,8,1),'lip',(0,1));put(tube(l,(.0042 if f else .0035)*sh,8,1),'lip',(0,1))
    # hair: a shell over the skull, cut to a hairline, with strand grooves
    def shell(S,grp='head',amp=.0016,fr=34,dirn=(1,.25,.25),res=.0042,k=.02,lv=(0,2)):
        P,N,T=blob(S,res,k);P=P+N*(amp*noise(P*A(*dirn),fr/6))[:,None];put((P,T),'hair',lv,grp,body=1)
    line=np.interp(th,[0,.35,.7,1.,1.25,1.5,1.7,1.9,2.2,3.15],[.083,.086,.078,.055,.016,-.012,-.004,-.030,-.062,-.078] if not f else [.088,.083,.070,.046,.022,.004,.008,-.025,-.060,-.075]);m=ss(-.002,.020,P[:,1]-line)*(1-ear);top=ss(.03,.11,P[:,1])
    vol=(.0055+.0105*top*(1+.35*ss(-.02,.07,P[:,2]))+(.006*top*ss(-.03,.04,P[:,0]) if hair=='side' else 0)) if not f else .0062+.004*top
    if f: vol=vol-(.0075*np.exp(-(P[:,0]/.0022)**2)*ss(-.01,.02,P[:,2])*ss(.05,.07,P[:,1]))
    grow(-.0016+(vol+.0016)*m+.0011*m*noise(P*A(1.,.18,.3) if f else P*A(1,.35,.3),6.)*(1 if f else 1.7))
    if hair in('bun','plait','long','pony'):
        if hair=='bun': shell([('ell',[0,.0,-.113],[.040,.038,.032])],k=.012,dirn=(1,.4,.2))
        if hair=='long': shell([('box',[0,-.095,-.066],[.078,.115,.028],.026),('ell',[0,-.02,-.055],[.082,.07,.055]),('cap',[.070,.02,-.03],[.074,-.16,-.005],.016,.012),('cap',[-.070,.02,-.03],[-.074,-.16,-.005],.016,.012)],dirn=(1.3,.10,.5),amp=.0012,k=.035)
        if hair=='pony': shell([('ell',[0,.045,-.125],[.022,.022,.022]),('cap',[0,.045,-.135],[0,-.06,-.165],.024,.027),('cap',[0,-.06,-.165],[0,-.165,-.135],.027,.010)],dirn=(1.3,.15,.6),amp=.002,k=.02)
        if hair=='plait':
            P=[];
            for i in range(13): t=i/12;y=-.035-.33*t;P.append(('ell',[.007*(1 if i%2 else -1),y,-.098-.018*np.sin(t*2)-.016*t],[.019*(1-.45*t),.019,.016*(1-.4*t)],rot(2,.55*(1 if i%2 else -1))))
            shell(P,k=.006,amp=.0006);put(ball([0,-.375,-.128],[.010,.008,.010],12),'accent',(0,1))
    if mous: w=.0265;cy=-.0468-.16*abs(P[:,0])-3*P[:,0]**2;m=ss(.0062,.0022,abs(P[:,1]-cy)*(1+.5*abs(P[:,0])/w))*ss(w,w-.006,abs(P[:,0]))*ss(.05,.06,P[:,2]);grow(-.0015+(.0015+.0026*mous)*m+.0005*m*noise(P*A(1,.3,1),9.),(0,1))
    if beard: y=P[:,1];e=np.interp(th,[0,.2,.33,.5,.8,1.1,1.4],[-.074,-.073,-.050,-.050,-.034,-.012,.012]);m=ss(-.001,.011,e-y)*ss(-.128,-.112,y)*ss(1.66,1.50,th)*(1-ear);grow(-.0015+.0048*m+.0006*m*noise(P*A(1,.4,1),9.),(0,1))
    if bindi: put(ball(on([(0,.0165)])[0],[.0034,.0034,.0014],12),'mark',(0,1))
    if specs:
        for q in(1,-1): a=np.linspace(0,2*np.pi,24);put(tube(np.c_[q*.033+.021*np.cos(a),-.001+.0165*np.sin(a),np.full(24,.0935)-.16*abs(.021*np.cos(a)*q+.033-.02)],.0013,6,1,1),'belt',(0,1));put(tube([[q*.053,.004,.088],[q*.074,.004,.060],[q*.0805,.002,-.005],[q*.079,-.012,-.018]],.0012,6),'belt',(0,1))
        put(tube([[-.0125,.002,.0955],[0,.0045,.0985],[.0125,.002,.0955]],.0012,6),'belt',(0,1))
    return M
def hand(b,side,hold=False):   # relaxed hand hanging from the wrist, palm towards the thigh
    k=b.k**.6*(.90 if b.f else 1);d=b.d*[side,1,1];o=b.W*[side,1,1];y=-d;z=A(0,0,1);x=np.cross(y,z);R=np.c_[x,y,z];S=[('cap',[0,.07,0],[0,-.01,0],.0265 if not b.f else .023,.0215 if not b.f else .019),('box',[0,-.045,.002],[.0125,.040,.037],.0115),('cap',[-side*.004,-.012,.018],[-side*.012,-.050,.046],.0125,.0095),('cap',[-side*.012,-.050,.046],[-side*.017,-.080,.050],.0092,.0075)]
    for i,(zz,l) in enumerate(((.029,.072),(.0105,.080),(-.0085,.074),(-.0265,.058))):
        c=.30+.09*i;p=A(0,-.080,zz);a=p+A(-side*np.sin(c*.5)*l*.45,-l*.45,0);e=a+A(-side*np.sin(c*1.6)*l*.55,-np.cos(c*1.6)*l*.55,0);S+=[('cap',p,a,.0088,.0080),('cap',a,e,.0080,.0062)]
    P,N,T=blob(S,.0036,.007);b.add((P*k@R.T+o,T),'skin','arm',lv=(0,2),ang=80)
def forearm(b,f,t,r0,r1,mat='skin'):           # bare arm from fraction f of the whole arm to the wrist
    for s in(1,-1): q=A(s,1,1);p=lambda u:(b.S+(b.E-b.S)*u*2 if u<.5 else b.E+(b.W-b.E)*(u-.5)*2)*q;b.add(blob([('cap',p(f),p(.5),r0*b.k,.041*b.k*(.86 if b.f else 1)),('cap',p(.5),p(.68),.040*b.k*(.86 if b.f else 1),.039*b.k*(.85 if b.f else 1)),('cap',p(.68),p(t),.039*b.k*(.85 if b.f else 1),r1)],.0075,.02),mat,'arm',body=1)
def sleeves(b,to,r0,r1):
    o=[]
    for s in(1,-1):
        q=A(s,1,1);S_,E_,W_=b.S*q,b.E*q,b.W*q
        if to<=.5: o.append(('cap',S_,lerp(S_,E_,to*2),r0,r1))
        else: o+=[('cap',S_,E_,r0,(r0+r1)/2),('cap',E_,lerp(E_,W_,(to-.5)*2),(r0+r1)/2,r1)]
    return o
def sleeve_cut(b,to):        # flat cuff across the arm
    o=[]
    for s in(1,-1): q=A(s,1,1);p=lerp(b.S,b.E,to*2) if to<=.5 else lerp(b.E,b.W,(to-.5)*2);x=np.cross(-b.d,[0,0,1]);R=np.c_[x,-b.d,[0,0,1]];c=p+b.d*.10;F=np.diag(q);o.append(('cut','box',c*q,[.09,.10,.11],.004,F@R@F))
    return o
def legs(b,mat='bottom',r=(.090,.066,.052),to=.045,fold=.0022,wide=1.,lv=(0,2),top=.06):
    k=b.k;S=[('ell',[0,b.hip+(.01 if top>0 else -.10)*k,-.006],[(.150 if not b.f else .158)*k*(1 if top>0 else .72),.105*k,(.112 if top>0 else .070)*k])]
    for s in(1,-1): S+=[('cap',[s*b.hx,b.hip-.06*k,-.004],[s*b.hx,b.knee,.010],r[0]*k,r[1]*k*wide),('cap',[s*b.hx,b.knee,.010],[s*b.hx,to+.01,-.020],r[1]*k*wide,r[2]*k*wide),('ell',[s*.062*k,b.hip-.045*k,-.062*k],[.074*k,.085*k,.060*k])][:3 if top>0 else 2]
    S+=[('cut','box',[0,to-.10,0],[.5,.10,.5],.004),('cut','box',[0,b.hip+top*k+.1,0],[.4,.1,.4],.004)]
    def fo(P,N):
        y=P[:,1]/k;a=np.exp(-((y-.50)/.09)**2)*1.2+np.exp(-((y-.13)/.08)**2)*1.5+np.exp(-((y-.86)/.07)**2)*.9+.25;q=noise(P*A(1,2.2,1),1.5);return fold*a*(ridge(q)*1.6-.8)*ss(to+.004,to+.04,P[:,1])
    return b.cloth(S,mat,'leg',fo,k=.035,lv=lv)
def torso(b,hem,r=1.,bust=0,sl=(.34,.052,.058),grp='torso',mat='top',k=.06,extra=(),fold=.0024,neck=.058,waist=.90,flare=0,lo=None):
    q=b.k;w=b.b*q;f=b.f;S=[('ell',[0,1.265*q,-.006],[(.150 if f else .166)*w*r,.175*q,(.103 if f else .114)*w*r]),('ell',[0,1.07*q,.004],[(.126 if f else .150)*w*r*(waist/.90),.17*q,(.096 if f else .112)*w*r*(1+.0*flare)]),('cap',[0,b.sh-.03*q,-.014],[0,b.nk-.012*q,-.022],.080*q,.060*q)]+[('cap',[i*.030*q,b.nk-.040*q,-.022],[i*b.sx*.93,b.sh+.004*q,-.014],.050*q,.046*q) for i in(1,-1)]
    if f and bust: S+=[('ell',[s*.062*q,1.245*q,.068*q],[.060*q,.060*q,.050*q*bust]) for s in(1,-1)]
    y0=min(hem,.93*q);S+=[('box',[0,(y0+1.0*q)/2,-.002],[(.152 if f else .153)*w*r,max((1.0*q-y0)/2,.05)+.05,(.112 if f else .114)*w*r],.095*q)];S+=([('ell',[i*.055*q,b.hip-.045*q,-.060*q],[.092*q,.098*q,.074*q]) for i in(1,-1)]+[('ell',[0,b.hip+.01*q,-.004],[.168*q*max(1,w),.12*q,.128*q])] if hem<b.hip+.02 else [])+sleeves(b,*sl)+list(extra)+[('cut','box',[0,hem-.15,0],[.6,.15,.5],.004)]+sleeve_cut(b,sl[0])+[('cut','ell',[0,b.nk+.062*q,.010],[neck*q,.075*q,.060*q])]
    def fo(P,N):
        y=P[:,1]/q;d=abs(np.linalg.norm(np.c_[abs(P[:,0]),P[:,1],P[:,2]]-b.E,axis=1));a=.45+(.3 if grp=='skirt' else 1.1)*np.exp(-((y-1.0)/.07)**2)+1.2*np.exp(-(d/.09)**2)+.9*np.exp(-((np.hypot(abs(P[:,0])-.13*q,P[:,1]-1.33*q))/.07)**2);return fold*a*(ridge(noise(P*A(1.3,2.0,1.3),1.5))*1.6-.8)*ss(hem+.004,hem+.05,P[:,1])*(abs(N[:,1])<.9)+flare*ss(hem+.35,hem,P[:,1])*np.sin(np.arctan2(P[:,0],P[:,2])*9+noise(P,1.)*.8)
    return b.cloth(S,mat,grp,fo,k=k)
def collar(b,mat='top',h=.030,open_=.62,stand=False):
    q=b.k;a=np.linspace(open_ if not stand else .12,2*np.pi-(open_ if not stand else .12),26);c=A(0,b.nk+.008,-.018*q);r=.071*q;p=np.c_[np.sin(a)*r,np.cos(a)*-.012,np.cos(a)*r*1.02]+c;b.add(ribbon(p,np.c_[np.sin(a),a*0-.25,np.cos(a)],h*.55,.003,2),mat,'torso',lv=(0,1))
    if not stand:
        for s in(1,-1): P,T=prism([(0,0),(.052*s,-.010),(.044*s,-.062),(.012*s,-.040)][::s],.004,.0016,2);b.add((P@rot(0,-.62).T@rot(1,s*.42).T+c+A(s*.012,.004,.073*q),T),mat,'torso',lv=(0,1))
def front(b,g,mat,x0,y0,y1,w,t,lv=(0,1),btn=0,skirt=False):   # strip lying on the front of the clothes; optional buttons
    S=Surf(*g);P,_=lay(S,[(x0,y0),(x0,y1)],1,.0026);b.add(ribbon(P,np.tile([0,0,1.],(len(P),1)),w,t,1),mat[0],mat[1],lv=(0,0))
    for y in np.linspace(y0,y1,btn+2)[1:-1] if btn else []:
        h=S.ray([x0,y,.5],[0,0,-1])
        if h: b.add(ball(h[0]+h[1]*.0052,[.0052,.0052,.0022],12),'belt' if mat[0]!='belt' else 'metal',mat[1],lv=(0,0))
    return S
def shoes(b,kind='shoe'):
    k=b.k**.8*(.90 if b.f else 1)
    for s in(1,-1):
        o=A(s*b.hx,0,0)+A(s*.006,0,0);M=lambda g:(g[0]*[k,k,k]@rot(1,s*.10).T+o,g[1] if len(g)==2 else g[2])
        def sole(h,r,f):
            z=np.linspace(-.080,.187,15);w=np.interp(z,[-.080,-.070,-.045,.0,.05,.10,.135,.165,.182,.187],[.012,.028,.037,.034,.040,.0455,.043,.031,.014,.004])*f;P,T=prism([(-x,-q) for x,q in zip(w,z)]+[(x,-q) for x,q in zip(w[::-1],z[::-1])],h,r,2);b.add(M((P@rot(0,-np.pi/2).T,T)),'sole','foot',lv=(0,1),ang=45)
        if kind in('sandal','bare','flat'):
            S=[('cap',[0,.11,-.014],[0,.050,-.018],.029,.033),('ell',[0,.030,-.030],[.030,.030,.034]),('cap',[0,.040,.0],[.0,.022,.095],.034,.022),('ell',[.0,.020,.118],[.040,.014,.036])]+[('cap',[s*(-.026+.0135*i),.015,.140-.0035*i*i],[s*(-.027+.0135*i),.013,.166-.005*i*i-.002*i],.0095-.0009*i,.0085-.0009*i) for i in range(5)]
            b.add(M(blob(S,.0050,.012)),'skin','foot',lv=(0,2));sole(.011,.003,.97)
            if kind!='bare':
                for z,y in((.085,.046),(.045,.063)) if kind=='sandal' else ((.100,.040),): b.add(M(tube([[-.043,.010,z],[-.031,y*.82,z],[0,y,z-.002],[.031,y*.82,z],[.043,.010,z]],.010,8,.25)),'shoe','foot',lv=(0,1))
        else:
            hi=kind=='sneaker';S=[('cap',[0,.095 if hi else .075,-.022],[0,.045,-.022],.034,.038),('ell',[0,.038,-.040],[.036,.038,.038]),('cap',[0,.056,.005],[0,.036,.090],.040,.031),('ell',[0,.032,.120],[.045,.030,.066]),('cut','box',[0,-.045,.05],[.1,.060,.3],.003)]
            b.add(M(blob(S,.0055,.03)),'shoe','foot',lv=(0,2));sole(.020,.004,1.)
            for i in range(4): b.add(M(tube([[-.020,.0685-.0075*i,.030+.019*i],[0,.0745-.0078*i,.034+.019*i],[.020,.0685-.0075*i,.030+.019*i]],.0026,6)),'eye' if hi else 'belt','foot',lv=(0,0))
def belt(b,y): q=b.k;a=np.linspace(0,2*np.pi,48);b.add(ribbon(np.c_[np.sin(a)*.153*q*b.b,np.full(48,y),np.cos(a)*.116*q*b.b-.004],np.c_[np.sin(a),a*0,np.cos(a)],.018,.004,1),'belt','leg',lv=(0,1));b.add(box([0,y,.118*q*b.b],[.021,.016,.004],.003,2),'metal','leg',lv=(0,0))
def backpack(b,g,sz=1.):
    q=b.k;S=Surf(*g);z=S.ray([0,1.22*q,-.5],[0,0,1])[0][2];c=A(0,1.205*q,z-.060*sz);P,N,T=blob([('box',c,[.145*sz,.205*sz,.066*sz],.050*sz),('box',c+A(0,-.065*sz,-.066*sz),[.110*sz,.095*sz,.030*sz],.026)],.0085,.012);P=P+N*(.0016*noise(P,1.4))[:,None];b.add((P,T),'bag','rigid',body=1)
    b.add(tube([c+A(-.03,.19*sz,.03),c+A(0,.235*sz,.02),c+A(.03,.19*sz,.03)],.006,8),'belt','rigid',lv=(0,1));b.add(tube([c+A(x,.020*sz-.05*(x/.11)**2*sz,-.0985*sz) for x in np.linspace(-.10,.10,9)*sz],.0026,6),'metal','rigid',lv=(0,0));b.add(tube([c+A(x*sz,(.155-.10*(abs(x)/.14)**4)*sz,-.0665*sz+.02*(abs(x)/.14)**4) for x in np.linspace(-.13,.13,13)],.0026,6),'metal','rigid',lv=(0,0))
    for s in(1,-1):
        p,pn=lay(S,[(s*x*q,y*q) for x,y in((.140,1.10),(.126,1.19),(.110,1.28),(.096,1.395))],1,.010);t=S.ray([s*.098*q,2,-.012],[0,-1,0]);b.add(ribbon([c+A(s*.115*sz,-.15*sz,.05),A(s*.172*q*b.b,1.06*q,-.02)]+p+[t[0]+A(0,.008,0),c+A(s*.085*sz,.165*sz,.045)],[A(s,0,-.2),A(s,0,.3)]+pn+[A(0,1,0),A(0,1,-.6)],.021,.0045,3),'bag','rigid',lv=(0,2))
def tote(b,side=-1,top=True):
    q=b.k;c=A(side*.250*q,.86*q,-.045);P,N,T=blob([('box',c,[.040,.125,.155],.030),('cut','box',c+A(0,.16,0),[.022,.06,.14],.02)],.0075,.01);P=P+N*(.003*noise(P,1.2))[:,None];b.add((P,T),'bag','rigid',body=1)
    for d in(-.012,.012): b.add(tube([c+A(d,.11,.075),A(side*.205*q+d,1.10*q,.045),A(side*.150*q+d,b.sh+.052*q,-.012),A(side*.200*q+d,1.10*q,-.085),c+A(d,.11,-.075)],.0062,8,1,6),'bag','rigid',lv=(0,1))
def watch(b,side): q=A(side,1,1);p=lerp(b.E,b.W,.93)*q;d=b.d*q;R=K.frame(d,(0,0,1));a=np.linspace(0,2*np.pi,20);b.add(tube([p+R@A(.0265*np.cos(t),.0265*np.sin(t),0) for t in a],.0075,8,.35,1),'belt','arm',lv=(0,1));b.add(ball(p+A(side*.026,.008,0),[.006,.014,.014],12),'metal','arm',lv=(0,0))
def bangles(b,n=3,mat='metal'):
    for s in(1,-1):
        q=A(s,1,1);R=K.frame(b.d*q,(0,0,1))
        for i in range(n): p=lerp(b.E,b.W,.90-.035*i)*q;b.add(tube([p+R@A(.0245*np.cos(t),.0245*np.sin(t),0) for t in np.linspace(0,2*np.pi,20)],.0021,6,1,1),mat,'arm',lv=(0,1))
# ---------- the eight
def office():
    b=Body(1.74,build=1.03);legs(b,r=(.090,.068,.058),to=.040);g=torso(b,b.hip+.035,r=1.0,sl=(.93,.052,.038));front(b,g,('top','torso'),0,b.nk-.065,b.hip+.05,.016,.0016,btn=6);S=Surf(*g);h=S.ray([.075,1.28*b.k,.5],[0,0,-1]);b.add(box(h[0]+h[1]*.001,[.048,.055,.0022],.002,2,np.c_[np.cross([0,1,0],h[1]),np.cross(h[1],np.cross([0,1,0],h[1])),h[1]]),'top','torso',lv=(0,0));collar(b);belt(b,b.hip+.030);shoes(b,'leather');head(b,'side',mous=1.);[hand(b,s) for s in(1,-1)];watch(b,1);return b
def polo():
    b=Body(1.70,build=1.10);legs(b,r=(.092,.069,.060),to=.035,fold=.0028);g=torso(b,b.hip-.055,r=1.05,sl=(.36,.054,.060));front(b,g,('top','torso'),0,b.nk-.060,1.27,.015,.0016,btn=2);collar(b,h=.026);forearm(b,.30,.96,.045,.029);shoes(b,'sneaker');head(b,'short',beard=1,mous=1.1);[hand(b,s) for s in(1,-1)];watch(b,1);return b
def student():
    b=Body(1.73,build=.93);legs(b,r=(.085,.061,.049),to=.050);g=torso(b,b.hip-.045,r=1.03,sl=(.34,.052,.062),neck=.064);forearm(b,.28,.96,.040,.026);shoes(b,'sneaker');backpack(b,g);head(b,'short',specs=True);[hand(b,s) for s in(1,-1)];return b
def kurta_woman():
    b=Body(1.60,female=True);legs(b,r=(.072,.050,.038),to=.070,fold=.0014,top=-.25);g=torso(b,b.knee+.02,bust=1,r=1.0,sl=(.66,.046,.042),grp='skirt',flare=.004,waist=.90)
    b.kit.p[-1]=None;b.kit.p.pop();split(b,g,'top');front(b,g,('accent','torso'),0,b.nk-.055,1.16,.015,.0016,btn=3);shoes(b,'flat');head(b,'plait',bindi=True);S=Surf(*g);k=b.k
    for s in(1,-1):          # dupatta over both shoulders
        p,pn=lay(S,[(s*x*k,y*k) for x,y in((.095,.96),(.088,1.14),(.084,1.30),(.082,1.39))],1,.012);t=S.ray([s*.085*k,2,-.015],[0,-1,0]);r,rn=lay(S,[(s*x*k,y*k) for x,y in((.080,1.39),(.076,1.20),(.074,.98))],-1,.010);b.add(ribbon(p+[t[0]+A(0,.011,0)]+r,pn+[A(0,1,0)]+rn,.036,.0055,2),'accent','rigid',body=1)
    forearm(b,.60,.96,.036,.0235);[hand(b,s) for s in(1,-1)];bangles(b,2);return b
def split(b,g,mat,y=None,grp=('torso','skirt')):        # upper part follows arms and chest, lower part follows the legs
    P,T=g;y=b.hip+.10*b.k if y is None else y;c=P[T].mean(1);c=(c[:,1]>y)|(abs(c[:,0])>.235*b.k);_,N,_=shade_n(P,T)
    for m,q in((c,grp[0]),(~c,grp[1])): p,n,t=K.compact(P,N,T[m]);b.add((p,n,t),mat,q,body=1)
def shade_n(P,T): f=np.cross(P[T[:,1]]-P[T[:,0]],P[T[:,2]]-P[T[:,0]]);f*=np.sign(np.einsum('ij,ij->i',P[T[:,0]]-P.mean(0),f).sum());N=np.zeros_like(P);[np.add.at(N,T[:,k],f) for k in range(3)];return P,N/(np.linalg.norm(N,axis=1)[:,None]+1e-12),T
def sari():
    b=Body(1.57,female=True,build=1.08);k=b.k;q=torso(b,1.13*k,bust=1,r=1.0,sl=(.30,.046,.048),mat='blouse',waist=.9,neck=.066);b.cloth([('ell',[0,1.10*k,.002],[.122*k*b.b,.13*k,.092*k])],'skin','torso',lv=(0,1))
    def fo(P,N): a=np.arctan2(P[:,0],P[:,2]);f=np.exp(-(a/.55)**2);return .0070*f*np.sin(P[:,0]*260)*ss(b.hip+.05,b.hip-.15,P[:,1])+.004*(1-f)*np.sin(a*11+noise(P,.8))*ss(b.hip,.2,P[:,1])+.002*(ridge(noise(P*A(1,2,1),1.8))*1.6-.8)
    g=b.cloth([('box',[0,(b.hip-.03*k)/2-.05,-.002],[.150*k*b.b,(b.hip-.03*k)/2+.05,.122*k*b.b],.110*k),('cap',[-.03,b.hip+.08*k,0],[.03,b.hip+.08*k,0],.110*k,.110*k),('ell',[0,b.hip-.03*k,-.030*k],[.160*k*b.b,.13*k,.120*k]),('cap',[0,.02,-.028],[0,.45*k,-.004],.186,.145),('cut','box',[0,-.073,0],[.5,.1,.5],.004),('cut','box',[0,b.hip+.225*k,0],[.5,.1,.5],.01)],'top','skirt',fo,res=.0075)
    n=rot(2,-.62);ch=('ell',[0,1.265*k,-.006],[.164*k*b.b,.193*k,.120*k]);B=[ch,('ell',[0,1.07*k,.004],[.140*k*b.b,.19*k,.109*k*b.b])]+[('ell',[s*.062*k,1.245*k,.070*k],[.072*k,.072*k,.064*k]) for s in(1,-1)]+[('cap',[.030*k,b.nk-.036*k,-.022],[b.sx*.93,b.sh+.006*k,-.014],.060*k,.056*k)]
    c0=A(.03,1.235*k,0);P=blob(B+[('cut','box',c0+n@A(.24,0,0),[.15,.6,.4],.01,n),('cut','box',c0-n@A(.235,0,0),[.15,.6,.4],.01,n),('cut','box',[0,.86*k,0],[.5,.06*k,.5],.01),('cut','box',[.32*k,1.3*k,0],[.14*k,.4,.4],.01)],.0068,.045)[0:3]
    p,nn,t=P;p=p+nn*(.0030*(ridge(noise(p@n*A(2.6,.5,1),2.))*1.6-.8))[:,None];b.add((p,t),'top','torso',ang=180,body=1);g2=(p,t)
    S=Surf(p,t)
    for i,x in enumerate((.055,.085,.115)):          # the loose end over the left shoulder, in three pleats
        o=.004+.005*(i%2);f=[S.ray([x*k,y*k,.5],[0,0,-1]) for y in(1.28,1.33)];u=S.ray([x*k,2,-.03],[0,-1,0]);r=[S.ray([x*k,y*k,-.5],[0,0,1]) for y in(1.33,1.26,1.18)];f=[h for h in f if h];r=[h for h in r if h];z=min(h[0][2] for h in r)-o-.004;Q=[h[0]+h[1]*o for h in f]+[u[0]+A(0,o,0)]+[h[0]+h[1]*o for h in r]+[A(x*k,y*k,z-.010-.012*j) for j,y in enumerate((1.05,.90,.74,.58,.44))];V=[h[1] for h in f]+[A(0,1,-.2)]+[h[1] for h in r]+[A(.25*(i-1),0,-1)]*5
        b.add(ribbon(Q,V,np.linspace(.024,.034,len(Q))*k,.0045),'top','rigid',body=1);b.add(ribbon([A(x*k,y*k,z-.010-.012*3.9) for y in(.47,.45,.43)],[A(.25*(i-1),0,-1)]*3,.0345*k,.0056,2),'accent','rigid',lv=(0,1))
    forearm(b,.26,.96,.043,.0245);shoes(b,'flat');head(b,'bun',bindi=True);[hand(b,s) for s in(1,-1)];bangles(b,4);tote(b,-1);return b
def college():
    b=Body(1.63,female=True,build=.97);legs(b,r=(.083,.055,.044),to=.055);g=torso(b,b.hip+.005,bust=1,r=1.02,sl=(.27,.046,.051),neck=.070,flare=.002);forearm(b,.22,.96,.040,.0235);shoes(b,'sneaker');head(b,'long');[hand(b,s) for s in(1,-1)];tote(b,1);watch(b,-1);return b
def elder():
    b=Body(1.66,build=1.02);legs(b,mat='top',r=(.080,.076,.068),to=.045,fold=.002,top=-.20);g=torso(b,b.knee+.06,r=1.07,sl=(.90,.055,.050),grp='skirt',flare=.005,neck=.056,fold=.003);b.kit.p.pop();split(b,g,'top');front(b,g,('top','torso'),0,b.nk-.05,1.16,.016,.0018,btn=3);collar(b,stand=True,h=.022);shoes(b,'sandal');head(b,'grey',mous=1.35,specs=True);[hand(b,s) for s in(1,-1)];M=b.hs;c=A(0,b.hd,-.005)
    P,N,T=blob([('ell',[0,.045,-.014],[.0915,.108,.108]),('cap',[0,.105,-.075],[0,.118,.055],.046,.040),('cut','box',[0,-.02,0],[.2,.098,.2],.004,rot(0,-.10)),('k',.03,('cut','box',[0,.245,0],[.2,.1,.2],.004))],.0045,.03);b.add((P*M+c,T),'eye','head',body=1);return b
def child():
    b=Body(1.34,build=.98,head=1.10);k=b.k;legs(b,r=(.082,.060,.055),to=.04);g=torso(b,b.hip+.03,r=1.03,sl=(.32,.052,.060));front(b,g,('top','torso'),0,b.nk-.050,b.hip+.05,.013,.0015,btn=5);collar(b,h=.024);belt(b,b.hip+.030);forearm(b,.26,.96,.042,.024);backpack(b,g,.84);shoes(b,'leather');head(b,'short',brow=.85);[hand(b,s) for s in(1,-1)];return b
ALL=dict(Office=office,Polo=polo,Student=student,Kurta=kurta_woman,Sari=sari,College=college,Elder=elder,Child=child)
def build(name):
    b=ALL[name]();k=b.kit;D=[]
    for i,(head,rest,w) in enumerate(((5200,9800,.10),(1400,4200,.05),(420,1080,.02))):       # faces keep a share of their own
        R=[[],[],[],[]];o=0
        for hd in(True,False):
            M=[m for bd in(1,0) for m in[k.out(i,bd)] if m is not None];n=np.cumsum([0]+[len(m[0]) for m in M]);P,N,U=[np.concatenate([m[j] for m in M]) for j in range(3)];T=np.concatenate([m[3]+q for m,q in zip(M,n)]);T=K.fixwind(P,N,T);g=(U[T[:,0],1]*16+.001).astype(int)==GRP.index('head');P,N,T,U=K.compact(P,N,T[g==hd],U)
            _,j,v=np.unique(np.c_[np.round(P*2e4),np.round(N*(40 if i<2 else 0)),np.round(U*1e4)].astype(np.int64),axis=0,return_index=True,return_inverse=True);P,N,U=P[j],N[j],U[j];T=v.ravel()[T];T=T[(T[:,0]!=T[:,1])&(T[:,1]!=T[:,2])&(T[:,0]!=T[:,2])];T=K.simp(P,N,T,head if hd else rest,.05,w,0);P,N,T,U=K.compact(P,N,T,U)
            for r,q in zip(R,(P,N,U,T+o)): r.append(q)
            o+=len(P)
        D.append(tuple(np.concatenate(r) for r in R))
    D=K.detail(D,k,far=.16,rays=18);out=[]
    for P,N,U,T,o in D: m=np.floor(U[:,0]*32+.001).astype(int);g=np.floor(U[:,1]*16+.001).astype(int);o=o.copy();o[:,1]=m*15;J,W=b.weights(P,g);out.append((P,N,np.zeros((len(P),2)),T,o,J,W))
    print(name,[len(d[3]) for d in out],flush=True);return b,out
if __name__=='__main__':       # one process per person, four at a time
    import subprocess,tempfile,pickle
    if sys.argv[1]=='--one': pickle.dump((lambda r:(r[0].joints(),r[1]))(build(sys.argv[2])),open(sys.argv[3],'wb'));sys.exit()
    names=sys.argv[2:] or list(ALL);d=tempfile.mkdtemp();Q=list(names);run=[];env={**os.environ,'OMP_NUM_THREADS':'1'}
    while Q or run:
        while Q and len(run)<4: n=Q.pop(0);run.append(subprocess.Popen([sys.executable,os.path.abspath(__file__),'--one',n,f'{d}/{n}'],env=env))
        if run.pop(0).wait(): sys.exit('failed')
    G=K.GLB();G.mat=[dict(name='People',doubleSided=True)]
    for n in names:
        j,D=pickle.load(open(f'{d}/{n}','rb'))
        for l,m in enumerate(D): G.mesh.append(dict(primitives=[G.prim(m,0)]));G.nodes.append(dict(name=n+(f'_LOD{l}' if l else ''),mesh=len(G.mesh)-1,**({'extras':dict(joints=[[round(float(v),4) for v in q] for q in j])} if not l else {})))
    print('KB',G.save(sys.argv[1],'build_people.py'))
