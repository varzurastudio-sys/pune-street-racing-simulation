"""Turns Overture/OpenStreetMap extracts into the shared game map (metres, origin = 10 Biz Park, x east, y north).
usage: python bake_map.py <dir with *.parquet> <out.json>     needs: pyarrow shapely"""
import sys, json, math, random, collections
import pyarrow.parquet as pq
from shapely import wkb, STRtree, affinity
from shapely.geometry import LineString, Polygon, Point, box, MultiPolygon
from shapely.ops import unary_union, transform, substring
src,out=sys.argv[1:3]; R=random.Random(1010)
LA,LO=18.5752,73.9098
KX=111320*math.cos(math.radians(LA)); KY=110650
BB=(-480,-1660,1010,215)
proj=lambda g:transform(lambda x,y,z=None:((x-LO)*KX,(y-LA)*KY),g)
rd=lambda n:pq.read_table(f'{src}/{n}.parquet').to_pylist()
nm=lambda o:(o['names'] or {}).get('primary') or ''
area=box(*BB)
air=[proj(wkb.loads(l['geometry'])) for l in rd('land_use')+rd('infrastructure') if l['subtype'] in('airport','military') or l['class'] in('military','airport')]
air=unary_union([a.buffer(0) for a in air if a.area>0]) if air else Polygon()
print('airport/military area removed inside box: %.0f m2'%air.intersection(area).area)
# ---------- buildings
blds=[]
for b in rd('building'):
    g=proj(wkb.loads(b['geometry']))
    for p in (g.geoms if g.geom_type=='MultiPolygon' else [g]):
        if p.area<14 or not area.contains(p.centroid) or air.contains(p.centroid): continue
        p=Polygon(p.exterior).simplify(.35)
        if p.is_valid and p.geom_type=='Polygon': blds.append(dict(g=p,h=b['height'],f=b['num_floors'],name=nm(b),cls=b['class'] or b['subtype'] or '',ds=b['sources'][0]['dataset']))
btree=STRtree([b['g'] for b in blds])
# ---------- road graph
HW=dict(trunk=5.4,primary=4.6,secondary=4.6,tertiary=5,residential=3.3,living_street=3,service=2.4)
raw=[]
for s in rd('segment'):
    if s['subtype']!='road' or s['class'] not in HW or s['subclass'] in('parking_aisle',): continue
    g=proj(wkb.loads(s['geometry']))
    if not g.intersects(area) or (not air.is_empty and air.contains(g)): continue
    ow=0
    for a in s['access_restrictions'] or []:
        w=a.get('when') or {}
        if a['access_type']=='denied' and w.get('heading') and not w.get('mode'): ow={'backward':1,'forward':-1}[w['heading']]
    fl=[v for f in s['road_flags'] or [] for v in f['values']]
    cs=sorted({(round(c['at'],6),c['connector_id']) for c in s['connectors']})
    raw.append((s,g,ow,cs,fl))
nodes={};npos=[]
def node(k,p):
    if k not in nodes: nodes[k]=len(npos);npos.append(p)
    return nodes[k]
use=collections.Counter(c for r in raw for _,c in r[3])
edges=[]
for s,g,ow,cs,fl in raw:
    cs=[c for i,c in enumerate(cs) if use[c[1]]>1 or i in(0,len(cs)-1)]
    for (a,ca),(b,cb) in zip(cs,cs[1:]):
        l=substring(g,a,b,normalized=True)
        if l.length<.5: 
            nodes[cb]=node(ca,l.coords[0][:2]);continue
        cut=l.intersection(area)
        if cut.is_empty: continue
        for k,q in enumerate(cut.geoms if hasattr(cut,'geoms') else [cut]):
            if q.geom_type!='LineString' or q.length<.5: continue
            st=lambda p,o,c:c if math.dist(p,o)<.05 else f'cut{c}{k}'
            q=LineString([p[:2] for p in q.coords]).simplify(.15)
            n0=node(st(q.coords[0],l.coords[0],ca),q.coords[0]);n1=node(st(q.coords[-1],l.coords[-1],cb),q.coords[-1])
            if ow==-1: q=LineString(q.coords[::-1]);n0,n1=n1,n0
            hw=HW[s['class']]-(1.2 if ow and s['class']=='tertiary' else 0)
            edges.append(dict(a=n0,b=n1,l=q,hw=hw,c=s['class'],o=1 if ow else 0,n=nm(s),fl=fl))
