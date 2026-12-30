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
def symbiosis_road_south(m):   # owner: same building opposite. One block replaces the four small mapped footprints there, incl. "Lower Parijat-Rohan Mithila-4"
    p=[[89.2,-43.6],[85.0,-72.3],[142.43,-80.7],[146.63,-52.0]];old=[(97,-52.6),(94,-68),(115.5,-64),(136,-65.8)]
    gone=[next(b for b in m['buildings'] if _P(b['p']).contains(_Pt(q))) for q in old]
    m['buildings']=[b for b in m['buildings'] if not any(b is g for g in gone)]+[dict(p=p,h=20.0,t='rohan',s=0,e=0,n='Lower Parijat-Rohan Mithila-4',front=p[3])]
    m['walls']=[w for w in m['walls'] if not(abs(w[0][0]-104.88)<.1 and abs(w[0][1]+38.97)<.1)]
    f=[[146.0,-45.9],[94.2,-37.28]];m['walls'].append(f);m['rohanFences'].append(f)
    _trees(m,[_P(p),_cabin(m,151.4,-51.8,.168,.986,-1)],_L([p[0],p[3]]))
def symbiosis_road_south_west(m):   # owner's screenshot: the two flats west of that block, joined into one
    p=[[48.86,-37.67],[44.42,-69.52],[83.55,-75.14],[87.27,-43.01]]
    gone=[next(b for b in m['buildings'] if _P(b['p']).contains(_Pt(q))) for q in((56,-55),(76,-58))]
    m['buildings']=[b for b in m['buildings'] if not any(b is g for g in gone)]+[dict(p=p,h=20.0,t='rohan',s=0,e=0,n='Rohan Mithila',front=p[0])]
    f=[[88.0,-36.35],[50.0,-30.65]];m['walls'].append(f);m['rohanFences'].append(f)
    _trees(m,[_P(p)],_L([p[0],p[3]]))
    m['trees']=[[t[0],t[1],min(t[2],.5),*t[3:]] if 15<t[0]<50 and -36<t[1]<-24 else t for t in m['trees']]   # keep the corner visible from the road
def opposite_biz_park(m):   # shop-and-flats block facing 10 Biz Park: mapped outline, storeys counted in the owner's photo
    b=next(b for b in m['buildings'] if _P(b['p']).contains(_Pt(10,-60)));F=[[30.71,-40.21],[-49.4,-29.62]]
    line=lambda x:round(-29.84+(x-44.44)*(-1.67+29.84)/(-140.49-44.44),2)                    # inner edge of the footpath
    b.update(t='towers',h=35.7,s=0,n='Flats and shops opposite 10 Biz Park',front=F,court=[[31.6,line(31.6)],[-48.5,line(-48.5)],F[1],F[0]])
    m['walls']=[w for w in m['walls'] if not(abs(w[0][0]-44.44)<.1 and abs(w[0][1]+29.84)<.1)]+[[[44.44,-29.84],[32.2,line(32.2)]],[[-49.2,line(-49.2)],[-140.49,-1.67]]]
    c=_P(b['court']).buffer(1.5);f=_P(b['p']);k=0;out=[]
    for t in m['trees']:
        q=_Pt(t[:2])
        if c.contains(q) and q.y<line(q.x)-.3 or f.distance(q)<3: continue
        if c.distance(q)<3 and -48<q.x<31:
            k+=1
            if k%2: continue
            t=[t[0],t[1],round(min(t[2],.55),2),*t[3:]]
        out.append(t)
    m['trees']=out
    d=((F[1][0]-F[0][0])/80.8,(F[1][1]-F[0][1])/80.8);at=lambda s,k:(round(F[0][0]+d[0]*s+d[1]*k,2),round(F[0][1]+d[1]*s-d[0]*k,2))
    for s in(20,21,22.1,23,29,30.1,31,33.5,36,37,40.5,41.6,57,58,59.1,60,66,67.1): m['parked'].append([*at(s,4.6),1.44,'s'])
    for s in(8,70): m['parked'].append([*at(s,5.4),2.99,'c'])
