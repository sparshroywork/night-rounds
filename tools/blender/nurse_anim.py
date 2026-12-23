import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));from kit import *
exec(open(HERE+'nurse.py').read())
import time
S=math.sin;C_=math.cos;T2=2*math.pi
def lerp(a,b,k):
    if isinstance(a,(tuple,list)):return tuple(x+(y-x)*k for x,y in zip(a,b))
    return a+(b-a)*k
def mixp(a,b,k):
    d=dict(chest=(0,0,0),cr=(0,0,0),head=(0,0,0),hr=(0,0,0),hips=(0,0,0),hipr=(0,0,0),hl=(-14,8,-22),hr_=(14,8,-22),hlr=(0,0,0),hrr=(0,0,0),fl=(-8,0,0),fr=(8,0,0),flr=(0,0,0),frr=(0,0,0),eye=1,cl=15,cr_=15)
    A_={**d,**a};B_={**d,**b};return {n:lerp(A_[n],B_[n],k) for n in d}
ease=lambda k:k*k*(3-2*k)
def idle(t):
    a=T2*t;return dict(chest=(1.2*S(a),0,.5*S(2*a)),cr=(1.2*S(2*a),1.5*S(a),0),head=(1.6*S(a-.4),-3,-2+.4*S(2*a)),hr=(13+2*S(a),0,6*S(a-.6)),hips=(1.6*S(a),0,-.6),hl=(-15+S(a),7,-22),hr_=(15+S(a),7,-22))
def foot(p,st,Sd,lift):
    p%=1
    if p<st:k=p/st;return(-Sd+2*Sd*k,0,0)
    k=(p-st)/(1-st);return(Sd-2*Sd*ease(k),lift*S(math.pi*k),-14*S(math.pi*k)+22*(1-k)*S(math.pi*k))
def walk(t):
    a=T2*t;l=foot(t,.6,22,3);r=foot(t+.5,.6,22,3);sw=C_(a)
    return dict(hips=(2.4*S(a),0,-1.6+.8*C_(2*a)),hipr=(3,2*S(a),5*sw),chest=(1.4*S(a),-3,-1.5+.6*C_(2*a)),cr=(5,-2.2*S(a),-5*sw),head=(1.2*S(a-.5),-7,-3.5+.7*C_(2*a-.5)),hr=(14+1.6*C_(2*a),3*S(a-.6),4*S(a)),
      fl=(-9,l[0],l[1]),flr=(l[2],0,0),fr=(9,r[0],r[1]),frr=(r[2],0,0),hl=(-22+1.5*S(a),-20+2*sw,19+1.5*S(a+.5)),hr_=(22+1.5*S(a),-17-2*sw,14+1.5*S(a-.4)),hlr=(-52,0,6),hrr=(-46,0,-6),cl=22,cr_=26)
def hunt(t):
    a=T2*t;l=foot(t,.5,34,9);r=foot(t+.5,.5,34,9);sw=C_(a)
    return dict(hips=(1.5*S(a),2,-7+2*C_(2*a)),hipr=(14,3*S(a),10*sw),chest=(2*S(a),-17,-9+2*C_(2*a-.3)),cr=(26,-3*S(a),-9*sw),head=(2*S(a),-31,-15+1.5*C_(2*a-.6)),hr=(6+3*C_(2*a),5*S(a),4*S(2*a)),eye=0,
      fl=(-9,l[0],l[1]),flr=(l[2]*1.6,0,0),fr=(9,r[0],r[1]),frr=(r[2]*1.6,0,0),hl=(-8,-44+7*sw,18+3*S(a)),hr_=(8,-40-7*sw,12-3*S(a)),hlr=(-72,0,8),hrr=(-66,0,-8),cl=4,cr_=0)
LEAN=dict(hips=(0,14,-4),hipr=(24,0,0),chest=(0,-34,-20),cr=(54,0,0),head=(0,-64,-43),hr=(58,0,0),hl=(-20,-30,-14),hr_=(20,-38,-16),hlr=(-20,0,0),hrr=(-25,0,0),cl=25,cr_=20)
def lean(t):
    a=T2*t;d=dict(LEAN);d['head']=(5*S(a),-64-2.5*C_(2*a),-43-3*S(2*a));d['hr']=(58+4*C_(2*a),0,13*S(a+.5));d['chest']=(2.5*S(a),-34,-20-1.2*S(2*a));d['cr']=(54,3*S(a),0);return d
def leanin(t):return mixp(idle(0),lean(0),ease(t))
def tuck(t):
    d=mixp(lean(0),{},0);k=S(math.pi*t);j=S(math.pi*4*t)*k;d['hl']=lerp(d['hl'],(-16+7*j,-62,-8),k);d['hr_']=lerp(d['hr_'],(16+7*j,-64,-8),k);d['hlr']=lerp(d['hlr'],(-62,0,0),k);d['hrr']=lerp(d['hrr'],(-62,0,0),k);d['hr']=(58,0,9*k);return d
