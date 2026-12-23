# Model library for the hospital: blender -b --factory-startup -P tools/blender/models.py
# Geometry comes from assets/*.json, sharper textures from next/assets/level.glb, the rest is built here. Writes work/models.blend
import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from kit import *
import bpy,bmesh,math,random,json,time,shutil
import numpy as np
from mathutils import Vector,Matrix,Euler
T0=time.time();random.seed(7);ROOT=os.path.abspath(HERE+'../..')+os.sep;OLD=ROOT+'assets'+os.sep
bpy.ops.wm.read_factory_settings(use_empty=True);D=bpy.data;C=bpy.context;col=C.scene.collection
def link(o):col.objects.link(o);return o
def imp(f):
    old=set(D.objects);bpy.ops.import_scene.gltf(filepath=f);return [o for o in D.objects if o not in old]
# ---- the newer materials, and four small models that only exist in the newer level
new=imp(ROOT+'next/assets/level.glb');NEW={m.name:m for m in D.materials}
C.view_layer.update()
def cut(mats,at,rz,box=1.6,z0=-9,z1=9):
    """copy the faces of one placed model out of the joined level and put it back at its own origin"""
    M=(Matrix.Translation(at)@Matrix.Rotation(math.radians(rz),4,'Z')).inverted();out=[]
    for o in new:
        if o.type!='MESH' or not o.name.startswith('STATIC'):continue
        ids=[i for i,m in enumerate(o.data.materials) if m.name in mats]
        if not ids:continue
        bm=bmesh.new();bm.from_mesh(o.data);bm.transform(M@o.matrix_world)
        kill=[f for f in bm.faces if f.material_index not in ids or f.calc_center_median().length>box]
        bmesh.ops.delete(bm,geom=kill,context='FACES')
        if bm.faces:
            me=D.meshes.new('cut');bm.to_mesh(me)
            for m in o.data.materials:me.materials.append(m)
            out.append(link(D.objects.new('cut',me)))
        bm.free()
    return out
MODELS={}
def tris(o):return sum(len(p.vertices)-2 for p in o.data.polygons)
def join(os_,name):
    os_=[o for o in os_ if o.type=='MESH']
    if len(os_)>1:
        with C.temp_override(active_object=os_[0],object=os_[0],selected_objects=os_,selected_editable_objects=os_):bpy.ops.object.join()
    os_[0].name=name;return os_[0]
def bake_xf(o,M=Matrix()):
    """freeze world transform into the mesh, origin to the world origin"""
    o.data=o.data.copy() if o.data.users>1 else o.data;o.data.transform(M@o.matrix_world);
    if (M@o.matrix_world).determinant()<0:o.data.flip_normals()
    o.parent=None;o.matrix_world=Matrix();return o
def origin(o,p):o.data.transform(Matrix.Translation(-Vector(p)));o.location=p
def decim(o,cap):
    t=tris(o)
    if cap and t>cap:
        m=o.modifiers.new('d','DECIMATE');m.ratio=cap/t
        with C.temp_override(object=o,active_object=o):bpy.ops.object.modifier_apply(modifier='d')
def old(n,cap=None,s=(1,1,1),fit=None,move=(),skip=()):
    p=WORK+'tmp_'+n+'.gltf';shutil.copy(OLD+n+'.json',p)
    j=json.load(open(p))
    for im in j.get('images',[]):
        if 'uri' in im and not im['uri'].startswith('data:'):im['uri']=os.path.relpath(OLD+im['uri'],WORK)
    for b in j.get('buffers',[]):
        if 'uri' in b and not b['uri'].startswith('data:'):b['uri']=os.path.relpath(OLD+b['uri'],WORK)
    json.dump(j,open(p,'w'));os_=imp(p);os.remove(p);C.view_layer.update();ms=[o for o in os_ if o.type=='MESH' and not any(k in o.name for k in skip)]
    lo=[min((o.matrix_world@Vector(b))[i] for o in ms for b in o.bound_box) for i in range(3)];hi=[max((o.matrix_world@Vector(b))[i] for o in ms for b in o.bound_box) for i in range(3)]
    if fit:s=(fit/(hi[2]-lo[2]),)*3
    S=Matrix.Diagonal((*s,1));tot=sum(tris(o) for o in ms);st=[];mv=[]
    org={o.name:S@o.matrix_world.translation for o in ms}
    for o in ms:
        nm=o.name
        for i,m in enumerate(o.data.materials):
            b=m.name.split('.')[0]
            if b in NEW and NEW[b]!=m:o.data.materials[i]=NEW[b]
        bake_xf(o,S)
        if cap and tot>cap:decim(o,max(40,int(tris(o)*cap/tot)))
        k=[k for k in move if k in nm]
        if k:mv.append((o,k[0],org[nm]))
        else:st.append(o)
    parts=[join(st,n)] if st else []
    for k in move:
        g=[(o,p) for o,q,p in mv if q==k]
        if g:
            p=g[0][1];o=join([x for x,_ in g],n+'_'+k);origin(o,p);parts.append(o)
    for o in os_:
        try:
            if o.name in D.objects and o not in parts and o.type!='MESH':D.objects.remove(o,do_unlink=True)
        except ReferenceError:pass
    MODELS[n]=parts;return parts
def flat(n,c,r=.8,metal=0,emit=None):
    m=D.materials.new(n);m.use_nodes=True;p=m.node_tree.nodes['Principled BSDF'];p.inputs['Base Color'].default_value=(*c,1);p.inputs['Roughness'].default_value=r;p.inputs['Metallic'].default_value=metal
    if emit:p.inputs['Emission Color'].default_value=(*emit[0],1);p.inputs['Emission Strength'].default_value=emit[1]
    return m
for m in list(NEW.values()):
    if m.name in('linen','blanket','steel','dark','curtain','doorpaint','tube','bulb','paper'):m.name='x_'+m.name
LINEN=flat('linen',(.47,.45,.38),.95);BLANK=flat('blanket',(.16,.21,.22),1);STEEL=flat('steel',(.35,.37,.37),.38,.8);DARK=flat('dark',(.02,.022,.022),.6);CURT=flat('curtain',(.36,.43,.36),1);DOORM=flat('doorpaint',(.12,.19,.155),.5);LOCK=flat('locker',(.17,.24,.25),.45,.25);MARK=flat('numplate',(.075,.072,.06),.8,.35);CARD=flat('cardplate',(.13,.10,.052),.95);RED=flat('redglass',(.5,.02,.01),.3,0,((1,.04,.02),1));BAG=flat('bag',(.6,.68,.62),.2);RUG=flat('rug',(.12,.022,.02),1);BRASS=flat('brass',(.55,.38,.12),.35,.7)
def mesh(n,v,f,mats,mi=None,smooth=True):
    me=D.meshes.new(n);me.from_pydata([tuple(p) for p in v],[],f);o=link(D.objects.new(n,me))
    for m in mats:me.materials.append(m)
    for i,p in enumerate(me.polygons):
        p.use_smooth=smooth
        if mi:p.material_index=mi[i]
    me.validate();me.update();return o
