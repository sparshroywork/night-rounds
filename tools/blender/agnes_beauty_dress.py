"""blender -b --factory-startup -P tools/blender/agnes_beauty_dress.py : pinned hair, clean cap and pressed uniform for the calm Sister
Agnes of the title page. Writes assets/hd/beauty_body.bin (a glb, gzipped). Run agnes_beauty.py first. Everything here is built from numbers."""
import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import bpy,math,json,struct,time,numpy as np
from mathutils import Vector,noise
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
from agnes_beauty_head import surf,THM,m3,ss,mix,mono
HD=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','assets','hd'))+'/';D=bpy.data;T0=time.time();rng=np.random.default_rng(5);U=lambda a,b:float(rng.uniform(a,b))
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=HD+'nurse.glb')
body=D.objects['OldLady'];rig=D.objects['Nurse'];WM=rig.matrix_world;bp=lambda n:WM@rig.data.bones[n].head_local
b_=open(HD+'nurse.glb','rb').read();n_=struct.unpack('<I',b_[12:16])[0];js_=json.loads(b_[20:20+n_]);JN=[js_['nodes'][i]['name'] for i in js_['skins'][0]['joints']];JI={n:i for i,n in enumerate(JN)}
gi={g.index:g.name for g in body.vertex_groups};BV=[body.matrix_world@v.co for v in body.data.vertices];BWt=[{gi[g.group]:g.weight for g in v.groups if g.weight>.01} for v in body.data.vertices]
ARM=('upper_arm','forearm','hand','f_','thumb');isarm=[sum(w for n,w in q.items() if n.startswith(ARM))>.5 for q in BWt];TT=BVHTree.FromPolygons(BV,[tuple(p.vertices) for p in body.data.polygons if not any(isarm[i] for i in p.vertices)])
kt=KDTree(len(BV));[kt.insert(v,i) for i,v in enumerate(BV) if not isarm[i]];kt.balance()
class M:
    def __init__(s):s.v=[];s.f=[];s.uv=[];s.c=[];s.w=[];s.g=[]
    def grid(s,P,uv=None,c=1.,w=None,wrap=False,flip=False,inner=False):
        P=np.asarray(P,float);n,m=P.shape[:2];o=len(s.v);s.g.append((len(s.f),(n-1)*(m if wrap else m-1),P.reshape(-1,3).mean(0) if wrap else None,inner));s.v+=list(P.reshape(-1,3));s.uv+=list(np.zeros((n*m,2)) if uv is None else np.broadcast_to(uv,(n,m,2)).reshape(-1,2));c=np.asarray(c,float);c=np.broadcast_to(c if c.ndim==3 else np.broadcast_to(c,(n,m))[...,None]*np.array([1,1,1,0])+np.array([0,0,0,1]),(n,m,4));s.c+=list(c.reshape(-1,4));s.w+=[w(p) for p in P.reshape(-1,3)] if w else [None]*(n*m)
        for i in range(n-1):
            for k in range(m if wrap else m-1):
                a,b=o+i*m+k,o+i*m+(k+1)%m;q=(a,b,b+m,a+m);s.f.append(q[::-1] if flip else q)
        return o
# ================================================================== hair
CEN=Vector((0,-.09,1.50))
tt=np.linspace(-THM,THM,150);zz=np.linspace(-150,95,120);A_,B_=np.meshgrid(tt,zz);HP=m3(surf(A_,B_)).reshape(-1,3);ii=np.arange(120*150).reshape(120,150);HF=np.stack([ii[:-1,:-1],ii[:-1,1:],ii[1:,1:],ii[1:,:-1]],-1).reshape(-1,4).tolist()
th_,ph_=np.meshgrid(np.linspace(0,2*np.pi,60),np.linspace(-.5*np.pi,.5*np.pi,34));EP=np.stack([.0695*np.cos(ph_)*np.sin(th_),-.111-.0935*np.cos(ph_)*np.cos(th_),1.510+.094*np.sin(ph_)],-1).reshape(-1,3);jj=np.arange(34*60).reshape(34,60);EF=np.stack([jj[:-1,:-1],jj[:-1,1:],jj[1:,1:],jj[1:,:-1]],-1).reshape(-1,4)+len(HP)
HB=BVHTree.FromPolygons([Vector(p) for p in np.r_[HP,EP]],HF+EF.tolist())
def dirv(a,e):a,e=math.radians(a),math.radians(e);return Vector((math.sin(a)*math.cos(e),-math.cos(a)*math.cos(e),math.sin(e)))
NA,NE=90,60;RS=np.zeros((NA,NE))
for i in range(NA):
    for j in range(NE):
        d=dirv(i*4,-60+150*j/(NE-1));h=HB.ray_cast(CEN+d*.3,-d);RS[i,j]=(h[0]-CEN).length if h[0] else .06
