import bpy,bmesh,math,random,json,os,sys,time
import numpy as np
from mathutils import Vector,Matrix,Euler
B='/tmp/claude-0/s/371843600030/scratchpad/bl/';PH=B+'../ph2/src/';SRC=B+'src/mod/'
PREV='prev' in sys.argv;T0=time.time();random.seed(7)
bpy.ops.wm.read_factory_settings(use_empty=True);D=bpy.data;C=bpy.context;col=C.scene.collection
H=3.4
def link(o):col.objects.link(o);return o
# ------------------------------------------------------------ materials
def texmat(n,tex,rough=None,tint=None):
    m=D.materials.new(n);m.use_nodes=True;nt=m.node_tree;p=nt.nodes['Principled BSDF']
    t=nt.nodes.new('ShaderNodeTexImage');t.image=D.images.load(B+f'src/tex/{tex}_d.jpg',check_existing=True)
    if tint:
        x=nt.nodes.new('ShaderNodeMix');x.data_type='RGBA';x.blend_type='MULTIPLY';x.inputs[0].default_value=1;x.inputs[7].default_value=(*tint,1);nt.links.new(t.outputs[0],x.inputs[6]);nt.links.new(x.outputs[2],p.inputs['Base Color'])
    else:nt.links.new(t.outputs[0],p.inputs['Base Color'])
    p.inputs['Roughness'].default_value=.9;p.inputs['Specular IOR Level'].default_value=0;return m
def flat(n,c,r=.8,metal=0,emit=None):
    m=D.materials.new(n);m.use_nodes=True;p=m.node_tree.nodes['Principled BSDF'];p.inputs['Base Color'].default_value=(*c,1);p.inputs['Roughness'].default_value=r;p.inputs['Metallic'].default_value=metal
    if emit:p.inputs['Emission Color'].default_value=(*emit[0],1);p.inputs['Emission Strength'].default_value=emit[1]
    return m
MF=texmat('floor','checkered_pavement_tiles');MT=texmat('tile','long_white_tiles',tint=(.86,.9,.84));MW=texmat('paint','mint_wall');MC=texmat('ceil','ceiling_interior');MP=texmat('raw','worn_plaster_wall');MG=texmat('trim','green_metal_rust')
SM=[MF,MT,MW,MC,MP,MG];TS={0:2.2,1:1.5,2:3.0,3:3.0,4:3.2,5:1.2}
# ------------------------------------------------------------ shell: rooms as inward faces, walls cut by openings
bm=bmesh.new();uv=bm.loops.layers.uv.new('UVMap')
def quad(vs,mi):
    f=bm.faces.new([bm.verts.new(v) for v in vs]);f.material_index=mi;f.normal_update();n=f.normal;s=TS[mi]
    for l in f.loops:
        x,y,z=l.vert.co
        l[uv].uv=((x/s,y/s) if abs(n.z)>.7 else ((y/s,z/s) if abs(n.x)>.7 else (x/s,z/s)))
def wall(ax,p,a,b,nrm,ops,lo=1,hi=2,wz=1.5):
    """wall in plane ax=p from a..b, facing nrm; ops: (s,e,z0,z1) openings"""
    zs=sorted({0,wz,H,*[z for o in ops for z in o[2:]]});xs=sorted({a,b,*[x for o in ops for x in o[:2]]})
    for i in range(len(xs)-1):
        for j in range(len(zs)-1):
            x0,x1,z0,z1=xs[i],xs[i+1],zs[j],zs[j+1];mx=(x0+x1)/2;mz=(z0+z1)/2
            if any(o[0]<mx<o[1] and o[2]<mz<o[3] for o in ops):continue
            q=[(x0,z0),(x1,z0),(x1,z1),(x0,z1)]
            v=[(p,u,w) if ax=='x' else (u,p,w) for u,w in q]
            want=Vector((nrm,0,0)) if ax=='x' else Vector((0,nrm,0));n=(Vector(v[1])-Vector(v[0])).cross(Vector(v[2])-Vector(v[1]))
            if n.dot(want)<0:v.reverse()
            quad(v,lo if mz<wz else hi)
