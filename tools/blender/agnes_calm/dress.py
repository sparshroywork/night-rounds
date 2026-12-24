"""uniform and cap, fitted to the draped dress. Everything in the posed body's own space, metres, facing -Y."""
import os as _o,sys as _y;_h=_o.path.dirname(_o.path.abspath(__file__));_y.path[:0]=[_h,_o.path.dirname(_h)];S_=_o.path.join(_o.path.dirname(_h),'work','calm','')
import sys,bpy,bmesh,json,math,numpy as np
from mathutils import Matrix,Vector,noise
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

bpy.ops.wm.open_mainfile(filepath=S_+'dress.blend');F=json.load(open(S_+'fit0.json'));J={k:np.array(v) for k,v in F['J'].items()};MH=Matrix(F['MH']);MHi=MH.inverted()
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((np.asarray(x,float)-a)/(b-a),0,1));mix=lambda a,b,k:a+(b-a)*k
nz=lambda v:np.asarray(v,float)/max(1e-12,np.linalg.norm(v))
dress=bpy.data.objects['dress'];DZ=np.load(S_+'dress.npz');DP=DZ['P'];DF=DZ['F'];bodyO=bpy.data.objects['Agnes_Body'];BV=np.array([v.co for v in bodyO.data.vertices]);BF=[tuple(p.vertices) for p in bodyO.data.polygons];WB=np.load(S_+'w.npz')
offA=DZ['offA'];tt=DZ['t'];DP=DP.copy()
_e=np.array(sorted({tuple(sorted((int(f[i]),int(f[(i+1)%4])))) for f in DF for i in range(4)}));_n=np.maximum(1,np.bincount(_e.ravel(),minlength=len(DP)));print('DP nan',np.isnan(DP).any(),'loose',(np.bincount(_e.ravel(),minlength=len(DP))==0).sum())
_W=DZ['W'];k_=np.zeros(len(DP))
_q=np.zeros_like(DP);np.add.at(_q,_e[:,0],DP[_e[:,1]]);np.add.at(_q,_e[:,1],DP[_e[:,0]]);_l=np.linalg.norm(_q/_n[:,None]-DP,axis=1)
for s_ in(1,-1):                                              # no fold gathers to a point: press them flat there
    _m=(DP[:,0]*s_>.05)&(DP[:,0]*s_<.13)&(DP[:,1]<-.06)&(DP[:,2]>1.14)&(DP[:,2]<1.25)&((offA>.065)|(tt<.1));_l2=np.where(_m,_l,0);_c=np.array([(_l2[np.linalg.norm(DP-DP[i],axis=1)<.012]).mean() if _l2[i]>np.quantile(_l2[_m],.97) else 0 for i in range(len(DP))]);c0=DP[np.argmax(_c)];print('PUCKER',c0)
    for c_ in(c0,):k_=np.maximum(k_,ss(.060,.022,np.linalg.norm(DP-np.array(c_),axis=1)))
for _ in range(160):
    q=np.zeros_like(DP);np.add.at(q,_e[:,0],DP[_e[:,1]]);np.add.at(q,_e[:,1],DP[_e[:,0]]);q/=_n[:,None];DP+=(q-DP)*(k_*.6)[:,None]
# slimmer sleeves: half the slack back in towards the arm
_B=BVHTree.FromPolygons(BV.tolist(),BF)
for i in np.where((offA<.085)&(tt>-.30)&(tt<.95))[0]:
    h=_B.find_nearest(Vector(DP[i]));DP[i]+=(np.array(h[0]+h[1]*.0045)-DP[i])*.80*float(ss(-.30,.10,tt[i])*ss(.085,.07,offA[i]))