def nz(x,y,s=0):return .5*math.sin(x*7.1+s)*math.cos(y*5.3+s*2)+.3*math.sin(x*13+y*9+s*3)+.2*math.cos(y*21-x*17+s)
def boxes(n,bs,mats,bevel=0):
    """bs: (x0,y0,z0,x1,y1,z1,material index)"""
    v=[];f=[];mi=[]
    for x0,y0,z0,x1,y1,z1,m in bs:
        k=len(v);v+=[(x,y,z) for x in(x0,x1) for y in(y0,y1) for z in(z0,z1)]
        for q in((0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)):f.append(tuple(k+i for i in q));mi.append(m)
    o=mesh(n,v,f,mats,mi,False)
    if bevel:
        m=o.modifiers.new('b','BEVEL');m.width=bevel;m.segments=2;m.limit_method='ANGLE'
        with C.temp_override(object=o,active_object=o):bpy.ops.object.modifier_apply(modifier='b')
        for p in o.data.polygons:p.use_smooth=True
        m=o.modifiers.new('n','WEIGHTED_NORMAL');m.keep_sharp=True
        with C.temp_override(object=o,active_object=o):bpy.ops.object.modifier_apply(modifier='n')
    return o
def tube(n,pts,r,m,seg=8):
    vs=[];fs=[];pts=[Vector(p) for p in pts]
    for k,p in enumerate(pts):
        a=pts[max(0,k-1)];b=pts[min(len(pts)-1,k+1)];t=(b-a).normalized();u=t.orthogonal().normalized() if abs(t.z)>.9 else t.cross(Vector((0,0,1))).normalized();w=t.cross(u);rr=r[k] if isinstance(r,(list,tuple)) else r
        for i in range(seg):q=2*math.pi*i/seg;vs.append(p+u*math.cos(q)*rr+w*math.sin(q)*rr)
    for k in range(len(pts)-1):
        for i in range(seg):a=k*seg+i;b=k*seg+(i+1)%seg;fs.append((a,b,b+seg,a+seg))
    fs+=[tuple(reversed(range(seg))),tuple(range(len(vs)-seg,len(vs)))]
    return mesh(n,vs,fs,[m])
def model(n,os_,moving=()):
    base=join(os_,n);MODELS[n]=[base,*moving]
def boxuv(o,s):
    uv=(o.data.uv_layers.active or o.data.uv_layers.new(name='UVMap')).data
    for p in o.data.polygons:
        n=p.normal
        for li in p.loop_indices:
            x,y,z=o.data.vertices[o.data.loops[li].vertex_index].co
            uv[li].uv=((x/s,y/s) if abs(n.z)>.7 else ((y/s,z/s) if abs(n.x)>.7 else (x/s,z/s)))
# ---- models from the older game
for a in [('old_bed_frame',5200),('plastic_monobloc_chair_01',2600),('SchoolChair_01',3600),('steel_frame_shelves_01',3200,(1,1,1),1.95),('cardboard_box_01',1600),('trashbag',2600),('bleach_bottle',1200),('metal_stool_01',2600),('vintage_crutches_01',2600),('wooden_bookshelf_worn',3600),('metal_trash_can',3600,(1,1,1),.75),('wall_clock',2200),('medical_box',2400),('WetFloorSign_01',None),('korean_fire_extinguisher_01',2800),('tool_cart',5200),('vintage_suitcase',4000),('wheelchair_01',5600),('binder_notebook',1600),('clipboard',1500),('portable_generator',7600,(2,2,2))]:old(*a)
old('metal_office_desk',5517,(1,1,1.06));old('painted_wooden_nightstand',None,move=('drawer',));old('painted_wooden_cabinet_02',None,(.95,)*3,move=('drawer','door'))
old('rollershutter_door',None,(1.76,1,1.08),skip=('graffiti',))
g=old('large_iron_gate',7000,(.66,.66,.66*1.18),move=('left_door','right_door'))
# hinges on the outer posts
for o in g[1:]:
    p=o.location.copy();o.data.transform(Matrix.Translation(p));o.location=(0,0,0);origin(o,((-1.43 if 'left' in o.name else 1.43)*.66,0,0))
# ---- models from the newer level
def small(n,mats,at,rz,box,cap=None):
    p=cut(mats,at,rz,box)
    if not p:print('NOT FOUND',n);return
    o=join(p,n);
    keep=sorted({q.material_index for q in o.data.polygons});ms=[o.data.materials[i] for i in keep];re={a:i for i,a in enumerate(keep)}
    ids=[re[q.material_index] for q in o.data.polygons];o.data.materials.clear()
    for m in ms:o.data.materials.append(m)
    for q,i in zip(o.data.polygons,ids):q.material_index=i
    decim(o,cap);MODELS[n]=[o]
names=[m for m in NEW]
like=lambda *k:[m for m in names if any(x in m for x in k)]
small('sconce',like('industrial_caged_sconce'),(4.9,.02,2.35),180,.8);small('oil_lamp',like('vintage_oil_lamp'),(1.8-.86+.08,6.93+.80,.615),40,.4)
small('desk_lamp',like('desk_lamp_arm_01'),(17.5,3.35,.765),215,.9);small('hanging_light',like('caged_hanging_light'),(4.9,-5.1,3.4),0,1.5);small('telephone',like('vintage_telephone_wall_clock'),(13.25,3.4,1.5),90,.8)
for o in new:
    if o.name in D.objects:D.objects.remove(o,do_unlink=True)
for o in list(D.objects):
    if 'graffiti' in o.name:D.objects.remove(o,do_unlink=True)
