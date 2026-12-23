"""blender -b --factory-startup -P tools/blender/agnes_beauty.py [-- mesh] : the calm Sister Agnes of the title page, her head.
Writes assets/hd/beauty_head.bin (a glb, gzipped), beauty_d/n/r.webp, beauty_eye.webp. All shapes and paint come from numbers in this folder."""
import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import bpy,math,json,struct,subprocess,time,numpy as np
from mathutils import Vector,geometry
from mathutils.bvhtree import BVHTree
from agnes_beauty_head import *
HD=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','assets','hd'))+'/';TMP=os.environ.get('NR_TMP','/tmp')+'/'
ARG=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [];T0=time.time();D=bpy.data;rng=np.random.default_rng(28)
# ---------------------------------------------------------------- picture space
Z0,Z1=-150.,96.;TW,TH=1536,1280
def gu(t):a=np.abs(t);return np.sign(t)*a*(1.55-.55*a)
def gi(u):a=np.abs(u);return np.sign(u)*(1.55-np.sqrt(np.maximum(1.55**2-2.2*a,0)))/1.1
def uvof(th,z):return np.stack([.5+.5*gu(th/THM),(z-Z0)/(Z1-Z0)],-1)
def thof(x,z):
    th=np.arcsin(np.clip(x/115,-.99,.99))
    for _ in range(14):th=th*.4+.6*np.arcsin(np.clip(x/broad(th,z),-.999,.999))
    return th
# ---------------------------------------------------------------- mesh
def ring(s,n=40):
    t=(1-np.cos(np.linspace(0,np.pi,n)))/2;x=XI+(XO-XI)*t;up,lo=lidline(x);up[0]=lo[0]=(up[0]+lo[0])/2;up[-1]=lo[-1]=(up[-1]+lo[-1])/2
    X=np.r_[x,x[-2:0:-1]]*s;Z=np.r_[up,lo[-2:0:-1]];return X,Z,np.r_[np.ones(n),np.zeros(n-2)]
AS=92.
def spacing(x,z):                                             # how close together the points are, mm
    X=np.abs(x);h=6.5-3.6*ss(80,55,X)*ss(70,45,z)*ss(-125,-105,z)
    h=np.minimum(h,mix(.95,4.,ss(0,14,np.maximum(np.hypot((X-31)/1.0,z*1.35)-14,0))));h=np.minimum(h,mix(1.0,4.,ss(0,12,np.maximum(np.hypot(X,(z+36)*1.1)-13,0))))
    h=np.minimum(h,mix(1.0,4.,ss(0,14,np.maximum(np.hypot(X*.42,(z+61))-9,0))));jl=np.interp(X,[0,20,32,40,46],[-103,-98,-88,-76,-62]);h=np.minimum(h,mix(1.9,6,ss(0,16,np.abs(z-jl+3)-7)));return h
pts=[];rings=[]
for s in(1,-1):
    X,Z,_=ring(s);th=thof(X,Z);rings.append((X,Z,th));pts+=list(np.stack([th*AS,Z],1))
nr=len(rings[0][0]);edges=[(k*nr+i,k*nr+(i+1)%nr) for k in(0,1) for i in range(nr)]
# points thrown at random, kept when far enough from the others: even, with no rows to see
amax=THM*AS;bz=np.linspace(Z0,Z1,34);ba=np.linspace(-amax,amax,60);bd=[(a,Z0) for a in ba]+[(a,Z1) for a in ba]+[(-amax,z) for z in bz[1:-1]]+[(amax,z) for z in bz[1:-1]];pts+=bd
def inside(x,z,g=0.):
    X=np.abs(x);up,lo=lidline(X);return (X>XI-g)&(X<XO+g)&(z<up+g)&(z>lo-g)