def junction(m):   # Airport New Road x Symbiosis Law School Road, west side: curved flats over shops (north), glass office (south)
    import math
    at=lambda *q:next(b for b in m['buildings'] if _P(b['p']).contains(_Pt(q)))
    four=[at(-260,85),at(-262,50),at(-306,50),at(-300,105)]
    arc=[[round(-255.5+12.3*math.cos(math.radians(a)),2),round(46.5+12.3*math.sin(math.radians(a)),2)] for a in range(-90,1,15)]
    p=[[-317.86,38.11],[-284.87,36.11],*arc,[-239.6,101.2],[-249.0,114.8],[-278.41,116.95],[-310.82,119.4],[-311.86,108.5],[-320.03,108.36],[-325.6,49.4],[-317.2,48.6]]
    m['buildings']=[b for b in m['buildings'] if not any(b is t for t in four)]+[dict(p=p,h=42.55,t='curved',s=0,e=0,n='Flats and shops, Airport New Road junction',towers=[b['p'] for b in four],court=[[-242.6,46],[-237.4,46],[-232.2,99],[-239.4,101]])]
    at(-295,-46).update(t='glassbox',h=28.2,s=0,n='Glass office, Airport New Road junction')
    f=_P(p);g=_P(at(-295,-46)['p']);c=_P(m['buildings'][-1]['court'])
    m['trees']=[t for t in m['trees'] if min(f.distance(_Pt(t[:2])),g.distance(_Pt(t[:2])))>3 and not c.contains(_Pt(t[:2]))]
    m['trees']=[[t[0],t[1],min(t[2],.55),*t[3:]] if -262<t[0]<-222 and 24<t[1]<112 else t for t in m['trees']]
    y=49.0;k=0
    while y<97:                                                    # two-wheelers nose-in to the shops
        k+=1;y+=.95 if k%9 else 3.2;m['parked'].append([round(-239.0+(y-46)*.082,2),round(y,2),3.08,'s'])
def symbiosis_side(m):   # Symbiosis Law School, side on Symbiosis Law School Road, from the owner's photo
    b=next(b for b in m['buildings'] if b['t']=='symbiosis');A,Z=[-200.92,29.37],[-127.54,21.26];Y=lambda x:round(21.98-.1515*(x+200),2)
    W=lambda p,q:[[p,Y(p)],[q,Y(q)]];b.update(south=[A,Z],wallLine=[W(-198.0,-161.6),W(-152.4,-128.5)],gates=[[-206.2,Y(-206.2),-198.6,Y(-198.6)],[-161.0,Y(-161.0),-153.0,Y(-153.0)]])
    m['walls']+=b['wallLine']
    d=((Z[0]-A[0])/73.83,(Z[1]-A[1])/73.83);at=lambda s,k:[round(A[0]+d[0]*s+d[1]*k,2),round(A[1]+d[1]*s-d[0]*k,2)]
    L=_L([(-207,22.3),(-130,10.8)]);m['trees']=[t for t in m['trees'] if L.distance(_Pt(t[:2]))>2.5]+[[*at(s,k),z] for s,k,z in((4.6,3.9,.5),(15.2,3.6,.34),(26.5,4.2,.68),(35,4.6,.72),(54,5,.6),(63,5.4,.5),(71,5.6,.66))]
    m['parked']=[p for p in m['parked'] if not(-208<p[0]<-196 and 19<p[1]<23)]