def only(n,key,ax=(0,1,2),pad=.004,centre=True):
    """several variants came in one file: keep the group of touching parts that key() ranks first"""
    o=MODELS[n][0];bm=bmesh.new();bm.from_mesh(o.data);seen=set();G=[]
    for v in bm.verts:
        if v in seen:continue
        st=[v];seen.add(v);isl=[]
        while st:
            a=st.pop();isl.append(a)
            for e in a.link_edges:
                b=e.other_vert(a)
                if b not in seen:seen.add(b);st.append(b)
        c=np.array([a.co for a in isl]);G.append([c.min(0)-pad,c.max(0)+pad,isl])
    go=True
    while go:
        go=False;i=0
        while i<len(G):
            j=i+1
            while j<len(G):
                if all(G[i][0][k]<=G[j][1][k] and G[j][0][k]<=G[i][1][k] for k in ax):
                    G[i]=[np.minimum(G[i][0],G[j][0]),np.maximum(G[i][1],G[j][1]),G[i][2]+G[j][2]];G.pop(j);go=True
                else:j+=1
            i+=1
    for g in G:print('  part of',n,len(g[2]),g[0].round(2),g[1].round(2))
    k=min(G,key=lambda g:key(g[0],g[1],len(g[2])));kill=[v for g in G if g is not k for v in g[2]];bmesh.ops.delete(bm,geom=kill,context='VERTS')
    if centre:bmesh.ops.translate(bm,verts=bm.verts,vec=(-(k[0][0]+k[1][0])/2,-(k[0][1]+k[1][1])/2,-k[0][2]-pad))
    bm.to_mesh(o.data);bm.free()
only('metal_trash_can',lambda a,b,n:a[0],(0,),.0);only('vintage_suitcase',lambda a,b,n:a[0],(0,),0);only('binder_notebook',lambda a,b,n:-(b[2]-a[2]),(0,),0)
only('sconce',lambda a,b,n:(a[2]>-.05,a[0]),(0,2),0,False)
o=MODELS['sconce'][0];o.data.transform(Matrix.Translation((.5,0,0)))
for o in MODELS['wall_clock']:
    ix=[i for i,m in enumerate(o.data.materials) if 'glass' in m.name];bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.material_index in ix],context='FACES');bm.to_mesh(o.data);bm.free()
# ---- bank of four lockers, front face at y=-.955, doors hinge on their left edge
def lockers():
    b=[(-1,-.94,0,1,-.36,.08,1),(-1,-.95,2.10,1,-.36,2.16,0)]
    for i in range(5):x=-1+i*.5;b.append((max(-1,x-.012),-.94,.08,min(1,x+.012),-.36,2.10,0))
    b.append((-1,-.40,.08,1,-.36,2.10,1));o=boxes('locker_bank',b,[LOCK,DARK],.004);boxuv(o,1.2)
    e=[];SEG={'1':'bc','2':'abged','3':'abgcd','4':'fgbc'}          # stencilled numbers over the doors
    for i in range(4):
        x=-.75+i*.5;e.append((x-.055,-.957,2.103,x+.055,-.949,2.150,0));h=.016;w_=.010;t=.0032
        for k in SEG[str(i+1)]:
            x0,z0,x1,z1={'a':(-w_,h,w_,h+t),'g':(-w_,0,w_,t),'d':(-w_,-h,w_,-h+t),'b':(w_-t,t,w_,h),'c':(w_-t,-h,w_,0),'f':(-w_,t,-w_+t,h),'e':(-w_,-h,-w_+t,0)}[k];e.append((x+x0,-.9585,2.126+z0,x+x1,-.9565,2.126+z1,1))
    model('locker_bank',[o,boxes('ln',e,[MARK,CARD])])
    b=[(0,-.012,0,.47,.012,2.0,0),(.02,-.018,.02,.45,-.012,.03,0)]
    for z in(1.72,1.68,1.64,1.60,1.56,1.52,.42,.38,.34,.30):b+=[(.11,-.024,z,.36,-.010,z+.012,0),(.12,-.0135,z-.012,.35,-.0118,z,1)]
    b+=[(.405,-.034,.98,.435,-.010,1.14,2),(.411,-.046,1.03,.429,-.030,1.06,2),(.16,-.016,1.82,.31,-.011,1.86,3),(.19,-.016,1.24,.28,-.011,1.31,4),(0,-.02,.18,.02,.014,.26,2),(0,-.02,1.75,.02,.014,1.83,2)]
    o=boxes('locker_door',b,[LOCK,DARK,STEEL,MARK,CARD],.003);boxuv(o,1.2);model('locker_door',[o])
lockers()
# ---- double-door leaf, hinge at the origin, opens along +x
def leaf(n,w,h,glass=True):
    g0,g1=w*.24,w*.76;b=[]
    if glass:b+=[(0,-.022,.02,w,.022,1.3,0),(0,-.022,1.3,g0,.022,1.92,0),(g1,-.022,1.3,w,.022,1.92,0),(0,-.022,1.92,w,.022,h,0),(g0,-.004,1.3,g1,.004,1.92,1)]+[(g0-.025,-.03,1.275,g1+.025,.03,1.3,2),(g0-.025,-.03,1.92,g1+.025,.03,1.945,2),(g0-.025,-.03,1.3,g0,.03,1.92,2),(g1,-.03,1.3,g1+.025,.03,1.92,2)]
    b+=[(.04,-.027,.05,w-.04,.027,.36,2),(w-.11,-.03,.88,w-.04,.03,1.16,2),(w-.10,-.075,1.0,w-.05,.075,1.025,2),(0,-.03,.3,.03,.03,.42,2),(0,-.03,1.8,.03,.03,1.92,2)]
    o=boxes(n,b,[DOORM,DARK,STEEL],.004);boxuv(o,1.2);model(n,[o])
leaf('door_leaf',.9,2.3)
def curtain(n,L,amp,fold,z0=.32,z1=2.28):
    N=int(L*52);vs=[];fs=[]
    for j in range(9):
        q=j/8
        for i in range(N+1):
            u=i/N;vs.append((math.sin(u*fold*2*math.pi)*amp*(1.2-.45*q)+.018*math.sin(i*.31+j*.8),(u-.5)*L*(1-.05*math.sin(q*3.1)),z0+.012*math.sin(i*.5)*(1-q)+(z1-z0)*q))
    for j in range(8):
        for i in range(N):a=j*(N+1)+i;fs.append((a,a+1,a+N+2,a+N+1))
    o=mesh(n,vs,fs,[CURT]);boxuv(o,1);t=tube('rl',[(0,-L/2-.9,2.32),(0,L/2+.1,2.32)],.013,STEEL,6);h=[tube('rh',[(0,y,2.32),(0,y,3.3)],.007,STEEL,5) for y in(-L/2-.85,L/2+.05)];model(n,[o,t,*h])