armv=(offA<.075)&(tt>.12)&(tt<.95)
TD=BVHTree.FromPolygons(DP.tolist(),[f.tolist() for f in DF if not armv[f].any()]);TA=BVHTree.FromPolygons(DP.tolist(),DF.tolist())
armb=(WB['arL']+WB['arR'])>.5;TB=BVHTree.FromPolygons(BV.tolist(),[f for f in BF if not any(armb[i] for i in f)])
class M:
    def __init__(s):s.v=[];s.f=[];s.c=[];s.uv=[];s.g=[]
    def grid(s,P,c=1.,wrap=False,uv=None,inner=False,mid=None):
        P=np.asarray(P,float);n,m=P.shape[:2];o=len(s.v);k0=len(s.f);s.v+=P.reshape(-1,3).tolist();c=np.broadcast_to(np.asarray(c,float),(n,m)).ravel();s.c+=c.tolist()
        s.uv+=(np.zeros((n*m,2)) if uv is None else np.asarray(uv).reshape(-1,2)).tolist()
        for i in range(n-1):
            for k in range(m if wrap else m-1):a,b=o+i*m+k,o+i*m+(k+1)%m;s.f.append((a,b,b+m,a+m))
        s.g.append((k0,len(s.f),P.reshape(-1,3).mean(0) if wrap else mid,inner))
WH,MT,CP,RD,SK=M(),M(),M(),M(),M()
yc=float(np.mean([DP[(np.abs(DP[:,2]-1.1)<.02)&(offA>.06)][:,1].min(),DP[(np.abs(DP[:,2]-1.1)<.02)&(offA>.06)][:,1].max()]));TC=np.array([0,yc,1.2])
def front(x,z):                                               # the front of the dress at x,z
    h=TD.ray_cast(Vector((x,-.6,z)),Vector((0,1,0)));return h[0].y if h[0] else None
def lift(p,o):h=TD.find_nearest(Vector(p));q=nz(np.array(p)-np.array(h[0])) if h[3]>1e-5 else np.array(h[1]);n=np.array(h[1]);n=n if n@(np.array(h[0])-TC)>0 else -n;return np.array(h[0])+n*o
# ---------------------------------------------------------------- skirt: gathered into the belt
zW=1.055;A=np.arange(96)*2*np.pi/96;R0=[]
for a in A:
    h=TD.ray_cast(Vector((0,yc,zW+.004)),Vector((math.sin(a),-math.cos(a),0)));R0.append(h[3])
R0=np.array(R0);R0=(np.roll(R0,1)+R0*2+np.roll(R0,-1))/4;G=[];C=[]
for z in np.r_[1.066,1.05,1.03,1.0,.97,.93,.88,.82,.75,.66,.56,.45,.34]:
    d=1.055-z;fl=.0+.115*ss(0,.20,d)+.17*max(0,d-.12);g=np.sin(A*21+1.7*np.sin(A*5))*(.0035+.02*ss(.03,.5,d))*ss(-.01,.05,d);r=(R0+.002)*(1+.0*d)+fl*(1-.25*np.abs(np.cos(A)))+g
    G.append([(math.sin(a)*q,yc-math.cos(a)*q,z) for a,q in zip(A,r)]);C.append(1-.25*ss(0,-1,np.sin(A*21+1.7*np.sin(A*5)))*ss(.0,.06,d))
SK.grid(G,np.array(C),wrap=True)
AP=np.array(G)                                                # apron skirt over the front of it
idx=[i%96 for i in range(-17,18)];P=np.array([[AP[j,i]+nz([math.sin(A[i]),-math.cos(A[i]),0])*.006 for i in idx] for j in range(len(AP)-1)]);WH.grid(P,np.array([[C[j][i] for i in idx] for j in range(len(AP)-1)]),mid=TC)
# ---------------------------------------------------------------- bib: spans the hollows, sewn hem all round
bz0,bz1=1.058,1.262;bw=lambda z:float(np.interp(z,[bz0,1.12,1.2,bz1],[.070,.081,.093,.098]));nu,nv=41,36
Y=np.zeros((nv,nu));XX=np.zeros((nv,nu));ZZ=np.zeros((nv,nu))
for j in range(nv):
    z=mix(bz0,bz1,j/(nv-1));
    for i in range(nu):x=(i/(nu-1)*2-1)*bw(z);XX[j,i]=x;ZZ[j,i]=z+(.006*(1-(x/bw(z))**2)*-1 if j==nv-1 else 0);Y[j,i]=front(x,z) or np.nan