def reveal(ax,p0,p1,o,mi=5):
    s,e,z0,z1=o;P=lambda u,d,z:(d,u,z) if ax=='x' else (u,d,z)
    m=Vector(P((s+e)/2,(p0+p1)/2,(z0+z1)/2))
    for vs in([P(s,p0,z0),P(s,p1,z0),P(s,p1,z1),P(s,p0,z1)],[P(e,p0,z0),P(e,p1,z0),P(e,p1,z1),P(e,p0,z1)],[P(s,p0,z1),P(e,p0,z1),P(e,p1,z1),P(s,p1,z1)],[P(s,p0,z0),P(e,p0,z0),P(e,p1,z0),P(s,p1,z0)]):
        n=(Vector(vs[1])-Vector(vs[0])).cross(Vector(vs[2])-Vector(vs[1]));c=sum((Vector(v) for v in vs),Vector())/4
        quad(vs if n.dot(m-c)>0 else vs[::-1],mi if z0>.01 or vs[0][2]>.01 or vs[2][2]>.01 else 0)
def fc(x0,y0,x1,y1,cm=3):
    quad([(x0,y0,0),(x1,y0,0),(x1,y1,0),(x0,y1,0)],0);quad([(x0,y1,H),(x1,y1,H),(x1,y0,H),(x0,y0,H)],cm)
W=.2;WARD=(0,0,13,8);COR=(-1,-3,19,-W);OFF=(13+W,0,19,5);STO=(2,-7,7.6,-3-W)
win=[(x-.6,x+.6,1.15,2.95) for x in(3.4,6.6,9.8)];dW=(5.7,7.5,0,2.35);dO=(15.6,16.6,0,2.2);dS=(4.4,5.4,0,2.2);dX=(-2.3,-.9,0,2.35)
fc(*WARD);fc(*COR);fc(*OFF);fc(*STO)
wall('y',8,0,13,-1,win);wall('y',0,0,13,1,[dW]);wall('x',0,0,8,1,[]);wall('x',13,0,8,-1,[])
wall('y',-W,-1,19,-1,[dW,dO]);wall('y',-3,-1,19,1,[dS]);wall('x',-1,-3,-W,1,[(-2.2,-1.0,1.15,2.95)]);wall('x',19,-3,-W,-1,[dX])
wall('y',0,13+W,19,1,[dO],2,2);wall('y',5,13+W,19,-1,[],2,2);wall('x',13+W,0,5,1,[],2,2);wall('x',19,0,5,-1,[],2,2)
wall('y',-3-W,2,7.6,-1,[dS],4,4);wall('y',-7,2,7.6,1,[],4,4);wall('x',2,-7,-3-W,1,[],4,4);wall('x',7.6,-7,-3-W,-1,[],4,4)
for o in win:reveal('y',8,8.35,o)
reveal('y',-W,0,dW);reveal('y',-W,0,dO);reveal('y',-3-W,-3,dS);reveal('x',19,19.3,dX);reveal('x',-1.35,-1,(-2.2,-1.0,1.15,2.95))
# box trims go into the shell too, so they get real lightmap shadows
def bx(x0,y0,z0,x1,y1,z1,mi=5):
    v=[(x,y,z) for x in(x0,x1) for y in(y0,y1) for z in(z0,z1)]
    for f in((0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)):quad([v[i] for i in f],mi)
def rail(ax,p,a,b,nrm,ops,z0,z1,d):
    xs=[a]+[x for o in sorted(ops) if o[2]<z1 and o[3]>z0 for x in o[:2]]+[b]
    for s,e in zip(xs[::2],xs[1::2]):
        q=sorted((p,p+nrm*d))
        if ax=='y':bx(s,q[0],z0,e,q[1],z1)
        else:bx(q[0],s,z0,q[1],e,z1)