curtain('curtain_a',1.15,.055,11);curtain('curtain_b',.75,.06,9)
def iv():
    p=[tube('i',[(0,0,.07),(0,0,1.95)],.013,STEEL),tube('i',[(-.17,0,1.93),(.17,0,1.93)],.008,STEEL,6),tube('i',[(.13,0,1.56),(.13,0,1.60),(.13,0,1.64),(.13,0,1.82),(.13,0,1.86),(.13,0,1.92)],[.008,.03,.055,.055,.03,.006],BAG,10),tube('i',[(.13,0,1.57),(.12,.03,1.3),(.07,.06,1.0),(.10,.05,.8),(.03,.02,1.05)],.005,BAG,5)]
    for i in range(5):a=i*1.2566;p+=[tube('i',[(0,0,.10),(.14*math.cos(a),.14*math.sin(a),.085),(.27*math.cos(a),.27*math.sin(a),.055)],.012,STEEL,6),tube('i',[(.27*math.cos(a)-.012,.27*math.sin(a),.026),(.27*math.cos(a)+.012,.27*math.sin(a),.026)],.026,DARK,10)]
    model('iv',p)
iv()
def radiator(w=1.1):
    p=[]
    for i in range(int(w/.075)):X=-w/2+i*.075+.03;p.append(tube('r',[(X,0,.15),(X,0,.20),(X,0,.45),(X,0,.72),(X,0,.77)],[.018,.032,.028,.032,.018],DOORM,8))
    for z in(.21,.71):p.append(tube('r',[(-w/2-.04,0,z),(w/2+.04,0,z)],.02,DOORM,8))
    p+=[tube('r',[(w/2+.04,0,.21),(w/2+.12,0,.21),(w/2+.12,0,0)],.013,STEEL,6),tube('r',[(w/2+.04,-.02,.21),(w/2+.04,-.07,.21)],.022,DARK,8)];model('radiator',p)
radiator()
# ---- bedding; the +x side hangs high so you can see out from under the bed
def bedding(name,body=False,seed=0,rumple=1):
    P=[]
    def cush(w,l,h,x0,y0,z0,m,n=10,puff=.03,sd=0):
        vs=[];fs=[]
        for o in(1,0):
            for j in range(n+1):
                for i in range(n+1):
                    u=i/n*2-1;v=j/n*2-1;e=(1-abs(u)**6)*(1-abs(v)**6);vs.append((x0+u*w/2,y0+v*l/2,z0+(h*(.55+.45*e**.5)+puff*e*(1+.5*nz(u*1.5,v*1.5,sd)) if o else 0)))
        k=(n+1)**2;q=lambda i,j,o=0:o+j*(n+1)+i
        for j in range(n):
            for i in range(n):fs+=[(q(i,j),q(i+1,j),q(i+1,j+1),q(i,j+1)),(q(i,j+1,k),q(i+1,j+1,k),q(i+1,j,k),q(i,j,k))]
        for i in range(n):fs+=[(q(i,0,k),q(i+1,0,k),q(i+1,0),q(i,0)),(q(i+1,n,k),q(i,n,k),q(i,n),q(i+1,n)),(q(0,i+1,k),q(0,i,k),q(0,i),q(0,i+1)),(q(n,i,k),q(n,i+1,k),q(n,i+1),q(n,i))]
        o=mesh('c',vs,fs,[m]);boxuv(o,1);P.append(o)
    cush(.86,1.86,.17,0,0,.47,LINEN,8,.01,seed);cush(.6,.36,.09,.02,.72,.63,LINEN,12,.05,seed+4)
    nx,ny=30,42;vs=[];y0,y1=(-.99,.93) if body else (-.99,.30+.12*(seed%2))
    for j in range(ny+1):
        for i in range(nx+1):
            u=i/nx*2-1;v=j/ny;y=y0+(y1-y0)*v;x=u*(.66 if u<0 else .56);top=.665
            if body:
                b=0;r=max(0,1-((x)/.13)**2-((y-.70)/.17)**2);b=max(b,.19*r**.5);w=.23-.07*max(0,min(1,(.35-y)/1.0));tz=.20-.05*max(0,min(1,(.3-y)/1.2));r=max(0,1-(x/w)**2)
                if y<.52:b=max(b,tz*r**.5)
                for sx in(-.08,.08):r=max(0,1-((x-sx)/.07)**2-((y+.86)/.10)**2);b=max(b,.23*r**.5)
                top+=b+.012*nz(x*3,y*3,seed)
            else:top+=.018+rumple*(.034*max(0,nz(x*2.2,y*2.0,seed))+.014*nz(x*5,y*4,seed+1))+(.05*math.exp(-((v-1)/.06)**2))
            d=max(0,abs(x)-.44)
            if d>0:z=top-(d*1.9)-.01*math.sin(y*19+seed)*d*8;x=math.copysign(.44+.035+.022*math.sin(y*17+seed)*min(1,d*8),x)
            else:z=top
            vs.append((x,y,z))
    fs=[(j*(nx+1)+i,j*(nx+1)+i+1,(j+1)*(nx+1)+i+1,(j+1)*(nx+1)+i) for j in range(ny) for i in range(nx)]
    o=mesh('b',vs,fs,[LINEN if body else BLANK]);boxuv(o,1);P.append(o);model(name,P)
for i in range(3):bedding(f'bedding_{i}',False,i+1,1+.5*i)
for o in MODELS['bedding_1']:
    o.data.transform(Matrix.Scale(-1,4,(1,0,0)));o.data.flip_normals()
bedding('bedding_body',True,5)
# ---- small dressing; the colours go into the vertex colour (one white material)
WHITE=flat('dressing',(.8,.8,.8),.75);PAINT={}
def rows(n,items):
    v=[];f=[];c=[]
    for x0,y0,z0,x1,y1,z1,k in items:
        a=len(v);v+=[(x,y,z) for x in(x0,x1) for y in(y0,y1) for z in(z0,z1)];c+=[k]*8
        for q in((0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)):f.append(tuple(a+i for i in q))
    model(n,[mesh(n,v,f,[WHITE],None,False)]);PAINT[n]=c
