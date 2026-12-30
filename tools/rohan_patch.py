"""Rohan Mithila: tags the two mapped blocks, adds the roadside fence and a gate cabin (positions inferred from the owner's photos, not surveyed)."""
from shapely.geometry import Polygon as _P,Point as _Pt,LineString as _L
def patch(m):
    B=m['buildings'];bs=[b for b in B if b.get('n') in('Rohan Mithila','Rohan Mithila-2')]
    for b in bs: b.update(t='rohan',h=20.0,s=0)
    two=next(b for b in bs if b['n']=='Rohan Mithila-2');two['front']=-300
    m['rohanFence']=[[-268.9,-276.0],[-277.55,-353.0]];m['walls'].append(m['rohanFence'])
    c,s=(.112,.9937);x,y=-274.4,-262.5
    B.append(dict(p=[[round(x+c*u-s*v,2),round(y+s*u+c*v,2)] for u,v in((-1.9,-1.4),(1.9,-1.4),(1.9,1.4),(-1.9,1.4))],h=2.8,t='rohan_gate',s=0,e=0,gate=[x,y]))
    ps=[_P(b['p']) for b in bs]+[_P(B[-1]['p']).buffer(1.5)];front=_L([(-277.56,-275.11),(-285.39,-340.79)]);k=0;out=[]
    for t in m['trees']:
        q=_Pt(t[:2])
        if any(p.distance(q)<3.2 for p in ps): continue            # clear of the balconies
        if front.distance(q)<14:                                    # street trees: every third, small, as in the photos
            k+=1
            if k%3: continue
            t=[t[0],t[1],round(min(t[2],.6),2),*t[3:]]
        out.append(t)
    m['trees']=out