Y=np.where(np.isnan(Y),np.nanmean(Y),Y);Y0=Y.copy()
for _ in range(120):
    q=np.pad(Y,1,'edge');a=(q[:-2,1:-1]+q[2:,1:-1]+q[1:-1,:-2]+q[1:-1,2:])/4;Y=np.minimum(Y0,a)*.6+np.minimum(Y,Y0)*.4
u=np.linspace(0,1,nu)[None];v=np.linspace(0,1,nv)[:,None]
gath=.0024*np.sin(u*57+1.3*np.sin(u*13))*(ss(.55,.0,v))+.0014*np.sin(u*41+v*3)*ss(.75,1.,v);
soft=np.array([[noise.noise(Vector((i*.12,j*.10,3)))*.0022 for i in range(nu)] for j in range(nv)])
tk=ss(0,.12,v);Yb=mix(Y0-.0022,Y-.0042,tk)+gath*mix(.35,1,tk)-np.abs(soft)*tk;bib=np.stack([XX,Yb,ZZ],-1);cb=1-.18*ss(0,1,gath/.0024)
hem=np.minimum(np.minimum(np.arange(nu),np.arange(nu)[::-1])[None],np.arange(nv)[::-1][:,None]);bib[...,1]-=.0009*(hem<=2);cb=cb*np.where(hem==3,.72,1.)
pad=np.pad(bib,((0,1),(1,1),(0,0)),'edge');pad[:,0,1]+=.0045;pad[:,-1,1]+=.0045;pad[-1,:,1]+=.0045;WH.grid(pad,np.pad(cb,((0,1),(1,1)),'edge')*np.pad(np.ones((nv,nu)),((0,1),(1,1)),constant_values=.7),mid=np.array([0,.2,1.15]))
# ---------------------------------------------------------------- straps over the shoulders, crossing behind
def around(x,ph,o):                                           # a point over the shoulder: ph 0 front, 90 top, 180 back
    c=Vector((x,-.035,1.20));d=Vector((0,-math.cos(ph),math.sin(ph)));h=TD.ray_cast(c,d);q=np.array(h[0]) if h[0] else np.array(c+d*.16);return q+np.array(d)*o
for s in(1,-1):
    n=56;PH=np.radians(np.linspace(18,236,n));xc=np.interp(np.degrees(PH),[18,60,90,130,205,236],[.0815,.0865,.090,.080,.040,.030]);S1=np.array([[around(s*(x+k*.0150),p,.0050+.0012*(1-k*k)) for k in np.linspace(-1,1,7)] for x,p in zip(xc,PH)])
    for _ in range(6):S1[1:-1]=(S1[:-2]+2*S1[1:-1]+S1[2:])/4
    for j in range(n):
        for i in range(7):
            h=TD.find_nearest(Vector(S1[j,i]));nn=np.array(h[1]);nn=nn if nn@(S1[j,i]-np.array([0,-.035,1.20]))>0 else -nn;g_=(S1[j,i]-np.array(h[0]))@nn
            if g_<.005:S1[j,i]+=nn*(.005-g_)
    for _ in range(2):S1[1:-1]=(S1[:-2]+2*S1[1:-1]+S1[2:])/4
    e=np.concatenate([S1[:,:1]+0,S1,S1[:,-1:]+0],1);cen=np.array([0,-.035,1.20]);e[:,[0,-1]]-=(e[:,[0,-1]]-cen)/np.linalg.norm(e[:,[0,-1]]-cen,axis=-1)[...,None]*.005
    WH.grid(e,np.broadcast_to([.7,1,.80,1,1,1,.80,1,.7],(n,9)),mid=np.array([0,-.035,1.2]))
# ---------------------------------------------------------------- belt, buckle, buttons, watch
def ringat(z,o):return np.array([[math.sin(a)*(r+o),yc-math.cos(a)*(r+o),z] for a,r in zip(A,R0)])
Rm=R0.max();G=[ringat(zW+dz,o) for dz,o in((-.021,.004),(-.021,.0118),(-.017,.0124),(0,.0128),(.017,.0124),(.021,.0118),(.021,.004))];WH.grid(G,np.array([.7,1,.8,1,.8,1,.7])[:,None]*np.ones((1,96)),wrap=True)
fy=yc-R0[0]
def ringm(c,rx,rz,w,t,sg):
    G=np.empty((sg+1,7,3))
    for i in range(sg+1):
        a=2*math.pi*i/sg;k=1/max(abs(math.cos(a))**5+abs(math.sin(a))**5,.01)**.2
        for j in range(7):b=2*math.pi*j/6;rr=1+w*math.cos(b)/rx;G[i,j]=np.array(c)+np.array([math.cos(a)*rx*k*rr,-t*math.sin(b),math.sin(a)*rz*k*rr])
    MT.grid(G,1.,mid='ring')