R=random.Random(3)
def books(n,w):
    x=-w/2;b=[]
    while x<w/2-.05:
        t=R.uniform(.018,.055);h=R.uniform(.17,.255);d=R.uniform(.13,.18)
        if R.random()<.12:x+=R.uniform(.03,.10);continue
        k=R.choice([(.23,.07,.05),(.08,.12,.10),(.10,.10,.16),(.28,.22,.13),(.05,.05,.05),(.35,.31,.23),(.16,.10,.05)]);b+=[(x,-d/2,0,x+t-.002,d/2,h,k),(x+.003,-d/2-.001,h*.72,x+t-.005,-d/2,h*.80,(.5,.42,.25))];x+=t
    rows(n,b)
books('books_a',1.1);books('books_b',.95)
b=[]
for i in range(26):
    x=R.uniform(-.44,.44);y=R.uniform(-.12,.12);w=R.uniform(.022,.04);h=R.uniform(.07,.16);k=R.choice([(.17,.07,.02),(.17,.07,.02),(.62,.62,.58),(.05,.14,.10),(.45,.40,.30)]);b+=[(x-w,y-w,0,x+w,y+w,h*.78,k),(x-w*.5,y-w*.5,h*.78,x+w*.5,y+w*.5,h,(.55,.53,.48)),(x-w*1.02,y-w*1.02,h*.22,x+w*1.02,y+w*1.02,h*.55,(.66,.62,.52))]
rows('bottles',b)
def rubble():
    R=random.Random(12);bm=bmesh.new();c=[]
    def chip(x,y,rx,ry,rz,n,k):
        m=bmesh.new();vs=[]
        for i in range(n):
            a=i*2.4+R.uniform(-.5,.5);h=1-2*(i+.5)/n;q=(1-h*h)**.5;w=R.uniform(.72,1.1);vs.append(m.verts.new((rx*q*math.cos(a)*w,ry*q*math.sin(a)*w,rz*h*w)))
        e=bmesh.ops.convex_hull(m,input=vs);bmesh.ops.delete(m,geom=[v for v in m.verts if not v.link_faces],context='VERTS');m.transform(Matrix.Rotation(R.uniform(0,6.28),4,'Z')@Matrix.Rotation(R.uniform(-.35,.35),4,'X'));z=min(v.co.z for v in m.verts);me=D.meshes.new('t');bmesh.ops.translate(m,verts=m.verts,vec=(x,y,-z-.15*rz));m.to_mesh(me);m.free();bm.from_mesh(me)
        for v in me.vertices:g=R.uniform(.72,1.12);c.append(tuple(q*g for q in k))
        D.meshes.remove(me)
    for i in range(24):
        big=i<4;brick=i%4==1;t=R.uniform(.045,.085) if big else R.uniform(.013,.036);x,y=max(-1,min(.6,R.gauss(-.1,.34 if big else .42))),max(-.6,min(.6,R.gauss(0,.24)));g=R.uniform(.075,.15)
        chip(x,y,t*R.uniform(.9,1.5),t*R.uniform(.7,1),t*(R.uniform(.45,.7) if brick else R.uniform(.22,.4)),9 if big else 7,(.13*g/.11,.045,.026) if brick else(g,g*.93,g*.80))
    for i in range(26):t=R.uniform(.003,.009);g=R.uniform(.06,.12);chip(max(-1,min(.6,R.gauss(-.1,.4))),max(-.6,min(.6,R.gauss(0,.28))),t,t,t*.5,4,(g,g*.92,g*.8))
    me=D.meshes.new('rubble');bm.to_mesh(me);bm.free();o=link(D.objects.new('rubble',me));me.materials.append(flat('plasterdust',(.8,.8,.8),1));o.data.uv_layers.new(name='UVMap');PAINT['rubble']=c;model('rubble',[o])
rubble()
v=[];f=[]
for i in range(11):
    a=R.uniform(0,6.28);x,y=R.gauss(0,.5),R.gauss(0,.4);z=.004+.0012*i;k=len(v)
    for j,(u,w) in enumerate(((-.105,-.148),(.105,-.148),(.105,.148),(-.105,.148))):v.append((x+u*math.cos(a)-w*math.sin(a),y+u*math.sin(a)+w*math.cos(a),z+(.012 if j==i%4 else 0)))
    f.append((k,k+1,k+2,k+3))
o=mesh('papers',v,f,[LINEN],None,False);model('papers',[o])
# ---- red emergency bulkhead, wall plate at y=0 facing -y
b=boxes('bk',[(-.15,-.035,-.09,.15,0,.09,0)],[DARK],.01);t=[tube('bk',[(-.115,-.07,0),(-.10,-.07,0),(.10,-.07,0),(.115,-.07,0)],[.02,.045,.045,.02],RED,12)]
for x in(-.08,-.027,.027,.08):t.append(tube('bk',[(x,-.03,-.075),(x,-.09,-.06),(x,-.125,0),(x,-.09,.06),(x,-.03,.075)],.004,STEEL,5))
model('bulkhead',[b,*t])
# ---- fuse board on the generator, sockets face -y; and a rug, a fuse, a noticeboard frame
b=boxes('fb',[(-.538,-.13,.35,.538,.112,1.75,0),(-.50,-.145,.80,.50,-.13,1.36,1),(-.50,-.15,1.46,.50,-.13,1.68,0)]+[(x-.085,-.17,z,x+.085,-.14,z+.05,2) for x in(-.29,0,.29) for z in(.93,1.19)]+[(x-.10,-.150,.88,x+.10,-.143,1.29,3) for x in(-.29,0,.29)]+[(-.46,-.16,.44,.46,-.13,.70,0),(-.52,-.10,0,-.44,.10,.35,1),(.44,-.10,0,.52,.10,.35,1)],[LOCK,DARK,BRASS,flat('bakelite',(.075,.035,.022),.35)],.006)
RUST=flat('bareedge',(.17,.13,.10),.7,.4);R_=random.Random(5);d=[]
d+=[(-.50,.110,.42,.50,.121,1.68,0),(-.44,.119,.50,-.04,.1225,.86,1),(.04,.119,.50,.44,.1225,.86,1),(-.44,.119,1.26,.44,.1225,1.58,1)]         # back door and its vent openings
for x0,x1,z0,n_ in((-.44,-.04,.50,8),(.04,.44,.50,8),(-.44,.44,1.26,7)):d+=[(x0,.119,z0+.012+i*.044,x1,.130,z0+.036+i*.044,0) for i in range(n_)]
d+=[(-.13,.119,.96,.13,.1245,1.14,4),(-.115,.1240,1.085,.115,.1255,1.125,5),(-.10,.1240,1.05,.10,.1252,1.058,5),(-.10,.1240,1.02,.07,.1252,1.028,5),(-.10,.1240,.99,.09,.1252,.998,5),(.46,.119,1.0,.485,.130,1.10,2)]     # warning plate, catch
for sx in(-1,1):                          # sides: a raised cover with slots
    q=lambda a,b:tuple(sorted((sx*a,sx*b)));x=q(.536,.543);y=q(.541,.5445);w=q(.541,.550)
    d+=[(x[0],-.09,.46,x[1],.075,1.64,0),(y[0],-.065,1.12,y[1],.05,1.54,1)]+[(w[0],-.065,1.135+i*.052,w[1],.05,1.162+i*.052,0) for i in range(8)]