for a in [('y',8,0,13,-1,win),('y',0,0,13,1,[dW]),('x',0,0,8,1,[]),('x',13,0,8,-1,[]),('y',-W,-1,19,-1,[dW,dO]),('y',-3,-1,19,1,[dS]),('x',-1,-3,-W,1,[(-2.2,-1.0,1.15,2.95)]),('x',19,-3,-W,-1,[dX]),('y',0,13+W,19,1,[dO]),('y',5,13+W,19,-1,[]),('x',13+W,0,5,1,[]),('x',19,0,5,-1,[])]:
    rail(*a,0,.14,.025);rail(*a,1.48,1.55,.03)
def frame(ax,p,nrm,o,w=.1,d=.04):
    s,e,z0,z1=o;q=sorted((p,p+nrm*d));Z=max(z0-w,0)
    for r in((s-w,s,Z,z1+w),(e,e+w,Z,z1+w),(s,e,z1,z1+w)):
        bx(r[0],q[0],r[2],r[1],q[1],r[3]) if ax=='y' else bx(q[0],r[0],r[2],q[1],r[1],r[3])
for o in win:frame('y',8,-1,o)
frame('y',0,1,dW);frame('y',-W,-1,dW);frame('y',-W,-1,dO);frame('y',0,1,dO);frame('y',-3,1,dS);frame('x',19,-1,dX)
for x0,x1,z0,z1 in win:
    for k in(1,2):bx(x0+(x1-x0)*k/3-.018,8.16,z0,x0+(x1-x0)*k/3+.018,8.20,z1)
    for k in(1,2,3):bx(x0,8.165,z0+(z1-z0)*k/4-.015,x1,8.195,z0+(z1-z0)*k/4+.015)
    bx(x0-.12,7.86,z0-.06,x1+.12,8.02,z0)
for x in(3.25,6.5,9.75):bx(x-.13,0,H-.3,x+.13,8,H,2)           # ceiling beams
for x in(2.5,6.5,10.5,14.5):bx(x-.1,-3,H-.22,x+.1,-W,H,2)
me=D.meshes.new('shell');bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-4);bm.to_mesh(me);bm.free();SH=link(D.objects.new('SHELL',me))
for m in SM:me.materials.append(m)
# ------------------------------------------------------------ props
lib={};PROPS=[];MOVE=set()
ALIAS={'old_bed_frame':2600,'metal_office_desk':5000,'mounted_fluorescent_lights':1200,'wheelchair_01':5200,'tool_cart':3600,'metal_trash_can':1500,'vintage_suitcase':3000,'steel_frame_shelves_01':2200,'wooden_bookshelf_worn':2600,'SchoolChair_01':2600,'vintage_crutches_01':1800,'korean_fire_extinguisher_01':1700,'wall_clock':1100,'trashbag':1800,'medical_box':1600,'plastic_monobloc_chair_01':1800,'cardboard_box_01':1200,'bleach_bottle':900,'clipboard':1000,'desk_lamp_arm_01':2600,'vintage_telephone_wall_clock':2600,'industrial_caged_sconce':1800,'caged_hanging_light':1800,'modular_pipes':3000,'side_table_01':1500,'binder_notebook':900,'WetFloorSign_01':700,'vintage_oil_lamp':1500}
def load(n):
    if n in lib:return lib[n]
    p=(SRC if os.path.exists(SRC+n) else PH)+n+f'/{n}.gltf';old=set(D.objects);bpy.ops.import_scene.gltf(filepath=p);new=[o for o in D.objects if o not in old]
    ms=[o for o in new if o.type=='MESH'];tot=sum(len(o.data.loop_triangles) or sum(len(f.vertices)-2 for f in o.data.polygons) for o in ms);cap=ALIAS.get(n)
    out=[]
    for o in ms:
        C.view_layer.objects.active=o
        if cap and tot>cap:
            m=o.modifiers.new('d','DECIMATE');m.ratio=cap/tot
            with C.temp_override(object=o,active_object=o):bpy.ops.object.modifier_apply(modifier='d')
        out.append((o.name.split('.')[0],o.data,o.matrix_world.copy()))
    for o in new:D.objects.remove(o,do_unlink=True)
    for i in D.images:
        if i.size[0]>512 and 'src/tex' not in i.filepath:
            k=256 if('_arm' in i.name or '_nor' in i.name) else 512;i.scale(k,k)
    lib[n]=out;return out
