import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));from kit import *
exec(open(HERE+'level.py').read())
Q=2048
def sel(os_):
    for o in C.selected_objects:o.select_set(False)
    for o in os_:o.select_set(True)
    C.view_layer.objects.active=os_[0]
sel([SH]);lm=SH.data.uv_layers.new(name='LM');SH.data.uv_layers.active=lm
bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.uv.smart_project(angle_limit=math.radians(50),island_margin=3/2048,area_weight=0,correct_aspect=False,scale_to_bounds=False);bpy.ops.object.mode_set(mode='OBJECT')
SH.data.uv_layers['UVMap'].active_render=True
im=D.images.new('LMA',Q,Q,float_buffer=True,alpha=False);im.colorspace_settings.name='Non-Color'
for m in SM:
    n=m.node_tree.nodes.new('ShaderNodeTexImage');m.node_tree.nodes.active=n;n.image=im
for o in PROPS:
    if o.name.startswith(('Tube','DeskLamp','StoreLight','industrial','ExitSign')):o.visible_shadow=False
sc.render.bake.margin=6;sc.cycles.use_denoising=False;sc.cycles.use_adaptive_sampling=False

c=sc.cycles;c.use_light_tree=False;c.sample_clamp_indirect=1.5
SPP=int(ARGS[0]) if ARGS else 96
for g,Ls in(('A',LA),('B',LB)):
    for l in LA+LB:l.hide_render=l not in Ls
    w.node_tree.nodes['Background'].inputs[1].default_value=.22 if g=='A' else 0
    c.samples=SPP;t=time.time();sel([SH]);bpy.ops.object.bake(type='DIFFUSE',pass_filter={'DIRECT','INDIRECT'},target='IMAGE_TEXTURES')
    a=np.empty(Q*Q*4,dtype=np.float32);im.pixels.foreach_get(a);np.save(B+f'lm{g}.npy',a.reshape(Q,Q,4)[::-1,:,:3].astype('f2'));print('BAKED',g,round(time.time()-t,1),flush=True)
