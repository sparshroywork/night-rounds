# Sister Agnes' new face: blender -b --factory-startup -P tools/blender/agnes_face.py -- [preview-folder] [notex]
# Takes the front of the head out of assets/hd/nurse.glb, sculpts it by formula (wide grin, round eyes, hollow cheeks), models
# teeth, gums, tongue and eyes, paints colour/normal/roughness from numbers alone, writes assets/hd/face.glb + face_*.webp
import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from kit import *
import bpy,bmesh,math,subprocess,time,shutil
import numpy as np
from mathutils import Vector,bvhtree
ROOT=os.path.abspath(HERE+'../..')+os.sep;HD=ROOT+'assets/hd/';PRE=ARGS[0] if ARGS else None;FAST='notex' in ARGS;T0=time.time()
rs=np.random.RandomState(13)
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((np.asarray(x,float)-a)/(b-a),0,1))
mix=lambda a,b,k:a+(b-a)*k
gs=lambda d,s:np.exp(-(d/s)**2)
bpy.ops.wm.read_factory_settings(use_empty=True);D=bpy.data;C=bpy.context;sc=C.scene
bpy.ops.import_scene.gltf(filepath=HD+'nurse.glb')
src=D.objects['OldLady'];rig=D.objects['Nurse'];HEAD=(rig.matrix_world@rig.data.bones['head'].head_local).copy()
HB={'head','head_L','head_R','Brow1_L','Brow1_R','Brow2_L','Brow2_R','eye.L','eye.R','lolid.L','lolid.R','uplid.L','uplid.R','Mouth_L','Mouth_R'}
gn={g.index:g.name for g in src.vertex_groups}
# ---------------------------------------------------------------- the piece that is replaced
CUTY=-.112;CUTZ=1.379      # in front of the ears; the same test is used by hd/agnes-face.js to take the old face off the body
bm=bmesh.new();bm.from_mesh(src.data);bm.transform(src.matrix_world);dl=bm.verts.layers.deform.active;hl=bm.verts.layers.float.new('hw')
for v in bm.verts:v[hl]=sum(w for g,w in v[dl].items() if gn[g] in HB)
ow=set();[ow.update(gn[g] for g,w in v[dl].items() if gn[g] not in HB and w>.01) for v in bm.verts if v.co.z>CUTZ and v.co.y<CUTY];print('other bones here',ow)
bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-6)
seen=set();keep=set()
for v in bm.verts:
    if v in seen:continue
    st=[v];seen.add(v);c=[]
    while st:
        a=st.pop();c.append(a)
        for e in a.link_edges:
            o=e.other_vert(a)
            if o not in seen:seen.add(o);st.append(o)
    if len(c)>3000:keep=set(c)
old_n={}
bm.normal_update()
bad=[f for f in bm.faces if not all(v in keep and v.co.z>CUTZ and v.co.y<CUTY for v in f.verts)]
nrm={tuple(round(x,6) for x in v.co):v.normal.copy() for v in keep}
uvl=bm.loops.layers.uv.active;OUV={tuple(round(x,6) for x in v.co):v.link_loops[0][uvl].uv.copy() for v in keep if v.link_loops}
bmesh.ops.delete(bm,geom=bad,context='FACES')
bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS')
V0=np.array([v.co for v in bm.verts]);x,y,z=V0.T
AX=-.090;UU=.112
Tq=np.array([p for p in V0 if not(abs(p[0])<.0235 and 1.4385<p[2]<1.512) and not(abs(p[0])<.021 and 1.408<p[2]<1.4385) and not(np.hypot(abs(p[0])-.030,p[2]-1.4855)<.017) and p[2]>1.388])
Tt=np.arctan2(Tq[:,0],-(Tq[:,1]-AX))*UU;Tr=np.hypot(Tq[:,0],Tq[:,1]-AX)
def radius(u,z,s=.0085):
    out=np.empty(len(u))
    for i in range(0,len(u),2000):
        a=Tt[None]-u[i:i+2000,None];b=Tq[None,:,2]-np.clip(z[i:i+2000,None],1.390,1.56);w=np.exp(-(a*a+b*b)/(2*s*s))+1e-9*np.exp(-(a*a+b*b)/(2*.03**2))+1e-14
        # local plane
        S=lambda q:(w*q).sum(1);M=np.stack([np.stack([S(1+0*a),S(a),S(b)],-1),np.stack([S(a),S(a*a)+1e-9*S(1+0*a)*1e-2,S(a*b)],-1),np.stack([S(b),S(a*b),S(b*b)+1e-9*S(1+0*a)*1e-2],-1)],1)
        v=np.stack([S(Tr[None]+0*a),S(Tr[None]*a),S(Tr[None]*b)],-1);out[i:i+2000]=np.linalg.solve(M,v[...,None])[:,0,0]
    return out
# the old mouth bag goes: faces well behind the sheet
fc=list(bm.faces);FC=np.array([f.calc_center_median() for f in fc]);dep=radius(np.arctan2(FC[:,0],-(FC[:,1]-AX))*UU,FC[:,2])-np.hypot(FC[:,0],FC[:,1]-AX)
bag=[f for f,c,k in zip(fc,FC,dep) if abs(c[0])<.034 and 1.396<c[2]<1.437 and k>.0060]
bmesh.ops.delete(bm,geom=bag,context='FACES');bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS')
bmesh.ops.join_triangles(bm,faces=bm.faces,angle_face_threshold=3.14,angle_shape_threshold=3.14)
# keep one connected sheet
big=None;seen=set()
for v in bm.verts:
    if v in seen:continue
    st=[v];seen.add(v);c=[]
    while st:
        a=st.pop();c.append(a)
        for e in a.link_edges:
            o=e.other_vert(a)
            if o not in seen:seen.add(o);st.append(o)
    if big is None or len(c)>len(big):big=c
big=set(big);bmesh.ops.delete(bm,geom=[v for v in bm.verts if v not in big],context='VERTS')
def loops(bm):
    be={e for e in bm.edges if e.is_boundary};out=[]
    while be:
        e=be.pop();lp=[e.verts[0],e.verts[1]]
        while True:
            n=[x for x in lp[-1].link_edges if x in be]
            if not n:break
            be.discard(n[0]);lp.append(n[0].other_vert(lp[-1]))
        out.append(lp[:-1] if lp[0]==lp[-1] else lp)
    return sorted(out,key=len,reverse=True)
LP=loops(bm)
for l in LP:P=np.array([v.co for v in l]);print('loop',len(l),P.min(0).round(4),P.max(0).round(4))
mouth=next(l for l in LP if (lambda P:abs(P[:,0].mean())<.004 and P[:,2].min()>1.40 and P[:,2].max()<1.44 and abs(P[:,0]).max()<.045)(np.array([v.co for v in l])))
rim=max(LP,key=lambda l:np.ptp(np.array([v.co for v in l])[:,2]))
MP=np.array([v.co for v in mouth]);XC=abs(MP[:,0]).max()
# mouth line: middle between the upper and the lower rim
i0,i1=np.argmin(MP[:,0]),np.argmax(MP[:,0]);a,b=sorted((i0,i1));A=MP[a:b+1];Bk=np.concatenate([MP[b:],MP[:a+1]])
up,lo=(A,Bk) if A[:,2].mean()>Bk[:,2].mean() else (Bk,A)
f=lambda L,x:np.interp(x,L[np.argsort(L[:,0]),0],L[np.argsort(L[:,0]),2]);zm=lambda x:(f(up,np.clip(x,-XC,XC))+f(lo,np.clip(x,-XC,XC)))/2
print('mouth corner x',XC,'z centre',f(up,0),f(lo,0),'z corner',f(up,XC),'verts',len(bm.verts),'faces',len(bm.faces))
rimP=np.array([v.co for v in rim]);rimN=[nrm.get(tuple(round(x,6) for x in v.co)) for v in rim];rimUV=np.array([OUV[tuple(round(x,6) for x in v.co)] for v in rim])
bm.verts.index_update();NV=len(bm.verts);RID={v.index for v in rim}
sl=bm.verts.layers.float.new('side');upset={tuple(p) for p in up};loset={tuple(p) for p in lo}
for v in bm.verts:
    p=tuple(np.array(v.co))
    v[sl]=1. if p in upset and p not in loset else -1. if p in loset and p not in upset else (1. if v.co.z>float(zm(v.co.x)) else -1.)
CO0=np.array([v.co for v in bm.verts]);me=D.meshes.new('face');bm.to_mesh(me);face=D.objects.new('face',me);sc.collection.objects.link(face)
m=face.modifiers.new('s','SUBSURF');m.levels=1;m.boundary_smooth='ALL'
with C.temp_override(object=face,active_object=face):bpy.ops.object.modifier_apply(modifier='s')
me=face.data;P0=np.empty(len(me.vertices)*3);me.vertices.foreach_get('co',P0);P0=P0.reshape(-1,3)
side=np.empty(len(P0));me.attributes['side'].data.foreach_get('value',side)
# outer edge back onto the old edge exactly
bm=bmesh.new();bm.from_mesh(me);bl=[l for l in loops(bm)];ol=max(bl,key=lambda l:np.ptp(np.array([v.co for v in l])[:,2]));RI=np.array([v.index for v in ol]);bm.free()
def near(p,L):
    a=L;b=np.roll(L,-1,0);d=b-a;t=np.clip(((p-a)*d).sum(1)/np.maximum((d*d).sum(1),1e-12),0,1);q=a+d*t[:,None];e=((q-p)**2).sum(1);i=e.argmin();return q[i],i,t[i],e[i]**.5
