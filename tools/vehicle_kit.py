"""Shared modelling kit for every vehicle builder (run with a Python that has Blender's `bpy`, plus numpy, scipy, pillow, scikit-image, shapely, meshoptimizer).
  box / prism / text   real Blender Bevel, 3-5 segments      lathe / tube / blob   smooth turned, bent and organic parts
  shade                face-area weighted normals, sharp only across real creases
  refine               panel gaps, inset glass, lamps and swage lines of a traced height field cut into the body, wheel openings cut as geometry with a rolled lip
  Kit.lods             three levels of detail                write_glb             one GLB, one PBR texture set per vehicle
Axes are the caller's own; Kit only stores triangles."""
import json,struct,io
import numpy as np, bpy, meshoptimizer as mo
from scipy.ndimage import map_coordinates,gaussian_filter,maximum_filter
from scipy.sparse import csr_matrix
from scipy.spatial import cKDTree
from PIL import Image
# ---------- PBR palette: name -> sRGB colour, roughness, metalness, clear coat, takes the per-car paint colour
PAL={'rubber':((26,26,27),.86,0,0,0),'plastic':((30,30,32),.62,0,0,0),'gloss':((10,10,12),.16,0,1,0),'chrome':((214,216,220),.12,1,0,0),'machined':((205,208,213),.27,1,.5,0),'dark':((38,39,42),.34,.7,.6,0),'steel':((168,171,175),.42,.9,0,0),'disc':((150,150,152),.30,1,0,0),
 'iron':((58,54,52),.66,.6,0,0),'lens':((226,232,238),.06,.035,1,0),'red':((168,10,10),.08,.035,1,0),'amber':((240,118,8),.08,.035,1,0),'mirror':((190,202,212),.03,1,0,0),'white':((232,232,230),.34,0,1,0),'paint':((240,240,240),.30,0,1,1),'blackpaint':((20,20,22),.24,0,1,0),
 'yellow':((250,184,10),.28,0,1,0),'canvas':((44,44,48),.92,0,0,0),'piping':((228,228,224),.6,0,0,0),'seat':((112,70,50),.56,.035,0,0),'seatdark':((84,50,36),.62,.035,0,0),'floor':((52,52,56),.85,0,0,0),'glass':((16,20,23),.04,0,1,0),'khaki':((158,142,110),.9,0,0,0),
 'skin':((134,94,70),.6,0,0,0),'hair':((18,15,13),.7,0,0,0),'denim':((42,50,78),.88,0,0,0),'shirt':((122,146,178),.86,0,0,0),'kurta':((178,60,92),.84,0,0,0),'cream':((204,198,186),.86,0,0,0),'helmet':((22,22,24),.14,0,1,0),'maroon':((104,22,24),.16,0,1,0),
 'green':((62,196,60),.30,0,1,0),'grey':((150,152,154),.45,0,0,0),'shoe':((34,28,26),.7,0,0,0),'brass':((190,160,96),.35,1,0,0)}
