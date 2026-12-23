import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));from kit import *
exec(open(HERE+'level.py').read())
cam=link(D.objects.new('Camera',D.cameras.new('Camera')));sc.camera=cam;cam.location=(1.0,2.4,1.6);cam.data.lens=22;cam.rotation_euler=(Vector((9,6,.8))-cam.location).to_track_quat('-Z','Y').to_euler();sc.view_settings.exposure=1.6
bpy.ops.wm.save_as_mainfile(filepath=WORK+'level.blend',compress=True)
