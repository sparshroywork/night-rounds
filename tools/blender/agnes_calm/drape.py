"""2: the dress, cut a little large and draped by cloth simulation (three minutes; needed only when the body changes)"""
import os as _o,sys as _y;_h=_o.path.dirname(_o.path.abspath(__file__));_y.path[:0]=[_h,_o.path.dirname(_h)];S_=_o.path.join(_o.path.dirname(_h),'work','calm','')
import sys,bpy,bmesh,json,math,numpy as np
from mathutils import Matrix,Vector,noise
from mathutils.bvhtree import BVHTree

bpy.ops.wm.open_mainfile(filepath=S_+'base.blend');F=json.load(open(S_+'fit.json'));J={k:np.array(v) for k,v in F['J'].items()}
b=bpy.data.objects['Agnes_Body'];gi={g.index:g.name for g in b.vertex_groups};V=np.array([v.co for v in b.data.vertices]);N=len(V)
def wsum(*pre,ex=None):
    w=np.zeros(N)
    for i,v in enumerate(b.data.vertices):
        for g in v.groups:
            n=gi[g.group]
            if n.startswith(pre) and not(ex and n.startswith(ex)):w[i]+=g.weight
    return w
ALLB=[n for n in gi.values()]
hd=wsum('head','jaw','special','oris','tongue','levator','eye.','orbic','temporalis','oculi','risor');nk=wsum('neck0')
ar={s:wsum(*[p+q+'.'+s for p,q in(('upperarm','01'),('upperarm','02'),('lowerarm','01'),('lowerarm','02'),('wrist',''))],*['finger%d-%d.%s'%(i,k,s) for i in range(1,6) for k in(1,2,3)],*['metacarpal%d.%s'%(i,s) for i in range(1,5)]) for s in'LR'}
def tarm(P,s):
    a,c=J['upperarm01.'+s],J['lowerarm01.'+s];ax=c-a;L=np.linalg.norm(ax);ax=ax/L;return (P-a)@ax/L
arm=ar['L']+ar['R'];tA=np.where(V[:,0]>0,tarm(V,'L'),tarm(V,'R'))
keep=(V[:,2]>.84)&(hd<.02)&(nk<.55)&((arm<.5)|(tA<.80))
np.savez(S_+'w.npz',hd=hd,nk=nk,arL=ar['L'],arR=ar['R'],tA=tA)
me=b.data.copy();o=bpy.data.objects.new('dress',me);bpy.context.scene.collection.objects.link(o);bm=bmesh.new();bm.from_mesh(me);bm.verts.ensure_lookup_table()
bmesh.ops.delete(bm,geom=[v for v in bm.verts if not keep[v.index]],context='VERTS')
# one piece only
bm.verts.index_update();seen=set();best=[]
for v in bm.verts:
    if v in seen:continue
    st=[v];c=[];seen.add(v)
    while st:
        q=st.pop();c.append(q)
        for e in q.link_edges:
            w=e.other_vert(q)
            if w not in seen:seen.add(w);st.append(w)
    if len(c)>len(best):best=c
B=set(best);bmesh.ops.delete(bm,geom=[v for v in bm.verts if v not in B],context='VERTS')
def lap(bm,it,lock=0.,k=.5,out=True):
    for _ in range(it):
        co={}
        for v in bm.verts:
            if v.is_boundary:
                q=[e.other_vert(v).co for e in v.link_edges if e.is_boundary]
            else:q=[e.other_vert(v).co for e in v.link_edges]
            co[v]=v.co.lerp(sum(q,Vector())/len(q),k)
        for v,c in co.items():v.co=c
bm.normal_update();P0=[v.co.copy() for v in bm.verts]
# lift off the skin, then let it span the hollows as cloth does
for v in bm.verts:v.co+=v.normal*.009
body=BVHTree.FromObject(b,bpy.context.evaluated_depsgraph_get())
for r in range(10):
    lap(bm,3)
    for v in bm.verts:
        h=body.find_nearest(v.co)
        if h[0] is not None:
            d=(v.co-h[0]).dot(h[1])
            if d<.007:v.co+=h[1]*(.007-d)
# even out the mesh over the bust so that no fold gathers to a point there
bust=[v for v in bm.verts if v.co.y<-.06 and 1.13<v.co.z<1.33 and abs(v.co.x)<.17]
for _ in range(60):
    c={v:sum((e.other_vert(v).co for e in v.link_edges),Vector())/len(v.link_edges) for v in bust if not v.is_boundary}
    for v,p in c.items():v.co=v.co.lerp(p,.5)
    if _%6==5:
        for v in bust:
            h=body.find_nearest(v.co)
            if (v.co-h[0]).dot(h[1])<.006:v.co=h[0]+h[1]*.006