PN=list(PAL);CELL=16;PC=8
def pal_uv(k): i=PN.index(k);return np.array([(i%PC+.5)/PC,(i//PC+.5)/PC])
# seat, lens, red and amber carry metalness .035: too little to see, enough for the game's shader to tell leather and lamp lenses apart
def pal_img(): # base colour (alpha = paint mask, .4 fixed / 1 tinted) and packed PBR: R clear coat, G roughness, B metalness
    a=np.zeros((PC*CELL,PC*CELL,4),'u1');o=np.zeros((PC*CELL,PC*CELL,3),'u1')
    for i,(c,r,m,k,t) in enumerate(PAL.values()): s=slice(i//PC*CELL,(i//PC+1)*CELL),slice(i%PC*CELL,(i%PC+1)*CELL);a[s]=[*c,255 if t else 102];o[s]=np.round(np.array([k,r,m])*255)
    return a,o
# ---------- shading
def weld(P,tol=2e-5): return np.unique(np.round(P/tol).astype(np.int64),axis=0,return_inverse=True)[1].ravel()
def shade(P,T,ang=38,U=None):          # area-weighted normals; faces that meet at more than `ang` degrees stay crisp
    P=np.asarray(P,float);T=np.asarray(T);f=np.cross(P[T[:,1]]-P[T[:,0]],P[T[:,2]]-P[T[:,0]]);a=np.linalg.norm(f,axis=1);k=a>1e-12;T,f,a=T[k],f[k],a[k];u=f/a[:,None];w=weld(P);c=T.ravel();F=np.repeat(np.arange(len(T)),3);C=csr_matrix((np.ones(len(c)),(np.arange(len(c)),w[c])),(len(c),w.max()+1));M=(C@C.T).tocoo()
    ok=(u[F[M.row]]*u[F[M.col]]).sum(1)>np.cos(np.radians(ang));n=np.zeros((len(c),3));[np.add.at(n[:,j],M.row[ok],f[F[M.col[ok]],j]) for j in range(3)];n/=np.linalg.norm(n,axis=1)[:,None]+1e-12
    key=np.c_[w[c],np.round(n*60).astype(int)];key=key if U is None else np.c_[key,np.round(U[c]*8192).astype(int)];_,i,v=np.unique(key,axis=0,return_index=True,return_inverse=True);return P[c[i]],n[i],v.reshape(-1,3),(None if U is None else U[c[i]])
# ---------- Blender parts
def _mesh(o):
    dg=bpy.context.evaluated_depsgraph_get();e=o.evaluated_get(dg);m=e.to_mesh();m.calc_loop_triangles();P=np.empty(len(m.vertices)*3);m.vertices.foreach_get('co',P);T=np.empty(len(m.loop_triangles)*3,int);m.loop_triangles.foreach_get('vertices',T);e.to_mesh_clear();d=o.data;bpy.data.objects.remove(o);(bpy.data.meshes if isinstance(d,bpy.types.Mesh) else bpy.data.curves).remove(d);return P.reshape(-1,3),T.reshape(-1,3)
def _obj(d): o=bpy.data.objects.new('o',d);bpy.context.collection.objects.link(o);return o
def bevel(V,F,r,seg=3,ang=30):         # any closed mesh -> Bevel modifier on its hard edges
    m=bpy.data.meshes.new('m');m.from_pydata([tuple(map(float,v)) for v in V],[],[tuple(map(int,f)) for f in F]);m.update();o=_obj(m)
    if r>0: b=o.modifiers.new('b','BEVEL');b.width=r;b.segments=seg;b.limit_method='ANGLE';b.angle_limit=np.radians(ang);b.use_clamp_overlap=True
    return _mesh(o)
_BF=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
def rot(ax,a): c,s=np.cos(a),np.sin(a);i,j=[(1,2),(2,0),(0,1)][ax];M=np.eye(3);M[i,i]=M[j,j]=c;M[i,j]=-s;M[j,i]=s;return M
def box(c,h,r=.01,seg=3,R=None,warp=None): # half sizes h, bevel r; warp(p in -1..1 box space, metres) reshapes before bevelling
    V=np.array([[x,y,z] for x in(-1,1) for y in(-1,1) for z in(-1,1)],float)*h;V=V if warp is None else warp(V);P,T=bevel(V,_BF,min(r,.96*min(h)),seg);return P@(np.eye(3) if R is None else R).T+c,T
def prism(poly,depth,r=.004,seg=3):    # 2-D outline (list of points, or shapely shape with holes) -> bevelled plate in z 0..depth
    polys=[poly] if hasattr(poly,'exterior') else list(poly.geoms) if hasattr(poly,'geoms') else [None];PP=[];TT=[];n=0
    for g in polys:
        rings=[poly] if g is None else [g.exterior.coords[:-1]]+[i.coords[:-1] for i in g.interiors];cu=bpy.data.curves.new('c','CURVE');cu.dimensions='2D';cu.fill_mode='BOTH'
        for q in rings: s=cu.splines.new('POLY');s.points.add(len(q)-1);[setattr(s.points[i],'co',(x,y,0,1)) for i,(x,y) in enumerate(q)];s.use_cyclic_u=True
        cu.extrude=max(depth/2-r,1e-5);cu.bevel_depth=r;cu.bevel_resolution=seg-1;cu.offset=-r;P,T=_mesh(_obj(cu));PP.append(P+[0,0,depth/2]);TT.append(T+n);n+=len(P)
    return np.concatenate(PP),np.concatenate(TT)
def text(s,size,depth=.003,r=.0006,bold=0): # raised lettering in the x-y plane, centred
    cu=bpy.data.curves.new('t','FONT');cu.body=s;cu.size=size;cu.align_x='CENTER';cu.align_y='CENTER';cu.extrude=depth/2;cu.bevel_depth=r;cu.bevel_resolution=0;cu.resolution_u=2;cu.offset=bold;return _mesh(_obj(cu))
def lathe(pr,n=48,phase=0):            # profile (radius, axial) turned about the x axis
    pr=np.asarray(pr,float);a=np.arange(n)/n*2*np.pi+phase;P=np.array([[x,r*np.cos(q),r*np.sin(q)] for r,x in pr for q in a]);T=[t for i in range(len(pr)-1) for j in range(n) for t in((i*n+j,i*n+(j+1)%n,i*n+n+j),(i*n+(j+1)%n,i*n+n+(j+1)%n,i*n+n+j))];return P,np.array(T)
def catmull(p,m=6):                    # smooth curve through points
    p=np.asarray(p,float)
    if len(p)<3:return p
    q=np.r_[[2*p[0]-p[1]],p,[2*p[-1]-p[-2]]];o=[]
    for i in range(1,len(q)-2):
        for t in np.arange(m)/m: a,b,c,d=q[i-1:i+3];o.append(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    return np.array(o+[p[-1]])
def tube(path,r,n=12,flat=1,smooth=6,up=(0,0,1)):  # bent round (or flattened) bar with domed ends
    p=np.asarray(path,float);r=np.broadcast_to(r,len(p)).astype(float);k=len(p)
    if smooth and k>2: q=catmull(p,smooth);r=np.interp(np.linspace(0,k-1,len(q)),np.arange(k),r);p=q
    d=np.gradient(p,axis=0);d/=np.linalg.norm(d,axis=1)[:,None]+1e-12;cap=lambda i,s:[(p[i]+s*d[i]*r[i]*np.sin(b)*.8,r[i]*np.cos(b),d[i]) for b in(1.5,.95,.45)]
    R=cap(0,-1)+[(p[i],r[i],d[i]) for i in range(len(p))]+cap(len(p)-1,1)[::-1];u=np.array(up,float);u=u if abs(R[0][2]@u)<.95 else np.array([1.,0,0]);P=[]
    for c,q,t in R: e=np.cross(t,u);e/=np.linalg.norm(e)+1e-12;v=np.cross(e,t);u=v if flat==1 else u;P+=[c+q*(e*np.cos(a)+v*np.sin(a)*flat) for a in np.arange(n)/n*2*np.pi]
    T=[t for i in range(len(R)-1) for j in range(n) for t in((i*n+j,i*n+(j+1)%n,i*n+n+j),(i*n+(j+1)%n,i*n+n+(j+1)%n,i*n+n+j))];m=(len(R)-1)*n;T+=[(0,j+1,j) for j in range(1,n-1)]+[(m,m+j,m+j+1) for j in range(1,n-1)];return np.array(P),np.array(T)
def ball(c,r,n=24,pw=1): # sphere / rounded pod
    b=np.linspace(-np.pi/2,np.pi/2,n//2+1);f=lambda v:np.sign(v)*abs(v)**pw;P,T=lathe(np.c_[np.maximum(f(np.cos(b)),1e-4),f(np.sin(b))],n)
    if pw!=1: a=np.arange(n)/n*2*np.pi;k=np.tile(np.c_[f(np.cos(a)),f(np.sin(a))],(len(b),1));P[:,1:]=np.repeat(np.maximum(f(np.cos(b)),1e-4),n)[:,None]*k
    return P*r+c,T
def blob(S,res=.012,k=.03,tris=None):  # smooth union: ('cap',a,b,r0,r1) or ('ell',c,r[,R]) or ('box',c,h,r[,R]); 'cut' first subtracts
    from skimage.measure import marching_cubes
    lo=[];hi=[]
    for s in S:
        s=s[1:] if s[0]=='cut' else s;q=np.array([s[1],s[2]] if s[0]=='cap' else [s[1]],float);m=max(s[3:5]) if s[0]=='cap' else np.max(s[2])*1.3
        lo.append(q.min(0)-m);hi.append(q.max(0)+m)
    lo=np.min(lo,0)-3*res;n=np.ceil((np.max(hi,0)+3*res-lo)/res).astype(int);G=np.stack(np.meshgrid(*[lo[i]+np.arange(n[i])*res for i in range(3)],indexing='ij'),-1);D=None
    for s in S:
        neg=s[0]=='cut';s=s[1:] if neg else s
        if s[0]=='cap': a,b=np.array(s[1],float),np.array(s[2],float);t=np.clip(((G-a)@(b-a))/((b-a)@(b-a)+1e-9),0,1);d=np.linalg.norm(G-a-t[...,None]*(b-a),axis=-1)-(s[3]+(s[4]-s[3])*t)
        else:
            Q=G-np.array(s[1],float);R=s[-1] if np.ndim(s[-1])==2 else None;Q=Q if R is None else Q@R
            if s[0]=='ell': h=np.array(s[2],float);l=np.linalg.norm(Q/h,axis=-1);d=l*(l-1)/(np.linalg.norm(Q/h**2,axis=-1)+1e-9)
            else: q=abs(Q)-np.array(s[2],float)+s[3];d=np.linalg.norm(np.maximum(q,0),axis=-1)+np.minimum(q.max(-1),0)-s[3]
        if D is None: D=d
        elif neg: h=np.maximum(k*.5-abs(D+d),0)/(k*.5);D=np.maximum(D,-d)+h*h*k*.125
        else: h=np.maximum(k-abs(D-d),0)/k;D=np.minimum(D,d)-h*h*k*.25
    P,T,_,_=marching_cubes(D,0,spacing=(res,)*3);P=P+lo;g=np.gradient(D,res);N=np.stack([map_coordinates(q,((P-lo)/res).T,order=1) for q in g],1);N/=np.linalg.norm(N,axis=1)[:,None]+1e-9
    if tris: T=simp(P,N,T,tris,.02);P,N,T=compact(P,N,T)
    return P,N,T
def compact(P,N,T,U=None): i,v=np.unique(T,return_inverse=True);return (P[i],N[i],v.reshape(-1,3)) if U is None else (P[i],N[i],v.reshape(-1,3),U[i])
import ctypes as _c
from meshoptimizer import simplifier as _ms
_f=_ms.lib.meshopt_simplifyWithAttributes;_f.restype=_c.c_size_t;_f.argtypes=[_c.c_void_p,_c.c_void_p,_c.c_size_t,_c.c_void_p,_c.c_size_t,_c.c_size_t,_c.c_void_p,_c.c_size_t,_c.c_void_p,_c.c_size_t,_c.c_void_p,_c.c_size_t,_c.c_float,_c.c_uint,_c.c_void_p]
def simp(P,N,T,n,err=.01,w=.35,opt=0):   # quadric simplification that also protects the shading; called directly, the wrapper passes its float wrongly
    o=np.zeros(T.size,np.uint32);T=np.ascontiguousarray(T,np.uint32).ravel();P=np.ascontiguousarray(P,np.float32);N=np.ascontiguousarray(N,np.float32);W=np.full(3,w,np.float32);k=_f(o.ctypes.data,T.ctypes.data,T.size,P.ctypes.data,len(P),12,N.ctypes.data,12,W.ctypes.data,3,None,min(int(n)*3,T.size),err,opt,None);return o[:k].reshape(-1,3).astype(int)
# ---------- body refinement
def refine(P,N,U,T,H,size,px,arch=None,side=None,fine=.0065,coarse=.05,phong=.6,lip=None,deep=.045,base=False):
    """P,N,U,T: smooth body with UVs in 0..1. H: height field in metres on the atlas (size = w,h). px: metres per atlas pixel (approx).
    Splits edges until every step of H is resolved, moves the surface, then cuts arch(p)<0 out of the triangles whose vertex flag `side` is set and rolls a lip round the opening."""
    AW,AH=size;h=gaussian_filter(np.asarray(H,float),1.);gy,gx=np.gradient(h);act=maximum_filter(np.hypot(gx,gy)/px,5);act=act[::2,::2];sm=lambda a,u,s=1:map_coordinates(a,[u[:,1]*AH/s-.5,u[:,0]*AW/s-.5],order=1,mode='nearest')
    P,N,U,T=np.array(P,float),np.array(N,float),np.array(U,float),np.array(T);S=np.ones(len(P),bool) if side is None else np.array(side)
    for it in range(9):
        w=weld(P);e=np.r_[T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]];q=np.sort(e,1);E,ei=np.unique(q,axis=0,return_inverse=True);ei=ei.ravel();a,b=E.T;l=np.linalg.norm(P[a]-P[b],axis=1);g=np.max([sm(act,U[a]*(1-t)+U[b]*t,2) for t in(0,.17,.33,.5,.67,.83,1)],0)
        tgt=np.where(g>.16,fine,np.where(g>.05,fine*2.5,coarse))
        if arch is not None: f=np.minimum(abs(arch(P[a])),abs(arch(P[b])));tgt=np.where(S[a]&S[b]&(f<.05),np.minimum(tgt,.018),tgt)
        mk=l>tgt*1.5;W=np.sort(np.c_[w[a],w[b]],1);_,wi=np.unique(W,axis=0,return_inverse=True);wi=wi.ravel();m2=np.zeros(wi.max()+1,bool);np.logical_or.at(m2,wi,mk);mk=m2[wi]
        if not mk.any(): break
        i=np.where(mk)[0];mid=np.full(len(E),-1);mid[i]=len(P)+np.arange(len(i));a,b=a[i],b[i];m=(P[a]+P[b])/2;o=phong*.5*(((P[a]-m)*N[a]).sum(1)[:,None]*N[a]+((P[b]-m)*N[b]).sum(1)[:,None]*N[b]);n=N[a]+N[b];n/=np.linalg.norm(n,axis=1)[:,None]+1e-9
        P=np.r_[P,m+o];N=np.r_[N,n];U=np.r_[U,(U[a]+U[b])/2];S=np.r_[S,S[a]&S[b]];M=mid[ei].reshape(3,-1).T;c=(M>=0).sum(1);out=[T[c==0]]
        for r in range(3):
            t,k=np.roll(T,-r,1),np.roll(M,-r,1);s=(c==1)&(k[:,0]>=0);out+=[np.c_[t[s,0],k[s,0],t[s,2]],np.c_[k[s,0],t[s,1],t[s,2]]];s=(c==2)&(k[:,2]<0);out+=[np.c_[k[s,0],t[s,1],k[s,1]],np.c_[t[s,0],k[s,0],k[s,1]],np.c_[t[s,0],k[s,1],t[s,2]]]
        s=c==3;t,k=T[s],M[s];out+=[np.c_[t[:,0],k[:,0],k[:,2]],np.c_[t[:,1],k[:,1],k[:,0]],np.c_[t[:,2],k[:,2],k[:,1]],k];T=np.concatenate(out)
    d=sm(h,U);w=weld(P);n=np.bincount(w);d=(np.bincount(w,d)/n)[w];nn=np.stack([np.bincount(w,N[:,j]) for j in range(3)],1);nn/=np.linalg.norm(nn,axis=1)[:,None]+1e-9;P0=P+nn[w]*.0025;P=P+nn[w]*d[:,None];L=None
    if arch is not None:
        f=np.where(S,arch(P),1.);st=S[T].all(1);n=(f[T]>0).sum(1);keep=~st|(n==3);cut=np.where(st&(n>0)&(n<3))[0];new=[];ed={};pp=[];rim=[];b0=len(P)
        def X(a,b):
            k=(min(a,b),max(a,b))
            if k not in ed: t=f[a]/(f[a]-f[b]);ed[k]=b0+len(pp);pp.append((P[a]+(P[b]-P[a])*t,N[a]*(1-t)+N[b]*t,U[a]*(1-t)+U[b]*t))
            return ed[k]
        for i in cut:
            t=T[i];g=f[t]>0;r=int(np.argmax(g) if g.sum()==1 else np.argmin(g));a,b,c=np.roll(t,-r);x,y=X(a,b),X(a,c)
            if g.sum()==1: new.append((a,x,y));rim.append((x,y))
            else: new+=[(x,b,c),(x,c,y)];rim.append((y,x))
        T=np.r_[T[keep],np.array(new).reshape(-1,3)]
        if pp: q=[np.array(z) for z in zip(*pp)];P=np.r_[P,q[0]];P0=np.r_[P0,q[0]];N=np.r_[N,q[1]];U=np.r_[U,q[2]]
        if lip is not None:              # rolled edge: turns through 90 degrees, then runs inwards
            r=np.array(rim);v,ri=np.unique(r,return_inverse=True);ri=ri.reshape(-1,2);g=1e-3;G=np.stack([(arch(P[v]+g*np.eye(3)[j])-arch(P[v]-g*np.eye(3)[j]))/(2*g) for j in range(3)],1);G/=np.linalg.norm(G,axis=1)[:,None]+1e-9;inn=np.zeros((len(v),3));ax=lip[1];inn[:,ax]=-np.sign(P[v,ax]);rr=lip[2];Q=[];m=len(v)
            for s,k in((0,0),(rr*.3,rr*.62),(rr*.75,rr*.93),(rr*1.3,rr),(deep,rr*.6)): Q.append(P[v]+inn*s-G*(k if k else 0))
            Q=np.concatenate(Q);t=[x for i in range(4) for x in np.r_[np.c_[ri[:,0]+i*m,ri[:,1]+i*m,ri[:,0]+i*m+m],np.c_[ri[:,1]+i*m,ri[:,1]+i*m+m,ri[:,0]+i*m+m]]];L=(Q,np.array(t))
    k=np.unique(T);P,N,T,U=compact(P,N,T,U);return (P,N,U,T,L,P0[k]) if base else (P,N,U,T,L)
class Surf:                              # finds the body under a point of a drawing
    def __init__(s,P,T): from mathutils.bvhtree import BVHTree;s.b=BVHTree.FromPolygons([tuple(p) for p in P.tolist()],[tuple(t) for t in T.tolist()])
    def ray(s,o,d):
        h=s.b.ray_cast(tuple(map(float,o)),tuple(map(float,d)));
        if h[0] is None: return None
        n=np.array(h[1]);d=np.array(d,float);return np.array(h[0]),n*(-1 if n@d>0 else 1)
    def path(s,pts,d,lift=0):           # pts: start points; returns surface points raised by lift
        o=[s.ray(p,d) for p in pts];return np.array([q[0]+q[1]*lift for q in o if q is not None])
def frame(n,up=(0,0,1)): n=np.asarray(n,float)/np.linalg.norm(n);x=np.cross(up,n);x/=np.linalg.norm(x);return np.c_[x,np.cross(n,x),n]   # columns: across, up, outward
def densify(p,step): p=np.asarray(p,float);l=np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))];t=np.linspace(0,l[-1],max(2,int(l[-1]/step)+1));return np.c_[np.interp(t,l,p[:,0]),np.interp(t,l,p[:,1])]
# ---------- assembly
class Kit:                               # every part carries the detail levels it belongs to: lv=(first,last), 0 = nearest
    def __init__(s): s.p=[];s.w=[];s.uv=pal_uv;s.lv=(0,2)
    def raw(s,P,N,U,T,lv=None,body=0): P=np.asarray(P,float);s.p.append((P,np.asarray(N,float),np.broadcast_to(np.asarray(U,float),(len(P),2)),np.asarray(T),lv or s.lv,body));return s
    def add(s,g,mat,at=(0,0,0),R=None,ang=38,mir=None,lv=None,body=0):   # g = (P,T) or (P,N,T); mat = palette name; mir = axis to mirror a copy across
        P=np.asarray(g[0],float);R=np.eye(3) if R is None else R
        if len(g)==3: N,T=g[1],np.asarray(g[2])
        else:
            T=np.asarray(g[1]);c=P.mean(0);vol=np.einsum('ij,ij->i',P[T[:,0]]-c,np.cross(P[T[:,1]]-c,P[T[:,2]]-c)).sum();T=T if vol>0 else T[:,::-1];P,N,T,_=shade(P,T,ang)
        P=P@R.T+at;N=N@R.T;s.raw(P,N,s.uv(mat),T,lv,body)
        if mir is not None: k=np.ones(3);k[mir]=-1;s.raw(P*k,N*k,s.uv(mat),T[:,::-1],lv)
        return s
    def merge(s,o,at=(0,0,0),R=None):
        R=np.eye(3) if R is None else R
        s.w+=[(R@np.asarray(c,float)+at,r,w) for c,r,w in o.w]
        for P,N,U,T,l,b in o.p: s.raw(P@R.T+at,N@R.T,U,T if np.linalg.det(R)>0 else T[:,::-1],l,b)
        return s
    def out(s,level=0,body=None):
        P,N,U,T=[],[],[],[];n=0
        for p,m,u,t,l,b in s.p:
            if l[0]<=level<=l[1] and (body is None or b==body): P.append(p);N.append(m);U.append(u);T.append(t+n);n+=len(p)
        return (np.concatenate(P),np.concatenate(N),np.concatenate(U),np.concatenate(T)) if P else None
def fixwind(P,N,T): f=np.cross(P[T[:,1]]-P[T[:,0]],P[T[:,2]]-P[T[:,0]]);b=(f*N[T].sum(1)).sum(1)<0;T=T.copy();T[b]=T[b][:,::-1];return T
def lods(k,counts,errs=(.0004,.002,.007),conv=None,parts=(.55,.22,.2),perr=(.0003,.0016,.006)):   # one mesh per level: the body is simplified to `counts` triangles, tagged parts keep `parts` of theirs
    out=[]
    for i in range(3+any(p[4]==(3,3) for p in k.p)):
        if i==3: out.append(k.out(3));break     # hand-made silhouette for the far distance
        S=[]
        for bd in(1,0,2):
            m=k.out(i,bd)
            if m is None: continue
            P,N,U,T=m
            if conv: P,N=conv(P,N)
            T=fixwind(P,N,T)
            if i==2 and bd==0: v=np.unique(np.c_[np.round(P*2e4),np.round(U*1e4)].astype(np.int64),axis=0,return_inverse=True)[1].ravel();N=np.stack([np.bincount(v,N[:,q]) for q in range(3)],1)[v];N/=np.linalg.norm(N,axis=1)[:,None]+1e-9   # far away: soft normals, so edges can collapse
            _,j,w=np.unique(np.c_[np.round(P*2e4),np.round(N*40),np.round(U*1e4)].astype(np.int64),axis=0,return_index=True,return_inverse=True);w=w.ravel();P,N,U=P[j],N[j],U[j];T=w[T];T=T[(T[:,0]!=T[:,1])&(T[:,1]!=T[:,2])&(T[:,0]!=T[:,2])]
            if bd<2: T=simp(P,N,T,counts[i] if bd else len(T)*parts[i],errs[i] if bd else perr[i],(.45,.3,.12)[i],0 if i==0 else 8)
            p,n,q,u=compact(P,N,T,U);S.append((p,n,u,q))
        o=0;R=[[],[],[],[]]
        for m in S: [R[j].append(m[j]) for j in range(3)];R[3].append(m[3]+o);o+=len(m[0])
        out.append(tuple(np.concatenate(x) for x in R))
    return out
def detail(D,k,conv=None,extra=(),ground=True,far=.30,rays=20):   # adds per-vertex data for the shaders: R baked occlusion, G/B direction round the axle, longer towards the tread (tyres only), A place across the tread
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    g=np.arange(rays)+.5;ph=g*2.39996;z=np.sqrt(1-g/rays);r=np.sqrt(g/rays);dirs=np.c_[r*np.cos(ph),r*np.sin(ph),z];W=[(np.asarray(c,float)[None] if conv is None else conv(np.asarray(c,float)[None],np.zeros((1,3)))[0],R_,w) for c,R_,w in k.w];rub=np.asarray(k.uv('rubber'));out=[]
    for d in D:
        P,N,U,T=d[:4];V=[P]+[e[0] for e in extra];F=[T];n=len(P)
        for e in extra: F.append(e[3]+n);n+=len(e[0])
        b=BVHTree.FromPolygons(np.concatenate(V).tolist(),np.concatenate(F).tolist());key,i,inv=np.unique(np.c_[np.round(P*250),np.round(N*3)].astype(np.int64),axis=0,return_index=True,return_inverse=True);a=np.empty(len(i))
        for q,(p,m) in enumerate(zip(P[i],N[i])):
            m=m/(np.linalg.norm(m)+1e-9);x=np.cross(m,(0,1,0) if abs(m[1])<.9 else (1,0,0));x/=np.linalg.norm(x);y=np.cross(m,x);o=Vector(p+m*.0025);hit=0.
            for v in (dirs@np.array([x,y,m])).tolist():
                t=b.ray_cast(o,v,far)[3]
                if t is not None: hit+=1-(t/far)**.7
            a[q]=1-hit/rays
        a=a[inv.ravel()]
        if ground: a*=1-.55*np.clip(-N[:,1],0,1)*np.clip(1-P[:,1]/.6,0,1)
        o=np.full((len(P),4),128,'u1');o[:,0]=np.round(np.clip(a,.08,1)*255);rb=np.abs(U-rub).max(1)<2e-3
        for c,R_,w in W:
            q=P-c.ravel();rr=np.hypot(q[:,1],q[:,2]);j=rb&(np.abs(q[:,0])<w*.56)&(rr<R_*1.04)&(rr>R_*.5);e=np.clip((rr[j]/R_-.6)/.4,0,1)*.5+.5;o[j,1]=np.round(127.5+127*e*q[j,1]/rr[j]);o[j,2]=np.round(127.5+127*e*q[j,2]/rr[j]);o[j,3]=np.round(np.clip(.5+q[j,0]/w,0,1)*255)
        out.append((P,N,U,T,o))
    return out
def farwheel(k,R,w,rim,face='machined',hub='dark',lv=(2,2)): h=w/2;k.add(lathe([(rim,h*.8),(R*.95,h),(R,h*.7),(R,-h*.7),(R*.95,-h),(rim,-h)],18),'rubber',ang=50,lv=lv,body=2);k.add(lathe([(1e-3,h*.5),(rim*.55,h*.55),(rim*.6,h*.6)],12),hub,lv=lv,body=2);k.add(lathe([(rim*.6,h*.6),(rim,h*.8)],14),face,lv=lv,body=2)
# ---------- wheels: x = outward axle direction, centre at the origin
def tyre(k,R,w,rim,n=96,grooves=4,mat='rubber'):
    k.w.append(((0,0,0),R,w));h=w/2;b=[(rim,-h*.82),(rim+.006,-h*.97),(rim+(R-rim)*.35,-h),(R*.93,-h*.985),(R*.968,-h*.93),(R*.988,-h*.84)];g=min(.007,w*.045);c=np.linspace(-h*.55,h*.55,grooves);cr=lambda x:R-.010*(x/h)**2*(R/.3);t=[(cr(h*.76),-h*.76)]
    for x in c: t+=[(cr(x),x-g),(cr(x)-.006,x-g*.7),(cr(x)-.006,x+g*.7),(cr(x),x+g)]
    pr=b+t+[(cr(h*.76),h*.76)]+[(r,-x) for r,x in b[::-1]];P,T=lathe(pr,n);j=np.arange(len(P))%n;i=np.arange(len(P))//n;sh=(i==4)|(i==5)|(i==len(pr)-6)|(i==len(pr)-5);P[sh&(j%4==0)]*=[1,1-.0035/R,1-.0035/R];k.add((P,T),mat,ang=32)
    for s in(1,): k.add(lathe([(R*.86,h*.992),(R*.862,h*1.012),(R*.875,h*1.012),(R*.877,h*.985)],n//2),mat)   # raised sidewall ring
def rimset(k,rim,w,off,lipmat='machined',barrel='dark',n=72):
    h=w/2;k.add(lathe([(rim*1.02,h*.80),(rim*1.035,h*.89),(rim*1.022,h*.925),(rim*1.0,h*.91),(rim*.985,h*.84)],n),lipmat,ang=50);k.add(lathe([(rim*.985,h*.84),(rim*.95,h*.76),(rim*.935,h*.62)],n),barrel,ang=60);k.add(lathe([(rim*.935,h*.62),(rim*.90,h*.1),(rim*.90,-h*.5),(rim*.97,-h*.8),(rim*1.0,-h*.82)],n),barrel,ang=60);k.add(lathe([(1e-3,-h*.55),(rim*.90,-h*.52)],n//2),'plastic')
def brake(k,r,x,cal='grey'):
    k.add(lathe([(r*.45,x+.012),(r*.97,x+.012),(r,x+.009),(r,x-.009),(r*.97,x-.012)],48),'disc',ang=30);k.add(lathe([(1e-3,x+.03),(r*.4,x+.03),(r*.45,x+.024),(r*.46,x+.01)],32),'iron');a=np.linspace(-.5,.5,9)
    q=[(r*1.1*np.cos(t),r*1.1*np.sin(t)) for t in a]+[(r*.66*np.cos(t),r*.66*np.sin(t)) for t in a[::-1]];P,T=prism(q,.05,.007,4);k.add((np.c_[P[:,2]+x-.022,P[:,0]*-.6-P[:,1]*.8,P[:,0]*.8-P[:,1]*.6],T),cal)
def plate(k,poly,x0,depth,mat,r=.002,seg=3,rot5=(0,)):  # wheel-face outline (y right, z up) -> bevelled plate whose back sits at x0
    P,T=prism(poly,depth,r,seg)
    for a in rot5: c,s=np.cos(a),np.sin(a);k.add((np.c_[P[:,2]+x0,-(P[:,0]*c-P[:,1]*s),P[:,0]*s+P[:,1]*c],T),mat)
def nuts(k,n,rad,x,r=.009,mat='chrome',h=.014):
    P,T=bevel([(z,r*np.cos(a),r*np.sin(a)) for z in(0,h) for a in np.arange(6)*np.pi/3],[tuple(range(5,-1,-1)),tuple(range(6,12))]+[(i,(i+1)%6,6+(i+1)%6,6+i) for i in range(6)],r*.22,3)
    for a in np.arange(n)/n*2*np.pi+.31: k.add((P+[x,rad*np.cos(a),rad*np.sin(a)],T),mat)
# ---------- GLB
def img_bytes(a,fmt='WEBP',q=92): b=io.BytesIO();a.save(b,fmt,**(dict(quality=q,method=6,alpha_quality=100,exact=True) if fmt=='WEBP' else dict(optimize=True) if fmt=='PNG' else dict(quality=q,subsampling=0)));return b.getvalue()
class GLB:
    def __init__(s): s.b=bytearray();s.v=[];s.a=[];s.im=[];s.webp=False;s.tex=[];s.mat=[];s.mesh=[];s.nodes=[];s.skins=[];s.quant=False
    def view(s,b,tg=None):
        while len(s.b)%4:s.b.append(0)
        s.v.append(dict(buffer=0,byteOffset=len(s.b),byteLength=len(b),**({'target':tg} if tg else {})));s.b.extend(b);return len(s.v)-1
    def acc(s,a,ct,ty,tg=34962): s.a.append(dict(bufferView=s.view(a.tobytes(),tg),componentType=ct,count=a.size if ty=='SCALAR' else len(a),type=ty,**(dict(min=a.min(0).tolist(),max=a.max(0).tolist()) if ty=='VEC3' else {})));return len(s.a)-1
    def image(s,a,fmt='WEBP',q=92):
        s.im.append(dict(bufferView=s.view(img_bytes(a,fmt,q)),mimeType={'WEBP':'image/webp','PNG':'image/png','JPEG':'image/jpeg'}[fmt]));i=len(s.im)-1;s.webp|=fmt=='WEBP';s.tex.append(dict(sampler=0,**(dict(extensions=dict(EXT_texture_webp=dict(source=i))) if fmt=='WEBP' else dict(source=i))));return dict(index=len(s.tex)-1)
    def prim(s,m,mat,joint=None):
        P,N,U,T=m[:4];N=N/(np.linalg.norm(N,axis=1)[:,None]+1e-9);T=fixwind(P,N,T);i=np.ascontiguousarray(T,np.uint32).ravel();i=np.array(mo.optimize_vertex_cache(np.zeros_like(i),i,len(i),len(P)) if 0 else i);w=len(P)>65535
        if joint is None and U.min()>=0 and U.max()<=1:        # compact storage for the game: 24 bytes a vertex
            s.quant=True;n=np.zeros((len(P),4),'i1');n[:,:3]=np.round(N*127);at=dict(POSITION=s.acc(P.astype('<f4'),5126,'VEC3'))
            for k,a,c,t,st in(('NORMAL',n,5120,'VEC3',4),('TEXCOORD_0',np.round(U*65535).astype('<u2'),5123,'VEC2',4)): v=s.view(a.tobytes(),34962);s.v[v]['byteStride']=st;s.a.append(dict(bufferView=v,componentType=c,normalized=True,count=len(a),type=t));at[k]=len(s.a)-1
            if len(m)>4: v=s.view(m[4].tobytes(),34962);s.a.append(dict(bufferView=v,componentType=5121,normalized=True,count=len(P),type='VEC4'));at['_DET']=len(s.a)-1
            if len(m)>5:                # people: four joints and weights a vertex, no texture coordinates
                at.pop('TEXCOORD_0')
                for k,a,c in(('JOINTS_0',m[5],False),('WEIGHTS_0',m[6],True)): v=s.view(a.astype('u1').tobytes(),34962);s.a.append(dict(bufferView=v,componentType=5121,normalized=c,count=len(P),type='VEC4'));at[k]=len(s.a)-1
            return dict(material=mat,indices=s.acc(i.astype('<u4' if w else '<u2'),5125 if w else 5123,'SCALAR',34963),attributes=at)
        at=dict(POSITION=s.acc(P.astype('<f4'),5126,'VEC3'),NORMAL=s.acc(N.astype('<f4'),5126,'VEC3'),TEXCOORD_0=s.acc(U.astype('<f4'),5126,'VEC2'))
        if joint is not None: at.update(JOINTS_0=s.acc(np.tile(np.array([joint,0,0,0],'u1'),(len(P),1)),5121,'VEC4'),WEIGHTS_0=s.acc(np.tile(np.array([1,0,0,0],'<f4'),(len(P),1)),5126,'VEC4'))
        return dict(material=mat,indices=s.acc(i.astype('<u4' if w else '<u2'),5125 if w else 5123,'SCALAR',34963),attributes=at)
    def save(s,path,gen,scene=None):
        while len(s.b)%4:s.b.append(0)
        J=dict(asset=dict(version='2.0',generator=gen),scene=0,scenes=[dict(nodes=scene if scene is not None else list(range(len(s.nodes))))],nodes=s.nodes,meshes=s.mesh,materials=s.mat,textures=s.tex,images=s.im,samplers=[dict(magFilter=9729,minFilter=9987,wrapS=33071,wrapT=33071)],accessors=s.a,bufferViews=s.v,buffers=[dict(byteLength=len(s.b))])
        if s.skins:J['skins']=s.skins
        ex=(['EXT_texture_webp'] if s.webp else [])+(['KHR_materials_clearcoat'] if 'KHR_materials_clearcoat' in json.dumps(s.mat) else [])
        rq=(['EXT_texture_webp'] if s.webp else [])+(['KHR_mesh_quantization'] if s.quant else []);ex+=rq[-1:] if s.quant else []
        if ex:J['extensionsUsed']=ex
        if rq:J['extensionsRequired']=rq
        j=json.dumps(J,separators=(',',':')).encode();j+=b' '*(-len(j)%4);open(path,'wb').write(struct.pack('<III',0x46546C67,2,28+len(j)+len(s.b))+struct.pack('<II',len(j),0x4E4F534A)+j+struct.pack('<II',len(s.b),0x004E4942)+bytes(s.b));return (28+len(j)+len(s.b))>>10
def coat_mat(name,base,orm,nrm=None,double=True): # packed PBR texture: R clear coat, G roughness, B metalness
    m=dict(name=name,doubleSided=double,pbrMetallicRoughness=dict(baseColorTexture=base,metallicRoughnessTexture=orm,metallicFactor=1,roughnessFactor=1),extensions=dict(KHR_materials_clearcoat=dict(clearcoatFactor=1,clearcoatTexture=orm,clearcoatRoughnessFactor=.04)))
    if nrm:m['normalTexture']=nrm
    return m