def prop(n,x,y,z=0,ry=0,s=1,name=None,move=(),skip=(),join=True,tilt=(0,0)):
    """ry degrees about z; model front is -Y in Blender (+Z in glTF)"""
    parts=load(n);M=Matrix.Translation((x,y,z))@Euler((math.radians(tilt[0]),math.radians(tilt[1]),math.radians(ry))).to_matrix().to_4x4()@Matrix.Scale(s,4);res=[]
    st=[]
    for nm,me,mw in parts:
        if any(k in nm for k in skip):continue
        o=link(D.objects.new((name or n)+('_'+nm if len(parts)>1 else ''),me.copy()));o.matrix_world=M@mw
        if any(k in nm for k in move):o.name=f'{name}_{[k for k in move if k in nm][0]}';MOVE.add(o.name);PROPS.append(o)
        else:st.append(o)
        res.append(o)
    if len(st)>1:
        with C.temp_override(active_object=st[0],object=st[0],selected_objects=st,selected_editable_objects=st):bpy.ops.object.join()
    if st:st[0].name=name or n;PROPS.append(st[0])
    return st[0] if st else res[0]
def mesh(n,v,f,mats,mi=None,smooth=True,uvs=None):
    me=D.meshes.new(n);me.from_pydata(v,[],f);o=link(D.objects.new(n,me))
    for m in mats:me.materials.append(m)
    for i,p in enumerate(me.polygons):
        p.use_smooth=smooth
        if mi:p.material_index=mi[i]
    me.validate();me.update()
    return o