for _ in range(2):q=np.pad(RS,((0,0),(1,1)),'edge');bk=ss(48,70,np.abs((np.arange(NA)*4+180)%360-180))[:,None];RS=RS*(1-bk)+bk*(np.roll(RS,1,0)+np.roll(RS,-1,0)+2*RS+q[:,:-2]+q[:,2:])/6
def skull(a,e):
    x=(a%360)/4;y=min(max((e+60)/150*(NE-1),0),NE-1.001);i=int(x);j=int(y);u=x-i;v=y-j;i%=NA;k=(i+1)%NA;return (RS[i,j]*(1-u)+RS[k,j]*u)*(1-v)+(RS[i,j+1]*(1-u)+RS[k,j+1]*u)*v
# how the hair runs: parted on her right, swept over and falling in soft waves, turned under at the nape. Five ways from the brow to the
# back, on each side: azimuth, height, stand-off in mm
GL=[[(-20,28,2.),(-7,31,9.),(9,30,13.),(26,24.5,13.),(40,14,11.),(48.5,1,9.),(53,-14,8.),(55,-35,8),(58,-51,9)],
    [(-20,38,4.),(-4,42,12.),(16,41,16.),(36,33,16.),(52,20,15.),(62,5,13.),(69,-12,12.),(75,-35,16),(82,-51,20)],
    [(-20,52,6.),(0,58,14.),(28,54,16.),(52,42,17.),(70,26,16.),(82,8,15.),(90,-11,14.),(97,-35,16),(104,-51,20)],
    [(-20,68,7.),(20,76,13.),(60,66,15.),(84,48,16.),(98,28,16.),(108,9,15.),(116,-10,14.),(123,-35,16),(129,-51,20)],
    [(0,88,8.),(100,84,12.),(135,70,14.),(146,50,15.),(152,30,15.),(157,10,14.),(161,-10,13.),(166,-35,15),(172,-51,19)]]
GR=[[(-21,28,2.),(-28,26.5,7.),(-36,21,9.),(-43,13,9.),(-48,2.5,8.),(-51.5,-9,7.),(-54.5,-20,8.),(-55,-36,8),(-58,-51,9)],
    [(-21,38,4.),(-33,36,10.),(-45,29,13.),(-55,18,13.),(-63,5,12.),(-69,-9,12.),(-74,-22,13.),(-79,-36,16),(-84,-51,20)],
    [(-21,52,6.),(-42,50,13.),(-60,40,15.),(-73,26,16.),(-83,10,15.),(-90,-6,14.),(-96,-20,14.),(-101,-36,17),(-106,-51,20)],
    [(-21,68,7.),(-58,66,13.),(-82,53,15.),(-96,36,16.),(-106,17,15.),(-113,0,14.),(-119,-16,14.),(-125,-36,16),(-131,-51,20)],
    [(-1,88,8.),(-100,84,12.),(-134,70,14.),(-146,50,15.),(-152,30,15.),(-157,10,14.),(-161,-10,13.),(-166,-35,15),(-172,-51,19)]]
GG={1:np.array(GL,float),-1:np.array(GR,float)};nt=9
def cat(P,x):
    x=np.clip(x,0,len(P)-1.0001);i=int(x);u=x-i;p=lambda k:P[min(max(k,0),len(P)-1)];a,b,c,d=p(i-1),p(i),p(i+1),p(i+2);return .5*((2*b)+(c-a)*u+(2*a-5*b+4*c-d)*u*u+(3*b-a-3*c+d)*u**3)
def hang(a,e):                                                # below the ears the hair hangs free of the neck
    return skull(a,e) if e>-14 else skull(a,-14)*math.cos(math.radians(14))/math.cos(math.radians(e))
def phase(s,t,side):return 2*np.pi*((2.55 if side>0 else 2.3)*t+.10*s)+(.35 if side>0 else 1.1)
def flat(s,t,side,off=0.):
    r=np.array([cat(GG[side][k],t*(nt-1)) for k in range(5)]);a,e,o=cat(r,s*4);k=float(ss(.14,.42,t)*mix(1.,.6,float(ss(.5,1,s))));ph=phase(s,t,side)
    a+=side*6.5*math.sin(ph)*k*float(ss(20,-5,e)*.8+.2);e+=2.6*math.sin(ph)*k*float(ss(0,30,e));o+=(4.8+5.2*float(ss(15,-10,e)))*math.cos(ph)*k+off
    return np.array(CEN+dirv(a,e)*(hang(a,e)+o/1e3))
RT,RR=.86,.0175                                               # from here on the ends turn under, round a roll this thick
def path(s,t,side,off=0.,turn=3.3):
    """a point on the hair and the way out of it"""
    if t<=RT:p=flat(s,t/RT,side,off);return p,out(p)
    p=flat(s,1.,side,off);q=flat(s,.97,side,off);d=p-q;d/=np.linalg.norm(d);o=np.array([p[0],p[1]+.09,0]);o/=np.linalg.norm(o);o-=d*o.dot(d);o/=np.linalg.norm(o)
    a=(t-RT)/(1-RT)*turn;r=(RR+off/1e3)*(1-.28*a/turn);return p-o*(RR+off/1e3)+o*r*math.cos(a)+d*r*math.sin(a),o*math.cos(a)+d*math.sin(a)
