import bpy,math,sys,numpy as np
from mathutils import Vector,Euler,Matrix,Quaternion
B='/tmp/claude-0/s/371843600030/scratchpad/'
bpy.ops.wm.open_mainfile(filepath=B+'oga/oldlady-v2.blend',load_ui=False,use_scripts=False)
D=bpy.data
A=D.objects['Armature'];body=D.objects['OldLady'];hair=D.objects['Hair']
for o in list(D.objects):
    if o not in(A,body,hair):D.objects.remove(o,do_unlink=True)
def arr(n):
    i=D.images[n];p=np.empty(len(i.pixels),dtype=np.float32);i.pixels.foreach_get(p);return p.reshape(i.size[1],i.size[0],4)[::-1].copy()
from PIL import Image,ImageFilter
# ---------- texture: pale sleepless skin, navy dress under a yellowed apron
def make_tex():
    a=arr('oldlady-skin+AO.png')[...,:3];H,W,_=a.shape;r,g,b=a[...,0],a[...,1],a[...,2]
    mx=a.max(-1);mn=a.min(-1);sat=(mx-mn)/np.maximum(mx,1e-4);lum=(a*[.3,.59,.11]).sum(-1)
    yy,xx=np.mgrid[0:H,0:W];u=xx/W;v=yy/H
    rng=np.random.default_rng(3);noi=np.asarray(Image.fromarray((rng.random((40,40))*255).astype('u1')).resize((W,H),Image.BICUBIC))/255.;noi2=np.asarray(Image.fromarray((rng.random((160,160))*255).astype('u1')).resize((W,H),Image.BICUBIC))/255.
    dress=(u<.30)|((u<.42)&(v<.5));dress&=~((u>.26)&(v>.5))
    purple=dress&(b>g*1.12)&(r>g*1.03)&(sat>.16);dark=dress&(lum<.17)&~purple
    o=a.copy()
    k=np.clip(lum/ .32,0,1.4)[...,None];o=np.where(purple[...,None],np.array([.74,.72,.64])*(.42+.55*k),o)
    k=np.clip(lum/.10,0.2,1.8)[...,None];o=np.where(dark[...,None],np.array([.085,.12,.17])*(.55+.6*k),o)
    # apron ageing: tea stains low and at the edges
    st=np.clip((noi-.52)*2.2,0,1)*np.clip((v%.5)/.36,.2,1);ap=purple[...,None]
    o=np.where(ap,o*(1-.42*st[...,None]*np.array([.35,.6,1.])),o)
    skin=(~dress)&(sat>.22)&(r>g*1.08)&(g>b*.98)&(mx>.16);skin&=~((u>.88)&(v>.55)&(v<.70))
    sk=lum[...,None]*np.array([1.02,.99,.93])*1.02+a*.18;sk=sk*(.90+.14*noi2[...,None]);sk[...,0]*=1-.05*noi;o=np.where(skin[...,None],sk*.86,o)
    # tired, bruised sockets
    def blob(cx,cy,rx,ry,col,s):
        nonlocal o
        m=np.exp(-(((u-cx)/rx)**2+((v-cy)/ry)**2)*1.2)[...,None]*s;o=o*(1-m)+np.array(col)*m*lum[...,None]*1.6+0*o
    for cx in(.668,.744):blob(cx,.172,.026,.024,(.42,.26,.30),.62)
    blob(.706,.222,.018,.014,(.42,.24,.24),.45)
    eye=(u>.885)&(v>.57)&(v<.69);o=np.where(eye[...,None],np.clip(a*np.array([.95,.92,.86]),0,1),o)
    return np.clip(o,0,1)
o=make_tex();im=Image.fromarray((o*255).astype('u1'));im.save(B+'bl/nurse_d.png')
Image.fromarray((arr('oldlady-norm.png')[...,:3]*255).astype('u1')).resize((1024,1024),Image.LANCZOS).save(B+'bl/nurse_n.png')
def mat(name,alpha=False):
    m=D.materials.new(name);m.use_nodes=True;nt=m.node_tree;p=nt.nodes['Principled BSDF'];p.inputs['Roughness'].default_value=.82
    t=nt.nodes.new('ShaderNodeTexImage');t.image=D.images.load(B+'bl/nurse_d.png');nt.links.new(t.outputs[0],p.inputs['Base Color'])
    n=nt.nodes.new('ShaderNodeTexImage');n.image=D.images.load(B+'bl/nurse_n.png');n.image.colorspace_settings.name='Non-Color';nm=nt.nodes.new('ShaderNodeNormalMap');nt.links.new(n.outputs[0],nm.inputs['Color']);nt.links.new(nm.outputs[0],p.inputs['Normal'])
    return m
M=mat('nurse');
for ob in(body,hair):ob.data.materials.clear();ob.data.materials.append(M)
bpy.context.view_layer.objects.active=body
for ob in(body,):
    s=ob.modifiers.new('sub','SUBSURF');s.levels=1;s.render_levels=1;ob.modifiers.move(1,0)
    with bpy.context.temp_override(object=ob,active_object=ob):bpy.ops.object.modifier_apply(modifier='sub')