RIuv=[];RIn=[];k_=[int(i) for i in RI];bad_=0
for a,i in enumerate(k_):
    if i<NV:P0[i]=CO0[i];bad_+=i not in RID
for a,i in enumerate(k_):
    if i>=NV:p_,q_=k_[a-1],k_[(a+1)%len(k_)];bad_+=not(p_<NV and q_<NV);P0[i]=(P0[p_]+P0[q_])/2
print('OUT edge points',len(k_),'odd',bad_)
for i in RI:
    q,k,t,_=near(P0[i],rimP);P0[i]=q;k2=(k+1)%len(rimP);RIuv.append(rimUV[k]*(1-t)+rimUV[k2]*t);RIn.append((rimN[k].lerp(rimN[k2],t)).normalized() if rimN[k] and rimN[k2] else Vector((0,-1,0)))
def rimdist(P):
    out=np.full(len(P),9.)
    a=rimP;b=np.roll(rimP,-1,0)
    for p,q in zip(a,b):d=q-p;t=np.clip(((P-p)@d)/max(d@d,1e-12),0,1);out=np.minimum(out,np.linalg.norm(P-(p+t[:,None]*d),axis=1))
    return out
def normals(P):
    f=[tuple(p.vertices) for p in me.polygons];n=np.zeros_like(P)
    for k in(3,4):
        F=np.array([q for q in f if len(q)==k])
        if not len(F):continue
        a=P[F[:,2]]-P[F[:,0]];b=P[F[:,-1]]-P[F[:,1]] if k==4 else P[F[:,1]]-P[F[:,0]];c=np.cross(a,b)*(1 if k==4 else -1)
        for j in range(k):np.add.at(n,F[:,j],c)
    return n/np.maximum(np.linalg.norm(n,axis=1),1e-12)[:,None]
N0=normals(P0);RD=rimdist(P0);FREE=ss(.002,.016,RD)          # nothing moves at the edge
if (N0[:,1]>0).mean()>.5:N0=-N0
# ---------------------------------------------------------------- the sculpt
# The mouth is opened by moving its rim and letting the skin around it follow: positions are solved on the mesh (mean value
# weights over the unrolled face), so nothing folds or tears however far the corners travel.
tri=[];
for p in me.polygons:
    v=list(p.vertices)
    for i in range(1,len(v)-1):tri.append((v[0],v[i],v[i+1]))
tri=np.array(tri);U0=np.arctan2(P0[:,0],-(P0[:,1]-AX))*UU;Q0=np.stack([U0,P0[:,2]],1)
ed=np.concatenate([tri[:,[0,1]],tri[:,[1,2]],tri[:,[2,0]]]);ed=np.sort(ed,1);ue,cnt=np.unique(ed,axis=0,return_counts=True);bv=np.zeros(len(P0),bool);bv[ue[cnt==1].ravel()]=True
MI=np.array([i for i in np.where(bv)[0] if abs(P0[i,0])<.024 and 1.415<P0[i,2]<1.432 and RD[i]>.01]);xq=np.abs(U0[MI]).max();print('mouth rim',len(MI),'arc',xq)
def field(co2,fixed,vals,w3=None):
    n=len(P0);W=np.zeros((n,n));eps=1e-7
    for a,b,c in((0,1,2),(1,2,0),(2,0,1)):
        i,j,k=tri[:,a],tri[:,b],tri[:,c];e1=co2[j]-co2[i];e2=co2[k]-co2[i];l1=np.linalg.norm(e1,axis=1)+eps;l2=np.linalg.norm(e2,axis=1)+eps
        an=np.arccos(np.clip((e1*e2).sum(1)/(l1*l2),-1,1));t=np.tan(np.minimum(an,3.0)/2);np.add.at(W,(i,j),t/l1);np.add.at(W,(i,k),t/l2)
    W/=np.maximum(W.sum(1,keepdims=True),1e-12);A=np.eye(n)-W;A[fixed]=0;A[fixed,fixed]=1;B=np.zeros((n,vals.shape[1]));B[fixed]=vals[fixed];return np.linalg.solve(A,B)
_eye=np.minimum(*[np.hypot(P0[:,0]-s_*.0302,P0[:,2]-1.4862) for s_ in(1,-1)])
STILL=(bv|(_eye<.0205)|((np.abs(P0[:,0])<.0195)&(P0[:,2]>1.4405))|(P0[:,2]>1.474)|(np.abs(U0)>.088)|(P0[:,2]<1.388));STILL[MI]=False
MAPS={}
def mouthmap(g):
    if g in MAPS:return MAPS[g]
    t=U0[MI]/xq;at=np.abs(t);xc,zc,zu,zd=lipline(g);up_=side[MI]>0;v=Q0.copy()
    v[MI,0]=np.sign(t)*xc*at**.92;v[MI,1]=np.where(up_,zu+(zc-zu)*at**1.9,zd+(zc-zd)*at**2.5)
    fx=STILL.copy();fx[MI]=True;MAPS[g]=field(Q0,fx,v);return MAPS[g]
def jawk():
    t=np.abs(U0[MI])/xq;v=np.zeros((len(P0),1));v[MI,0]=np.where(side[MI]<0,1-t**3.2,0)
    ch=(P0[:,2]<1.409)&(np.abs(U0)<.040)&(P0[:,1]<-.150)&~bv;v[ch]=1;fx=bv|ch|(P0[:,2]>1.437)|(np.abs(U0)>.086);fx[MI]=True
    c3=Q0;return np.clip(field(c3,fx,v)[:,0],0,1)
EC=np.array([.0302,-.1822,1.4862]);ER=.0158                 # eyeballs, bigger than hers were
def lipline(g):                                              # half width, corner height, middle of the upper and lower rim
    return mix(.0500,.0700,g),mix(1.4400,1.4625,g),mix(1.4262,1.4275,g),mix(1.4150,1.4080,g)
def deform(P,sd,N,free,g=0.,j=0.,w=0.,b=0.,br=0.):
    x0,y,z=P.T;xc,zc,zu,zd=lipline(g);Qm=mouthmap(g);R0=np.hypot(x0,y-AX);mv=np.linalg.norm(Qm-Q0,axis=1)
    x=U0;t=np.clip(x/xq,-1,1);at=np.abs(t);d=RIMD
    R1=R0+(radius(Qm[:,0],Qm[:,1])-radius(U0,z))*ss(0,.004,mv)
    lip=gs(d,.0050);R1=R1-lip*np.where(sd>0,.0016,.0002)*(1+.5*g)
    P=np.stack([R1*np.sin(Qm[:,0]/UU),AX-R1*np.cos(Qm[:,0]/UU),Qm[:,1]],1)
    xcx=.118*math.sin(xc/UU)
    X=np.abs(P[:,0]);Z=P[:,2]
    W_=np.abs(np.arctan2(P[:,0],-(P[:,1]-AX))*UU);ra=lambda ca,cz,sx,sz:np.exp(-((W_-ca)/sx)**2-((Z-cz)/sz)**2)      # along the skin, not across the picture
    n=np.zeros(len(P));r=lambda cx,cz,sx,sz:np.exp(-((X-cx)/sx)**2-((Z-cz)/sz)**2)
    eye=np.hypot(X-EC[0],Z-EC[2])
    n-=.0052*gs(np.maximum(eye-.018,0),.012)*ss(.0135,.024,eye)*(1+.30*(Z<EC[2]))      # sunken sockets
    n+=.0030*np.exp(-((eye-.0235)/.0032)**2)*ss(1.487,1.472,Z)                    # bags under the eyes
    n+=.0036*r(.024,1.512,.020,.0055)*(1+.6*br)                                    # brow ridge
    n+=.0032*ra(.066,1.470,.018,.009)                                               # cheekbones
    n-=.0075*ra(.084,1.438,.020,.021)*(1-.25*g)                                     # hollow cheeks
    n-=.0042*ra(.096,1.520,.020,.022)                                               # temples
    n+=mix(.0030,.0062,g)*ra(.0530,1.4640,.0150,.0095)                              # flesh pushed up by the grin
    n+=.0030*r(0,1.392,.013,.011)                                                  # chin
    # folds from the nose round the corners of the mouth
    s=np.clip((Z-1.405)/.045,0,1);fx=mix(xc+.0045,.0190,s**1.5)+.0065*np.sin(s*3.14);fw=(Z>1.398)*(Z<1.462)*ss(1.398,1.412,Z)*ss(1.460,1.446,Z)
    n-=mix(.0034,.0048,g)*np.exp(-((W_-fx)/.0042)**2)*fw;n+=mix(.0016,.003,g)*np.exp(-((W_-fx-.008)/.0060)**2)*fw
    n+=.0011*np.sin((Z-1.52)*560+1.3*np.sin(X*60))*np.exp(-((Z-1.54)/.018)**2)*np.exp(-(X/.045)**2)*(1+.9*br)   # brow furrows
    n-=.0020*np.exp(-((X-.0075)/.0022)**2)*np.exp(-((Z-1.507)/.009)**2)*(1+br)
    P+=N*n[:,None]*free[:,None]
    # nose: thinner, pinched
    nk=np.exp(-((Z-1.462)/.022)**2)*(P[:,1]<-.213);P[:,0]*=1-.16*nk*ss(-.213,-.228,P[:,1])
    # brow lifted in the middle, pressed down outside
    P[:,2]+=br*(.0045*r(.012,1.513,.012,.010)-.0030*r(.038,1.512,.013,.009))*free
    # eyes: round, no lid over the iris
    for s_ in(1,-1):
        c=EC*np.array([s_,1,1]);dx=P[:,0]-c[0];dzz=P[:,2]-c[2];rr=np.hypot(dx,dzz);an=np.arctan2(dzz,dx*s_)
        ohw,ohh=.0091,np.where(dzz>0,.0030,.0036);o=1/np.sqrt((np.cos(an)/ohw)**2+(np.sin(an)/ohh)**2)   # old opening
        hw,hu,hl_=.0134,mix(.0122,.0138,w),mix(.0112,.0124,w);hu,hl_=mix(hu,-.0060,b),mix(hl_,.0048,b)
        hh=np.where(dzz>0,hu*(1.05 if s_>0 else .93),hl_*(.96 if s_>0 else 1.08))*(1+.05*np.sin(an*3+s_))
        nz_=hh*np.sin(an)/1.0;nx_=hw*np.cos(an)*np.sign(1)
        m_=(P[:,1]<-.12)
        kk=np.where(m_,1-ss(1.0,2.35,rr/np.maximum(o,1e-6)*np.where(rr<.03,1,9)),0)
        # ratio of distance to the old opening; ring at 1 goes to the new rim, fades out by 2.35 openings (or .028)
        kk=np.where(rr<=o*1.02,1,1-ss(0,1,(rr-o)/np.maximum(.0285-o,1e-4)))*m_*(rr<.0285)
        P[:,0]+=(np.sign(1)*(nx_*s_)-o*np.cos(an)*s_)*kk;P[:,2]+=(nz_*np.where(dzz>0,1,1)-o*np.sin(an))*kk
        v=P-c;L=np.linalg.norm(v,axis=1);lim=ER+.0005+.0006*ss(.0,.004,np.hypot(v[:,0],v[:,2])-.0125);u=(rr<.030)&m_&(L<lim+.0012)
        # lie on the eyeball
        fy=c[1]-np.sqrt(np.maximum((lim)**2-v[:,0]**2-v[:,2]**2,0));on=(rr<.024)&m_
        close=kk**.8*on*(1-ss(.0132,.0168,np.hypot(v[:,0],v[:,2])));P[:,1]=np.where(on,mix(P[:,1],np.minimum(P[:,1],fy) if False else fy,close),P[:,1])
        v=P-c;L=np.linalg.norm(v,axis=1);u=m_&(L<ER+.0007)&(rr<.03);P[u]=c+v[u]/L[u][:,None]*(ER+.0007)
    if j:
        th=.40*j;k=JK
        P=hinge(P,th*k);P[:,0]*=1-.10*j*k*ss(.02,.05,np.abs(P[:,0]))
        # upper lip curls off the teeth
        u=gs(d,.012)*(sd>0)*(at<1);P[:,2]+=.0032*j*u*(1-at**3);P[:,1]-=.0010*j*u
    return P
