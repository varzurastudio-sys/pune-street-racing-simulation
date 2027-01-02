"""Beveled detail for the vehicle builders: outlines traced on the reference sheet become a height field in metres, then a glTF normal map."""
import io
import numpy as np
from PIL import Image,ImageDraw
from scipy.ndimage import distance_transform_edt as edt,map_coordinates,gaussian_filter,grey_closing
K=2
class Relief:
    def __init__(s,im): s.im=im;s.h=np.zeros((im.shape[0]*K,im.shape[1]*K),np.float32);s.g=s.h.copy();s.d=s.h.copy()
    def _crop(s,p,m):
        p=np.asarray(p,float)*K;a=np.maximum(np.floor(p.min(0)-m*K).astype(int),0);b=np.minimum(np.ceil(p.max(0)+m*K).astype(int),[s.h.shape[1],s.h.shape[0]]);return p-a,a,b-a
    def panel(s,poly,depth,bevel=3):          # raised (+) or sunk (-) area with a rounded bevel, `bevel` source pixels wide
        p,a,n=s._crop(poly,2);k=4;I=Image.new('L',tuple(n*k),0);ImageDraw.Draw(I).polygon([tuple(q) for q in p*k],fill=1);t=np.clip(edt(np.asarray(I))/(bevel*K*k),0,1);t=np.asarray(Image.fromarray(np.sin(t*np.pi/2).astype(np.float32)).resize(tuple(n),Image.BOX));s.h[a[1]:a[1]+n[1],a[0]:a[0]+n[0]]+=depth*t
    def rect(s,x0,y0,x1,y1,depth,bevel=3,r=3):
        q=[(cx+sx*r*np.cos(a),cy+sy*r*np.sin(a)) for cx,cy,sx,sy,o in((x1-r,y0+r,1,-1,1),(x0+r,y0+r,-1,-1,0),(x0+r,y1-r,-1,1,1),(x1-r,y1-r,1,1,0)) for a in(np.linspace(0,np.pi/2,5) if o else np.linspace(np.pi/2,0,5))];s.panel(q,depth,bevel)
    def disc(s,x,y,r,depth,bevel=3): s.panel([(x+r*np.cos(a),y+r*np.sin(a)) for a in np.linspace(0,2*np.pi,48,endpoint=False)],depth,bevel)
    def crease(s,line,amp,w):                 # body line: sharp on the line, fading over w source pixels
        p,a,n=s._crop(line,w*4);y,x=np.mgrid[:n[1],:n[0]]+.5;d=np.full(x.shape,1e9)
        for u,v in zip(p[:-1],p[1:]): e=v-u;t=np.clip(((x-u[0])*e[0]+(y-u[1])*e[1])/max(e@e,1e-9),0,1);d=np.minimum(d,(x-u[0]-t*e[0])**2+(y-u[1]-t*e[1])**2)
        d=np.sqrt(d)/(w*K);s.h[a[1]:a[1]+n[1],a[0]:a[0]+n[0]]+=amp*np.exp(-np.sqrt(d*d+.02))
    def grooves(s,x0,y0,x1,y1,depth,lo=.3):   # shut lines and vents: thin dark lines on bright panels of the sheet
        l=s.im[y0:y1,x0:x1].mean(-1);c=grey_closing(l,(7,7));g=np.clip((c-l)/.18-.25,0,1)*(c>lo);g=np.kron(gaussian_filter(g,.5),np.ones((K,K)));s.h[y0*K:y1*K,x0*K:x1*K]-=depth*g
    def gap(s,line,depth=.007,w=1.1):         # shut line between two panels: a groove `w` source pixels wide; also kept in s.g so the builder can darken it
        k=4;p=np.asarray(line,float);a=np.maximum(np.floor(p.min(0)-4),0);n=(np.ceil(p.max(0)+4)-a).astype(int);I=Image.new('L',tuple(n*K*k),0);q=[tuple(v) for v in (p-a)*K*k];d=ImageDraw.Draw(I);r=w*K*k/2;d.line(q,fill=255,width=max(int(2*r),1),joint='curve');I=np.asarray(I.resize(tuple(n*K),Image.BOX))/255.;x,y=(a*K).astype(int);c=slice(y,y+n[1]*K),slice(x,x+n[0]*K);I=I[:s.h[c].shape[0],:s.h[c].shape[1]];s.h[c]-=depth*I;s.g[c]=np.maximum(s.g[c],I)
    def _fill(s,poly,f):                      # f(x, y in source pixels) -> height, kept to the outline; goes to s.d, which reaches the normal map but never the mesh
        p,a,n=s._crop(poly,2);k=4;I=Image.new('L',tuple(n*k),0);ImageDraw.Draw(I).polygon([tuple(q) for q in p*k],fill=255);m=gaussian_filter(np.asarray(I.resize(tuple(n),Image.BOX))/255.,1);y,x=np.mgrid[a[1]:a[1]+n[1],a[0]:a[0]+n[0]]/K;s.d[a[1]:a[1]+n[1],a[0]:a[0]+n[0]]+=m*f(x,y)
    def mesh(s,poly,cell=5,depth=.004):       # honeycomb grille, `cell` source pixels across
        def f(x,y): r=np.sqrt(3);u,v=x/cell,y/cell/r*1.0;h=lambda u,v:np.hypot(u-np.round(u),(v-np.round(v))*r);d=np.minimum(h(u,v),h(u-.5,v-.5));return depth*np.clip((d-.30)/.18,0,1)
        s._fill(poly,f)
    def flutes(s,poly,pitch=3.5,depth=.0016): # moulded ribs of a lamp lens, broken by a few cross steps
        s._fill(poly,lambda x,y:depth*(np.abs(np.sin(np.pi*x/pitch))**.8+.35*np.abs(np.sin(np.pi*y/(pitch*3.1)))))
    def fine(s,px,py): return map_coordinates(s.d,[np.asarray(py)*K,np.asarray(px)*K],order=1,mode='nearest')
    def gaps(s,px,py): return map_coordinates(s.g,[np.asarray(py)*K,np.asarray(px)*K],order=1,mode='nearest')
    def __call__(s,px,py): return map_coordinates(s.h,[np.asarray(py)*K,np.asarray(px)*K],order=3,prefilter=False,mode='nearest')      # smoothing spline: straight interpolation leaves facets that gloss paint shows