H=M();UN=M();HN=[]
def out(p):v=np.array([p[0],p[1]+.09,(p[2]-1.50)*.8*(1 if p[2]>1.5 else .3)]);return v/np.linalg.norm(v)
def card(Q,w0,w1,col,shade,kind=0,bul=.16,v0=0.,v1=.62,twist=0.,rows=3,taper=0.):
    P=np.asarray([q[0] for q in Q]);O=[q[1] for q in Q];n=len(P)-1;u0,u1=col/8+.004,(col+1)/8-.004
    if rng.random()<.5:u0,u1=u1,u0
    sh=np.broadcast_to(shade,(n+1,));G=np.empty((n+1,rows,3));uv=np.empty((n+1,rows,2));c=np.empty((n+1,rows,4))
    for i in range(n+1):
        t=P[min(n,i+1)]-P[max(0,i-1)];t/=np.linalg.norm(t)+1e-9;o=O[i];s=np.cross(t,o);s/=np.linalg.norm(s)+1e-9;o=np.cross(s,t);f=i/n;a=twist*(f-.5);s,o=s*math.cos(a)+o*math.sin(a),o*math.cos(a)-s*math.sin(a);w=mix(w0,w1,f)*(1-taper*ss(.75,1.,f))*.5
        for r in range(rows):x=r/(rows-1)*2-1;G[i,r]=P[i]+s*x*w+o*(1-x*x)*w*bul;uv[i,r]=(mix(u0,u1,r/(rows-1)),1-mix(v0,v1,f));c[i,r]=(sh[i],f,kind,1);k=o+s*x*.45;HN.append(k/np.linalg.norm(k))
    H.grid(G,uv,c)
val=lambda s,t,side:mix(1.,.46+.54*math.cos(phase(s,min(t/RT,1),side)),float(ss(.14,.42,t))*.88)     # the hollows of the waves lie in shade
for side in(1,-1):
    ns,ntt=26,40;G=np.array([[path(.05+.95*i/(ns-1),j/(ntt-1),side,-3.2 if i>1 else -4.5)[0] for j in range(ntt)] for i in range(ns)]);UN.grid(G,np.stack(np.meshgrid(np.linspace(0,1,ntt),np.linspace(0,1,ns)),-1),.35)
    for lay,(cnt,off,w,sh) in enumerate([(58,-1.8,.017,.42),(60,-.3,.014,.70),(56,1.0,.010,1.)]):
        for i in range(cnt):
            s=((i+U(.1,.9))/cnt)**1.35;t0=U(0,.02) if lay<2 else U(0,.12);t1=U(.95,1.) if lay<2 else U(.86,1.);ds=U(-.022,.022);n=24;of=off+U(-.6,.6);k_=sh*U(.75,1.1);br=U(-.5,.5)
            T_=[mix(t0,t1,t) for t in np.linspace(0,1,n)];SS=[float(np.clip(s+ds*math.sin(t*3+br*4),0,1)) for t in T_]
            card([path(a,t,side,of*float(ss(0,.05,a+.02))+br*math.sin(t*7+i)) for a,t in zip(SS,T_)],w*U(.8,1.15),w*U(.75,1.05),int(rng.integers(0,3)) if lay<2 else int(rng.integers(3,5)),[min(1,k_*val(a,t,side)) for a,t in zip(SS,T_)],0,.13,U(0,.05),U(.5,.62),U(-.22,.22))
    for i in range(70):                                       # single hairs lying over the waves
        s=U(.0,1.)**1.5*.85;t0=U(0,.5);n=16;l=U(.3,.5);b_1=U(-.03,.03);card([path(float(np.clip(s+b_1*math.sin(t*3),0,1)),mix(t0,min(1,t0+l),t),side,1.6+2.2*math.sin(t*3.1)) for t in np.linspace(0,1,n)],.0055,.004,6,[U(.7,1)*val(s,mix(t0,min(1,t0+l),t),side) for t in np.linspace(0,1,n)],.25,0,0,.9,0,2)
# the hairline: roots in the skin of the brow and temple, lifting into the sweep
def hz(x):return float(np.interp(abs(x),[0,18,32,44,52,58,64],[63,62,57,45,28,8,-14]))
def skin(x,z):
    lo,hi=0,1.5
    for _ in range(26):
        m=(lo+hi)/2;lo,hi=(m,hi) if surf(np.array([m]),np.array([z]))[0][0]<abs(x) else (lo,m)
    p=m3(surf(np.array([lo*(1 if x>0 else -1)]),np.array([z])))[0];return p
XP=-36.                                                       # where the parting meets the brow
for i in range(330):
    x=U(-62,62);side=1 if x>XP else -1;z=hz(x)+U(-2.5,3.5);p0=skin(x,z);o0=out(p0)
    s=U(.0,.09);D=[(np.linalg.norm(path(s,t,side)[0]-p0),t) for t in np.linspace(.02,.62,26)];t0=min(D)[1];t1=min(.98,t0+U(.16,.30));m=[path(s,t,side,U(-.5,1.5)) for t in(mix(t0,t1,.45),t1)]
    P=[((1-k)**2*p0+2*k*(1-k)*(m[0][0]*.55+p0*.45+o0*.002)+k*k*m[1][0]) for k in np.linspace(0,1,9)];card([(p,out(p)) for p in P],U(.0016,.003),U(.007,.011),int(rng.integers(3,7)),[mix(.5,1.,k)*U(.8,1) for k in np.linspace(0,1,9)],.25,.05,.0,.7,0,2)