ringm((0,fy-.0142,zW),.022,.0155,.0028,.0022,36);ringm((0,fy-.0142,zW),.010,.0155,.0016,.0016,24)
def disc(ms,c,r,h,nrm,sg=22,cc=1.,dome=.35):
    nrm=nz(nrm);e1=nz(np.cross([0,0,1.],nrm));e2=np.cross(nrm,e1);G=[]
    for rr,hh in((1.,-.001),(1.02,h*.6),(.94,h),(.8,h*1.02),(.45,h*(1+dome*.7)),(.001,h*(1+dome))):G.append([np.array(c)+(e1*math.cos(q)+e2*math.sin(q))*r*rr+nrm*hh for q in np.linspace(0,2*math.pi,sg,endpoint=False)])
    ms.grid(np.array(G),cc,wrap=True);l=ms.g[-1];ms.g[-1]=(l[0],l[1],np.array(c)-nrm*.02,False)
def onfront(x,z,o):
    y=front(x,z);e=.006;n=nz([(front(x+e,z)-front(x-e,z))/(2*e),-1,(front(x,z+e)-front(x,z-e))/(2*e)]);return np.array([x,y,z])+n*o,n
def onbib(x,z):j=int(round((z-bz0)/(bz1-bz0)*(nv-1)));i=int(round((x/bw(z)+1)/2*(nu-1)));p=bib[j,i];n=nz(np.cross(bib[j,i+1]-bib[j,i-1],bib[j+1,i]-bib[j-1,i]));n=n if n[1]<0 else -n;return p,n
wa,n1=onbib(.058,1.190);disc(MT,wa,.0125,.0036,n1);disc(WH,wa+n1*.0036,.0100,.0009,n1,22,1.,.1);pn,n2=onbib(.057,1.232);disc(MT,pn,.0046,.0026,n2,14)
for x in(-.0014,.0014):MT.grid(np.array([[mix(pn,wa+np.array([0,0,.012]),v_)+np.array([x+dx,-.0022+dy,0]) for dx,dy in((-.0006,0),(0,-.0008),(.0006,0))] for v_ in np.linspace(0,1,6)]),1.,mid=pn+np.array([0,.1,0]))
# ---------------------------------------------------------------- collar: a stand round the neck, folded down into two soft round ends
import collections
ec=collections.Counter(tuple(sorted((f[i],f[(i+1)%4]))) for f in DF for i in range(4));bd=sorted({i for e,n_ in ec.items() if n_==1 for i in e if DP[i][2]>1.33 and abs(DP[i][0])<.1});NL=DP[bd];nc=np.array([0,(NL[:,1].min()+NL[:,1].max())/2])
az=np.degrees(np.arctan2(NL[:,0],-(NL[:,1]-nc[1])));o_=np.argsort(az);az=az[o_];NL=NL[o_];za=lambda a:float(np.interp(a,az,NL[:,2],period=360));zf=np.array([za(a) for a in range(-180,180,5)]);
for _ in range(6):zf=(np.roll(zf,1)+2*zf+np.roll(zf,-1))/4
zn=lambda a:float(np.interp(a,range(-180,180,5),zf,period=360))
def neck(a,z,o):
    t=math.radians(a);d=Vector((math.sin(t),-math.cos(t),0));c=Vector((0,nc[1],z));h=TB.ray_cast(c,d);r=min(h[3] if h[0] else .06,.075);return np.array(c+d*(r+o))