for i in range(26):                       # paint knocked off the edges
    z=R_.uniform(.36,1.72);l=R_.uniform(.012,.07);sx=R_.choice((-1,1));f_=R_.random()<.5;t=R_.uniform(.004,.011)
    d.append((sx*.538-(t if sx>0 else .001),(-.1312 if f_ else .112-t),z,sx*.538+(t if sx<0 else .001),(-.130+t if f_ else .1132),z+l,3))
for i in range(12):x=R_.uniform(-.5,.5);l=R_.uniform(.02,.09);d.append((x,-.1312,1.75-R_.uniform(.004,.012),x+l*.6,-.10,1.7512,3))
det=boxes('fd',d,[LOCK,DARK,STEEL,RUST,CARD,DARK]);p_=[b,det]
for x,y0,y1 in((-.47,.119,.128),(.47,.119,.128)):
    for z in(.45,.98,1.65):p_.append(tube('fs',[(x,y0,z),(x,y1,z)],.013,STEEL,6))
for sx in(-1,1):
    for y in(-.075,.06):
        for z in(.49,1.61):p_.append(tube('fs',[(sx*.542,y,z),(sx*.5495,y,z)],.010,STEEL,6))
for x in(.30,.38):p_+=[tube('fc',[(x,.02,1.74),(x,.02,3.30)],.021,STEEL,8),tube('fc',[(x,.02,1.75),(x,.02,1.80)],.032,DARK,8),tube('fc',[(x,.02,2.5),(x,.02,2.55)],.028,DARK,8)]
p_.append(tube('fc',[(-.22,.03,.36),(-.22,.03,0)],.024,STEEL,8))
for o in p_:boxuv(o,1.2)
model('fuse_board',p_)
# ---- notice boards: one drawn picture holds the cork, twelve sheets of paper and the pin colours
def atlas():
    g=np.random.default_rng(4);A=np.zeros((512,1024,3),'f4')
    def sm(a,k):
        for _ in range(k):a=(a+np.roll(a,1,0)+np.roll(a,-1,0)+np.roll(a,1,1)+np.roll(a,-1,1))/5
        return a
    n1,n2,n3=[(lambda q:(q-q.mean())/q.std())(sm(g.standard_normal((336,512)),k)) for k in(1,3,40)]
    c=np.array([.40,.255,.135])*(1+.13*n1+.12*n2+.10*n3)[...,None];c[n2>1.7]*=.45;c[n1<-2.1]*=1.35
    yy,xx=np.mgrid[0:336,0:512]
    for _ in range(5):                    # paler patches where paper used to hang
        x,y,w,h=g.integers(20,420),g.integers(20,240),g.integers(45,80),g.integers(55,90);c[y:y+h,x:x+w]*=1.13
    for _ in range(60):x,y=g.integers(4,508),g.integers(4,332);c[y-1:y+1,x-1:x+1]*=.35
    A[:336,:512]=c
    tones=[(.62,.57,.43),(.55,.52,.44),(.60,.49,.30),(.50,.55,.50),(.66,.62,.52),(.52,.45,.33),(.58,.44,.40),(.47,.49,.52),(.64,.58,.40),(.55,.53,.47),(.60,.55,.38),(.50,.46,.38)]
    for i,t in enumerate(tones):
        x0,y0=(i*128,336) if i<8 else(512+(i-8)*128,0);W_,H_=128,176;q=np.ones((H_,W_,3),'f4')*np.array(t);q*=(1+.05*sm(g.standard_normal((H_,W_)),6)/.12)[...,None]
        ink=np.array([.12,.11,.11]) if i%4 else np.array([.10,.13,.26]);dim=.55+.25*g.random()
        def box_(x,y,w,h,k=dim,c_=ink):q[y:y+h,x:x+w]=q[y:y+h,x:x+w]*(1-k)+c_*k
        if i%3!=2:box_(14,12,int(g.integers(60,100)),7,.8);box_(14,23,int(g.integers(30,60)),3)
        if i in(2,8):                      # a large printed notice
            box_(10,10,108,30,.8,np.array([.36,.07,.05]));box_(18,20,92,9,.75,np.array(t))
            for y in(56,72,88):box_(16,y,int(g.integers(70,96)),6,.7)
            for y in range(112,164,9):box_(16,y,int(g.integers(50,96)),2)
        elif i in(3,9):                    # a rota
            for y in range(36,166,13):box_(12,y,104,1)
            for x in(12,44,68,92,115):box_(x,36,1,118)
            for _ in range(22):box_(int(g.choice([47,71,95])),39+13*int(g.integers(0,9)),int(g.integers(8,18)),5,.5)
        elif i==5:                         # a faded photograph
            box_(10,10,108,120,.85,np.array([.16,.15,.13]));yy_,xx_=np.mgrid[0:H_,0:W_]
            for cx,cy in((40,66),(66,58),(92,68)):
                m=((xx_-cx)/9)**2+((yy_-cy)/12)**2<1;q[m]=(.36,.33,.28);m=(abs(xx_-cx)<15)&(yy_>cy+13)&(yy_<130);q[m]=(.30,.29,.26)
            box_(26,142,76,3)
        else:
            y=36
            while y<160:
                if g.random()<.13:y+=9;continue
                x=14
                while x<108:w=int(g.integers(5,17));box_(x,y,min(w,112-x),2);x+=w+3
                    
                y+=int(g.choice([6,6,7]))
        if i in(1,6,10):yy_,xx_=np.mgrid[0:H_,0:W_];d_=np.hypot(xx_-92,yy_-142);q[(d_<17)&(d_>13)]*=(.75,.42,.40)
        d_=np.minimum.reduce([np.arange(W_)[None,:].repeat(H_,0),W_-1-np.arange(W_)[None,:].repeat(H_,0),np.arange(H_)[:,None].repeat(W_,1),H_-1-np.arange(H_)[:,None].repeat(W_,1)]);q*=(.80+.20*np.clip(d_/7,0,1))[...,None];q[H_//2]*=.88
        A[y0:y0+H_,x0:x0+W_]=q
    for i,k in enumerate([(.34,.05,.04),(.06,.12,.28),(.40,.29,.06),(.10,.22,.12),(.30,.29,.27)]):A[190:320,520+i*90:600+i*90]=k
    im=D.images.new('notice_atlas',1024,512,alpha=False);im.pixels.foreach_set(np.concatenate([np.clip(A[::-1],0,1),np.ones((512,1024,1),'f4')],2).astype('f4').ravel());im.pack();return im
NOTE=D.materials.new('notice');NOTE.use_nodes=True;p=NOTE.node_tree.nodes['Principled BSDF'];p.inputs['Roughness'].default_value=.95;t=NOTE.node_tree.nodes.new('ShaderNodeTexImage');t.image=atlas();NOTE.node_tree.links.new(t.outputs[0],p.inputs['Base Color'])
def board(name,sheets,seed):
    R_=random.Random(seed);f=boxes('nb',[(-.62,-.03,-.42,.62,0,-.385,0),(-.62,-.03,.385,.62,0,.42,0),(-.62,-.03,-.385,-.585,0,.385,0),(.585,-.03,-.385,.62,0,.385,0)],[flat('boardframe',(.085,.05,.028),.7)]);boxuv(f,1)
    v=[(-.585,-.014,-.385),(.585,-.014,-.385),(.585,-.014,.385),(-.585,-.014,.385)];fs=[(0,1,2,3)];uv=[[(.002,.348),(.498,.348),(.498,.998),(.002,.998)]]
    for k,(i,x,z,w,h,a,curl,torn) in enumerate(sheets):
        u0,v0=(i*128,336) if i<8 else(512+(i-8)*128,0);b0=len(v);nx_,ny_=3,4;ca,sa=math.cos(a),math.sin(a);y=-.0155-.0012*k
        for j in range(ny_+1):
            for q in range(nx_+1):
                s_,t_=q/nx_,j/ny_;X,Z=(s_-.5)*w,(t_-.5)*h;c=max(0,1-t_*1.6)*(s_ if curl>0 else 1-s_)*abs(curl)+.002*math.sin(q*2+j);v.append((x+X*ca-Z*sa,y-c,z+X*sa+Z*ca))
        for j in range(ny_):
            for q in range(nx_):
                m=lambda A_,B_:(b0+B_*(nx_+1)+A_);c=[(q,j),(q+1,j),(q+1,j+1),(q,j+1)]
                if torn and j==0 and q==(nx_-1 if torn>0 else 0):c=[c[0],c[2],c[3]] if torn>0 else [c[1],c[2],c[3]]
                if torn==2 and j==1 and q==nx_-1:c=[c[0],c[2],c[3]]
                fs.append(tuple(m(*e) for e in c));uv.append([((u0+2+124*e[0]/nx_)/1024,1-(v0+174-172*e[1]/ny_)/512) for e in c])
        for px in((0,) if w<.2 or k%3 else(-.42,.42)):          # pins
            X,Z=px*w,h*.5-.014;cx,cz=x+X*ca-Z*sa,z+X*sa+Z*ca;b1=len(v);col=(560+R_.randrange(5)*90)/1024
            v+=[(cx+.0065*math.cos(e*1.2566),y-.003,cz+.0065*math.sin(e*1.2566)) for e in range(5)]+[(cx,y-.013,cz)]
            for e in range(5):fs.append((b1+e,b1+(e+1)%5,b1+5));uv.append([(col,.5)]*3)
    o=mesh('ns',v,fs,[NOTE],None,False);l=o.data.uv_layers.new(name='UVMap').data
    for p,c in zip(o.data.polygons,uv):
        for li,e in zip(p.loop_indices,c):l[li].uv=e
        if (p.normal.y>0):p.flip()
    model(name,[f,o])
board('notice_board',[(2,-.40,.12,.26,.36,.03,.0,0),(3,-.09,.17,.25,.33,-.05,.02,0),(0,.20,.19,.21,.297,.06,.045,0),(5,.45,.20,.17,.22,-.10,.03,0),(1,-.33,-.21,.20,.27,-.08,-.05,0),(6,-.07,-.19,.15,.21,.13,.0,1),(4,.17,-.17,.21,.297,-.04,.02,2),(7,.43,-.13,.19,.27,.09,.05,0)],3)
board('notice_board_b',[(8,.36,.10,.27,.37,-.04,.02,0),(9,-.36,.13,.28,.36,.05,.0,0),(10,-.03,.16,.21,.297,-.09,.05,0),(11,-.42,-.24,.16,.20,.14,-.04,0),(4,-.13,-.17,.20,.28,.03,-.03,-1),(6,.12,-.22,.15,.20,-.15,.02,0),(1,.42,-.23,.17,.22,.10,.05,0)],8)
nx_,ny_=60,40;vs=[(-1.5+3*i/nx_,-1+2*j/ny_,.012+.006*max(0,nz(i*.05,j*.05,2))) for j in range(ny_+1) for i in range(nx_+1)];o=mesh('rug',vs,[(j*(nx_+1)+i,j*(nx_+1)+i+1,(j+1)*(nx_+1)+i+1,(j+1)*(nx_+1)+i) for j in range(ny_) for i in range(nx_)],[WHITE]);c=[]
for x,y,z in vs:
    e=min(1.5-abs(x),1-abs(y));k=(.13,.018,.016)
    if e<.03:k=(.20,.16,.10)
    elif .10<e<.27:k=(.022,.032,.060) if (int((x+9)/.1)+int((y+9)/.1))%3 else (.20,.14,.07)
    elif .27<=e<.33:k=(.20,.14,.07)
    else:
        d=abs(x)/.85+abs(y)/.45
        if d<.45:k=(.022,.032,.060)
        elif d<.62:k=(.20,.14,.07)
        elif 1.0<d<1.08:k=(.16,.10,.05)
    w=.75+.35*nz(x*2,y*2,4);c.append(tuple(q*w for q in k))
PAINT['rug']=c
model('rug',[o])
# ---- ceiling batten with two tubes (origin on the ceiling) and the box of an exit sign
TUBE=flat('tube',(.8,.85,.8),.4,0,((.75,1,.88),1))
b=boxes('sl',[(-.66,-.075,-.06,.66,.075,0,0),(-.66,-.075,-.13,-.62,.075,-.06,0),(.62,-.075,-.13,.66,.075,-.06,0)],[LINEN],.006);model('strip_light',[b]+[tube('t',[(-.62,y,-.10),(.62,y,-.10)],.017,TUBE,10) for y in(-.04,.04)])
model('exit_box',[boxes('eb',[(-.36,0,-.13,.36,.09,.13,0),(-.03,.02,.13,.03,.06,.3,0)],[DARK],.008)])
# ---- contact shading, one model at a time
sc=C.scene;sc.render.engine='CYCLES';use_gpu(sc);sc.cycles.samples=48;sc.world=D.worlds.new('w');sc.world.light_settings.distance=.45
gr=mesh('ground',[(-6,-6,0),(6,-6,0),(6,6,0),(-6,6,0)],[(0,1,2,3)],[DARK])
allp=[o for p in MODELS.values() for o in p]
for o in allp:o.hide_render=True
WALLM={'wall_clock','sconce','hanging_light','telephone','bulkhead','notice_board','notice_board_b','rug','binder_notebook','clipboard'}
for n,ps in MODELS.items():
    gr.hide_render=n in WALLM
    for o in ps:
        o.hide_render=False
        for a in list(o.data.color_attributes):o.data.color_attributes.remove(a)
        a=o.data.color_attributes.new('AO','BYTE_COLOR' if 0 else 'FLOAT_COLOR','POINT');o.data.color_attributes.active_color=a;o.data.color_attributes.render_color_index=0
    for q in C.selected_objects:q.select_set(False)
    for o in ps:o.select_set(True)
    C.view_layer.objects.active=ps[0]
    try:bpy.ops.object.bake(type='AO',target='VERTEX_COLORS')
    except Exception as e:print('AO failed',n,e)
    for o in ps:o.hide_render=True
    if n in('curtain_a','curtain_b','bulkhead'):
        for o in ps:o.data.color_attributes['AO'].data.foreach_set('color',np.ones(len(o.data.vertices)*4,'f4')*.9)
for n,c in PAINT.items():
    a=MODELS[n][0].data.color_attributes['AO'].data;v=np.empty(len(a)*4,'f4');a.foreach_get('color',v);v=v.reshape(-1,4);v[:,:3]=(.45+.55*v[:,:3])*np.array(c)/.8;a.foreach_set('color',np.clip(v,0,1).ravel())
D.objects.remove(gr,do_unlink=True)
for n,ps in MODELS.items():
    e=link(D.objects.new('M_'+n,None))
    for o in ps:o.hide_render=False;o.parent=e;o.data.name=o.name
    print('MODEL',n,[(o.name,tris(o),[round(v,2) for v in o.dimensions]) for o in ps])
for i in D.images:
    k=256 if any(q in i.name for q in('_arm','_nor','_n.')) else 1024 if i.name=='notice_atlas' else 512
    if i.users and i.size[0]>k:i.scale(k,k)
# the imported materials multiply by a colour that is gone: join texture and shader directly
for m in D.materials:
    if not m.node_tree:continue
    nt=m.node_tree
    for x in [x for x in nt.nodes if x.type=='MIX']:
        src=[l.from_socket for l in nt.links if l.to_node==x and l.from_node.type!='ATTRIBUTE' and l.from_node.type!='VERTEX_COLOR'];dst=[l.to_socket for l in nt.links if l.from_node==x]
        for d in dst:
            if src:nt.links.new(src[0],d)
        nt.nodes.remove(x)
    for x in [x for x in nt.nodes if x.type in('ATTRIBUTE','VERTEX_COLOR')]:nt.nodes.remove(x)
D.orphans_purge(do_recursive=True);bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=WORK+'models.blend',compress=True);print('MODELS DONE',len(MODELS),sum(tris(o) for p in MODELS.values() for o in p),'tris',round(time.time()-T0),'s')

