"""blender -b --factory-startup -P tools/blender/agnes_hair.py [-- hair|body]
Sister Agnes' soaked hair, crooked cap, cracked nails (assets/hd/hair.glb, hair_a.webp, hair_cap.webp) and the marks on her skin and
gown in the body's own UVs (hair_body.webp: vein, blood, grime/black; hair_skin.webp: bare skin, torn hem, wet).
All made here from code. It fits itself to nurse.glb, and to face.glb when that exists: run it again when the head changes."""
import bpy,os,sys,math,json,subprocess,numpy as np
from mathutils import Vector,noise
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
R=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..'))+'/';HD=R+'assets/hd/';WK=R+'tools/blender/work/'
os.makedirs(WK,exist_ok=True);WHAT=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else ['hair','body']
bpy.ops.wm.read_factory_settings(use_empty=True);D=bpy.data;rng=np.random.default_rng(13);U=lambda a,b:float(rng.uniform(a,b))
bpy.ops.import_scene.gltf(filepath=HD+'nurse.glb')
body=D.objects['OldLady'];rig=next(o for o in D.objects if o.type=='ARMATURE')
BW=[body.matrix_world@v.co for v in body.data.vertices];BF=[tuple(p.vertices) for p in body.data.polygons]
HW,HF=list(BW),list(BF);TS=None
if os.path.exists(HD+'face.glb'):
    old=set(D.objects);bpy.ops.import_scene.gltf(filepath=HD+'face.glb')
    for o in set(D.objects)-old:
        if o.type=='MESH' and not o.name.startswith('Icosphere'):
            w=[o.matrix_world@v.co for v in o.data.vertices]
            if 1.2<sum(v.z for v in w)/len(w)<1.75:
                k=len(HW);HW+=w;HF+=[tuple(k+i for i in p.vertices) for p in o.data.polygons];print('fitted to',o.name)
                if o.name=='Skin':TS=BVHTree.FromPolygons(w,[tuple(p.vertices) for p in o.data.polygons])
TB=BVHTree.FromPolygons(BW,BF);TH=BVHTree.FromPolygons(HW,HF)
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(min(1,max(0,(x-a)/(b-a))));mix=lambda a,b,k:a+(b-a)*k
def tab(x,t):
    if x<=t[0][0]:return t[0][1]
    for a,b in zip(t,t[1:]):
        if x<b[0]:return mix(a[1],b[1],(x-a[0])/(b[0]-a[0]))
    return t[-1][1]