DEG=np.zeros(len(P0));np.add.at(DEG,ue[:,0],1);np.add.at(DEG,ue[:,1],1)
def relax(P,m,n,lam=.5):                                      # evens out the skin where it was pulled hardest
    P=P.copy()
    for _ in range(n):
        a=np.zeros_like(P);np.add.at(a,ue[:,0],P[ue[:,1]]);np.add.at(a,ue[:,1],P[ue[:,0]]);P+=(a/DEG[:,None]-P)*(lam*m)[:,None]
    return P
def finish(P):
    ci=MI[np.argmax(np.abs(U0[MI]))];cx,cz=abs(P[ci,0]),P[ci,2];cy=P[ci,1]
    d=np.sqrt((np.abs(P[:,0])-cx)**2+(P[:,1]-cy)**2+(P[:,2]-cz)**2);P=relax(P,(1-ss(.012,.034,d))*~bv,40)
    P=relax(P,(1-ss(.012,.030,RIMD))*~bv*(np.abs(P0[:,0])>.012),5)
    e=np.minimum(*[np.linalg.norm(P-EC*np.array([s_,1,1]),axis=1) for s_ in(1,-1)]);q=np.hypot(np.abs(P0[:,0])-EC[0],P0[:,2]-EC[2]);P=relax(P,ss(.006,.012,q)*(1-ss(.026,.036,q))*(P0[:,1]<-.15)*~bv,5)
    for s_ in(1,-1):
        v=P-EC*np.array([s_,1,1]);L=np.linalg.norm(v,axis=1);u=L<ER+.0005;P[u]=EC*np.array([s_,1,1])+v[u]/L[u][:,None]*(ER+.0005)
    return P
PIV=np.array([0,-.100,1.462])
def hinge(P,th):
    c,s=np.cos(th),np.sin(th);dy=P[:,1]-PIV[1];dz=P[:,2]-PIV[2];o=P.copy();o[:,2]=PIV[2]+dz*c+dy*s;o[:,1]=PIV[1]+dy*c-dz*s*.75;return o
RIMD=np.min(np.linalg.norm(P0[:,None,:]-P0[None,MI,:],axis=2),1);JK=jawk()
F=lambda **k:finish(deform(P0,side,N0,FREE,**k))
FACES=[tuple(p.vertices) for p in me.polygons];BASE=F();KEYS={'jaw':dict(j=1.),'grin':dict(g=1.),'wide':dict(w=1.),'blink':dict(b=1.),'brow':dict(br=1.)}
SH={k:F(**a) for k,a in KEYS.items()};SH_jg=F(j=1.,g=1.)
# ---------------------------------------------------------------- teeth, gums, tongue, throat
class M:                                                      # vertices, faces, uv per vertex, base shade, how far each follows the jaw
    def __init__(s):s.v=[];s.f=[];s.uv=[];s.c=[];s.j=[]
    def grid(s,P,uv,c,j,wrap=False,flip=False):
        n,m=P.shape[:2];o=len(s.v);s.v+=list(P.reshape(-1,3));s.uv+=list(np.broadcast_to(uv,(n,m,2)).reshape(-1,2));s.c+=list(np.broadcast_to(c,(n,m)).ravel());s.j+=list(np.broadcast_to(j,(n,m)).ravel())
        for i in range(n-1):
            for k in range(m if wrap else m-1):
                a,b=o+i*m+k,o+i*m+(k+1)%m;q=(a,b,b+m,a+m);s.f.append(q[::-1] if flip else q)
        return o
MO=M();SK=lambda w,z,d:(lambda R:np.stack([R*np.sin(np.asarray(w)/UU),AX-R*np.cos(np.asarray(w)/UU),np.broadcast_to(z,np.shape(R))],-1))(radius(np.atleast_1d(np.asarray(w,float)),np.broadcast_to(np.asarray(z,float),np.shape(np.atleast_1d(w))).copy())-d)
_,ZC,ZU,ZD=lipline(.55);XT=.063
curve=lambda w,up_:(ZU+(ZC-ZU)*(np.abs(w)/XT)**1.9) if up_ else (ZD+(ZC-ZD)*(np.abs(w)/XT)**2.5)
RG=np.random.RandomState(5);TEETH=[]
for up_ in(1,0):
    for s_ in(1,-1):
        w=.0002 if up_ else .0
        for k in range(9 if up_ else 10):
            wd=((.0074,.0064,.0068,.0062,.0062,.0066,.0066,.0062,.006) if up_ else (.0050,.0054,.0060,.0060,.0062,.0062,.0062,.006,.0058,.0056))[k]*RG.uniform(.88,1.1)
            c=w+wd/2;w+=wd+RG.choice([.0002,.0004,.0008,.0016],p=[.3,.35,.22,.13])
            if c>.0465:break
            if (up_,s_,k) in((1,-1,3),(0,1,2),(0,-1,5),(1,1,6)):continue              # missing teeth
            TEETH.append((up_,s_*c,wd,k))
for up_,c,wd,k in TEETH:
    g=curve(c,up_);open_=curve(c,1)-curve(c,0);root=g+(.0008 if up_ else .0000);L=open_*(.60 if up_ else .52)+.0016+RG.uniform(-.0014,.0022)
    if (up_,k) in((1,2),(0,3)):L+=.0022
    if (up_,k)==(1,0) and c>0:L-=.0022                                                # one broken front tooth
    sg=-1 if up_ else 1;tl=RG.uniform(-.13,.13);tw=RG.uniform(-.3,.3);push=RG.uniform(-.0009,.0009);pt=RG.uniform(.55,.95) if k in(2,3) else RG.uniform(.8,1.05)
    T_=np.array([-.16,.12,.38,.62,.84,.96,1.0]);WF=np.array([.62,.80,.97,1.,.97*mix(1,pt,.5),.86*pt,.55*pt]);TH=np.array([.0050,.0054,.0050,.0042,.0030,.0021,.0010])
    a=np.linspace(0,2*np.pi,8,endpoint=False)+np.pi/8;cx=np.sign(np.cos(a))*np.abs(np.cos(a))**.62;cy=np.sign(np.sin(a))*np.abs(np.sin(a))**.75
    sw=c/UU*.96;e1=np.array([math.cos(sw),math.sin(sw),0]);e2=np.array([math.sin(sw),-math.cos(sw),0]);e1,e2=e1*math.cos(tw)+e2*math.sin(tw),e2*math.cos(tw)-e1*math.sin(tw)
    b=SK(c,root,.0060+.0048*float(ss(.028,.047,abs(c)))+(.0012 if not up_ else 0)-push)[0];P=np.empty((len(T_)+1,8,3));tipn=RG.uniform(-.0009,.0009)
    for i,t in enumerate(T_):
        q=b+np.array([0,0,1.])*sg*L*t+e1*(tl*L*t)+e2*(.0009*math.sin(t*2.6));P[i]=q+cx[:,None]*e1*wd/2*WF[i]+cy[:,None]*e2*TH[i]/2+np.array([0,0,1.])*(cx*tipn*(t>.8))[:,None]
    P[-1]=P[-2].mean(0)+np.array([0,0,1.])*sg*.0002
    col=RG.randint(8);uu=(col+.5+.46*np.where(cy>0,cx,cx*.9))/8;vv=.5+.5*np.clip(np.append(T_,1.),.02,.98)[:,None];sh=np.where(cy>0,1,.45)[None]*np.append(ss(-.1,.35,T_)*.55+.45,1.)[:,None]*(1-.55*ss(.020,.060,abs(c)))
    MO.grid(P,np.stack(np.broadcast_arrays(uu[None],vv),-1),sh,0 if up_ else 1,wrap=True,flip=not up_)