def nb(a,z,o):return sum(neck(a+k,z,o) for k in(-12,-6,0,6,12))/5
nU,nVv=44,16
for s in(1,-1):
    for o_i in(0,1):
        G=[]
        for i in range(nU):
            u_=i/(nU-1);a=mix(.2,180,u_);t=math.radians(a);z0=zn(s*a)-.004;kf=float(ss(22,50,a));st=[nb(s*a,z0-.016+.014*kf,mix(.0100,-.012,kf)),nb(s*a,z0+.004,mix(.0040,-.001,kf)),nb(s*a,z0+.010,.0022),nb(s*a,z0+.019,.0026)]
            L=mix(.060,.046,float(ss(.05,.6,u_)));c_=min(1,u_/.13);L*=.30+.70*math.sqrt(max(0,1-(1-c_)**2.2));sw=math.radians(30*(1-float(ss(0,.24,u_))))
            top=st[-1];o=np.array([s*math.sin(t+sw),-math.cos(t+sw),0]);on=np.array([s*math.sin(t),-math.cos(t),0]);col=[*st,top+on*.0022+np.array([0,0,.0022])];p=top+on*.0052+np.array([0,0,.0004]);col.append(p);d=nz(o*.8+np.array([0,0,-.6]));h=L/(nVv-1);n=None
            for k in range(1,nVv):
                q=p+d*h;x=TD.find_nearest(Vector(q));nn=np.array(x[1]);nn=nn if nn@(np.array(x[0])-np.array([0,nc[1],1.25]))>0 else -nn;off=mix(.0065,.0125,float(ss(0,.35,k/nVv)));dist=(q-np.array(x[0]))@nn
                q=q+nn*(off-dist)*(1. if dist<off else .35);nd=nz(q-p);nd=nz(nd-nn*(nd@nn)*.6);d=nz(d*.5+nd*.5);p=q;col.append(p-nn*(.0016 if o_i else 0))
            if o_i:col=col[8:]
            else:col.append(col[-1]-nn*.0030)
            G.append(col)
        G=np.array(G)
        for _ in range(3):G[1:-1,3-3*o_i:]=(G[:-2,3-3*o_i:]+2*G[1:-1,3-3*o_i:]+G[2:,3-3*o_i:])/4
        c=np.ones(G.shape[:2]);
        if not o_i:c[:,-4]*=.80;c[2,6:-3]*=.8;c[:,-1]=.65
        WH.grid(G,c*(.6 if o_i else 1),mid=np.array([0,nc[1],1.25]),inner=bool(o_i))
for z in(1.350,1.318,1.287):p,n=onfront(0,z,.001);disc(WH,p,.0052,.0020,n,16,.92)
# ---------------------------------------------------------------- cuffs: crisp, turned up over the sleeve ends
for sd,s in(('L',1),('R',-1)):
    a0,a1=J['upperarm01.'+sd],J['lowerarm01.'+sd];ax=nz(a1-a0);L=np.linalg.norm(a1-a0);e1=nz(np.array([0,-1,0])-ax*(-ax[1]));e2=np.cross(ax,e1);m=(offA<.07)&(tt>.45)&(tt<.93)&(DP[:,0]*s>0);tm=tt[m].max();Q=DP[m&(np.abs(tt-(tm-.06))<.05)];cq=Q-a0;cc=np.array([(cq@e1).mean(),(cq@e2).mean()]);th=np.arctan2(cq@e2-cc[1],cq@e1-cc[0]);r=np.hypot(cq@e2-cc[1],cq@e1-cc[0]);B=np.linspace(-np.pi,np.pi,40,endpoint=False);rb=np.array([np.quantile(r[np.abs((th-b+np.pi)%(2*np.pi)-np.pi)<.25],.85) for b in B])
    for _ in range(3):rb=(np.roll(rb,1)+2*rb+np.roll(rb,-1))/4
    G=[];C=[]
    for dt,o,c in((-.034,.0005,.6),(-.0345,.0040,1),(-.031,.0052,.8),(-.014,.0056,1),(.003,.0058,1),(.0065,.0050,.85),(.0065,.0030,.7),(-.02,-.0010,.5)):G.append([a0+ax*(tm*L+dt)+e1*(cc[0]+math.cos(b)*(q+o))+e2*(cc[1]+math.sin(b)*(q+o)) for b,q in zip(B,rb)]);C.append([c]*40)
    WH.grid(G,np.array(C),wrap=True)
