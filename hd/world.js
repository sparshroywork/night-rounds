/* Night Rounds, picture. Loads the hospital built in Blender (tools/blender/hospital.py), lights it from three baked
   light groups (A always on, B red emergency, C cold tubes) and adds the torch, shadows, floor reflections and film look. */
import * as T from '../next/lib/three.nr.js';
export {T};
const HD='assets/hd/',SH=['floor','tile','paint','ceil','raw','trim'];
/* steady picture. 1: the torch is eased near the lamp glass, worked out at each lit point, so nothing close glares and nothing
   changes as you walk or turn (only while decay is below .88: the title and capture scenes light her their own way).
   3: at the rim of a thin triangle a pixel could be shaded from a point outside it, giving a value hundreds of times too bright for
   one frame, which the glow pass then blew up into a flash; 'centroid' keeps every reading inside the triangle (see also lit limit below).
   2: soft shadow edges from a fixed pattern; three's own uses noise stuck to the screen, which crawls over every moving edge */
{const SC=T.ShaderChunk,sw=(k,a,b)=>{if(!SC[k].includes(a))console.warn('shader patch missed',k);SC[k]=SC[k].replace(a,b)};
 sw('lights_pars_begin','light.color *= getDistanceAttenuation( lightDistance, spotLight.distance, spotLight.decay );',`light.color *= getDistanceAttenuation( lightDistance, spotLight.distance, spotLight.decay );
  if(spotLight.decay<.88){float nn=.2+.8*clamp((lightDistance-.3)/4.6,0.,1.);
   #ifdef NR_HER
    nn=min(nn,.16+.84*clamp((lightDistance-.9)/5.5,0.,1.));
   #endif
   #ifdef NR_HAND
    nn=0.;/* the hand is behind the lamp it holds: it only gets what comes back from the room */
   #endif
   light.color*=nn;}`);
 // the player's own hands (hd/hands.js) are not lit by the soft spill at the camera: it would light them flat
 sw('lights_pars_begin','light.color *= getDistanceAttenuation( lightDistance, pointLight.distance, pointLight.decay );',`light.color *= getDistanceAttenuation( lightDistance, pointLight.distance, pointLight.decay );
   #ifdef NR_HAND
    if(pointLight.distance==5.)light.color*=.1;
   #endif`);
 for(const k of['color_pars_vertex','color_pars_fragment','normal_pars_vertex','normal_pars_fragment'])SC[k]=SC[k].replaceAll('varying vec','centroid varying vec');
 const a=SC.shadowmap_pars_fragment,i=a.indexOf('float phi = interleavedGradientNoise( gl_FragCoord.xy ) * PI2;'),j=a.indexOf(') * 0.2;',i);
 if(i<0||j<0)console.warn('shader patch missed shadows');else SC.shadowmap_pars_fragment=a.slice(0,i)+'shadow=0.;for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++)shadow+=texture(shadowMap,vec3(shadowCoord.xy+vec2(float(x),float(y))*radius,shadowCoord.z))*(x==0?2.:1.)*(y==0?2.:1.);shadow/=16.;'+a.slice(j+8)}
export const rnd=(a,b)=>a+Math.random()*(b-a);
export function canvasTex(w,h,draw,srgb=true){const c=document.createElement('canvas');c.width=w;c.height=h;draw(c.getContext('2d'),w,h);const t=new T.CanvasTexture(c);if(srgb)t.colorSpace=T.SRGBColorSpace;t.anisotropy=4;return t}
const glowT=canvasTex(128,128,g=>{const r=g.createRadialGradient(64,64,0,64,64,64);r.addColorStop(0,'rgba(255,255,255,1)');r.addColorStop(.18,'rgba(255,255,255,.42)');r.addColorStop(.5,'rgba(255,255,255,.09)');r.addColorStop(1,'rgba(255,255,255,0)');g.fillStyle=r;g.fillRect(0,0,128,128)});