def corner_plot(m):   # walled plot at the east junction of Symbiosis Law School Road, from the owner's photo; tank position inferred from its bearing
    import math
    O=(210.6,-50.0);l=math.hypot(31.2,166.6);d=(31.2/l,166.6/l);S=lambda s,k:[round(O[0]+d[0]*s+d[1]*k,2),round(O[1]+d[1]*s-d[0]*k,2)]      # s up the side road, k to its east
    west=[S(66,7.4),S(41,7.4)];west2=[S(36,7.4),S(14.5,7.4),[221.6,-42.6],[223.6,-44.65],[262.0,-50.3]];south=[[268.0,-51.15],[276.15,-52.69]]
    hoard=[[292.4,-43.5],[288.4,-55.5],[287.9,-66.5]]
    m['walls']=[w for w in m['walls'] if not(abs(w[0][0]-216.94)<.1 and abs(w[0][1]+43.65)<.1)]+[west,west2,south,hoard,[west[1],west2[0]],[west2[-1],south[0]]]
    for q in((234.5,-32),(234.5,-7)): next(b for b in m['buildings'] if _P(b['p']).contains(_Pt(q))).update(t='plothall')
    t=next(b for b in m['buildings'] if _P(b['p']).contains(_Pt(276,36)));c=_P(t['p']).centroid;t.update(t='tank',h=21,n='Overhead water tank (inferred)')
    m['plot']=dict(wall=[west,west2,south],gate=[west[1],west2[0]],panel=[west2[-1],south[0]],shoulder=[[S(11,3.1),S(68,3.1),S(66,5.8),S(13,5.8)],[S(11,-3.1),S(68,-3.1),S(66,-6.2),S(13,-6.2)]],path=[S(12,5.8),S(12,7.3),S(66,7.3),S(66,5.8)],tank=[round(c.x,2),round(c.y,2),6.4,21],hoarding=hoard,sign=[220.4,-45.1,-.75],lines=m['walls'][-6:])
    band=_L([S(8,0),S(68,0)]);front=_L([(214,-46.5),(277,-55.5)]);fr=lambda t:front.distance(_Pt(t[:2]))<4.6 and t[1]>-50-.15*(t[0]-210.6)
    m['trees']=[t for t in m['trees'] if band.distance(_Pt(t[:2]))>10 and not fr(t)]+[[*p,z] for p,z in((S(21,13.5),1.25),(S(30,11),.8),(S(46,11.5),1),(S(56,11),.95),(S(63,12),.8),((243,-42.4),.55),((250,-41),.62),((257,-43.5),.8),((264,-44),.6),(S(18,-8.6),1.1),(S(30,-8.8),1),(S(43,-8.8),1.1),(S(56,-8.8),1))]
    side=lambda p:band.distance(_Pt(p[:2]))<7
    m['parked']=[p for p in m['parked'] if not side(p)]
    for s in(20,25.2,30.6,41,46.3,51.5,57,62.2): m['parked'].append([*S(s,4.75),1.386,'c'])
    for s in(16,21.3,26.5,37,42.4,47.6,58,63.4): m['parked'].append([*S(s,-4.75),-1.756,'c'])
    m['parked'].append([*S(35.6,-4.75),-1.756,'a'])
