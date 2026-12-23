# The hospital of the older game: blender -b --factory-startup -P tools/blender/hospital.py -- layout | shell | bake A 128 | probes 64 | pack | view name...
# Needs work/models.blend (models.py). Game x,z in metres = Blender x,-y. Writes assets/hd/.
import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from kit import *
import bpy,bmesh,math,random,json,time,shutil,subprocess
import numpy as np
from mathutils import Vector,Matrix,noise
T0=time.time();ROOT=os.path.abspath(HERE+'../..')+os.sep;OUT=os.path.join(os.environ.get('NR_OUT') or ROOT+'assets/hd','');os.makedirs(OUT,exist_ok=True)
STAGE=ARGS[0] if ARGS else 'layout';H=3.3;LT=2.4;Q=2048;PI=math.pi
MAP="""#################################
#.....#......D#.......#.........#
#.B.B.#L.........B.B..#...k.....#
#..........2..#.......#..nnn....#
#.B.B.#.......#.....1.#.........#
#.....#.....L.#.L.....#L........#
###.#####.#########.#####O#######
#...............................#
#..P..........n.................#
#.............c.................#
#####.#######.#######.######.####
#.......#.......#......D#.......#
#L......#.B.B...#.......#...G...#
#.......#.......#...3...#.......#
#.......#.B.B...#L......#.....M.#
#......D#.......#......D#......L#
####.##########.#########.#######
#...............................X
#..L..........L.................#
#################################""".split('\n')
CW,CH=33,20;W=lambda c:c*2+1
def at(c,r):return MAP[r][c] if 0<=c<CW and 0<=r<CH else '#'
solid=lambda c,r:at(c,r) in '#LBnGXD'
N4=[(1,0),(-1,0),(0,1),(0,-1)]
def room(c,r):
    if at(c,r)=='#' or not(0<=c<CW and 0<=r<CH):return None
    if at(c,r)in'XO' or at(c,r) not in 'LBnGD' and ((at(c-1,r)=='#' and at(c+1,r)=='#') or (at(c,r-1)=='#' and at(c,r+1)=='#')):return 'pass'
    if 7<=r<=9:return 'main'
    if r>=17:return 'amb'
    if r<6:return 'wardA' if c<6 else 'linen' if c<14 else 'wardB' if c<22 else 'office'
    return 'change' if c<8 else 'wardC' if c<16 else 'pharm' if c<24 else 'gen'
R={(c,r):room(c,r) for r in range(CH) for c in range(CW)}
RECT={}
for (c,r),n in R.items():
    if n and n!='pass':a=RECT.setdefault(n,[c,r,c,r]);RECT[n]=[min(a[0],c),min(a[1],r),max(a[2],c),max(a[3],r)]
PASS=[(c,r,'x' if at(c,r-1)=='#' and at(c,r+1)=='#' else 'z') for (c,r),n in R.items() if n=='pass']
LK=[]
for (c,r) in R:
    if at(c,r)=='L':
        d=next((d for d in N4 if at(c-d[0],r-d[1])=='#' and not solid(c+d[0],r+d[1])),None) or next(d for d in N4 if not solid(c+d[0],r+d[1]));LK.append((c,r,d))
# floor, tint, lower wall, tint, upper wall, tint, ceiling, tint, height of the dado, dirt
PAL=dict(wardA=(0,(.80,.86,.82),1,(.80,.95,.86),2,(.86,1,.92),3,(.86,.9,.86),1.5,.5),wardB=(0,(.76,.84,.88),1,(.76,.90,.95),2,(.74,.90,1),3,(.82,.88,.9),1.5,.5),wardC=(0,(.78,.80,.72),1,(.86,.88,.74),2,(.92,.94,.74),3,(.84,.84,.76),1.5,.75),
 linen=(0,(.62,.60,.55),4,(.84,.80,.72),4,(.95,.90,.82),4,(.72,.70,.66),1.2,.6),office=(0,(.80,.58,.42),5,(.95,.62,.42),2,(1,.84,.66),3,(.95,.86,.74),1.05,.3),pharm=(0,(.92,.95,.95),1,(1,1,1),1,(.95,1,.98),3,(.92,.94,.92),2.1,.35),
 change=(0,(.68,.76,.76),1,(.66,.84,.86),2,(.78,.92,.92),3,(.8,.85,.84),1.5,.65),gen=(4,(.42,.41,.39),4,(.58,.57,.54),4,(.76,.74,.70),4,(.56,.55,.53),1.2,.9),main=(0,(.86,.88,.82),1,(.82,.94,.84),2,(.88,1,.90),3,(.86,.88,.82),1.5,.6),amb=(0,(.62,.60,.54),1,(.78,.78,.66),4,(.80,.78,.70),4,(.62,.60,.56),1.5,1.))
WIN=[(c,1,'n') for c in(2,4,9,12,17,20,25,28,31)]+[(1,2,'w'),(1,5,'w'),(1,8,'w'),(1,14,'w'),(1,17,'w')]+[(c,18,'s') for c in(6,16,21,29)]+[(31,5,'e'),(31,8,'e'),(31,13,'e')]
DV={'n':(0,-1),'s':(0,1),'e':(1,0),'w':(-1,0),'x':(0,0)};Z0,Z1=1.2,2.85
# ------------------------------------------------------------ layout
PD={'wheelchair_01':dict(off=.55,r=.42,jit=.5),'steel_frame_shelves_01':dict(off=.62,r=.42),'cardboard_box_01':dict(off=.62,r=.34,jit=.6,stack=1),'trashbag':dict(off=.62,r=.3,jit=1.5),'bleach_bottle':dict(off=.8,r=0,jit=1),'painted_wooden_nightstand':dict(off=.72,r=.3),'metal_stool_01':dict(off=.6,r=.2),'vintage_crutches_01':dict(off=.86,r=0,lean=1),'wooden_bookshelf_worn':dict(off=.72,r=.45),'metal_trash_can':dict(off=.68,r=.27),'SchoolChair_01':dict(off=-.25,r=.3,face=PI),'wall_clock':dict(off=.97,r=0,y=2.25),'medical_box':dict(off=.75,r=.2),'plastic_monobloc_chair_01':dict(off=.62,r=.3,jit=.35),'WetFloorSign_01':dict(off=0,r=.22,jit=3),'korean_fire_extinguisher_01':dict(off=.84,r=.14),'tool_cart':dict(off=.66,r=.4),'vintage_suitcase':dict(off=.7,r=.3,jit=.3),'iv':dict(off=.75,r=.18)}
DECO=json.loads('''[["iv",3,1,"n"],["nightstand",1,3,"w"],["nightstand",5,5,"e"],["wheelchair_01",5,1,"e"],["wall_clock",3,1,"n"],["steel_frame_shelves_01",8,1,"n"],["steel_frame_shelves_01",10,1,"n"],["cardboard_box_01",11,1,"n"],["cardboard_box_01",8,5,"s"],["trashbag",13,3,"e"],["bleach_bottle",12,1,"n"],["nightstand",17,1,"n"],["nightstand",21,2,"e"],["iv",15,1,"w"],["wheelchair_01",21,5,"s"],["metal_stool_01",15,4,"w"],["vintage_crutches_01",21,3,"e"],["wall_clock",18,1,"n"],["wooden_bookshelf_worn",29,1,"n"],["wooden_bookshelf_worn",31,3,"e"],["metal_trash_can",31,5,"e"],["SchoolChair_01",26,4,"x"],["wall_clock",27,1,"n"],["medical_box",24,1,"n"],["plastic_monobloc_chair_01",11,7,"n"],["plastic_monobloc_chair_01",12,7,"n"],["wheelchair_01",17,9,"s"],["WetFloorSign_01",22,8,"x"],["metal_trash_can",23,7,"n"],["korean_fire_extinguisher_01",27,7,"n"],["tool_cart",30,9,"s"],["vintage_crutches_01",31,7,"e"],["wall_clock",16,7,"n"],["vintage_suitcase",2,11,"n"],["plastic_monobloc_chair_01",3,11,"n"],["plastic_monobloc_chair_01",7,12,"e"],["trashbag",1,15,"w"],["metal_stool_01",6,15,"s"],["wall_clock",4,11,"n"],["nightstand",9,12,"w"],["nightstand",9,14,"w"],["iv",15,12,"e"],["wheelchair_01",15,14,"e"],["vintage_crutches_01",10,11,"n"],["wall_clock",11,11,"n"],["steel_frame_shelves_01",18,11,"n"],["steel_frame_shelves_01",19,11,"n"],["steel_frame_shelves_01",17,12,"w"],["tool_cart",23,13,"e"],["cardboard_box_01",20,15,"s"],["cardboard_box_01",21,15,"s"],["bleach_bottle",19,15,"s"],["korean_fire_extinguisher_01",25,11,"n"],["cardboard_box_01",31,11,"e"],["cardboard_box_01",31,12,"e"],["metal_trash_can",25,13,"w"],["steel_frame_shelves_01",27,15,"s"],["wheelchair_01",8,18,"s"],["plastic_monobloc_chair_01",10,18,"s"],["plastic_monobloc_chair_01",11,18,"s"],["tool_cart",12,17,"n"],["trashbag",18,18,"s"],["WetFloorSign_01",21,17,"x"],["cardboard_box_01",23,18,"s"],["metal_trash_can",27,18,"s"],["korean_fire_extinguisher_01",30,17,"n"],["wall_clock",20,17,"n"]]''')
P=[];rnd=random.Random(11);jj=lambda a:(rnd.random()-.5)*a
def put(m,x,y,z,ry=0,s=1,role='dress',**k):
    d=dict(m=m,x=round(x,3),y=round(y,3),z=round(z,3),ry=round(ry,4),s=round(s,3));
    if role:d['role']=role
    d.update({a:(round(b,4) if isinstance(b,float) else b) for a,b in k.items()});P.append(d);return d