cand=np.stack([rng.uniform(-amax+2,amax-2,260000),rng.uniform(Z0+2,Z1-2,260000)],1);cx=broad(cand[:,0]/AS,cand[:,1])*np.sin(cand[:,0]/AS);ch=spacing(np.where(np.abs(cand[:,0]/AS)>1.2,99,cx),cand[:,1])
ok=~inside(cx,cand[:,1],.5);cand,ch=cand[ok],ch[ok];o=np.argsort(ch+rng.random(len(ch))*.8);cell={};CS=7.
def put(p,h):cell.setdefault((int(p[0]//CS),int(p[1]//CS)),[]).append((p[0],p[1],h))
for p in pts:put(p,.7)
for i in o:
    a,b=cand[i];h=ch[i];ca,cb=int(a//CS),int(b//CS);good=True
    for u in(-1,0,1):
        for v in(-1,0,1):
            for q in cell.get((ca+u,cb+v),()):
                m=min(h,q[2]*1.6) if q[2]>.7 else max(.7,h*.75)
                if (q[0]-a)**2+(q[1]-b)**2<m*m:good=False;break
            if not good:break
        if not good:break
    if good:put((a,b),h);pts.append((a,b))
V2,_,F2,ov,_,_=geometry.delaunay_2d_cdt([Vector(p) for p in pts],edges,[],0,1e-5)
V2=np.array([v[:] for v in V2]);F2=np.array(F2);c=V2[F2].mean(1);cxx=broad(c[:,0]/AS,c[:,1])*np.sin(c[:,0]/AS);F2=F2[~inside(cxx,c[:,1],-.0)]
i2=np.array([o_[0] if o_ else -1 for o_ in ov]);back={int(q):k for k,q in enumerate(i2) if q>=0}
th,z=V2[:,0]/AS,V2[:,1];P=np.stack(surf(th,z),1);NOR=normal(th,z,1.25);UV=uvof(th,z)
a=P[F2[:,1]]-P[F2[:,0]];b=P[F2[:,2]]-P[F2[:,0]]
Pm=lambda p:np.stack([p[...,0]/1e3,-(.205+p[...,1]/1e3),1.4862+squat(p[...,2])/1e3],-1)
V=Pm(P);F=[tuple(f) for f in F2];fn=np.cross(V[F2[:,1]]-V[F2[:,0]],V[F2[:,2]]-V[F2[:,0]])
if (fn*NOR[F2[:,0]]).sum()<0:F=[f[::-1] for f in F]
def blinkmap(P):                                              # where a point goes when the eye shuts
    x,f,z=P.T;X=np.abs(x);u=(X-XI)/(XO-XI);lu,ll=lidline(X);l1=lidline(X,1.)[0];cr=creaseline(X);near=ss(-.10,.04,u)*ss(1.10,.96,u)*(f>-40)
    w=ss(cr+4.5,lu+.2,z)*(z>(lu+ll)/2)*near;z2=z+(l1-lu)*w;dx=X-EYE[0];q=np.maximum((ER+1.5)**2-dx*dx-z2*z2,1);fb=EYE[1]+np.sqrt(q);f2=mix(f,np.maximum(fb,f-3),w**.7);z3=z2+.7*ss(ll-4,ll,z)*(z<=(lu+ll)/2)*near
    return np.stack([x,f2,z3],1)
def smilemap(P,k=1.):
    x,f,z=P.T;X=np.abs(x);s=np.sign(x);c=np.exp(-((X-MWX)/11)**2-((z+57)/9)**2)*(f>-40);ch=np.exp(-((X-38)/13)**2-((z+24)/12)**2);e=np.exp(-((X-33)/13)**2-((z+7)/3.4)**2)
    return np.stack([x+s*2.3*c*k,f-1.1*c*k+1.3*ch*k,z+2.5*c*k+1.3*ch*k+.8*e*k],1)
SHB=blinkmap(P);SHS=smilemap(P)
# the thickness of the lids: the edge turned in onto the ball
rim=[];nv=len(P);EX=[];EB=[];ES=[];EUV=[];EN=[]
for k,(X,Z,thr) in enumerate(rings):
    ids=[back[k*nr+i] for i in range(nr)];s=1 if k==0 else -1;p=P[ids];cxm=(XI+XO)/2
    for lay,(sh,off) in enumerate([(.10,.95),(.45,.12)]):
        q=p.copy();vx=np.abs(q[:,0])-cxm;q[:,0]=s*(cxm+vx*(1-sh*.35/15));q[:,2]+=np.where(np.r_[np.ones(40),np.zeros(38)]>0,-sh,sh)*np.r_[ss(0,.12,np.linspace(0,1,40))*ss(1,.88,np.linspace(0,1,40)),ss(0,.12,np.linspace(0,1,38))*ss(1,.88,np.linspace(0,1,38))]
        dx=np.abs(q[:,0])-EYE[0];q[:,1]=EYE[1]+np.sqrt(np.maximum((ER+off)**2-dx*dx-q[:,2]**2,1));EX.append(q);d=SHB[ids]-p;qb=q+d;qb[:,1]=EYE[1]+np.sqrt(np.maximum((ER+off)**2-dx*dx-qb[:,2]**2,1));EB.append(qb);ES.append(q+(SHS[ids]-p));EUV.append(UV[ids]);n_=NOR[ids].copy();n_[:,2]+=np.r_[-np.ones(40),np.ones(38)]*(.5+.5*lay);n_[:,1]-=.3;EN.append(n_/np.linalg.norm(n_,axis=1)[:,None])
    base=nv+k*2*nr
    for i in range(nr):
        j=(i+1)%nr;A=[ids[i],base+i,base+nr+i];B=[ids[j],base+j,base+nr+j]
        for l in(0,1):q=(A[l],B[l],B[l+1],A[l+1]);F.append(q if s>0 else q[::-1])
P=np.concatenate([P]+EX);SHB=np.concatenate([SHB]+EB);SHS=np.concatenate([SHS]+ES);UV=np.concatenate([UV]+EUV);NOR=np.concatenate([NOR]+EN)
# the pink corner of the eye
def blob(c,r,n=7,m=9):
    global P,SHB,SHS,UV,NOR
    k=len(P);a=np.linspace(0,np.pi,n)[:,None];b=np.linspace(0,2*np.pi,m,endpoint=False)[None];d=np.stack([np.sin(a)*np.cos(b),np.cos(a)+0*b,np.sin(a)*np.sin(b)],-1).reshape(-1,3);q=np.array(c)+d*np.array(r)
    P=np.r_[P,q];SHB=np.r_[SHB,q];SHS=np.r_[SHS,q];UV=np.r_[UV,np.tile([.012,.012],(len(q),1))];NOR=np.r_[NOR,np.stack([d[:,0],-d[:,1],d[:,2]],1)]
    for i in range(n-1):
        for j in range(m):F.append((k+i*m+j,k+i*m+(j+1)%m,k+(i+1)*m+(j+1)%m,k+(i+1)*m+j))
for s in(1,-1):blob((s*(XI+1.7),EYE[1]+8.6,ZI+.1),(1.7,1.5,1.25))
print('OUT skin verts',len(P),'tris',sum(len(f)-2 for f in F))
# lashes: single hairs, thin as they are
LV,LB,LS,LN,LC,LF=[],[],[],[],[],[]
def lash(x,up,L,w,s,curl,fan):
    lu,ll=lidline(x);zz=float(lu if up else ll);dx=abs(x)-EYE[0];f0=EYE[1]+math.sqrt(max((ER+1.25)**2-dx*dx-zz*zz,1));p=np.array([s*abs(x),f0,zz]);k=len(LV);sg=1 if up else -1
    pts=[];d=np.array([s*fan*.75,1.0,(-.25 if up else -.30)]);d/=np.linalg.norm(d);q=p.copy();n=5
    for i in range(n+1):pts.append(q.copy());d=d+np.array([s*fan*.16,-.10,sg*curl/n]);d/=np.linalg.norm(d);q=q+d*L/n
    dz=float(lidline(x,1.)[0]-lu) if up else .7
    for i,q in enumerate(pts):
        t=i/n;sd=np.array([1.,-.25*s*np.sign(dx),0]);sd/=np.linalg.norm(sd);ww=w*(1-.92*t**1.5)/2
        for e in((-1,1) if i<n else (0,)):
            v=q+sd*e*ww;LV.append(v);b=v.copy();b[2]+=dz;
            if up:b[2]-=1.9*(v[2]-p[2])*.95+.35*t*L;b[1]=f0+(v[1]-p[1])*1.0+math.sqrt(max((ER+1.25)**2-dx*dx-(zz+dz)**2,1))-math.sqrt(max((ER+1.25)**2-dx*dx-zz*zz,1))
            LB.append(b);LS.append(v+(smilemap(p[None])[0]-p));LN.append([0,-1,.3]);LC.append(.25+.6*t)
    for i in range(n-1):a=k+2*i;LF.append((a,a+1,a+3,a+2))
    a=k+2*(n-1);LF.append((a,a+1,a+2))
for s in(1,-1):
    for i in range(96):
        u=(i+.5+rng.uniform(-.4,.4))/96;u=.05+.945*u;x=XI+(XO-XI)*u;lash(x,True,(4.6+5.2*ss(.05,.8,u))*rng.uniform(.75,1.08)*(1-.25*ss(.93,1,u)),.60,s,rng.uniform(1.15,1.5),mix(-.35,1.05,u)+rng.uniform(-.14,.14))
    for i in range(46):
        u=.16+.80*(i+.5+rng.uniform(-.45,.45))/46;x=XI+(XO-XI)*u;lash(x,False,rng.uniform(2.0,3.2)*(.7+.5*u),.13,s,rng.uniform(.5,.9),mix(-.3,.8,u)+rng.uniform(-.15,.15))
LV,LB,LS,LN,LC=[np.array(q,float) for q in(LV,LB,LS,LN,LC)];LN/=np.linalg.norm(LN,axis=1)[:,None]
# eyes
def eyeball(r,rings,seg,cor=0.,front=math.pi):
    v=[];f=[];uv=[]
    for i in range(rings+1):
        a=front*(i/rings)**1.2
        for k in range(seg):
            q=2*math.pi*k/seg;x_,z_=math.sin(a)*math.cos(q),math.sin(a)*math.sin(q);rr=r+cor*(1-ss(0,7.5/r,math.sin(a)));v.append((x_*rr,-math.cos(a)*rr,z_*rr));m_=min(math.sin(a)*.5,.5) if a<1.57 else .5;uv.append((.5+m_*math.cos(q),.5+m_*math.sin(q)))
    for i in range(rings):
        for k in range(seg):f.append((i*seg+k,i*seg+(k+1)%seg,(i+1)*seg+(k+1)%seg,(i+1)*seg+k))
    return np.array(v)/1e3,f,np.array(uv)
EYB=eyeball(ER,16,40,0,1.45);COR=eyeball(ER+.10,14,36,1.15,1.2);EC=Pm(EYE[None])[0]
# ---------------------------------------------------------------- shade from nearby surfaces
VM=Pm(P);tri=[(f[0],f[i],f[i+1]) for f in F for i in range(1,len(f)-1)];av=[Vector(p) for p in VM];at=list(tri)
for s in(1,-1):
    k=len(av);av+=[Vector(p+EC*np.array([s,1,1])) for p in EYB[0]];at+=[tuple(k+i for i in f) for f in EYB[1]]
bv=BVHTree.FromPolygons(av,at);dr=np.random.default_rng(1).normal(size=(56,3));dr/=np.linalg.norm(dr,axis=1)[:,None]
def ao(V_,N_,dist):
    o=np.ones(len(V_))
    for i in range(len(V_)):
        n=N_[i];q=Vector(V_[i]+n*.0005);h_=0.
        for v in dr+n*1.02:
            h=bv.ray_cast(q,Vector(v).normalized(),dist)
            if h[0] is not None:h_+=1-(h[3]/dist)**1.5
        o[i]=1-h_/len(dr)
    return o
AO=ao(VM,NOR,.030)
_e=np.array([(f[i],f[(i+1)%len(f)]) for f in F for i in range(len(f))]);_d=np.maximum(np.bincount(_e.ravel(),minlength=len(P)),1)
for _ in range(8):AO=AO*.4+.6*(np.bincount(_e[:,0],AO[_e[:,1]],len(P))+np.bincount(_e[:,1],AO[_e[:,0]],len(P)))/_d
print('OUT shade',AO.min(),AO.mean(),round(time.time()-T0),'s')
# ---------------------------------------------------------------- file
blob_=b'';J=dict(asset=dict(version='2.0',generator='agnes_beauty.py'),extensionsUsed=['KHR_mesh_quantization'],extensionsRequired=['KHR_mesh_quantization'],scene=0,scenes=[dict(nodes=[])],nodes=[],meshes=[],accessors=[],bufferViews=[],buffers=[])
yup=lambda Q:np.stack([Q[:,0],Q[:,2],-Q[:,1]],1)
def acc(a,ct,ty,norm=False,target=34962,mm=False):
    global blob_
    a=np.ascontiguousarray(a);r_=a if a.ndim==1 else np.pad(a,((0,0),(0,(-a.shape[1]*a.itemsize%4)//a.itemsize)));b=r_.tobytes();J['bufferViews'].append(dict(buffer=0,byteOffset=len(blob_),byteLength=len(b),target=target,**({} if a.ndim==1 else dict(byteStride=r_.shape[1]*a.itemsize))))
    d=dict(bufferView=len(J['bufferViews'])-1,componentType=ct,count=len(a),type=ty);d.update(dict(normalized=True) if norm else {});d.update(dict(min=a.min(0).tolist(),max=a.max(0).tolist()) if mm else {});J['accessors'].append(d);blob_+=b+b'\0'*(-len(b)%4);return len(J['accessors'])-1
def add(n,v,f,uv,c,nor,keys={},at=(0,0,0)):
    v=yup(np.asarray(v));t=np.array([(q[0],q[i],q[i+1]) for q in f for i in range(1,len(q)-1)],np.uint16);mid=(v.max(0)+v.min(0))/2;sc=float(np.abs(v-mid).max());q16=lambda a:np.round(np.clip(a,-1,1)*32767).astype(np.int16)
    A=dict(POSITION=acc(q16((v-mid)/sc),5122,'VEC3',True,mm=True),NORMAL=acc(np.round(yup(nor)*127).astype(np.int8),5120,'VEC3',True))
    if uv is not None:A['TEXCOORD_0']=acc(np.round(np.clip(np.stack([uv[:,0],1-uv[:,1]],1),0,1)*65535).astype(np.uint16),5123,'VEC2',True)
    if c is not None:k=np.clip(np.asarray(c),0,1)[:,None]*255;A['COLOR_0']=acc(np.concatenate([k,k,k,k*0+255],1).round().astype(np.uint8),5121,'VEC4',True)
    pr=dict(attributes=A,indices=acc(t.ravel(),5123,'SCALAR',target=34963))
    if keys:pr['targets']=[dict(POSITION=acc(q16((yup(np.asarray(Q))-v)/sc),5122,'VEC3',True,mm=True)) for Q in keys.values()]
    J['meshes'].append(dict(name=n,primitives=[pr],**(dict(weights=[0]*len(keys),extras=dict(targetNames=list(keys))) if keys else {})));J['nodes'].append(dict(name=n,mesh=len(J['meshes'])-1,translation=(mid+yup(np.array([at],float))[0]).tolist(),scale=[sc]*3));J['scenes'][0]['nodes'].append(len(J['nodes'])-1)
add('Skin',VM,F,UV,AO,NOR,dict(blink=Pm(SHB),smile=Pm(SHS)));add('Lash',Pm(LV),LF,None,LC,LN,dict(blink=Pm(LB),smile=Pm(LS)))
for s,n in((1,'L'),(-1,'R')):
    for nm,(v,f,uv) in(('Eye',EYB),('Cornea',COR)):
        nn=v/np.linalg.norm(v,axis=1)[:,None]
        if nm=='Cornea':
            nn=np.zeros_like(v)
            for q in f:c=np.cross(v[q[2]]-v[q[0]],v[q[3]]-v[q[1]]);nn[list(q)]+=c
            nn/=np.maximum(np.linalg.norm(nn,axis=1),1e-14)[:,None];nn*=np.sign((nn*v).sum(1))[:,None];nn[:36]=(0,-1,0)
        q=f[80];fl=np.dot(np.cross(v[q[1]]-v[q[3]],v[q[2]]-v[q[0]]),v[q[2]])<0;add(nm+n,v,[q[::-1] for q in f] if fl else f,uv,None,nn,at=EC*np.array([s,1,1]))
J['buffers']=[dict(byteLength=len(blob_))];js=json.dumps(J,separators=(',',':')).encode();js+=b' '*(-len(js)%4)
raw_=(struct.pack('<4sII',b'glTF',2,28+len(js)+len(blob_))+struct.pack('<I4s',len(js),b'JSON')+js+struct.pack('<I4s',len(blob_),b'BIN\0')+blob_)
import gzip
open(HD+'beauty_head.bin','wb').write(gzip.compress(raw_,9,mtime=0));print('OUT beauty_head.bin',os.path.getsize(HD+'beauty_head.bin')//1024,'KB of',len(raw_)//1024,round(time.time()-T0),'s')
if 'mesh' in ARG:sys.exit()
# ---------------------------------------------------------------- paint
ut=(np.arange(TW)+.5)/TW*2-1;zt=(np.arange(TH)+.5)/TH*(Z1-Z0)+Z0;tt=gi(ut)*THM
su,sz=ut[::4],zt[::4];A_,B_=np.meshgrid(gi(su)*THM,sz);x_,f_,z_=surf(A_,B_)
A2,B2=np.meshgrid(gi(ut[::2])*THM,zt[::2]);x2,f2,_=surf(A2,B2);RH=np.hypot(x2,f2-AXF)
def up4(a):                                                   # smooth enlargement
    from numpy import interp
    r=np.stack([interp(zt,sz,a[:,i]) for i in range(a.shape[1])],1);return np.stack([interp(ut,su,r[i]) for i in range(TH)],0)
X,Fz=up4(x_),up4(f_);Z=np.broadcast_to(zt[:,None],X.shape);A=np.abs(X);PXu=np.gradient(tt)[None]*np.hypot(X,Fz-AXF);PY=(Z1-Z0)/TH;PX=float(PXu[:,TW//2].mean());print('OUT texel mm',PX,PY)
fx,fy=np.meshgrid(np.fft.rfftfreq(TW)/PX,np.fft.fftfreq(TH)/PY)
def noise(s,sy=None,lo=None,seed=[0]):
    seed[0]+=1;sy=sy or s;h=np.exp(-2*np.pi**2*((fx*s)**2+(fy*sy)**2))
    if lo:h=h-np.exp(-2*np.pi**2*(fx**2+fy**2)*lo**2)
    n=np.fft.irfft2(np.fft.rfft2(np.random.default_rng(100+seed[0]).normal(size=(TH,TW)))*h,(TH,TW));return n/n.std()
def blur(a,s):return np.fft.irfft2(np.fft.rfft2(a)*np.exp(-2*np.pi**2*((fx*s)**2+(fy*s)**2)),(TH,TW))
C3=lambda *c:np.array(c,float);col=np.empty((TH,TW,3));col[:]=C3(.885,.705,.625)
def lay(c,k):k=np.clip(k,0,1)[...,None];col[:]=col+(C3(*c)-col)*k
E=lambda cx,cz,sx,sz,r=0.:(lambda dx,dz:np.exp(-((dx*np.cos(r)+dz*np.sin(r))/sx)**2-((-dx*np.sin(r)+dz*np.cos(r))/sz)**2))(A-cx,Z-cz)
n1,n2,n3,n4=noise(14),noise(5),noise(1.8),noise(.55)
lay((.90,.74,.65),.55*E(0,48,42,22));lay((.86,.60,.52),.20*ss(-.5,2,n1));lay((.90,.74,.66),.22*ss(0,2,n2));lay((.82,.62,.52),.10*ss(.2,2,n3))
lay((.885,.50,.44),.44*E(39,-22,17,13,.45));lay((.89,.56,.49),.26*E(30,-28,15,12));lay((.875,.53,.46),.30*E(0,-29,10,9));lay((.84,.53,.46),.24*E(12,-34,5,7));lay((.85,.56,.50),.20*E(0,-91,11,8))
lay((.80,.62,.55),.28*E(12,-70,13,6)+.22*E(26,-58,6,8));lay((.80,.60,.56),.30*E(27,-11,11,4.5,-.12))
u=(A-XI)/(XO-XI);lu,ll=lidline(A);cr=creaseline(A);inn=ss(-.14,.10,u)*ss(1.18,.95,u);fr=Fz>-48
lay((.70,.46,.40),.50*ss(cr+5.5,cr-.5,Z)*(Z>(lu+ll)/2)*inn*fr);lay((.50,.30,.25),.50*np.exp(-((Z-cr)/.75)**2)*inn*fr);lay((.55,.35,.30),.30*np.exp(-((A-XO-1.)/5)**2-((Z-4.5)/4)**2))
lay((.80,.58,.52),.35*np.exp(-((Z-ll+3)/3.)**2)*inn*fr)
# lids' edge: dark at the root of the lashes above, a pink wet line and faint roots below
el=np.maximum(np.maximum(XI-A,A-XO),0);du=np.hypot(np.maximum(Z-lu,0),el*1.0);dl=np.hypot(np.maximum(ll-Z,0),el*1.0);U_=Z>(lu+ll)/2
liner=np.exp(-(np.maximum(du-.15,0)/(.75+.95*ss(.3,1.,u)))**1.6)*U_*ss(-.02,.14,u)*fr;lay((.085,.045,.038),.95*liner);lay((.085,.045,.038),.72*np.exp(-((A-XO-1.5)/2.2)**2-((Z-ZO-.7-.35*(A-XO))/.65)**2)*ss(XO-.5,XO+.4,A))
lay((.86,.56,.52),.8*np.exp(-(dl/.55)**2)*~U_*fr);lay((.30,.18,.15),.42*np.exp(-((dl-.95)/.42)**2)*~U_*ss(.12,.5,u)*(.75+.25*np.sin(A*7.5)))
# lips
zm,zu,zl=zmouth(A),zlipu(A),zlipl(A);inl=np.minimum(zu-Z,Z-zl)+.12*n3;lip=ss(-.9,1.5,inl)*ss(MWX+.4,MWX-3.0,A)
fold=np.zeros_like(X);q=(X+.12*n2+.05*(Z-zm)*np.sin(X*.8))/1.05;fold=np.exp(-((np.abs((q%1)-.5)*2-1)/.30)**2)*(.4+.6*ss(-.8,1,noise(.7,3.)))
lay((.745,.335,.33),.86*lip);lay((.82,.44,.425),.60*lip*np.exp(-((Z-(zm+zl)/2)/2.6)**2-(A/13)**2));lay((.67,.315,.30),.34*lip*ss(zm-.5,zm+4,Z)*ss(zm-1,zm+.2,Z));lay((.62,.27,.26),.20*lip*fold);lay((.89,.71,.63),.30*np.exp(-((zu-Z+.9)/.8)**2)*ss(18,9,A)*(Z>zm))
lay((.36,.12,.115),.80*np.exp(-((Z-zm)/mix(.60,.40,ss(8,22,A)))**2)*ss(MWX+.2,MWX-7,A));lay((.74,.47,.41),.25*np.exp(-((A-MWX-.8)/1.8)**2-((Z+57.4)/1.6)**2))
# nostrils
no=np.exp(-((A-5.6+.28*(Z+38.4))/2.6)**2-((Z+38.7-.18*(A-5.6))/1.35)**2);lay((.60,.31,.26),.55*np.clip(no*1.5,0,1));lay((.20,.075,.065),.9*ss(.45,.9,no))
lay((.76,.51,.44),.30*np.exp(-((np.hypot((A-8.6)/5.1,(Z+33.4)/6.2)-1.06)/.12)**2)*ss(9.5,12,A)*(Z<-28))
# throat and jaw a little paler; the ear side a little warm
lay((.85,.70,.61),.45*ss(-100,-116,Z));lay((.80,.58,.50),.35*ss(1.15,1.4,np.abs(tt))[None]*ss(40,0,Z)*ss(-60,-30,Z))
H=.012*n3+.014*n2-.024*np.clip(noise(.17,None,.40),0,3)*(.5+.5*ss(-1,1,n1))*(1-lip)*(.45+.55*E(0,-20,34,60))-.09*fold*lip+.03*n4*lip
# brows: hairs laid one by one
br=np.zeros_like(X);bf=np.zeros_like(X);bh=np.zeros_like(X)
spine=mono([(15.8,17.6),(22,19.3),(30,21.6),(37.5,23.4),(43,22.9),(49,19.8),(54,15.6)]);half=mono([(15.5,1.4),(19,2.2),(28,2.45),(38,2.05),(46,1.25),(54.5,.3)])
ix=lambda th:np.interp(gu(th/THM),ut,np.arange(TW));iy=lambda z:(z-Z0)/(Z1-Z0)*TH-.5
def hair(x0,z0,x1,z1,cv,w,k,out):
    n=16;t=np.linspace(0,1,n);xs=mix(x0,x1,t);zs=mix(z0,z1,t)+cv*np.sin(t*np.pi);tx=ix(thof(xs,zs));ty=iy(zs)
    for i in range(n-1):
        for m in(0,.5):
            a,b=mix(tx[i],tx[i+1],m),mix(ty[i],ty[i+1],m);r=w*(1-.8*((i+m)/n)**1.6)/PX;i0,j0=int(b-r-2),int(a-r-2);n_=int(2*r+5);yy,xx=np.mgrid[i0:i0+n_,j0:j0+n_];d=np.hypot(xx-a,yy-b);s_=out[i0:i0+n_,j0:j0+n_];np.maximum(s_,np.clip(r+.5-d,0,1)*k*(1-.35*((i+m)/n)),out=s_)
for s in(1,-1):
    for i in range(330):
        x0=15.8+37*rng.random()**1.05;e=rng.uniform(-1,1);z0=float(spine(x0))+e*float(half(x0))*.95;t=(x0-15.8)/37;an=mix(1.25,-.30,ss(0,.55,t))-.18*t-e*mix(.10,.42,ss(.1,.6,t));L=mix(4.4,4.8,ss(0,.3,t))*rng.uniform(.65,1.1)*(1-.35*ss(.7,1,t))
        hair(s*x0,z0,s*(x0+L*math.cos(an)),z0+L*math.sin(an),rng.uniform(-.2,.35),rng.uniform(.11,.17),rng.uniform(.5,1)*ss(-.03,.13,t+.05),br)
bs=np.where((A>14)&(A<56),np.exp(-((Z-spine(A))/(half(A)*1.05))**4)*ss(14.5,22,A)*ss(56,50,A),0)*fr
lay((.40,.25,.185),.60*bs);lay((.15,.088,.06),.80*br);H=H+.06*br
# downy hairline: roots seen through the skin
hz=np.interp(A,[0,18,32,44,52,58,64],[63,62,57,45,28,8,-14]);st=noise(.30,2.6);hl=ss(-5,7,Z-hz+2.6*st+1.5*n3);lay((.50,.34,.27),.35*ss(-9,3,Z-hz+1.2*st+1.5*n3));lay((.075,.043,.032),.96*hl)
lay((.045,.026,.020),ss(1.10,1.22,np.abs(tt))[None]*ss(-46,-34,Z))   # under the hair
# a few freckles and one small mark, so the skin is a person's
rr=np.random.default_rng(4)
for _ in range(46):
    cx,cz,r_,k=rr.uniform(-46,46),rr.normal(-20,9),rr.uniform(.25,.6),rr.uniform(.03,.08);m=(np.abs(X-cx)<3)&(np.abs(Z-cz)<3);kk=np.zeros_like(X);kk[m]=k*np.exp(-((X[m]-cx)**2+(Z[m]-cz)**2)/r_**2);lay((.60,.37,.27),kk)
col*=(1+.012*n4+.016*n3-.018*np.clip(noise(.19,None,.42),0,3)*(1-lip))[...,None];col=np.clip(col,0,1)
sw=(np.arange(TH)[:,None]<40)&(np.arange(TW)[None]<40);col[sw]=C3(.80,.44,.41)
R=.46+.02*n3+.02*n2-.075*E(0,40,30,24)-.09*E(0,-20,8,18)-.05*E(40,-14,14,8)+.05*E(44,-52,16,16)+.03*np.clip(noise(.2,None,.42),0,2);R=mix(R,.30+.05*fold,lip);R=mix(R,.40,ss(cr+4,cr,Z)*U_*inn*fr);R=mix(R,.62,np.clip(br+bs*.4,0,1));R=mix(R,.22,np.exp(-(dl/.5)**2)*~U_*inn*fr);R[sw]=.22;R=np.clip(R,.15,.9)
# folds finer than the mesh (lid crease, wings of the nose, line of the lips) go into the relief picture
rh=np.repeat(np.repeat(RH,2,0),2,1)[:TH,:TW];rh=blur(np.pad(rh,0),.16);lo=blur(rh,1.25);sl=1/(1+(np.gradient(lo,axis=1)/np.maximum(PXu,.1))**2+(np.gradient(lo,axis=0)/PY)**2);ed_=ss(0,14,Z-Z0)*ss(0,14,Z1-Z)*ss(1.,.9,np.abs(ut))[None]
H=H+np.clip(rh-lo,-.9,.9)*sl*ed_
gx=(np.roll(H,-1,1)-np.roll(H,1,1))/(2*np.maximum(PXu,.1));gy=(np.roll(H,-1,0)-np.roll(H,1,0))/(2*PY);L_=np.sqrt(gx*gx+gy*gy+1);NM=np.stack([-gx/L_,-gy/L_,1/L_],-1)*.5+.5
def save(a,name,q,size=None):
    a=np.atleast_3d(a);a=np.repeat(a,3,2) if a.shape[2]==1 else a;h,w=a.shape[:2];i=D.images.new(name,w,h,alpha=False);i.colorspace_settings.name='Non-Color';i.pixels.foreach_set(np.concatenate([a,np.ones((h,w,1))],2).astype(np.float32).ravel());i.filepath_raw=TMP+name+'.png';i.file_format='PNG';i.save();D.images.remove(i)
    subprocess.run(['cwebp','-quiet','-m','6','-sharp_yuv','-q',str(q)]+(['-resize',*map(str,size)] if size else [])+[TMP+name+'.png','-o',HD+name+'.webp'],check=True);print('OUT',name,os.path.getsize(HD+name+'.webp')//1024,'KB')
save(col,'beauty_d',84);save(NM,'beauty_n',80);save(R,'beauty_r',60,(768,640))
# eye: straight on, half a unit = the edge of the ball
n=512;x_,y_=np.meshgrid((np.arange(n)+.5)/n-.5,(np.arange(n)+.5)/n-.5);rr_=np.hypot(x_,y_)*2;an=np.arctan2(y_,x_);re=np.random.default_rng(9);IR=.369;PU=.142;f_=np.fft.fftfreq(n)
def cn(sg,seed):b=np.real(np.fft.ifft2(np.fft.fft2(np.random.default_rng(seed).normal(size=(n,n)))*np.exp(-2*np.pi**2*sg*sg*(f_[:,None]**2+f_[None]**2))));return b/b.std()
e=np.empty((n,n,3));e[:]=C3(.90,.875,.85);mx=lambda c,k:e.__setitem__(slice(None),e+(C3(*c)-e)*np.clip(k,0,1)[...,None])
mx((.86,.70,.65),.55*ss(.62,.98,rr_+.05*cn(18,1)));vs=np.zeros((n,n))
for k in range(26):
    a=re.uniform(0,6.28);r_=1.0;b=0;stop=re.uniform(.58,.80)
    while r_>stop:
        b=b*.95+re.normal()*.0022;a+=b;r_-=.0016;px_,py_=(.5+.5*r_*math.cos(a))*n,(.5+.5*r_*math.sin(a))*n;i0,j0=int(py_-2),int(px_-2)
        if min(i0,j0)<0 or max(i0,j0)>n-6:continue
        yy,xx=np.mgrid[i0:i0+5,j0:j0+5];s_=vs[i0:i0+5,j0:j0+5];np.maximum(s_,np.clip(1.1-np.hypot(xx-px_,yy-py_),0,1),out=s_)
mx((.72,.30,.26),.22*vs)
fib=np.zeros((n,n))
for k in range(6):fib+=np.sin(an*[19,37,61,89,127,151][k]+re.random()*6+1.8*np.sin(rr_*11+k))*[.5,.55,.45,.35,.3,.25][k]
t=np.clip((rr_-PU)/(IR-PU),0,1);ic=C3(.33,.18,.075)*(1-t[...,None])+C3(.15,.085,.042)*t[...,None];ic=ic*(1+.20*fib*ss(.02,.3,t))[...,None];ic+=(C3(.44,.255,.10)-ic)*(.65*np.exp(-((t-.26+.03*fib)/.15)**2))[...,None];ir=1-ss(IR-.030,IR+.018,rr_);e+=(np.clip(ic,0,1)-e)*ir[...,None]
mx((.055,.034,.026),.90*np.exp(-((rr_-IR+.018)/.040)**2));mx((.008,.006,.006),1-ss(PU-.012,PU+.014,rr_))
save(e,'beauty_eye',84,(384,384));print('OUT done',round(time.time()-T0),'s')