LINEN=flat('linen',(.47,.45,.38),.95);BLANK=flat('blanket',(.16,.21,.22),1);STEEL=flat('steel',(.35,.37,.37),.35,.9);DARK=flat('dark',(.02,.022,.022),.7);CURT=flat('curtain',(.40,.45,.38),1);DOORM=flat('doorpaint',(.12,.19,.155),.5);GLOW=flat('tube',(.8,.8,.75),.5,0,((.85,1,.92),6));BULB=flat('bulb',(.8,.7,.5),.5,0,((1,.72,.4),8));EXITM=flat('exitsign',(.05,.3,.12),.5,0,((.1,1,.35),3));PAPER=flat('paper',(.62,.58,.47),.95)
def nz(x,y,s=0):return .5*math.sin(x*7.1+s)*math.cos(y*5.3+s*2)+.3*math.sin(x*13+y*9+s*3)+.2*math.cos(y*21-x*17+s)
def sheet(name,cx,cy,ang,body=False,seed=0,rumple=1,turned=False):
    """mattress, pillow and a draped blanket (or a covered body), head toward local +Y"""
    R=Matrix.Translation((cx,cy,0))@Matrix.Rotation(math.radians(ang),4,'Z')
    def add(nm,v,f,m):
        o=mesh(nm,[R@Vector(p) for p in v],f,[m]);PROPS.append(o);return o
    def cush(nm,w,l,h,x0,y0,z0,m,n=10,puff=.03,sd=0):
        vs=[];fs=[]
        for j in range(n+1):
            for i in range(n+1):
                u=i/n*2-1;v=j/n*2-1;e=(1-abs(u)**6)*(1-abs(v)**6)
                vs.append((x0+u*w/2,y0+v*l/2,z0+h*(.55+.45*e**.5)+puff*e*(1+.5*nz(u*1.5,v*1.5,sd))))
        k=len(vs)
        for j in range(n+1):
            for i in range(n+1):
                u=i/n*2-1;v=j/n*2-1;vs.append((x0+u*w/2,y0+v*l/2,z0))
        q=lambda i,j,o=0:o+j*(n+1)+i
        for j in range(n):
            for i in range(n):fs.append((q(i,j),q(i+1,j),q(i+1,j+1),q(i,j+1)))
        for i in range(n):
            fs+= [(q(i,0,k),q(i+1,0,k),q(i+1,0),q(i,0)),(q(i+1,n,k),q(i,n,k),q(i,n),q(i+1,n)),(q(0,i+1,k),q(0,i,k),q(0,i),q(0,i+1)),(q(n,i,k),q(n,i+1,k),q(n,i+1),q(n,i))]
        add(nm,vs,fs,m)
    cush(name+'_mat',.86,1.86,.17,0,0,.47,LINEN,8,.01,seed);cush(name+'_pil',.6,.36,.09,.02,.72,.63,LINEN,10,.05,seed+4)
    nx,ny=22,34;vs=[];y0,y1=(-.99,.93) if body else (-.99,.38)
    for j in range(ny+1):
        for i in range(nx+1):
            u=i/nx*2-1;v=j/ny;y=y0+(y1-y0)*v;x=u*.66;top=.665
            if body:
                b=0
                r=max(0,1-((x)/.13)**2-((y-.70)/.17)**2);b=max(b,.19*r**.5)
                w=.23-.07*max(0,min(1,(.35-y)/1.0));tz=.20-.05*max(0,min(1,(.3-y)/1.2));r=max(0,1-(x/w)**2)
                if y<.52:b=max(b,tz*r**.5)
                for sx in(-.08,.08):
                    r=max(0,1-((x-sx)/.07)**2-((y+.86)/.10)**2);b=max(b,.23*r**.5)
                top+=b+.012*nz(x*3,y*3,seed)
            else:top+=.018+rumple*(.028*max(0,nz(x*2.2,y*2.0,seed))+.012*nz(x*5,y*4,seed+1))+(.05*math.exp(-((v-1)/.06)**2))
            d=max(0,abs(x)-.44)
            if d>0:z=top-(d*1.9)-.01*math.sin(y*19+seed)*d*20*.4;x=math.copysign(.44+.035+.02*math.sin(y*17+seed)*min(1,d*8),x)
            else:z=top
            dy=max(0,-.93-y)
            vs.append((x,y,z-dy*2.5*0))
    fs=[(j*(nx+1)+i,j*(nx+1)+i+1,(j+1)*(nx+1)+i+1,(j+1)*(nx+1)+i) for j in range(ny) for i in range(nx)]
    add(name+'_bl',vs,fs,LINEN if body else BLANK)
BEDS=[dict(id=1,x=1.8,y=6.93,a=0),dict(id=2,x=5.0,y=6.93,a=0),dict(id=3,x=8.2,y=6.93,a=0),dict(id=4,x=11.4,y=6.93,a=0),dict(id=5,x=11.4,y=1.07,a=180),dict(id=6,x=1.8,y=1.07,a=180)]
for b in BEDS:
    d=1 if b['a']==0 else -1
    prop('old_bed_frame',b['x'],b['y'],0,b['a'],1.0,f"Bed{b['id']}")
    sheet(f"Bed{b['id']}",b['x'],b['y'],b['a'],body=b['id']==4,seed=b['id'])
    nx=b['x']-.86*d
    prop('painted_wooden_nightstand',nx,b['y']+.74*d,0,b['a'],1,f"NS{b['id']}",move=('drawer',))
    b['ns']=[nx,b['y']+.74*d];prop('vintage_oil_lamp',nx+.08*d,b['y']+.80*d,.615,40*b['id'],.5,f"Lamp{b['id']}")