def loc(x,z,ry,lx,lz):return x+lx*math.cos(ry)+lz*math.sin(ry),z-lx*math.sin(ry)+lz*math.cos(ry)
bi=0
for (c,r) in sorted(R):
    ch=at(c,r)
    if ch=='B':
        south=r in(4,14);ry=PI if south else 0.;e=next(d for d in N4 if not solid(c+d[0],r+d[1]));body=(c,r) in((4,2),(12,12))
        put('old_bed_frame',W(c),0,W(r),ry,1,'bed',c=c,r=r);put('bedding_body' if body else 'bedding_1' if south else ('bedding_0','bedding_2')[bi%2],W(c),0,W(r),ry,1,'bedding',c=c,r=r);bi+=1
        if (c,r) in((2,2),(4,4),(19,2),(10,12),(12,14)):put('curtain_a' if bi%2 else 'curtain_b',W(c)-e[0]*.93,0,W(r)+(.30 if south else -.30),PI if south else 0,1,'curtain',c=c,r=r)
    elif ch=='D':
        o=next(d for d in N4 if not solid(c+d[0],r+d[1]));put('painted_wooden_cabinet_02',W(c)-o[0]*.63,0,W(r)-o[1]*.63,math.atan2(o[0],o[1]),1,'cabinet',c=c,r=r)
    elif ch=='n':put('metal_office_desk',W(c),0,W(r),0. if r==8 else PI,1,'desk',c=c,r=r)
    elif ch=='G':put('portable_generator',W(c),0,W(r)+.35,PI,1,'generator',c=c,r=r);put('fuse_board',W(c),0,W(r)-.55,PI,1,'fuse_board',c=c,r=r)
    elif ch=='O':put('large_iron_gate',W(c),0,W(r),0.,1,'gate',c=c,r=r)
    elif ch=='X':put('rollershutter_door',W(c)-.88,0,W(r),-PI/2,1,'shutter',c=c,r=r)
for c,r,d in LK:
    ry=math.atan2(*d);put('locker_bank',W(c),0,W(r),ry,1,'locker_bank',c=c,r=r)
    for i in range(4):x,z=loc(W(c),W(r),ry,-.75+i*.5-.235,.955);put('locker_door',x,.08,z,ry,1,'locker_door',c=c,r=r,i=i)
SHV=[.02,.50,.98,1.46,1.93]
for n,c,r,sd in DECO:
    m='painted_wooden_nightstand' if n=='nightstand' else n;o=PD.get(m,{});dx,dz=DV[sd];off=o.get('off',.6);ry=(0 if sd=='x' else math.atan2(-dx,-dz))+o.get('face',0)+jj(o.get('jit',0))
    x,y,z=W(c)+dx*off,o.get('y',0),W(r)+dz*off;k=dict(c=c,r=r,n=n,rad=o.get('r',.25))
    if o.get('lean'):k['rz']=.12
    put(m,x,y,z,ry,1,'nightstand' if n=='nightstand' else 'deco',**k)
    if o.get('stack') and rnd.random()<.6:put(m,x,.34,z,ry+jj(.8),.9)
PLACED=list(P)
def lv(m):
    o=M[m][0];z=np.array([p.center.z for p in o.data.polygons if p.normal.z>.9]);a=np.array([p.area for p in o.data.polygons if p.normal.z>.9]);out=[]
    for q in sorted(set(np.round(z,2))):
        if a[abs(z-q)<.012].sum()>.12 and(not out or q-out[-1]>.12):out.append(float(z[abs(z-q)<.012].max()))
    return out
# extra dressing that needs the models' sizes
LIB=WORK+'models.blend';bpy.ops.wm.read_factory_settings(use_empty=True);D=bpy.data;C=bpy.context;col=C.scene.collection
with D.libraries.load(LIB) as (a,b):b.objects=[o for o in a.objects]
M={}
for o in D.objects:
    if o.name.startswith('M_'):M[o.name[2:]]=[]
for o in D.objects:
    if o.parent:M[o.parent.name[2:]].append(o)
for p in PLACED:                          # the old random turn pushed wide models into the wall: slide those clear
    if p.get('role') not in('deco','nightstand') or p['m']=='wall_clock':continue
    q=[loc(p['x'],p['z'],p['ry'],v.x+o.location.x,-(v.y+o.location.y)) for o in M[p['m']] for v in map(Vector,o.bound_box)];c,r=p['c'],p['r']
    for i,a,u,d in((0,'x',c,(1,0)),(1,'z',r,(0,1))):
        lo,hi=min(e[i] for e in q),max(e[i] for e in q)
        if at(c-d[0],r-d[1]) in'#L' and lo<u*2+.03:p[a]=round(p[a]+u*2+.03-lo,3)
        elif at(c+d[0],r+d[1]) in'#L' and hi>u*2+1.97:p[a]=round(p[a]-(hi-u*2-1.97),3)
def link(o):col.objects.link(o);return o
SL,BL=lv('steel_frame_shelves_01'),lv('wooden_bookshelf_worn');DT=.835;NT=max(lv('painted_wooden_nightstand'));CT=lv('tool_cart')
print('levels: shelves',SL,'bookshelf',BL,'desk',DT,'nightstand',NT,'cart',CT)
for p in PLACED:
    if p['m']=='steel_frame_shelves_01':
        rm=R[(p['c'],p['r'])]
        for i,y in enumerate(SL[:-1]):
            q=rnd.random()
            if rm=='pharm':
                if q<.85:put('bottles',p['x'],y,p['z'],p['ry']+(PI if rnd.random()<.5 else 0),1)
            elif q<.55:
                for lx in(-.24,.22):
                    if rnd.random()<.7:x,z=loc(p['x'],p['z'],p['ry'],lx,0);put('cardboard_box_01',x,y,z,p['ry']+jj(.3),.78)
            elif q<.75:x,z=loc(p['x'],p['z'],p['ry'],jj(.5),0);put('bleach_bottle',x,y,z,jj(6),1)
        if rnd.random()<.7:put('cardboard_box_01',p['x'],SL[-1],p['z'],p['ry']+jj(.4),.85)
    elif p['m']=='wooden_bookshelf_worn':
        for i,y in enumerate(BL[:-1]):
            if i!=2 or rnd.random()<.5:x,z=loc(p['x'],p['z'],p['ry'],0,.04);put(('books_a','books_b')[i%2],x,y,z,p['ry'],1)
    elif p['m']=='tool_cart' and rnd.random()<.9:put('bottles',p['x'],CT[0],p['z'],p['ry'],.75)