# ---------------------------------------------------------------- cap, in the straight head's space, then turned with the head
F=json.load(open(S_+'fit.json'));MH=Matrix(F['MH']);MHi=MH.inverted()                                   # she as she is designed now
for n_ in('Agnes_Hair','Agnes_Body','Agnes_Brows','Agnes_Lashes','Agnes_Eyes'):bpy.data.objects.remove(bpy.data.objects[n_])
with bpy.data.libraries.load(S_+'base.blend') as (a_,b_):b_.objects=['Agnes_Hair','Agnes_Body','Agnes_Eyes']
[bpy.context.scene.collection.objects.link(o) for o in b_.objects];hO=bpy.data.objects['Agnes_Hair'];BN=np.array([v.co for v in bpy.data.objects['Agnes_Body'].data.vertices]);dB=BN-BV;print('BODY moved',np.abs(dB).max().round(4))
kB=KDTree(len(BV));[kB.insert(v,i) for i,v in enumerate(BV)];kB.balance()
def warp(P):                                                  # from the body it was draped on to this one
    P=np.array(P,float)
    if np.abs(dB).max()<2e-4:return P
    o=np.empty_like(P)
    for i,p in enumerate(P):
        q=kB.find_n(Vector(p),28);w=np.array([1/(d+.012)**2 for _,_,d in q]);o[i]=p+(dB[[j for _,j,_ in q]]*w[:,None]).sum(0)/w.sum()
    return o
HV=np.array([MHi@v.co for v in hO.data.vertices]);HF=[tuple(p.vertices) for p in hO.data.polygons];TH=BVHTree.FromPolygons(HV.tolist(),HF)
E=(np.array(F['eye'][0])+np.array(F['eye'][1]))/2;hc=np.array([0,E[1]+.085,E[2]+.020]);tilt=math.radians(28);n=48
def base(psi,back=0.):
    d=Vector((math.sin(psi),-math.sin(tilt-back)*math.cos(psi),math.cos(tilt-back)*math.cos(psi)));h=TH.ray_cast(Vector(hc)+d*.3,-d);r=.3-h[3] if h[0] else .11;return r,np.array(d)
PS=np.linspace(-1.02,1.02,n+1);RB=np.array([base(p)[0] for p in PS]);
for _ in range(8):RB[1:-1]=(RB[:-2]+2*RB[1:-1]+RB[2:])/4
W=[];rows=[0,.004,.014,.028,.042,.054,.060]
for p,r in zip(PS,RB):
    d=base(p)[1];b=hc+d*(r-.0045);k=math.cos(p);hgt=mix(.70,1.,float(ss(.35,1,k)));up=nz(d*.55+np.array([0,-.10,1.])*.75);W.append([b+up*h*hgt for h in rows])
W=np.array(W);CP.grid(np.concatenate([W,W[:,-1:]+np.array([0,.0022,0])],1),np.broadcast_to([.75,1,1,1,1,.97,.8,.8],(n+1,8)),mid=hc)                 # inner stiff band
bk=np.array([0,.0024,0]);CP.grid(np.concatenate([W+bk],1)[:, :],.62,mid=hc,inner=True)
T=np.array([[W[i,j]+nz(W[i,j]-hc-np.array([0,0,.10]))*.0+np.array([0,-1,0])*(.0026+.0012*math.sin(j*.9))+np.array([math.sin(PS[i]),0,0])*.0022 for j in range(5)] for i in range(n+1)]);T2=np.concatenate([T[:,:1]+np.array([0,.0024,0]),T,T[:,-1:]+np.array([0,.0024,.0006])],1);CP.grid(T2,np.broadcast_to([.7,1,1,1,.86,1,.75],(n+1,7)),mid=hc)      # turned-up fold in front of it
Bk=[]                                                         # soft crown behind, down onto the hair
for i,p in enumerate(PS):
    t0=W[i,5]+bk;r,d=base(p*.92,back=math.radians(52));e=hc+d*(r+.001);e=mix(e,W[i,1]+bk*2,float(ss(.70,1.,abs(p)/1.02)));pl=.0022*math.sin(p*26);row=[]
    for j in range(9):
        f=j/8;q=mix(t0,e,f);q=q+np.array([0,0,.020*math.sin(f*math.pi)*math.cos(p)+pl*math.sin(f*math.pi)]);h=TH.ray_cast(Vector(q+np.array([0,0,.2])),Vector((0,0,-1)));q[2]=max(q[2],(h[0].z+.002) if h[0] else -9);row.append(q)
    Bk.append(row)