ws=np.linspace(-.056,.056,67);wd_=.0052*ss(.028,.050,np.abs(ws))
for up_ in(1,0):                                               # gums, bulging round every root
    g=curve(ws,up_);sg=1 if up_ else -1;t_=np.linspace(0,1,7);P=np.empty((7,67,3));near_=np.full(67,1.)
    for u,c,wd,k in TEETH:
        if u==up_:near_=np.minimum(near_,np.abs(ws-c)/(wd/2))
    near_=np.clip(near_,0,1.25)
    for i,t in enumerate(t_):
        z_=g+sg*(-.0026*near_**2+.0010+.0115*t);d=.0052-.0024*np.sin(min(t*1.5,1)*math.pi)*(1-.5*near_)+.0006*(1-near_)-.0004+(.006*max(0,t-.6));d=d if i else d+.0042
        P[i]=SK(ws,z_,d+wd_+(.0012 if not up_ else 0))
    fade=(1-.6*ss(.022,.062,np.abs(ws)))[None]
    MO.grid(P,np.stack(np.broadcast_arrays((ws*7)[None]+.5,(.05+.4*t_)[:,None]),-1),fade*(1-.75*ss(.45,1.,t_))[:,None],0 if up_ else 1,flip=not up_)
def shell(up_,n=9):                                            # palate or floor of the mouth, running back into the throat
    P=np.empty((n,25,3));w=np.linspace(-.056,.056,25)
    for i in range(n):
        t=i/(n-1);e=SK(w,curve(w,up_)+(.010 if up_ else -.010),.0072+.0045*ss(.030,.056,np.abs(w)));c=np.array([0,-.128,1.436]);q=mix(e,c+np.stack([w*.22,0*w,(.012 if up_ else -.012)*np.sqrt(np.maximum(1-(w/.067)**2,0))],-1),t);q[:,2]+=(.006 if up_ else -.004)*math.sin(t*math.pi);P[i]=q
    t=np.linspace(0,1,n)[:,None];MO.grid(P,np.stack(np.broadcast_arrays((w*7)[None]+.5,.05+.4*t),-1),.30*(1-t)**1.3+.015,(0 if up_ else 1)*(1-.8*t),flip=bool(up_))
shell(1);shell(0)
a=np.linspace(0,2*np.pi,14,endpoint=False);P=np.empty((13,14,3));sh=np.empty((13,14))         # tongue
for i in range(13):
    t=i/12;r_=.0165*math.sin(min(1,.07+t*1.25)*math.pi/2)**.6*(1-.25*t) if t>0 else .0008;y_=-.1905+.055*t
    P[i]=np.stack([r_*np.cos(a),np.full(14,y_),1.4085+.0035*math.sin(t*2.2)+r_*.36*np.sin(a)-.0016*np.exp(-(np.cos(a)/.22)**2)*(np.sin(a)>0)],1);sh[i]=(.75-.6*t)*(.7+.3*np.sin(a))
MO.grid(P,np.stack(np.broadcast_arrays((.5+P[...,0]*9),(.05+.4*np.linspace(0,1,13))[:,None]),-1),sh,.92,wrap=True)
MP_=np.array(MO.v);MJ=np.array(MO.j);MC=np.clip(np.array(MO.c),0,1);MUV=np.array(MO.uv)
MJP=hinge(MP_,.40*MJ)
print('OUT mouth tris',sum(2 for f in MO.f),'teeth',len(TEETH))
# ---------------------------------------------------------------- eyes: ball, and a clear cornea over it
def eyeball(r,rings,seg,cor=0.,front=math.pi):
    v=[];f=[];uv=[]
    for i in range(rings+1):
        a=front*(i/rings)**1.25
        for k in range(seg):
            q=2*math.pi*k/seg;x_=math.sin(a)*math.cos(q);z_=math.sin(a)*math.sin(q);rr=r+(cor*(1-ss(0,.0082/r,math.sin(a))) if a<1.5 else 0)
            v.append((x_*rr,-math.cos(a)*rr,z_*rr));m_=(a/math.pi if a>1.5 else math.sin(a)*.5);m_=min(m_,.5);uv.append((.5+m_*math.cos(q),.5+m_*math.sin(q)))
    for i in range(rings):
        for k in range(seg):f.append((i*seg+k,i*seg+(k+1)%seg,(i+1)*seg+(k+1)%seg,(i+1)*seg+k))
    return np.array(v),f,np.array(uv)
EYE=eyeball(ER,11,30,0.,1.95);COR=eyeball(ER+.00012,9,28,.0013,1.25)
# ---------------------------------------------------------------- previews in clay
def newmesh(n,v,f,mats=(),mi=None):
    me=D.meshes.new(n);me.from_pydata([tuple(p) for p in v],[],[tuple(int(i) for i in q) for q in f]);o=D.objects.new(n,me);sc.collection.objects.link(o)
    for m in mats:me.materials.append(m)
    for i,p in enumerate(me.polygons):
        p.use_smooth=True
        if mi is not None:p.material_index=int(mi[i])
    return o
def ball(n,c,r,rings=16,seg=28):
    v=[(c[0],c[1]-r,c[2])];f=[]
    for i in range(1,rings):
        a=math.pi*i/rings
        for k in range(seg):q=2*math.pi*k/seg;v.append((c[0]+r*math.sin(a)*math.cos(q),c[1]-r*math.cos(a),c[2]+r*math.sin(a)*math.sin(q)))
    for k in range(seg):f.append((0,1+(k+1)%seg,1+k))
    for i in range(rings-2):
        for k in range(seg):a=1+i*seg+k;b=1+i*seg+(k+1)%seg;f.append((a,b,b+seg,a+seg))
    return newmesh(n,v,f)
def setco(P):face.data.vertices.foreach_set('co',P.ravel());face.data.update()
def rig_view():
    for o in D.objects:
        if o.name in('OldLady','Hair','Cap','Icosphere') :o.hide_render=True
    sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.samples=16;sc.cycles.use_denoising=True;sc.view_settings.view_transform='AgX'
    cam=D.objects.new('cam',D.cameras.new('cam'));sc.collection.objects.link(cam);sc.camera=cam;cam.data.lens=95;cam.data.clip_start=.01
    sc.world=D.worlds.new('w');sc.world.use_nodes=True;sc.world.node_tree.nodes['Background'].inputs[0].default_value=(.01,.012,.015,1)
    l=D.lights.new('l','AREA');l.size=.05;l.energy=2.2;l.color=(1,.88,.7);lo=D.objects.new('l',l);sc.collection.objects.link(lo)
    return cam,lo
def shot(cam,lo,name,p,a=(0,-.12,1.48),li=(.16,-.75,1.62),w=520,h=640):
    a=Vector(a);cam.location=p;cam.rotation_euler=(a-Vector(p)).to_track_quat('-Z','Y').to_euler();lo.location=li;lo.rotation_euler=(a-Vector(li)).to_track_quat('-Z','Y').to_euler();sc.render.resolution_x=w;sc.render.resolution_y=h;sc.render.filepath=PRE+'/'+name;bpy.ops.render.render(write_still=True)
if 'dbg' in ARGS:
    E=ue;dl_=BASE-P0;m1=np.linalg.norm(dl_[E[:,0]]-dl_[E[:,1]],axis=1);q=(P0[E[:,0],0]>.03)&(P0[E[:,1],0]>.03)&(P0[E[:,0],2]<1.445)&(RIMD[E[:,0]]>.014);ix=np.where(q)[0];ix=ix[np.argsort(-m1[ix])][:14]
    for i in ix:a_,b_=E[i];print('line',P0[a_].round(4),P0[b_].round(4),'d mm',(dl_[a_]*1e3).round(1),(dl_[b_]*1e3).round(1),'N',N0[a_].round(1),N0[b_].round(1),'free',FREE[[a_,b_]].round(2))
