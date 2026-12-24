import os as _o,sys as _y;_h=_o.path.dirname(_o.path.abspath(__file__));_y.path[:0]=[_h,_o.path.dirname(_h)];S_=_o.path.join(_o.path.dirname(_h),'work','calm','')
# view.py blend out : clay look from the page's own camera and from the front
import sys,bpy,json,math,numpy as np
from mathutils import Matrix,Vector

def view(out,size=(900,900),cams=('front','side','back'),hide=(),samples=24):
    F=json.load(open(S_+'fit.json'));X=Matrix(F['X']);sc=bpy.context.scene;Xi=X.inverted()
    YZ=Matrix(((1,0,0,0),(0,0,-1,0),(0,1,0,0),(0,0,0,1)));G=Matrix.Translation((12.15,0,16.82))@Matrix.Rotation(-1.7881858780842268,4,'Y');C=Matrix.Translation((11.063793,1.55,16.8))@Matrix.Rotation(-1.56506,4,'Y')@Matrix.Rotation(-.17,4,'X')
    P=Xi@YZ@G.inverted()@C
    for p,e,z,col in(((-.6,-1.3,.4+1.45),14,.5,(1,.93,.85)),((1.1,.7,1.9),14,.4,(.9,.95,1))):
        l=bpy.data.lights.new('l','AREA');l.energy=e;l.size=z;l.color=col;o=bpy.data.objects.new('l',l);sc.collection.objects.link(o);o.location=p;o.rotation_euler=(Vector((0,0,1.35))-o.location).to_track_quat('-Z','Y').to_euler()
    sc.world=sc.world or bpy.data.worlds.new('w');sc.world.use_nodes=True;sc.world.node_tree.nodes['Background'].inputs[0].default_value=(.06,.06,.065,1)
    sc.render.engine='CYCLES';sc.cycles.samples=samples;sc.cycles.use_denoising=True;p=bpy.context.preferences.addons['cycles'].preferences;p.compute_device_type='METAL';p.get_devices();[setattr(d,'use',True) for d in p.devices];sc.cycles.device='GPU';sc.view_settings.view_transform='AgX'
    for n in hide:bpy.data.objects[n].hide_render=True
    c=bpy.data.objects.new('cam',bpy.data.cameras.new('c'));sc.collection.objects.link(c);sc.camera=c;fs=[]
    for k in cams:
        sc.render.resolution_x,sc.render.resolution_y=size;c.data.shift_x=c.data.shift_y=0
        if k=='page':
            loc,rot,_=P.decompose();c.matrix_world=Matrix.Translation(loc)@rot.to_matrix().to_4x4();c.data.sensor_fit='VERTICAL';h=.46;c.data.angle=2*math.atan(math.tan(math.radians(36))*h);full=1/h   # a square of 46% of the picture height, low and to the right
            c.data.shift_x=(815-640)/(720*h);c.data.shift_y=-(540-360)/(720*h)
        else:
            c.data.sensor_fit='AUTO';c.data.lens=70;t=Vector((0,-.05,1.36));a={'front':-.2,'side':-1.15,'back':3.0,'face':-.2,'top':-.2}[k];d=1.5
            if k in('face','top'):t=Vector((.0,-.08,1.56));d=.8
            c.location=t+Vector((math.sin(a)*d,-math.cos(a)*d,.45 if k=='top' else .05));c.rotation_euler=(t-c.location).to_track_quat('-Z','Y').to_euler()
        sc.render.filepath=f'{out}_{k}.png';bpy.ops.render.render(write_still=True);fs.append(sc.render.filepath)
    import subprocess;subprocess.run(['ffmpeg','-v','error','-y']+sum((['-i',f] for f in fs),[])+['-filter_complex',f'hstack=inputs={len(fs)}','-frames:v','1',out+'.png']) if len(fs)>1 else 0
if __name__=='__main__':
    a=sys.argv[sys.argv.index('--')+1:];bpy.ops.wm.open_mainfile(filepath=S_+a[0]);m=bpy.data.materials.new('navy');m.use_nodes=True;m.node_tree.nodes['Principled BSDF'].inputs[0].default_value=(.05,.08,.17,1);m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.8;bpy.data.objects['dress'].data.materials.append(m);view(S_+a[1])
