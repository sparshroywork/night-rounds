"""pack: only what can be seen of her, in the game's own bones. Writes assets/hd/calm_*"""
import os as _o,sys as _y;_h=_o.path.dirname(_o.path.abspath(__file__));_y.path[:0]=[_h,_o.path.dirname(_h)];S_=_o.path.join(_o.path.dirname(_h),'work','calm','')
import sys,os,bpy,json,math,struct,gzip,time,subprocess,numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
HD=os.path.normpath(os.path.join(S_,'../../../../assets/hd'))+'/';T0=time.time()
bpy.ops.wm.open_mainfile(filepath=S_+'base.blend');F=json.load(open(S_+'fit.json'));CL=np.load(S_+'cloth.npz');WB=np.load(S_+'w.npz');MO=np.load(S_+'morph.npz')
mat=lambda m:np.array(m);X=np.array(F['X']);MH=np.array(F['MH']);MHi=np.linalg.inv(MH);GH=np.array(F['GH']);HR=np.linalg.inv(GH)@X@MH
YZ=np.array([[1,0,0,0],[0,0,-1,0],[0,1,0,0],[0,0,0,1.]]);D=json.load(open(S_+'pose.json'));g2b=lambda e:YZ@np.array(e).reshape(4,4).T@np.linalg.inv(YZ)
n_=open(HD+'nurse.glb','rb').read();l_=struct.unpack('<I',n_[12:16])[0];js=json.loads(n_[20:20+l_]);JN=[js['nodes'][i]['name'] for i in js['skins'][0]['joints']];JI={n:i for i,n in enumerate(JN)};key=lambda n:n.replace('.','')
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((np.asarray(x,float)-a)/(b-a),0,1));tr=lambda m,p:np.asarray(p)@m[:3,:3].T+m[:3,3]
O=bpy.data.objects;bo=O['Agnes_Body'];bm=bo.data;BV=np.array([v.co for v in bm.vertices]);gi={g.index:g.name for g in bo.vertex_groups}
BN=['head','neck','chest-1','chest','hips','shoulder.L','shoulder.R','upper_arm.L','upper_arm.R','forearm.L','forearm.R','hand.L','hand.R'];BX={n:i for i,n in enumerate(BN)}
def bone(n):
    sd=n[-2:] if n[-2:] in('.L','.R') else ''
    for pre,to in(('neck0','neck'),('spine01','chest-1'),('clavicle','chest-1'),('breast','chest-1'),('spine02','chest'),('spine0','hips'),('pelvis','hips'),('upperleg','hips'),('root','hips')):
        if n.startswith(pre):return to
    for pre,to in(('shoulder01','shoulder'),('upperarm','upper_arm'),('lowerarm','forearm'),('wrist','hand'),('finger','hand'),('metacarpal','hand')):
        if n.startswith(pre) and sd:return to+sd
    if n.startswith(('head','jaw','special','oris','tongue','levator','eye.','orbic','temporalis','oculi','risor')):return 'head'
gm={i:bone(n) for i,n in gi.items()};BW=np.zeros((len(BV),len(BN)))
for i,v in enumerate(bm.vertices):
    for g in v.groups:
        if gm[g.group]:BW[i,BX[gm[g.group]]]+=g.weight
BW/=np.maximum(BW.sum(1),1e-9)[:,None]
kd=KDTree(len(BV));[kd.insert(v,i) for i,v in enumerate(BV)];kd.balance()
def near(P,k=6):
    o=np.full((len(P),len(BN)),1e-12)
    for i,p in enumerate(P):
        for c,j,d in kd.find_n(Vector(p),k):o[i]+=BW[j]/(d+.004)**2
    return o/o.sum(1)[:,None]
G=np.stack([GH if n=='head' else g2b(D['bones'][key(n)]) for n in BN])
NB=np.array(F['J']['neck01'])+np.array([0,0,.01])
def rest(P,W):                                                # from the menu pose back to the rest pose the game bends from
    k=ss(NB[2]-.01,NB[2]+.06,P[:,2])[:,None];P=NB+(P-NB)*(np.array([.90,.95,.96])*(1-k)+k)      # a slighter frame under the same head
    A=np.einsum('ij,jkl->ikl',W,G);Ai=np.linalg.inv(A);q=tr(X,P);return np.einsum('ikl,il->ik',Ai[:,:3,:3],q)+Ai[:,:3,3],Ai[:,:3,:3]@X[:3,:3]
def vn(P,Fs):
    n=np.zeros_like(P)
    for f in Fs:
        c=np.cross(P[f[2]]-P[f[0]],P[f[-1]]-P[f[1]]) if len(f)==4 else np.cross(P[f[1]]-P[f[0]],P[f[2]]-P[f[0]]);n[list(f)]+=c
    return n/np.maximum(np.linalg.norm(n,axis=1),1e-14)[:,None]