CLAY=PRE and 'clay' in ARGS
if CLAY:
    eyes=[newmesh('e',EYE[0]+EC*np.array([s,1,1]),EYE[1]) for s in(1,-1)];mm=newmesh('mo',MP_,MO.f);mm_=lambda P:(mm.data.vertices.foreach_set('co',P.ravel()),mm.data.update())
    for p in face.data.polygons:p.use_smooth=True
    cam,lo=rig_view()
    for n,P in dict(base=BASE,grin=SH['grin'],scream=SH_jg,blink=SH['blink']).items():
        mm_(MJP if n=='scream' else MP_);setco(P);shot(cam,lo,'c_'+n+'.png',(0,-.72,1.47))
    if 'zoom' in ARGS:
        w_=face.modifiers.new('w','WIREFRAME');w_.thickness=.00025;w_.use_replace=False;cam.data.lens=300
        for n,P,a in(('z1',BASE,(.048,-.17,1.437)),('z2',SH['grin'],(.054,-.17,1.45)),('z3',SH_jg,(.054,-.17,1.44)),('z4',BASE,(.03,-.19,1.487))):setco(P);shot(cam,lo,n+'.png',(.25,-.75,1.45),a)
        subprocess.run(['ffmpeg','-v','error','-y',*sum([['-i',PRE+'/%s.png'%n] for n in('z1','z2','z3','z4')],[]),'-filter_complex','hstack=4',PRE+'/zoom.png']);sys.exit()
    mm_(MP_);setco(SH['grin']);shot(cam,lo,'c_three.png',(.42,-.6,1.47))
    subprocess.run(['ffmpeg','-v','error','-y',*sum([['-i',PRE+'/c_%s.png'%n] for n in('base','grin','scream','blink','three')],[]),'-filter_complex','hstack=5',PRE+'/clay.png'])
    sys.exit()
# ---------------------------------------------------------------- paint
# The skin is painted flat, on the unrolled face: u = arc round the head, v = height (stretched over the crown), both in metres.
zz=np.linspace(1.374,1.594,400);rr_=radius(np.zeros(400),zz,.012);rr_[zz>1.56]=np.nan
top=V0[np.abs(V0[:,0])<.012];top=top[top[:,2]>1.53];o_=np.argsort(top[:,2]);tz_=top[o_,2];ty_=np.hypot(top[o_,0],top[o_,1]-AX)
rr_=np.where(np.isnan(rr_),np.interp(zz,tz_,ty_),rr_);rr_=np.convolve(np.pad(rr_,6,'edge'),np.ones(13)/13,'valid')
SS=np.concatenate([[0],np.cumsum(np.hypot(np.diff(zz),np.diff(rr_)))]);SLEN=SS[-1];WW=.152
z2s=lambda z:np.interp(z,zz,SS);s2z=lambda q:np.interp(q,SS,zz)
def uvof(P):w=np.arctan2(P[:,0],-(P[:,1]-AX))*UU;return np.stack([.5+w/(2*WW),z2s(P[:,2])/SLEN],1)
TW,TH_=2048,1536;w1=(np.arange(TW)+.5)/TW*2*WW-WW;s1=(np.arange(TH_)+.5)/TH_*SLEN;W,Sg=np.meshgrid(w1,s1);Z=s2z(Sg);A=np.abs(W);PX,PY=2*WW/TW,SLEN/TH_
print('OUT texel mm',PX*1e3,PY*1e3)
rn=np.random.RandomState(21);fx,fy=np.meshgrid(np.fft.rfftfreq(TW)/PX,np.fft.fftfreq(TH_)/PY)
def noise(sx,sy=None,lo=None):                                 # soft noise with features of about s metres, mean 0, spread 1
    sy=sy or sx;h=np.exp(-2*np.pi**2*((fx*sx)**2+(fy*sy)**2))
    if lo:h=h-np.exp(-2*np.pi**2*(fx**2+fy**2)*lo**2)
    n=np.fft.irfft2(np.fft.rfft2(rn.randn(TH_,TW))*h,(TH_,TW));return (n-n.mean())/n.std()
def blur(a,sg):return np.fft.irfft2(np.fft.rfft2(a)*np.exp(-2*np.pi**2*((fx*sg)**2+(fy*sg)**2)),(TH_,TW))
def warp(k=.0012,s_=.004):return noise(s_)*k,noise(s_)*k
def worley(cell,seed,wx,wy):
    q=np.random.RandomState(seed);gx=np.floor((W+WW+wx)/cell).astype(int);gy=np.floor((Sg+wy)/cell).astype(int);n=int(2*WW/cell)+6;m=int(SLEN/cell)+6;J=q.rand(m+4,n+4,3)
    f1=np.full(W.shape,9.);f2=np.full(W.shape,9.);idv=np.zeros(W.shape)
    for i in(-1,0,1):
        for k in(-1,0,1):
            a,b=np.clip(gy+i+2,0,m+3),np.clip(gx+k+2,0,n+3);d=np.hypot((gx+k+J[a,b,0])*cell-(W+WW+wx),(gy+i+J[a,b,1])*cell-(Sg+wy));l=d<f1;f2=np.where(l,f1,np.minimum(f2,d));idv=np.where(l,J[a,b,2],idv);f1=np.where(l,d,f1)
    return f1,f2-f1,idv
def stroke(pts,ra,out=None):                                  # soft line: greatest 1-(d/r)^2 along a path
    out=np.zeros(W.shape) if out is None else out
    for(x,y),r_ in zip(pts,ra):
        i0,i1=int((y-r_)/PY),int((y+r_)/PY)+2;j0,j1=int((x+WW-r_)/PX),int((x+WW+r_)/PX)+2;i0,j0=max(i0,0),max(j0,0);i1,j1=min(i1,TH_),min(j1,TW)
        if i1<=i0 or j1<=j0:continue
        d=np.hypot(W[i0:i1,j0:j1]-x,Sg[i0:i1,j0:j1]-y)/r_;np.maximum(out[i0:i1,j0:j1],np.clip(1-d*d,0,1),out=out[i0:i1,j0:j1])
    return out
sEC=z2s(EC[2]);EW=math.atan2(EC[0],-(EC[1]-ER-AX))*UU;ew=A-EW*1.02;ez=Sg-sEC;ED=np.hypot(ew*.93,ez)
# mouth of the resting grin, measured on the finished surface
Qb=uvof(BASE)*np.array([2*WW,SLEN])-np.array([WW,0]);ring=Qb[MI];oi=np.argsort(ring[:,0]);U_=ring[side[MI]>0];L_=ring[side[MI]<0]
def edge(R):o=np.argsort(R[:,0]);return lambda w:np.interp(w,R[o,0],R[o,1])
eu,el=edge(U_),edge(L_);MW=np.abs(ring[:,0]).max();md=np.full(W.shape,9.)
band=(Z>1.385)&(Z<1.475)&(A<.085);bw,bs=W[band],Sg[band];dd=np.full(len(bw),9.)
for R in(U_,L_):
    R=R[np.argsort(R[:,0])]
    for p_,q_ in zip(R[:-1],R[1:]):
        d=q_-p_;t=np.clip(((bw-p_[0])*d[0]+(bs-p_[1])*d[1])/max(d@d,1e-12),0,1);dd=np.minimum(dd,np.hypot(bw-p_[0]-t*d[0],bs-p_[1]-t*d[1]))