for i in range(46):                                           # fine loose hairs at the brow, temple and cheek
    x=U(-60,60);side=1 if x>XP else -1
    if i<20:p=skin(x,hz(x)-U(0,3));o=out(p);d=np.array([side*U(.4,1.),-.25,U(-.5,.5)])
    else:side=1 if i%2 else -1;s,t=U(0,.12),U(.35,.8);p=path(s,t,side,1.)[0];q=path(s,t+.03,side,1.)[0];o=out(p);d=(q-p)/np.linalg.norm(q-p)+np.array([-side*U(0,.35),-.2,0])
    d/=np.linalg.norm(d);L=U(.012,.026) if i<20 else U(.022,.045);P=[(p,o)];c=np.array([side*U(-.05,.12),0,-U(.04,.16)])
    for k in range(9):d=d+c;d/=np.linalg.norm(d);p=p+d*L/9;P.append((p,out(p)))
    card(P,.0026,.0014,7,U(.7,1),.5,0,0,.95,0,2)
for i in range(22):                                           # and a few over the crown
    side=1 if i%2 else -1;s,t=U(.1,.7),U(.2,.8);p,o=path(s,t,side,1.5);q=path(s,t+.04,side,1.5)[0];d=q-p;d/=np.linalg.norm(d);d=d+o*U(.1,.35);P=[(p,o)];c=-o*U(.05,.12)
    for k in range(8):d=d+c;d/=np.linalg.norm(d);p=p+d*U(.018,.04)/8;P.append((p,out(p)))
    card(P,.0026,.0014,7,U(.6,1),.5,0,0,.95,0,2)
# ================================================================== cap: the same one, straight and clean
CP=M();RD=M();n=44;rows=[0,.006,.012,.026,.042,.056,.061];cv=[]
for i in range(n+1):
    th=mix(-90,90,i/n);tr=math.radians(th);bx,by=.066*math.sin(tr),-.090-.048*math.cos(tr)+.022;R_=[]
    for h in rows:fl=1+h*1.7+.03*math.cos(tr);R_.append((bx*fl,(by+.09)*fl-.106,1.590+h*(.92+.16*math.cos(tr)**2)))
    top=np.array(R_[-1]);en=np.array([.050*math.sin(tr),.012+.012*math.cos(tr),1.606]);
    for j in range(1,9):f=j/8;q=mix(top,en,f);q[2]=mix(top[2],en[2],f**1.5)+.006*math.sin(f*3.1)-.002*ss(0,.1,f);R_.append(tuple(q))
    cv.append(R_)
cv=np.array(cv)
for i in range(n+1):                                          # sits down into the hair
    for j,k in((0,1.),(1,.8),(2,.5),(3,.2)):
        v=Vector(cv[i,j]);d=v-CEN;a=math.degrees(math.atan2(d.x,-d.y));e=math.degrees(math.asin(d.z/d.length));t=np.array(CEN+dirv(a,e)*(skull(a,e)+.0125+rows[j]*.9));cv[i,j]=mix(cv[i,j],t,k)
CP.grid(cv,None,1.)
i0=cv-np.array([0,0,0]);inn=cv.copy();inn[:,:,1]+=.0016;inn[:,:,0]*=.975;CP.grid(inn[:,:8],None,.6,inner=True)
def band(i,j):                                                # a point on the front of the cap: i across, j up
    x=np.clip(i,0,n-1e-4);a=int(x);u=x-a;y=np.clip(j,0,len(rows)-1.0001);b=int(y);v=y-b;return (cv[a,b]*(1-u)+cv[a+1,b]*u)*(1-v)+(cv[a,b+1]*(1-u)+cv[a+1,b+1]*u)*v
zr=np.array([band(n/2,j)[2] for j in range(len(rows))]);jz=lambda z:np.interp(z,zr,range(len(rows)));zc=mix(zr[0],zr[-1],.56);xs=np.array([band(i,3.5)[0] for i in range(n+1)]);ixx=lambda x:np.interp(x,xs,range(n+1))
for hw,hh in((.0036,.0128),(.0128,.0036)):
    G=np.array([[band(ixx(x),jz(zc+z))+np.array([0,-.0008-(.0002 if hw>hh else 0),0]) for x in np.linspace(-hw,hw,7)] for z in np.linspace(-hh,hh,7)]);RD.grid(G,None,1.)