def normal_map(h,mx,my,k=1.):                 # h in metres on the atlas; mx, my = metres per atlas pixel (arrays or numbers)
    h=gaussian_filter(h,.8);dy,dx=np.gradient(h);n=np.dstack([-dx/mx*k,dy/my*k,np.ones_like(h)]);n/=np.linalg.norm(n,axis=-1,keepdims=True);return Image.fromarray(np.round((n*.5+.5)*255).astype('uint8'))
def webp(img): b=io.BytesIO();img.save(b,'WEBP',quality=92,method=6);return b.getvalue()
mirror=lambda p,c:[(2*c-x,y) for x,y in p]
def resample(q,n,bend):                       # n points along a curve, closer together where it turns
    q=np.asarray(q,float);d=np.diff(q,axis=0);l=np.hypot(*d.T);a=np.unwrap(np.arctan2(d[:,1],d[:,0]));w=l+bend*np.r_[abs(np.diff(a)),0];t=np.r_[0,np.cumsum(w)];s=np.linspace(0,t[-1],n);return np.c_[np.interp(s,t,q[:,0]),np.interp(s,t,q[:,1])]
def tube(path,r,n=10):                        # rounded arm: (points, normals, triangles); r = radius per point
    p=np.asarray(path,float);r=np.broadcast_to(r,len(p));d=np.gradient(p,axis=0);d/=np.linalg.norm(d,axis=1)[:,None];P=[];N=[];T=[]
    up=np.array([0,0,1.]) if abs(d[0,2])<.9 else np.array([1.,0,0])
    for i in range(len(p)):
        e=np.cross(d[i],up);e/=np.linalg.norm(e);up=np.cross(e,d[i])
        for a in np.linspace(0,2*np.pi,n,endpoint=False): v=e*np.cos(a)+up*np.sin(a);P.append(p[i]+v*r[i]);N.append(v)
    for i in range(len(p)-1):
        for j in range(n): k=(j+1)%n;T+=[(i*n+j,i*n+k,i*n+n+j),(i*n+k,i*n+n+k,i*n+n+j)]
    for c,o in((0,0),(len(p)-1,(len(p)-1)*n)): T+=[(o,o+j,o+j+1) for j in range(1,n-1)]
    return np.array(P),np.array(N),T
