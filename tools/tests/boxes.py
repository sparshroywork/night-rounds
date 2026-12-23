# Real furniture sizes for nights.mjs: blender -b --factory-startup -P tools/tests/boxes.py
import bpy,json,os,math
import numpy as np
from mathutils import Matrix,Euler
R=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../');L=json.load(open(R+'assets/hd/layout.json'));bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=R+'assets/hd/props.glb');bpy.context.view_layer.update();P={}
for o in bpy.data.objects:
    if o.type!='MESH':continue
    e=o
    while e.parent:e=e.parent
    v=np.empty(len(o.data.vertices)*3,'f4');o.data.vertices.foreach_get('co',v);v=v.reshape(-1,3);m=np.array(e.matrix_world.inverted()@o.matrix_world);v=v@m[:3,:3].T+m[:3,3]
    P.setdefault(e.name.split('.')[0][2:],[]).append(np.stack([v[:,0],v[:,2],-v[:,1]],1))
out={}
for i,p in enumerate(L['place']):
    if p.get('role') not in('bed','cabinet','desk','generator','fuse_board','deco','nightstand') or p['m'] not in P:continue
    v=np.concatenate(P[p['m']]);s=p.get('s',1);v=v*[s*p.get('sx',1),s,s];z=p.get('rz',0);c,q=math.cos(z),math.sin(z);v=np.stack([v[:,0]*c-v[:,1]*q,v[:,0]*q+v[:,1]*c,v[:,2]],1)
    y=p.get('ry',0);c,q=math.cos(y),math.sin(y);v=np.stack([v[:,0]*c+v[:,2]*q+p['x'],v[:,1]+p.get('y',0),-v[:,0]*q+v[:,2]*c+p['z']],1);v=v[v[:,1]<=1.6]
    if len(v):out[i]=dict(x0=round(float(v[:,0].min()),3),x1=round(float(v[:,0].max()),3),z0=round(float(v[:,2].min()),3),z1=round(float(v[:,2].max()),3))
json.dump(out,open(R+'tools/tests/boxes.json','w'));print('BOXES',len(out),out.get(0),out.get(34))
