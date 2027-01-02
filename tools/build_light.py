"""Three-wheeled auto-rickshaw (measured from the owner's four-view sheet), and a scooter and commuter motorcycle of no particular make, with riders.
usage: build_light.py out.glb  (needs bpy, see vehicle_kit.py).  Game axes: x = left, y = up, z = forward, metres, origin on the ground. Colours: vehicle_kit.PAL"""
import sys
import numpy as np
import vehicle_kit as K
from vehicle_kit import Kit,box,prism,tube,lathe,ball,blob,rot,text
from shapely.geometry import Polygon,Point
from shapely.ops import unary_union
A=lambda *a:np.array(a,float)
lerp=lambda a,b,t:a+(b-a)*t
FWD=np.eye(3);BACK=rot(1,np.pi)                       # plates drawn in x-y that face forwards / backwards
def sheet(k,R,mat,t=.012,up=3,out=None,lv=None,ang=40):
    """pressed panel: rows of points, smoothed, given thickness and rolled edges. mat(i,j) names the colour of cell (i,j), None = open"""
    R=np.array(R,float);n,m=R.shape[:2];C=np.array([K.catmull(r,up) for r in R]);C=np.array([K.catmull(C[:,j],up) for j in range(C.shape[1])]).transpose(1,0,2);a,b=C.shape[:2];P=C.reshape(-1,3)
    du=np.gradient(C,axis=0);dv=np.gradient(C,axis=1);N=np.cross(dv,du);N/=np.linalg.norm(N,axis=-1)[...,None]+1e-9;c=np.array(out if out is not None else P.mean(0));N*=np.sign((N*(C-c)).sum()) or 1;N=N.reshape(-1,3);f={}
    for i in range(a-1):
        for j in range(b-1):
            q=mat(i//up+1,j//up+1) if callable(mat) else mat
            if q: f.setdefault(q,[]).append((i*b+j,i*b+j+1,i*b+b+j+1,i*b+b+j))
    for q,F in f.items():
        F=np.array(F);u,F=np.unique(F,return_inverse=True);F=F.reshape(-1,4);e=np.concatenate([F[:,[g,(g+1)%4]] for g in range(4)]);h=np.sort(e,1);_,i,cn=np.unique(h,axis=0,return_index=True,return_counts=True);e=e[i[cn==1]];p,d=P[u],N[u];s=len(u);r=t*.35
        g=np.zeros_like(p);w=p[e].mean(1);_c=np.zeros(len(p));V=np.r_[p,p-d*t];T=np.r_[F[:,[0,1,2]],F[:,[0,2,3]],F[:,[0,2,1]]+s,F[:,[0,3,2]]+s,np.c_[e[:,0],e[:,1],e[:,1]+s],np.c_[e[:,0],e[:,1]+s,e[:,0]+s]]
        T1=F[:,[0,1,2]];o=np.einsum('ij,ij->i',np.cross(p[T1[:,1]]-p[T1[:,0]],p[T1[:,2]]-p[T1[:,0]]),d[T1[:,0]]).sum();T=T if o>0 else T[:,::-1];V,NN,T,_=K.shade(V,T,ang);k.add((V,NN,T),q,lv=lv)
def text3(k,s,size,at,R,mat='white',depth=.004,sx=1,lv=(0,1)): P,T=text(s,size,depth,.0005,.0012);k.add((P*[sx,1,1],T),mat,at,R,lv=lv)
def lamp(k,at,r,R,c='lens',d=.03,ring='chrome'): # reflector ring and domed lens facing local z
    M=R@np.array([[0,0,1.],[0,1,0],[-1,0,0]]).T;M=R@np.c_[[0,0,1.],[1.,0,0],[0,1.,0]];k.add(lathe([(r*1.02,-d),(r*1.10,-d*.2),(r*1.10,.002),(r*1.05,.008),(r*.97,.004),(r*.94,-.004)],32),ring,at,M,lv=(0,1));k.add(lathe([(1e-3,r*.20),(r*.35,r*.18),(r*.7,r*.10),(r*.95,0)],28),c,at,M)
def person(k,hip,hands,feet,top,leg,head,hair,shoe='shoe',lean=.0,knee=None,w=1.,sleeve=.55,tris=1):
    x,y,z=hip;sh=y+.47;zs=z+.02+lean;S=[('box',[x,y+.27,z+.01+lean*.5],[.155*w,.25,.095],.09,rot(0,np.arctan2(lean,.5))),('ell',[x,y+.02,z],[.165*w,.12,.14]),('cap',[x-.13*w,sh-.02,zs],[x+.13*w,sh-.02,zs],.062,.062)];SK=[];LG=[('ell',[x,y+.0,z+.01],[.15*w,.095,.125])];SH=[]
    for s,(h,f) in zip((1,-1),zip(hands,feet)):
        a=A(x+s*.185*w,sh-.03,zs);h=A(*h);m=(a+h)/2+A(s*.05,-.09,-.01);S.append(('cap',a,lerp(a,m,1),.056,.046));p=lerp(m,h,max(0,sleeve-.5)*2);S.append(('cap',m,p,.045,.040)) if sleeve>.55 else None;SK+=[('cap',p,h,.036,.028),('ell',h+A(0,.005,.01),[.034,.034,.045])]
        g=A(x+s*.085*w,y+.0,z+.03);f=A(*f);kn=A(*(knee(s) if knee else ((g+f)/2+A(s*.03,.22,.16))));LG+=[('cap',g,kn,.085,.062),('cap',kn,f+A(0,.07,-.02),.058,.044)];SH.append(('box',f+A(0,.035,.045),[.042,.036,.125],.034))
    k.add(blob(S,.014,.05,int(900*tris)),top,lv=(0,1));k.add(blob(LG,.014,.04,int(900*tris)),leg,lv=(0,1));k.add(blob(SK,.010,.02,int(500*tris)),'skin',lv=(0,1));[k.add(blob([q],.010,.01,int(140*tris)),shoe,lv=(0,1)) for q in SH]
    k.add(blob([('cap',[x,sh,zs],[x,sh+.10,zs+.01],.052,.05),('ell',[x,sh+.21,zs+.02],[.078,.108,.095]),('ell',[x,sh+.18,zs+.09],[.022,.03,.03])],.010,.03,int(420*tris)),'skin',lv=(0,1))
    hy=sh+.235
    if hair=='helmet': k.add(blob([('ell',[x,hy,zs+.01],[.128,.135,.148]),('cut','box',[x,hy-.055,zs+.16],[.09,.055,.10],.03),('cut','box',[x,hy-.17,zs+.02],[.2,.06,.2],.01)],.010,.02,int(700*tris)),head,lv=(0,1));k.add(blob([('ell',[x,hy-.005,zs+.012],[.118,.10,.143]),('cut','box',[x,hy-.05,zs-.08],[.2,.2,.13],.01)],.012,.01,200),'glass',lv=(0,1))
    else:
        k.add(blob([('ell',[x,hy+.004,zs+.005],[.088,.108,.106]),('cut','box',[x,hy-.09,zs+.10],[.12,.10,.085],.03)]+([('ell',[x,hy-.03,zs-.12],[.05,.05,.045])] if hair=='bun' else []),.010,.02,int(320*tris)),head,lv=(0,1))
    for s in [('box',[x,y+.27,z+.01+lean*.5],[.17*w,.26,.10],.02),('box',[x,sh+.2,zs+.01],[.10,.12,.11],.02)]: k.add(box(s[1],s[2],.04,2),top if s[1][1]<sh else head,lv=(2,2))
    for i,f in enumerate(feet): s=1-2*i;g=A(x+s*.085*w,y,z+.03);f=A(*f);kn=A(*(knee(s) if knee else ((g+f)/2+A(s*.03,.22,.16))));k.add(tube([g,kn,f],[.075,.06,.045],5,1,0),leg,lv=(2,2))
# ============================================================ auto-rickshaw
def steelwheel(R=.235,w=.115):
    k=Kit();k.lv=(0,1);rim=.150;K.tyre(k,R,w,rim,60,3);h=w/2
    for s in(1,-1): k.add(lathe([(rim*1.03,s*h*.72),(rim*1.05,s*h*.90),(rim*1.0,s*h*.95),(rim*.95,s*h*.86),(rim*.93,s*h*.45),(rim*.80,s*h*.34)],44),'steel',ang=50)
    d=Point(0,0).buffer(rim*.86,28)
    for a in np.arange(8)*np.pi/4: d=d.difference(Point(rim*.62*np.sin(a),rim*.62*np.cos(a)).buffer(rim*.115,4))
    P,T=prism(d,.022,.006,3);k.add((np.c_[P[:,2]-.011,P[:,0],P[:,1]],T),'steel');k.add(lathe([(1e-3,.060),(.026,.058),(.034,.050),(.036,.015),(.036,-.015),(.034,-.05),(.026,-.058),(1e-3,-.06)],28),'iron');k.lv=(0,0);K.nuts(k,5,.052,.012,.009,'steel');k.add(lathe([(rim*.42,.013),(rim*.46,.020),(rim*.50,.013)],32),'steel');K.farwheel(k,R,w,rim,'steel','steel');return k
def auto(driver):
    k=Kit();wheel=steelwheel();T_=lambda p,r,m,n=10,s=0,lv=None,up=(0,1,0):k.add(tube(p,r,n,1,s,up),m,lv=lv)
    ang=[0,9,18,28,38,48,57,63,72,81,90];lvl=[[.27,.80,.40],[.33,.90,.49],[.45,.965,.54],[.62,1.03,.57],[.8,1.07,.583],[.93,1.075,.588],[.985,1.06,.588],[.99,1.052,.586],[1.06,1.03,.585],[1.125,.985,.582],[1.155,.967,.58],[1.3,.875,.575],[1.45,.775,.567],[1.6,.675,.555],[1.63,.655,.552],[1.69,.60,.54],[1.725,.55,.52]]
    def arc(l,a): y,zf,w=l;r=np.radians(a);zr=lerp(.55,.47,max(0,(y-1.05)/.65));return [w*np.sin(r)**.62,y,zr+(zf-zr)*max(0,np.cos(r))**.62]
    cowl=[[(lambda p:[-p[0],p[1],p[2]])(arc(l,a)) for a in ang[:0:-1]]+[arc(l,a) for a in ang] for l in lvl]
    def col(i,j):
        m=abs(j-10.5)+.5
        if i<=7: return 'blackpaint'
        if 10<=i<=14 and m<=7: return None if 10<i<14 and m<=6 else 'rubber'
        return 'yellow'
    sheet(k,cowl,col,.014,3,[0,.9,.3]);_c=k.out(0);SF=K.Surf(_c[0],_c[3]);on=lambda x,y:SF.ray((x,y,3),(0,0,-1))[0][2];D=np.array(cowl);g=[D[r,4] for r in(10,11,12,13)]
    ring=[D[10,j] for j in range(4,17)]+[D[r,16] for r in(11,12)]+[D[13,j] for j in range(16,3,-1)]+[D[r,4] for r in(12,11)];ring=np.array(ring+[ring[0]])*A(1.0,1,1)+A(0,0,.004);T_(ring,.011,'rubber',8,0,(0,1))
    T_(D[7,:]+A(0,0,.003),.006,'plastic',6,2,(0,1))
    # raised apron panel, grille slots, dash, steering
    k.add(box([0,1.04,.74],[.46,.07,.12],.03,4),'plastic');k.add(box([0,.66,.72],[.42,.34,.02],.01),'plastic');T_([(0,.4,.74),(0,1.1,.5)],.028,'plastic',14);T_([(-.36,1.09,.42),(-.24,1.11,.47),(.24,1.11,.47),(.36,1.09,.42)],.014,'steel',10,4)
    for s in(1,-1): T_([(s*.25,1.107,.466),(s*.365,1.09,.418)],.022,'rubber',12)
    k.add(lathe([(1e-3,.012),(.055,.01),(.062,.0),(.062,-.05)],28),'plastic',(0,1.125,.62),rot(1,np.pi/2)@rot(2,.5));T_([(0,1.118,1.0),(-.13,1.29,.905),(-.27,1.462,.795)],[.011,.008,.007],'rubber',8,3,(0,1));T_([(-.12,1.262,.932),(-.355,1.655,.66)],.0055,'rubber',6,0,(0,0));k.add(ball([0,1.118,1.0],[.022]*3,14),'plastic',lv=(0,1))
    for s in(1,-1):
        zl=on(s*.37,.83);P,N,T=blob([('ell',[s*.375,.83,zl-.03],[.128,.122,.085]),('ell',[s*.33,.83,zl-.03],[.13,.10,.06]),('ell',[s*.40,.915,zl-.05],[.12,.05,.07])],.012,.06,1100);k.add((P,N,T),'blackpaint');R=rot(1,s*.22);c=A(s*.392,.83,zl+.048);lamp(k,c,.088,R,d=.05);k.add(lathe([(1e-3,.012),(.018,.010),(.022,.0)],16),'chrome',c+R@A(0,0,.014),R@np.c_[[0,0,1.],[1.,0,0],[0,1.,0]],lv=(0,0))
        zi=on(s*.44,1.055);R=rot(1,s*.62);k.add(box([s*.44,1.055,zi+.002],[.088,.045,.024],.012,4,R),'plastic');k.add(box(A(s*.44,1.055,zi+.002)+R@A(0,0,.014),[.074,.033,.018],.012,4,R),'amber')
    # badge and lettering, front and rear
    for y,z,R in((.905,1.078,FWD),(.848,-1.318,BACK)): text3(k,'BAJAJ',.052,(0,y,z),R,sx=1.35)
    sh=Polygon([(-.062,.046),(.062,.046),(.066,.034),(.05,-.034),(.036,-.05),(-.036,-.05),(-.05,-.034),(-.066,.034)]).buffer(.004,3)
    for y,z,R in((.82,1.078,FWD),(.752,-1.314,BACK)):
        for q,m,o in((sh,'white',0),(sh.buffer(-.007),'blackpaint',.0025)): P,T=prism(q,.008,.002,3);k.add((P,T),m,A(0,y,z)+R@A(0,0,o-.004),R,lv=(0,1))
        text3(k,'RE',.062,A(0,y-.006,z)+R@A(0,0,.007),R)
    for i in range(3): k.add(box([0,.735-i*.022,1.068-i*.004],[.10,.005,.008],.003),'plastic',lv=(0,0))
    # front wheel, leading-link fork, springs, mudguard
    k.merge(wheel,(0,.235,1.06))
    for s in(1,-1):
        T_([(s*.085,.56,.89),(s*.086,.36,.95),(s*.086,.235,1.06)],[.024,.022,.022],'plastic',12,4);q=np.linspace(0,1,49);k.add(tube([(s*.108+.017*np.cos(a*2*np.pi*7),.30+.20*a+.0*a,.985-.11*a+.017*np.sin(a*2*np.pi*7)) for a in q],.0045,6,1,0,(1,0,0)),'iron',lv=(0,0));T_([(s*.108,.28,.995),(s*.108,.52,.865)],.010,'steel',8);T_([(s*.108,.28,.995),(s*.108,.52,.865)],.02,'iron',6,0,(1,1))
    R=[]
    for i in range(10): a=lerp(-.12,2.55,i/9);c,q=np.cos(a),np.sin(a);r=.285+.02*np.sin(a);f=lambda x,e:[x,.265+q*e,1.06+c*e];R.append([f(-.135,r-.075),f(-.128,r-.012),f(-.07,r+.012),f(0,r+.018),f(.07,r+.012),f(.128,r-.012),f(.135,r-.075)])
    sheet(k,R,'blackpaint',.008,3,[0,.2,1.06])
    # floor, sills, seats, partition frame
    k.add(box([0,.30,-.02],[.56,.035,.60],.015),'plastic');k.add(box([0,.338,-.02],[.50,.006,.56],.003,2),'floor')
    for i in range(9): k.add(box([(i-4)*.11,.346,-.02],[.018,.004,.54],.003,2),'plastic',lv=(0,0))
    for s in(1,-1): k.add(box([s*.56,.31,-.02],[.035,.05,.60],.018,4),'blackpaint')
    k.add(box([0,.50,.16],[.24,.17,.16],.022,4),'plastic');k.add(box([0,.745,.16],[.275,.055,.215],.038,5),'seat',ang=60);k.add(box([0,.695,.16],[.27,.018,.21],.012),'seatdark');k.add(box([0,.985,-.02],[.23,.125,.036],.03,5,rot(0,-.08)),'seat',ang=60)
    for s in(1,-1):
        T_([(s*.15,.70,-.03),(s*.15,.90,-.045)],.012,'plastic',8);T_([(s*.57,.33,-.09),(s*.59,1.66,-.09)],.017,'plastic',12);T_([(s*.57,.62,-.14),(s*.59,1.66,-.14)],.011,'plastic',10);T_([(s*.53,.80,-.50),(s*.53,.95,-.485),(s*.53,.99,-.44),(s*.53,.995,-.28),(s*.53,.95,-.225),(s*.53,.84,-.2)],.014,'plastic',10,4)
    k.add(box([0,.47,-.12],[.57,.15,.018],.010),'plastic');k.add(box([0,.55,-.47],[.52,.19,.18],.02),'plastic');k.add(box([0,.80,-.42],[.53,.068,.22],.045,5),'seat',ang=60);k.add(box([0,1.05,-.62],[.53,.205,.055],.045,5,rot(0,-.16)),'seat',ang=60)
    for i in range(-5,6): k.add(tube([(i*.095,.872,-.555),(i*.095,1.05,-.562),(i*.095,1.225,-.594)],.0045,5,1,2,(1,0,0)),'seatdark',lv=(0,0));k.add(tube([(i*.095,.869,-.24),(i*.095,.870,-.52)],.0035,5,1,0,(1,0,0)),'seatdark',lv=(0,0))
    # rear tub, belt, canvas rear, hood
    def half(z0): return [[.62,z0]]+[[.625,lerp(z0,-1.16,i/9)] for i in range(1,10)]+[[.61,-1.225],[.56,-1.27],[.48,-1.285],[.38,-1.29],[.30,-1.292],[.15,-1.295]]
    def full(z0): h=half(z0);return h+[[0,-1.296]]+[[-p[0],p[1]] for p in h[::-1]]
    U=full(-.585)
    def low(p): d=.315**2-(p[1]+.9)**2;return max(.37,.235+np.sqrt(d)) if abs(p[0])>.6 and d>0 else .37
    sheet(k,[[[p[0]*(1+.006*np.sin(np.pi*t)),lerp(low(p),.875,t),p[1]] for p in U] for t in(0,.3,.6,.9,1)],'blackpaint',.012,2,[0,.6,-.8]);sheet(k,[[[p[0]*1.006,y,p[1]*1.003] for p in U] for y in(.873,.905,.937)],'yellow',.016,2,[0,.9,-.8]);k.add(box([0,.9,-.95],[.60,.01,.32],.004),'plastic')
    for y in(.70,.74,.78,.82):
        for s in(1,-1): T_([(s*.6265,y,-.62),(s*.628,y,-.9),(s*.6265,y,-1.15)],.0055,'blackpaint',8,0,(0,1))
    V=full(-.66);hs=[.935,1.14,1.3,1.45,1.52];f=lambda y:(y-.935)/.585;wall=[[[p[0]*(1-.035*f(y)**2),y,p[1]+.075*f(y) if p[1]<-1.15 else p[1]] for p in V] for y in hs];n=len(V);sheet(k,wall,lambda i,j:None if i in(2,3) and min(j,n-j)>=15 else 'canvas',.008,2,[0,1.2,-.7])
    z=lambda y:-1.293+.075*f(y);c=[(-.27,1.14),(.27,1.14),(.30,1.17),(.30,1.42),(.27,1.45),(-.27,1.45),(-.30,1.42),(-.30,1.17),(-.27,1.14)];T_([(x,y,z(y)-.003) for x,y in c],.012,'rubber',8,0);k.add(box([0,1.295,z(1.295)+.006],[.295,.15,.003],.002,2,rot(0,.127)),'glass')
    W=lambda p,r=.0065,lv=None:T_(p,r,'piping',6,0,lv)
    for s in(1,-1): W([(s*.385,y,z(y)-.005) for y in(.94,1.14,1.3,1.45,1.52)])
    W([(p[0]*1.012,.945,p[1]*1.006) for p in V]);W([(p[0]*1.012,1.52,p[2]*1.006) for p in wall[4]])
    for s in(1,-1): W(K.catmull([(s*.628,.945,-.66),(s*.625,1.3,-.66),(s*.62,1.47,-.655),(s*.618,1.56,-.63),(s*.615,1.612,-.57),(s*.612,1.628,-.46),(s*.61,1.632,-.1),(s*.60,1.632,.25),(s*.575,1.625,.54)],4))
    for i in range(6): k.add(ball([(i-2.5)*.19,.957,-1.304],[.010,.010,.006],10),'chrome',lv=(0,0))
    for s in(1,-1):
        for i in range(3): k.add(ball([s*.636,.957,-.72-i*.2],[.006,.010,.010],10),'chrome',lv=(0,0))
    st=[[.57,1.715,1.62,.565],[.5,1.74,1.625,.585],[.2,1.775,1.63,.605],[-.15,1.79,1.63,.612],[-.5,1.785,1.625,.616],[-.6,1.78,1.59,.617],[-.68,1.77,1.52,.616],[-.9,1.735,1.518,.61],[-1.05,1.675,1.518,.605],[-1.155,1.6,1.518,.592],[-1.215,1.518,1.516,.52]]
    R=[]
    for zz,t,h,w in st: q=[[1,h],[.995,lerp(h,t,.38)],[.95,lerp(h,t,.72)],[.82,lerp(h,t,.92)],[.5,t],[0,t+.008]];R.append([[-a*w,y,zz] for a,y in q]+[[a*w,y,zz] for a,y in q[:5][::-1]])
    sheet(k,R,'canvas',.010,3,[0,1.2,-.2]);R=np.array(R)
    for i in(2,3,5): T_([p+A(0,.002,0) for p in R[i]],.007,'canvas',6,3,(0,1))
    T_([(-.57,1.63,.575),(-.47,1.695,.59),(-.28,1.722,.597),(0,1.73,.6),(.28,1.722,.597),(.47,1.695,.59),(.57,1.63,.575)],.013,'canvas',10,4)
    # rear wheels, arches, flaps, lamps, hatch, silencer
    for s in(1,-1):
        k.merge(wheel,(s*.545,.235,-.9),rot(1,0 if s>0 else np.pi));R=[]
        for i in range(12): a=lerp(-.05,3.1,i/11);c,q=np.cos(a),np.sin(a);f=lambda x,r:[s*x,.235+q*r,-.9+c*r];R.append([f(.60,.335),f(.635,.334),f(.658,.322),f(.668,.300),f(.667,.262)])
        sheet(k,R,'blackpaint',.010,3,[0,.235,-.9]);k.add(box([s*.57,.30,-1.215],[.10,.11,.006],.004),'rubber')
        k.add(box([s*.50,.72,-1.287],[.068,.13,.022],.012,4),'plastic');k.add(box([s*.50,.778,-1.304],[.056,.062,.014],.010,4),'amber');k.add(box([s*.50,.660,-1.304],[.056,.050,.014],.010,4),'red')
        T_([(s*.56,1.30,.55),(s*.64,1.275,.56),(s*.695,1.30,.56),(s*.715,1.36,.555),(s*.715,1.42,.55)],.009,'plastic',8,4);k.add(lathe([(1e-3,-.05),(.04,-.045),(.068,-.022),(.080,.004),(.080,.012),(.074,.016)],36),'gloss',(s*.715,1.45,.547),rot(1,np.pi/2));k.add(lathe([(1e-3,.013),(.075,.013)],32),'mirror',(s*.715,1.45,.547),rot(1,np.pi/2))
    k.add(box([0,.655,-1.300],[.345,.205,.008],.006,4),'blackpaint')
    for s in(1,-1):
        for i in range(4): T_([(s*.09,.74-i*.062,-1.308),(s*.29,.74-i*.062,-1.308)],.0095,'blackpaint',10,0,(0,1))
        k.add(tube([(s*.352,.80,-1.303),(s*.352,.84,-1.303)],.009,8,1,0),'plastic',lv=(0,0));k.add(tube([(s*.352,.48,-1.303),(s*.352,.52,-1.303)],.009,8,1,0),'plastic',lv=(0,0))
    k.add(box([0,.40,-1.29],[.50,.03,.02],.012),'plastic');k.add(lathe([(1e-3,-.155),(.045,-.152),(.055,-.14),(.056,.14),(.045,.152),(1e-3,.155)],28),'steel',(.10,.30,-1.12));T_([(-.06,.30,-1.12),(-.16,.30,-1.12),(-.22,.33,-1.05),(-.22,.36,-.95)],.018,'iron',10,4);k.add(lathe([(.02,-.48),(.03,-.40),(.03,-.12),(.075,-.09),(.085,0),(.075,.09),(.03,.12),(.03,.4),(.02,.48)],24),'iron',(0,.27,-.9))
    if driver: person(k,(0,.84,.10),[(.31,1.10,.42),(-.31,1.10,.42)],[(.14,.345,.44),(-.14,.345,.44)],'khaki','khaki','hair','short',knee=lambda s:(s*.15,.80,.50))
    return k
# ============================================================ scooter
def alloy(R,w,rim,n,twin=0,disc=.09):
    k=Kit();k.lv=(0,1);K.tyre(k,R,w,rim,60,3);h=w/2
    for s in(1,-1): k.add(lathe([(rim*1.03,s*h*.70),(rim*1.05,s*h*.86),(rim*.99,s*h*.90),(rim*.93,s*h*.6),(rim*.90,s*h*.1)],44),'dark',ang=50)
    b=[(-.05,.16),(.05,.16),(.028,.55),(.05,.93),(-.05,.93),(-.028,.55)];q=unary_union([Point(0,0).buffer(rim*.25,16)]+[Polygon([(rim*(x*np.cos(a)+y*np.sin(a)),rim*(-x*np.sin(a)+y*np.cos(a))) for x,y in b]) for a in np.arange(n)*2*np.pi/n+(.0)]).buffer(.004,3).buffer(-.004,3);P,T=prism(q,h*.8,.006,3);k.add((np.c_[P[:,2]-h*.4,P[:,0],P[:,1]],T),'dark');k.add(lathe([(1e-3,h*1.3),(.018,h*1.25),(.022,h*.6),(.022,-h*.6),(.018,-h*1.25),(1e-3,-h*1.3)],20),'steel')
    if disc: k.lv=(0,0);K.brake(k,disc,h*.95,'gloss')
    K.farwheel(k,R,w,rim,'dark','dark');k.add(lathe([(rim,-h*.8),(1e-3,-h*.5)],12),'dark',lv=(2,2));return k
def guard(k,c,r,w,a0,a1,mat,t=.006,drop=.35):
    R=[]
    for i in range(9): a=lerp(a0,a1,i/8);u=A(0,np.sin(a),np.cos(a));R.append([A(*c)+u*(r-w*drop*abs(x)**3)+A(x*w,0,0) for x in(-1,-.8,-.4,0,.4,.8,1)])
    sheet(k,R,mat,t,3,c)
def scooter(rider):
    k=Kit();T_=lambda p,r,m,n=10,s=4,lv=None:k.add(tube(p,r,n,1,s,(0,1,0) if abs(p[-1][1]-p[0][1])<.1 else (1,0,0)),m,lv=lv);fw=alloy(.23,.095,.155,5,disc=.085);rw=alloy(.23,.10,.155,5,disc=0);k.merge(fw,(0,.23,.60));k.merge(rw,(0,.23,-.55))
    # apron, headset, tail, seat
    lean=rot(0,-.24);k.add(blob([('box',[0,.64,.475],[.165,.27,.028],.027,lean),('ell',[0,.62,.50],[.10,.24,.055],lean),('box',[0,.42,.44],[.13,.08,.05],.045),('ell',[0,.86,.455],[.17,.06,.05])],.011,.05,2600),'paint');k.add(box([0,.63,.425],[.145,.22,.014],.012,4,lean),'plastic')
    k.add(blob([('ell',[0,.985,.43],[.135,.075,.095]),('cap',[-.17,.99,.40],[.17,.99,.40],.040,.040),('ell',[0,.955,.47],[.10,.07,.07])],.011,.05,1500),'paint');k.add(box([0,1.02,.375],[.10,.035,.02],.012,4,rot(0,-.5)),'gloss');k.add(blob([('ell',[0,.975,.522],[.088,.045,.026]),('ell',[0,.945,.530],[.055,.035,.022])],.009,.02,420),'lens')
    for s in(1,-1):
        k.add(blob([('ell',[s*.115,.80,.505],[.034,.055,.026])],.009,.01,200),'amber',lv=(0,1));T_([(s*.17,.99,.40),(s*.24,.995,.375),(s*.34,.99,.335)],.013,'steel',10);T_([(s*.235,.995,.377),(s*.345,.99,.333)],.019,'rubber',12,0);T_([(s*.225,.985,.41),(s*.30,.975,.405),(s*.335,.972,.375)],.0055,'steel',6,3,(0,0))
        T_([(s*.20,1.0,.40),(s*.225,1.09,.40),(s*.27,1.145,.40)],.006,'plastic',8);k.add(blob([('ell',[s*.30,1.165,.40],[.062,.040,.020])],.009,.01,320),'gloss');k.add(box([s*.30,1.165,.383],[.052,.031,.003],.002,2),'mirror',lv=(0,1))
        T_([(s*.10,.70,-.50),(s*.135,.80,-.53),(s*.145,.83,-.62),(s*.10,.835,-.74),(0,.835,-.77)],.011,'steel',10);T_([(s*.062,.23,.60),(s*.066,.34,.55),(s*.06,.50,.49)],[.018,.018,.022],'plastic',12)
    guard(k,(0,.23,.60),.262,.066,.15,2.35,'paint')
    k.add(blob([('box',[0,.57,-.36],[.135,.13,.30],.10),('ell',[0,.665,-.60],[.115,.075,.20]),('ell',[0,.52,-.20],[.13,.15,.10]),('cut','cap',[-.3,.23,-.55],[.3,.23,-.55],.275,.275)],.012,.07,3200),'paint')
    for s in(1,-1): T_([(s*.138,.55,-.16),(s*.144,.60,-.36),(s*.120,.665,-.62)],.007,'chrome',8,4,(0,1))
    k.add(blob([('box',[0,.728,-.20],[.125,.045,.22],.040),('box',[0,.755,-.50],[.115,.048,.20],.042)],.012,.05,1300),'seatdark');k.add(box([0,.325,.13],[.165,.028,.24],.02,4),'plastic');k.add(box([0,.355,.13],[.13,.004,.20],.003,2),'rubber')
    for i in range(5): k.add(box([(i-2)*.05,.361,.13],[.012,.003,.19],.002,2),'rubber',lv=(0,0))
    # engine and transmission case, exhaust, stand, rear lamp, plate, flap
    k.add(blob([('box',[.115,.27,-.40],[.035,.062,.24],.05),('ell',[.125,.25,-.55],[.045,.09,.10]),('ell',[.125,.29,-.24],[.04,.08,.09])],.011,.04,900),'grey');k.add(lathe([(1e-3,.0),(.05,.0),(.058,-.01),(.06,-.03)],24),'steel',(.178,.25,-.55),lv=(0,1));k.add(box([0,.36,-.25],[.10,.08,.14],.03),'iron')
    T_([(-.10,.26,-.22),(-.14,.22,-.34)],.016,'iron',10,0);k.add(tube([(-.15,.225,-.34),(-.155,.255,-.50),(-.16,.29,-.76)],[.036,.050,.046],20,1,4,(1,0,0)),'dark');k.add(tube([(-.195,.265,-.44),(-.20,.29,-.66)],[.022,.024],12,.6,0,(1,0,0)),'chrome',lv=(0,1));k.add(lathe([(.018,-.02),(.022,.0),(.022,.03)],14),'steel',(-.16,.292,-.80),rot(1,np.pi/2),lv=(0,1))
    k.add(blob([('ell',[0,.655,-.775],[.095,.045,.040])],.010,.01,400),'red')
    for s in(1,-1): k.add(blob([('ell',[s*.105,.625,-.735],[.026,.030,.040])],.009,.01,140),'amber',lv=(0,1))
    k.add(box([0,.50,-.80],[.085,.05,.004],.003,2,rot(0,.2)),'white');k.add(box([0,.40,-.795],[.07,.10,.006],.004,2,rot(0,.12)),'plastic');T_([(.08,.28,.0),(.15,.12,-.10)],.010,'iron',8,0,(0,1));T_([(.10,.36,-.52),(.10,.60,-.46)],.022,'steel',12,0,(0,1))
    if not rider:
        for c,h,q in(([0,.62,.47],[.16,.33,.03],'paint'),([0,.97,.44],[.15,.07,.09],'paint'),([0,.55,-.38],[.12,.15,.36],'paint'),([0,.75,-.32],[.12,.05,.36],'seatdark'),([0,.33,.12],[.15,.04,.28],'plastic'),([0,1.0,.38],[.34,.015,.015],'plastic'),([0,.655,-.76],[.09,.04,.04],'red'),([-.15,.27,-.55],[.04,.04,.24],'dark')): k.add(box(c,h,0),q,lv=(3,3))
        for z in(.60,-.55): k.add(lathe([(1e-3,-.045),(.22,-.045),(.23,0),(.22,.045),(1e-3,.045)],10),'rubber',(0,.23,z),lv=(3,3))
    if rider: person(k,(0,.835,-.16),[(.30,1.00,.345),(-.30,1.00,.345)],[(.10,.355,.20),(-.10,.355,.20)],'shirt','denim','helmet','helmet',lean=.03,knee=lambda s:(s*.13,.79,.20));person(k,(0,.865,-.50),[(.13,1.10,-.22),(-.13,1.10,-.22)],[(.16,.38,-.22),(-.16,.38,-.22)],'kurta','cream','hair','bun',w=.9,knee=lambda s:(s*.17,.76,-.16))
    return k
# ============================================================ motorcycle
def moto(rider):
    k=Kit();T_=lambda p,r,m,n=12,s=4,lv=None:k.add(tube(p,r,n,1,s,(0,1,0) if abs(p[-1][1]-p[0][1])<.1 else (1,0,0)),m,lv=lv);k.merge(alloy(.30,.085,.225,6,disc=.12),(0,.30,.66));k.merge(alloy(.30,.10,.225,6,disc=0),(0,.30,-.62));k.add(lathe([(1e-3,-.05),(.065,-.045),(.075,-.02),(.075,.03),(.06,.045)],32),'steel',(0,.30,-.62))
    for s in(1,-1):
        T_([(s*.085,.30,.66),(s*.085,.58,.56)],.024,'plastic',14,0);T_([(s*.085,.55,.57),(s*.085,.94,.435)],.016,'chrome',14,0);T_([(0,1.0,.42),(s*.10,1.02,.42),(s*.20,1.07,.39),(s*.36,1.055,.30)],.011,'chrome',10);T_([(s*.25,1.066,.36),(s*.37,1.053,.293)],.018,'rubber',12,0);T_([(s*.23,1.06,.40),(s*.31,1.045,.385),(s*.35,1.04,.35)],.005,'steel',6,3,(0,0))
        T_([(s*.19,1.065,.40),(s*.22,1.16,.40),(s*.27,1.215,.40)],.006,'plastic',8);k.add(blob([('ell',[s*.30,1.235,.40],[.065,.038,.020])],.009,.01,320),'gloss');k.add(box([s*.30,1.235,.383],[.055,.030,.003],.002,2),'mirror',lv=(0,1))
        T_([(s*.10,.30,-.62),(s*.095,.34,-.15)],[.02,.026],'plastic',10,0);T_([(s*.118,.34,-.58),(s*.112,.68,-.44)],.012,'chrome',10,0);q=np.linspace(0,1,57);k.add(tube([(s*.116+.024*np.cos(a*2*np.pi*8),.40+.24*a,-.555+.10*a+.024*np.sin(a*2*np.pi*8)) for a in q],.0055,6,1,0,(0,0,1)),'red',lv=(0,0));T_([(s*.116,.40,-.555),(s*.114,.64,-.455)],.024,'red',8,0,(1,1))
        k.add(blob([('ell',[s*.105,.66,-.13],[.030,.085,.13]),('ell',[s*.10,.70,-.24],[.026,.045,.10])],.010,.04,500),'paint');k.add(blob([('ell',[s*.155,.86,.48],[.045,.020,.026])],.009,.01,160),'amber',lv=(0,1));T_([(s*.06,.86,.47),(s*.13,.86,.48)],.007,'plastic',6,0,(0,1));k.add(blob([('ell',[s*.15,.70,-.74],[.042,.020,.026])],.009,.01,160),'amber',lv=(0,1));T_([(s*.05,.70,-.72),(s*.13,.70,-.74)],.007,'plastic',6,0,(0,1));T_([(s*.09,.33,.02),(s*.20,.33,.02)],.012,'rubber',10,0);T_([(s*.09,.42,-.33),(s*.19,.42,-.33)],.011,'rubber',10,0,(0,1))
    guard(k,(0,.30,.66),.328,.058,.35,2.5,'paint');guard(k,(0,.30,-.62),.345,.075,.75,3.0,'plastic')
    k.add(blob([('ell',[0,.80,.17],[.135,.115,.235]),('ell',[0,.80,-.02],[.095,.08,.15]),('ell',[0,.76,.29],[.115,.09,.11])],.012,.07,2200),'paint');k.add(lathe([(1e-3,.014),(.030,.012),(.034,.002)],24),'chrome',(0,.905,.19),rot(2,np.pi/2),lv=(0,1))
    for s in(1,-1): T_([(s*.128,.80,.30),(s*.138,.815,.17),(s*.108,.80,.0)],.005,'chrome',6,4,(0,0))
    k.add(blob([('box',[0,.815,-.20],[.12,.040,.17],.038),('box',[0,.845,-.50],[.112,.040,.20],.038)],.012,.05,1300),'seatdark');k.add(blob([('box',[0,.755,-.50],[.095,.05,.20],.045),('ell',[0,.765,-.68],[.075,.045,.12])],.011,.04,900),'paint')
    for s in(1,-1): T_([(s*.115,.80,-.40),(s*.135,.84,-.56),(s*.12,.855,-.72),(0,.85,-.765)],.011,'steel',10)
    # engine: finned barrel, crankcases, frame, exhaust, chain case
    k.add(box([0,.40,.02],[.11,.095,.16],.035,4),'grey');k.add(lathe([(.02,.155),(.07,.152),(.085,.14),(.09,.10),(.09,-.10),(.085,-.135),(.07,-.147),(.02,-.15)],36),'grey',(0,.37,-.02));k.add(lathe([(.02,.150),(.055,.148),(.065,.138),(.068,.10)],32),'dark',(0,.40,.11));R=rot(0,.22)
    k.add(box([0,.55,.075],[.062,.10,.062],.02,3,R),'iron')
    for i in range(7): k.add(box(A(0,.55,.075)+R@A(0,-.075+i*.025,0),[.092,.0042,.092],.003,2,R),'steel',lv=(0,1))
    k.add(box(A(0,.55,.075)+R@A(0,.118,0),[.07,.025,.07],.016,4,R),'grey');T_([(0,.94,.42),(0,.70,.36),(0,.42,.24)],.022,'plastic',12);T_([(0,.88,.38),(0,.72,.10),(0,.70,-.30),(0,.72,-.60)],.020,'plastic',10);T_([(0,.70,-.12),(0,.38,-.14)],.02,'plastic',10,0)
    T_([(-.03,.60,.16),(-.05,.50,.25),(-.10,.30,.20),(-.125,.245,.0),(-.13,.26,-.25)],.019,'chrome',14);k.add(tube([(-.13,.26,-.24),(-.145,.30,-.50),(-.155,.35,-.86)],[.030,.046,.044],22,1,4,(1,0,0)),'chrome');k.add(tube([(-.185,.315,-.40),(-.196,.345,-.66)],[.018,.022],12,.6,0,(1,0,0)),'dark',lv=(0,1));k.add(box([.105,.345,-.36],[.012,.045,.28],.010,3,rot(0,-.10)),'plastic')
    # headlamp cowl, clocks, tail
    k.add(blob([('ell',[0,.93,.52],[.10,.095,.085]),('ell',[0,1.02,.50],[.085,.05,.05]),('box',[0,.95,.46],[.07,.07,.05],.03)],.011,.04,1200),'paint');lamp(k,A(0,.915,.588),.068,rot(0,.08));k.add(box([0,1.055,.455],[.085,.022,.04],.014,4,rot(0,-.5)),'gloss');k.add(blob([('ell',[0,.77,-.80],[.065,.034,.035])],.009,.01,260),'red');k.add(box([0,.60,-.855],[.085,.05,.004],.003,2,rot(0,.25)),'white');k.add(box([0,.66,-.82],[.05,.07,.008],.005,2,rot(0,.3)),'plastic')
    T_([(.09,.30,.0),(.16,.06,-.10)],.010,'iron',8,0,(0,1))
    if rider: person(k,(0,.90,-.18),[(.32,1.075,.32),(-.32,1.075,.32)],[(.15,.34,.02),(-.15,.34,.02)],'cream','denim','maroon','helmet',lean=.08,knee=lambda s:(s*.165,.74,.20))
    return k
G=K.GLB();pa,po=[K.Image.fromarray(x) for x in K.pal_img()];G.mat=[K.coat_mat('Light',G.image(pa,'PNG'),G.image(po,'PNG'))]
for n,k in(('Auto',auto(1)),('AutoParked',auto(0)),('Scooter',scooter(1)),('ScooterOnly',scooter(0)),('Moto',moto(1))):
    D=K.lods(k,(0,0,0),parts=(.45,.14,.035),perr=(.0006,.003,.010));D=K.detail(D,k)
    for i,d in enumerate(D): G.mesh.append(dict(name=n+f'_LOD{i}'*(i>0),primitives=[G.prim(d,0)]));G.nodes.append(dict(name=G.mesh[-1]['name'],mesh=len(G.mesh)-1))
    print(n,[len(d[3]) for d in D])
print('KB',G.save(sys.argv[1],'build_light.py'))