def curtain(n,x,y0,y1,z0=.35,z1=2.25,amp=.055,fold=9):
    N=int((y1-y0)*34);vs=[];fs=[]
    for j in range(7):
        for i in range(N+1):
            y=y0+(y1-y0)*i/N;w=math.sin(i/N*fold*2*math.pi*(y1-y0))*amp*(1.15-.3*j/6)+.02*math.sin(i*.37+j);vs.append((x+w,y,z0+(z1-z0)*j/6))
    for j in range(6):
        for i in range(N):a=j*(N+1)+i;fs.append((a,a+1,a+N+2,a+N+1))
    o=mesh(n,vs,fs,[CURT]);PROPS.append(o)
def tube(n,pts,r,m,seg=8):
    vs=[];fs=[]
    for k,p in enumerate(pts):
        a=Vector(pts[max(0,k-1)]);b=Vector(pts[min(len(pts)-1,k+1)]);t=(b-a).normalized();u=t.orthogonal().normalized() if abs(t.z)>.9 else t.cross(Vector((0,0,1))).normalized();v=t.cross(u)
        for i in range(seg):q=2*math.pi*i/seg;vs.append(Vector(p)+u*math.cos(q)*r+v*math.sin(q)*r)
    for k in range(len(pts)-1):
        for i in range(seg):a=k*seg+i;b=k*seg+(i+1)%seg;fs.append((a,b,b+seg,a+seg))
    o=mesh(n,vs,fs,[m]);PROPS.append(o);return o
def rails(x,y0,y1):tube('rail',[(x,y0,2.27),(x,y1,2.27)],.014,STEEL)
rails(3.4,5.5,8);curtain('Curtain1',3.4,6.9,7.85);rails(9.8,5.5,8);curtain('Curtain2',9.8,5.6,7.8);rails(9.6,0,2.4);curtain('Curtain3',9.6,.15,1.2);rails(6.6,5.5,8);curtain('Curtain4',6.6,7.3,7.85)
def iv(n,x,y):
    tube(n,[(x,y,.06),(x,y,1.95)],.013,STEEL);tube(n,[(x-.17,y,1.93),(x+.17,y,1.93)],.008,STEEL)
    for i in range(5):a=i*1.2566;tube(n,[(x,y,.09),(x+.26*math.cos(a),y+.26*math.sin(a),.03)],.011,STEEL)
    tube(n,[(x+.13,y,1.58),(x+.13,y,1.62),(x+.13,y,1.84),(x+.13,y,1.88)],.05,LINEN,10)
iv('IV1',3.0,7.35);iv('IV2',12.25,7.2);iv('IV3',10.05,.7)
def radiator(n,x,y,w=1.1,face=-1):
    for i in range(int(w/.075)):
        X=x-w/2+i*.075+.03;tube(n,[(X,y,.16),(X,y,.24),(X,y,.70),(X,y,.78)],.028,DOORM,6)
    tube(n,[(x-w/2,y,.2),(x+w/2,y,.2)],.022,DOORM,6);tube(n,[(x-w/2,y,.74),(x+w/2,y,.74)],.022,DOORM,6)