# keep the component that holds the start road
adj=collections.defaultdict(list)
for i,e in enumerate(edges): adj[e['a']].append(i);adj[e['b']].append(i)
start=min(range(len(edges)),key=lambda i:edges[i]['l'].distance(Point(0,-16))+(0 if edges[i]['c']=='tertiary' else 99))
seen={edges[start]['a']};st=list(seen);keep=set()
while st:
    n=st.pop()
    for i in adj[n]:
        keep.add(i)
        for m in(edges[i]['a'],edges[i]['b']):
            if m not in seen: seen.add(m);st.append(m)
edges=[e for i,e in enumerate(edges) if i in keep]
# fit widths to facing carriageway + buildings, then drop buildings still on the road
et=STRtree([e['l'] for e in edges])
MAJ=('trunk','primary','secondary','tertiary')
for e in edges:
    mid=e['l'].interpolate(.5,normalized=True);d=[]
    for f in (.25,.5,.75):
        p=e['l'].interpolate(f,normalized=True)
        for j in btree.query(p.buffer(10)): d.append(blds[j]['g'].distance(p))
    if e['c'] not in('trunk','secondary') and d: e['hw']=max(2.0,min(e['hw'],sorted(d)[len(d)//4]-.8))
    if e['o']:
        for j in et.query(mid.buffer(14)):
            f=edges[j]
            if f is not e and f['o'] and f['n']==e['n'] and e['a'] not in(f['a'],f['b']) and e['b'] not in(f['a'],f['b']):
                g=f['l'].distance(mid)
                if g>4: e['hw']=min(e['hw'],max(2.6,g/2-.45))
# smooth widths along same-named roads so kerbs do not step
for _ in range(3):
    byn=collections.defaultdict(list)
    for e in edges:
        for n in(e['a'],e['b']): byn[(n,e['n'],e['c'],e['o'])].append(e)
    for v in byn.values():
        if len(v)==2: m=min(v[0]['hw'],v[1]['hw'])+.25;v[0]['hw']=min(v[0]['hw'],m);v[1]['hw']=min(v[1]['hw'],m)
for e in edges: e['hw']=round(e['hw'],2)
FP={'trunk':2.2,'primary':2,'secondary':2.4,'tertiary':2,'residential':0,'living_street':0,'service':0}
road=unary_union([e['l'].buffer(e['hw'],quad_segs=6) for e in edges])
foot=unary_union([e['l'].buffer(e['hw']+FP[e['c']],quad_segs=6) for e in edges if FP[e['c']]]).difference(road)
foot=unary_union([p for p in (foot.geoms if hasattr(foot,'geoms') else [foot]) if p.area>3])
core=road.buffer(.3)
# ---------- 10 Biz Park: no footprint in open data -> inferred inside its mapped driveway loop
e0=edges_start=min((e for e in edges if e['c']=='tertiary'),key=lambda e:e['l'].distance(Point(5,-16)))
ang=math.degrees(math.atan2(e0['l'].coords[-1][1]-e0['l'].coords[0][1],e0['l'].coords[-1][0]-e0['l'].coords[0][0]))
if abs(ang)>90: ang-=math.copysign(180,ang)
biz=affinity.rotate(box(-7,-1,25,41),ang,origin=(9,20))
near=[b for b in blds if b['g'].intersects(biz)]; print('10 Biz angle %.1f, footprints replaced: %d'%(ang,len(near)))
drop=0;keepb=[]
for b in blds:
    if b in near: continue
    if b['g'].intersects(core):
        g=b['g'].difference(core)
        g=max(g.geoms,key=lambda q:q.area) if hasattr(g,'geoms') else g
        if g.is_empty or g.area<.75*b['g'].area: drop+=1;continue
        b['g']=Polygon(g.exterior).simplify(.2)
    keepb.append(b)
blds=keepb;print('buildings',len(blds),'dropped on road',drop)
majl=unary_union([e['l'] for e in edges if e['c'] in MAJ])
B=[]
for b in blds:
    g=b['g'].buffer(0)
    if g.geom_type!='Polygon' or g.area<12: continue
    A=g.area;dm=g.distance(majl)
    mr=g.minimum_rotated_rectangle;xs=list(mr.exterior.coords);side=sorted([math.dist(xs[0],xs[1]),math.dist(xs[1],xs[2])])
    slab=side[0]<9 and A<160
    est=0
    if b['h']: h=b['h']
    elif b['f']: h=b['f']*3.2+.8
    else:
        est=1
        fl=1 if A<45 or slab and A<80 else R.choice([1,2,2,3]) if A<130 else R.choice([2,3,3,4]) if A<260 else R.choice([4,5,6,7]) if A<900 else R.choice([5,6,7,8]) if A<2600 else R.choice([4,5,5,6])
        h=fl*3.2+.8
    t='shed' if h<4.3 and A<80 else 'glass' if A>700 and dm<60 and R.random()<.5 else 'office' if A>1500 else 'flat' if h>12 else 'house'
    B.append(dict(p=[[round(x,2),round(y,2)] for x,y in g.exterior.coords[:-1]],h=round(h,1),t=t,s=1 if dm<17 and h>4 else 0,e=est,**({'n':b['name']} if b['name'] else {})))
pts=[Polygon(b['p']) for b in B]+[biz]; bt=STRtree(pts)
hit=lambda g,t=bt:len(t.query(g,predicate='intersects'))>0
# ---------- props along the kerbs
deg=collections.Counter()
for e in edges: deg[e['a']]+=1;deg[e['b']]+=1
from shapely import prepare; prepare(road);prepare(core);prepare(air)
P=dict(trees=[],lamps=[],poles=[],parked=[],walls=[],zebra=[],signals=[],humps=[],potholes=[],manholes=[],patches=[],boards=[],stalls=[],busstops=[])
def off(l,s,d):
    p=l.interpolate(s);q=l.interpolate(min(s+.5,l.length));r=l.interpolate(max(s-.5,0));a=math.atan2(q.y-r.y,q.x-r.x)
    return p.x-math.sin(a)*d,p.y+math.cos(a)*d,a   # +d = left
fz=biz.buffer(9)
sp=(-3.0,-9.5)
for e in edges:
    l,hw,L,c=e['l'],e['hw'],e['l'].length,e['c'];w=FP[c]
    if c in MAJ:
        for sd in(1,-1):
            s=R.uniform(4,9)
            while s<L-5:
                x,y,a=off(l,s,sd*(hw+w*.72));q=Point(x,y)
                if not core.contains(q) and not hit(q.buffer(1)) and not fz.contains(q) and R.random()<.8: P['trees'].append([x,y,R.uniform(.75,1.35)])
                s+=R.uniform(8,15)
        s=10
        while s<L-6:
            x,y,a=off(l,s,(hw+.45));q=Point(x,y)
            if not core.contains(q) and not hit(q): P['lamps'].append([x,y,a-math.pi/2])
            s+=30
    elif c=='residential':
        s=R.uniform(3,14)
        while s<L-3:
            x,y,a=off(l,s,hw+.5);q=Point(x,y)
            if not core.contains(q) and not hit(q): P['poles'].append([x,y,a])
            s+=32
        for sd in(1,-1):
            s=R.uniform(4,16)
            while s<L-5:
                x,y,a=off(l,s,sd*(hw+1.1));q=Point(x,y)
                if not core.contains(q) and not hit(q.buffer(.8)): P['trees'].append([x,y,R.uniform(.5,1)])
                s+=R.uniform(10,26)
    if c in('tertiary','residential') and not e['o'] and hw>2.9:   # parked vehicles hug the kerb
        for sd in(1,-1):
            s=11
            while s<L-11:
                k=R.choices('csaA',[4,9,1.5,0])[0];ln={'c':5.4,'s':1.0,'a':3.6}[k];wd={'c':.95,'s':.55,'a':.75}[k]
                if R.random()<(.42 if c=='tertiary' else .3):
                    n=1 if k!='s' else R.randint(3,7)
                    for i in range(n):
                        if s>L-11: break
                        # cars sit half on the shoulder, two-wheelers nose-in on the footpath edge
                        o=hw-wd*(1 if c=='tertiary' else .3)+(0 if k!='s' else 1.1)
                        x,y,a=off(l,s,sd*o);q=Point(x,y)
                        if not hit(q.buffer(1.1)) and math.dist((x,y),(0,-12))>26 and not(k=='s' and len(et.query(q.buffer(.5),predicate='intersects'))): P['parked'].append([x,y,a+(0 if k!='s' else math.pi/2*sd)+(math.pi if sd<0 and k!='s' else 0),k])
                        s+=ln
                s+=R.uniform(3,14)
    # imperfections (fictional placement, density only)
    s=R.uniform(5,30)
    while s<L-4:
        d=R.uniform(-hw+1,hw-1);x,y,a=off(l,s,d)
        r=R.random()
        if r<.2 and c!='trunk': P['potholes'].append([x,y,R.uniform(.35,.75)])
        elif r<.75: P['patches'].append([x,y,a,R.uniform(1.2,4.5),R.uniform(.8,2)])
        else: P['manholes'].append([x,y])
        s+=R.uniform(10,32)
# ---------- junction dressing
inc=collections.defaultdict(list)
for i,e in enumerate(edges): inc[e['a']].append((i,0));inc[e['b']].append((i,1))
for n,v in inc.items():
    mj=[(i,k) for i,k in v if edges[i]['c'] in MAJ]
    if len(mj)<3 or len({edges[i]['n'] for i,_ in mj})<2: continue
    for i,k in mj:
        e=edges[i];r=max(edges[j]['hw'] for j,_ in v if j!=i)+3.2
        if e['l'].length<r+6: continue
        x,y,a=off(e['l'],r if k==0 else e['l'].length-r,0);P['zebra'].append([x,y,a,e['hw']])
def near_node(x,y): return min((n for n in inc if len(inc[n])>2 and any(edges[i]['c'] in MAJ for i,_ in inc[n])),key=lambda n:math.dist(npos[n],(x,y)))
sig={}
for i in rd('infrastructure'):
    if i['class']=='traffic_signals':
        c=proj(wkb.loads(i['geometry'])).centroid
        if area.contains(c): sig[near_node(c.x,c.y)]='osm'
    if i['class']=='bus_stop':
        c=proj(wkb.loads(i['geometry'])).centroid
        if area.contains(c): 
            j=min(range(len(edges)),key=lambda j:edges[j]['l'].distance(c)+(0 if edges[j]['c'] in MAJ else 50));l=edges[j]['l'];s=l.project(c);x,y,a=off(l,s,edges[j]['hw']+1.3);P['busstops'].append([x,y,a])
# no bus stops inside the box in open data: these four and the stalls are fictional placements
for x,y in[(95,-24),(228,-300),(-60,-752),(-300,-430)]:
    j=min((j for j,e in enumerate(edges) if e['c'] in('tertiary','secondary')),key=lambda j:edges[j]['l'].distance(Point(x,y)));l=edges[j]['l'];X,Y,a=off(l,l.project(Point(x,y)),edges[j]['hw']+1.3);P['busstops'].append([X,Y,a])
sky=next((Polygon(b['p']).centroid for b in B if 'Sky Max' in b.get('n','')),None)
if sky: sig[near_node(sky.x+40,sky.y-34)]='photo ref05'
P['signals']=[[n,s] for n,s in sig.items()]
# ---------- circuit: shortest drivable path through waypoints
import heapq
def route(n0,n1,ban=()):
    D={n0:0};pr={};h=[(0,n0)]
    while h:
        d,n=heapq.heappop(h)
        if n==n1: break
        if d>D[n]: continue
        for i,k in inc[n]:
            e=edges[i]
            if k==1 and e['o'] or e['c'] not in MAJ: continue
            m=e['b'] if k==0 else e['a'];c=d+e['l'].length
            if c<D.get(m,1e9): D[m]=c;pr[m]=(n,i,k);heapq.heappush(h,(c,m))
    p=[];n=n1
    while n!=n0: a,i,k=pr[n];p.append((i,k));n=a
    return p[::-1]
def nn(x,y,name=None,pick=None): 
    c=[n for n in inc if (not name or any(edges[i]['n']==name for i,_ in inc[n])) and any(edges[i]['c'] in MAJ for i,_ in inc[n])]
    return min(c,key=lambda n:math.dist(npos[n],(x,y)))
wp=[nn(272,-60),nn(120,-770),nn(-338,-752),nn(-232,20)]
path=[]
for a,b in zip(wp,wp[1:]+wp[:1]): path+=route(a,b)
circ=[]
for i,k in path:
    c=list(edges[i]['l'].coords);c=c[::-1] if k else c
    circ+=c[1:] if circ else c
cl=LineString(circ);k0=cl.project(Point(-20,-12))
cc=[cl.interpolate((k0+s)%cl.length) for s in [cl.length*i/int(cl.length/4) for i in range(int(cl.length/4))]]
print('circuit %.0f m, edges %d, roads %s'%(cl.length,len(path),[n for n in dict.fromkeys(edges[i]['n'] for i,_ in path)]))
cs={i for i,_ in path};corr=unary_union([edges[i]['l'].buffer(edges[i]['hw']+.5) for i in cs])
bar=[]
oth=unary_union([e['l'].buffer(e['hw']+1.2) for i,e in enumerate(edges) if i not in cs])
bl=corr.boundary.intersection(oth)
for g in (bl.geoms if hasattr(bl,'geoms') else [bl]):
    if g.geom_type=='LineString' and g.length>1: bar.append([[round(x,2),round(y,2)] for x,y in g.simplify(.3).coords])
# ---------- compound walls behind footpaths, open at gates and shops
sv=unary_union([e['l'].buffer(e['hw']+1.8) for e in edges if e['c'] not in MAJ])
shops=unary_union([Polygon(b['p']).buffer(9) for b in B if b['s']]+[fz.buffer(3)])
env=unary_union([e['l'].buffer(e['hw']+FP[e['c']]+.25,quad_segs=4) for e in edges if FP[e['c']]])
w=env.boundary.difference(sv).difference(shops).intersection(area.buffer(-2)).difference(road.buffer(.6))
for g in (w.geoms if hasattr(w,'geoms') else [w]):
    if g.geom_type=='LineString' and g.length>7:
        g=g.simplify(.25)
        if not hit(g): P['walls'].append([[round(x,2),round(y,2)] for x,y in g.coords])
# lot trees
roadp=road.buffer(3);prepare(roadp);prepare(foot);prepare(fz)
for _ in range(5200):
    q=Point(R.uniform(BB[0],BB[2]),R.uniform(BB[1],BB[3]))
    if not roadp.intersects(q) and not foot.contains(q) and not hit(q.buffer(1.6)) and not fz.contains(q): P['trees'].append([q.x,q.y,R.uniform(.6,1.5)])
# forecourt trees seen in the owner's front photo of 10 Biz Park (local u along the front, v away from the road)
_c,_s=math.cos(math.radians(ang)),math.sin(math.radians(ang)); _keep=lambda t:not(abs(_c*(t[0]-9)+_s*(t[1]-20))<17 and -33<-_s*(t[0]-9)+_c*(t[1]-20)<-21)
P['trees']=[t for t in P['trees'] if _keep(t)]+[[round(9+_c*u+_s*25.6,2),round(20+_s*u-_c*25.6,2),k] for u,k in ((-4.4,.42),(2.7,.55),(9.4,.52),(15.8,.58))]
# Symbiosis Law School: the unnamed footprint inside the "Symbiosis International" land-use plot; four storeys counted in the owner's photos
_s=next(b for b in B if Polygon(b['p']).contains(Point(-143,65))); _s.update(t='symbiosis',n='Symbiosis Law School',h=17.4)
P['trees']=[t for t in P['trees'] if not(-213<t[0]<-203 and 27<t[1]<100)]+[[-203.5+.112*(y-35),y,k] for y,k in ((35,.5),(41,.42),(47,.5),(84,.45),(91,.5),(98,.42))]
# speed breakers: fictional positions beside junctions/school frontage
for x,y in[(-70,-6),(150,-38),(205,-255),(140,-560),(-120,-757),(250,-795),(300,-1118)]:
    i=min((i for i,e in enumerate(edges) if e['c']=='tertiary'),key=lambda i:edges[i]['l'].distance(Point(x,y)));l=edges[i]['l'];s=l.project(Point(x,y));X,Y,a=off(l,s,0);P['humps'].append([X,Y,a,edges[i]['hw']])
# map edge: barricade each road that leaves the box
ends=[]
for e in edges:
    for p,q in((e['l'].coords[0],e['l'].coords[1]),(e['l'].coords[-1],e['l'].coords[-2])):
        if min(p[0]-BB[0],BB[2]-p[0],p[1]-BB[1],BB[3]-p[1])<.3:
            a=math.atan2(q[1]-p[1],q[0]-p[0]);ends.append([p[0]+math.cos(a)*6,p[1]+math.sin(a)*6,a,e['hw']+1.5])
# ---------- surfaces cut into 180 m tiles
def polys(g):
    r=[];T=180
    for i in range(int((BB[2]-BB[0])/T)+1):
        for j in range(int((BB[3]-BB[1])/T)+1):
            c=g.intersection(box(BB[0]+i*T,BB[1]+j*T,BB[0]+i*T+T,BB[1]+j*T+T))
            for p in (c.geoms if hasattr(c,'geoms') else [c]):
                if p.geom_type=='Polygon' and p.area>.3: r.append([[[round(x,2),round(y,2)] for x,y in ring.coords[:-1]] for ring in [p.exterior,*p.interiors]])
    return r
kerb=[]
for p in (road.geoms if hasattr(road,'geoms') else [road]):
    for r in [p.exterior,*p.interiors]:
        k=LineString(r.coords).intersection(foot.buffer(.05))
        for g in (k.geoms if hasattr(k,'geoms') else [k]):
            if g.geom_type=='LineString' and g.length>.4: kerb.append([[round(x,2),round(y,2)] for x,y in g.simplify(.06).coords])
f2=lambda v:[f2(i) for i in v] if isinstance(v,(list,tuple)) else round(v,2) if isinstance(v,float) else v
M=dict(meta=dict(origin=[LA,LO],bounds=BB,source='Overture Maps 2026-12-16.0 (OpenStreetMap contributors, Google Open Buildings, Microsoft ML Buildings), ODbL 1.0',units='metres; x east, y north'),
 nodes=f2(npos),edges=[dict(a=e['a'],b=e['b'],p=f2(list(e['l'].coords)),w=e['hw'],f=FP[e['c']],c=e['c'],o=e['o'],n=e['n']) for e in edges],
 buildings=B,biz=dict(p=f2(list(biz.exterior.coords[:-1])),a=round(math.radians(ang),4)),
 circuit=[[round(p.x,2),round(p.y,2)] for p in cc],circuitEdges=sorted(cs),barriers=bar,ends=f2(ends),road=polys(road),foot=polys(foot),kerb=kerb,**{k:f2(v) for k,v in P.items()})
exec(open(__import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)),'rohan_patch.py')).read());patch(M)
json.dump(M,open(out,'w'),separators=(',',':'),ensure_ascii=False)
print({k:len(v) for k,v in M.items() if hasattr(v,'__len__')})
