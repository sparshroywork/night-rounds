exec(open('level.py').read())
Q=int(sys.argv[1]) if len(sys.argv)>1 else 1024;SP=int(sys.argv[2]) if len(sys.argv)>2 else 24
OUT='/home/user/night-rounds/next/assets/';tt=time.time()
def sel(os_,act=None):
    for o in C.selected_objects:o.select_set(False)
    for o in os_:o.select_set(True)
    C.view_layer.objects.active=act or os_[0]
# lightmap unwrap
sel([SH]);lm=SH.data.uv_layers.new(name='LM');SH.data.uv_layers.active=lm
bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.uv.smart_project(angle_limit=math.radians(50),island_margin=3/Q,area_weight=0,correct_aspect=False,scale_to_bounds=False);bpy.ops.object.mode_set(mode='OBJECT')
SH.data.uv_layers['UVMap'].active_render=True
imgs={}
for g in'AB':
    im=D.images.new('LM'+g,Q,Q,float_buffer=True,alpha=False);im.colorspace_settings.name='Non-Color';imgs[g]=im
nodes=[]
for m in SM:
    n=m.node_tree.nodes.new('ShaderNodeTexImage');n.name='LMT';m.node_tree.nodes.active=n;nodes.append(n)
grey=flat('bakegrey',(.42,.42,.40),.9);grey.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=0
real={}
em={'tube','bulb','exitsign'}
BAKE=[o for o in PROPS if o.data.vertices]
for o in BAKE:
    real[o.name]=[m for m in o.data.materials]
    for a in list(o.data.color_attributes):o.data.color_attributes.remove(a)
    for g in'AB':o.data.color_attributes.new('L'+g,'FLOAT_COLOR','POINT')
# light probes for the nurse and anything that moves
PR=[];pv=[]
for x in np.arange(-.5,19,1.0):
    for y in np.arange(-6.5,8,1.0):
        if any(a+.1<x<c-.1 and b+.1<y<d-.1 for a,b,c,d in(WARD,COR,OFF,STO)):PR.append((float(x),float(y)))
bmp=bmesh.new()
for x,y in PR:bmesh.ops.create_icosphere(bmp,subdivisions=1,radius=.05,matrix=Matrix.Translation((x,y,1.25)))
mp=D.meshes.new('probes');bmp.to_mesh(mp);bmp.free();PB=link(D.objects.new('probes',mp));mp.materials.append(grey)
for g in'AB':mp.color_attributes.new('L'+g,'FLOAT_COLOR','POINT')
PB.visible_shadow=False;PB.visible_diffuse=False
sc.render.bake.margin=6;sc.cycles.use_denoising=False;sc.cycles.use_adaptive_sampling=False
glows=[o for o in BAKE if any(m and m.name in em for m in real[o.name])]
for o in glows:o.visible_shadow=False
for o in BAKE:
    if o.name.startswith(('Tube','DeskLamp','StoreLight','industrial','ExitSign')):o.visible_shadow=False
for g,Ls in(('A',LA),('B',LB)):
    for l in LA+LB:l.hide_render=l not in Ls
    w.node_tree.nodes['Background'].inputs[1].default_value=.22 if g=='A' else 0
    for n in nodes:n.image=imgs[g]
    sc.cycles.samples=SP;sel([SH]);t=time.time();bpy.ops.object.bake(type='DIFFUSE',pass_filter={'DIRECT','INDIRECT'},target='IMAGE_TEXTURES')
    print('shell',g,round(time.time()-t,1),flush=True)
    for o in BAKE:
        for i in range(max(1,len(o.data.materials))):
            if len(o.data.materials):o.data.materials[i]=grey
            else:o.data.materials.append(grey)
        o.data.color_attributes.active_color=o.data.color_attributes['L'+g]
    mp.color_attributes.active_color=mp.color_attributes['L'+g]
    sc.cycles.samples=min(96,SP*3);sel(BAKE+[PB]);t=time.time();bpy.ops.object.bake(type='DIFFUSE',pass_filter={'DIRECT','INDIRECT'},target='VERTEX_COLORS')
    print('props',g,round(time.time()-t,1),flush=True)
    for o in BAKE:
        for i,m in enumerate(real[o.name]):o.data.materials[i]=m
# ---- encode: sqrt with a shared scale
SC={'A':3.0,'B':2.0}
from PIL import Image,ImageFilter
for g in'AB':
    a=np.empty(Q*Q*4,dtype=np.float32);imgs[g].pixels.foreach_get(a);a=a.reshape(Q,Q,4)[::-1,:,:3];np.save(B+f'lm{g}.npy',a.astype('f2'))
    print(g,'p50',np.percentile(a[a.sum(-1)>0],50),'p99',np.percentile(a,99),'max',a.max())
def get(me,n):
    v=np.empty(len(me.vertices)*4,dtype=np.float32);me.color_attributes[n].data.foreach_get('color',v);return v.reshape(-1,4)[:,:3]
k=len(mp.vertices)//len(PR);pa=get(mp,'LA').reshape(len(PR),k,3).mean(1);pb_=get(mp,'LB').reshape(len(PR),k,3).mean(1)
def smooth(me,v,it=1):
    e=np.empty(len(me.edges)*2,dtype=np.int32);me.edges.foreach_get('vertices',e);e=e.reshape(-1,2)
    for _ in range(it):
        s=v*2;n=np.full(len(v),2.);np.add.at(s,e[:,0],v[e[:,1]]);np.add.at(s,e[:,1],v[e[:,0]]);np.add.at(n,e[:,0],1);np.add.at(n,e[:,1],1);v=s/n[:,None]
    return v