for i,x in enumerate((3.4,6.6,9.8)):radiator(f'Rad{i}',x,7.86)
prop('wheelchair_01',4.1,2.0,0,140,1);prop('tool_cart',12.45,4.1,0,-90,1,'Cart');prop('metal_trash_can',.85,4.2,0,0,.8);prop('vintage_crutches_01',.22,3.2,0,90,1,tilt=(0,0));prop('SchoolChair_01',7.1,7.3,0,170,1);prop('SchoolChair_01',3.75,.6,0,30,1)
prop('wall_clock',6.6,.06,2.75,180,1.25,'Clock');prop('industrial_caged_sconce',4.9,.02,2.35,180,1);prop('medical_box',12.4,2.9,0,-70,1.0)
# corridor
for i,x in enumerate((1.5,8.5,14.2)):prop('mounted_fluorescent_lights',x,-1.6,H-.02,90,1.0,f'Tube{i}')
prop('wheelchair_01',9.9,-.75,0,20,1);prop('plastic_monobloc_chair_01',11.4,-2.6,0,180,1);prop('plastic_monobloc_chair_01',12.15,-2.62,0,172,1);prop('korean_fire_extinguisher_01',8.4,-.36,0,0,1);prop('WetFloorSign_01',2.7,-1.9,0,35,1);prop('trashbag',.0,-2.5,0,20,1);prop('trashbag',-.5,-2.2,0,120,.8);prop('cardboard_box_01',-.55,-.7,0,10,1);prop('metal_trash_can',13.1,-.5,0,0,.8);prop('tool_cart',17.9,-.62,0,0,1)
for k,(y,z,r) in enumerate(((-.38,3.02,.05),(-.52,3.08,.032),(-2.86,3.0,.06))):
    tube(f'Pipe{k}',[(-1,y,z),(6,y,z),(12,y,z),(19,y,z)],r,DOORM if k<2 else STEEL,8)
# office
prop('metal_office_desk',16.9,3.2,0,180,1,'Desk',move=('drawer_01','drawer_03'));prop('SchoolChair_01',16.8,4.15,0,160,1);prop('wooden_bookshelf_worn',14.6,4.72,0,0,1,'Shelf');prop('painted_wooden_cabinet_02',18.6,1.3,0,-90,.95,'CabO',move=('drawer','door'));prop('desk_lamp_arm_01',17.5,3.35,.765,215,1,'DeskLamp');prop('binder_notebook',16.6,3.1,.765,170,1);prop('vintage_telephone_wall_clock',13.25,3.4,1.5,90,1);prop('vintage_suitcase',14.0,1.0,0,75,1,'Suitcase');prop('metal_trash_can',18.6,3.9,0,0,.8)
# store
prop('steel_frame_shelves_01',2.5,-5.4,0,90,.093,'Rack1');prop('steel_frame_shelves_01',4.6,-6.65,0,0,.093,'Rack2');prop('painted_wooden_cabinet_02',7.2,-5.6,0,-90,.95,'CabS',move=('drawer','door'));prop('cardboard_box_01',6.9,-3.9,0,20,1,'BoxS');prop('cardboard_box_01',6.95,-3.9,.37,-15,.9);prop('medical_box',2.75,-3.8,0,120,1,'MedS');prop('bleach_bottle',3.5,-3.6,0,40,1);prop('bleach_bottle',3.7,-3.5,0,140,1);prop('trashbag',6.3,-6.5,0,70,1);prop('caged_hanging_light',4.9,-5.1,H,0,1,'StoreLight')
def door(n,ax,hx,hy,w,h,ang,sgn=1,glass=True):
    """leaf hinged at (hx,hy), extends +X local * sgn; origin at hinge"""
    v=[];f=[];mi=[]
    def b(x0,z0,x1,z1,t0,t1,m):
        k=len(v);v.extend([(x*sgn,y,z) for x in(x0,x1) for y in(t0,t1) for z in(z0,z1)])
        for q in((0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)):f.append(tuple(k+i for i in(q if sgn>0 else q[::-1])));mi.append(m)
    g0,g1=(w*.22,w*.78) if glass else (0,0)
    if glass:
        b(0,.02,w,1.3,-.022,.022,0);b(0,1.3,g0,1.95,-.022,.022,0);b(g1,1.3,w,1.95,-.022,.022,0);b(0,1.95,w,h-.02,-.022,.022,0);b(g0,1.3,g1,1.95,-.004,.004,1)
        b(g0-.03,1.27,g1+.03,1.3,-.03,.03,2);b(g0-.03,1.95,g1+.03,1.98,-.03,.03,2)
    else:b(0,.02,w,h-.02,-.03,.03,0);b(.1,.95,w-.1,1.05,-.075,-.05,2)
    b(.05,.06,w-.05,.34,-.027,.027,2);b(w-.12,.92,w-.05,1.12,-.032,.032,2);b(w-.13,1.0,w-.03,1.03,-.07,.07,2)
    o=mesh(n,v,f,[DOORM,DARK,STEEL],mi,False);o.location=(hx,hy,0);o.rotation_euler=(0,0,math.radians(ang));PROPS.append(o);MOVE.add(n);return o