export async function makeWorld({cv,coarse,S,C,R,ch,roomName,cellOf,progress}){
 const V={T,parts:[],lamps:[],q:coarse?1:2,ps:0};
 const man=new T.LoadingManager();
 /* files come from the loading screen (upgrade.html), which began them before this module arrived and counts their bytes; without it they are fetched here */
 const NL=window.NR_LOAD,step=k=>progress&&progress(k),grab=async u=>{if(NL)return new Response(await NL.blob(u)).arrayBuffer();const r=await fetch(u);if(!r.ok)throw new Error('missing '+u);return r.arrayBuffer()};
 const tl=new T.TextureLoader(man),gl=V.gl=new T.GLTFLoader(man);gl.setMeshoptDecoder(T.MeshoptDecoder);gl.loadAsync=async u=>gl.parseAsync(await grab(u),'');
 const tex=V.tex=(f,o={})=>(NL?NL.blob(HD+f).then(b=>URL.createObjectURL(b)):Promise.resolve(HD+f)).then(u=>new Promise((s,r)=>tl.load(u,t=>{if(NL)URL.revokeObjectURL(u);t.flipY=false;if(o.srgb)t.colorSpace=T.SRGBColorSpace;if(o.rep)t.wrapS=t.wrapT=T.RepeatWrapping;t.anisotropy=o.an||1;if(o.flat){t.generateMipmaps=false;t.minFilter=T.LinearFilter}Promise.race([t.image.decode?t.image.decode():0,new Promise(r=>setTimeout(r,300))]).catch(()=>{}).then(()=>s(t))},undefined,()=>r(new Error('missing '+f)))));
 {const SC=T.ShaderChunk,k='lights_fragment_begin',c='RE_Direct( directLight, geometryPosition';if(SC[k].includes(c)&&!SC[k].includes('any(greaterThan(directLight'))SC[k]=SC[k].replaceAll(c,'if(any(greaterThan(directLight.color,vec3(1e-6)))) '+c)}
 const ren=V.ren=new T.WebGLRenderer({canvas:cv,antialias:false/* the film look smooths edges itself; the canvas only ever gets one flat picture */,stencil:false,powerPreference:'high-performance'});
 ren.toneMapping=T.AgXToneMapping;ren.toneMappingExposure=2.6;ren.shadowMap.enabled=true;ren.shadowMap.type=T.PCFShadowMap;
 const zb=z=>{const k=Math.min(1,Math.max(0,(z+1)/2)),w=.05*70/(70-k*(70-.05));return Math.floor(w/3)};ren.setOpaqueSort((a,b)=>a.groupOrder-b.groupOrder||a.renderOrder-b.renderOrder||zb(a.z)-zb(b.z)||a.material.id-b.material.id||a.z-b.z||a.id-b.id);
 const scene=V.scene=new T.Scene();scene.background=new T.Color(0x010203);scene.fog=new T.FogExp2(0x030607,.034);
 const cam=V.camera=new T.PerspectiveCamera(72,1,.05,70);cam.rotation.order='YXZ';scene.add(cam);
 // if a light file does not arrive the rooms are plainly lit rather than broken
 const dim=()=>{const t=new T.DataTexture(new Uint8Array([46,48,50,255]),1,1);t.needsUpdate=true;return t};
 const[L,shell,props,pb_,la,lb,lc,...st]=await Promise.all([grab(HD+'layout.json').then(b=>JSON.parse(new TextDecoder().decode(b))),gl.loadAsync(HD+'shell.glb'),gl.loadAsync(HD+'props.glb'),grab(HD+'probes.bin').catch(()=>null),
  ...['a','b','c'].map(k=>tex('light_'+k+'.webp',{flat:1}).catch(()=>dim())),...SH.flatMap(n=>[tex('t_'+n+'_d.webp',{srgb:1,rep:1,an:8}),tex('t_'+n+'_n.webp',{rep:1,an:4}),tex('t_'+n+'_r.webp',{rep:1,an:4})])]);
 V.L=L;const H=L.H;step(.15);

 /* ---- baked light: shared uniforms and shader patches */
 const p=L.probe,np=p.nx*p.nz*p.ny*24,pb=pb_&&pb_.byteLength===np?pb_:new Uint8Array(np).fill(80).buffer,pt=new T.Data3DTexture(new Uint8Array(pb),p.nx,p.nz,p.ny*6);pt.format=T.RGBAFormat;pt.type=T.UnsignedByteType;pt.minFilter=pt.magFilter=T.LinearFilter;pt.unpackAlignment=1;pt.needsUpdate=true;
 // red and white light level of every 2 m cell, so each lamp can flicker on its own
 const fd=new Uint8Array(C*R*4).fill(255),ft=new T.DataTexture(fd,C,R);ft.minFilter=ft.magFilter=T.LinearFilter;ft.needsUpdate=true;
 const U=V.U={uPT:{value:pt},uFT:{value:ft},uLA:{value:la},uLB:{value:lb},uLC:{value:lc},uGain:{value:new T.Vector3(1,1,1)},uFill:{value:new T.Vector3()},uRT:{value:null},uRM:{value:new T.Matrix4()},uRK:{value:0},uTime:{value:0}};
 const f=(v)=>Number(v).toFixed(4),ys=p.ys,NY=p.ny*6;
 const COMMON=`uniform sampler2D uFT;uniform vec3 uGain,uFill;uniform highp sampler3D uPT;
  const vec3 nrS=vec3(${f(L.scale.A)},${f(L.scale.B)},${f(L.scale.C)});
  vec3 nrK(vec3 w){vec2 q=texture2D(uFT,w.xz/vec2(${f(C*S)},${f(R*S)})).rg;return vec3(1.,q)*uGain;}
  vec3 nrC(vec3 w,float slab){float y=w.y<${f(ys[1])}?(w.y-${f(ys[0])})/${f(ys[1]-ys[0])}:1.+(w.y-${f(ys[1])})/${f(ys[2]-ys[1])};
   return vec3((w.x-${f(p.x0)})/${f(p.step*p.nx)}+${f(.5/p.nx)},(w.z-${f(p.z0)})/${f(p.step*p.nz)}+${f(.5/p.nz)},(slab*${f(p.ny)}+clamp(y+.5,.5,${f(p.ny-.5)}))/${f(NY)});}
  vec4 nrP(vec3 w,float slab){return texture(uPT,nrC(w,slab));}\n`;
 const PROBE_V=`{vec4 nrW=vec4(transformed,1.);
  #ifdef USE_INSTANCING
   nrW=instanceMatrix*nrW;
  #endif
  nrW=modelMatrix*nrW;vec3 nrN=inverseTransformDirection(transformedNormal,viewMatrix);vNW=nrW.xyz;vec3 q=nrW.xyz+nrN*.22,k=nrK(q);
  vec3 a=nrP(q,0.).rgb,b=nrP(q,2.).rgb,c=nrP(q,4.).rgb;a*=a*nrS.x*k.x;b*=b*nrS.y*k.y;c*=c*nrS.z*k.z;vBk=a+b+c;
  float wa=dot(a,vec3(.333)),wb=dot(b,vec3(.333)),wc=dot(c,vec3(.333));
  vDr=((nrP(q,1.).xyz*2.-1.)*wa+(nrP(q,3.).xyz*2.-1.)*wb+(nrP(q,5.).xyz*2.-1.)*wc)/max(1e-5,wa+wb+wc);}`;
 const ENV=`
   bk+=uFill;irradiance+=bk*PI;
   #if defined(USE_ENVMAP)&&defined(RE_IndirectSpecular)
    radiance+=getIBLRadiance(geometryViewDir,geometryNormal,material.roughness)*min(dot(bk,vec3(.5))*5.+.03,1.5);
   #endif`;
 const patch=V.patch=(m,kind='probe',opt={})=>{
  const prev=m.onBeforeCompile&&Object.prototype.hasOwnProperty.call(m,'onBeforeCompile')?m.onBeforeCompile:null;
  m.onBeforeCompile=(s,r)=>{prev&&prev(s,r);Object.assign(s.uniforms,U);
   if(kind==='map'){
    s.vertexShader='attribute vec2 uv1;centroid varying vec2 vLU;centroid varying vec3 vNW;\n'+s.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nvLU=uv1;vNW=(modelMatrix*vec4(position,1.)).xyz;');
    s.fragmentShader='uniform sampler2D uLA,uLB,uLC;centroid varying vec2 vLU;centroid varying vec3 vNW;uniform sampler2D uRT;uniform mat4 uRM;uniform float uRK;\n'+COMMON+s.fragmentShader.replace('#include <lights_fragment_maps>',`
     vec3 k_=nrK(vNW),a_=texture2D(uLA,vLU).rgb,b_=texture2D(uLB,vLU).rgb,c_=texture2D(uLC,vLU).rgb;a_*=a_*nrS.x*k_.x;b_*=b_*nrS.y*k_.y;c_*=c_*nrS.z*k_.z;vec3 bk=a_+b_+c_;
     #ifndef NR_LOW
     {float wa=dot(a_,vec3(.333)),wb=dot(b_,vec3(.333)),wc=dot(c_,vec3(.333));vec3 dd=((nrP(vNW,1.).xyz*2.-1.)*wa+(nrP(vNW,3.).xyz*2.-1.)*wb+(nrP(vNW,5.).xyz*2.-1.)*wc)/max(1e-5,wa+wb+wc);
      dd=(viewMatrix*vec4(dd,0.)).xyz;bk*=clamp(1.+1.5*dot(geometryNormal-nonPerturbedNormal,dd),.25,2.2);}
     #endif`+ENV);
    // read the wall and floor pictures a little softer, so thin grout lines do not shimmer as you walk
    s.fragmentShader=s.fragmentShader.replace('#include <map_fragment>','diffuseColor*=texture2D(map,vMapUv,.6);').replace('#include <roughnessmap_fragment>','float roughnessFactor=roughness*texture2D(roughnessMap,vRoughnessMapUv,1.5).g;').replace('#include <normal_fragment_maps>',T.ShaderChunk.normal_fragment_maps.replaceAll('texture2D( normalMap, vNormalMapUv )','texture2D( normalMap, vNormalMapUv, 1.2 )'));
    if(opt.floor)s.fragmentShader=s.fragmentShader.replace('#include <opaque_fragment>',`
     #ifdef NR_REFL
     if(uRK>0.){{vec4 q=uRM*vec4(vNW,1.);vec2 ru=q.xy/q.w;vec3 wn=inverseTransformDirection(normal-nonPerturbedNormal,viewMatrix);ru+=wn.xz*min(.012,.03/max(.1,vViewPosition.z));
      float rf=max(roughnessFactor,.5),cs=saturate(dot(normalize(vViewPosition),nonPerturbedNormal)),fr=.035+.75*pow(max(0.,1.-cs),4.);
      float lo=1.+rf*4.2;/* a smooth 16-read blur of a finer level: one read of a coarse level swells and shrinks as the shine crosses its blocks */
      float l2=max(0.,lo-3.);vec2 st=2.*exp2(l2)/vec2(textureSize(uRT,0));vec3 rc=vec3(0.);for(int y=0;y<4;y++)for(int x=0;x<4;x++)rc+=textureLod(uRT,ru+(vec2(float(x),float(y))-1.5)*st,l2).rgb*((x==0||x==3)?1.:3.)*((y==0||y==3)?1.:3.);rc/=64.;outgoingLight+=min(rc,vec3(3.))*fr*uRK*smoothstep(1.,.25,rf);}}
     #endif
     #include <opaque_fragment>`);
   }else{
    s.vertexShader='centroid varying vec3 vBk,vDr,vNW;'+(opt.ao?'attribute vec4 aAO;centroid varying vec4 vAO;':'')+'\n'+COMMON+s.vertexShader.replace('#include <project_vertex>','#include <project_vertex>\n'+PROBE_V+(opt.ao?(opt.col?'vAO=vec4(aAO.rgb,1.);':'vAO=vec4(1.,1.,1.,aAO.r);'):''));
    s.fragmentShader='centroid varying vec3 vBk,vDr,vNW;'+(opt.ao?'centroid varying vec4 vAO;':'')+'\n'+COMMON+s.fragmentShader.replace('#include <lights_fragment_maps>',`
     vec3 bk=vBk;{vec3 ld=(viewMatrix*vec4(vDr,0.)).xyz;float dl=min(1.,length(ld));if(dl>.01){float h=max(0.,(dot(geometryNormal,ld/dl)+.25)/1.25);bk*=1.-dl+dl*3.2*h;}}`+(opt.ao?`bk*=vAO.a*vAO.a*.85+.15;reflectedLight.directDiffuse*=.55+.45*vAO.a;`:'')+ENV);
    if(opt.col)s.fragmentShader=s.fragmentShader.replace('#include <map_fragment>','#include <map_fragment>\ndiffuseColor.rgb*=vAO.rgb;');
    if(opt.emi)s.fragmentShader=s.fragmentShader.replace('#include <emissivemap_fragment>','#include <emissivemap_fragment>\n{vec2 q=texture2D(uFT,vNW.xz/vec2('+f(C*S)+','+f(R*S)+')).rg;totalEmissiveRadiance*='+(opt.emi==='B'?'q.x*uGain.y':opt.emi==='C'?'q.y*uGain.z':'1.')+';}');
   }
   s.vertexShader=s.vertexShader.replace('varying vec3 vViewPosition;','centroid varying vec3 vViewPosition;');s.fragmentShader=s.fragmentShader.replace('varying vec3 vViewPosition;','centroid varying vec3 vViewPosition;').replace('#include <opaque_fragment>','outgoingLight=clamp(outgoingLight,vec3(0.),vec3(4.));\n#include <opaque_fragment>');
   s.fragmentShader=s.fragmentShader.replace('#include <lights_physical_fragment>',`#include <lights_physical_fragment>
    {vec3 a=dFdx(normal),b=dFdy(normal);float v=min(.6*(dot(a,a)+dot(b,b)),.6),r=max(material.roughness,NR_MINR);material.roughness=min(1.,sqrt(sqrt(r*r*r*r+v)));}`).replace('#include <lights_fragment_end>',`#include <lights_fragment_end>
    reflectedLight.directSpecular=min(reflectedLight.directSpecular,vec3(.9));`).replace('NR_MINR',f(kind==='map'?.5:.3));
  };
  const pk=m.customProgramCacheKey&&Object.prototype.hasOwnProperty.call(m,'customProgramCacheKey')?m.customProgramCacheKey():'';
  m.customProgramCacheKey=()=>'nr3-'+kind+(opt.floor?'f':'')+(opt.ao?'a':'')+(opt.col?'c':'')+(opt.emi||'')+pk+(prev?String(prev).length:'');return m};

 /* ---- rooms */
 const shellM=[];scene.add(shell.scene);shell.scene.updateMatrixWorld(true);let floor=null;
 const byName=new Map();
 shell.scene.traverse(o=>{if(!o.isMesh)return;const n=o.material.name.split('.')[0],i=SH.indexOf(n);o.receiveShadow=true;o.castShadow=n!=='floor'&&n!=='ceil';o.matrixAutoUpdate=false;
  if(i<0){console.warn('surface',n);return}
  if(!byName.has(n)){const m=new T.MeshStandardMaterial({map:st[i*3],normalMap:st[i*3+1],roughnessMap:st[i*3+2],roughness:[.72,.62,1,1,1,.85][i],metalness:0,vertexColors:!!o.geometry.attributes.color});m.normalScale.setScalar([.45,.6,.9,.8,1,.8][i]);byName.set(n,patch(m,'map',{floor:n==='floor'}));shellM.push(m)}
  o.material=byName.get(n);if(n==='floor')floor=o});
 V.shellMats=shellM;
 /* the building comes as one mesh per surface: cut into 14 m blocks, so only what is in view is drawn and the nearest walls come first */
 const floors=[];{const list=[],v=new T.Vector3(),bs=14;shell.scene.traverse(o=>{if(o.isMesh&&o.geometry.index)list.push(o)});
  for(const o of list){const g=o.geometry,ix=g.index.array,ps=g.attributes.position,n=ps.count,wx=new Float32Array(n),wz=new Float32Array(n),lp=new Float32Array(n*3);for(let i=0;i<n;i++){v.fromBufferAttribute(ps,i);lp[i*3]=v.x;lp[i*3+1]=v.y;lp[i*3+2]=v.z;v.applyMatrix4(o.matrixWorld);wx[i]=v.x;wz[i]=v.z}
   const by=new Map();for(let i=0;i<ix.length;i+=3){const a=ix[i],b=ix[i+1],c=ix[i+2],k=Math.floor((wx[a]+wx[b]+wx[c])/3/bs)*100+Math.floor((wz[a]+wz[b]+wz[c])/3/bs);let q=by.get(k);if(!q)by.set(k,q=[]);q.push(a,b,c)}
   for(const q of by.values()){const h=new T.BufferGeometry();for(const k in g.attributes)h.setAttribute(k,g.attributes[k]);h.setIndex(new T.BufferAttribute(new ix.constructor(q),1));const bx=h.boundingBox=new T.Box3();for(const i of q)bx.expandByPoint(v.set(lp[i*3],lp[i*3+1],lp[i*3+2]));h.boundingSphere=bx.getBoundingSphere(new T.Sphere());
    const m=new T.Mesh(h,o.material);m.name=o.name;m.castShadow=o.castShadow;m.receiveShadow=true;m.matrixAutoUpdate=false;m.matrix.copy(o.matrix);o.parent.add(m);if(o===floor)floors.push(m)}
   o.removeFromParent()}
  shell.scene.updateMatrixWorld(true)}

 /* ---- furniture: one instanced mesh per model part and zone, moving parts on their own */
 const zoneOf=(x,z)=>{const c=Math.max(0,Math.min(C-1,cellOf(x))),r=Math.max(0,Math.min(R-1,cellOf(z))),n=roomName(c,r);return /corridor/i.test(n)?n+Math.min(2,Math.floor(c/11)):n};
 const zones=new Map(),zone=k=>zones.get(k)||(zones.set(k,{cells:[],objs:[]}),zones.get(k));
 for(let r=0;r<R;r++)for(let c=0;c<C;c++)if(!'#'.includes(ch(c,r)))zone(zoneOf(c*S+1,r*S+1)).cells.push([c,r]);
 const mats=new Map(),NOSH=/^(bag|tube|redglass|bulb|paper|bluemark|rug)$|glass|fluorescent|clock|notice|binder|clipboard|telephone/i;
 const conv=(mt,col)=>{const mk=mt.name+(col?'|c':'');if(mats.has(mk))return mats.get(mk);const n=mt.name.split('.')[0],m=new T.MeshStandardMaterial();T.MeshStandardMaterial.prototype.copy.call(m,mt);m.name=n;m.vertexColors=false;m.envMapIntensity=1;let emi='';
  if(/glass/i.test(n)&&n!=='redglass'){m.transparent=true;m.opacity=/fluorescent/.test(n)?.9:.28;m.depthWrite=false;m.roughness=.15;m.forceSinglePass=true}
  if(n==='bag'){m.transparent=true;m.opacity=.55}
  if(/curtain|blanket|linen|paper|bag$/.test(n))m.side=T.DoubleSide;if(m.metalness>.65)m.metalness=.65;
  if(n==='bluemark'){m.color.set(0x8f8b7c);m.emissive.set(0);m.map=null;m.roughness=.9}
  if(/fluorescent/.test(n)){emi='C';if(m.emissiveMap||/glass/.test(n)){m.emissive.setRGB(.86,1,.93);m.emissiveIntensity=2.4}}
  if(n==='tube'){emi='C';m.emissive.setRGB(.86,1,.93);m.emissiveIntensity=3}
  if(n==='redglass'){emi='B';m.emissive.setRGB(1,.05,.025);m.emissiveIntensity=3.2}
  for(const t of[m.map,m.normalMap,m.roughnessMap])if(t)t.anisotropy=4;
  mats.set(mk,patch(m,'probe',{ao:true,emi,col}));return m};
 props.scene.updateMatrixWorld(true);const MD=V.models=new Map();
 props.scene.children.slice().forEach(e=>{if(!/^M_/.test(e.name))return;const n=e.name.slice(2),parts=[];e.traverse(o=>{if(!o.isMesh)return;const g=o.geometry;
   if(g.attributes.color){g.setAttribute('aAO',g.attributes.color);g.deleteAttribute('color')}else{g.setAttribute('aAO',new T.BufferAttribute(new Float32Array(g.attributes.position.count*4).fill(1),4))}
   // three splits a mesh with several materials into primitives; the owner tells us which named part it is
   let own=o;while(own.parent&&own.parent!==e)own=own.parent;const rel=new T.Matrix4().copy(e.matrixWorld).invert().multiply(o.matrixWorld);parts.push({g,m:conv(o.material,/^(books|bottles|rubble|rug)/.test(n)),rel,part:own.name.replace(n,'').replace(/^_/,'').replace(/\.\d+$/,''),piv:own.position.clone(),src:o})});MD.set(n,parts)});
 const e_=new T.Euler(),q_=new T.Quaternion(),MOVE=/^(locker_door|cabinet|nightstand|gate|shutter)$/,batches=new Map();
 const place=V.place=pl=>{const o={...pl};o.mat=new T.Matrix4().compose(new T.Vector3(pl.x,pl.y||0,pl.z),q_.setFromEuler(e_.set(0,pl.ry||0,pl.rz||0)),new T.Vector3((pl.s||1)*(pl.sx||1),pl.s||1,pl.s||1));
  const ps=MD.get(pl.m);if(!ps){console.warn('no model',pl.m);return null}
  const zk=pl.role==='gate'||pl.role==='shutter'?'*':zoneOf(pl.x+Math.sin(pl.ry||0)*.45,pl.z+Math.cos(pl.ry||0)*.45);o.zone=zk;
  if(MOVE.test(pl.role||'')){const g=new T.Group();g.applyMatrix4(o.mat);o.node=g;o.sub={};
   for(const q of ps){let host=g;if(q.part){host=o.sub[q.part];if(!host){host=o.sub[q.part]=new T.Group();host.position.copy(q.piv);host.userData.base=q.piv.clone();g.add(host)}}
    const m=new T.Mesh(q.g,q.m);const rel=q.rel.clone();if(q.part)rel.premultiply(new T.Matrix4().makeTranslation(-q.piv.x,-q.piv.y,-q.piv.z));m.applyMatrix4(rel);m.castShadow=!NOSH.test(q.m.name);m.receiveShadow=true;host.add(m)}
   scene.add(g);if(zk!=='*')zone(zk).objs.push(g)}
  else ps.forEach((q,i)=>{const neg=o.mat.determinant()<0,k=pl.m+'|'+i+'|'+zk+'|'+neg;(batches.get(k)||(batches.set(k,{q,zk,neg,ms:[]}),batches.get(k))).ms.push(new T.Matrix4().multiplyMatrices(o.mat,q.rel))});
  V.parts.push(o);return o};
 L.place.forEach(place);
 const flip=new T.Matrix4().makeScale(-1,1,1);
 for(const b of batches.values()){const im=new T.InstancedMesh(b.q.g,b.q.m,b.ms.length);b.ms.forEach((m,i)=>im.setMatrixAt(i,b.neg?new T.Matrix4().multiplyMatrices(flip,m):m));if(b.neg)im.scale.x=-1;im.updateMatrix();im.matrixAutoUpdate=false;im.castShadow=!NOSH.test(b.q.m.name);im.receiveShadow=true;im.computeBoundingSphere();scene.add(im);if(b.zk!=='*')zone(b.zk).objs.push(im)}
 V.find=(role,c,r)=>V.parts.filter(o=>o.role===role&&(c===undefined||o.c===c&&o.r===r));
 /* footprint of a placed model on the floor, and the height of whatever is under a point */
 const v3=new T.Vector3();
 V.box=(o,yMax=1.6)=>{const b={x0:1e9,x1:-1e9,z0:1e9,z1:-1e9};for(const q of MD.get(o.m)||[]){const m=new T.Matrix4().multiplyMatrices(o.mat,q.rel),a=q.g.attributes.position;for(let i=0;i<a.count;i++){v3.fromBufferAttribute(a,i).applyMatrix4(m);if(v3.y>yMax)continue;if(v3.x<b.x0)b.x0=v3.x;if(v3.x>b.x1)b.x1=v3.x;if(v3.z<b.z0)b.z0=v3.z;if(v3.z>b.z1)b.z1=v3.z}}return b.x1<b.x0?null:b};
 const RC=new T.Raycaster(),tmp=new T.Mesh(),dn=new T.Vector3(0,-1,0);
 V.surfaceY=(x,z)=>{let y=0;RC.set(new T.Vector3(x,1.75,z),dn);RC.far=1.8;for(const o of V.parts){if(Math.hypot(o.x-x,o.z-z)>1.7||/curtain|locker|lamp|tube|gate|shutter/.test(o.role+o.m))continue;for(const q of MD.get(o.m)){if(q.m.transparent)continue;tmp.geometry=q.g;tmp.material=q.m;tmp.matrixWorld.multiplyMatrices(o.mat,q.rel);const h=[];tmp.raycast(RC,h);for(const i of h)y=Math.max(y,i.point.y)}}return y};
 V.props=MD;

 /* ---- only draw rooms the camera can see into */
 const op=(c,r)=>!'#LX'.includes(ch(c,r));let lx=1e9,lz=1e9;
 const ray=(ax,az,bx,bz)=>{const dx=bx-ax,dz=bz-az,n=Math.ceil(Math.hypot(dx,dz)/.3);for(let i=1;i<n;i++)if(!op(cellOf(ax+dx*i/n),cellOf(az+dz*i/n)))return false;return true};
 V.cull=()=>{const x=cam.position.x,z=cam.position.z;if(Math.hypot(x-lx,z-lz)<.2)return;lx=x;lz=z;const me=zoneOf(x,z);
  for(const[k,o]of zones){let on=k===me;if(!on)for(const[c,r]of o.cells){const X=c*S+1,Z=r*S+1;if(ray(x,z,X-.95,Z-.95)||ray(x,z,X+.95,Z-.95)||ray(x,z,X-.95,Z+.95)||ray(x,z,X+.95,Z+.95)){on=true;break}}
   if(on!==o.on){o.on=on;for(const m of o.objs)m.visible=on}}};

 /* could something about a metre wide at x,z be in the picture? Used for Agnes: she is by far the heaviest thing here, and is mostly out of sight */
 const SPOTS=[[0,0],[.9,0],[-.9,0],[0,.9],[0,-.9],[.65,.65],[-.65,.65],[.65,-.65],[-.65,-.65]],clear=(ax,az,bx,bz)=>{/* only walls block the view: gates and the shutter have gaps */const dx=bx-ax,dz=bz-az,n=Math.ceil(Math.hypot(dx,dz)/.2);for(let i=1;i<n;i++)if(ch(cellOf(ax+dx*i/n),cellOf(az+dz*i/n))==='#')return false;return true};
 V.sees=(x,z)=>{const dx=x-cam.position.x,dz=z-cam.position.z,d=Math.hypot(dx,dz);if(d<4)return true;let on=false;for(const[a,b]of SPOTS){const q=zones.get(zoneOf(x+a,z+b));if(!q||q.on!==false||clear(cam.position.x,cam.position.z,x+a,z+b)){on=true;break}}if(!on)return false;
  if(Math.abs(cam.rotation.x)>.6)return true;const hf=Math.atan(Math.tan(cam.fov*Math.PI/360)*cam.aspect);let a=Math.atan2(-dx,-dz)-cam.rotation.y;a=Math.abs(Math.atan2(Math.sin(a),Math.cos(a)));return a<hf+Math.asin(Math.min(1,2.2/d))+.12};V.her=null;

 /* ---- lamps: every one has its own level, written into the cell texture */
 const halo=V.halo=(x,y,z,s,c,o=.5)=>{const m=new T.Sprite(new T.SpriteMaterial({map:glowT,color:c,blending:T.AdditiveBlending,depthWrite:false,transparent:true,opacity:o,fog:true}));m.position.set(x,y,z);m.scale.setScalar(s);m.userData.o=o;scene.add(m);return m};
 // a tube hangs just under the ceiling: its glow fades out before the ceiling can slice it
 const soft=m=>{m.onBeforeCompile=s=>{s.vertexShader='varying float vHy;\n'+s.vertexShader.replace('#include <fog_vertex>','#include <fog_vertex>\nvHy=cameraPosition.y+dot(viewMatrix[1].xyz,mvPosition.xyz);');s.fragmentShader='varying float vHy;\n'+s.fragmentShader.replace('#include <opaque_fragment>','diffuseColor.a*=1.-smoothstep('+f(H-.55)+','+f(H-.02)+',vHy);\n#include <opaque_fragment>')};m.customProgramCacheKey=()=>'nrhalo'};
 const HC={tube:[2.6,0xbfffe6,.30],red:[1.5,0xff2414,.42],desk:[.8,0xff9c4a,.4],oil:[.9,0xff8a35,.45],bulb:[1.2,0xffa050,.42],exit:[1.1,0x30ff80,.09]};
 L.lamps.forEach((l,i)=>{const[s,c,o]=HC[l.kind]||HC.bulb;const h=halo(l.x,l.y-(l.kind==='tube'?.32:0),l.z,s,c,coarse?o*.65:o);if(l.kind==='tube')soft(h.material);V.lamps.push({...l,h,ph:i*2.37,lv:l.g==='C'?0:1,on:l.g!=='C',at:0,rm:roomName(cellOf(l.x),cellOf(l.z)),zk:zoneOf(l.x,l.z)})});
 const LB=V.lamps.filter(l=>l.g==='B'),LC=V.lamps.filter(l=>l.g==='C'),W=[];
 const weigh=(ls)=>{const out=[];for(let r=0;r<R;r++)for(let c=0;c<C;c++){const x=c*S+1,z=r*S+1,rm=roomName(c,r);let w=ls.map(l=>{const d=Math.hypot(l.x-x,l.z-z);return (l.rm===rm?1:.03)/(1+d*d*d*d*.02)});const s=w.reduce((a,b)=>a+b,0)||1;const top=w.map((v,i)=>[i,v/s]).filter(q=>q[1]>.03);out.push(top)}return out};
 const wB=weigh(LB),wC=weigh(LC);
 /* power: 0 off, 1 on. When it comes back the tubes strike one after another, away from the generator */
 let power=0;V.setPower=(on,anim,from)=>{const now=performance.now()/1000;power=on?1:0;V.lamps.forEach(l=>{if(l.g==='A')return;const d=from?Math.hypot(l.x-from.x,l.z-from.z):0;l.at=anim?now+.35+d*.055+rnd(0,.25):0;l.want=l.g==='C'?power:1-power})};V.setPower(false);
 V.onStrike=null;
 // every lamp burns steadily; the only movement is the second or so in which the tubes strike
 function lamps(t){let dirty=false;for(const l of V.lamps){if(l.g==='A'){l.lv=/oil/.test(l.kind)?.86:1;l.h.material.opacity=l.h.userData.o*l.lv;continue}
   if(t<l.at)continue;const was=l.on;l.on=!!l.want;if(l.on&&!was){l.st=l.at?t:0;if(l.at&&l.g==='C'&&V.onStrike)V.onStrike(l)}
   let v=0;if(l.on){if(l.g==='B')v=.84;else{const a=t-(l.st||0);if(l.st&&a<1.1)v=a<.08?.7:a<.3?0:a<.38?.9:a<.62?.08:a<.7?1:a<.8?.35:1;else v=l.dying?.8:1}}
   if(Math.abs(v-l.lv)>.012){l.lv=v;dirty=true}l.h.material.opacity=l.h.userData.o*l.lv}
  if(dirty||lamps.first!==1){lamps.first=1;for(let i=0;i<C*R;i++){let b=0,c=0;for(const[k,w]of wB[i])b+=LB[k].lv*w;for(const[k,w]of wC[i])c+=LC[k].lv*w;fd[i*4]=b*255;fd[i*4+1]=c*255}ft.needsUpdate=true}}
 V.level=()=>LC.reduce((a,l)=>a+l.lv,0)/Math.max(1,LC.length);

 /* ---- signs and posters */
 const worn=(g,w,h,a)=>{for(let i=0;i<w*h/260;i++){g.fillStyle=`rgba(${rnd(30,80)|0},${rnd(25,60)|0},${rnd(15,40)|0},${rnd(0,a)})`;g.beginPath();g.ellipse(rnd(0,w),rnd(0,h),rnd(.5,w*.03),rnd(.5,h*.05),rnd(0,3),0,7);g.fill()}const q=g.createLinearGradient(0,0,0,h);q.addColorStop(0,'rgba(0,0,0,.05)');q.addColorStop(1,'rgba(40,26,10,.35)');g.fillStyle=q;g.fillRect(0,0,w,h)};
 const fitText=(g,t,x,y,mw,s,face,wt=700)=>{do g.font=`${wt} ${s}px ${face}`;while(g.measureText(t).width>mw&&(s-=2)>8);g.fillText(t,x,y)};
 const drawSign={
  room:(g,w,h,s)=>{g.fillStyle='#d8d2bb';g.fillRect(0,0,w,h);g.strokeStyle='#27352e';g.lineWidth=h*.035;g.strokeRect(h*.07,h*.07,w-h*.14,h-h*.14);g.fillStyle='#1d2622';g.textAlign='center';g.textBaseline='middle';fitText(g,s.t.toUpperCase(),w/2,s.sub?h*.42:h*.53,w*.86,h*.42,'Georgia,serif');if(s.sub)fitText(g,s.sub,w/2,h*.76,w*.84,h*.17,'Archivo,Arial,sans-serif',600);worn(g,w,h,.16)},
  exit:(g,w,h,s)=>{g.fillStyle='#04351c';g.fillRect(0,0,w,h);g.strokeStyle='#39e487';g.lineWidth=h*.03;g.strokeRect(h*.04,h*.04,w-h*.08,h-h*.08);g.fillStyle='#d2ffe2';g.textAlign='center';g.textBaseline='middle';const t=s.t.toUpperCase(),k=t.length>9?t.indexOf(' '):-1,ls=k>0?[t.slice(0,k),t.slice(k+1)]:[t];ls.forEach((q,i)=>fitText(g,q,w/2,h*(ls.length>1?.29+i*.45:.54),w*.9,h*(ls.length>1?.44:.8),'Archivo,Arial,sans-serif',900))},
  way:(g,w,h,s)=>{g.fillStyle='#20302a';g.fillRect(0,0,w,h);g.fillStyle='#d9d3bd';g.textAlign='center';g.textBaseline='middle';const ls=s.t.split('|'),lh=h/(ls.length+.3);ls.forEach((t,i)=>fitText(g,t,w/2,lh*(i+.68),w*.88,lh*.56,'Archivo,Arial,sans-serif',700));worn(g,w,h,.2)},
  poster:(g,w,h,s)=>{g.fillStyle='#b8a987';g.fillRect(0,0,w,h);g.fillStyle='#5c1d18';g.fillRect(w*.07,h*.05,w*.86,h*.17);g.fillStyle='#e6dcc0';g.textAlign='center';g.textBaseline='middle';fitText(g,s.t.toUpperCase(),w/2,h*.137,w*.78,h*.10,'Georgia,serif');
   g.strokeStyle=g.fillStyle='#2b241b';g.lineWidth=w*.012;const cx=w/2,cy=h*.47,r=w*.15;g.beginPath();g.arc(cx,cy-r*.5,r,0,7);g.fill();g.beginPath();g.moveTo(cx-r*2,cy+r*2.1);g.quadraticCurveTo(cx-r*1.7,cy+r*.5,cx,cy+r*.5);g.quadraticCurveTo(cx+r*1.7,cy+r*.5,cx+r*2,cy+r*2.1);g.fill();g.fillStyle='#e6dcc0';g.beginPath();g.moveTo(cx-r*1.05,cy-r*1.05);g.lineTo(cx-r*.85,cy-r*1.85);g.lineTo(cx+r*.85,cy-r*1.85);g.lineTo(cx+r*1.05,cy-r*1.05);g.fill();g.fillStyle='#8a1f1a';g.fillRect(cx-r*.08,cy-r*1.75,r*.16,r*.55);g.fillRect(cx-r*.28,cy-r*1.55,r*.56,r*.16);
   g.fillStyle='#2b241b';if(s.sub){const ws=s.sub.split(' ');let l='',ls=[];g.font=`600 ${w*.062}px Georgia,serif`;for(const q of ws){if(g.measureText(l+q).width>w*.8){ls.push(l.trim());l=''}l+=q+' '}ls.push(l.trim());ls.slice(0,4).forEach((t,i)=>g.fillText(t,cx,h*.77+i*w*.085))}worn(g,w,h,.3)}};
 const exitBox=patch(new T.MeshStandardMaterial({color:0x1b211e,roughness:.7}),'probe');
 (L.signs||[]).forEach(s=>{if(s.style==='exit')s={...s,w:s.t.length>9?1.3:.95,h:s.t.length>9?.46:.32};const px=s.style==='poster'?420:s.style==='exit'?640:512,cw=Math.round(px*Math.min(1,s.w/s.h>1?1:s.w/s.h)),chh=Math.round(cw*s.h/s.w),t=canvasTex(cw,chh,(g,w,h)=>(drawSign[s.style]||drawSign.room)(g,w,h,s));
  const lit=s.style==='exit',m=lit?new T.MeshBasicMaterial({map:t,color:new T.Color(.95,.95,.95)}):patch(new T.MeshStandardMaterial({map:t,roughness:s.style==='poster'?.95:.55}),'probe');
  const o=new T.Mesh(new T.PlaneGeometry(s.w,s.h),m);o.position.set(s.x,s.y,s.z);o.rotation.y=s.ry||0;o.translateZ(.006);o.receiveShadow=!lit;scene.add(o);if(lit){const b=new T.Mesh(new T.BoxGeometry(s.w+.03,s.h+.03,.08),exitBox);b.position.copy(o.position);b.rotation.y=o.rotation.y;b.translateZ(-.045);scene.add(b)}});

 /* ---- night outside the windows, moonbeams */
 const sky=canvasTex(512,512,(g,w,h)=>{const q=g.createLinearGradient(0,0,0,h);q.addColorStop(0,'#1c2c4a');q.addColorStop(1,'#33517a');g.fillStyle=q;g.fillRect(0,0,w,h);const m=g.createRadialGradient(350,120,4,350,120,170);m.addColorStop(0,'rgba(215,230,255,.9)');m.addColorStop(.09,'rgba(190,212,250,.55)');m.addColorStop(1,'rgba(120,160,220,0)');g.fillStyle=m;g.fillRect(0,0,w,h);g.strokeStyle='#04070c';g.lineCap='round';
  const br=(x,y,a,l,k)=>{if(k<.7)return;const X=x+Math.cos(a)*l,Y=y+Math.sin(a)*l;g.lineWidth=k;g.beginPath();g.moveTo(x,y);g.lineTo(X,Y);g.stroke();for(let i=0;i<3;i++)br(X,Y,a+rnd(-.7,.7),l*rnd(.62,.85),k*.6)};for(const x of[70,250,440])br(x,530,-1.57+rnd(-.2,.2),112,15)});
 const skyM=new T.MeshBasicMaterial({map:sky,fog:false,color:new T.Color(.55,.55,.55)}),md=new T.Vector3(...(L.moon||[-.3,-.62,.72])).normalize();
 const bm=V.beam=new T.ShaderMaterial({transparent:true,depthWrite:false,side:T.DoubleSide,blending:T.AdditiveBlending,uniforms:{t:U.uTime,k:{value:1}},vertexShader:'varying vec2 u;varying vec3 w,nn;void main(){u=uv;nn=normal;vec4 p=modelMatrix*vec4(position,1.);w=p.xyz;gl_Position=projectionMatrix*viewMatrix*p;}',fragmentShader:'varying vec2 u;varying vec3 w,nn;uniform float t,k;void main(){/* soft across its width, and gone when seen edge-on */float e=4.*u.x*(1.-u.x);e*=e*smoothstep(.08,.6,abs(dot(normalize(nn),normalize(w-cameraPosition))));float d=.7+.3*sin(w.x*3.+w.y*2.)*sin(w.z*2.6);float a=pow(max(0.,1.-u.y),1.35)*smoothstep(0.,.12,u.y+.04)*.040*d*smoothstep(.2,1.4,distance(w,cameraPosition))*exp(-distance(w,cameraPosition)*.05);gl_FragColor=vec4(vec3(.42,.62,1.)*a*k*e*1.1,1.);}'});
 (L.windows||[]).forEach(w=>{const o=new T.Mesh(new T.PlaneGeometry(w.w*2.2,(w.y1-w.y0)*2),skyM);o.position.set(w.x-w.nx*.7,(w.y0+w.y1)/2,w.z-w.nz*.7);o.rotation.y=Math.atan2(w.nx,w.nz);scene.add(o);
  const dn=md.x*w.nx+md.z*w.nz;if(dn<.35)return;const tx=-w.nz,tz=w.nx,v=[],uv=[],ix=[],len=Math.min(4.2,w.y0/-md.y*1.35),hw=w.w/2-.05;const quad=(a,b)=>{const k=v.length/3;for(const[s,y,q]of[[a[0],a[1],0],[b[0],b[1],0],[b[0],b[1],1],[a[0],a[1],1]]){v.push(w.x+tx*s+md.x*len*q,Math.max(.01,y+md.y*len*q),w.z+tz*s+md.z*len*q);uv.push(s===b[0]&&y===b[1]?1:0,q)}ix.push(k,k+1,k+2,k,k+2,k+3)};
  for(const s of[-hw*.6,0,hw*.6])quad([s,w.y0+.05],[s,w.y1-.05]);for(const y of[(w.y0*3+w.y1)/4,(w.y0+w.y1)/2,(w.y0+w.y1*3)/4])quad([-hw,y],[hw,y]);
  const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(v,3));g.setAttribute('uv',new T.Float32BufferAttribute(uv,2));g.setIndex(ix);g.computeVertexNormals();const b=new T.Mesh(g,bm);b.renderOrder=3;scene.add(b)});

 /* ---- live lights: torch with shadow and lens pattern, spill, her red glow, nearest pickup, dawn */
 const torch=V.torch=new T.SpotLight(0xffe6c0,16,26,.56,.75,.86);torch.castShadow=true;Object.assign(torch.shadow.camera,{near:.2,far:22});torch.shadow.bias=-.0012;torch.shadow.normalBias=.07;
 torch.map=canvasTex(256,256,g=>{g.fillStyle='#000';g.fillRect(0,0,256,256);const r=g.createRadialGradient(128,128,0,128,128,126);r.addColorStop(0,'#fff');r.addColorStop(.22,'#f3f0ea');r.addColorStop(.34,'#b9b4aa');r.addColorStop(.5,'#8f8b83');r.addColorStop(.62,'#a09b92');r.addColorStop(.70,'#6d6962');r.addColorStop(.9,'#2b2926');r.addColorStop(1,'#000');g.fillStyle=r;g.beginPath();g.arc(128,128,126,0,7);g.fill();g.globalAlpha=.022;for(let i=0;i<40;i++){g.strokeStyle=i%2?'#000':'#fff';g.lineWidth=rnd(1,4);g.beginPath();g.arc(128+rnd(-7,7),128+rnd(-7,7),rnd(16,112),rnd(0,6),rnd(0,6)+2);g.stroke()}});
 scene.add(torch,torch.target);const mk=(c,d)=>{const l=new T.PointLight(c,0,d,1.7);scene.add(l);return l};
 V.spill=mk(0xffe6c0,5);V.red=mk(0xff2a1a,6);V.item=mk(0xffa930,3.6);V.dawn=mk(0xbfd0e0,11);
 const td=new T.Vector3(0,0,-1),tw=new T.Vector3(),off=new T.Vector3();
 /* the beam trails a turn a little, as a hand would, and is otherwise still: it takes no part in the walking bob or head roll */
 const aq=new T.Quaternion(),ae=new T.Euler(0,0,0,'YXZ');
 V.aim=(dt,on,bob)=>{aq.setFromEuler(ae.set(cam.rotation.x,cam.rotation.y,0));tw.set(0,0,-1).applyQuaternion(aq);td.lerp(tw,1-Math.exp(-dt*22)).normalize();torch.position.copy(cam.position);if(bob)torch.position.sub(bob);V.spill.position.copy(torch.position).addScaledVector(td,.2);off.set(V.lampX??.20,-.20,.05).applyQuaternion(aq);torch.position.add(off);torch.target.position.copy(torch.position).addScaledVector(td,6);torch.target.updateMatrixWorld();torch.intensity=on;V.spill.intensity=on*.018};
 const n=1,dp=new Float32Array(n*3);for(let i=0;i<n*3;i++)dp[i]=Math.random()*6;const dg=new T.BufferGeometry();dg.setAttribute('position',new T.BufferAttribute(dp,3));
 const dust=V.dust=new T.Points(dg,new T.ShaderMaterial({transparent:true,depthWrite:false,blending:T.AdditiveBlending,uniforms:{t:U.uTime,o:{value:cam.position},tp:{value:torch.position},td:{value:td},on:{value:1},px:{value:1},k:{value:1}},vertexShader:`uniform float t,on,px;uniform vec3 o,tp,td;varying float a;void main(){vec3 p=position+vec3(sin(t*.11+position.y*4.)*.4,-t*.035,cos(t*.09+position.x*3.)*.4);p=o+mod(p-o,6.)-3.;vec3 d=p-tp;float r=length(d);float c=smoothstep(.87,.97,dot(d/r,td))*on*2.2/(1.+r*r*.6);a=c*smoothstep(.6,1.3,r);vec4 v=viewMatrix*vec4(p,1.);gl_Position=projectionMatrix*v;gl_PointSize=px*clamp((.5+fract(position.x*7.))*1.5/max(.4,-v.z),.55,1.3);}`,fragmentShader:'varying float a;uniform float k;void main(){float r=length(gl_PointCoord-.5);gl_FragColor=vec4(vec3(1.,.86,.66)*a*k*smoothstep(.5,.1,r),1.);}'}));dust.frustumCulled=false;dust.visible=false;

 /* ---- film look */
 let rt=null,bloom=null,mir=null;const vc=new T.PerspectiveCamera();vc.rotation.order='YXZ';
 const fs=new T.Mesh(new T.PlaneGeometry(2,2),new T.ShaderMaterial({depthTest:false,depthWrite:false,uniforms:{tD:{value:null},tB:{value:null},t:U.uTime,hurt:{value:0},ca:{value:1},asp:{value:1.7}},vertexShader:'varying vec2 u;void main(){u=uv;gl_Position=vec4(position.xy,0.,1.);}',
  fragmentShader:`varying vec2 u;uniform sampler2D tD,tB;uniform float t,hurt,ca,asp;float h(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
  void main(){vec2 d=u-.5;float r=dot(d,d);vec2 s=d*r*(.012+hurt*.05)*ca;vec3 c=vec3(texture2D(tD,u+s).r,texture2D(tD,u).g,texture2D(tD,u-s).b)+texture2D(tB,u).rgb;
   c*=mix(1.,smoothstep(.98,.22,length(d*vec2(min(asp,1.8)/1.6,1.))),.62);float l=dot(c,vec3(.3,.6,.1));c=mix(c,c*vec3(.86,1.02,1.06),smoothstep(.12,.0,l));c=mix(c,vec3(l)*vec3(1.5,.25,.2),hurt*.45);gl_FragColor=vec4(c,1.);
   #include <tonemapping_fragment>
   #include <colorspace_fragment>
   float g=h(u*vec2(917.,613.))-.5;gl_FragColor.rgb+=g*.010;}`}));fs.frustumCulled=false;const fsS=new T.Scene();fsS.add(fs);const oc=new T.OrthographicCamera(-1,1,1,-1,0,1);
 V.hurt=fs.material.uniforms.hurt;V.film=fs;/* the title page's break-ups (reveal.js) swap this material for a moment */
 /* one look for everyone. A slow device gets fewer pixels, a step at a time, and first loses the floor reflection; lamps, shadows and glow never change.
    [look, pixels per css pixel] */
 const STEPS=coarse?[[1,1.35],[1,1.05],[1,.8],[1,.62],[1,.48]]:[[2,1.75],[2,1.35],[1,1.35],[1,1.05],[1,.8],[1,.62],[1,.48]],MAXPX=4.4e6;
 let LV=[];const levels=()=>{const D=Math.min(devicePixelRatio||1,Math.sqrt(MAXPX/(innerWidth*innerHeight)));LV=[];for(const[q,s]of STEPS){const e=Math.min(D,s),l=LV[LV.length-1];if(!l||l[0]!==q||l[1]-e>.04)LV.push([q,e])}};
 V.lv=0;try{const g=ren.getContext(),x=g.getExtension('WEBGL_debug_renderer_info'),n=x?g.getParameter(x.UNMASKED_RENDERER_WEBGL):'';V.soft=/swiftshader|llvmpipe|software|basic render/i.test(n);if(V.soft)V.lv=9/* no graphics card: start with the fewest pixels */}catch(e){}V.setLv=n=>{V.lv=Math.max(0,n);V.resize()};
 /* the glow: same shape as before, worked out on a quarter of the width with half as wide a blur, and added in the film step rather than painted back over the big picture */
 const makeBloom=()=>{const b=new T.UnrealBloomPass(new T.Vector2(64,64),.42,.65,.6);[3,5,7,9,11].forEach((c,i)=>{b.separableBlurMaterials[i].dispose();b.separableBlurMaterials[i]=b._getSeparableBlurMaterial(c)});
  if(coarse){/* the glow is a fixed number of pixels wide, so on a small screen it spreads much further: narrower and weaker here */b.strength=.26;b.radius=.25}
  b.highPassUniforms.smoothWidth.value=.6/* glow comes in gradually, no popping at a hard limit */;b.highPassUniforms.px={value:new T.Vector2()};
  // four reads, each judged on its own, so a small bright thing does not flicker as it moves. On phones no single spark may flare the whole picture
  const hp=b.materialHighPassFilter;hp.uniforms=b.highPassUniforms;hp.fragmentShader=`uniform sampler2D tDiffuse;uniform vec2 px;uniform float luminosityThreshold,smoothWidth;varying vec2 vUv;
   vec3 g(vec2 o){vec3 c=clamp(texture2D(tDiffuse,vUv+o*px).rgb,0.,${coarse?'12.':'65504.'});return c*smoothstep(luminosityThreshold,luminosityThreshold+smoothWidth,luminance(c));}
   void main(){gl_FragColor=vec4((g(vec2(-1.,-1.))+g(vec2(1.,-1.))+g(vec2(-1.,1.))+g(vec2(1.,1.)))*.25,1.);}`;hp.needsUpdate=true;
  const q=b._fsQuad,pass=(r,m,to)=>{q.material=m;r.setRenderTarget(to);q.render(r)};
  b.go=(r,src)=>{const H=b.renderTargetsHorizontal,W=b.renderTargetsVertical,X=T.UnrealBloomPass.BlurDirectionX,Y=T.UnrealBloomPass.BlurDirectionY;b.highPassUniforms.tDiffuse.value=src;b.highPassUniforms.luminosityThreshold.value=b.threshold;pass(r,hp,b.renderTargetBright);let i=b.renderTargetBright;
   for(let k=0;k<b.nMips;k++){const m=b.separableBlurMaterials[k],u=m.uniforms;u.colorTexture.value=i.texture;u.direction.value=X;pass(r,m,H[k]);u.colorTexture.value=H[k].texture;u.direction.value=Y;pass(r,m,W[k]);i=W[k]}
   const c=b.compositeMaterial;c.uniforms.bloomStrength.value=b.strength;c.uniforms.bloomRadius.value=b.radius;pass(r,c,H[0]);r.setRenderTarget(null);return H[0].texture};return b};
 V.resize=()=>{const w=innerWidth,h=innerHeight;levels();V.lv=Math.min(V.lv,LV.length-1);const[q,dpr]=LV[V.lv];V.q=q;V.ps=V.lv;ren.setPixelRatio(dpr);ren.setSize(w,h,false);cam.aspect=w/h;cam.fov=cam.aspect>1.95?64:72;cam.updateProjectionMatrix();
  const W=Math.round(w*dpr),Hh=Math.round(h*dpr);fs.material.uniforms.asp.value=w/h;
  if(!rt){rt=V.rt=new T.WebGLRenderTarget(W,Hh,{type:T.HalfFloatType,samples:4,resolveDepthBuffer:false,storeMultisampledColorBuffer:false,storeMultisampledDepthBuffer:false});bloom=V.bloom=makeBloom()}
  const sm=V.soft?0:dpr<(coarse?1.2:.9)?2:4;if(rt.samples!==sm){rt.samples=sm;rt.dispose()}rt.setSize(W,Hh);
  /* the glow keeps its size whatever the picture size, so it looks the same at every step */
  {const k=(coarse?1.2:LV[0][1])/2;bloom.setSize(Math.round(w*k),Math.round(h*k));bloom.highPassUniforms.px.value.set(.5/Math.round(w*k),.5/Math.round(h*k))}
  const wantM=q>1;if(wantM){if(!mir)mir=new T.WebGLRenderTarget(1,1,{type:T.HalfFloatType,samples:4,resolveDepthBuffer:false,storeMultisampledColorBuffer:false,storeMultisampledDepthBuffer:false,generateMipmaps:true,minFilter:T.LinearMipmapLinearFilter,magFilter:T.LinearFilter});mir.setSize(Math.max(2,W>>2),Math.max(2,Hh>>2));U.uRT.value=mir.texture}
  U.uRK.value=wantM?1:0;dust.material.uniforms.px.value=dpr*2;bm.uniforms.k.value=1;dust.material.uniforms.k.value=.12;
  const k=wantM?2048:V.soft?512:1024;if(torch.shadow.mapSize.x!==k){torch.shadow.mapSize.set(k,k);if(torch.shadow.map){torch.shadow.map.dispose();torch.shadow.map=null}}
  document.body.classList.add('film')};
 {const fm=byName.get('floor');if(fm&&!coarse)fm.defines.NR_REFL=''}/* always built in on computers, so switching the reflection off needs no rebuild (which froze the game for a moment) */
 V.setQ=q=>{const i=LV.findIndex(l=>l[0]===q);if(i>=0)V.setLv(i)};
 const bias=new T.Matrix4().set(.5,0,0,.5,0,.5,0,.5,0,0,.5,.5,0,0,0,1);V.noMirror=[];
 V.render=()=>{V.cull();const g=V.her,gv=g&&g.o.visible;if(gv&&!V.sees(g.x(),g.z()))g.o.visible=false;
  ren.shadowMap.autoUpdate=torch.intensity>0;/* torch off: nothing to cast */
  if(V.q>1&&mir&&floors.length){vc.projectionMatrix.copy(cam.projectionMatrix);vc.projectionMatrixInverse.copy(cam.projectionMatrixInverse);vc.position.set(cam.position.x,-cam.position.y,cam.position.z);vc.rotation.set(-cam.rotation.x,cam.rotation.y,-cam.rotation.z);vc.updateMatrixWorld();U.uRM.value.copy(bias).multiply(vc.projectionMatrix).multiply(vc.matrixWorldInverse);
   const vis=V.noMirror.map(o=>o.visible);V.noMirror.forEach(o=>o.visible=false);for(const f of floors)f.visible=false;cam.children.forEach(o=>o.userData.v=o.visible);cam.children.forEach(o=>o.visible=false);
   ren.setRenderTarget(mir);ren.render(scene,vc);ren.setRenderTarget(null);
   V.noMirror.forEach((o,i)=>o.visible=vis[i]);for(const f of floors)f.visible=true;cam.children.forEach(o=>o.visible=o.userData.v);ren.shadowMap.autoUpdate=false}
  ren.setRenderTarget(rt);ren.clear();ren.render(scene,cam);const u=fs.material.uniforms;u.tB.value=bloom.go(ren,rt.texture);u.tD.value=rt.texture;ren.setRenderTarget(null);ren.render(fsS,oc);
  ren.shadowMap.autoUpdate=true;if(gv)g.o.visible=true};
 /* steady frame rate. Watches the time between pictures and steps the size down until it runs smoothly. If three steps change nothing, the pixels were not
    the problem (a phone saving battery holds 30 a second on purpose): the sharpness comes back. After a long smooth spell it tries one step up; if that turns out too much, it goes back and stays there */
 let sm_=[],sum=0,wait=1.2,fade=0,base=0,idle=0,from=-1,calm=0,tried=false,stop=false,up=0,grow=0;
 const change=n=>{wait=.5;sm_=[];sum=0;calm=0;V.setLv(n)};
 V.auto=dt=>{if(document.hidden||V.lockQ||dt>.5){wait=Math.max(wait,.6);sm_=[];sum=0;return}
  if(fade>0){/* the floor reflection fades out before it is switched off */fade=Math.max(0,fade-Math.min(dt,.05)*1.4);U.uRK.value=fade;if(!fade)change(V.fadeTo);return}
  if(grow>0){grow=Math.max(0,grow-dt/1.5);U.uRK.value=1-grow}if(up>0)up-=dt;
  if((wait-=dt)>0)return;sm_.push(dt);sum+=dt;if(sum<.8||sm_.length<12)return;
  sm_.sort((a,b)=>a-b);const n=Math.ceil(sm_.length*.85);let a=0;for(let i=0;i<n;i++)a+=sm_[i];a/=n;/* the odd hiccup does not count */sm_=[];sum=0;V.ms=a*1e3;
  if(base){/* did the last step help? */if(a>base*.92){if(++idle>=3&&a<1/26){stop=true;base=0;change(from);return}}else{idle=0;from=-1}base=0}
  if(a>1/50&&!stop&&V.lv<LV.length-1){calm=0;if(from<0)from=V.lv;base=a;if(up>0)tried=true;grow=0;const to=Math.min(LV.length-1,V.lv+(a>1/22?2:1));if(V.q>1&&LV[to][0]<2){fade=Math.max(.01,U.uRK.value);V.fadeTo=to}else change(to);return}
  if(a<1/55&&V.lv>0&&!stop&&!tried&&!V.soft){if((calm+=.8)>24){const q=V.q;up=15;change(V.lv-1);if(V.q>q){grow=1;U.uRK.value=0}}}else if(a>=1/55)calm=0};
 V.tick=(t)=>{U.uTime.value=t%1000;lamps(t)};
 /* reflections on metal and tiles: a small cube picture of the lit corridor */
 let blank=null;V.finish=(at=[21,1.6,17])=>{lamps(0);V.resize();const ct=new T.WebGLCubeRenderTarget(128,{type:T.HalfFloatType}),cc=new T.CubeCamera(.1,40,ct);cc.position.set(...at);const tm=ren.toneMapping;ren.toneMapping=T.NoToneMapping;const o=[...zones.values()].flatMap(z=>z.objs);o.forEach(m=>m.visible=true);if(blank)scene.environment=blank.texture;/* an empty reflection map, so the snapshot is taken with the game's own shaders and needs no set of its own */cc.update(ren,scene);ren.toneMapping=tm;const pm=new T.PMREMGenerator(ren);scene.environment=pm.fromCubemap(ct.texture).texture;scene.environmentIntensity=1.5;pm.dispose();ct.dispose();blank&&blank.dispose();blank=null;for(const z of zones.values())z.on=true;lx=1e9};
 /* before the first picture: every shader is built in the background, for the target it will really be drawn to, and the textures go to
    the graphics card a few at a time, so the page stays smooth while it waits. warm(1), before finish(), builds
    them with an empty reflection map of the same size standing in; finish() uses the same ones. warm() then checks nothing was missed */
 V.warm=async first=>{const breathe=()=>new Promise(r=>{const c=new MessageChannel();c.port1.onmessage=()=>{c.port1.close();r()};c.port2.postMessage(0)});let p;
  const build=(to,sc,c)=>{try{ren.setRenderTarget(to);return ren.compileAsync(sc,c)}catch(e){console.warn(e)}finally{ren.setRenderTarget(null)}};
  if(first){lamps(0);V.resize();const ct=new T.WebGLCubeRenderTarget(128,{type:T.HalfFloatType}),pm=new T.PMREMGenerator(ren);blank=pm.fromCubemap(ct.texture);pm.dispose();ct.dispose();await breathe();scene.environment=blank.texture;p=[build(rt,scene,cam)];scene.environment=null}
  else{p=[build(rt,scene,cam)];p.push(build(null,fsS,oc))}
  const seen=new Set();let t0=performance.now();
  const up=t=>{if(t&&t.isTexture&&!t.isRenderTargetTexture&&t.image&&t.version>0)seen.add(t)};
  if(first){scene.traverse(o=>{for(const m of[].concat(o.material||[]))for(const k in m)up(m[k])});[la,lb,lc,torch.map].forEach(up);for(const t of seen){ren.initTexture(t);if(performance.now()-t0>45){await breathe();t0=performance.now()}}}
  await Promise.all(p)};
 return V}