nn=lambda n:n/np.maximum(np.linalg.norm(n,axis=-1),1e-12)[...,None]
# ---------------------------------------------------------------- file writer
class Glb:
    def __init__(s):s.b=b'';s.J=dict(asset=dict(version='2.0',generator='agnes_calm'),extensionsUsed=['KHR_mesh_quantization'],extensionsRequired=['KHR_mesh_quantization'],scene=0,scenes=[dict(nodes=[])],nodes=[],meshes=[],accessors=[],bufferViews=[],buffers=[])
    def acc(s,a,ct,ty,norm=False,target=34962,mm=False):
        a=np.ascontiguousarray(a);r=a if a.ndim==1 else np.pad(a,((0,0),(0,(-a.shape[1]*a.itemsize%4)//a.itemsize)));b=r.tobytes();s.J['bufferViews'].append(dict(buffer=0,byteOffset=len(s.b),byteLength=len(b),target=target,**({} if a.ndim==1 else dict(byteStride=r.shape[1]*a.itemsize))))
        d=dict(bufferView=len(s.J['bufferViews'])-1,componentType=ct,count=len(a),type=ty)
        if norm:d['normalized']=True
        if mm:d.update(min=a.min(0).tolist(),max=a.max(0).tolist())
        s.J['accessors'].append(d);s.b+=b+b'\0'*(-len(b)%4);return len(s.J['accessors'])-1
    def add(s,name,P,N,Fs,uv=None,col=None,W=None,morph=None):
        yup=lambda q:np.stack([q[:,0],q[:,2],-q[:,1]],1);T=np.array([(f[0],f[i],f[i+1]) for f in Fs for i in range(1,len(f)-1)])
        # near neighbours next to each other: packs smaller
        used=np.zeros(len(P),bool);used[T.ravel()]=True;o=np.where(used)[0];o=o[np.lexsort((P[o,0],np.round(P[o,2]/.012)))] if name!='hair' else o;m=np.full(len(P),-1);m[o]=np.arange(len(o));T=m[T];P,N=P[o],N[o];T=T[np.argsort(T.min(1),kind='stable')]
        v=yup(P);mid=(v.max(0)+v.min(0))/2;sc=float(np.abs(v-mid).max());A=dict(POSITION=s.acc(np.round((v-mid)/sc*32767).astype(np.int16),5122,'VEC3',True,mm=True),NORMAL=s.acc(np.round(yup(nn(N))*127).astype(np.int8),5120,'VEC3',True))
        if uv is not None:A['TEXCOORD_0']=s.acc(np.round(np.clip(np.stack([uv[o,0],1-uv[o,1]],1),0,1)*65535).astype(np.uint16),5123,'VEC2',True)
        if col is not None:c=np.asarray(col,float)[o];c=np.repeat(c[:,None],3,1) if c.ndim==1 else c;c=np.c_[c,np.ones(len(c))] if c.shape[1]==3 else c;A['COLOR_0']=s.acc(np.round(np.clip(c,0,1)*255).astype(np.uint8),5121,'VEC4',True)
        if W is not None:
            w=W[o];k=np.argsort(-w,1)[:,:4];q=np.take_along_axis(w,k,1);q=q/q.sum(1)[:,None];q=np.round(q*255).astype(int);q[:,0]+=255-q.sum(1);jt=np.array([JI[n] for n in BN])[k]*(q>0);A['JOINTS_0']=s.acc(jt.astype(np.uint8),5121,'VEC4');A['WEIGHTS_0']=s.acc(q.astype(np.uint8),5121,'VEC4',True)
        pr=dict(attributes=A,indices=s.acc(T.ravel().astype(np.uint16 if len(P)<65536 else np.uint32),5123 if len(P)<65536 else 5125,'SCALAR',target=34963))
        if morph:
            pr['targets']=[]
            for dP,dN in morph:pr['targets'].append(dict(POSITION=s.acc(np.round(yup(dP[o])/sc*32767).astype(np.int16),5122,'VEC3',True,mm=True),NORMAL=s.acc(np.round(np.clip(yup(dN[o]),-1,1)*127).astype(np.int8),5120,'VEC3',True)))
        me=dict(name=name,primitives=[pr]);
        if morph:me['weights']=[0]*len(morph)
        s.J['meshes'].append(me);s.J['nodes'].append(dict(name=name,mesh=len(s.J['meshes'])-1,translation=mid.tolist(),scale=[sc]*3));s.J['scenes'][0]['nodes'].append(len(s.J['nodes'])-1);print('OUT',name,len(P),'v',len(T),'t')
    def save(s,fn):
        s.J['buffers']=[dict(byteLength=len(s.b))];j=json.dumps(s.J,separators=(',',':')).encode();j+=b' '*(-len(j)%4);r=struct.pack('<4sII',b'glTF',2,28+len(j)+len(s.b))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(s.b),b'BIN\0')+s.b;open(HD+fn,'wb').write(gzip.compress(r,9,mtime=0));print('OUT',fn,os.path.getsize(HD+fn))
def px(im):
    w,h=im.size;a=np.empty(w*h*4,np.float32);im.pixels.foreach_get(a);return a.reshape(h,w,4)
def img(name,m):
    for x in m.node_tree.nodes:
        if x.type=='TEX_IMAGE' and x.image and x.outputs['Color'].is_linked and name in x.image.name:return x.image
def samp(a,u,v):
    h,w=a.shape[:2];x=np.clip(u*w-.5,0,w-1.001);y=np.clip(v*h-.5,0,h-1.001);i,j=x.astype(int),y.astype(int);f,g=(x-i)[...,None],(y-j)[...,None];return (a[j,i]*(1-f)+a[j,i+1]*f)*(1-g)+(a[j+1,i]*(1-f)+a[j+1,i+1]*f)*g
def save(a,fn,q,alpha=False,sz=None):
    h,w=a.shape[:2];im=bpy.data.images.new('t',w,h,alpha=True);b=np.ones((h,w,4),np.float32);b[...,:a.shape[2]]=np.clip(a,0,1);im.pixels.foreach_set(b.ravel());p=S_+'t_'+fn+'.png';im.filepath_raw=p;im.file_format='PNG';im.alpha_mode='CHANNEL_PACKED';im.save();subprocess.run(['cwebp','-quiet','-m','6','-q',str(q),'-alpha_q','70','-exact' if alpha else '-noalpha',*(['-resize',str(sz),'0'] if sz else []),p,'-o',HD+fn],check=True);print('OUT',fn,os.path.getsize(HD+fn))
# ================================================================ skin: face, throat; then forearms and hands. Nothing else is written.
nlz=float(CL['nlz']);BF=[tuple(p.vertices) for p in bm.polygons];uvl=bm.uv_layers[0].data;UL=np.array([l.uv for l in uvl]);ls=[p.loop_start for p in bm.polygons]
hn=BW[:,0]+BW[:,1];arm=BW[:,7:13].sum(1);tA=WB['tA'];H0=tr(MHi,BV)                          # H0: the head held straight
eye=np.array(F['eye']);ec=eye.mean(0);r_=np.hypot(BV[:,0],BV[:,1]-(-.02))
fu=np.array([UL[a:a+len(f)].mean(0) for a,f in zip(ls,BF)])
isl=lambda u:not((u[1]<.15 and u[0]>.74) or (u[0]<.16 and .53<u[1]<.65) or (.24<u[0]<.44 and .16<u[1]<.37))    # not the mouth's inside or the sockets
okh=((hn>.02)|(r_<.088))&(BV[:,2]>nlz-.012)&((arm<.02)|((r_<.088)&(arm<.6)))&((r_<.100)|(BV[:,2]>nlz+.045));HFi=[i for i,f in enumerate(BF) if okh[list(f)].all() and isl(fu[i])]
HF=[BF[i] for i in HFi];print('head faces',len(HF),'z',BV[sorted({j for f in HF for j in f})][:,2].min())
# own unwrapping: round the head, closest on the face
hc=np.array([0,ec[1]+.075]);S=np.where(hn[:,None]>.98,H0,H0)
def uvof(P):
    a=np.arctan2(P[:,0],-(P[:,1]-hc[1]));k=np.abs(a)/np.pi;u=.5+.5*np.sign(a)*(1-(1-k)**1.75);z=P[:,2]-ec[2];return np.stack([u,np.interp(z,[-.26,-.135,-.10,.07,.115],[.0,.13,.21,.90,1.])],1)
vid=sorted({j for f in HF for j in f});ix={j:i for i,j in enumerate(vid)};F0=[[ix[j] for j in f] for f in HF];U0=[UL[ls[i]:ls[i]+len(BF[i])] for i in HFi]
def subdiv(F0,U0,m,soft=.6):                                  # one round of smoothing, as a matrix: places, weights and morphs all go through it
    ed={}
    for fi,f in enumerate(F0):
        for k in range(len(f)):ed.setdefault(tuple(sorted((f[k],f[(k+1)%len(f)]))),[]).append(fi)
    eix={e:m+i for i,e in enumerate(ed)};nf=m+len(ed);M=np.zeros((nf+len(F0),m),np.float32);fm=np.zeros((len(F0),m),np.float32)
    for fi,f in enumerate(F0):fm[fi,f]=1/len(f)
    M[nf:]=fm;vf=[[] for _ in range(m)];ve=[[] for _ in range(m)];vb=[[] for _ in range(m)]
    for fi,f in enumerate(F0):[vf[j].append(fi) for j in f]
    for (a,b),fs in ed.items():
        L=np.zeros(m,np.float32);L[[a,b]]=.5;M[eix[a,b]]=L if len(fs)<2 else L*(1-soft/2)+(fm[fs[0]]+fm[fs[1]])*.5*soft/2
        for x,y in((a,b),(b,a)):ve[x].append(y);(vb[x].append(y) if len(fs)<2 else 0)
    for i in range(m):
        n=len(vf[i]);q=np.zeros(m,np.float32)
        if vb[i]:q[i]=.75;[q.__setitem__(j,q[j]+.25/len(vb[i])) for j in vb[i]]
        elif n:
            q=fm[vf[i]].mean(0)/n;
            for j in ve[i]:q[j]+=1/n/n
            q[i]+=1/n+(n-3)/n
        else:q[i]=1
        M[i]=q*soft;M[i,i]+=1-soft
    F2,U2=[],[]
    for fi,(f,u) in enumerate(zip(F0,U0)):
        n=len(f);c=np.mean(u,0)
        for k in range(n):F2.append([f[k],eix[tuple(sorted((f[k],f[(k+1)%n])))],nf+fi,eix[tuple(sorted((f[k],f[k-1])))]]);U2.append(np.array([u[k],(u[k]+u[(k+1)%n])/2,c,(u[k]+u[k-1])/2]))
    return M,F2,U2
Sm,Fs,UF=subdiv(F0,U0,len(vid));P=Sm@BV[vid];BWs=Sm@BW[vid];uv=uvof(Sm@H0[vid]);src=list(range(len(P)));P=P.tolist();uv=uv.tolist();dup={}
def dp(i,u):
    k=(i,u)
    if k not in dup:dup[k]=len(P);P.append(P[i]);src.append(src[i]);uv.append([u,uv[i][1]])
    return dup[k]
for f in Fs:                                                  # the seam, behind, under the hair
    us=[uv[i][0] for i in f]
    if max(us)-min(us)>.5:
        for k,i in enumerate(f):
            if uv[i][0]<.5:f[k]=dp(i,1.)
P=np.array(P);uv=np.array(uv);src=np.array(src);W=BWs[src]

A_=1024;sk=bm.materials[0];cols=[x.image for x in sk.node_tree.nodes if x.type=='TEX_IMAGE'];print('skin images',[(c.name,tuple(c.size)) for c in cols]);b_=sk.node_tree.nodes['Principled BSDF'];cim=b_.inputs['Base Color'].links[0].from_node.image;C4=px(cim)[...,:3];det=px([c for c in cols if c!=cim][0])
UB=np.zeros((A_,A_,2));PM=np.zeros((A_,A_,3));NM=np.zeros((A_,A_,3));ok=np.zeros((A_,A_),bool);dep=np.full((A_,A_),-1e9);N=vn(P,Fs)
# seam doubles share one normal
nb={};[nb.setdefault(int(s),np.zeros(3)).__iadd__(n) for s,n in zip(src,N)];N=nn(np.array([nb[int(s)] for s in src]))
for f,uq in zip(Fs,UF):
    for t in((0,1,2),(0,2,3))[:len(f)-2]:
        q=uv[[f[k] for k in t]]*A_-.5;lo=np.maximum(np.floor(q.min(0)).astype(int),0);hi=np.minimum(np.ceil(q.max(0)).astype(int),A_-1);dt=(q[1,0]-q[0,0])*(q[2,1]-q[0,1])-(q[2,0]-q[0,0])*(q[1,1]-q[0,1])
        if abs(dt)<1e-9:continue
        gx,gy=np.meshgrid(np.arange(lo[0],hi[0]+1),np.arange(lo[1],hi[1]+1));s=((gx-q[0,0])*(q[2,1]-q[0,1])-(q[2,0]-q[0,0])*(gy-q[0,1]))/dt;r=((q[1,0]-q[0,0])*(gy-q[0,1])-(gx-q[0,0])*(q[1,1]-q[0,1]))/dt;m=(s>=-.03)&(r>=-.03)&(s+r<=1.03)
        if not m.any():continue
        w=np.stack([1-s-r,s,r],-1)[m];vi=[f[k] for k in t];p3=w@P[vi];d=np.hypot(p3[:,0],p3[:,1]-hc[1]);gy_,gx_=gy[m],gx[m];b=d>dep[gy_,gx_];gy_,gx_=gy_[b],gx_[b];dep[gy_,gx_]=d[b];UB[gy_,gx_]=(w@uq[list(t)])[b];PM[gy_,gx_]=p3[b];NM[gy_,gx_]=(w@N[vi])[b];ok[gy_,gx_]=True
C=samp(C4,UB[...,0],UB[...,1]);Dt=samp(det,UB[...,0],UB[...,1])
# brows: seen from outside the skin, painted in
br=O['Agnes_Brows'];BB=BVHTree.FromPolygons([v.co for v in br.data.vertices],[tuple(p.vertices) for p in br.data.polygons]);bz=np.array([v.co for v in br.data.vertices]);bl,bh=bz.min(0)-np.array([.002,.01,.002]),bz.max(0)+np.array([.002,.015,.002]);print('b',bl,bh,'NMy',NM[ok][:,1].min(),NM[ok][:,1].max(),PM[ok].min(0),PM[ok].max(0));mk=ok&(PM>bl).all(-1)&(PM<bh).all(-1)&(NM[...,1]<.1);yy,xx=np.where(mk);print('brow texels',len(yy))
bcol=np.array(br.data.materials[0].node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value[:3]);bal=br.data.materials[0].node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value;s1=lambda c:np.where(c<=.0031308,c*12.92,1.055*np.maximum(c,1e-9)**(1/2.4)-.055)
for y,x in zip(yy,xx):
    h=0;dx=(PM[y,min(x+1,A_-1)]-PM[y,x-1])/2;dy=(PM[min(y+1,A_-1),x]-PM[y-1,x])/2;n=NM[y,x]
    if np.linalg.norm(dx)>.002 or np.linalg.norm(dy)>.002:continue
    for i in(-.375,-.125,.125,.375):
        for j in(-.375,-.125,.125,.375):
            if BB.ray_cast(Vector(PM[y,x]+dx*i+dy*j+n*.006),Vector(-n),.0085)[0]:h+=1
    a=h/16*bal;C[y,x]=C[y,x]*(1-a)+s1(bcol)*a;Dt[y,x,1]=Dt[y,x,1]*(1-a)+.5*a
def bleed(a,ok,n=24):
    ok=ok.copy();a=a.copy()
    for _ in range(n):
        for ax,sh in((0,1),(0,-1),(1,1),(1,-1)):r=np.roll(ok,sh,ax)&~ok;a[r]=np.roll(a,sh,ax)[r];ok|=r
    a[~ok]=a[ok].mean(0);return a
C=bleed(C,ok);Dt=bleed(Dt[...,:3],ok);save(C,'calm_skin.webp',90)
hgt=Dt[...,1];gx=(np.roll(hgt,-1,1)-np.roll(hgt,1,1));gy=(np.roll(hgt,-1,0)-np.roll(hgt,1,0));n_=nn(np.stack([-gx*1.1,-gy*1.1,np.ones_like(gx)],-1));n_[..., :2]=np.clip(n_[...,:2],-.6,.6);save(np.stack([n_[...,0]*.5+.5,n_[...,1]*.5+.5,Dt[...,0]],-1),'calm_nr.webp',62,sz=768)
R,Li=rest(P,W);Nr=nn(np.einsum('ikl,il->ik',Li,N));mor=[]
for k in('blink','smile'):
    d=(Sm@MO[k+'_body'][vid])[src];q=P+d;N2=vn(q,Fs);nb={};[nb.setdefault(int(s),np.zeros(3)).__iadd__(n) for s,n in zip(src,N2)];N2=nn(np.array([nb[int(s)] for s in src]));mor.append((np.einsum('ikl,il->ik',Li,d),nn(np.einsum('ikl,il->ik',Li,N2))-Nr))
hg=Glb();hg.add('skin',R,Nr,Fs,uv,W=W,morph=mor)
AF=[i for i,f in enumerate(BF) if (arm[list(f)]>.9).all() and (tA[list(f)]>.62).all()];vid=sorted({j for i in AF for j in BF[i]});ix={j:i for i,j in enumerate(vid)};Fa=[[ix[j] for j in BF[i]] for i in AF];ac=np.zeros((len(vid),3))
for i in AF:
    for k,j in enumerate(BF[i]):ac[ix[j]]=samp(C4,np.array([UL[ls[i]+k,0]]),np.array([UL[ls[i]+k,1]]))[0]
Pa=BV[vid];Ra,La=rest(Pa,BW[vid]);lin=lambda c:np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4);hg.add('arms',Ra,np.einsum('ikl,il->ik',La,vn(Pa,Fa)),Fa,col=lin(ac),W=BW[vid])
# ================================================================ eyes and lashes: ride the head
hp=lambda P:tr(HR@MHi,P);hd=lambda d:np.asarray(d)@(HR@MHi)[:3,:3].T
eo=O['Agnes_Eyes'];ep=np.array([v.co for v in eo.data.vertices]);euv=np.zeros((len(ep),2));mi=np.zeros(len(ep),int)
for p in eo.data.polygons:
    for l in p.loop_indices:j=eo.data.loops[l].vertex_index;euv[j]=eo.data.uv_layers[0].data[l].uv;mi[j]=p.material_index
eim=px([x.image for x in eo.data.materials[0].node_tree.nodes if x.type=='TEX_IMAGE'][0])[...,:3];K=.1155/.1845
q=(np.arange(256)+.5)/256-.5;gx,gy=np.meshgrid(q,q);save(samp(eim,.29+gx*K,.295+gy*K),'calm_eye.webp',88);E=hp(ep);cen={}
for sd,s in(('L',1),('R',-1)):
    m0=(mi==0)&(E[:,0]*s>0);c_=np.array([.29,.295]) if np.linalg.norm(euv[m0].mean(0)-[.29,.295])<np.linalg.norm(euv[m0].mean(0)-[.7075,.705]) else np.array([.7075,.705]);cen[sd]=tr(HR,F['eye'][0 if s>0 else 1])
    for nm,w in(('Eye',0),('Cornea',1)):
        k=np.where((mi==w)&(E[:,0]*s>0))[0];ix={j:i for i,j in enumerate(k)};f=[[ix[j] for j in p.vertices] for p in eo.data.polygons if p.vertices[0] in ix];u=(euv[k]-c_)/K+.5
        hg.add(nm+sd,E[k],vn(E[k],f),f,uv=np.clip(u,0,1));print(nm+sd,'y',E[k][:,1].min(),'uv r',np.hypot(*(u-.5).T).max(),'c',cen[sd])
lo_=O['Agnes_Lashes'];lp=np.array([v.co for v in lo_.data.vertices]);nl=len(lp)//12;lp=lp.reshape(nl,12,3)
par=np.zeros((12,12),bool)
for p in lo_.data.polygons[:9]:
    for i in range(4):a,b=p.vertices[i]%12,p.vertices[(i+1)%4]%12;par[a,b]=par[b,a]=True
print('lash strand verts z',lp[0,:,1].round(5).tolist())
md={k:MO[k+'_lashes'].reshape(nl,12,3) for k in('blink','smile')}
# the four rings of a strand, from the thick end out
rg=None
for tr_ in([[0,1,2],[3,4,5],[6,7,8],[9,10,11]],[[0,4,8],[1,5,9],[2,6,10],[3,7,11]]):
    sp=max(np.linalg.norm(lp[:,r].max(1)-lp[:,r].min(1),axis=1).mean() for r in tr_)
    if rg is None or sp<best:rg,best=tr_,sp
c4=np.stack([lp[:,r].mean(1) for r in rg],1);d4={k:np.stack([v[:,r].mean(1) for r in rg],1) for k,v in md.items()};wd=np.stack([np.linalg.norm(lp[:,r].max(1)-lp[:,r].min(1),axis=1) for r in rg],1);print('ring size',best,'width along',wd.mean(0))
ce=np.array([tr(MH,F['eye'][0]),tr(MH,F['eye'][1])]);sdv=np.where(tr(MHi,c4[:,0])[:,0]>0,0,1)
rt=np.linalg.norm(c4-ce[sdv][:,None],axis=2).argmin(1);od=np.linalg.norm(c4-c4[np.arange(nl),rt][:,None],axis=2).argsort(1);c4=np.take_along_axis(c4,od[...,None],1);d4={k:np.take_along_axis(v,od[...,None],1) for k,v in d4.items()};print('order',np.unique(od,axis=0,return_counts=True))
h4=tr(MHi,c4.reshape(-1,3)).reshape(c4.shape);dh={k:v@MHi[:3,:3].T for k,v in d4.items()};bl=np.abs(dh['blink'][:,0]).max(1);upm=bl>.35*np.quantile(bl,.95);print('upper',upm.sum(),'lower',(~upm).sum())
LT=np.zeros((128,512));ns=22;LV,LF,LU,LM=[],[],[],{'blink':[],'smile':[]}
SS=4;big=np.zeros((128*SS,512*SS),np.float32)
for e_ in(0,1):
    for up in(True,False):
        m=(sdv==e_)&(upm==up);Q=h4[m];x=Q[:,0,0]*(1 if e_==0 else -1);x0,x1=x.min(),x.max();s=(x-x0)/(x1-x0)*2-1;V=np.vander(s,6)
        fit=[[np.linalg.lstsq(V,Q[:,r,k],rcond=None)[0] for k in range(3)] for r in range(4)];fd={kk:[[np.linalg.lstsq(V,v[m][:,r,k],rcond=None)[0] for k in range(3)] for r in range(4)] for kk,v in dh.items()}
        sg=np.linspace(-1,1,ns);Vg=np.vander(sg,6);o=len(LV);ext=1.12
        for r in range(4):
            for i in range(ns):
                p=np.array([Vg[i]@fit[r][k] for k in range(3)])
                LV.append(p);LU.append([(i/(ns-1))*.96+.02,((r/3)*.84+.04)/2+(.5 if up else 0)])
                for kk in fd:LM[kk].append([Vg[i]@fd[kk][r][k] for k in range(3)])
        kx=1.65 if up else 1.2                                # a little longer than the asset's
        for Z_ in(LV,LM['blink'],LM['smile']):
            for i in range(ns):
                b0=np.array(Z_[o+i])
                for r in(1,2,3):Z_[o+r*ns+i]=b0+(np.array(Z_[o+r*ns+i])-b0)*kx
        for r in range(3):
            for i in range(ns-1):a=o+r*ns+i;LF.append([a,a+1,a+ns+1,a+ns])
        if e_==0:                                             # fine tapered hairs, a little clumped, sweeping to the outer corner
            rl=np.random.default_rng(4 if up else 9);n_h=105 if up else 46
            for i in range(n_h):
                s0=(i+rl.uniform(.1,.9))/n_h;s0+=.35/n_h*np.sin(i*2.1);L_=rl.uniform(.62,1.)*(.55+.45*ss(0,.35,s0) if up else .8);le=(.012+.075*s0)*rl.uniform(.7,1.3);t=np.linspace(0,1,260);X_=((s0+le*t**1.6)*.96+.02)*512*SS;Y_=((t*L_*.84+.04)/2+(.5 if up else 0))*128*SS;w0=rl.uniform(4.,6.) if up else rl.uniform(2.2,3.2)
                for a_,b_,t_ in zip(X_,Y_,t):
                    w=w0*(1-t_**1.5*.92);i0,i1=int(a_-w-1),int(a_+w+2);j0=int(b_);xs_=np.arange(max(i0,0),min(i1,512*SS));big[j0-1:j0+2,xs_]=np.maximum(big[j0-1:j0+2,xs_],np.clip(w-np.abs(xs_-a_)+.5,0,1)*(1-.45*t_**2))
            if up:                                            # the line where they grow, soft, so that the lid has an edge
                yb=int(.5*128*SS);big[yb:yb+int(.16*64*SS),int(.03*512*SS):int(.97*512*SS)]=np.maximum(big[yb:yb+int(.16*64*SS),int(.03*512*SS):int(.97*512*SS)],.95)
big=big.reshape(128,SS,512,SS).mean((1,3));save(np.repeat(np.clip(big*1.25,0,1)[...,None],3,2),'calm_lash.webp',80)
LV=np.array(LV);lr=tr(HR,LV);ln=nn(lr-np.array([[cen['L'] if v[0]>0 else cen['R']] for v in lr])[:,0]);lr=lr+ln*.0007;hg.add('lash',lr,ln,LF,uv=np.array(LU),morph=[(np.array(LM[k])@HR[:3,:3].T,np.zeros_like(lr)) for k in('blink','smile')])
hg.J['nodes'][-1]['extras']=dict(eyeL=[float(cen['L'][0]),float(cen['L'][2]),float(-cen['L'][1])],eyeR=[float(cen['R'][0]),float(cen['R'][2]),float(-cen['R'][1])])
hg.save('calm_head.bin')
# ================================================================ hair
ho=O['Agnes_Hair'].data;hv=np.array([v.co for v in ho.vertices]);par=np.arange(len(hv))
def fnd(i):
    while par[i]!=i:par[i]=par[par[i]];i=par[i]
    return i
for p in ho.polygons:
    a=fnd(p.vertices[0])
    for j in p.vertices[1:]:par[fnd(j)]=a
root=np.array([fnd(i) for i in range(len(hv))]);cnt=np.bincount(root,minlength=len(hv));fine=cnt[root]==14;print('hair',len(hv),'fine strands',fine.sum()//14)
bg=Glb();key_={};HV,HU,HFc=[],[],[];nrm=np.array([v.normal for v in ho.vertices]);HN_=[]
for p in ho.polygons:
    if fine[p.vertices[0]]:continue
    f=[]
    for l,j in zip(p.loop_indices,p.vertices):
        u=ho.uv_layers[0].data[l].uv;k=(j,round(u[0],4),round(u[1],4))
        if k not in key_:key_[k]=len(HV);HV.append(hv[j]);HU.append((u[0],u[1]));HN_.append(nrm[j])
        f.append(key_[k])
    HFc.append(f)
HV=np.array(HV);HU=np.array(HU);print('hair uv',HU.min(0),HU.max(0))
hbv=BVHTree.FromPolygons(HV.tolist(),HFc);bbv=BVHTree.FromPolygons(CL['cap_v'].tolist(),[tuple(map(int,f)) for f in CL['cap_f']]);rd=np.random.default_rng(1).normal(size=(28,3));rd/=np.linalg.norm(rd,axis=1)[:,None]
def ao(P,N,trees,dist,lift=.0015):
    o=np.ones(len(P))
    for i in range(len(P)):
        q=Vector(P[i]+N[i]*lift);h_=0.
        for v in rd+N[i]*1.02:
            v=Vector(v).normalized();h=max((1-(h[3]/dist)**1.5 for h in(t.ray_cast(q,v,dist) for t in trees) if h[0] is not None),default=0);h_+=h
        o[i]=1-h_/len(rd)
    return o
HNn=nn(np.array(HN_));bg.add('hair',hp(HV),hd(HNn),HFc,uv=np.mod(HU,1.0001),col=ao(HV,HNn,[hbv,bbv],.03))
hm=O['Agnes_Hair'].data.materials[0];ims={x.image.name:x.image for x in hm.node_tree.nodes if x.type=='TEX_IMAGE'};print('hair images',[(k,tuple(v.size)) for k,v in ims.items()]);hc_=px(next(v for k,v in ims.items() if 'Color' in k));hn_=px(next(v for k,v in ims.items() if 'Normal' in k))
if hc_.shape[0]>1024:hc_=hc_[::hc_.shape[0]//1024,::hc_.shape[1]//1024]
rgb=hc_[...,:3].copy();o_=hc_[...,3]>.3;rgb=bleed(rgb,o_,10);save(np.dstack([rgb,hc_[...,3]]),'calm_hair.webp',80,alpha=True);save(hn_[...,:3],'calm_hairn.webp',55,sz=512)
fs=np.where(fine)[0].reshape(-1,14)[::4];SV,SA,SF=[],[],[]
for st in fs:
    q=hv[st].reshape(7,2,3);o=len(SV)
    for k in range(7):
        c=q[k].mean(0);d=nn(q[k][1]-q[k][0]) if np.linalg.norm(q[k][1]-q[k][0])>1e-9 else np.array([1,0,0]);w=.0006*(1-.55*k/6)
        for sgn in(-1,1):SV.append(c+d*w*sgn);SA.append([(sgn+1)/2,k/6])
    SF+=[[o+2*k,o+2*k+1,o+2*k+3,o+2*k+2] for k in range(6)]
if len(SV):SV=np.array(SV);sn=nn(SV-np.array(tr(MH,[0,hc[1],ec[2]])));bg.add('fine',hp(SV),hd(sn),SF,uv=np.array(SA))
# ================================================================ cloth
DP,DF=CL['DP'],CL['DF'];me=bpy.data.meshes.new('d');me.from_pydata(DP.tolist(),[],[tuple(map(int,f)) for f in DF]);ob=bpy.data.objects.new('d',me);bpy.context.scene.collection.objects.link(ob);me.shade_smooth();n0=me.vertices
keepz=[i for i,p in enumerate(DP) if p[2]<1.045 and abs(p[0])<.2 and np.hypot(p[0],p[1])<.22];import bmesh;b2=bmesh.new();b2.from_mesh(me);b2.verts.ensure_lookup_table()
from numpy.linalg import norm
aw=near(DP[::1],1)[:,7:13].sum(1);bmesh.ops.delete(b2,geom=[v for v in b2.verts if v.co.z<1.045 and aw[v.index]<.3],context='VERTS');b2.to_mesh(me);b2.free()
m=ob.modifiers.new('d','DECIMATE');m.ratio=.36;e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data;Pd=np.array([v.co for v in e.vertices]);Fd=[list(p.vertices) for p in e.polygons];full=BVHTree.FromPolygons(DP.tolist(),[tuple(map(int,f)) for f in DF]);Nf=vn(DP,DF);kf=KDTree(len(DP));[kf.insert(p,i) for i,p in enumerate(DP)];kf.balance();Nd=np.array([Nf[kf.find(Vector(p))[1]] for p in Pd])
# keep the draped normals; turn everything to face outward
c0=np.array([np.cross(Pd[f[1]]-Pd[f[0]],Pd[f[2]]-Pd[f[0]])@Nd[f[0]] for f in Fd]);Fd=[f if c>0 else f[::-1] for f,c in zip(Fd,c0)];print('dress',len(Pd),'nan',np.isnan(Pd).sum(),'agree',(c0>0).mean())
trees=[BVHTree.FromPolygons(CL[k+'_v'].tolist(),[tuple(map(int,f)) for f in CL[k+'_f']]) for k in('white','skirt','cap')]+[full,BVHTree.FromPolygons(BV.tolist(),HF+[BF[i] for i in AF]),hbv]
def cloth(n,P,Fc,N,c,skin=True):
    bad=~np.isfinite(P).all(1)|(np.abs(P).max(1)>3)|~np.isfinite(N).all(1);print(n,'bad',bad.sum(),'used',sum(bad[j] for f in Fc for j in f))
    q=ao(P,N,trees,.05);e_=np.array([(f[i],f[(i+1)%len(f)]) for f in Fc for i in range(len(f))]);cn=np.maximum(1,np.bincount(e_.ravel(),minlength=len(P)))
    for _ in range(4):t=np.zeros(len(P));np.add.at(t,e_[:,0],q[e_[:,1]]);np.add.at(t,e_[:,1],q[e_[:,0]]);q=q*.4+t/cn*.6
    c=np.asarray(c)*(q*.70+.30 if n=='white' else q*.92+.08)
    if skin:
        W=near(P);W[:,0]=0;print('  arm-only sums',(W.sum(1)<1e-6).sum(),'pos',P[W.sum(1)<1e-6][:4]);W/=np.maximum(W.sum(1),1e-9)[:,None];R,Li=rest(P,W);bg.add(n,R,np.einsum('ikl,il->ik',Li,N),Fc,col=c,W=W)
    else:bg.add(n,hp(P),hd(N),Fc,col=c)
sv=CL['skirt_v'];o=len(Pd);sf=CL['skirt_f'];cloth('navy',np.r_[Pd,sv],Fd+(sf+o).tolist(),np.r_[Nd,vn(sv,sf)],np.r_[np.ones(o),CL['skirt_c']])
for k in('white','metal'):cloth(k,CL[k+'_v'],CL[k+'_f'].tolist(),vn(CL[k+'_v'],CL[k+'_f']),CL[k+'_c'])
for k in('cap','red'):cloth(k,CL[k+'_v'],CL[k+'_f'].tolist(),vn(CL[k+'_v'],CL[k+'_f']),CL[k+'_c'],False)
bg.save('calm_body.bin');print('TOTAL',sum(os.path.getsize(HD+f) for f in os.listdir(HD) if f.startswith('calm_')),round(time.time()-T0),'s')