for o in BAKE:
    me=o.data;a=smooth(me,get(me,'LA'));b=smooth(me,get(me,'LB')).mean(1)
    for n in('LA','LB'):me.color_attributes.remove(me.color_attributes[n])
    c=me.color_attributes.new('Light','FLOAT_COLOR','POINT');v=np.concatenate([np.sqrt(np.clip(a/SC['A'],0,1)),np.sqrt(np.clip(b/SC['B'],0,1))[:,None]],1).astype('f4');c.data.foreach_set('color',v.ravel());me.color_attributes.active_color=c;me.color_attributes.render_color_index=0
# ---- layout for the game (three.js axes: x, z=-y)
ws=[]
def wbox(x0,y0,x1,y1):ws.append([round(x0,3),round(-y1,3),round(x1,3),round(-y0,3)])
def wsplit(y0,y1,a,b,ops):
    xs=[a]+[v for o in sorted(ops) for v in o[:2]]+[b]
    for s,e in zip(xs[::2],xs[1::2]):wbox(s,y0,e,y1)
wsplit(-W,0,-1,19,[dW,dO]);wsplit(-3-W,-3,-1,19,[dS]);wbox(-.2,8,13.4,8.4);wbox(-.3,0,0,8);wbox(13,0,13+W,8);wbox(13,5,19.2,5.2);wbox(19,-W,19.3,5.2);wbox(-1.3,-3.2,-1,0)
wbox(19,-3.2,19.3,dX[0]);wbox(19,dX[1],19.3,0);wbox(1.8,-7.2,2,-3);wbox(7.6,-7.2,7.8,-3);wbox(1.8,-7.2,7.8,-7)
cols=[];skipn=('Pipe','rail','Tube','Clock','industrial','StoreLight','Chart','ExitSign','Door','Lamp','binder','DeskLamp','vintage_telephone','caged')
for o in PROPS:
    if o.name.startswith(skipn) or '_' in o.name and o.name.split('_')[-1].split('.')[0] in('drawer','door','mat','pil','bl','01','03') and o.name.split('_')[0][:3] in('Bed','NS1','NS2','NS3','NS4','NS5','NS6','Cab','Des'):continue
    bb=[o.matrix_world@Vector(b) for b in o.bound_box];mn=[min(v[i] for v in bb) for i in range(3)];mx=[max(v[i] for v in bb) for i in range(3)]
    if mn[2]>1.0 or mx[2]<.12:continue
    p=.04;cols.append([round(mn[0]+p,3),round(-mx[1]+p,3),round(mx[0]-p,3),round(-mn[1]-p,3),round(mx[2],2),o.name])
movers={o.name:[round(o.location.x,4) if not o.name.split('_')[-1] in('drawer','door','drawer_01') else round(o.matrix_world.translation.x,4),round(o.matrix_world.translation.z,4),round(-o.matrix_world.translation.y,4),round(o.matrix_world.to_euler().z,4)] for o in PROPS if o.name in MOVE}
js=dict(movers=movers,scale=SC,walls=ws,cols=cols,beds=[dict(id=b['id'],x=b['x'],z=-b['y'],d=(1 if b['a']==0 else -1),foot=[b['foot'][0],-b['foot'][1]],ns=[b['ns'][0],-b['ns'][1]]) for b in BEDS],
  rooms=dict(ward=[0,-8,13,0],corridor=[-1,W,19,3],office=[13+W,-5,19,0],store=[2,3+W,7.6,7]),doors=dict(ward=[6.6,.1],office=[16.1,.1],store=[4.9,3.1],exit=[19,1.6]),
  probes=[[round(x,2),round(-y,2),*[round(float(v),4) for v in a],*[round(float(v),4) for v in b]] for (x,y),a,b in zip(PR,pa,pb_)])
json.dump(js,open(OUT+'level.json','w'),separators=(',',':'))
# ---- export
for l in LA+LB+[PB]:D.objects.remove(l,do_unlink=True)
for m in SM:
    for n in list(m.node_tree.nodes):
        if n.type in('TEX_IMAGE','MIX'):m.node_tree.nodes.remove(n)
groups={'STATIC_W':[],'STATIC_R':[]}
for o in PROPS:
    if o.data.uv_layers:o.data.uv_layers.active.name='UVMap'
    else:o.data.uv_layers.new(name='UVMap')
    for u in list(o.data.uv_layers):
        if u.name!='UVMap':o.data.uv_layers.remove(u)
    if o.name not in MOVE:groups['STATIC_W' if o.matrix_world.translation.y>-.1 and (o.matrix_world@Vector(o.bound_box[0])).x<13 and (o.matrix_world@Vector(o.bound_box[0])).y>-.15 else 'STATIC_R'].append(o)
for n,os_ in groups.items():
    sel(os_)
    with C.temp_override(active_object=os_[0],object=os_[0],selected_objects=os_,selected_editable_objects=os_):bpy.ops.object.join()
    os_[0].name=n;print(n,len(os_[0].data.materials),'materials',len(os_[0].data.polygons))
bpy.ops.export_scene.gltf(filepath=B+'level_raw.glb',export_format='GLB',export_image_format='WEBP',export_image_quality=80,export_vertex_color='ACTIVE',export_active_vertex_color_when_no_material=True,export_yup=True,export_animations=False,export_lights=False,export_cameras=False)
print('total',round(time.time()-T0,1),os.path.getsize(B+'level_raw.glb')//1024,'KB')
