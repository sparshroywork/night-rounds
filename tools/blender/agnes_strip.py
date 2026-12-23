"""python3 agnes_strip.py: assets/hd/nurse.glb = next/assets/nurse.glb without its clips (hd/agnes.js animates the skeleton itself)."""
import json,struct,os
R=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..')
b=open(R+'/next/assets/nurse.glb','rb').read()
n=struct.unpack('<I',b[12:16])[0]; j=json.loads(b[20:20+n]); o=20+n; bn=struct.unpack('<I',b[o:o+4])[0]; B=b[o+8:o+8+bn]
j.pop('animations',None)
used=set()
for m in j['meshes']:
    for p in m['primitives']:
        used.update(p['attributes'].values()); used.add(p['indices'])
        # vertex colours are unused by the game
        for k in [k for k in p['attributes'] if k.startswith('COLOR')]: used.discard(p['attributes'].pop(k))
for s in j['skins']: used.add(s['inverseBindMatrices'])
am={a:i for i,a in enumerate(sorted(used))}
acc=[j['accessors'][a] for a in sorted(used)]
bv=sorted({a['bufferView'] for a in acc}); bm={v:i for i,v in enumerate(bv)}
for a in acc: a['bufferView']=bm[a['bufferView']]
out=bytearray(); views=[]; fall=0
for v in bv:
    V=j['bufferViews'][v]; e=V.get('extensions',{}).get('EXT_meshopt_compression') or V.get('extensions',{}).get('KHR_meshopt_compression') or V
    st=e.get('byteOffset',0); d=B[st:st+e['byteLength']]
    while len(out)%8: out.append(0)
    e['byteOffset']=len(out); out+=d
    if e is not V: V['byteOffset']=fall; fall+=(V['byteLength']+7)//8*8
    views.append(V)
while len(out)%4: out.append(0)
j['accessors']=acc; j['bufferViews']=views
j['buffers'][0]['byteLength']=len(out)
if len(j['buffers'])>1: j['buffers'][1]['byteLength']=fall
for m in j['meshes']:
    for p in m['primitives']:
        p['attributes']={k:am[a] for k,a in p['attributes'].items()}; p['indices']=am[p['indices']]
for s in j['skins']: s['inverseBindMatrices']=am[s['inverseBindMatrices']]
J=json.dumps(j,separators=(',',':')).encode(); J+=b' '*(-len(J)%4)
f=b'glTF'+struct.pack('<II',2,28+len(J)+len(out))+struct.pack('<I',len(J))+b'JSON'+J+struct.pack('<I',len(out))+b'BIN\0'+bytes(out)
open(R+'/assets/hd/nurse.glb','wb').write(f); print(len(b),'->',len(f))
