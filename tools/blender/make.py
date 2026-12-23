# blender -b -P tools/blender/make.py -- [scene|walls|props|nurse|all]
#   scene: save the lit level as work/level.blend to open in Blender     walls: wall light maps
#   props: furniture lighting, collisions and level.glb                  nurse: Sister Agnes and her animations
import os,sys;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from kit import *
import bpy,subprocess,shutil,time
what=ARGS or['scene']
if what==['all']:what=['scene','walls','props','nurse']
def run(f,*a):
    c=[bpy.app.binary_path,'-b','--python-exit-code','1','-P',HERE+f,'--',*a] if bpy.app.binary_path else [sys.executable,HERE+f,*a]
    t=time.time();r=subprocess.run(c,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,errors='replace');open(WORK+f+'.log','w',encoding='utf-8').write(r.stdout)
    if r.returncode or 'Traceback' in r.stdout:print(r.stdout[-2500:]);sys.exit('FAILED in '+f)
    print([l for l in r.stdout.splitlines() if l.startswith('Rendering on')][:1],f,'finished in',round(time.time()-t),'s',flush=True)
def pack(a,b):
    r=subprocess.run([shutil.which('npx') or 'npx','--yes','@gltf-transform/cli@4.5.1','meshopt',WORK+a,ASSETS+b,'--level','medium'],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,errors='replace')
    if r.returncode:print(r.stdout[-1500:]);sys.exit('Could not compress '+a)
for w in what:
    if w=='scene':run('scene.py')
    elif w=='walls':run('walls.py');run('lightmaps.py')
    elif w=='props':run('props.py');pack('level_raw.glb','level.glb')
    elif w=='nurse':run('nurse_anim.py');pack('nurse_raw.glb','nurse.glb')
    else:sys.exit('Unknown part: '+w)
print('MAKE DONE',', '.join(what))