office=W(3)
# the keycard or a fuse can land up to .3 m from a desk's centre: small things stay at the desk ends
put('binder_notebook',51.75,DT,office+.1,.3);put('clipboard',54.2,DT,office,-.5);DESKL=[(W(25)-.72,office-.12,.7),(W(27)+.70,office-.1,-2.6)]
for x,z,ry in DESKL:put('desk_lamp',x,DT,z,ry)
def corner(c,r):                          # back corner of a bedside table, clear of its middle
    p=next(p for p in PLACED if p.get('role')=='nightstand' and (p['c'],p['r'])==(c,r));return loc(p['x'],p['z'],p['ry'],-.165,-.165)
NS1,NS2=corner(1,3),corner(9,14)
put('rug',W(26),0,W(4)-.3,0,1.35);put('telephone',46.03,1.45,W(3),PI/2);put('papers',W(26)+.9,0,W(4)+.9,.4)
put('oil_lamp',W(14)+.62,DT,W(8)-.05,.3);put('clipboard',W(14)-.62,DT,W(8)+.1,.3);put('oil_lamp',NS1[0],NT,NS1[1],0);put('oil_lamp',NS2[0],NT,NS2[1],0)
for c,r,z in WIN:
    d=DV[z];cell=[q for q in PLACED if q.get('c')==c and q.get('r')==r and q.get('role') in('deco','nightstand','cabinet')]
    if not any(q['m']!='wall_clock' for q in cell) and R[(c,r)]!='amb':put('radiator',W(c)+d[0]*.92,0,W(r)+d[1]*.92,math.atan2(-d[0],-d[1]))
for x,z,ry in((13.,14.02,0.),(33.,19.98,PI),(2.02,31.,PI/2),(47.,2.02,0.),(27.,34.02,0.)):put('notice_board_b' if x in(33.,47.) else 'notice_board',x,1.75 if x==47. else 1.97,z,ry)
for x,z,ry in((36.5,18.6,1),(20,15.5,2),(60,17,.5),(6,8.5,1),(36,8,3),(9,28,2),(25,26,.6),(44,28,1.2),(12,35.5,1),(47,35.6,2.2)):put('papers',x,0,z,ry)
for x,z,ry in((9.6,36,1),(23.2,35.3,2),(41,36.9,.4),(58,35,1.4),(62.5,23,.4),(51,30.6,2),(22.3,8.6,1),(61,15,2)):put('rubble',x,0,z,ry)
for c,r,ax in PASS:                       # double doors folded back inside the passage
    if at(c,r) in'XO':continue
    for s in(-1,1):
        far=1 if r in(6,) else -1
        if ax=='z':put('door_leaf',W(c)+s*.90,.01,W(r)+far*.93,far*PI/2+s*far*.02,1,'dress',c=c,r=r)
        else:put('door_leaf',W(c)-.93,.01,W(r)+s*.90,s*.02,1,'dress',c=c,r=r)
LAMP=[];SIGN=[]
def lamp(x,y,z,kind,g,ry=0,**k):LAMP.append(dict(x=round(x,3),y=round(y,3),z=round(z,3),kind=kind,g=g,ry=round(ry,4),**k))
b_=[v for o in M['desk_lamp'] for p in o.data.polygons if 'light' in o.data.materials[p.material_index].name for v in [np.array(p.center)*p.area,p.area]];BULB=[float(v) for v in sum(b_[::2])/sum(b_[1::2])]   # middle of the glass, model axes
for x,z,ry in DESKL:lx,lz=loc(x,z,ry,BULB[0],-BULB[1]);lamp(lx,DT+BULB[2]-.02,lz,'desk','A',ry)
lamp(W(14)+.62,DT+.20,W(8)-.05,'oil','A');lamp(NS1[0],NT+.20,NS1[1],'oil','A');lamp(NS2[0],NT+.20,NS2[1],'oil','A')
RED=[(9,2.62,14.0,0.),(25.,2.62,14.0,0.),(41.,2.62,14.0,0.),(57,2.62,14.0,0.),(13,2.62,34,0.),(33,2.62,34,0.),(57,2.62,34,0.),(50,2.6,27,PI/2),(66-2,2.6,25,-PI/2),(43,2.95,22,0.),(51,2.95,12,PI),(11,2.95,22,0.),(19,2.95,12,PI),(27,2.95,22,0.),(39,2.95,12,PI)]
for x,y,z,ry in RED:
    put('bulkhead',x,y,z,ry);a,b=loc(x,z,ry,0,.075);lamp(a,y,b,'red','B',ry)
TUBES=[(8.2,17,0,0),(25,17,0,1),(41,17,0,0),(57,17,0,0),(17,35,0,0),(33,35,0,0),(49,35,0,1),(57,26.2,0,0),(41,27,0,0),(9,27,0,1),(20,7,0,0),(25,27,0,1),(53,9.6,0,0),(61,35.4,0,0)]
for x,z,ry,dy in TUBES:put('strip_light',x,H,z,ry);lamp(x,H-.10,z,'tube','C',ry,**({'dying':True} if dy else {}))
def exitsign(x,y,z,ry,t,sub=None):
    put('exit_box',x,y,z,ry);a,b=loc(x,z,ry,0,.006);SIGN.append(dict(t=t,x=round(a,3),y=y,z=round(b,3),ry=round(ry,4),w=.68,h=.22,style='exit'));lamp(*(lambda q:(q[0],y-.05,q[1]))(loc(x,z,ry,0,.10)),'exit','A',ry)
exitsign(W(32)-1.10,2.80,W(17),-PI/2,'AMBULANCE BAY →');
exitsign(W(15)+3.5,2.82,W(17),-PI/2,'EXIT →');exitsign(W(4)+0,2.80,31.93,PI,'EXIT');exitsign(W(25),2.80,31.93,PI,'EXIT');exitsign(W(15),2.80,31.93,PI,'EXIT')
def sign(t,x,z,ry,sub=None,w=1.35,h=.27,y=2.70,style='room'):
    d=dict(t=t,x=x,y=y,z=round(z,3),ry=round(ry,4),w=w,h=h,style=style)
    if sub:d['sub']=sub
    SIGN.append(d)
for t,c in(('WARD A',3),('LINEN STORE',9),('WARD B',19),('MATRON',25)):sign(t,W(c),14.055,0.)
for t,c in(('CHANGING ROOM',5),('WARD C',13),('PHARMACY',21),('GENERATOR',28)):sign(t,W(c),19.945,PI)
for t,c in(('CHANGING ROOM',4),('WARD C',15),('GENERATOR',25)):sign(t,W(c),34.055,0.)
for t,sub,x,z,ry in(('QUIET PLEASE','Patients are sleeping',22.,14.015,0.),('WASH YOUR HANDS','Before and after every patient',35.,14.015,0.),('NIGHT STAFF','Lock the medicine cabinet at all times',46.,19.985,PI),('NO VISITORS','After 9 pm',4.,19.985,PI),('FIRE ACTION','Do not use the lift. Leave by the ambulance bay.',61.,14.015,0.),('NOTICE','Report all power faults to the porter',50.015,29.,PI/2),('KEEP CLEAR','Ambulance crews only',39.,34.015,0.)):sign(t,x,z,ry,sub,.46,.62,1.90,'poster')
WS=[]
for c,r,s in WIN:
    d=DV[s];WS.append(dict(x=W(c)+d[0]*1.,z=W(r)+d[1]*1.,nx=-d[0],nz=-d[1],w=1.2,y0=Z0,y1=Z1))