md[band]=dd;inside=(A<MW)&(Sg<eu(W))&(Sg>el(W));md=np.where(inside,0,md);upper=Sg>(eu(np.clip(W,-MW,MW))+el(np.clip(W,-MW,MW)))/2
corner=np.exp(-((A-MW)/.012)**2-((Sg-z2s(1.443))/.012)**2)
# --- height, in millimetres
n_big,n_mid,n_fin=noise(.010),noise(.0035),noise(.0012);wx,wy=warp();H=.10*n_big+.11*n_mid+.045*n_fin
pores=noise(.00022,None,.00045);H-=.050*np.clip(pores,0,3)*(.6+.4*ss(-.5,1,n_big))
def grooves(ph,wd_=.25):p_=np.abs(((ph/np.pi)%1)-.5)*2;return np.exp(-((1-p_)/wd_)**2)
fore=ss(1.505,1.520,Z)*(1-ss(1.555,1.572,Z))*(1-ss(.050,.075,A));furrow=grooves((Sg+.0035*np.cos(W*38)+.0011*n_mid+.0022*n_big)*np.pi/.0068,.20)*fore
crow=grooves(np.arctan2(ez,ew)*np.pi*5.2+n_mid*.7,.18)*ss(.018,.023,ED)*(1-ss(.028,.044,ED))*ss(-.2,.9,ew/np.maximum(ED,1e-6))
bags=sum(np.exp(-((ED+.0006*n_mid-r_)/.0007)**2)*k_ for r_,k_ in((.0195,.9),(.0232,1.),(.0275,.7),(.0322,.35)))*ss(.004,-.006,ez)
lidf=np.exp(-((ED+.0003*n_mid-.0205)/.0009)**2)*ss(-.002,.008,ez)
purse=grooves(W*np.pi/.0036+n_mid*.9+ez*0,.2)*ss(.004,.007,md)*(1-ss(.012,.020,md))*(A<.045)
nl_=np.exp(-((md-.0125-.0012*n_mid)/.0014)**2)*upper*ss(.020,.034,A)+.8*np.exp(-((md-.0185-.0012*n_mid)/.0014)**2)*ss(.034,.046,A)
fine_w=grooves((W*.8+Sg*.35+.0016*n_big)*np.pi/.0021+n_mid*.8,.22)*ss(.048,.070,A)*(1-ss(1.47,1.50,Z))
fineb=grooves((Sg*.9-A*.45+.0016*n_big)*np.pi/.0017+n_mid*.9,.2)*ss(.028,.036,ED)*(1-ss(.060,.075,A))*(Z<1.478)*(Z>1.44)*(A>.02)
brk=ss(-.6,1.2,noise(.007));H-=.34*furrow+.30*crow+.42*bags+.38*lidf+.30*purse+.55*nl_+.10*fine_w*brk+.13*fineb*brk
# cracks and peeling
f1,e1,id1=worley(.0072,3,wx*1.6,wy*1.6);f2_,e2_,id2=worley(.0028,4,wx,wy)
cm=.85*ss(.35,1.7,noise(.009)+.7*np.exp(-((A-.055)/.03)**2-((Z-1.455)/.028)**2)+.7*fore+.5*np.exp(-(A/.02)**2-((Z-1.395)/.012)**2));cm=cm*ss(.018,.024,ED)*ss(.003,.007,md)
crack=np.clip((1-ss(.00012,.00055,e1))*cm+.75*(1-ss(.00008,.00035,e2_))*ss(.45,.9,cm),0,1)
lift=np.exp(-((e1-.0011)/.0008)**2)*cm;peel=ss(.80,.86,id2)*ss(.5,.9,cm)*ss(.0002,.0005,e2_)
H-=.42*crack+.16*peel;H+=.20*lift
# veins
vein=np.zeros(W.shape);big=np.zeros(W.shape);rv=np.random.RandomState(8)
def grow(x,y,a,L,r_,depth,sgn):
    n=int(L/.0006);pts=[];ra=[];bend=0;a0=a
    for i in range(n):
        t=i/n;bend=bend*.90+rv.randn()*.036-(a-a0)*.012;a+=bend;x+=math.cos(a)*.0006;y+=math.sin(a)*.0006
        if math.hypot(abs(x)-EW,y-sEC)<.0185 or (y<z2s(1.46) and abs(x)<.02):break
        pts.append((x,y));ra.append(max(r_*(1-.72*t)*(1+.18*math.sin(i*.45)),.00032))
        if depth and rv.rand()<.030:grow(x,y,a+rv.choice([-1,1])*rv.uniform(.45,1.1),L*rv.uniform(.35,.6),ra[-1]*.72,depth-1,sgn)
    stroke(pts,ra,vein)
    if r_>.0011:stroke(pts,[q*1.0 for q in ra],big)
for sgn in(1,-1):
    for x,z_,a,L,r_ in((.088,1.545,-2.2,.060,.00165),(.100,1.520,2.75,.060,.0016),(.080,1.556,-2.75,.055,.0014),(.098,1.500,-2.6,.040,.0013),(.040,1.560,-1.75,.050,.0015),(.014,1.556,-1.45,.050,.0014),(.095,1.470,3.0,.045,.0011),(.088,1.425,2.7,.040,.0011),(.070,1.398,2.3,.045,.0012),(.020,1.388,1.9,.018,.0009)):
        x+=rv.uniform(-.006,.006);z_+=rv.uniform(-.005,.005);a=(a if sgn>0 else math.pi-a)+rv.uniform(-.2,.2);grow(x*sgn,z2s(z_),a,L*rv.uniform(.85,1.2),r_,3,sgn)
    for k in range(13):                                         # small ones creeping out of the sockets
        q=rv.uniform(0,2*math.pi);grow(sgn*(EW+.0200*math.cos(q)),sEC+.0200*math.sin(q),(q if sgn>0 else math.pi-q)+rv.uniform(-.4,.4),rv.uniform(.012,.024),.00055,2,sgn)
vf=np.sqrt(vein);H+=.62*np.sqrt(big)*(.75+.25*n_mid)+.20*vf;halo=np.clip(blur(vf,.0011)*1.5,0,1)
# sores
sore=np.zeros(W.shape);srim=np.zeros(W.shape)
for x,z_,r_ in((.031,1.4555,.0030),(-.047,1.470,.0036),(-.058,1.452,.0023),(.066,1.478,.0026),(-.018,1.531,.0031),(.037,1.540,.0022),(.010,1.394,.0027),(-.030,1.399,.0024),(-.075,1.500,.0030),(.052,1.408,.0030),(.0045,1.518,.0016),(-.012,1.4035,.0015),(.078,1.448,.0022)):
    d=np.hypot(W-x,Sg-z2s(z_))+.00055*n_fin+.0009*n_mid;sore=np.maximum(sore,1-ss(r_*.55,r_,d));srim=np.maximum(srim,np.exp(-((d-r_*1.15)/(r_*.30))**2));
H+=.36*srim-.45*sore+.22*sore*np.clip(n_fin,-1,2)
# lips
lipm=1-ss(.0038,.0062,md+.0006*n_mid);lcr=grooves(W*np.pi/.0021+n_mid*.8,.2)*lipm;H+=.35*np.exp(-((md-.0030)/.0022)**2)-.40*lcr
# blood: smeared off the lips, run down the chin
patch_=noise(.006);bl=(1-ss(.0,1.,(md-.0006-.0050*np.clip(noise(.0030)+.8*patch_+.25,0,3))/.0016))*ss(-.75,.05,patch_+1.1*~upper+.9*corner)
bl=np.maximum(bl,.95*(1-ss(.35,.8,(md/.017)-.55*np.clip(noise(.0016,.0045)+.2*n_big,-1,2)))*(~upper)*(A<.047))
drip=np.zeros(W.shape);rd=np.random.RandomState(4)
for x,L,r_ in((-.034,.030,.0016),(-.026,.017,.0011),(-.017,.040,.0019),(-.006,.022,.0012),(.003,.042,.0016),(.0125,.026,.0021),(.023,.036,.0014),(.031,.020,.0017),(.040,.030,.0014),(-.043,.034,.0018)):
    y=float(el(x))-.001;pts=[];ra=[];X=x
    for i in range(int(L/.0004)):t=i*.0004/L;X+=.00016*math.sin(i*.09+x*900)+rd.randn()*.00006;pts.append((X,y-i*.0004));ra.append(r_*(1.15-.55*t+(.55 if t>.93 else 0)))
    stroke(pts,ra,drip)
for x,L in((.0075,.013),(-.0085,.008)):                         # and a thin one from each nostril
    pts=[(x+.0006*math.sin(i*.2),z2s(1.4425)-i*.0004) for i in range(int(L/.0004))];stroke(pts,[.0011]*len(pts),drip)