def rohan_corner(m):   # owner: the block on the corner opposite the walled plot is part of Rohan Mithila. Tree positions, heights and the fence line are by eye from the photo
    import math
    O=(210.6,-50.0);l=math.hypot(31.2,166.6);d=(31.2/l,166.6/l);S=lambda s,k:[round(O[0]+d[0]*s+d[1]*k,2),round(O[1]+d[1]*s-d[0]*k,2)]
    b=next(b for b in m['buildings'] if _P(b['p']).contains(_Pt(185,-18)));b.update(t='rohan',h=20.0,s=0,e=0,n='Rohan Mithila',corner=1);B=_P(b['p'])
    _cabin(m,183.6,-33.6,.168,.986,-1);tin=[[193.6,-39.97],[203.4,-41.57],S(14.5,-7.3),S(80,-7.3)];pl=[[184.6,-38.5],[193.0,-39.87]]
    m['walls']=[w for w in m['walls'] if not(abs(w[0][0]-176.01)<.1 and abs(w[0][1]+36.46)<.1)];L=[tin,pl];m['walls']+=L
    m['corner']=dict(tin=tin,planters=pl,barriers=[[176.6,-35.6],[179.2,-36.1]],rubble=[[202.0,-41.75],[204.9,-39.5]],boards=[[200.6,-40.6,-.16,1.7,1.5,2.3,0],[204.9,-40.4,.75,2.3,1.6,3.0,0],[*S(24,-7.55),1.386,2.6,1.2,1.9,1]],lines=L)
    band=_L([S(5,-10),S(100,-10)]);front=_L([(176,-37.5),(205,-42.2)])
    m['trees']=[t for t in m['trees'] if B.distance(_Pt(t[:2]))>3 and band.distance(_Pt(t[:2]))>3 and front.distance(_Pt(t[:2]))>3.4]
    tall=[(203.2,-37.6,1.15,23),(199.6,-34.6,1.05,20.5),(195.8,-36.9,.85,15)]+[(*S(s,k),z,h) for s,k,z,h in((17,-10.6,1.1,21.5),(21.5,-9.2,.95,19),(26,-11.4,1.05,20),(31,-9.4,1,18),(36,-11,1,19),(41.5,-9.5,.95,16.5),(47,-11,1,17.5),(53,-9.6,.95,16),(59,-10.8,1,17),(65,-9.6,.95,15),(71,-10.8,.95,15.5),(77,-9.6,.9,14),(84,-10,.9,14),(92,-9.8,.9,13))]
    low=[(190.6,-35.6,.62),(187.6,-34.4,.5),(201.5,-39.2,.75),(173.6,-31.5,.8)]+[(*S(s,-8.7),z) for s,z in((19.4,.8),(29,.75),(39,.8),(50,.75),(62,.8),(74,.75))]+[(*S(16+i*2.9,-8.1-(i%3)*.35),.42+(i*7%5)*.03) for i in range(22)]+[(196.6,-38.9,.45),(199.4,-39.3,.42)]
    m['trees']+=[list(t) for t in tall+low]
    P0,P1=S(11,-4.9),S(27,-4.9);bk=_L([P0,P1]);m['parked']=[p for p in m['parked'] if not(p[3]=='c' and bk.distance(_Pt(p[:2]))<1.5) and front.distance(_Pt(p[:2]))>3]
    m['parked']+=[[*S(14.6+i*.98,-5.1),round(1.386+math.pi/2,3),'s'] for i in range(12)]
def west_avenue(m):   # owner's two photos at "213 West Ave". Camelot and the frame use mapped outlines; the white shop block is not on the map and is placed by eye
    A=lambda s,k:[round(278.3-.494*s+.87*k,2),round(-69.38-.87*s-.494*k,2)]            # s down the avenue from the bend, k to its east
    at=lambda x,y:next(b for b in m['buildings'] if _P(b['p']).contains(_Pt(x,y)))
    at(300,-65).update(t='frame',h=13.2,s=0);at(271,-142).update(t='camelot',h=15.6,s=0)
    m['buildings'].append(dict(p=[[281.7,-85.2],[272.3,-102.2],[283.7,-108.5],[293.1,-91.5]],h=15.2,t='shopflats',s=0,e=0,n='Shops and flats (not on the map, placed by eye)'))
    G=lambda t,k=0:[round(263.42-.221*t-.975*k,2),round(-117.79-.975*t+.221*k,2)]          # along the gate, north to south; k towards the road
    F=lambda t,k:[round(281.7-.484*t-.875*k,2),round(-85.2-.875*t+.484*k,2)]                 # along the shop front, north to south
    hoard=[[287.9,-66.5],[286.6,-74.0],[283.4,-80.3]];low=[hoard[-1],[281.9,-84.9]];back=[[276.7,-104.6],[270.4,-112.3]];garden=[G(4.9),[257.1,-123.9],[253.7,-132.2],[250.35,-140.4]]
    L=[hoard,low,back,garden,[F(8,0),F(8,3.2),F(19.4,3.2),F(19.4,0)],[G(-10.4),G(-3.6)],[G(-4.4),G(-4.4,-1.5)],[G(3.6),G(4.9)],[G(4.2),G(4.2,-1.5)]]
    m['walls']=[w for w in m['walls'] if not(abs(w[0][0]-282.72)<.1 and abs(w[0][1]+76.28)<.1)]+L
    lane=lambda t,k:[round(252.21+.975*t+.221*k,2),round(-115.25-.221*t+.975*k,2)]
    m['west']=dict(hoarding=hoard,low=low,back=back,garden=garden,gate=[G(-5.0),G(5.0)],paved=[[A(10,6.8),A(31.5,6.8),A(31.5,11.2),A(10,11.2)],[A(31.5,6.8),A(38.5,6.8),A(38.5,14),A(31.5,14)],[lane(6.5,-3.3),lane(22,-3.3),lane(22,3.3),lane(6.5,3.3)]],lines=L)
    kill=[(255.23,-124.95),(266.15,-103.76),(271.19,-94.91),(276.54,-85.5),(284.35,-77.47),(280.65,-78.27)]
    m['trees']=[t for t in m['trees'] if not any(abs(t[0]-x)<.1 and abs(t[1]-y)<.1 for x,y in kill)]+[[280.65,-78.27,.5],[274.1,-92.2,.72],[258.4,-128.2,1.45,9.5],[260.6,-126.0,.7],[256.6,-131.0,.75],[268.5,-114.2,.9],[274.5,-115.4,1.0],[282,-114.5,1.1],[289,-113,1.05]]
    m['parked']+=[[277.5,-88.2,1.053,'c']]