OUT=os.path.join(os.environ.get('NR_OUT') or ROOT+'assets/hd','');os.makedirs(OUT,exist_ok=True)
bpy.ops.export_scene.gltf(filepath=OUT+'props.glb',export_format='GLB',export_image_format='WEBP',export_image_quality=80,export_vertex_color='ACTIVE',export_active_vertex_color_when_no_material=True,export_yup=True,export_animations=False,export_lights=False,export_cameras=False,use_visible=False)
print('props.glb',os.path.getsize(OUT+'props.glb')//1024,'KB')
# ---- smaller file: normals as bytes, vertex colours as bytes (KHR_mesh_quantization, which three.js reads by itself)
import struct
b=open(OUT+'props.glb','rb').read();n=struct.unpack('<I',b[12:16])[0];j=json.loads(b[20:20+n]);bn=b[28+n:];nb=bytearray();bv=j['bufferViews'];ac=j['accessors'];kind={}
for m in j['meshes']:
    for p in m['primitives']:
        for k,v in p['attributes'].items():kind[v]=k
used={a['bufferView']:i for i,a in enumerate(ac)}
for i,v in enumerate(bv):
    d=bn[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']];k=kind.get(used.get(i,-1))
    if k=='NORMAL':
        q=np.frombuffer(d,'<f4').reshape(-1,3);d=np.concatenate([np.round(q*127).astype('i1'),np.zeros((len(q),1),'i1')],1).tobytes();v['byteStride']=4;ac[used[i]].update(componentType=5120,normalized=True)
    elif k=='COLOR_0' and ac[used[i]]['componentType']==5123:
        d=np.round(np.frombuffer(d,'<u2')/257.).astype('u1').tobytes();ac[used[i]].update(componentType=5121,normalized=True);v.pop('byteStride',0)
    for a in('min','max'):
        if k in('NORMAL','COLOR_0'):ac[used[i]].pop(a,0)
    while len(nb)%4:nb.append(0)
    v['byteOffset']=len(nb);v['byteLength']=len(d);nb+=d
while len(nb)%4:nb.append(0)
j['buffers']=[{'byteLength':len(nb)}]
for k in('extensionsUsed','extensionsRequired'):j[k]=sorted({*j.get(k,[]),'KHR_mesh_quantization'})
s=json.dumps(j,separators=(',',':')).encode();s+=b' '*(-len(s)%4)
open(OUT+'props.glb','wb').write(struct.pack('<4sIIII',b'glTF',2,28+len(s)+len(nb),len(s),0x4E4F534A)+s+struct.pack('<II',len(nb),0x4E4942)+nb);print('props.glb packed',os.path.getsize(OUT+'props.glb')//1024,'KB')