bmesh.ops.subdivide_edges(bm,edges=bm.edges[:],cuts=1,use_grid_fill=True,smooth=1.);bm.to_mesh(me);bm.free();me.materials.clear()
for g in list(o.vertex_groups):o.vertex_groups.remove(g)
print('DRESS',len(me.vertices),len(me.polygons))
m=o.modifiers.new('s','SUBSURF');m.levels=1
bpy.context.view_layer.objects.active=o;o.select_set(True);bpy.ops.object.modifier_apply(modifier='s');me=o.data;print('DRESS',len(me.vertices))
W=np.array([v.co for v in me.vertices]);bm=bmesh.new();bm.from_mesh(me);bd=np.array([v.is_boundary for v in bm.verts]);bm.free()
tt=np.where(W[:,0]>0,tarm(W,'L'),tarm(W,'R'));offA=np.minimum(*[np.linalg.norm((W-J['upperarm01.'+s])-np.outer((W-J['upperarm01.'+s])@(J['lowerarm01.'+s]-J['upperarm01.'+s]),(J['lowerarm01.'+s]-J['upperarm01.'+s]))/np.dot(J['lowerarm01.'+s]-J['upperarm01.'+s],J['lowerarm01.'+s]-J['upperarm01.'+s]),axis=1) for s in'LR'])
ns=W[bd&(W[:,2]>1.25)&(np.abs(W[:,0])<.12)];print('neckline',ns.min(0),ns.max(0));zW=1.055
pin=np.zeros(len(W));top=np.array([np.linalg.norm(ns-w,axis=1).min() for w in W]);pin=np.maximum(pin,np.clip(1.6-top/.012,0,1));pin=np.maximum(pin,np.clip(1.5-np.abs(W[:,2]-zW)/.012,0,1)*(np.abs(W[:,0])<.17)*(offA>.055));pin=np.maximum(pin,np.where((offA<.09)&(W[:,2]<1.25),np.clip((tt-.70)/.06,0,1),0));pin[(W[:,2]<zW)&(offA>.055)]=1
g=o.vertex_groups.new(name='pin');[g.add([i],float(p),'REPLACE') for i,p in enumerate(pin) if p>0]
g=o.vertex_groups.new(name='calm')
for i,w in enumerate(W):
    k=0 if offA[i]<.07 else float(np.clip((-.03-w[1])/.04,0,1)*np.clip(1.6-abs(w[2]-1.225)/.075,0,1))
    if k>0:g.add([i],k,'REPLACE')
b.modifiers.new('c','COLLISION');b.collision.thickness_outer=.004;b.collision.cloth_friction=8
c=o.modifiers.new('cloth','CLOTH');s=c.settings;s.quality=8;s.mass=.25;s.tension_stiffness=s.compression_stiffness=18;s.shear_stiffness=6;s.bending_stiffness=.25;s.vertex_group_shrink='calm';s.shrink_min=-.05;s.shrink_max=-.004;s.vertex_group_mass='pin';s.pin_stiffness=2;s.air_damping=2;s.tension_damping=s.compression_damping=8
c.collision_settings.distance_min=.003;c.collision_settings.collision_quality=3;c.collision_settings.use_self_collision=True;c.collision_settings.self_distance_min=.002
sc=bpy.context.scene;sc.frame_start=1;sc.frame_end=45;c.point_cache.frame_end=45
import time;t0=time.time()
for f in range(1,37):
    sc.frame_set(f)
    if time.time()-t0>240:print('stopped at',f);break
dg=bpy.context.evaluated_depsgraph_get();r=np.array([v.co for v in o.evaluated_get(dg).data.vertices]);print('SIM',round(time.time()-t0),'s moved',np.abs(r-W).max().round(4),np.linalg.norm(r-W,axis=1).mean().round(4))
np.savez(S_+'dress.npz',P=r,W=W,F=np.array([list(p.vertices) for p in me.polygons]),pin=pin,t=tt,offA=offA)
o.modifiers.remove(c)
for v,p in zip(me.vertices,r):v.co=p
me.shade_smooth();bpy.ops.wm.save_as_mainfile(filepath=S_+'dress.blend');import shutil;shutil.copy(S_+'fit.json',S_+'fit0.json');print('SAVED')