# ================================================================== uniform
DR,WH,MT=M(),M(),M()
SECZ=[1.40,1.37,1.34,1.31,1.28,1.25,1.22,1.19,1.16,1.13,1.10,1.07,1.04,1.01,.98,.95,.92,.80,.60,.40,.20,.05]
ang=np.arange(0,181,20.)
TB=np.array([[62,60,56,52,48,46,46,48,50,52],[70,68,64,62,60,58,58,58,58,58],[75,75,77,85,97,96,86,74,64,60],[82,84,92,113,140,142,116,92,78,72],[92,95,104,126,160,160,130,104,87,82],[101,104,114,133,164,164,137,113,98,92],[109,112,121,136,152,154,137,118,104,99],[112,115,124,136,144,146,133,118,107,103],[110,113,122,132,139,139,128,116,107,104],[104,106,114,123,131,131,122,112,106,103],[97,99,105,112,120,122,117,110,105,103],[93,95,100,106,115,119,116,109,105,103],[94,96,101,108,117,123,120,112,106,104],[98,100,107,115,125,131,127,118,111,108],[104,107,115,126,138,144,138,126,117,114],[114,118,128,140,153,158,152,139,128,125],[126,131,142,155,168,173,167,152,141,137],[150,158,170,184,196,200,194,178,166,160],[180,188,200,212,222,226,220,206,194,188],[205,212,222,234,242,246,240,228,218,212],[226,232,242,252,260,264,258,248,238,232],[238,244,254,264,272,276,270,260,250,244]],float)
SZ=np.array(SECZ[::-1])
def trunk(a,z,o=0.):                                          # a in degrees from straight ahead, o stand-off in m
    A=abs((a+180)%360-180);row=np.array([np.interp(z,SZ,TB[::-1,k]) for k in range(10)]);x=A/20;i=min(int(x),8);u=x-i;p=lambda k:row[abs(k) if k<=9 else 18-k];r=.5*(2*p(i)+(p(i+1)-p(i-1))*u+(2*p(i-1)-5*p(i)+4*p(i+1)-p(i+2))*u*u+(3*p(i)-p(i-1)-3*p(i+1)+p(i+2))*u**3)
    r=(r+5)*(1-.075*math.sin(math.radians(A))**2)/1e3+o;a=math.radians(a);lean=.022*float(ss(1.27,1.36,z));return np.array([math.sin(a)*r,-.06-math.cos(a)*r-lean,z])
def neckw(z):h=float(ss(1.355,1.405,z));n=(1-h)*float(ss(1.305,1.35,z));return {'head':h,'neck':n,'chest-1':1-h-n}
def wt(p):
    z=p[2]
    if z>1.30:return neckw(z)
    r=kt.find_n(Vector(p),8);w={}
    for co,i,d in r:
        k=1/(d+.004)**2
        for n,q in BWt[i].items():
            if n.startswith(('shoulder','upper_arm')):n='chest-1' if abs(p[0])<.12 else n
            w[n]=w.get(n,0)+q*k
    return w
def zs_(a,b,n):return np.linspace(a,b,n)
nz,na=50,80;zz=np.r_[np.linspace(.05,.9,12)[:-1],np.linspace(.9,1.352,39)];A=np.arange(na)*360/na-180
def fold(a,z):                                                # soft gathers above and below the belt, a little ease at the arm
    g=.0026*math.sin(math.radians(a)*17+.8*math.sin(math.radians(a)*5))*(float(ss(1.02,1.045,z))*float(ss(1.17,1.06,z)));s=(.0040+.016*float(ss(.95,.2,z)))*math.sin(math.radians(a)*13+1.3*math.sin(math.radians(a)*4))*float(ss(1.03,.9,z));return g+s+.0016*noise.noise(Vector((a*.03,z*9,2)))*2
G=np.array([[trunk(a,z,fold(a,z)) for a in A] for z in zz]);DR.grid(G,None,1.,wt,wrap=True)
def sheet(ms,fa,o0,nu,nv,c=1.,edge=.0022,w=wt,hem=None):       # cloth lying on the trunk, with a turned edge; fa(u,v) gives (angle,z,extra)
    G=np.empty((nv+3,nu+3,3))
    for j in range(-1,nv+2):
        for i in range(-1,nu+2):
            u=np.clip(i/nu,0,1);v=np.clip(j/nv,0,1);a,z,e=fa(u,v);G[j+1,i+1]=trunk(a,z,(o0+e) if (0<=i<=nu and 0<=j<=nv) else o0+e-edge*1.6)
    ms.grid(G,None,c,w)