drip=ss(.05,.45,drip);bl=np.clip(np.maximum(bl,drip),0,1);spat=ss(2.35,2.6,noise(.0009))*np.exp(-(md/.020)**2);bl=np.maximum(bl,spat)
H=H*(1-.55*bl)+.16*blur(bl,.0004)+.22*drip
rimE=1-ss(.0150,.0172,np.hypot(ew*.98,ez*1.06));wetE=np.exp(-((ED-.0150)/.0022)**2)
# --- colour, sRGB 0..1
C3=lambda *c:np.array(c,float);col=np.empty(W.shape+(3,));col[:]=C3(.655,.610,.490);bl3=lambda c,k:col.__setitem__(slice(None),col+(C3(*c)-col)*np.clip(k,0,1)[...,None])
bl3((.745,.715,.610),.55*ss(-.2,1.6,n_big));bl3((.500,.500,.385),.55*ss(.0,1.7,noise(.013)));bl3((.545,.430,.400),.42*ss(.2,1.8,noise(.008)));bl3((.40,.36,.30),.25*ss(.7,2.0,n_mid))
bl3((.50,.45,.37),.45*np.exp(-((A-.082)/.026)**2-((Z-1.437)/.026)**2))
bl3((.56,.38,.33),.40*np.exp(-(A/.012)**2-((Z-1.452)/.012)**2))
sock=np.exp(-(np.maximum(ED-.0165,0)/(.0135+.0022*n_mid*.6))**2);bl3((.300,.185,.205),.86*sock*(1-.18*ss(0,.02,ez)));bl3((.150,.085,.095),.72*np.exp(-(np.maximum(ED-.0155,0)/.0062)**2));bl3((.34,.27,.16),.35*np.exp(-((ED-.031)/.007)**2)*ss(.4,-.6,ez/.03))
bl3((.33,.30,.36),.42*halo);bl3((.190,.130,.205),.82*vf*(.75+.25*ss(-1,1,n_mid)))
fold=np.clip(furrow*.8+crow*.8+bags+lidf+purse*.7+nl_*1.1+fine_w*.32*brk+fineb*.45*brk,0,1);bl3((.26,.18,.15),.55*fold)
bl3((.80,.77,.68),.50*lift);bl3((.17,.085,.07),.62*crack);bl3((.58,.40,.32),.42*peel)
col*=(.80-.05*n_big*.5)[...,None]*np.array([.95,.955,.88]);bl3((.42,.17,.13),.70*srim);bl3((.21,.045,.035),.92*sore);bl3((.62,.50,.24),.5*sore*ss(.6,1.4,n_fin))
bl3((.255,.120,.105),.85*lipm);bl3((.10,.02,.02),.72*lcr);bl3((.33,.105,.095),(.42+.40*ss(-.3,1.2,noise(.005)))*rimE*ss(.0128,.0150,ED))
blood=C3(.150,.012,.010)*(1+0*W[...,None])+(C3(.31,.028,.020)-C3(.150,.012,.010))*ss(-.6,1.4,n_mid)[...,None]*.7;thick=np.clip(bl,0,1)*(.80+.2*ss(-1,1,n_fin));col+=(blood-col)*(thick*.97)[...,None]
bl3((.20,.030,.030),.8*np.exp(-(md/.0014)**2)*(1-.5*ss(0,1,n_mid)))
col*=(1+.035*n_fin-.05*np.clip(pores,0,3))[...,None];nost=np.exp(-((A-.0085)/.0042)**2-((Z-1.4465)/.0030)**2);bl3((.06,.02,.02),.9*nost)
# --- roughness
R=.50+.06*n_mid+.05*n_big-.10*np.exp(-(A/.03)**2-((Z-1.52)/.03)**2)-.10*np.exp(-(A/.012)**2-((Z-1.46)/.02)**2)-.08*vf+.24*crack+.20*lift+.12*fold+.10*np.clip(pores,0,2)
R=mix(R,.24,lipm);R=mix(R,.17+.07*np.clip(n_fin,0,2),np.clip(bl,0,1)*.95);R=mix(R,.20,sore);R=mix(R,.13,np.clip(rimE*ss(.012,.0145,ED)+.6*wetE,0,1));R=mix(R,.62,np.clip(corner*1.6,0,1)*(md<.004));R=np.clip(R,.10,.95)
# --- fade into her old skin along the cut
tmp=(PRE or WORK)+'/';subprocess.run(['dwebp','-quiet',HD+'nurse_d.webp','-o',tmp+'nd.png'],check=True)
def load(p):i=D.images.load(p,check_existing=False);i.colorspace_settings.name='Non-Color';a=np.empty(i.size[0]*i.size[1]*4,np.float32);i.pixels.foreach_get(a);return a.reshape(i.size[1],i.size[0],4)
nd=load(tmp+'nd.png');hN,wN=nd.shape[:2];ruv=np.array(RIuv);rc=np.stack([nd[np.clip((ruv[:,1]*hN+dy).astype(int),0,hN-1),np.clip((ruv[:,0]*wN+dx).astype(int),0,wN-1),:3] for dy in(-6,0,6) for dx in(-6,0,6)]).mean(0)
rq=uvof(P0[RI])*np.array([2*WW,SLEN])-np.array([WW,0]);print('OUT old skin at the cut',rc.mean(0).round(3),rc.std(0).round(3))
sub=4;ww_,ss_=W[::sub,::sub],Sg[::sub,::sub];num=np.zeros(ww_.shape+(3,));den=np.zeros(ww_.shape);dm=np.full(ww_.shape,9.)
for i in range(len(rq)):
    p_,q_=rq[i],rq[(i+1)%len(rq)];d=q_-p_;t=np.clip(((ww_-p_[0])*d[0]+(ss_-p_[1])*d[1])/max(d@d,1e-12),0,1);e=np.hypot(ww_-p_[0]-t*d[0],ss_-p_[1]-t*d[1]);w_=1/(e*e+4e-6)**1.5*np.linalg.norm(d);dm=np.minimum(dm,e);num+=w_[...,None]*(rc[i]*(1-t[...,None])+rc[(i+1)%len(rq)]*t[...,None]);den+=w_
rp=np.array([[(p_[0]),p_[1]] for p_ in rq]);x_,y_=ww_.ravel(),ss_.ravel();ins=np.zeros(len(x_),bool);jj=len(rp)-1
for i in range(len(rp)):
    c_=((rp[i,1]>y_)!=(rp[jj,1]>y_))&(x_<(rp[jj,0]-rp[i,0])*(y_-rp[i,1])/(rp[jj,1]-rp[i,1]+1e-12)+rp[i,0]);ins^=c_;jj=i
dm=np.where(ins.reshape(dm.shape),dm,0);up2=lambda a:np.repeat(np.repeat(a,sub,0),sub,1);oldc=up2((num/den[...,None]));dm=up2(dm)
dark=ss(.40,.24,oldc.mean(-1));fd=ss(.0005,mix(.032,.011,dark),dm+.0035*n_mid*ss(0,.006,dm));col+=(oldc*(1+.05*n_fin[...,None])-col)*(1-fd)[...,None];R=mix(.72,R,fd);H*=ss(0,.010,dm)
col=np.clip(col,0,1)
def nmap(H,px,py,k=1.):
    gx=(np.roll(H,-1,1)-np.roll(H,1,1))/(2*px)*1e-3*k;gy=(np.roll(H,-1,0)-np.roll(H,1,0))/(2*py)*1e-3*k;L=np.sqrt(gx*gx+gy*gy+1);return np.stack([-gx/L,-gy/L,1/L],-1)*.5+.5
