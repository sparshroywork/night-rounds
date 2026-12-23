# One-time setup: blender -b -P tools/blender/setup.py
import os,sys;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from kit import *
import bpy,json,shutil,subprocess,urllib.request,concurrent.futures as cf
print('Blender',bpy.app.version_string,'(built and tested with 5.3; 4.2 or newer should work)')
g=gpu();print('Graphics card:',g[0]+', '+', '.join(g[1]) if g else 'none Blender can use, so it will render on the processor')
os.makedirs(WORK+'src/tex',exist_ok=True)
def get(u):return urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'asset-fetch'}),timeout=60).read()
def D(u,p):
    p=os.path.abspath(p)
    if not p.startswith(os.path.abspath(WORK)+os.sep):raise ValueError('refusing path '+p)
    if os.path.exists(p):return
    os.makedirs(os.path.dirname(p),exist_ok=True);d=get(u);open(p+'.part','wb').write(d);os.replace(p+'.part',p)
def J(n):return json.loads(get('https://api.polyhaven.com/files/'+n))
def tex(n):
    f=J(n)
    for k,s in(('Diffuse','d'),('nor_gl','n'),('Rough','r')):
        if k in f:D(f[k]['1k']['jpg']['url'],WORK+f'src/tex/{n}_{s}.jpg')
def mod(n):
    f=J(n)['gltf']['1k']['gltf'];D(f['url'],WORK+f'src/mod/{n}/{n}.gltf')
    for k,v in f['include'].items():D(v['url'],WORK+f'src/mod/{n}/{k}')
T='long_white_tiles peeling_painted_wall worn_plaster_wall ceiling_interior green_metal_rust checkered_pavement_tiles'.split()
M='''old_bed_frame mounted_fluorescent_lights metal_office_desk vintage_telephone_wall_clock industrial_caged_sconce caged_hanging_light desk_lamp_arm_01 vintage_oil_lamp
SchoolChair_01 WetFloorSign_01 binder_notebook bleach_bottle cardboard_box_01 korean_fire_extinguisher_01 medical_box metal_trash_can painted_wooden_cabinet_02 painted_wooden_nightstand
plastic_monobloc_chair_01 steel_frame_shelves_01 tool_cart trashbag vintage_crutches_01 vintage_suitcase wall_clock wheelchair_01 wooden_bookshelf_worn'''.split()
bad=[]
with cf.ThreadPoolExecutor(8) as ex:
    fs={ex.submit(tex,t):t for t in T}|{ex.submit(mod,m):m for m in M}|{ex.submit(D,'https://opengameart.org/sites/default/files/oldlady-v2.blend',WORK+'src/oldlady-v2.blend'):'nurse source'}
    for f in cf.as_completed(fs):
        try:f.result()
        except Exception as e:bad.append(fs[f]);print('Could not download',fs[f],e)
try:import PIL
except ImportError:
    py=sys.executable if not bpy.app.binary_path else next((p for p in(os.path.join(sys.prefix,'bin',x) for x in('python.exe','python3','python3.13','python3.12','python3.11','python')) if os.path.exists(p)),sys.executable)
    subprocess.run([py,'-m','pip','install','--quiet','--target',WORK+'py','pillow'],check=True);sys.path.append(WORK+'py')
from PIL import Image;import numpy as np
if not bad:
    # hospital-green paint made from the cracked wall
    a=np.asarray(Image.open(WORK+'src/tex/peeling_painted_wall_d.jpg').convert('RGB')).astype('f4')/255;l=(a*[.3,.59,.11]).sum(-1);p=np.clip((a[...,0]-a[...,1]-.03)*7,0,1)[...,None]
    c=np.array([.40,.52,.44])*(l[...,None]/.52)**1.15;Image.fromarray((np.clip(c*p+a*(1-p)*.8,0,1)*255).astype('u1')).save(WORK+'src/tex/mint_wall_d.jpg',quality=92)
    for k in'nr':shutil.copy(WORK+f'src/tex/peeling_painted_wall_{k}.jpg',WORK+f'src/tex/mint_wall_{k}.jpg')
print('Node.js:',shutil.which('node') or 'missing, install it from https://nodejs.org')
print('SETUP READY' if not bad else 'NOT READY, run this again. Missing: '+', '.join(bad))