for ob in(body,hair):
    for p in ob.data.polygons:p.use_smooth=True
A.animation_data_clear();pb=A.pose.bones
# ---------- cap: a folded linen cap with a red band, weighted to the head
import bmesh
def cap():
    bm=bmesh.new();N=14;rows=[]
    for j,(h,w,back) in enumerate([(0,6.6,0),(1.2,7.0,.2),(3.6,7.7,1.0),(4.6,7.3,1.6)]):
        row=[]
        for i in range(N+1):
            t=math.pi*(.03+.94*i/N);row.append(bm.verts.new((math.cos(t)*w,-math.sin(t)*w*.62+back+2.2,h+math.sin(t)*1.6)))
        rows.append(row)
    for a,b in zip(rows,rows[1:]):
        for i in range(N):bm.faces.new((a[i],a[i+1],b[i+1],b[i]))
    top=rows[-1];c=bm.verts.new((0,3.6,4.9))
    for i in range(N):bm.faces.new((top[i],top[i+1],c))
    me=D.meshes.new('cap');bm.to_mesh(me);bm.free();ob=D.objects.new('Cap',me);bpy.context.collection.objects.link(ob)
    w=D.materials.new('linen');w.use_nodes=True;w.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.62,.59,.50,1);w.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.95
    r=D.materials.new('band');r.use_nodes=True;r.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.22,.02,.02,1);r.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.9
    me.materials.append(w);me.materials.append(r)
    for k in range(N):me.polygons[k].material_index=1
    so=ob.modifiers.new('s','SOLIDIFY');so.thickness=.35
    for p in me.polygons:p.use_smooth=True
    ob.location=(0,-4.8,159.2);ob.rotation_euler=(-.30,0,0)
    bpy.context.view_layer.update();ob.data.transform(ob.matrix_world);ob.matrix_world=Matrix()
    with bpy.context.temp_override(object=ob,active_object=ob):bpy.ops.object.modifier_apply(modifier='s')
    g=ob.vertex_groups.new(name='head');g.add(range(len(ob.data.vertices)),1,'REPLACE')
    ob.parent=A;am=ob.modifiers.new('a','ARMATURE');am.object=A;return ob
capo=cap()
# ---------- posing helpers, all in armature space (cm, front = -Y)
rest={b.name:b.bone.matrix_local.copy() for b in pb}
def reset():
    for b in pb:b.matrix_basis=Matrix()
def put(n,d=(0,0,0),r=(0,0,0),abs_=None):
    m=rest[n];p=Vector(abs_) if abs_ else m.translation+Vector(d);R=Euler([math.radians(x) for x in r],'XYZ').to_matrix().to_4x4()
    b=pb[n];b.matrix=Matrix.Translation(p)@R@m.to_3x3().to_4x4()
def curl(side,a,th=None):
    for f in('f_index','f_middle','f_ring','f_pinky'):pb[f'{f}.01.{side}'].rotation_mode='XYZ';pb[f'{f}.01.{side}'].rotation_euler=(math.radians(a),0,0)
def lids(c): # 0 open .. 1 shut
    for s in'LR':
        pb['Target_uplid.'+s].location=(0,0,0);pb['Target_lolid.'+s].location=(0,0,0)
        up=rest['Target_uplid.'+s];lo=rest['Target_lolid.'+s]
        pb['Target_uplid.'+s].matrix=pb['head'].matrix@rest['head'].inverted()@(Matrix.Translation((0,0,-3.3*c))@up)
        pb['Target_lolid.'+s].matrix=pb['head'].matrix@rest['head'].inverted()@(Matrix.Translation((0,0,.9*c))@lo)
def P(chest=(0,0,0),cr=(0,0,0),head=(0,0,0),hr=(0,0,0),hips=(0,0,0),hipr=(0,0,0),hl=None,hr_=None,hlr=(0,0,0),hrr=(0,0,0),fl=(-8,0,0),fr=(8,0,0),flr=(0,0,0),frr=(0,0,0),eye=1,cl=15,cr_=15,el=(0,0,0),er=(0,0,0)):
    reset();bpy.context.view_layer.update()
    put('hips',hips,hipr);put('IK_Chest',chest,cr);put('IK_Head',head,hr)
    put('IK_Foot_L',fl,flr);put('IK_Foot_R',fr,frr);put('IK_Knee_L',(fl[0]*.5,-20,0));put('IK_Knee_R',(fr[0]*.5,-20,0))
    put('IK_hand.L',hl or(-14,8,-22),hlr);put('IK_hand.R',hr_ or(14,8,-22),hrr);put('IK_Target_UpArm_L',el);put('IK_Target_UpArm_R',er)
    curl('L',cl);curl('R',cr_);bpy.context.view_layer.update();lids(eye);bpy.context.view_layer.update()
