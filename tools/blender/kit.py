# Shared by every script here. Works in Blender (blender -b -P x.py -- args) and with the bpy module (python x.py args).
import os,sys
HERE=os.path.dirname(os.path.abspath(__file__))+os.sep
WORK=HERE+'work'+os.sep                      # downloads and in-between files, not in git
ASSETS=os.path.abspath(HERE+'../../next/assets')+os.sep
ARGS=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [a for a in sys.argv[1:] if not a.startswith('-')]
if os.path.isdir(WORK+'py'):sys.path.append(WORK+'py')
def gpu():
    """switch Cycles to the graphics card; returns (backend, names) or None when there is none it can use"""
    import bpy
    try:
        if 'cycles' not in bpy.context.preferences.addons:bpy.ops.preferences.addon_enable(module='cycles')
        p=bpy.context.preferences.addons['cycles'].preferences
    except Exception:return None
    for t in('OPTIX','CUDA','HIP','METAL','ONEAPI'):
        try:p.compute_device_type=t;p.refresh_devices()
        except Exception:continue
        d=[x for x in p.devices if x.type==t]
        if d:
            for x in p.devices:x.use=x.type==t
            return t,[x.name for x in d]
    return None
def use_gpu(scene):
    g=None if os.environ.get('NR_CPU') else gpu();scene.cycles.device='GPU' if g else 'CPU';print('Rendering on',', '.join(g[1]) if g else 'the processor',flush=True)