def save(a,name,q=82,lossless=False,size=None):
    a=np.atleast_3d(a);a=np.repeat(a,3,2) if a.shape[2]==1 else a;h,w=a.shape[:2];i=D.images.new(name,w,h,alpha=False);i.colorspace_settings.name='Non-Color';i.pixels.foreach_set(np.concatenate([a,np.ones((h,w,1))],2).astype(np.float32).ravel());i.filepath_raw=tmp+name+'.png';i.file_format='PNG';i.save();D.images.remove(i)
    subprocess.run(['cwebp','-quiet','-m','6','-sharp_yuv','-q',str(q)]+(['-resize',*map(str,size)] if size else [])+[tmp+name+'.png','-o',HD+name+'.webp'],check=True);print('OUT',name,os.path.getsize(HD+name+'.webp')//1024,'KB')
save(col,'face_d',80);save(nmap(H,PX,PY),'face_n',80);save(R,'face_r',70,size=(1024,768))
# --- eye: straight on, iris in the middle, 0.5 = the edge of the ball
n=512;x_,y_=np.meshgrid((np.arange(n)+.5)/n-.5,(np.arange(n)+.5)/n-.5);rr=np.hypot(x_,y_)*2;an=np.arctan2(y_,x_);re=np.random.RandomState(9)
def cn(sg,seed):f_=np.fft.fftfreq(n);a=np.random.RandomState(seed).randn(n,n);b=np.real(np.fft.ifft2(np.fft.fft2(a)*np.exp(-2*np.pi**2*sg*sg*(f_[:,None]**2+f_[None]**2))));return b/b.std()
IR=.44;PU=.15;e=np.empty((n,n,3));e[:]=C3(.50,.465,.370);mx=lambda c,k:e.__setitem__(slice(None),e+(C3(*c)-e)*np.clip(k,0,1)[...,None])
mx((.55,.38,.26),.65*ss(.55,.95,rr+.08*cn(14,1)));mx((.42,.11,.08),.75*ss(.72,1.0,rr+.07*cn(9,2)))
bv_=np.zeros((n,n))
def cap(a,r0,r1,wd,dp):
    r_=r0;b=0
    while r_>r1:
        b=b*.95+re.randn()*.0022;a+=b;r_-=.0016;px_,py_=(.5+.5*r_*math.cos(a))*n,(.5+.5*r_*math.sin(a))*n;w_=max(wd*(r_-r1+.15),.75);i0,i1,j0,j1=int(py_-3),int(py_+4),int(px_-3),int(px_+4)
        if min(i0,j0)<0 or max(i1,j1)>=n:continue
        yy,xx=np.mgrid[i0:i1,j0:j1];bv_[i0:i1,j0:j1]=np.maximum(bv_[i0:i1,j0:j1],np.clip(1.25-np.hypot(xx-px_,yy-py_)/w_,0,1))
        if dp and re.rand()<.018:cap(a+re.choice([-1,1])*.10,r_,r1+re.rand()*.12,wd*.75,dp-1)
for k in range(46):cap(re.rand()*2*math.pi,1.0,re.uniform(.47,.78),re.uniform(1.6,3.2),2)
mx((.42,.03,.025),.9*bv_);
fib=np.zeros((n,n));q=np.random.RandomState(2)
for k in range(5):fr=[23,41,67,97,131][k];fib+=np.sin(an*fr+q.rand()*6+1.6*np.sin(rr*9+k))*[.5,.5,.4,.35,.3][k]
ir=1-ss(IR-.018,IR+.010,rr);t=np.clip((rr-PU)/(IR-PU),0,1);ic=C3(.66,.58,.17)*(1-t[...,None])+C3(.43,.37,.10)*t[...,None];ic=ic*(1+.13*fib*ss(.02,.3,t))[...,None];ic=ic+(C3(.76,.69,.27)-ic)*(.55*np.exp(-((t-.30)/.13)**2))[...,None]
e+=(np.clip(ic,0,1)-e)*ir[...,None];mx((.10,.075,.03),.93*np.exp(-((rr-IR+.004)/.026)**2));mx((.012,.008,.006),1-ss(PU-.006,PU+.012,rr*(1+.05*np.sin(an*3))));mx((.42,.30,.08),.6*np.exp(-((rr-PU-.03)/.022)**2))
save(e,'face_eye',88)
# --- mouth: top half eight teeth, bottom half gum and tongue
tw,th=1024,512;x_,y_=np.meshgrid((np.arange(tw)+.5)/tw,(np.arange(th)+.5)/th);f1x,f1y=np.fft.rfftfreq(tw),np.fft.fftfreq(th)[:,None]
def mn(sx,sy,seed):b=np.fft.irfft2(np.fft.rfft2(np.random.RandomState(seed).randn(th,tw))*np.exp(-2*np.pi**2*((f1x*sx)**2+(f1y*sy)**2)),(th,tw));return b/b.std()
T3=np.empty((th,tw,3));mt=lambda c,k:T3.__setitem__(slice(None),T3+(C3(*c)-T3)*np.clip(k,0,1)[...,None]);ty=np.clip((y_-.5)*2,0,1);tid=np.floor(x_*8).astype(int);tx=(x_*8)%1-.5;rt=np.random.RandomState(6);dirt=rt.uniform(.1,1.,8)[tid]
T3[:]=C3(.735,.665,.455);mt((.60,.47,.22),.75*dirt*ss(-.8,1.2,mn(9,22,1)));mt((.36,.22,.09),.85*ss(.45,.0,ty+.10*mn(7,7,2))*(.5+.5*dirt));mt((.20,.12,.06),.75*ss(.9,1.9,mn(5,12,3)));mt((.82,.79,.66),.35*ss(.6,.95,ty))
hair_=np.exp(-((((x_*8*5.3+.25*mn(6,40,4))%1)-.5)/.05)**2)*(mn(20,50,5)>.2);mt((.17,.09,.04),.6*hair_)
mt((.17,.09,.045),.85*ss(.36,.48,np.abs(tx)));bt=ss(.35,1.0,mn(6,20,6)+1.5*ss(.42,.0,ty)+.7*ss(.30,.48,np.abs(tx))-.55);mt((.29,.018,.014),.88*bt)
gm=y_<.5;G=np.empty_like(T3);G[:]=C3(.40,.115,.110);g1,g2,g3=mn(14,14,7),mn(4,4,8),mn(26,6,9);mg=lambda c,k:G.__setitem__(slice(None),G+(C3(*c)-G)*np.clip(k,0,1)[...,None])
mg((.235,.045,.060),.8*ss(-.4,1.3,g1));mg((.56,.24,.21),.45*ss(.5,1.8,g3));mg((.15,.01,.012),.35*ss(.6,1.8,g2));T3[gm]=G[gm]
HM=np.where(gm,.16*g1+.10*g2,(-.10*hair_+.05*mn(3,14,10)+.06*mn(9,5,11)));RM=np.where(gm,.20+.05*g2,mix(.34+.06*g1,.15,bt))
save(T3,'face_mouth_d',84);save(nmap(HM,.00006,.00006),'face_mouth_n',80,size=(512,256))
print('OUT painted',round(time.time()-T0),'s')
# ---------------------------------------------------------------- shading by nearby surfaces, then the file
tris=[tuple(t) for t in tri];oF=len(P0);allv=[Vector(p) for p in BASE]+[Vector(p) for p in MP_];mt_=[tuple(oF+i for i in f) for f in MO.f];oE=len(allv)
for s_ in(1,-1):
    k=len(allv);allv+=[Vector(p+EC*np.array([s_,1,1])) for p in EYE[0]];mt_+=[tuple(k+i for i in f) for f in EYE[1]]
bv3=bvhtree.BVHTree.FromPolygons(allv,tris+mt_);rd_=np.random.RandomState(1);dirs=rd_.randn(48,3);dirs/=np.linalg.norm(dirs,axis=1)[:,None]
def ao(P,N,dist):
    o=np.empty(len(P))
    for i in range(len(P)):
        n_=N[i];d=dirs+n_*1.02;hit=0.;q=Vector(P[i]+n_*.0006)
        for v in d:
            h=bv3.ray_cast(q,Vector(v).normalized(),dist)
            if h[0] is not None:hit+=1-(h[3]/dist)**1.5
        o[i]=1-hit/len(d)
    return o
NB=normals(BASE)
if (NB[:,1]>0).mean()>.5:NB=-NB
AO=ao(BASE,NB,.028);AO=np.maximum(AO,mix(.72,.30,ss(.004,.014,RIMD)));AO=mix(1,np.clip(AO*1.08,0,1)**1.4,ss(.001,.012,RD));print('OUT shade',AO.min().round(2),AO.mean().round(2))
kb=ss(0,.012,RD)[:,None];NC=NB*kb;NC[RI]+=np.array([list(v) for v in RIn])*(1-kb[RI]);q=NC.any(1);NC[~q]=NB[~q];NC/=np.linalg.norm(NC,axis=1)[:,None]
# a small glb by hand: 16-bit positions, 8-bit normals (three.js reads this through KHR_mesh_quantization)
import json,struct
blob=b'';J=dict(asset=dict(version='2.0',generator='agnes_face.py'),extensionsUsed=['KHR_mesh_quantization'],extensionsRequired=['KHR_mesh_quantization'],scene=0,scenes=[dict(nodes=[])],nodes=[],meshes=[],accessors=[],bufferViews=[],buffers=[])
yup=lambda P:np.stack([P[:,0],P[:,2],-P[:,1]],1)
def acc(a,ct,ty,norm=False,target=34962,mm=False):
    global blob
    a=np.ascontiguousarray(a);raw_=a if a.ndim==1 else np.pad(a,((0,0),(0,(-a.shape[1]*a.itemsize%4)//a.itemsize)));b=raw_.tobytes();J['bufferViews'].append(dict(buffer=0,byteOffset=len(blob),byteLength=len(b),target=target,**({} if a.ndim==1 else dict(byteStride=raw_.shape[1]*a.itemsize))))
    d=dict(bufferView=len(J['bufferViews'])-1,componentType=ct,count=len(a),type=ty);d.update(dict(normalized=True) if norm else {});d.update(dict(min=a.min(0).tolist(),max=a.max(0).tolist()) if mm else {});J['accessors'].append(d);blob+=b+b'\0'*(-len(b)%4);return len(J['accessors'])-1
NT=0
def add(n,v,f,uv,c,nor,keys={},at=(0,0,0)):
    global NT
    v=yup(np.asarray(v));t=[(q[0],q[i],q[i+1]) for q in f for i in range(1,len(q)-1)];t=np.array(t,np.uint16);NT+=len(t);mid=(v.max(0)+v.min(0))/2;sc_=float(np.abs(v-mid).max());q16=lambda a:np.round(np.clip(a,-1,1)*32767).astype(np.int16)
    at_=dict(POSITION=acc(q16((v-mid)/sc_),5122,'VEC3',True,mm=True),NORMAL=acc(np.round(yup(nor)*127).astype(np.int8),5120,'VEC3',True),TEXCOORD_0=acc(np.round(np.clip(np.stack([uv[:,0],1-uv[:,1]],1),0,1)*65535).astype(np.uint16),5123,'VEC2',True))
    if c is not None:k=np.clip(np.asarray(c),0,1)[:,None]*255;at_['COLOR_0']=acc(np.concatenate([k,k,k,k*0+255],1).round().astype(np.uint8),5121,'VEC4',True)
    pr=dict(attributes=at_,indices=acc(t.ravel(),5123,'SCALAR',target=34963))
    if keys:pr['targets']=[dict(POSITION=acc(q16((yup(np.asarray(P))-v)/sc_),5122,'VEC3',True,mm=True)) for P in keys.values()]
    J['meshes'].append(dict(name=n,primitives=[pr],**(dict(weights=[0]*len(keys),extras=dict(targetNames=list(keys))) if keys else {})));J['nodes'].append(dict(name=n,mesh=len(J['meshes'])-1,translation=(mid+yup(np.array([at],float))[0]).tolist(),scale=[sc_]*3));J['scenes'][0]['nodes'].append(len(J['nodes'])-1)
def vn(P,f):
    n=np.zeros_like(P)
    for q in f:c=np.cross(P[q[2]]-P[q[0]],P[q[-1]]-P[q[1]]) if len(q)==4 else np.cross(P[q[1]]-P[q[0]],P[q[2]]-P[q[0]]);n[list(q)]+=c
    return n/np.maximum(np.linalg.norm(n,axis=1),1e-14)[:,None]
add('Skin',BASE,FACES,uvof(BASE),AO,NC,SH);add('Mouth',MP_,MO.f,MUV,MC,vn(MP_,MO.f),{'jaw':MJP})
for s_,n in((1,'L'),(-1,'R')):
    for nm,E_ in(('Eye',EYE),('Cornea',COR)):
        N_=E_[0]/np.linalg.norm(E_[0],axis=1)[:,None]
        if nm=='Cornea':N_=vn(E_[0],E_[1]);N_*=np.sign((N_*E_[0]).sum(1))[:,None];N_[:28]=(0,-1,0)
        fo=[q[::-1] if np.dot(np.cross(E_[0][q[1]]-E_[0][q[3]],E_[0][q[2]]-E_[0][q[0]]),E_[0][q[2]])<0 else q for q in E_[1]];add(nm+n,E_[0],fo,E_[2],None,N_,at=EC*np.array([s_,1,1]))
J['buffers']=[dict(byteLength=len(blob))];js=json.dumps(J,separators=(',',':')).encode();js+=b' '*(-len(js)%4)
open(HD+'face.glb','wb').write(struct.pack('<4sII',b'glTF',2,28+len(js)+len(blob))+struct.pack('<I4s',len(js),b'JSON')+js+struct.pack('<I4s',len(blob),b'BIN\0')+blob)
print('OUT face.glb',os.path.getsize(HD+'face.glb')//1024,'KB, tris',NT,', all',sum(os.path.getsize(HD+f) for f in os.listdir(HD) if f.startswith('face'))//1024,'KB,',round(time.time()-T0),'s')