def north_road(m):   # owner's photo: West Avenue goes on north past the bend, wide, between the walled plot and a red sheet fence. Widths and both tanks' places are by eye
    from shapely.geometry import MultiPolygon,box
    from shapely.ops import unary_union,linemerge
    R2=lambda q:[round(q[0],2),round(q[1],2)];rings=lambda g:[[[R2(q) for q in r.coords[:-1]] for r in(p.exterior,*p.interiors)] for p in(g.geoms if hasattr(g,'geoms') else [g]) if p.geom_type=='Polygon' and p.area>.3];poly=lambda L:unary_union([_P(r[0],r[1:]).buffer(0) for r in L]);lines=lambda g:[l for l in(g.geoms if hasattr(g,'geoms') else [g]) if l.geom_type=='LineString' and l.length>.4]
    E=[e for e in m['edges'] if e['p'][0]==[277.55,-60.36] and e['c']=='residential' or e['p'][0]==[312.56,49.54] and e['c']=='residential'];assert len(E)==2
    for e in E:e.update(w=5.5,f=2,c='tertiary',n='West Avenue')
    c=_L(E[0]['p']+E[1]['p'][1:]);new=c.buffer(5.5,cap_style=2);R=poly(m['road']).union(new);band=c.buffer(7.5,cap_style=2).difference(R)
    circ=_L(m['circuit']+m['circuit'][:1]).buffer(6);old=[_L(k) for k in m['kerb']];cut=new.buffer(.01)     # existing pieces stay separate, so the camera can still cull them
    m['foot']=[q for r in m['foot'] for q in (rings(_P(r[0],r[1:]).buffer(0).difference(new)) if _P(r[0]).intersects(cut) else [r])]+rings(band.difference(poly(m['foot'])));m['road']+=rings(new.difference(poly(m['road'])))
    K=[l for k in old for l in lines(k.difference(new.buffer(.2)))];g=R.boundary.intersection(band.buffer(.15));K+=lines(linemerge(g) if g.geom_type!='LineString' else g);m['kerb']=[[R2(q) for q in l.coords] for l in K]
    side=lambda d,a,b:[R2(q) for q in max(lines(c.parallel_offset(abs(d),'left' if d>0 else 'right',join_style=2).intersection(box(200,a,400,b))),key=lambda l:l.length).coords]
    up=lambda L:L if L[0][1]<L[-1][1] else L[::-1]
    P=m['plot'];ow=P['wall'];oh=P['hoarding'];w=up(side(7.8,-51.6,60));south=[[268.0,-51.15],w[0]];h=up(side(-8.2,-50,41))[::-1]+[[287.9,-66.5]]
    gone=[ow[-1],oh];m['walls']=[l for l in m['walls'] if l not in gone]+[south,w,h];P['lines']=[l for l in P['lines'] if l not in gone]+[south,w,h];P['wall']=ow[:-1]+[south,w];P['hoarding']=h
    at=lambda x,y:next(b for b in m['buildings'] if _P(b['p']).contains(_Pt(x,y)))
    at(277,-35.7).update(t='pavilion',h=3.2);T=[[*P.pop('tank')[:2],8.2,16.5],[296.0,88.0,6.5,17.5]];P['tanks']=T;at(277,34)['h']=16.5
    m['buildings'].append(dict(p=[R2((T[1][0]+4.6*x,T[1][1]+4.6*y)) for x,y in((-1,-1),(1,-1),(1,1),(-1,1))],h=17.5,t='tank',s=0,e=0,n='Second water tank (placed by eye)'))
    for b in m['barriers']:
        if b[0]==[275.83,-54.41]:b[:]=[south[1]]+b+[[288.2,-59.6]]
    wide=c.buffer(8.6);t2=_Pt(*T[1][:2]).buffer(8.5);far=lambda t:not wide.contains(_Pt(t[:2])) and not t2.contains(_Pt(t[:2]))
    for k in('trees','poles','parked','stalls'):m[k]=[t for t in m[k] if far(t)]
    import math
    def pt(s,d):
        a,b=c.interpolate(s),c.interpolate(s+.5);l=a.distance(b);x,y=(b.x-a.x)/l,(b.y-a.y)/l;return round(a.x-y*d,2),round(a.y+x*d,2),math.atan2(y,x)      # d to the left of travel north
    for i,s in enumerate(range(16,160,27)):
        x,y,a=pt(s,6.6);m['lamps'].append([x,y,round(a-math.pi/2,2),1]);x,y,a=pt(s+13,-6.6);m['lamps'].append([x,y,round(a+math.pi/2,2),1])
    for s,d,k in((52,4.5,'a'),(96,-4.5,'c'),(102,-4.5,'c'),(108,-4.5,'a'),(84,4.5,'c')):x,y,a=pt(s,d);m['parked'].append([x,y,round(a if d>0 else a+math.pi,2),k])
    for s,d,z,*H in((33,6.4,.6),(60,6.6,.55),(27,12.5,1.2),(44,12,1.0),(70,11,.95),(88,12,1.1),(74,-12.5,2.0,11),(82,-13.5,2.1,12),(24,-10.5,.55),(40,-10.2,.6)):x,y,_=pt(s,d);m['trees'].append([x,y,z,*H])