def rbox(c,h,r,yaw=0,m=3):                    # box with rounded edges of radius r
    c,h=np.array(c,float),np.array(h,float);r=min(r,h.min()*.98);P=[];N=[];T=[];cs,sn=np.cos(yaw),np.sin(yaw);R=np.array([[cs,-sn,0],[sn,cs,0],[0,0,1]])
    a=np.linspace(-np.pi/4,np.pi/4,m+1);g=np.r_[np.tan(a[:m//2+1]),np.tan(a[-(m//2+1):])] if m%2 else np.tan(a);sd=np.r_[-np.ones(m//2+1),np.ones(len(g)-m//2-1)]
    for ax in range(3):
        for s in(-1,1):
            o=[i for i in range(3) if i!=ax];b=len(P);w=len(g)
            for i in range(w):
                for j in range(w): v=np.zeros(3);v[ax]=s;v[o[0]]=g[i];v[o[1]]=g[j];k=np.zeros(3);k[ax]=s;k[o[0]]=sd[i];k[o[1]]=sd[j];v/=np.linalg.norm(v);P.append(c+R@(k*(h-r)+v*r));N.append(R@v)
            T+=[t for i in range(w-1) for j in range(w-1) for t in((b+i*w+j,b+i*w+j+1,b+i*w+w+j),(b+i*w+j+1,b+i*w+w+j+1,b+i*w+w+j))]
    return np.array(P),np.array(N),T
def ribbon(rings,closed=False):               # rows of points -> (points, smooth normals, triangles)
    R=np.asarray(rings,float);a,b=R.shape[:2];P=R.reshape(-1,3);T=np.array([t for i in range(a-1) for j in range(b if closed else b-1) for t in((i*b+j,i*b+(j+1)%b,i*b+b+j),(i*b+(j+1)%b,i*b+b+(j+1)%b,i*b+b+j))]);f=np.cross(P[T[:,1]]-P[T[:,0]],P[T[:,2]]-P[T[:,0]]);N=np.zeros_like(P);[np.add.at(N,T[:,k],f) for k in range(3)];return P,N/(np.linalg.norm(N,axis=1)[:,None]+1e-9),T

def soft_mask(size,polys=(),rects=()):        # anti-aliased outline mask, 0..1, in source pixels
    k=4;I=Image.new('L',(size[0]*k,size[1]*k),0);d=ImageDraw.Draw(I)
    for p in polys: d.polygon([(x*k+k/2,y*k+k/2) for x,y in p],fill=255)
    for a,b,c,e in rects: d.rectangle((a*k,b*k,(c+1)*k-1,(e+1)*k-1),fill=255)
    return np.asarray(I.resize(size,Image.BOX))/255.

def level(v,m,keep=.25,sigma=26,to=None):     # takes the broad light and shade of the pictures out of body paint (the game lights it), so views meet without a step; seams and edges stay
    m=np.clip(m,0,1);to=np.median(v[m>.9]) if to is None else to;o=v.copy()
    for a in((slice(0,800),slice(None)),(slice(800,1680),slice(0,1024)),(slice(800,1680),slice(1024,2048)),(slice(1680,2560),slice(None))):
        w=gaussian_filter(m[a],sigma)+1e-4;lo=(gaussian_filter(v[a]*m[a],sigma)+1e-4*to)/w;o[a]+=m[a]*(1-keep)*(to-lo)
    return o
