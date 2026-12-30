"""Rohan Mithila: tags the mapped blocks, adds roadside fences and gate cabins (positions inferred from the owner's photos, not surveyed)."""
from shapely.geometry import Polygon as _P,Point as _Pt,LineString as _L
def _cabin(m,x,y,c,s,face):
    p=[[round(x+c*u-s*v,2),round(y+s*u+c*v,2)] for u,v in((-1.9,-1.4),(1.9,-1.4),(1.9,1.4),(-1.9,1.4))]
    m['buildings'].append(dict(p=p,h=2.8,t='rohan_gate',s=0,e=0,gate=[x,y,c,s,face]));return _P(p).buffer(1.5)
def _trees(m,ps,front):
    k=0;out=[]
    for t in m['trees']:
        q=_Pt(t[:2])
        if any(p.distance(q)<3.2 for p in ps): continue            # clear of the balconies
        if front.distance(q)<14:                                    # street trees: every third, small, as in the photos
            k+=1
            if k%3: continue
            t=[t[0],t[1],round(min(t[2],.6),2),*t[3:]]
        out.append(t)
    m['trees']=out
def airport_road(m):
    bs=[b for b in m['buildings'] if b.get('n') in('Rohan Mithila','Rohan Mithila-2')]
    for b in bs: b.update(t='rohan',h=20.0,s=0)
    next(b for b in bs if b['n']=='Rohan Mithila-2')['front']=[-277.56,-275.11]      # corner that gets the tall overhanging part
    f=[[-268.9,-276.0],[-277.55,-353.0]];m['rohanFences']=[f];m['walls'].append(f)
    _trees(m,[_P(b['p']) for b in bs]+[_cabin(m,-274.4,-262.5,.112,.9937,1)],_L([(-277.56,-275.11),(-285.39,-340.79)]))
def symbiosis_road(m):   # mapped as "Upper Parijat"; the owner identified it as Rohan Mithila
    b=next(b for b in m['buildings'] if b.get('n')=='Upper Parijat');b.update(t='rohan',h=20.0,s=0,front=[107.93,-15.0])
    f=next(w for w in m['walls'] if abs(w[0][0]-105.54)<.1 and abs(w[0][1]+24.38)<.1);m['rohanFences'].append(f)
    _trees(m,[_P(b['p']),_cabin(m,109.6,-20.2,.168,.986,-1)],_L([(107.93,-15.0),(167.7,-25.05)]))
    m['trees']=[[t[0],t[1],min(t[2],.5),*t[3:]] if 60<t[0]<112 and -30<t[1]<-14 else t for t in m['trees']]   # keep the corner visible from the road
def patch(m): airport_road(m);symbiosis_road(m)
