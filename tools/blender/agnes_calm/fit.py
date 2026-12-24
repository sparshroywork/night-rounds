"""1: build her from agnes_human.py, stand her in the menu pose, find the blink and the smile"""
import os as _o,sys as _y;_h=_o.path.dirname(_o.path.abspath(__file__));_y.path[:0]=[_h,_o.path.dirname(_h)];S_=_o.path.join(_o.path.dirname(_h),'work','calm','')
import sys,bpy,json,math,copy,numpy as np
from mathutils import Matrix,Vector

import agnes_human as A
D=json.load(open(S_+'pose.json'));YZ=Matrix(((1,0,0,0),(0,0,-1,0),(0,1,0,0),(0,0,0,1)))
g2b=lambda e:YZ@Matrix([[e[c*4+r] for c in range(4)] for r in range(4)])@YZ.inverted()
GH=g2b(D['mount']);RH=GH.to_quaternion().to_matrix();SC=1.1
K0=1.0;YAW,LEAN=15,2.0;EYES_IN=.2
RT=(Matrix.Rotation(math.radians(YAW),3,'Z')@Matrix.Rotation(math.radians(LEAN),3,'X'))
REL=(RT.transposed()@RH).to_quaternion()
OUT={}
def mypose(rig,p):
    W=rig.matrix_world
    def rot(bone,q):
        bpy.context.view_layer.update();pb=rig.pose.bones[bone];m=pb.matrix.copy();t=Matrix.Translation(m.translation);pb.matrix=t@q.to_matrix().to_4x4()@t.inverted()@m;bpy.context.view_layer.update()
    def aim(bone,end,d):
        bpy.context.view_layer.update();a=rig.pose.bones[bone].head;b=rig.pose.bones[end].head;rot(bone,(b-a).rotation_difference(Vector(d)))
    from mathutils import Quaternion as Q
    I=Q()
    for b,k in(('neck01',.2),('neck02',.2),('neck03',.2),('head',.4)):rot(b,I.slerp(REL,k))
    for sd,s in(('L',1),('R',-1)):
        rot('clavicle.'+sd,Q((0,1,0),s*math.radians(5)))
        aim('upperarm01.'+sd,'lowerarm01.'+sd,(s*.185,.05,-.98));aim('lowerarm01.'+sd,'wrist.'+sd,(s*.05,-.26,-.96));aim('wrist.'+sd,'finger3-1.'+sd,(s*.0,-.16,-.98))
    bpy.context.view_layer.update();bn=rig.data.bones;pb=rig.pose.bones
    MH=pb['head'].matrix@bn['head'].matrix_local.inverted();OUT['MH']=MH
    OUT['J']={n:list(pb[n].head) for n in('neck01','head','upperarm01.L','upperarm01.R','lowerarm01.L','lowerarm01.R','wrist.L','wrist.R','clavicle.L','spine03','pelvis.L','finger3-1.L','finger3-1.R')}
A._pose=mypose
def build(extra=None,d=None):
    d=copy.deepcopy(d or A.DESIGN);d['targets']['eyes/*-eye-trans-in']=d['targets'].get('eyes/*-eye-trans-in',0)+EYES_IN
    for k,v in(extra or {}).items():d['targets'][k]=d['targets'].get(k,0)+v
    return A.build(d)
def clear():
    for o in list(bpy.data.objects):bpy.data.objects.remove(o)
clear();co=lambda o:np.array([v.co for v in o.data.vertices])
EX='expression/units/caucasian/'
MOR={'blink':{EX+'eye-*-closure':1.12},'smile':{EX+'mouth-corner-puller':.13,EX+'mouth-elevation':.04,EX+'eye-*-slit':.10}}
dl={};Q={}
for m,x in MOR.items():                                       # the plain one last: a new build replaces the materials of the one before
    P=build(x);Q[m]={k:co(P[k]) for k in('body','lashes')};clear()
base=build();B0={k:co(o) for k,o in base.items()}
for m in MOR:dl[m]={k:v-B0[k] for k,v in Q[m].items()};print('MORPH',m,{k:round(float(np.abs(v).max())*1000,2) for k,v in dl[m].items()})
MH=OUT['MH'];e=B0['eyes'];ec=Vector(((e.min(0)+e.max(0))/2))      # already turned: go back to the straight head for the eye line
E0=np.array([MH.inverted()@Vector(v) for v in e]);L=E0[E0[:,0]>0];R=E0[E0[:,0]<0];cL=(L.min(0)+L.max(0))/2;cR=(R.min(0)+R.max(0))/2;print('EYES',cL,cR,'front',E0[:,1].min(),'rad',(L.max(0)-L.min(0))/2)
mid=(cL+cR)/2;tgt=GH@Vector((0,-.1784,1.4862));X=Matrix.Translation(tgt)@(RT*SC*K0).to_4x4()@Matrix.Translation(-(MH@Vector(mid)))
HR=GH.inverted()@X@MH                                           # straight head -> the head bone's own rest space
print('HR',HR);print('neck base in G',X@Vector(OUT['J']['neck01']),'shoulder',X@Vector(OUT['J']['upperarm01.L']),X@Vector(OUT['J']['upperarm01.R']))
ser=lambda m:[list(r) for r in m]
json.dump(dict(X=ser(X),MH=ser(MH),GH=ser(GH),J=OUT['J'],eye=[cL.tolist(),cR.tolist()],erad=float((L.max(0)-L.min(0))[2]/2)),open(S_+'fit.json','w'))
np.savez(S_+'morph.npz',**{m+'_'+k:v for m,q in dl.items() for k,v in q.items()})
bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=S_+'base.blend');print('SAVED')