door('DoorW1','y',5.72,-.02,.88,2.33,78,1);door('DoorW2','y',7.48,-.02,.88,2.33,-80,-1)
door('DoorOffice','y',15.62,-.1,.96,2.18,0,1);door('DoorStore','y',4.42,-3.1,.96,2.18,0,1);door('DoorExit','x',19.1,-2.28,1.36,2.33,90,1,False)
# signs and charts
def card(n,x,y,z,w,h,rz,m,t=.012):
    v=[(X,Y,Z) for X in(-w/2,w/2) for Y in(-t,0) for Z in(-h/2,h/2)];o=mesh(n,v,[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)],[m],None,False);o.location=(x,y,z);o.rotation_euler=(0,0,math.radians(rz));PROPS.append(o);MOVE.add(n);return o
card('ExitSign',18.9,-1.6,2.68,.5,.2,-90,EXITM,.06)
for b in BEDS:
    d=1 if b['a']==0 else -1;card(f"Chart{b['id']}",b['x'],b['y']-1.085*d,.86,.26,.34,b['a'],PAPER);b['foot']=[b['x'],b['y']-1.6*d]
C.view_layer.update()
print('built',len(PROPS),'props',sum(len(o.data.polygons) for o in PROPS),'faces',round(time.time()-T0,1),'s')
# ------------------------------------------------------------ lights: A stays on, B flickers
LA=[];LB=[]
def light(kind,loc,e,c,grp,size=.2,tgt=None,**k):
    l=D.lights.new('L',kind);l.energy=e;l.color=c
    if kind=='SUN':l.angle=math.radians(1.2)
    elif kind=='AREA':l.shape='RECTANGLE';l.size=k.get('sx',1);l.size_y=k.get('sy',.15)
    else:l.shadow_soft_size=size
    if kind=='SPOT':l.spot_size=math.radians(k.get('ang',120));l.spot_blend=.7
    o=link(D.objects.new('L',l));o.location=loc
    if tgt is not None:o.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    grp.append(o);return o
MOON=(.42,.60,1.0);COLD=(.72,1.0,.86);WARM=(1.0,.58,.26)
light('SUN',(0,0,0),7.5,MOON,LA,tgt=(-.36,-1,-.82))
for x in(3.4,6.6,9.8):light('AREA',(x,8.3,2.05),16,MOON,LA,tgt=(x,0,1.0),sx=1.1,sy=1.7)
light('AREA',(-1.3,-1.6,2.05),9,MOON,LA,tgt=(6,-1.6,.8),sx=1.1,sy=1.7)
light('POINT',(4.9,.24,2.30),7,WARM,LA,.05)
light('AREA',(1.5,-1.6,H-.16),11,COLD,LA,tgt=(1.5,-1.6,0),sx=1.2,sy=.12)
light('POINT',(17.1,3.0,1.5),9,WARM,LA,.12)
light('SPOT',(17.25,3.15,1.22),30,WARM,LA,.03,tgt=(17.0,2.95,.7),ang=130)
light('POINT',(18.78,-1.6,2.62),2.2,(.12,1,.38),LA,.06)
light('AREA',(8.5,-1.6,H-.16),22,COLD,LB,tgt=(8.5,-1.6,0),sx=1.2,sy=.12)
light('POINT',(4.9,-5.1,2.55),12,WARM,LB,.04)
w=D.worlds.new('w');C.scene.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.10,.16,.30,1);w.node_tree.nodes['Background'].inputs[1].default_value=.22
sc=C.scene;sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.max_bounces=5;sc.view_settings.view_transform='AgX';sc.cycles.use_denoising=True