CP.grid(np.array(Bk),.93,mid=hc)
def face(x,z):
    i=np.argmin(np.abs(T[:,2,0]-x));i=min(max(i,1),n-1);xs=T[:,2,0];k=np.interp(x,xs,range(n+1));a=int(min(k,n-1));u_=k-a;c=T[a]*(1-u_)+T[a+1]*u_;return np.array([x,np.interp(z,c[:,2],c[:,1])-.0008,z])
zm=(T[n//2,0,2]+T[n//2,4,2])/2+.001
for hw,hh in((.0036,.0125),(.0125,.0036)):RD.grid(np.array([[face(x,zm+z)-np.array([0,.0002 if hw>hh else 0,0]) for x in np.linspace(-hw,hw,7)] for z in np.linspace(-hh,hh,7)]),1.,mid=hc)
for m in(CP,RD):m.v=[list(MH@Vector(p)) for p in m.v];m.g=[(a,b,np.array(MH@Vector(c)) if c is not None else c,i) for a,b,c,i in m.g]
# faces look outwards
def orient(m):
    P=np.array(m.v)
    for a,b,mid,inner in m.g:
        if isinstance(mid,str):continue
        f=np.array(m.f[a:b]);n=np.cross(P[f[:,2]]-P[f[:,0]],P[f[:,3]]-P[f[:,1]]);d=P[f].mean(1)-mid
        if ((n*d).sum()<0)!=inner:m.f[a:b]=[t[::-1] for t in m.f[a:b]]
out={}
for k,m in(('white',WH),('metal',MT),('cap',CP),('red',RD),('skirt',SK)):orient(m);out.update({k+'_v':np.array(m.v),k+'_f':np.array(m.f),k+'_c':np.array(m.c)})
_a=np.degrees(np.arctan2(DP[:,0],-(DP[:,1]-nc[1])));_cut=np.array([p[2]>zn(a)-float(np.interp(abs(a),[18,30,45],[-.02,.010,.036])) and np.hypot(p[0],p[1]-nc[1])<.096 for p,a in zip(DP,_a)])     # nothing of the dress inside the collar
DF=np.array([f for f in DF if not _cut[f].any()])
DP=warp(DP);nl_=warp([[0,nc[1]-.05,zf.min()]])[0][2]
for k in('white','metal','skirt'):out[k+'_v']=warp(out[k+'_v'])
np.savez(S_+'cloth.npz',DP=DP,DF=DF,nlz=nl_,**out);print('BUILT',{k:len(v) for k,v in out.items() if k.endswith('_v')},'collar z',zf.min(),zf.max())
if '--view' in sys.argv:
    from view import view
    COL=dict(white=(.75,.74,.71),metal=(.6,.6,.62),cap=(.78,.77,.74),red=(.5,.02,.02),skirt=(.035,.055,.12))
    def mat(n,c):m=bpy.data.materials.new(n);m.use_nodes=True;q=m.node_tree.nodes['Principled BSDF'];q.inputs[0].default_value=(*c,1);q.inputs['Roughness'].default_value=.8;return m
    [setattr(v,'co',p) for v,p in zip(dress.data.vertices,DP)]
    dress.data.materials.append(mat('navy',COL['skirt']))
    for k in COL:me=bpy.data.meshes.new(k);me.from_pydata(out[k+'_v'].tolist(),[],[tuple(map(int,f)) for f in out[k+'_f']]);me.shade_smooth();me.materials.append(mat(k,COL[k]));o=bpy.data.objects.new(k,me);bpy.context.scene.collection.objects.link(o)
    bpy.context.scene.view_settings.view_transform='AgX';view(S_+'v2',size=(800,800))