def layout():
    f=OUT+'layout.json';old=json.load(open(f)) if os.path.exists(f) else {}
    js=dict(H=H,lintel=LT,scale=old.get('scale',dict(A=3.,B=2.,C=4.)),probe=dict(nx=66,nz=40,ny=3,x0=.5,z0=.5,step=1,ys=[.3,1.3,2.5]),place=P,lamps=LAMP,windows=WS,signs=SIGN);json.dump(js,open(f,'w'),separators=(',',':'))
    print('layout',len(P),'placements',len(LAMP),'lamps',len(SIGN),'signs',os.path.getsize(f)//1024,'KB','DECO',sum(p.get('role') in('deco','nightstand') for p in P),'of',len(DECO))
if STAGE in('layout','all'):
    layout()
    for f in os.listdir(ROOT+'next/assets'):
        if f.startswith('t_') and f.endswith('.webp'):shutil.copy(ROOT+'next/assets/'+f,OUT+f)
if STAGE=='layout':sys.exit(0)
# ------------------------------------------------------------ shell
TX=['floor','tile','paint','ceil','raw','trim'];TS=[2.2,1.5,3.0,3.0,3.2,1.2];DN=dict(f=30,w=28,c=17,t=14)
bm=bmesh.new();uv=bm.loops.layers.uv.new('UVMap');ul=bm.loops.layers.uv.new('LM');cl=bm.loops.layers.float_color.new('Tint')
CHART=[];VC={}
def chart(w,h,k):CHART.append([max(w,.02),max(h,.02),DN[k]]);return len(CHART)-1
def face(pts,mi,ch,st,tint,smooth=None):
    """pts in game axes; st = chart coordinates in metres; tint = colour or colours"""
    key=lambda p:(ch if smooth is None else smooth,round(p[0],3),round(p[1],3),round(p[2],3));vs=[]
    for p in pts:
        k=key(p)
        if k not in VC:VC[k]=bm.verts.new((p[0],-p[2],p[1]))
        vs.append(VC[k])
    f=bm.faces.new(vs);f.material_index=mi;f.smooth=True;f.normal_update();n=f.normal;s=TS[mi]
    for i,l in enumerate(f.loops):
        x,y,z=l.vert.co;l[uv].uv=((x/s,y/s) if abs(n.z)>.7 else ((y/s,z/s) if abs(n.x)>.7 else (x/s,z/s)));l[ul].uv=(ch+0.,0);l[cl]=(*(tint[i] if isinstance(tint,list) else tint),1);LMC.append((ch,*st[i]))
LMC=[]
def grime(t,x,y,z,dirt,wallz=None):
    n=.5+.5*noise.noise(Vector((x*.31,y*.6,z*.31+7)));m=.5+.5*noise.noise(Vector((x*1.1+4,y*1.3,z*1.1)));k=1-dirt*(.34*n*n+.22*m)
    if wallz is not None:
        if y<.03:k*=1-.42*dirt
        elif y<.5:k*=1-.10*dirt
        if y>H-.05:k*=1-.30*dirt
    w=dirt*.10*n;return(max(0,min(1,t[0]*k)),max(0,min(1,t[1]*(k-w*.5))),max(0,min(1,t[2]*(k-w))))
def oriented(pts,st,n):
    a=Vector(pts[1])-Vector(pts[0]);b=Vector(pts[2])-Vector(pts[1])
    # winding is judged in Blender axes
    f=lambda v:Vector((v[0],-v[2],v[1]))
    if f(a).cross(f(b)).dot(f(n))<0:return pts[::-1],st[::-1]
    return pts,st
def seg(a,b,step=1.,extra=()):
    k=max(1,round((b-a)/step));v=[a+(b-a)*i/k for i in range(k+1)];return sorted({round(q,4) for q in [*v,*[e for e in extra if a<e<b]]})
def wall(ax,p,a,b,nrm,ops,pal,h0=0,h1=H,cap=True):
    """ax 'x': plane x=p running along z; ops (s,e,y0,y1)"""
    lo,lt,hi,ht,wz,dirt=pal[2],pal[3],pal[4],pal[5],pal[8],pal[9];ch=chart(b-a,h1-h0,'w');n=(nrm,0,0) if ax=='x' else (0,0,nrm)
    us=seg(a,b,1.,[q for o in ops for q in o[:2]]);ys=[y for y in sorted({h0,.45,wz,LT,h1,*[q for o in ops for q in o[2:]]}) if h0<=y<=h1]
    for u0,u1 in zip(us,us[1:]):
        for y0,y1 in zip(ys,ys[1:]):
            mu,my=(u0+u1)/2,(y0+y1)/2
            if any(o[0]<mu<o[1] and o[2]<my<o[3] for o in ops):continue
            st=[(u0,y0),(u1,y0),(u1,y1),(u0,y1)];pts=[(p,y,u) if ax=='x' else (u,y,p) for u,y in st];st=[(u-a,y-h0) for u,y in st];pts,st=oriented(pts,st,n);t=lt if my<wz else ht
            face(pts,lo if my<wz else hi,ch,st,[grime(t,*q,dirt,1) for q in pts])
def rect(pts,mi,k,t,n):
    """any flat rectangle given by four corners"""
    a=(Vector(pts[1])-Vector(pts[0])).length;b=(Vector(pts[2])-Vector(pts[1])).length;ch=chart(a,b,k);p,s=oriented(list(pts),[(0,0),(a,0),(a,b),(0,b)],n);face(p,mi,ch,s,t)
def bx(x0,y0,z0,x1,y1,z1,mi=5,t=(.62,.66,.62),skip=()):
    for nm,pts,n in(('w',[(x0,y0,z0),(x0,y0,z1),(x0,y1,z1),(x0,y1,z0)],(-1,0,0)),('e',[(x1,y0,z0),(x1,y0,z1),(x1,y1,z1),(x1,y1,z0)],(1,0,0)),('n',[(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0)],(0,0,-1)),('s',[(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)],(0,0,1)),('d',[(x0,y0,z0),(x1,y0,z0),(x1,y0,z1),(x0,y0,z1)],(0,-1,0)),('u',[(x0,y1,z0),(x1,y1,z0),(x1,y1,z1),(x0,y1,z1)],(0,1,0))):
        if nm not in skip:rect(pts,mi,'t',t,n)
def wbx(ax,p,nrm,u0,u1,y0,y1,d0,d1,mi=5,t=(.62,.66,.62),skip=()):
    q=sorted((p+nrm*d0,p+nrm*d1));bx(*((q[0],y0,u0,q[1],y1,u1) if ax=='x' else (u0,y0,q[0],u1,y1,q[1])),mi,t,skip)
HIGH=[]
def pipe(ax,p,y,a,b,r,mi=5,t=(.5,.5,.48),n=10):
    HIGH.append(('pipe',a,y-r,p-r,b,y+r,p+r) if ax=='z' else ('pipe',p-r,y-r,a,p+r,y+r,b));ch=[chart(b-a,2*PI*r/n,'t') for _ in range(n)];sm=('p',len(CHART));us=seg(a,b,4)
    for i in range(n):
        A,B_=[(math.cos(2*PI*q/n)*r,math.sin(2*PI*q/n)*r) for q in(i,i+1)];w=2*PI*r/n
        for u0,u1 in zip(us,us[1:]):
            f=lambda u,c:(u,y+c[1],p+c[0]) if ax=='z' else (p+c[0],y+c[1],u)
            pts=[f(u0,A),f(u1,A),f(u1,B_),f(u0,B_)];m=((A[0]+B_[0]),(A[1]+B_[1]));nn=(0,m[1],m[0]) if ax=='z' else (m[0],m[1],0);pts,st=oriented(pts,[(u0-a,0),(u1-a,0),(u1-a,w),(u0-a,w)],nn);face(pts,mi,ch[i],st,t,sm)
TR={'office':(.55,.34,.22),'gen':(.36,.36,.34),'linen':(.5,.47,.42),'amb':(.45,.45,.40)}
def tr(n):return TR.get(n,(.52,.64,.56))
def floor(x0,z0,x1,z1,mi,t,dirt):
    ch=chart(x1-x0,z1-z0,'f');xs,zs=seg(x0,x1),seg(z0,z1)
    for a,b in zip(xs,xs[1:]):
        for c,d in zip(zs,zs[1:]):
            st=[(a-x0,c-z0),(b-x0,c-z0),(b-x0,d-z0),(a-x0,d-z0)];p,s=oriented([(a,0,c),(b,0,c),(b,0,d),(a,0,d)],st,(0,1,0));face(p,mi,ch,s,[grime(t,*q,dirt*1.15) for q in p])
def ceil(x0,z0,x1,z1,y,mi,t,dirt):
    ch=chart(x1-x0,z1-z0,'c');xs,zs=seg(x0,x1,2),seg(z0,z1,2)
    for a,b in zip(xs,xs[1:]):
        for c,d in zip(zs,zs[1:]):
            st=[(a-x0,c-z0),(b-x0,c-z0),(b-x0,d-z0),(a-x0,d-z0)];p,s=oriented([(a,y,c),(b,y,c),(b,y,d),(a,y,d)],st,(0,-1,0));face(p,mi,ch,s,[grime(t,q[0],1.5,q[2],dirt) for q in p])
winset={(c,r,s) for c,r,s in WIN}
def strips(ax,p,a,b,nrm,ops,wz,t):
    for y0,y1,d in((0,.13,.022),(wz-.03,wz+.035,.026)):
        xs=[a]+[q for o in sorted(ops) if o[2]<y1 and o[3]>y0 for q in o[:2]]+[b]
        for s,e in zip(xs[::2],xs[1::2]):
            if e-s>.05:wbx(ax,p,nrm,s,e,y0,y1,0,d,5,t,('d',) if y0==0 else ())
for n,(c0,r0,c1,r1) in RECT.items():
    pal=PAL[n];X0,ZZ0,X1,ZZ1=c0*2,r0*2,c1*2+2,r1*2+2;floor(X0,ZZ0,X1,ZZ1,pal[0],pal[1],pal[9]);ceil(X0,ZZ0,X1,ZZ1,H,pal[6],pal[7],pal[9])
    for s,ax,lines,rng in(('n','z',range(r0,r1+1),range(c0,c1+1)),('s','z',range(r0,r1+1),range(c0,c1+1)),('w','x',range(c0,c1+1),range(r0,r1+1)),('e','x',range(c0,c1+1),range(r0,r1+1))):
        d=DV[s];nrm=-(d[0]+d[1])
        for L in lines:
            run=[];
            def flush():
                global run_
                if not run:return
                a=run[0][0]*2;b=run[-1][0]*2+2;p=(L*2+2) if nrm<0 else L*2;ops=[o for _,o in run if o];wall(ax,p,a,b,nrm,ops,pal);strips(ax,p,a,b,nrm,ops,pal[8],tr(n))
                for o in ops:
                    s_,e_,y0,y1=o;w,dd=(.11,.045)
                    for q in((s_-w,s_,max(0,y0-w) if y0 else 0,y1+w),(e_,e_+w,max(0,y0-w) if y0 else 0,y1+w),(s_,e_,y1,y1+w)):wbx(ax,p,nrm,*q,0,dd,5,tr(n))
                    if y0:wbx(ax,p,nrm,s_-.16,e_+.16,y0-.06,y0,-.02,.13,5,tr(n))
                run.clear()
            for k in rng:
                c,r=(k,L) if ax=='z' else (L,k);nb=(c+d[0],r+d[1]);ok=R.get((c,r))==n and at(c,r)!='L' and at(*nb)!='L' and R.get(nb) in(None,'pass')
                if not ok:flush();continue
                o=None
                if R.get(nb)=='pass':o=(k*2,k*2+2,0,LT)
                elif (c,r,s) in winset:o=(k*2+.4,k*2+1.6,Z0,Z1)
                run.append((k,o))
            flush()
# windows: deep reveal, bars, sill
for c,r,s in WIN:
    d=DV[s];ax='x' if d[0] else 'z';p=(W(c)+d[0]) if d[0] else (W(r)+d[1]);nrm=-(d[0]+d[1]);u=(W(r) if d[0] else W(c));a,b=u-.6,u+.6;q=p-nrm*.36;t=tr(R[(c,r)]);f=lambda v,y,w:(w,y,v) if ax=='x' else (v,y,w);A=(0,0,1) if ax=='x' else (1,0,0);N=lambda k:tuple(k*i for i in A)
    rect([f(a,Z0,p),f(a,Z0,q),f(a,Z1,q),f(a,Z1,p)],4,'w',(.6,.62,.58),N(1));rect([f(b,Z0,p),f(b,Z0,q),f(b,Z1,q),f(b,Z1,p)],4,'w',(.6,.62,.58),N(-1));rect([f(a,Z1,p),f(b,Z1,p),f(b,Z1,q),f(a,Z1,q)],4,'w',(.6,.62,.58),(0,-1,0));rect([f(a,Z0,p),f(b,Z0,p),f(b,Z0,q),f(a,Z0,q)],4,'w',(.5,.52,.48),(0,1,0))
    for k in(1,2):v=a+1.2*k/3;wbx(ax,p,nrm,v-.02,v+.02,Z0,Z1,-.30,-.25,5,t)
    for k in(1,2,3):y=Z0+(Z1-Z0)*k/4;wbx(ax,p,nrm,a,b,y-.016,y+.016,-.295,-.255,5,t)
    for k in range(1,8):v=a+1.2*k/8;wbx(ax,p,nrm,v-.008,v+.008,Z0,Z1,-.16,-.144,5,(.16,.15,.14))
# passages
for c,r,ax in PASS:
    x0,z0=c*2,r*2;x1,z1=x0+2,z0+2;pal=PAL['amb' if r>=16 else 'main'];pl=list(pal);pl[4]=pl[2];pl[5]=tuple(q*.94 for q in pl[3])
    floor(x0,z0,x1,z1,0 if at(c,r)!='X' else 4,tuple(q*.86 for q in pal[1]),.8);ceil(x0,z0,x1,z1,LT,4,(.62,.61,.56),.6)
    if ax=='z':
        wall('x',x0,z0,z1,1,[],pl,0,LT);wall('x',x1,z0,z1,-1,[],pl,0,LT);bx(x0,0,z0-.06,x1,.012,z0+.06,5,(.4,.4,.38),('d',));bx(x0,0,z1-.06,x1,.012,z1+.06,5,(.4,.4,.38),('d',))
    else:wall('z',z0,x0,x1,1,[],pl,0,LT);wall('z',z1,x0,x1,-1,[],pl,0,LT);bx(x0-.06,0,z0,x0+.06,.012,z1,5,(.4,.4,.38),('d',))
# lockers: a plastered block with the bank set into its front
for c,r,d in LK:
    n=R[(c,r)];pal=PAL[n];ry=math.atan2(*d);nr=d[0]+d[1];g=lambda lx,lz:loc(W(c),W(r),ry,lx,lz);ax='x' if d[0] else 'z';p=(W(c)+d[0]) if d[0] else (W(r)+d[1]);u=W(r) if d[0] else W(c);e=.03
    wall(ax,p,u-1-e,u+1+e,nr,[],pal,2.16,H);a,b=g(-1,1),g(1,1);a2,b2=g(-1,.36),g(1,.36);rect([(a[0],2.16,a[1]),(b[0],2.16,b[1]),(b2[0],2.16,b2[1]),(a2[0],2.16,a2[1])],5,'t',(.2,.2,.2),(0,-1,0))
    wbx(ax,p,nr,u-1.036,u-1.0,0,2.22,-.08,.012,5,tr(n));wbx(ax,p,nr,u+1.0,u+1.036,0,2.22,-.08,.012,5,tr(n));wbx(ax,p,nr,u-1.0,u+1.0,2.15,2.22,-.08,.012,5,tr(n))
    for sd in(-1,1):
        v=(d[1]*sd,0) if d[1] else (0,-d[0]*sd);v=(int(round(g(sd,0)[0]-W(c))),int(round(g(sd,0)[1]-W(r))));nb=(c+v[0],r+v[1])
        if at(*nb)!='#':
            if v[0]:wall('x',W(c)+v[0]*(1+e),W(r)-1,W(r)+1,v[0],[],pal);strips('x',W(c)+v[0]*(1+e),W(r)-1,W(r)+1,v[0],[],pal[8],tr(n))
            else:wall('z',W(r)+v[1]*(1+e),W(c)-1,W(c)+1,v[1],[],pal);strips('z',W(r)+v[1]*(1+e),W(c)-1,W(c)+1,v[1],[],pal[8],tr(n))
    b_=(c-d[0],r-d[1])
    if at(*b_)!='#':print('LOCKER BACK OPEN',c,r)
# ceilings: beams, pipes, a duct
for n,(c0,r0,c1,r1) in RECT.items():
    x0,z0,x1,z1=c0*2,r0*2,c1*2+2,r1*2+2;t=PAL[n][7];mi=PAL[n][6];bh=.24 if n in('main','amb') else .28
    stp=6 if n in('main','amb') else 4 if n in('gen','linen') else 5
    k=max(1,round((x1-x0)/stp))
    for i in range(1,k):
        x=x0+(x1-x0)*i/k
        if any(abs(l['x']-x)<.9 and z0<l['z']<z1 and l['kind']=='tube' for l in LAMP):x+=1.2
        HIGH.append(('beam',x-.11,H-bh,z0,x+.11,H,z1));bx(x-.11,H-bh,z0,x+.11,H,z1,mi,tuple(q*.86 for q in t),('u','n','s'))
pipe('z',15.0,2.92,2,64,.055,5,(.62,.62,.56));pipe('z',15.22,2.95,2,64,.035,5,(.55,.30,.18));pipe('z',36.9,2.90,2,64,.07,5,(.50,.46,.38));pipe('z',36.65,2.95,2,64,.035,5,(.55,.28,.16));pipe('z',34.45,3.0,2,64,.03,5,(.45,.45,.4))
HIGH.append(('duct',2,2.78,18.67,64,H,19.33));bx(2,2.78,18.7,64,3.14,19.3,5,(.42,.45,.42),('w','e'))
for x in range(5,64,6):bx(x-.03,2.75,18.67,x+.03,H,19.33,5,(.3,.32,.3),('u',));bx(x-.02,2.85,14.92,x+.02,H,15.30,5,(.3,.3,.28),('u',))
pipe('x',50.5,2.85,22,32,.09,5,(.42,.40,.36));pipe('x',50.8,2.95,22,32,.05,5,(.55,.28,.16));pipe('z',31.3,2.75,50,64,.06,5,(.45,.42,.38));pipe('x',13.5,2.95,2,12,.05,5,(.5,.46,.4))
for p in P:                               # nothing may cut a ceiling lamp
    if p['m'] in('curtain_a','curtain_b'):
        s_=math.cos(p['ry']);q=sorted((p['z']-.675*s_,p['z']+1.475*s_));HIGH.append(('curtain rail',p['x']-.09,2.28,q[0],p['x']+.09,H,q[1]))
for p in P:
    if p['m']!='strip_light':continue
    q=(p['x']-.66,H-.13,p['z']-.075,p['x']+.66,H-.001,p['z']+.075)
    for k in HIGH:
        if all(q[i]-.05<k[i+4] and k[i+1]<q[i+3]+.05 for i in range(3)):print('LAMP CUT',p['x'],p['z'],k)
print('charts',len(CHART),'faces',len(bm.faces))
# ---- pack the light map: shelves, tallest first; one density for each kind of surface
def pack(k):
    PAD=4;it=[];pos=[None]*len(CHART)
    for i,(w,h,dn) in enumerate(CHART):
        a,b=max(2,round(w*dn*k)),max(2,round(h*dn*k));rot=b>a
        if rot:a,b=b,a
        if a>Q-PAD:return None
        it.append((b,a,i,rot))
    it.sort(key=lambda q:(-q[0],-q[1]));sh=[];y=2
    for b,a,i,rot in it:
        for s in sh:
            if s[0]+a+2<=Q and b<=s[2]:pos[i]=(s[0],s[1],a,b,rot);s[0]+=a+PAD;break
        else:
            if y+b+2>Q:return None
            sh.append([2+a+PAD,y,b]);pos[i]=(2,y,a,b,rot);y+=b+PAD
    return pos
lo,hi=.3,1.6
for _ in range(11):
    m=(lo+hi)/2
    if pack(m):lo=m
    else:hi=m
POS=pack(lo);print('light map density: floor',round(30*lo,1),'wall',round(28*lo,1),'ceiling',round(17*lo,1),'texels per metre')
bm.faces.ensure_lookup_table();i=0
for f in bm.faces:
    for l in f.loops:
        ch,s,t=LMC[i];i+=1;w,h,_=CHART[ch];x,y,a,b,rot=POS[ch];s/=w;t/=h
        if rot:s,t=t,s
        l[ul].uv=((x+s*a)/Q,(y+t*b)/Q)
me=D.meshes.new('shell');bm.to_mesh(me);bm.free();SH=link(D.objects.new('SHELL',me));sc=C.scene
me.color_attributes.active_color=me.color_attributes['Tint'];me.color_attributes.render_color_index=0
SM=[]
for i,n in enumerate(TX):
    m=D.materials.new(n);m.use_nodes=True;nt=m.node_tree;p=nt.nodes['Principled BSDF'];im=D.images.load(OUT+f't_{n}_d.webp');t=nt.nodes.new('ShaderNodeTexImage');t.image=im;u=nt.nodes.new('ShaderNodeUVMap');u.uv_map='UVMap';nt.links.new(u.outputs[0],t.inputs[0])
    x=nt.nodes.new('ShaderNodeMix');x.data_type='RGBA';x.blend_type='MULTIPLY';x.inputs[0].default_value=1;v=nt.nodes.new('ShaderNodeVertexColor');v.layer_name='Tint';nt.links.new(t.outputs[0],x.inputs[6]);nt.links.new(v.outputs[0],x.inputs[7]);nt.links.new(x.outputs[2],p.inputs['Base Color']);p.inputs['Roughness'].default_value=.9;p.inputs['Specular IOR Level'].default_value=0;me.materials.append(m);SM.append(m)
def sel(os_):
    for o in C.selected_objects:o.select_set(False)
    for o in os_:o.select_set(True)
    C.view_layer.objects.active=os_[0]
if STAGE=='shell':
    layout();sel([SH])
    for m in SM:
        for n in list(m.node_tree.nodes):
            if n.type in('TEX_IMAGE','MIX','VERTEX_COLOR','UVMAP'):m.node_tree.nodes.remove(n)
    bpy.ops.export_scene.gltf(filepath=OUT+'shell.glb',export_format='GLB',use_selection=True,export_vertex_color='ACTIVE',export_active_vertex_color_when_no_material=True,export_animations=False,export_lights=False,export_cameras=False);print('shell.glb',os.path.getsize(OUT+'shell.glb')//1024,'KB',sum(len(p.vertices)-2 for p in me.polygons),'tris',round(time.time()-T0),'s');sys.exit(0)
SCALE=dict(A=3.,B=1.5,C=2.5)
if STAGE=='pack':
    ID=np.full((Q,Q),-1,'i4')
    for i,(x,y,a,b,_) in enumerate(POS):ID[y:y+b,x:x+a]=i
    def den(s,step,k):
        """edge-aware blur that never crosses from one surface to another"""
        lum=s.mean(-1);val=((lum>1e-5)&(ID>=0)).astype('f4');G=[.0625,.25,.375,.25,.0625];out=np.zeros_like(s);W_=np.zeros(lum.shape,'f4');acc=np.zeros_like(lum);aw=np.zeros_like(lum)
        for dy in(-1,0,1):
            for dx in(-1,0,1):q=np.roll(val,(dy,dx),(0,1))*(np.roll(ID,(dy,dx),(0,1))==ID);acc+=np.roll(lum,(dy,dx),(0,1))*q;aw+=q
        g=acc/np.maximum(aw,1e-6)
        for j,wy in enumerate(G):
            for i,wx in enumerate(G):
                d=((j-2)*step,(i-2)*step);gl=np.roll(g,d,(0,1));w=wy*wx*np.exp(-((gl-g)/(.008+k*g))**2/2)*np.roll(val,d,(0,1))*(np.roll(ID,d,(0,1))==ID);out+=np.roll(s,d,(0,1))*w[...,None];W_+=w
        return np.where((W_>1e-6)[...,None]&(val>0)[...,None],out/np.maximum(W_,1e-6)[...,None],s)
    for g in'ABC':
        a=np.load(WORK+f'hos_{g}.npy').astype('f4');s=np.sqrt(np.clip(a,0,None))
        for st,k in((1,.16),(2,.10),(4,.06),(1,.08)):s=den(s,st,k)
        for x,y,a_,b_,_ in POS:            # carry the edges into the padding, so filtering finds no black
            for o in(1,2):
                if x-o>=0:s[y:y+b_,x-o]=s[y:y+b_,x]
                if x+a_-1+o<Q:s[y:y+b_,x+a_-1+o]=s[y:y+b_,x+a_-1]
            for o in(1,2):
                x0,x1=max(0,x-2),min(Q,x+a_+2)
                if y-o>=0:s[y-o,x0:x1]=s[y,x0:x1]
                if y+b_-1+o<Q:s[y+b_-1+o,x0:x1]=s[y+b_-1,x0:x1]
        v=np.clip(s/SCALE[g]**.5,0,1);rng=np.random.default_rng(1);v=np.clip(np.floor(v*255+rng.uniform(0,1,v.shape[:2])[...,None])/255,0,1);im=D.images.new('o'+g,Q,Q,alpha=False);im.colorspace_settings.name='Non-Color';im.pixels.foreach_set(np.concatenate([v,np.ones((Q,Q,1))],2).astype('f4').ravel());im.filepath_raw=WORK+f'light_{g}.png';im.file_format='PNG';im.save()
        f=OUT+f'light_{g.lower()}.webp';subprocess.run([shutil.which('cwebp') or '/opt/homebrew/bin/cwebp','-quiet','-q','92','-m','6','-sharp_yuv',WORK+f'light_{g}.png','-o',f],check=True);print(f,os.path.getsize(f)//1024,'KB clipped',round(float((s.max(-1)**2>SCALE[g]).mean())*100,2),'%')
    z=np.load(WORK+'hos_probes.npz');ix=z['idx'];buf=[]
    for g in'ABC':
        E=np.zeros((3,40,66,3),'f4');K=np.zeros((3,40,66),bool);U=np.zeros_like(E);E[tuple(ix.T)]=z[g+'E'];U[tuple(ix.T)]=z[g+'D'];K[tuple(ix.T)]=True
        for it in range(8):                # cells in walls take the mean of their neighbours
            n=np.zeros(K.shape,'f4');e=np.zeros_like(E);u=np.zeros_like(E)
            for d in((1,0),(-1,0),(0,1),(0,-1)):
                k_=np.roll(K,d,(1,2)).astype('f4');n+=k_;e+=np.roll(E,d,(1,2))*k_[...,None];u+=np.roll(U,d,(1,2))*k_[...,None]
            m=~K&(n>0);E[m]=e[m]/n[m][:,None];U[m]=u[m]/n[m][:,None];K|=m
        for t in(np.sqrt(np.clip(E/SCALE[g],0,1)),U*.5+.5):
            q=np.full((3,40,66,4),255,'u1');q[...,:3]=np.round(np.clip(t,0,1)*255);buf.append(q.tobytes())
    open(OUT+'probes.bin','wb').write(b''.join(buf));f=OUT+'layout.json';j=json.load(open(f));j['scale']=SCALE;json.dump(j,open(f,'w'),separators=(',',':'));print('probes.bin',os.path.getsize(OUT+'probes.bin'),'bytes',round(time.time()-T0),'s');sys.exit(0)
# ------------------------------------------------------------ props and light
PROPS=[]
def place(p):
    A=Matrix.Translation((p['x'],-p['z'],p['y']))@Matrix.Rotation(p['ry'],4,'Z')@Matrix.Rotation(p.get('rz',0),4,Vector((0,-1,0)))@Matrix.Scale(p['s'],4)
    for o in M[p['m']]:
        q=link(D.objects.new(p['m'],o.data));q.matrix_world=A@Matrix.Translation(o.location);PROPS.append(q)
        if p['m'] in('strip_light','bulkhead','desk_lamp','oil_lamp','exit_box'):q.visible_shadow=False
for p in P:place(p)
VIEW=STAGE=='view'
if not VIEW:
    for m in D.materials:
        if m.node_tree and 'Principled BSDF' in m.node_tree.nodes and m not in SM:
            q=m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'];q.default_value=0
MOON=(.42,.60,1.0);COLD=(.74,1.0,.88);WARM=(1.0,.55,.24);REDC=(1,.045,.025);GREEN=(.10,1,.38);LG={'A':[],'B':[],'C':[]}
def light(g,kind,x,y,z,e,c,size=.1,rot=None,sz=None,spot=None):
    l=D.lights.new('l',kind);l.energy=e;l.color=c;o=link(D.objects.new('l',l));o.location=(x,-z,y);LG[g].append(o)
    if kind=='SUN':l.angle=math.radians(1.2)
    elif kind=='AREA':l.shape='RECTANGLE';l.size=size;l.size_y=sz or size
    else:l.shadow_soft_size=size
    if kind=='SPOT':l.spot_size=spot;l.spot_blend=.6
    if rot is not None:o.rotation_euler=Vector((rot[0],-rot[2],rot[1])).to_track_quat('-Z','Y').to_euler()
    return o
light('A','SUN',30,20,-20,7.5,MOON,rot=(-.34,-.80,1.))
for w_ in WS:
    k=50 if w_['nz']>0 else 36
    light('A','AREA',w_['x']-w_['nx']*.42,(Z0+Z1)/2,w_['z']-w_['nz']*.42,k,MOON,1.2,(w_['nx'],-.25,w_['nz']),1.6)
for l in LAMP:
    k=l['kind'];dy=.35 if l.get('dying') else 1;f=lambda d:loc(l['x'],l['z'],l['ry'],0,d)
    if k=='desk':a,b=loc(0,0,l['ry'],0,-.38);light('A','SPOT',l['x'],l['y'],l['z'],50,WARM,.04,(a,-1,b),spot=2.3);light('A','POINT',l['x'],l['y'],l['z'],5,WARM,.08)
    elif k=='oil':light('A','POINT',l['x'],l['y']+.05,l['z'],17,(1,.50,.18),.05)
    elif k=='exit':light('A','AREA',*(lambda q:(q[0],l['y'],q[1]))(f(.03)),9,GREEN,.6,(math.sin(l['ry']),-.35,math.cos(l['ry'])),.2)
    elif k=='red':light('B','POINT',*(lambda q:(q[0],l['y'],q[1]))(f(.10)),(72 if l['y']<2.7 else 34),REDC,.06)
    elif k=='tube':light('C','AREA',l['x'],l['y']-.05,l['z'],150*dy,COLD,1.24,(0,-1,0),.12);light('C','AREA',l['x'],l['y']-.05,l['z'],10*dy,COLD,1.2,(0,1,0),.1)
sc.render.engine='CYCLES';use_gpu(sc);cy=sc.cycles;cy.use_light_tree=False;cy.sample_clamp_indirect=2.;cy.max_bounces=6;cy.diffuse_bounces=5;cy.caustics_reflective=cy.caustics_refractive=False
w=D.worlds.new('w');sc.world=w;w.use_nodes=True;BG=w.node_tree.nodes['Background'];BG.inputs[0].default_value=(.10,.17,.34,1)
def lit(gs):
    for g in LG:
        for l in LG[g]:l.hide_render=g not in gs
    BG.inputs[1].default_value=.22 if 'A' in gs else 0
print('scene ready',round(time.time()-T0),'s',len(PROPS),'props',flush=True)
if VIEW and ARGS[1].startswith('L'):          # view LAB name: judge the baked maps themselves
    for m in SM:
        nt=m.node_tree;p=nt.nodes['Principled BSDF'];src=p.inputs['Base Color'].links[0].from_socket;tot=None
        for g in ARGS[1][1:]:
            t=nt.nodes.new('ShaderNodeTexImage');t.image=D.images.load(OUT+f'light_{g.lower()}.webp',check_existing=True);t.image.colorspace_settings.name='Non-Color';u=nt.nodes.new('ShaderNodeUVMap');u.uv_map='LM';nt.links.new(u.outputs[0],t.inputs[0]);q=nt.nodes.new('ShaderNodeVectorMath');q.operation='MULTIPLY';nt.links.new(t.outputs[0],q.inputs[0]);nt.links.new(t.outputs[0],q.inputs[1]);r_=nt.nodes.new('ShaderNodeVectorMath');r_.operation='SCALE';r_.inputs['Scale'].default_value=SCALE[g];nt.links.new(q.outputs[0],r_.inputs[0]);o=r_.outputs[0]
            if tot:z=nt.nodes.new('ShaderNodeVectorMath');nt.links.new(tot,z.inputs[0]);nt.links.new(o,z.inputs[1]);o=z.outputs[0]
            tot=o
        x=nt.nodes.new('ShaderNodeVectorMath');x.operation='MULTIPLY';nt.links.new(src,x.inputs[0]);nt.links.new(tot,x.inputs[1]);e=nt.nodes.new('ShaderNodeEmission');nt.links.new(x.outputs[0],e.inputs[0]);nt.links.new(e.outputs[0],nt.nodes['Material Output'].inputs[0])
if VIEW:
    for m in D.materials:                # models that carry their colour in the vertices
        if m.name in('dressing','plasterdust') and m.node_tree:nt=m.node_tree;v=nt.nodes.new('ShaderNodeVertexColor');v.layer_name='AO';nt.links.new(v.outputs[0],nt.nodes['Principled BSDF'].inputs['Base Color'])
if STAGE=='bake':
    g=ARGS[1];spp=int(ARGS[2]);im=D.images.new('LM',Q,Q,float_buffer=True,alpha=False);im.colorspace_settings.name='Non-Color'
    for m in SM:n=m.node_tree.nodes.new('ShaderNodeTexImage');n.image=im;m.node_tree.nodes.active=n
    me.uv_layers.active=me.uv_layers['LM'];me.uv_layers['UVMap'].active_render=True
    lit(g);cy.samples=spp;cy.use_denoising=False;cy.use_adaptive_sampling=False;sc.render.bake.margin=2;sc.render.bake.margin_type='EXTEND';sel([SH]);t=time.time();bpy.ops.object.bake(type='DIFFUSE',pass_filter={'DIRECT','INDIRECT'},target='IMAGE_TEXTURES')
    a=np.empty(Q*Q*4,'f4');im.pixels.foreach_get(a);a=a.reshape(Q,Q,4)[:,:,:3];np.save(WORK+f'hos_{g}.npy',a.astype('f2'));v=a.max(-1);v=v[v>0];print('BAKED',g,round(time.time()-t),'s, percentiles',np.percentile(v,[5,50,95,99,99.7,99.97]).round(3),flush=True)
elif STAGE=='probes':
    ys=[.3,1.3,2.5];PR=[]
    for iy,y in enumerate(ys):
        for iz in range(40):
            for ix in range(66):
                n=R.get((ix//2,iz//2))
                if n and at(ix//2,iz//2)!='L' and not(n=='pass' and y>LT):PR.append((iy,iz,ix))
    b=bmesh.new()
    for iy,iz,ix in PR:bmesh.ops.create_icosphere(b,subdivisions=1,radius=.05,matrix=Matrix.Translation((ix+.5,-(iz+.5),ys[iy])))
    mp=D.meshes.new('probes');b.to_mesh(mp);b.free();PB=link(D.objects.new('probes',mp));gm=D.materials.new('g');mp.materials.append(gm);PB.visible_shadow=False;PB.visible_diffuse=False
    for o in PROPS:o.hide_render=True
    ca=mp.color_attributes.new('L','FLOAT_COLOR','POINT');mp.color_attributes.active_color=ca;k=len(mp.vertices)//len(PR);co=np.empty(len(mp.vertices)*3,'f4');mp.vertices.foreach_get('co',co);co=co.reshape(len(PR),k,3);nn=co-co.mean(1,keepdims=True);nn/=np.linalg.norm(nn,axis=2,keepdims=True);res={}
    cy.use_denoising=False;cy.use_adaptive_sampling=False
    for g in'ABC':
        lit(g);cy.samples=int(ARGS[1]);sel([PB]);bpy.ops.object.bake(type='DIFFUSE',pass_filter={'DIRECT','INDIRECT'},target='VERTEX_COLORS');v=np.empty(len(mp.vertices)*4,'f4');mp.color_attributes['L'].data.foreach_get('color',v);v=v.reshape(len(PR),k,4)[:,:,:3]
        E=v.mean(1);lum=v@np.array([.3,.5,.2],'f4');dr=(nn*lum[...,None]).sum(1)/np.maximum(lum.sum(1),1e-6)[:,None]*1.5;dr=np.stack([dr[:,0],dr[:,2],-dr[:,1]],1);L=np.linalg.norm(dr,axis=1,keepdims=True);dr=dr/np.maximum(L,1e-6)*np.clip(L,0,1);res[g+'E']=E;res[g+'D']=dr;print('PROBES',g,len(PR),E.max(0).round(2),round(time.time()-T0),'s',flush=True)
    np.savez(WORK+'hos_probes.npz',idx=np.array(PR),**res)
elif STAGE=='view':
    CAM=dict(main_w=(3,1.6,17.6,20,1.3,16.5),main_e=(44,1.6,18,62,1.3,16),main_mid=(33,1.6,15,26,1.0,17.8),wardA=(10.8,1.6,11,4,.8,4),wardA2=(3,1.6,2.8,10,.8,9),linen=(27.3,1.6,8.6,17,1,3),wardB=(43,1.6,10.8,34,.8,3),office=(48.6,1.6,11.2,56,.9,4.5),office2=(63,1.6,10,50,1.2,3),change=(15,1.6,30.8,4,1,23),wardC=(31,1.6,30.8,21,.7,24),pharm=(47,1.6,30.5,36,1.1,23),gen=(51,1.6,23,58,.9,26),gen2=(61,1.6,31,54,1,24),amb_e=(42,1.6,36,64,1.5,35),amb_w=(26,1.6,35,3,1.2,36),fuse=(57,1.5,22.6,57,1.0,25),c_gate=(49.6,1.6,17,51,1.4,13),c_shut=(60.5,1.6,34.6,64,1.4,35),c_lock=(37,1.6,27,33,1.1,29),c_desk=(52.6,1.6,9.2,53.5,.8,6.6),c_shelf=(37.6,1.6,25,37.6,1,22),c_door=(8.6,1.6,16.6,6.6,1.3,13),c_bed=(7.2,1.4,6.6,5,.6,4.6),c_cab=(45.0,1.6,25,47,1.1,22.6),c_back=(31,1.6,15.2,28.6,.8,17.4),n_board=(13.3,1.8,15.4,13,1.95,14),n_boardb=(47.3,1.8,3.4,47,1.95,2),n_post=(23,1.7,15.6,22,1.75,14),n_lamp=(51.6,1.6,8.3,50.4,1.1,6.8),n_lamp2=(54.6,1.6,8.3,55.8,1.1,7),n_desk=(53,1.7,8.4,53,.8,6.9),n_lock=(37.3,1.6,29.7,35.9,1.75,29),n_rub=(20.9,1.5,10.4,22.3,0,8.6),n_fback=(55.6,1.6,27.6,57,1.1,24.6),n_fside=(59.2,1.6,24.1,57,1.1,24.5),n_ffront=(56.2,1.6,22.6,57,1.1,24.4),n_tube=(12.5,1.6,17,8.2,3,17),n_night=(4.2,1.4,8,2.3,.7,7))
    cam=link(D.objects.new('c',D.cameras.new('c')));sc.camera=cam;cam.data.angle=math.radians(78);cam.data.clip_start=.02;sc.render.resolution_x=640;sc.render.resolution_y=360;cy.samples=64;cy.use_denoising=True;sc.view_settings.view_transform='AgX';sc.view_settings.exposure=2.2;cy.max_bounces=4
    st=ARGS[1];nm=ARGS[2:] or list(CAM)
    for n in nm:
        a=CAM[n];cam.location=(a[0],-a[2],a[1]);cam.rotation_euler=(Vector((a[3],-a[5],a[4]))-cam.location).to_track_quat('-Z','Y').to_euler()
        lit(st if st[0]!='L' else st[1:]);sc.render.filepath=WORK+f'v_{n}_{st}.png';sc.render.image_settings.file_format='PNG';bpy.ops.render.render(write_still=True)
    print('VIEWS',round(time.time()-T0),'s')