def listen(t):
    a=T2*t;return dict(hips=(0,0,-1),chest=(0,-5,-3+.4*S(3*a)),cr=(9,0,8*S(a)),head=(0,-12,-6),hr=(5+3*S(3*a),17*S(a+.3),26*S(a)),eye=.55,hl=(-17,-8,2),hr_=(17,-14,8),hlr=(-26,0,0),hrr=(-34,0,0),cl=40,cr_=38)
def grab(t):
    k=ease(min(1,t/.42));h=dict(hips=(0,-6,-8),hipr=(16,0,0),chest=(0,-30,-10),cr=(34,0,0),head=(0,-48,-14),hr=(2,0,0),eye=0,hl=(-16,-62,34),hr_=(16,-60,30),hlr=(-95,0,14),hrr=(-95,0,-14),cl=-8,cr_=-8,fl=(-10,-26,0),fr=(10,10,3),frr=(20,0,0))
    d=mixp(idle(0),h,k);q=max(0,t-.42)*2;j=S(t*95)*q;d['head']=(d['head'][0]+1.6*j,d['head'][1],d['head'][2]+1.0*S(t*71)*q);d['hr']=(d['hr'][0],7*S(t*60)*q,9*j);return d
CL=[('idle',idle,96,1),('walk',walk,34,1),('hunt',hunt,18,1),('leanIn',leanin,34,0),('lean',lean,84,1),('tuck',tuck,54,0),('listen',listen,84,1),('grab',grab,30,0),('open',lambda t:dict(eye=0),1,0),('shut',lambda t:dict(eye=1),1,0)]
# evaluate every frame through the IK rig
for ac in list(D.actions):D.actions.remove(ac)
drop={b.name for b in pb if b.name.startswith(('Target','IK_Knee','IK_Target','IK_hand','IK_Chest','IK_Head'))}
keep=[b.name for b in pb if b.name not in drop];t0=time.time();data={}
used={g.name for ob in(body,hair,capo) for g in ob.vertex_groups}
for n,f,N,loop in CL:
    fr=[]
    for i in range(N+(1 if N>1 else 0)):
        P(**f(i/N));fr.append({k:pb[k].matrix.copy() for k in keep})
    data[n]=fr
print('evaluated',round(time.time()-t0,1),'s; weighted bones dropped:',[u for u in used if u in drop])
# clean skeleton: same bones, no constraints, keyed directly
reset()
for b in pb:
    for c in list(b.constraints):b.constraints.remove(c)
bpy.context.view_layer.objects.active=A
for o in bpy.context.selected_objects:o.select_set(False)
A.select_set(True);bpy.ops.object.mode_set(mode='EDIT')
for n in drop:
    e=A.data.edit_bones.get(n)
    if e:A.data.edit_bones.remove(e)
bpy.ops.object.mode_set(mode='OBJECT');pb=A.pose.bones
par={k:(pb[k].parent.name if pb[k].parent else None) for k in keep};rl={}
for k in keep:rl[k]=(rest[par[k]].inverted()@rest[k]) if par[k] else rest[k]
A.animation_data_create()
for b in pb:b.rotation_mode='QUATERNION'
for n,f,N,loop in CL:
    ac=D.actions.new(n);ac.use_fake_user=True;A.animation_data.action=ac;prev={}
    for i,fr in enumerate(data[n]):
        for k in keep:
            loc=(fr[par[k]].inverted()@fr[k]) if par[k] else fr[k]
            bs=rl[k].inverted()@loc;q=bs.to_quaternion();
            if k in prev and prev[k].dot(q)<0:q.negate()
            prev[k]=q;pb[k].rotation_quaternion=q;pb[k].location=bs.translation
            pb[k].keyframe_insert('rotation_quaternion',frame=i)
            if par[k] in(None,'Root') or bs.translation.length>.05:pb[k].keyframe_insert('location',frame=i)
A.scale=(.01,)*3;bpy.context.scene.render.fps=24
A.name='Nurse'
for m in D.materials:
    if m.name=='nurse':
        for nd in list(m.node_tree.nodes):
            if nd.type=='TEX_IMAGE':m.node_tree.nodes.remove(nd)
O=WORK
bpy.ops.export_scene.gltf(filepath=O+'nurse_raw.glb',export_format='GLB',export_animation_mode='ACTIONS',export_force_sampling=True,export_optimize_animation_size=True,export_image_format='NONE',export_yup=True)
from PIL import Image
Image.open(B+'nurse_d.png').save(O+'nurse_d.jpg',quality=84);Image.open(B+'nurse_n.png').save(O+'nurse_n.jpg',quality=86)
import os;print({f:os.path.getsize(O+f)//1024 for f in os.listdir(O)},'total',round(time.time()-t0,1))