bibw=lambda z:float(np.interp(z,[1.04,1.10,1.18,1.265],[.070,.082,.094,.100]))
def bib(u,v):z=mix(1.045,1.262+.004*math.cos((u-.5)*6),v);x=(u*2-1)*bibw(z);r=trunk(0,z)[1]+.06;a=math.degrees(math.asin(np.clip(x/max(.09,abs(np.linalg.norm(trunk(math.degrees(x/.13),z)[:2]-np.array([0,-.06])))),-.95,.95)));return a,z,.0026*math.sin(u*31+.6*math.sin(u*9))*float(ss(.42,.0,v))+.0010*noise.noise(Vector((u*4,v*4,7)))
sheet(WH,bib,.0050,38,20)
def hemline(u,v):a,z,e=bib(u,mix(.925,1.0,v));return a,z,e
sheet(WH,hemline,.0066,44,3)
for s in(1,-1):                                               # straps over the shoulders
    ptsS=[(38,1.250),(37.5,1.275),(40,1.300),(50,1.320),(75,1.334),(110,1.334),(138,1.312),(150,1.27),(157,1.2),(163,1.10),(168,1.04)];PA=np.array(ptsS)
    def strap(u,v,s=s):
        q=cat(PA,v*(len(PA)-1));t=cat(PA,min(v*(len(PA)-1)+.05,len(PA)-1.001))-cat(PA,max(v*(len(PA)-1)-.05,0));r=.13;tx,tz=math.radians(t[0])*r,t[1];l=math.hypot(tx,tz)+1e-9;w=.0165*(u*2-1);return s*(q[0]+math.degrees(-tz/l*w/r)*-1),q[1]-tx/l*w*1.0*-1*-1,.0006*math.sin(v*40)
    sheet(WH,strap,.0072,4,34)
def belt(u,v):return mix(-180,180,u),mix(1.022,1.056,v),.0
G=np.array([[trunk(a,mix(1.020,1.058,v),(.0088 if 0<v<1 else .003)-.0006*math.cos(v*6.28)) for a in A] for v in np.linspace(0,1,7)]);WH.grid(G,None,1.,wt,wrap=True)
def apron(u,v):z=mix(1.03,.30,v);a=(u*2-1)*mix(62,78,v);return a,z,fold(a,z)
sheet(WH,apron,.0045,52,14)
# silver buckle, watch pinned on the bib, buttons under the collar
def ringm(c,rx_,rz_,w,t,sg,nrm=(0,-1,0)):
    G=np.empty((sg+1,7,3))
    for i in range(sg+1):
        a=2*math.pi*i/sg;k=1/max(abs(math.cos(a))**4+abs(math.sin(a))**4,.01)**.25
        for j in range(7):b=2*math.pi*j/6;rr=1+w*math.cos(b)/rx_;G[i,j]=np.array(c)+np.array([math.cos(a)*rx_*k*rr,-t*math.sin(b),math.sin(a)*rz_*k*rr])
    MT.grid(G,None,1.,wt)
c=trunk(0,1.039,.0125);ringm(c,.021,.0165,.0028,.0022,40);ringm(c,.012,.0165,.0018,.0018,30)
def disc(ms,c,r,h,nrm,sg=22,cc=1.,w=wt,dome=.35):
    nrm=np.array(nrm,float);nrm/=np.linalg.norm(nrm);e1=np.cross([0,0,1.],nrm);e1/=np.linalg.norm(e1);e2=np.cross(nrm,e1);G=[]
    for rr,hh in((1.,0),(1.02,h*.6),(.94,h),(.8,h*(1+.02)),(.45,h*(1+dome*.7)),(.001,h*(1+dome))):G.append([np.array(c)+(e1*math.cos(q)+e2*math.sin(q))*r*rr+nrm*hh for q in np.linspace(0,2*math.pi,sg,endpoint=False)])
    ms.grid(np.array(G),None,cc,w,wrap=True)
wa=trunk(23,1.196,.0085);nw=np.array([.30,-.95,.10]);disc(MT,wa,.0135,.0040,nw);disc(WH,wa+nw/np.linalg.norm(nw)*.0036,.0108,.0010,nw,22,1.,wt,.1)
pin=trunk(22,1.236,.0085);disc(MT,pin,.0050,.0028,nw,14)
for x in(-.0016,.0016):G=np.array([[mix(pin,wa+np.array([0,0,.012]),v)+np.array([x+dx,-.0016+dy,0]) for dx,dy in((-.0007,0),(0,-.0008),(.0007,0))] for v in np.linspace(0,1,8)]);MT.grid(G,None,1.,wt)
for z in(1.318,1.291):disc(WH,trunk(0,z,.0012),.0052,.0020,(0,-1,.25),16)
# collar: stands round the neck, then folds down in two soft points
def neckr(a,z):A=abs(a);r=np.interp(A,[0,20,40,60,90,130,180],[53.5,49.5,43.5,41,42,50.5,54.5])/1e3;return r
def collar(u,v,s,o=0):                                             # u from the front opening to the back, v from the fold down to the edge
    a=mix(2.2,180,u);A=a
    if v<.30:k=v/.30;z=mix(1.349,1.367,k);r=neckr(a,z)+mix(.0022,.0040,k)
    else:
        k=(v-.30)/.70;drop=mix(.040,.030,ss(0,.5,u))*(1-.55*ss(.06,0,u)**2);z=1.367-drop*k**1.25+.0035*math.sin(min(k*5,1)*3.14/2)*0;r=neckr(a,z)+.0050+.0028*math.sin(min(1,k*4)*math.pi/2)+mix(.021,.036,ss(.08,.40,u)*ss(1.05,.7,u))*k**1.25+.003*k
    a2=a+(6.5*k**1.5*(1-ss(0,.25,u)) if v>.3 else 0);z-=.010*(1-ss(0,.7,u));t=math.radians(a2);p=np.array([s*math.sin(t)*r,-.090-math.cos(t)*r,z])
    if v>.3:                                                  # lies on the dress and the straps, never in them
        c=np.array([0,-.06-.022*float(ss(1.27,1.36,z))]);d=p[:2]-c;aa=math.degrees(math.atan2(d[0],-d[1]));m_=np.linalg.norm(trunk(aa,z,mix(.004,.0145,float(ss(.25,.7,k)))-.0016*o)[:2]-c);l=np.linalg.norm(d)
        if l<m_:p[:2]=c+d*m_/l
    return p