def law_road(m):   # owner's two photos from the corner beside 10 Biz Park, looking west and east. The two mapped sheds become the shops, moved up to the footpath
    O=(25.08,-19.55,.9885,-.1509);A=lambda s,k:[round(O[0]+O[2]*s-O[3]*k,2),round(O[1]+O[3]*s+O[2]*k,2)];q=lambda a,b,c,d:[A(a,c),A(b,c),A(b,d),A(a,d)]
    shop=[9.5,17.5,8,14.5];grey=[19,33.5,8.4,14.5]
    for (x,y),r,n in(((38,-5),shop,'Dental shop (placed by eye)'),((43.5,-6.4),grey,'Shuttered shops (placed by eye)')):next(b for b in m['buildings'] if _P(b['p']).contains(_Pt(x,y))).update(p=q(*r),t='lawshop',h=3.3,n=n)
    S=lambda s,k,r=.7:[A(s-r,k-r),A(s+r,k-r),A(s+r,k+r),A(s-r,k+r),A(s-r,k-r)]
    low=[[5.6,7.6,-9.2,0],[18.6,21.0,-9.2,1],[24.4,27.0,-9.2,1]];L=[[A(5.7,7.24),A(9.3,7.6)],[A(33.6,7.6),A(35.1,7.24)],[A(7.6,-9.6),A(9.9,-9.6)],[A(16.1,-9.6),A(18.4,-9.6)],S(22.7,-9.4,1),[A(28.5,-11.4),A(32,-11.4)]]+[[A(a,k),A(b,k)] for a,b,k,_ in low]
    m['walls']=[w for w in m['walls'] if not(w[0] in([29.84,-12.94],[44.44,-29.84]))]+L
    m['law']=dict(o=list(O),shop=shop,grey=grey,portal=[13,-9],low=low,kiosk=[22.7,-9.4],board=[27.8,-8.2],canopy=[30.2,-10.4],apron=q(5.5,27.2,-9.3,-7.05),shed=[27.2,36,-23,-15.2,20.0],lines=L)
    z=_P(q(4,36,6.6,20));z2=_P(q(5,33,-13,-6.2));z3=_P(q(43,73,8,16))
    m['trees']=[t for t in m['trees'] if not any(p.contains(_Pt(t[:2])) for p in(z,z2,z3))]+[[*A(s,k),w,*h] for s,k,w,*h in((22,17,2,12.5),(29.5,16.8,2.1,13.5),(21.4,6.5,.5),(46,11.5,1.9,12.5),(53,12.5,2.1,13.5),(60,11.5,2,13),(67,12,1.9,12),(24.8,-11.2,.75),(18.3,-11.8,.6))]
    m['parked']=[t for t in m['parked'] if not _P(q(5,28,-8,-4)).contains(_Pt(t[:2]))]+[[*A(24.5,3.9),-.15,'a'],[*A(21.6,6.2),1.42,'s']]