def save(a,path,q=86,srgb=False):
    """a: rows from the top, 3 or 4 channels, 0..1"""
    h,w,c=a.shape;x=np.ones((h,w,4),'f4');x[...,:c]=a;im=D.images.new('t',w,h,alpha=True);im.colorspace_settings.name='Non-Color';im.alpha_mode='CHANNEL_PACKED';im.pixels.foreach_set(np.clip(x[::-1],0,1).ravel());im.filepath_raw=WK+'t.png';im.file_format='PNG';im.save();D.images.remove(im)
    if c==3:subprocess.run(['cwebp','-quiet','-noalpha','-q',str(q),WK+'t.png','-o',path],check=True)
    else:subprocess.run(['cwebp','-quiet','-exact','-alpha_q','80','-q',str(q),WK+'t.png','-o',path],check=True)
    print(os.path.basename(path),os.path.getsize(path)//1024,'KB')

# ================================================================== hair
CEN=Vector((0,-.09,1.50));NA,NE=64,30;E0,E1=-48,90
def dirv(a,e):a,e=math.radians(a),math.radians(e);return Vector((math.sin(a)*math.cos(e),-math.cos(a)*math.cos(e),math.sin(e)))
def hair():
    rad=np.zeros((NA,NE))
    for i in range(NA):
        for j in range(NE):
            d=dirv(i*360/NA,E0+(E1-E0)*j/(NE-1));h=TH.ray_cast(CEN+d*.4,-d)
            rad[i,j]=min(.15,(h[0]-CEN).length) if h[0] else .09
            # the old model's painted hair stands 2 cm off the skull: agnes-hair.js cuts it away, so follow the skull itself
            e=E0+(E1-E0)*j/(NE-1)
            if e>12:
                f=TS.ray_cast(CEN+d*.4,-d) if TS else (None,);f=(f[0]-CEN).length+.001 if f[0] and (f[0]-CEN).dot(d)>0 else 0
                rad[i,j]=mix(rad[i,j],min(rad[i,j],max(f,tab(e,[(12,.099),(35,.104),(50,.1025),(70,.1005),(90,.1)]))),ss(12,24,e))
    AZ=np.arange(NA)*360/NA;AZ=np.where(AZ>180,AZ-360,AZ);back=np.clip((np.abs(AZ)-62)/30,0,1)[:,None]
    m=rad.copy()
    for _ in range(2):m=np.maximum(m,np.maximum(np.roll(m,1,0),np.roll(m,-1,0)));
    for _ in range(3):
        p=np.pad(m,((0,0),(1,1)),'edge');m=(np.roll(m,1,0)+np.roll(m,-1,0)+m*2+p[:,:-2]+p[:,2:])/6
    m=np.minimum(m,.122);env=rad*(1-back)+np.maximum(rad*.0+m,0)*back
    def S(a,e):
        x=(a%360)/360*NA;y=(e-E0)/(E1-E0)*(NE-1);y=min(max(y,0),NE-1.001);i=int(x);j=int(y);u=x-i;v=y-j;i%=NA;k=(i+1)%NA
        return (env[i,j]*(1-u)+env[k,j]*u)*(1-v)+(env[i,j+1]*(1-u)+env[k,j+1]*u)*v
    def P(a,e,o=0):return CEN+dirv(a,e)*(S(a,e)+o)
    def sph(p):d=p-CEN;r=d.length;return math.degrees(math.atan2(d.x,-d.y)),math.degrees(math.asin(max(-1,min(1,d.z/r)))),r
    # how far up the forehead the hair starts, by angle round the head
    line=lambda a:tab(abs(a),[(0,45),(14,44),(28,40),(42,29),(54,8),(64,-14),(78,-34),(180,-44)])
    V=[];F=[];UV=[];CO=[]
    # dark wet under-layer, so no painted scalp shows through
    k0=len(V);na,ne=56,15
    for i in range(na):
        for j in range(ne):
            a=i*360/na;a2=a-360 if a>180 else a;e=mix(line(a2)-1.5+2.5*noise.noise(Vector((i*.9,2,0))),89.5,(j/(ne-1))**.9);V.append(P(a,e,.0022+.002*ss(0,.12,j/(ne-1))));UV.append((.02+.10*((i*3)%8)/8,mix(.86,.99,j/(ne-1))));CO.append((.18,.0,.75,1))
    for i in range(na):
        for j in range(ne-1):a=k0+i*ne+j;b=k0+((i+1)%na)*ne+j;F.append((a,b,b+1,a+1))
    under=len(F)
    def facew(z):return tab(z,[(1.30,.034),(1.35,.050),(1.40,.058),(1.44,.064),(1.50,.066),(1.53,.056),(1.555,.02),(1.565,0)])
    G=Vector((0,0,-1))
    def push(p,off):
        a,e,r=sph(p)
        n=None
        if e>-46 and r<.24:
            s=S(a,e)+off*(.8+.2*ss(-30,20,e))
            if r<s:p=CEN+(p-CEN)*(s/r);n=(p-CEN).normalized()
        if p.z<1.42:
            q,nn,_,dist=TB.find_nearest(p,.2)
            if q is not None:
                sd=(p-q).dot(nn)
                if sd<off:p=p+nn*(off-sd)*.9;n=nn
        if p.y<CEN.y-.035 and p.z<1.565:
            w=facew(p.z)
            if abs(p.x)<w:p=Vector((math.copysign(w,p.x or 1),p.y,p.z))
        return p,n
    def run(p,d,off,zend,step,grav=.16,sway=0,seed=0):
        out=[p.copy()]
        for k in range(120):
            g=grav if p.z>1.46 else .5
            d=(d*(1-g)+G*g).normalized();s=sway*min(1,.35+k/16)
            if p.z<1.47 and off<.013:d=(d+Vector((-p.x,-(p.y+.075),0))*1.6).normalized()
            q=p+d*step+Vector((noise.noise(Vector((k*.22,seed,1)))*s,noise.noise(Vector((k*.22,seed,5)))*s,0));q,n=push(q,off)
            a_,e_,r_=sph(q)
            if q.z>1.41:
                s_=S(a_,e_)+off
                if r_>s_:q=CEN+(q-CEN)*((r_+(s_-r_)*.55*ss(1.41,1.47,q.z))/r_)
            nd=q-p
            if nd.length<1e-5:break
            d=(d*.35+nd.normalized()*.65).normalized();p=p+nd*(step/nd.length) if nd.length>step*1.6 else q;out.append(p.copy())
            if p.z<zend:break
        return out
    def resample(pts,n,pw=1):
        for _ in range(4):pts=[pts[0]]+[a*.25+b*.5+c*.25 for a,b,c in zip(pts,pts[1:],pts[2:])]+[pts[-1]]
        L=[0]
        for i,(a,b) in enumerate(zip(pts,pts[1:])):
            c=pts[min(len(pts)-1,i+2)]-b;t=(b-a).angle(c,0) if (b-a).length>1e-7 and c.length>1e-7 else 0
            L.append(L[-1]+(b-a).length+min(.5,t)*.045)
        o=[];j=0
        for i in range(n+1):
            t=L[-1]*(i/n)**pw
            while j<len(L)-2 and L[j+1]<t:j+=1
            o.append(pts[j].lerp(pts[j+1],min(1,(t-L[j])/max(1e-9,L[j+1]-L[j]))))
        return o
    def outward(p):
        a=p-Vector((0,CEN.y,p.z)) if p.z<1.47 else p-CEN
        return a.normalized() if a.length>1e-6 else Vector((0,-1,0))
    def card(pts,w0,w1,col,shade,rows=3,bulge=.22,twist=0,kind=0,wm=None):
        n=len(pts)-1;k=len(V);u0,u1=col/8+.004,(col+1)/8-.004
        if rng.random()<.5:u0,u1=u1,u0
        for i,p in enumerate(pts):
            t=(pts[min(n,i+1)]-pts[max(0,i-1)]).normalized();o=outward(p);s=t.cross(o);s=s.normalized() if s.length>1e-5 else Vector((1,0,0));o=s.cross(t)
            tw=twist*i/n;s,o=s*math.cos(tw)+o*math.sin(tw),o*math.cos(tw)-s*math.sin(tw)
            f=i/n;w=mix(w0,w1,f)*(wm(f) if wm else 1)*.5
            for r in range(rows):
                x=r/(rows-1)*2-1;V.append(p+s*x*w+o*(1-x*x)*w*bulge);UV.append((mix(u0,u1,r/(rows-1)),1-f*.985));CO.append((shade,f,kind*.25,1))
        for i in range(n):
            for r in range(rows-1):a=k+i*rows+r;F.append((a,a+1,a+1+rows,a+rows))
    paths=[]
    # clumps from the middle parting, in three layers
    for layer,(cnt,off) in enumerate([(24,.0045),(23,.0070),(20,.0092)]):
        for side in(-1,1):
            for i in range(cnt):
                f=(i+U(.15,.85))/cnt;ph=mix(43,158,f**.92)             # along the parting: hairline, crown, back of the head
                e=ph if ph<=90 else 180-ph;a=0 if ph<=90 else 180
                p=P(a,e,off*U(.2,.8));p.x+=side*U(.0,.004)+.0045*noise.noise(Vector((ph*.075,3,0)));
                d=Vector((side,-.10+.45*f+U(-.1,.1),-.12))
                if f>.6:d=Vector((side*(1.15-f*.95),.6,-.25-U(0,.4)))
                if f<.2:d=Vector((side,.05,-.30-U(0,.25)))
                front=f<.42;zend=U(1.06,1.17) if front else U(1.05,1.20)
                if layer==2:zend+=U(0,.10)
                pts=run(p,d,off*U(.75,1.3),zend,.010,grav=.13+.05*(1-f)+U(-.02,.04),sway=.0065,seed=len(paths)*3.1)
                if len(pts)<8:continue
                n=18 if front else 14;q=resample(pts,n);w=(U(.022,.032),U(.013,.023),U(.007,.015))[layer]
                j=U(0,6);card(q,w,w*U(.22,.45),int(rng.integers(1,4)) if layer<1 else int(rng.integers(3,6)),U(.35,1),3,.26,U(-.5,.5),0,lambda t,j=j:(1-.30*ss(.12,.4,t))*(.88+.24*math.sin(t*11+j)))
                paths.append(pts)
    # the back of the head: straight down over nape and back, so no gap opens under the crown
    for i in range(30):
        a=180+(i-14.5)/14.5*92+U(-4,4);e=U(8,48);p=P(a,e,.005);o=dirv(a,0);pts=run(p,Vector((o.x*.2,o.y*.2+.05,-1)),U(.004,.009),U(1.06,1.19),.010,grav=.3,sway=.004,seed=300+i*2.7)
        if len(pts)<8:continue
        w=U(.024,.034);card(resample(pts,12),w,w*U(.25,.5),int(rng.integers(0,5)),U(.35,1),3,.24,U(-.4,.4));paths.append(pts)
    # thin wet strands stuck to forehead and cheeks: drawn on her face from the front, clear of eyes and mouth
    EY=[(.0315,1.487,.0235,.0190),(-.0315,1.487,.0235,.0190)]
    def stuck(way,off=.0012,w=.005,col=6):
        pts=[]
        for (x0,z0),(x1,z1) in zip(way,way[1:]):
            m=max(2,int(math.hypot(x1-x0,z1-z0)/.006))
            for i in range(m):pts.append((mix(x0,x1,i/m),mix(z0,z1,i/m)))
        pts.append(way[-1]);o=[];sd=U(0,99)
        for i,(x,z) in enumerate(pts):
            x+=.0045*noise.noise(Vector((i*.17,sd,0)));z+=.002*noise.noise(Vector((i*.17,sd,4)))
            for ex,ez,rx,rz in EY:
                k=math.hypot((x-ex)/rx,(z-ez)/rz)
                if k<1:x=ex+(x-ex)/max(k,.05);z=ez+(z-ez)/max(k,.05)
            if z<1.452 and abs(x)<.040:x=math.copysign(.040,x)
            h=TS.ray_cast(Vector((x,-.6,z)),Vector((0,1,0))) if TS else (None,)
            if h[0] is None or h[0].y>-.09:h=TH.ray_cast(Vector((x,-.6,z)),Vector((0,1,0)))
            if h[0] is None:break
            if o and (h[0]-o[-1]).length>.025:break
            o.append(h[0]+h[1]*off)
        if len(o)>4:card(resample(o,min(14,max(6,len(o)//2))),w,w*.45,col,U(.5,1),2,0,0,1)
    for s in(-1,1):
        for way,w in [([(.004,1.572),(.020,1.548),(.041,1.525),(.056,1.500),(.060,1.470),(.054,1.440),(.049,1.41)],.0075),([(.008,1.572),(.030,1.556),(.052,1.528),(.063,1.49),(.064,1.45)],.009),([(.012,1.570),(.016,1.545),(.013,1.522),(.007,1.508)],.0045),
                      ([(.022,1.570),(.040,1.548),(.057,1.512),(.058,1.482),(.047,1.462),(.044,1.44)],.005),([(.030,1.566),(.049,1.538),(.062,1.505),(.066,1.46),(.060,1.42),(.050,1.385)],.008),([(.002,1.573),(.010,1.558),(.028,1.532),(.036,1.514)],.004)]:
            j=U(-.004,.004);stuck([(s*(x+j*(i>0)),z+U(-.003,.003)) for i,(x,z) in enumerate(way)],w=w*U(1.5,2.1))
    # thicker locks that have come loose and lie over temple and cheek, not the same on both sides
    for way,w in [([(-.006,1.572),(-.034,1.552),(-.054,1.520),(-.0575,1.488),(-.056,1.456),(-.047,1.430),(-.046,1.395)],.017),([(-.020,1.570),(-.047,1.544),(-.061,1.51),(-.065,1.47),(-.058,1.42),(-.054,1.38)],.015),([(.016,1.571),(.045,1.546),(.060,1.512),(.0625,1.47),(.056,1.435),(.052,1.39)],.014),([(.000,1.573),(-.016,1.548),(-.022,1.526),(-.036,1.514),(-.054,1.504)],.009),([(.010,1.572),(.022,1.544),(.020,1.522),(.027,1.511)],.008)]:stuck(way,.0022,w,5)
    stuck([(-.003,1.572),(.006,1.552),(-.004,1.534),(.004,1.516),(.001,1.503)],w=.008);stuck([(.006,1.573),(-.014,1.552),(-.030,1.538),(-.049,1.522),(-.060,1.49)],w=.010);stuck([(-.012,1.571),(.012,1.549),(.026,1.526),(.045,1.514)],w=.007)
    # fine loose strands along the lengths, and fly-aways that catch the light
    for i in range(44):
        p=paths[int(rng.integers(0,len(paths)))];a=int(U(.05,.45)*len(p));b=int(U(.75,1)*len(p));q=p[a:b]
        if len(q)<6:continue
        o=Vector((U(-1,1),U(-1,1),0))*.012;q=[x+o*math.sin(min(1,i/len(q)*1.6)*1.7)+outward(x)*.004 for i,x in enumerate(q)]
        card(resample(q,9),U(.006,.010),.003,6,U(.5,1),2,0,U(-2,2),1)
    for i in range(84):
        p=paths[int(rng.integers(0,len(paths)))];a=int(U(0,.55)*len(p));p0=p[a];o=outward(p0);t=(p[min(len(p)-1,a+2)]-p0).normalized();L=U(.03,.085)*(1.3 if p0.z<1.45 else .8)
        d=(o*U(.35,.9)+t*U(.4,1)+Vector((U(-.5,.5),U(-.4,.4),U(-.1,.5)))).normalized();q=[p0.copy()];x=p0.copy();c=Vector((U(-1,1),U(-1,1),U(-1.6,.0)))*.24
        if p0.y<CEN.y-.03 and abs(p0.x)<.08 and p0.z<1.56:d.x=math.copysign(abs(d.x)+.4,p0.x);d.normalize();c.x=abs(c.x)*math.copysign(1,p0.x)
        for k in range(12):d=(d+c).normalized();x=x+d*L/12;q.append(x.copy())
        q=[push(x,.003)[0] for x in q];card(resample(q,7),U(.0035,.006),.002,7,U(.6,1),2,0,U(-1,1),2)
    me=D.meshes.new('hair');me.from_pydata([tuple(v) for v in V],[],F);u=me.uv_layers.new(name='UVMap').data;c=me.color_attributes.new('Col','FLOAT_COLOR','POINT').data
    for i,p in enumerate(me.polygons):
        p.use_smooth=True
        for l in p.loop_indices:u[l].uv=UV[me.loops[l].vertex_index]
    for i,q in enumerate(CO):c[i].color=q
    me.update();ob=D.objects.new('hair',me);m=D.materials.new('hair');me.materials.append(m)
    # ---- crooked cap
    cv=[];cf=[];cu=[];n=30;rows=[(0,0),(.018,.2),(.037,.4),(.054,.6),(.058,.68)]
    roll,tilt=math.radians(11),math.radians(-9)
    for i in range(n+1):
        th=mix(-86,86,i/n);tr=math.radians(th);bx,by=.064*math.sin(tr),-.090-.046*math.cos(tr)+.026
        for h,v in rows:
            fl=1+h*1.5+.03*math.cos(tr);w=.0025*noise.noise(Vector((i*.35,h*70,3)));x=bx*fl;y=(by+.09)*fl-.108;z=1.586+h*.88*(1+.10*math.cos(tr))+w;cv.append(Vector((x+w,y+w*1.5,z)));cu.append((i/n,1-v*.6))
        top=cv[-1].copy()
        for j in range(1,7):
            f=j/6;e=Vector((.058*math.sin(tr),.020+.018*math.cos(tr),1.592));q=top.lerp(e,f);q.z=mix(top.z,e.z,f**1.7)+.004*math.sin(f*3.1)+.004*noise.noise(Vector((i*.3,j*.6,9)));cv.append(q);cu.append((i/n,1-.6*.68-(f*.5)))
    m_=len(rows)+6
    for i in range(n):
        for j in range(m_-1):a=i*m_+j;cf.append((a,a+m_,a+m_+1,a+1))
    piv=Vector((0,-.095,1.585))
    from mathutils import Matrix
    M=Matrix.Translation(piv+Vector((.010,.012,.000)))@Matrix.Rotation(roll,4,'Y')@Matrix.Rotation(tilt,4,'X')@Matrix.Translation(-piv);cv=[M@v for v in cv]
    for i in range(n+1):                                                      # the crown slopes down and lies on the back of her head
        th=mix(-86,86,i/n);a=180-th*.80;e=60-12*math.cos(math.radians(th));en=CEN+dirv(a,e)*(S(a,e)+.012);t0=cv[i*m_+len(rows)-1].copy()
        for j in range(1,7):f=j/6;q=t0.lerp(en,f);q.z+=.012*math.sin(f*math.pi)+.003*noise.noise(Vector((i*.4,j*.7,9)))*(1-f);cv[i*m_+len(rows)-1+j]=q
    for i in range(n+1):                                                      # sit the lower edge on the hair
        for j,k in((0,1.),(1,.6),(2,.25)):
            v=cv[i*m_+j];a,e,r=sph(v);t=CEN+dirv(a,e)*(S(a,e)+(.0105,.013,.016)[j]-.004*abs(i/n*2-1)**3);cv[i*m_+j]=v.lerp(t,k*(1 if j==0 else ss(.045,0,abs(r-S(a,e)))))
    mc=D.meshes.new('cap');mc.from_pydata([tuple(v) for v in cv],[],cf);u=mc.uv_layers.new(name='UVMap').data
    for l in mc.loops:u[l.index].uv=cu[l.vertex_index]
    for p in mc.polygons:p.use_smooth=True
    cap=D.objects.new('cap',mc);mc.materials.append(D.materials.new('cap'))
    # ---- long cracked nails, one mesh each, named after the bone it belongs to
    nails=[];nm=D.materials.new('nail');B=rig.data.bones;W=rig.matrix_world
    gi={g.index:g.name for g in body.vertex_groups};tipv={}
    for v,w in zip(body.data.vertices,BW):
        if v.groups:
            g=max(v.groups,key=lambda g:g.weight);tipv.setdefault(gi[g.group],[]).append(w)
    for sd in('L','R'):
        ha=W@B['hand.'+sd].head_local;dd=((W@B['f_middle.03.'+sd].head_local)-ha).normalized();ac=(W@B['f_index.01.'+sd].head_local)-(W@B['f_pinky.01.'+sd].head_local);palm=(dd.cross(ac)*(1 if sd=='L' else -1)).normalized()
        if sd=='L':print('palm L',[round(x,2) for x in palm])
        for fn in('f_index.03.','f_middle.03.','f_ring.03.','f_pinky.03.','thumb.03.'):
            b=B[fn+sd];h=W@b.head_local;p=b.parent;ax=(h-(W@p.head_local)).normalized();vs=tipv.get(fn+sd) or [h];L=max((v-h).dot(ax) for v in vs);tip=h+ax*L
            bk=-palm if 'thumb' not in fn else (-palm-ax*(-palm).dot(ax)+Vector((0,-.4,0))).normalized();bk=(bk-ax*bk.dot(ax)).normalized();sidev=ax.cross(bk).normalized()
            q=tip-ax*.009;hit=TB.ray_cast(q+bk*.02,-bk,.04);base=hit[0]+bk*.0004 if hit[0] else q+bk*.005
            ln=U(.017,.026)*(1 if 'pinky' not in fn else .85);w=.0050 if 'thumb' not in fn else .0062;vv=[];ff=[];ns=6
            for i in range(ns+1):
                f=i/ns;c=base+ax*ln*f-bk*(.004*f*f+.0012*f);ww=w*(1-.25*f-.55*max(0,f-.7)/.3);jag=U(-.0016,.0016) if i==ns else 0
                for x in(-1,0,1):vv.append(c+sidev*x*ww-bk*(.0014*x*x)+ax*(jag*x+(U(-.002,.002) if i==ns else 0)))
            for i in range(ns):
                for r in(0,1):a=i*3+r;ff.append((a,a+1,a+4,a+3))
            me2=D.meshes.new('n');me2.from_pydata([tuple(v) for v in vv],[],ff);me2.materials.append(nm);uu=me2.uv_layers.new(name='UVMap').data
            for l in me2.loops:uu[l.index].uv=((l.vertex_index%3)/2,(l.vertex_index//3)/ns)
            for p in me2.polygons:p.use_smooth=True
            nails.append(D.objects.new('nail_'+(fn+sd).replace('.',''),me2))
    for o in list(D.objects):
        if o not in(ob,cap,*nails):D.objects.remove(o,do_unlink=True)
    for o in(ob,cap,*nails):bpy.context.scene.collection.objects.link(o)
    print('hair tris',sum(len(p.vertices)-2 for p in me.polygons),'under',under*2,'cap',len(cf)*2,'verts',len(V),'length',round(min(v.z for v in V),3))
    bpy.ops.export_scene.gltf(filepath=HD+'hair.glb',export_format='GLB',export_yup=True,export_materials='EXPORT',export_image_format='NONE',export_vertex_color='ACTIVE',export_all_vertex_colors=True,export_animations=False,export_skins=False)
    print('hair.glb',os.path.getsize(HD+'hair.glb')//1024,'KB')
    # ---- strand texture: 8 columns, root at the top. R shade, G sideways tilt, B strand number, A cover
    W_,H_=1024,1024;cw=W_//8;tex=np.zeros((H_,W_,4),'f4');tex[...,1]=.5;tex[...,0]=.35;y=np.arange(H_)/H_;px=np.arange(cw)+.5
    for col in range(8):
        n,wmin,wmax,sp=[(74,2.,4.2,.94),(66,2.,4.6,.92),(52,1.8,4.,.92),(44,1.8,4.4,.90),(24,1.6,3.2,.86),(17,1.5,3.,.84),(4,2.6,4.8,.30),(1,4.5,5.5,.05)][col]
        zb=np.zeros((H_,cw))-1
        for s in range(n):
            x0=.5+sp*(rng.random()-.5) if n>1 else .5;x1=.5+(x0-.5)*rng.uniform(.35,1.0)+rng.normal()*.05;ph=rng.random(3)*6.3;am=(.028 if n>4 else .05)*(1 if n>1 else 2.2)
            xc=(x0+(x1-x0)*y**1.2+am*np.sin(y*rng.uniform(3,9)+ph[0])*y**.5+am*.4*np.sin(y*rng.uniform(14,26)+ph[1]))*cw
            w=rng.uniform(wmin,wmax)*(1-.45*y);end=rng.uniform(.62,1.0) if n>4 else rng.uniform(.85,1.);w=w*np.clip((end-y)/.10,0,1)**.6
            d=(px[None,:]-xc[:,None])/np.maximum(w[:,None],1e-3);al=np.clip((1.0-np.abs(d))*w[:,None]*.9+.0,0,1)*(np.abs(d)<1);h=np.sqrt(np.clip(1-d*d,0,1))*rng.uniform(.5,1)
            o=(h>zb)&(al>.02);sh=rng.uniform(.25,1);bn=rng.random();t=tex[:,col*cw:(col+1)*cw]
            keep=np.maximum(t[...,3],al);t[...,0]=np.where(o,sh*(.35+.65*h),t[...,0]);t[...,1]=np.where(o,.5+.5*np.clip(d,-1,1)*.95,t[...,1]);t[...,2]=np.where(o,bn,t[...,2]);t[...,3]=keep;zb=np.where(o,h,zb)
    a=tex[...,3]
    for _ in range(14):                                                        # bleed colours outwards so edges do not go grey when small
        k=a<.02;acc=np.zeros_like(tex[...,:3]);cn=np.zeros_like(a)
        for sx in(-1,1):q=np.roll(tex,sx,1);ok=(q[...,3]>.02)|(q[...,3]<0);acc+=q[...,:3]*ok[...,None];cn+=ok
        z=k&(cn>0)&(a>=0);tex[...,:3][z]=acc[z]/cn[z][:,None];tex[...,3][z]=-1;a=tex[...,3]
    tex[...,3]=np.clip(tex[...,3],0,1);save(tex,HD+'hair_a.webp',72)
    # ---- cap cloth: yellowed linen, a faded cross, old blood
    h,w=512,1024;Y,X=np.mgrid[0:h,0:w].astype('f4');X/=w;Y/=h
    def N(fx,fy,s):
        g=np.random.default_rng(s).random((fy+2,fx+2)).astype('f4');x=X*fx;y=Y*fy;i=x.astype(int);k=y.astype(int);u=x-i;v=y-k;u=u*u*(3-2*u);v=v*v*(3-2*v);return (g[k,i]*(1-u)+g[k,i+1]*u)*(1-v)+(g[k+1,i]*(1-u)+g[k+1,i+1]*u)*v
    f=lambda s,a=6,b=3:N(a,b,s)*.5+N(a*2,b*2,s+1)*.27+N(a*5,b*5,s+2)*.15+N(a*12,b*12,s+3)*.08
    c=np.stack([.66+0*X,.63+0*X,.54+0*X],-1);st=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
    def lay(m,q):
        for i in range(3):c[...,i]=c[...,i]*(1-m)+q[i]*m
    c*=(.80+.30*f(3,14,7))[...,None];c*=(1-.035*(np.sin(X*w*1.57)*np.sin(Y*h*1.57)))[...,None];lay(st(.46,.62,f(20))*.6,(.42,.34,.20));ed=np.abs(f(24)-.52);lay(st(.018,.002,ed)*.35,(.30,.21,.10));lay(st(.10,.0,Y)*.6,(.14,.09,.06))
    lay(st(.03,.0,np.abs(Y-.055))*.0,(0,0,0));r=lambda cx,cy,a,b:((np.abs(X-cx)<a)&(np.abs(Y-cy)<b)).astype('f4')
    cr=np.maximum(r(.5,.20,.0165,.105),r(.5,.20,.050,.034));lay(cr*(.45+.45*st(.35,.55,f(40,20,10))),(.34,.035,.03))
    b=f(60,5,4);sp=st(.55,.60,b+.30*np.exp(-((X-.71)/.13)**2-((Y-.22)/.20)**2)-.10);lay(sp*.9,(.12,.016,.012))
    dr=np.zeros_like(X)
    for i in range(26):
        x=rng.uniform(.58,.86) if i<18 else rng.uniform(.1,.9);y1=rng.uniform(.2,.5);wd=rng.uniform(.001,.0035);dr=np.maximum(dr,st(wd,wd*.4,np.abs(X-x-.002*np.sin(Y*40+i)))*st(y1+.02,y1,Y)*(Y<y1+.02)*(rng.random()*.5+.5))
    lay(dr*.8,(.15,.02,.014));rr=np.random.default_rng(5)
    for i in range(150):
        x,y,q=rr.random(),rr.random()*.55,rr.random()**3*.007+.0008;lay(st(q,q*.6,np.hypot(X-x,(Y-y)*.5)),(.16,.022,.016))
    save(c.astype('f4'),HD+'hair_cap.webp',80)

# ================================================================== marks on skin and gown, in the body's UVs
def marks():
    N=1024;me=body.data;me.calc_loop_triangles();uv=me.uv_layers[0].data;pos=np.zeros((N,N,3),'f4');nor=np.zeros((N,N,3),'f4');hit=np.zeros((N,N),bool);part=np.zeros((N,N),'i4')-1
    gi={g.index:g.name for g in body.vertex_groups};names=[];main=[]
    for v in me.vertices:g=max(v.groups,key=lambda g:g.weight) if v.groups else None;main.append(gi[g.group] if g else '')
    KN=lambda s:0 if s.startswith('head') or s.startswith(('eye','lolid','uplid','Brow','Mouth')) else 1 if s=='neck' else 2 if s.startswith(('upper_arm','forearm')) else 3 if s.startswith(('hand','f_','thumb')) else 4 if s.startswith('shoulder') else 5
    kv=[KN(s) for s in main]
    for t in me.loop_triangles:
        q=np.array([uv[l].uv[:] for l in t.loops]);q=np.stack([q[:,0]*N,(1-q[:,1])*N],1);P=np.array([BW[i][:] for i in t.vertices]);lo=np.floor(q.min(0)-1.5).astype(int).clip(0,N-1);hi=np.ceil(q.max(0)+1.5).astype(int).clip(0,N)
        a,b,c=q;dn=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
        if abs(dn)<1e-9:continue
        yy,xx=np.mgrid[lo[1]:hi[1],lo[0]:hi[0]]+.5;w0=((b[1]-c[1])*(xx-c[0])+(c[0]-b[0])*(yy-c[1]))/dn;w1=((c[1]-a[1])*(xx-c[0])+(a[0]-c[0])*(yy-c[1]))/dn;w2=1-w0-w1
        e=1.5*max(1e-6,1/math.sqrt(abs(dn)));m=(w0>-e)&(w1>-e)&(w2>-e);inn=(w0>=0)&(w1>=0)&(w2>=0);s=(slice(lo[1],hi[1]),slice(lo[0],hi[0]));m&=inn|~hit[s]
        pos[s][m]=(w0[...,None]*P[0]+w1[...,None]*P[1]+w2[...,None]*P[2])[m];nr=np.cross(P[1]-P[0],P[2]-P[0]);nor[s][m]=nr/(np.linalg.norm(nr)+1e-12);hit[s]|=inn;kk=[kv[i] for i in t.vertices];part[s][m]=max(set(kk),key=kk.count)
    on=part>=0;print('texels',on.sum())
    st=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
    g3=np.random.default_rng(3).random((64,64,64)).astype('f4')
    def n3(p,f):
        x=p*f+31.7;i=np.floor(x).astype(int);u=x-i;u=u*u*(3-2*u);i%=64;j=(i+1)%64;X0,Y0,Z0=i[...,0],i[...,1],i[...,2];X1,Y1,Z1=j[...,0],j[...,1],j[...,2];a,b,c=u[...,0],u[...,1],u[...,2]
        L=lambda q,r,k:q*(1-k)+r*k;return L(L(L(g3[X0,Y0,Z0],g3[X1,Y0,Z0],a),L(g3[X0,Y1,Z0],g3[X1,Y1,Z0],a),b),L(L(g3[X0,Y0,Z1],g3[X1,Y0,Z1],a),L(g3[X0,Y1,Z1],g3[X1,Y1,Z1],a),b),c)
    fb=lambda p,f:n3(p,f)*.55+n3(p,f*2.1)*.28+n3(p,f*4.3)*.17
    # branching veins grown over the surface
    B=rig.data.bones;WM=rig.matrix_world;bp=lambda n:WM@B[n].head_local;pts=[]
    def grow(p,d,L,r,depth=0):
        n=int(L/.0035);k=0
        for i in range(n):
            f=1-i/n;q=TB.find_nearest(p)
            if q[0] is None:break
            nn=q[1];p=q[0];pts.append((p.copy(),r*(.35+.65*f)))
            j=Vector((noise.noise(p*46+Vector((depth*7,0,0))),noise.noise(p*46+Vector((9,depth,0))),noise.noise(p*46+Vector((0,5,depth)))))
            d=d+j*.42;d=(d-nn*d.dot(nn)).normalized();p=p+d*.0035;k+=1
            if depth<3 and k>5 and rng.random()<.085:
                k=0;s=nn.cross(d)*(1 if rng.random()<.5 else -1);grow(p.copy(),(d+s*U(.6,1.1)).normalized(),L*(1-i/n)*U(.35,.75),r*.66,depth+1)
    for sd in('L','R'):
        a,e,h=bp('upper_arm.'+sd),bp('forearm.'+sd),bp('hand.'+sd)
        for i in range(8):
            t=math.tau*i/8+U(-.3,.3);ax=(e-a).normalized();o=ax.orthogonal().normalized();o=o*math.cos(t)+ax.cross(o)*math.sin(t);grow(a.lerp(e,U(.05,.35))+o*.05,ax,U(.25,.45),U(.0016,.0026))
            ax=(h-e).normalized();o=ax.orthogonal().normalized();o=o*math.cos(t)+ax.cross(o)*math.sin(t);grow(e.lerp(h,U(.1,.5))+o*.04,ax,U(.18,.32),U(.0013,.0022))
        for fn in('f_index','f_middle','f_ring','f_pinky','thumb'):
            t=bp(fn+'.03.'+sd)
            for i in range(3):o=Vector((U(-1,1),U(-1,1),U(-1,1)))*.02;grow(h+o,(t-h).normalized(),(t-h).length*U(.8,1.15),U(.0011,.0018))
    for i in range(22):
        t=U(-math.pi,math.pi);grow(Vector((.06*math.sin(t),-.09-.06*math.cos(t),U(1.29,1.34))),Vector((U(-.3,.3),0,1)),U(.08,.16),U(.0013,.0022))
    kd=KDTree(len(pts))
    for i,(p,r) in enumerate(pts):kd.insert(p,i)
    kd.balance();vein=np.zeros((N,N),'f4');sel=on&np.isin(part,(0,1,2,3,4));ys,xs=np.nonzero(sel)
    for y,x in zip(ys,xs):
        c,i,d=kd.find(pos[y,x]);r=pts[i][1]
        if d<r*4:vein[y,x]=.86*max(0,1-(d/r)**1.6)+.30*max(0,1-d/(r*4))**2 if d<r else .30*max(0,1-d/(r*4))**2
    hz=pos[...,2];vein=np.where(part==0,vein*st(1.45,1.40,hz),vein)
    # dead fingertips
    tips=np.zeros((N,N),'f4')
    for sd in('L','R'):
        for fn in('f_index','f_middle','f_ring','f_pinky','thumb'):
            t=np.array(bp(fn+'.03.'+sd)[:]);q=np.array(bp(fn+'.02.'+sd)[:]);ax=(t-q)/np.linalg.norm(t-q);r=pos-t;al=(r*ax).sum(-1);pd=np.linalg.norm(r-al[...,None]*ax,axis=-1);m=(part==3)&(pd<.014);tips=np.maximum(tips,np.where(m,st(-.022,.014,al+.012*(n3(pos,160)-.5)),0))
    tips=np.maximum(tips,np.where(part==3,.35*st(.5,.75,fb(pos,60)),0))
    # blood that ran from the mouth down the front, long dry
    front=st(.1,-.35,nor[...,1])*np.isin(part,(1,4,5));x=pos[...,0];q=np.stack([x*46,0*x,hz*3.0],-1);col=n3(q,1.)*.6+n3(q*2.3,1.)*.4;q2=np.stack([x*130,0*x,hz*5],-1);fine=n3(q2,1.);cx=x-.012
    reach=1.30-.62*np.clip(col-.18,0,1)*np.exp(-(cx/.085)**2)*1.45-.10*fine*np.exp(-(cx/.10)**2);blood=st(reach-.012,reach+.03,hz)*np.exp(-(cx/.115)**4)*st(1.40,1.34,hz)
    blood*=.55+.6*fb(pos,38);pool=np.exp(-(cx/.10)**2-((hz-1.17)/.11)**2);blood=np.maximum(blood,st(.52,.68,fb(pos,17)*.75+pool*.42));spl=st(.80,.86,n3(pos,95))*st(.55,.7,n3(pos,14));blood=np.clip(np.maximum(blood,spl*.8)*front,0,1)
    hands=np.where(part==3,st(.52,.72,fb(pos,26))*.75,0);blood=np.maximum(blood,hands)
    low=np.isin(part,(5,));grime=np.where(low,np.clip(st(.62,.02,hz+.30*(fb(pos,9)-.5))*.9+st(.55,.78,fb(pos,6))*.55,0,1),0);grime=np.maximum(grime,np.where(np.isin(part,(1,2,4)),st(.52,.80,fb(pos,13))*.75,0));grime=np.where(part==3,tips,grime)
    for sd in('L','R'):                                                        # rope marks where the old cuff was
        h,f=np.array(bp('hand.'+sd)[:]),np.array(bp('forearm.'+sd)[:]);ax=(h-f)/np.linalg.norm(h-f);al=((pos-h)*ax).sum(-1);m=np.isin(part,(2,3))&(np.linalg.norm(pos-h,axis=-1)<.08);w=.010*(n3(pos,45)-.5);grime=np.maximum(grime,np.where(m,st(-.040,-.018,al+w)*st(.020,.004,al+w)*(.55+.4*n3(pos,120)),0))
    # bare arms and neck: the sleeve ends in rags above the elbow
    bare=np.zeros((N,N),'f4');edge=np.zeros((N,N),'f4')
    for sd in('L','R'):
        a,e=np.array(bp('upper_arm.'+sd)[:]),np.array(bp('forearm.'+sd)[:]);ax=(e-a)/np.linalg.norm(e-a);al=((pos-a)*ax).sum(-1)/np.linalg.norm(e-a);s=1 if sd=='L' else -1;m=(part==2)&(x*s>0);rag=.34+.50*(n3(pos*np.array([1,1,.5]),62)-.5)+.30*(n3(pos,150)-.5)+.25*(n3(pos,24)-.5);bare=np.where(m,np.maximum(bare,(al>rag)),bare);d=al-rag;edge=np.maximum(edge,np.where(m,np.where(d<0,.35+.65*st(-.20,-.015,d),.6*st(.12,.0,d)),0))
    bare=np.where((part==1)|(part==0)|((part==4)|(part==5))&(hz>1.29),np.maximum(bare,hz>1.318+.02*(n3(pos,60)-.5)),bare);bare=np.where(part==3,1,bare)
    legs=pos[on][:,2];print('lowest cloth',legs.min());lowz=.07
    hh,ww=np.mgrid[0:N,0:N]/N;boot=((ww>.54)&(ww<.72)&(hh>.59)&(hh<.75))|((ww>.47)&(ww<.67)&(hh>.90))
    tear=np.where((part==5)&~boot,st(.0,.05,(lowz-.02+.11*np.clip(n3(np.stack([x*60,pos[...,1]*60,hz*7],-1),1.)*1.25-.35,0,1)+.05*fine)-hz)*(hz>.0),0)
    im=D.images.load(HD+'nurse_d.webp');w0,h0=im.size;q=np.empty(w0*h0*4,'f4');im.pixels.foreach_get(q);q=q.reshape(h0,w0,4)[::-1][::h0//N,::w0//N,:3];navy=(q.max(-1)<.30)&(q[...,2]>q[...,0]*1.02);print('navy',navy.mean())
    bare=np.where(part==3,0,bare*navy);tear=np.where(part==3,.3,tear);old=np.isin(part,(0,1))&(((pos[...,1]>-.078)&(hz>1.365))|(hz>1.578));tear=np.where(old,.5,tear);bare=np.where(old,0,bare)  # her old painted hair goes black
    grime=np.maximum(grime,edge)
    wet=np.clip(st(.45,.7,fb(pos,8))*.8+st(.5,.1,hz)*.7+blood*.5,0,1)
    def bleed(a):
        a=a.copy();k=on.copy()
        for _ in range(6):
            acc=np.zeros_like(a);n=np.zeros(k.shape)
            for s in((0,1),(0,-1),(1,0),(-1,0)):q=np.roll(k,s,(0,1));acc+=np.roll(a,s,(0,1))*q[...,None];n+=q
            z=~k&(n>0);a[z]=acc[z]/n[z][:,None];k|=z
        return a
    save(bleed(np.stack([vein,blood,grime],-1).astype('f4')),HD+'hair_body.webp',84);save(bleed(np.stack([bare,tear,wet],-1).astype('f4')),HD+'hair_skin.webp',86)
if 'body' in WHAT:marks()
if 'hair' in WHAT:hair()