for s in(1,-1):
    for o,fl in((0,0),(1,1)):
        G=np.array([[collar(u,v,s,o)+np.array([0,0,-.0014*o]) for u in np.linspace(0,1,30)] for v in np.linspace(0,1,13)]);WH.grid(G,None,1.-.35*o,lambda p:neckw(min(p[2]+.012,1.372)),inner=bool(fl))
# sleeves: full at the shoulder, gathered into a white cuff above the elbow
for sd,s in(('L',1),('R',-1)):
    a0,a1=bp('upper_arm.'+sd)-Vector((s*.014,0,0)),bp('forearm.'+sd)-Vector((s*.014,0,0));ax=(a1-a0).normalized();L=(a1-a0).length;u_=Vector((0,-1,0));u_=(u_-ax*u_.dot(ax)).normalized();w_=ax.cross(u_)
    def sw(p,sd=sd,a0=a0,ax=ax,L=L):t=(Vector(p)-a0).dot(ax)/L;k=float(ss(-.18,.22,t));f=.5*float(ss(.86,1.05,t));return {'upper_arm.'+sd:k*(1-f),'forearm.'+sd:k*f,'shoulder.'+sd:(1-k)*.5,'chest-1':(1-k)*.5}
    rt=mono([(-.46,.024),(-.36,.041),(-.24,.0495),(-.10,.0505),(.08,.0495),(.24,.048),(.38,.0465),(.47,.0440),(.50,.041)]);na2=56;G=[]
    for t in np.linspace(-.46,.50,30):
        r=float(rt(t));q=[]
        for i in range(na2):
            a=2*math.pi*i/na2;g=.0022*math.sin(a*15+2*math.sin(a*3))*(ss(.12,.48,t)+.8*ss(.0,-.25,t))+.0022*noise.noise(Vector((math.cos(a)*1.2,math.sin(a)*1.2,t*5+s*3)));rr=r+g;rr*=1-.12*max(0,-math.cos(a-1.57*s))*float(ss(-.1,.2,t));q.append(np.array(a0+ax*L*t+u_*math.cos(a)*rr+w_*math.sin(a)*rr+Vector((0,0,.004*ss(-.1,-.3,t)))))
        G.append(q)
    DR.grid(np.array(G),None,1.,sw,wrap=True,flip=True);G=[]
    for t,r in((.462,.042),(.466,.0450),(.485,.0458),(.55,.0461),(.60,.0464),(.622,.0465),(.626,.0452),(.61,.043),(.50,.039)):G.append([np.array(a0+ax*L*t+(u_*math.cos(2*math.pi*i/40)+w_*math.sin(2*math.pi*i/40))*r) for i in range(40)])
    WH.grid(np.array(G),None,1.,sw,wrap=True,flip=True)
# ================================================================== shade and file
ALL={'hair':H,'under':UN,'cap':CP,'red':RD,'navy':DR,'white':WH,'metal':MT};occ=[k for k in ALL if k!='hair'];av=[Vector(p) for p in HP];at=list(map(tuple,HF))
for k in occ:o=len(av);av+=[Vector(p) for p in ALL[k].v];at+=[tuple(o+i for i in f) for f in ALL[k].f]
bv=BVHTree.FromPolygons(av,at);dr=np.random.default_rng(1).normal(size=(40,3));dr/=np.linalg.norm(dr,axis=1)[:,None]
def orient(m,mid):                                           # every piece faces outwards, linings inwards
    P=np.array(m.v)
    for a,k,c,inner in m.g:
        f=np.array(m.f[a:a+k]);n=np.cross(P[f[:,2]]-P[f[:,0]],P[f[:,3]]-P[f[:,1]]);q=P[f].mean(1);d=q-(c if c is not None else mid)
        if c is None:d[:,2]*=.6
        if ((n*d).sum()<0)!=inner:m.f[a:a+k]=[t[::-1] for t in m.f[a:a+k]]
for k_,m_ in(('under',UN),('cap',CP),('red',RD),('navy',DR),('white',WH),('metal',MT)):orient(m_,np.array([0,-.06,1.2]) if k_ in('navy','white','metal') else np.array([0,-.09,1.45]))
def normals(m):
    P=np.array(m.v);n=np.zeros_like(P)
    for f in m.f:c=np.cross(P[f[2]]-P[f[0]],P[f[3]]-P[f[1]]);n[list(f)]+=c
    return n/np.maximum(np.linalg.norm(n,axis=1),1e-14)[:,None]