def building_site(m):   # owner's photo: white block under construction just west of the towers. Not on the map; it takes the place of two mapped sheds, position and size by eye
    import math
    F=lambda t,k:[round(-50.6-.9913*t+.131*k,2),round(-29.5+.131*t+.9913*k,2)]            # t west along its street face, k towards the road
    p=[F(0,0),F(30,0),F(30,-20),F(0,-20)];gone=[b for b in m['buildings'] if b['t']=='shed' and (_P(b['p']).intersects(_P(p)) or any(abs(b['p'][0][0]-x)<.1 for x in(-86.51,-68.59)))]
    print('site replaces',[b['p'][0] for b in gone]);m['buildings']=[b for b in m['buildings'] if not any(b is g for g in gone)]+[dict(p=p,h=35.0,t='site',s=0,e=0,n='White block under construction (not on the map, placed by eye)')]
    w=lambda x:round(-15.58-(x+49.2)*.15237,2);net=[[-50.4,w(-50.4)],[-85.0,w(-85.0)]];side=[[-50.4,-28.6],[-50.4,w(-50.4)]]
    m['walls']=[l for l in m['walls'] if l[0]!=[-49.2,-15.58]]+[net,side,[net[1],[-140.49,-1.67]]];m['site']=dict(net=net,side=side,lines=[net,side])
    m['trees']=[t for t in m['trees'] if not(_P(p).buffer(3).contains(_Pt(t[:2])) or abs(t[0]+64.79)<.1 and abs(t[1]+12.35)<.1)]
    R=lambda x,k:[round(x+.1511*k,2),round(-2.49-(x+86.66)*.15275+.9885*k,2)]                # k north of the centre line
    front=_L([R(-52,-4),R(-80,-4)]);m['parked']=[q for q in m['parked'] if front.distance(_Pt(q[:2]))>4]
    m['parked']+=[[*R(x,-4),round(a-.1516,2),t] for x,a,t in((-54,math.pi,'c'),(-59.5,math.pi,'c'),(-65,math.pi,'c'))]+[[*R(x,4),-.152,t] for x,t in((-34,'a'),(-46,'c'),(-51.5,'a'))]
    m['trees']+=[[*R(x,k),z,h] for x,k,z,h in((-24,10.5,1.2,10),(-31,11.5,1.25,11),(-38,10.2,1.2,10.5),(-45,11.8,1.3,12),(-52,10.4,1.2,11),(-59,11.6,1.3,12.5),(-66,10.4,1.2,11.5),(-73,11.8,1.2,11))]
def patch(m): airport_road(m);symbiosis_road(m);symbiosis_road_south(m);symbiosis_road_south_west(m);opposite_biz_park(m);junction(m);symbiosis_side(m);corner_plot(m);rohan_corner(m);west_avenue(m);north_road(m);law_road(m);building_site(m)
