# Smaller pictures for phones: assets/hd/m/ holds a lighter copy of the big files, picked by the loading script in the page on touch screens.
#   python3 tools/mobile/make.py        needs cwebp, dwebp, ffprobe. Prints the PHONE list for the page and the memory saved
import struct,json,subprocess as sp,os,re,sys,tempfile
from concurrent.futures import ThreadPoolExecutor as Pool
R=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../assets/hd/');O=R+'m/';os.makedirs(O,exist_ok=True)
def size(f):return tuple(map(int,sp.run(['ffprobe','-v','error','-show_entries','stream=width,height','-of','csv=p=0',f],capture_output=True,text=True).stdout.strip().split(',')[:2]))
def small(src,dst,w,h,q,exact=False):sp.run(['cwebp','-quiet','-m','6','-q',str(q),'-sharp_yuv','-alpha_q','90']+(['-exact'] if exact else [])+['-resize',str(w),str(h),src,'-o',dst],check=True)
mem=lambda w,h,m=4/3:w*h*4*m/1e6
KEEP=r'^(beauty|calm_(eye|lash)|face_(eye|mouth|r)|t_\w+_d|nurse_n|hair_cap)'# small already, not used on phones, or seen close
def one(f):
    w,h=size(R+f)
    if re.match(KEEP,f) or max(w,h)<=512:return f,0,(w,h),(w,h)
    k=2;light=f.startswith('light_');W,H=w//k,h//k;small(R+f,O+f,W,H,92 if light else 86,not light);return f,os.path.getsize(O+f),(w,h),(W,H)
fs=[f for f in sorted(os.listdir(R)) if f.endswith('.webp')];out={};a=b=0
for f,n,s,t in Pool(6).map(one,fs):
    if f.startswith('beauty'):continue
    m=1 if f.startswith('light_') else 4/3;a+=mem(*s,m);b+=mem(*t,m)
    if n:out[f]=n
# props.glb: the pictures inside it, colour at three quarters and the rest at half
d=open(R+'props.glb','rb').read();n=struct.unpack('<I',d[12:16])[0];j=json.loads(d[20:20+n]);bn=d[28+n:];bv=j['bufferViews'];img={i['bufferView']:i for i in j['images']};col=set()
for m in j['materials']:
    for t in(m.get('pbrMetallicRoughness',{}).get('baseColorTexture'),m.get('emissiveTexture')):
        if t:x=j['textures'][t['index']];col.add(x.get('source',x.get('extensions',{}).get('EXT_texture_webp',{}).get('source')))
T=tempfile.mkdtemp();new={};pa=pb=0
def pic(i):
    im=j['images'][i];v=bv[im['bufferView']];q=bn[v.get('byteOffset',0):][:v['byteLength']];s=f'{T}/{i}.webp';open(s,'wb').write(q);w,h=size(s);k=.75 if i in col else .5
    if max(w,h)<256:return im['bufferView'],q,(w,h),(w,h)
    W,H=max(4,round(w*k/4)*4),max(4,round(h*k/4)*4);small(s,s+'o',W,H,84);r=open(s+'o','rb').read();return im['bufferView'],r,(w,h),(W,H)
for v,q,s,t in Pool(6).map(pic,range(len(j['images']))):new[v]=q;pa+=mem(*s);pb+=mem(*t)
# rebuild the binary part: every view moves, packed ones (meshopt) through their extension
B=bytearray()
def put(q):
    while len(B)%8:B.append(0)
    o=len(B);B.extend(q);return o
fake=0
for i,v in enumerate(bv):
    e=v.get('extensions',{}).get('EXT_meshopt_compression') or v.get('extensions',{}).get('KHR_meshopt_compression')
    if i in new:v['byteOffset']=put(new[i]);v['byteLength']=len(new[i])
    elif e:assert e['buffer']==0;e['byteOffset']=put(bn[e.get('byteOffset',0):][:e['byteLength']])
    else:assert v['buffer']==0;v['byteOffset']=put(bn[v.get('byteOffset',0):][:v['byteLength']])
while len(B)%4:B.append(0)
j['buffers'][0]['byteLength']=len(B);h=json.dumps(j,separators=(',',':')).encode();h+=b' '*(-len(h)%4)
open(O+'props.glb','wb').write(struct.pack('<4sII',b'glTF',2,28+len(h)+len(B))+struct.pack('<I4s',len(h),b'JSON')+h+struct.pack('<I4s',len(B),b'BIN\0')+B);out['props.glb']=os.path.getsize(O+'props.glb')
print('textures MB %d > %d, in props %d > %d, download KB %d > %d'%(a,b,pa,pb,sum(os.path.getsize(R+f) for f in out)//1024,sum(out.values())//1024));print('PHONE='+json.dumps(out,separators=(',',':')))