def ao(P,N,dist,lift=.0012):
    o=np.ones(len(P))
    for i in range(len(P)):
        q=Vector(P[i]+N[i]*lift);h_=0.
        for v in dr+N[i]*1.02:
            h=bv.ray_cast(q,Vector(v).normalized(),dist)
            if h[0] is not None:h_+=1-(h[3]/dist)**1.5
        o[i]=1-h_/len(dr)
    return o
blob=b'';J=dict(asset=dict(version='2.0',generator='agnes_beauty_dress.py'),extensionsUsed=['KHR_mesh_quantization'],extensionsRequired=['KHR_mesh_quantization'],scene=0,scenes=[dict(nodes=[])],nodes=[],meshes=[],accessors=[],bufferViews=[],buffers=[])
yup=lambda Q:np.stack([Q[:,0],Q[:,2],-Q[:,1]],1)
def acc(a,ct,ty,norm=False,target=34962,mm=False):
    global blob
    a=np.ascontiguousarray(a);r_=a if a.ndim==1 else np.pad(a,((0,0),(0,(-a.shape[1]*a.itemsize%4)//a.itemsize)));b=r_.tobytes();J['bufferViews'].append(dict(buffer=0,byteOffset=len(blob),byteLength=len(b),target=target,**({} if a.ndim==1 else dict(byteStride=r_.shape[1]*a.itemsize))))
    d=dict(bufferView=len(J['bufferViews'])-1,componentType=ct,count=len(a),type=ty);d.update(dict(normalized=True) if norm else {});d.update(dict(min=a.min(0).tolist(),max=a.max(0).tolist()) if mm else {});J['accessors'].append(d);blob+=b+b'\0'*(-len(b)%4);return len(J['accessors'])-1
def add(n,m,uv=False,skin=False,shade=True):
    P=np.array(m.v);N=normals(m)
    if n=='hair':N=np.array(HN)
    if n in('navy','cap','white','under','metal','red'):
        inside=np.array([0,-.08,1.2]) if n in('navy','white','metal') else np.array([0,-.09,1.5])
    C=np.array(m.c,float)
    if shade:q=ao(P,N,.05 if n!='hair' else .02);C[:,:3]*=(q[:,None] if n!='hair' else 1);C[:,3]=1
    v=yup(P);t=np.array([(q[0],q[i],q[i+1]) for q in m.f for i in(1,2)]);ty=np.uint16;mid=(v.max(0)+v.min(0))/2;sc=float(np.abs(v-mid).max())
    A=dict(POSITION=acc(np.round((v-mid)/sc*32767).astype(np.int16),5122,'VEC3',True,mm=True),NORMAL=acc(np.round(yup(N)*127).astype(np.int8),5120,'VEC3',True),COLOR_0=acc(np.round(np.clip(C,0,1)*255).astype(np.uint8),5121,'VEC4',True))
    if uv:u=np.array(m.uv);A['TEXCOORD_0']=acc(np.round(np.clip(np.stack([u[:,0],1-u[:,1]],1),0,1)*65535).astype(np.uint16),5123,'VEC2',True)
    if skin:
        ji=np.zeros((len(P),4),np.uint8);jw=np.zeros((len(P),4),np.uint8)
        for i,w in enumerate(m.w):
            l=sorted(w.items(),key=lambda q:-q[1])[:4];s_=sum(q for _,q in l) or 1;r=[int(round(q/s_*255)) for _,q in l];r[0]+=255-sum(r)
            for k,(b,_) in enumerate(l):ji[i,k]=JI[b];jw[i,k]=max(0,r[k])
        A['JOINTS_0']=acc(ji,5121,'VEC4');A['WEIGHTS_0']=acc(jw,5121,'VEC4',True)
    J['meshes'].append(dict(name=n,primitives=[dict(attributes=A,indices=acc(t.ravel().astype(ty),5123,'SCALAR',target=34963))]));J['nodes'].append(dict(name=n,mesh=len(J['meshes'])-1,translation=mid.tolist(),scale=[sc]*3));J['scenes'][0]['nodes'].append(len(J['nodes'])-1);print('OUT',n,len(P),'verts',len(t),'tris')
add('hair',H,True,shade=False);add('under',UN);add('cap',CP);add('red',RD);add('navy',DR,skin=True);add('white',WH,skin=True);add('metal',MT,skin=True)
J['buffers']=[dict(byteLength=len(blob))];js=json.dumps(J,separators=(',',':')).encode();js+=b' '*(-len(js)%4)
raw_=(struct.pack('<4sII',b'glTF',2,28+len(js)+len(blob))+struct.pack('<I4s',len(js),b'JSON')+js+struct.pack('<I4s',len(blob),b'BIN\0')+blob)
import gzip
open(HD+'beauty_body.bin','wb').write(gzip.compress(raw_,9,mtime=0));print('OUT beauty_body.bin',os.path.getsize(HD+'beauty_body.bin')//1024,'KB of',len(raw_)//1024,round(time.time()-T0),'s')
