"""Shrinks hand.glb from hands.py for the web: small number types, same shape. python3 hands_pack.py in.glb out.glb"""
import sys,json,struct,numpy as np
b=open(sys.argv[1],'rb').read();n=struct.unpack('<I',b[12:16])[0];g=json.loads(b[20:20+n]);bin_=b[28+n:]
CT={5121:'u1',5123:'<u2',5125:'<u4',5126:'<f4'};NC={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}
def rd(i):
    a=g['accessors'][i];v=g['bufferViews'][a['bufferView']];o=v.get('byteOffset',0)+a.get('byteOffset',0);c=NC[a['type']];d=np.frombuffer(bin_,CT[a['componentType']],a['count']*c,o).reshape(-1,c)
    return d.astype('f4')/{5121:255,5123:65535}[a['componentType']] if a.get('normalized') else d
out=bytearray();V=[];A=[]
def put(d,ct,typ,norm=False,mm=False,tgt=None):
    while len(out)%4:out.append(0)
    v={'buffer':0,'byteOffset':len(out),'byteLength':d.nbytes}
    if tgt:v['target']=tgt
    if tgt==34962:v['byteStride']=d.nbytes//len(d)
    V.append(v);out.extend(d.tobytes());a={'bufferView':len(V)-1,'componentType':ct,'count':len(d),'type':typ}
    if norm:a['normalized']=True
    if mm:a['min'],a['max']=[float(x) for x in d.min(0)],[float(x) for x in d.max(0)]
    A.append(a);return len(A)-1
p=g['meshes'][0]['primitives'][0];at=p['attributes'];pad=lambda d,k:np.concatenate([d,np.zeros((len(d),k),d.dtype)],1)
w=rd(at['WEIGHTS_0']);w=w/w.sum(1,keepdims=True);q=np.round(w*255).astype(int);q[np.arange(len(q)),q.argmax(1)]+=255-q.sum(1)
na={'POSITION':put(rd(at['POSITION']).astype('<f4'),5126,'VEC3',mm=True,tgt=34962),'NORMAL':put(pad(np.round(rd(at['NORMAL'])*127).astype('i1'),1),5120,'VEC3',True,tgt=34962),
 'TEXCOORD_0':put(np.round(np.clip(rd(at['TEXCOORD_0']),0,1)*65535).astype('<u2'),5123,'VEC2',True,tgt=34962),'JOINTS_0':put(rd(at['JOINTS_0']).astype('u1'),5121,'VEC4',tgt=34962),'WEIGHTS_0':put(q.astype('u1'),5121,'VEC4',True,tgt=34962)}
ix=put(rd(p['indices']).astype('<u2'),5123,'SCALAR',tgt=34963);p['attributes']=na;p['indices']=ix
g['skins'][0]['inverseBindMatrices']=put(rd(g['skins'][0]['inverseBindMatrices']).astype('<f4'),5126,'MAT4')
while len(out)%4:out.append(0)
g['accessors'],g['bufferViews'],g['buffers']=A,V,[{'byteLength':len(out)}];g['extensionsUsed']=['KHR_mesh_quantization'];g['extensionsRequired']=['KHR_mesh_quantization']
j=json.dumps(g,separators=(',',':')).encode();j+=b' '*(-len(j)%4)
open(sys.argv[2],'wb').write(struct.pack('<III',0x46546c67,2,28+len(j)+len(out))+struct.pack('<II',len(j),0x4e4f534a)+j+struct.pack('<II',len(out),0x004e4942)+out)
print('vertices',A[na['POSITION']]['count'],'triangles',A[ix]['count']//3,'bytes',28+len(j)+len(out),[x['name'] for x in g['nodes']][:40])
