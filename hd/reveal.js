/* The title page's secret. Sister Agnes as she was: young, calm, beautiful. Then the picture breaks up and what she is now shows through.
     const reveal=makeReveal({T,V,agnes,S});await reveal.ready;   once, after loadAgnes, before the page is shown (it loads assets/hd/beauty_*)
     reveal.warm();                                                once, after V.finish(): compiles both faces so the first break-up does not stall
     reveal.update(dt,inMenu);                                     every frame, after agnes.update() and the title page's lights, before V.render()
     reveal.force('flick'|'double'|'hold'|'slow'|'calm'|'scary')   for tests; 'scary' and 'calm' stay until the next force or auto()
   Out of the menu everything of hers is hidden and update() returns at once: in play she costs nothing.
   Models and paint: 'new' is tools/blender/agnes_human.py (face and hair) and agnes_calm/make.sh (uniform, cap, export); 'old' is
   agnes_beauty.py (head) and agnes_beauty_dress.py (hair, cap, uniform).
   The new hair and wisps are made from "50s updo" by Elvaerwyn, CC BY; the body, skin, eyes and lashes are MakeHuman assets, CC0. */
import {bake as bake_} from './agnes-face.js';
import {CALM as POSE} from './agnes.js';
const bake=(...a)=>{const g=bake_(...a);if(!g.attributes.uv)g.deleteAttribute('uv');return g};
// which calm Agnes: 'new' (assets/hd/calm_*, a MakeHuman body) or 'old' (assets/hd/beauty_*). On this computer ?calm=old or ?calm=new overrides it
const CALM='new',LOCAL=/^(localhost|127\.0\.0\.1|\[::1\])$/.test(location.hostname),ASK=LOCAL&&new URLSearchParams(location.search).get('calm'),NEW=(ASK==='old'||ASK==='new'?ASK:CALM)==='new';
if(NEW)POSE.turn=.11;                                           // she is at her best a little off the camera, eyes to it
const EYZ=.1784,cl=(x,a=0,b=1)=>x<a?a:x>b?b:x,ss=(a,b,x)=>{x=cl((x-a)/(b-a));return x*x*(3-2*x)},mix=(a,b,k)=>a+(b-a)*k,R=Math.random,rnd=(a,b)=>a+R()*(b-a);

export function makeReveal({T,V,agnes,S}){
 const gl=V.gl,tex=V.tex,U={uRot:{value:0},uPup:{value:1},uT:{value:0}},still=matchMedia('(prefers-reduced-motion:reduce)');
 let B=null,on=false,shown='',warmed=false,q=null,held=false,wait=rnd(5,10),first=true,clock=0;
 const chain=(m,k,f)=>{const p=m.onBeforeCompile,c=m.customProgramCacheKey;m.onBeforeCompile=(s,r)=>{p&&p.call(m,s,r);Object.assign(s.uniforms,U);f(s)};m.customProgramCacheKey=()=>(c?c.call(m):'')+'|rv-'+k;return m};
 const rep=(s,a,b)=>{if(!s.fragmentShader.includes(a))console.warn('reveal: shader patch missed',a);s.fragmentShader=s.fragmentShader.replace(a,b)};

 /* ---- living skin: light goes in and comes out a little further on, redder */
 const SKIN=`#include <lights_physical_pars_fragment>
  vec3 rvN;
  void RE_Skin(const in IncidentLight L,const in vec3 gp,const in vec3 gn,const in vec3 gv,const in vec3 gc,const in PhysicalMaterial mt,inout ReflectedLight Rf){
   vec3 keep=Rf.directDiffuse;RE_Direct_Physical(L,gp,gn,gv,gc,mt,Rf);float a=dot(rvN,L.direction),b=dot(gn,L.direction);vec3 w=vec3(.34,.15,.10);
   vec3 d=clamp((vec3(mix(b,a,.75),mix(b,a,.45),mix(b,a,.3))+w)/(1.+w),0.,1.);d=d*d*(3.-2.*d)*.35+d*.65;
   Rf.directDiffuse=keep+L.color*BRDF_Lambert(mt.diffuseColor)*d*(1.-w*.32);}
  #undef RE_Direct
  #define RE_Direct RE_Skin`;
 const skinned=(m,k,extra)=>chain(m,k,s=>{rep(s,'#include <lights_physical_pars_fragment>',SKIN);rep(s,'#include <lights_physical_fragment>','#include <lights_physical_fragment>\nrvN=normalize(nonPerturbedNormal);');
   s.fragmentShader='uniform float uRot;\n'+s.fragmentShader;extra&&extra(s);
   rep(s,'#include <opaque_fragment>',`{float nv=clamp(dot(rvN,normalize(vViewPosition)),0.,1.);outgoingLight+=diffuseColor.rgb*vec3(.10,.035,.022)*pow(1.-nv,2.5)*min(1.,dot(outgoingLight,vec3(2.)));outgoingLight=max(vec3(0.),mix(vec3(dot(outgoingLight,vec3(.3,.6,.1))),outgoingLight,${NEW?'1.20':'1.10'}));}\n#include <opaque_fragment>`)});
 const std=o=>{const m=new T.MeshStandardMaterial({metalness:0,...o});return V.patch(m)||m};

 const unzip=async f=>{const u='assets/hd/'+f,NL=window.NR_LOAD;let b;if(NL)b=await NL.blob(u);else{const r=await fetch(u);if(!r.ok)throw Error('missing '+f);b=await r.blob()}return gl.parseAsync(await new Response(b.stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer(),'')};
 async function load(){
  const[h,b,d,n,r,e,hd,hn,la]=await Promise.all(NEW?[unzip('calm_head.bin'),unzip('calm_body.bin'),tex('calm_skin.webp',{srgb:true,an:8}),tex('calm_nr.webp',{an:4}),null,tex('calm_eye.webp',{srgb:true,an:4}),tex('calm_hair.webp',{srgb:true,an:8}),tex('calm_hairn.webp',{an:4}),tex('calm_lash.webp',{an:8})]:[unzip('beauty_head.bin'),unzip('beauty_body.bin'),tex('beauty_d.webp',{srgb:true,an:8}),tex('beauty_n.webp',{an:4}),tex('beauty_r.webp',{an:4}),tex('beauty_eye.webp',{srgb:true,an:4})]);
  const M=agnes.face.rest,Mi=M.clone().invert(),body=agnes.body,skel=body.skeleton,parts=[],get=(g,k)=>{const m=g.scene.getObjectByName(k);m.updateMatrix();return m};
  const head=new T.Group();head.name='agnes-calm-head';head.visible=false;agnes.mount.add(head);
  const cloth=[];
  const rig=(k,mat,geo,cast=true)=>{const o=new T.SkinnedMesh(geo,mat);o.name='calm-'+k;o.bind(skel,body.bindMatrix);o.bindMode=body.bindMode;o.position.copy(body.position);o.quaternion.copy(body.quaternion);o.scale.copy(body.scale);o.frustumCulled=false;o.castShadow=cast;o.receiveShadow=true;o.visible=false;body.parent.add(o);cloth.push(o);return o};
  const put=(k,mat,geo,cast=true)=>{const o=new T.Mesh(geo,mat);o.name='calm-'+k;o.frustumCulled=false;o.castShadow=cast;o.receiveShadow=true;head.add(o);return o};
  /* face and throat: the head's own bone, handing over to the neck under the collar */
  const bi=k=>skel.bones.findIndex(x=>x.name.replace(/[.-]/g,'')===k),H=bi('head'),N=bi('neck'),C=bi('chest1');
  const mSkin=skinned(std({name:'calm-skin',map:d,normalMap:n,roughnessMap:r,roughness:1,vertexColors:!NEW}),'skin'+(NEW?'2':''),s=>{
    if(NEW){rep(s,'#include <normal_fragment_maps>','{vec3 mN=texture2D(normalMap,vNormalMapUv).xyz;mN.xy=(mN.xy*2.-1.)*normalScale;mN.z=sqrt(max(.04,1.-dot(mN.xy,mN.xy)));normal=normalize(tbn*mN);}');rep(s,'#include <roughnessmap_fragment>','float roughnessFactor=clamp(texture2D(normalMap,vNormalMapUv).b*.95,.2,1.);')}
    // what is under it, coming up (uRot): sunken, bloodless, the sockets dark
    rep(s,'#include <map_fragment>',`#include <map_fragment>
     ${NEW?'{vec3 c_=diffuseColor.rgb;c_=mix(vec3(dot(c_,vec3(.3,.6,.1))),c_,1.12);diffuseColor.rgb=pow(max(c_,0.),vec3(1.32))*1.17;}':''}// brows, lips and blush hold their own in the lamp light
     if(uRot>0.){vec2 p=vMapUv;float ex=abs(p.x-.5);float so=exp(-pow(length(vec2((ex-${NEW?'.083':'.098'})/.062,(p.y-${NEW?'.384':'.392'})/.055)),2.)),ck=exp(-pow(length(vec2((ex-${NEW?'.130':'.150'})/.05,(p.y-${NEW?'.56':'.60'})/.10)),2.));float l=dot(diffuseColor.rgb,vec3(.4,.5,.1));
      diffuseColor.rgb=mix(diffuseColor.rgb,vec3(l)*vec3(.95,1.,.90),uRot*.55);diffuseColor.rgb*=1.-uRot*(.62*so*vec3(.75,1.,.9)+.40*ck);}`)});
  mSkin.normalScale.set(.8,-.8);
  const worn=(g,k)=>{const s=get(g,k),q=bake(T,s,Mi);q.setAttribute('skinIndex',s.geometry.attributes.skinIndex);q.setAttribute('skinWeight',s.geometry.attributes.skinWeight);return q};
  if(NEW){parts.skin=rig('skin',mSkin,worn(h,'skin'),false);parts.skin.morphTargetInfluences=[0,0]}else{const sm=get(h,'Skin'),geo=bake(T,sm,Mi),P=bake(T,{geometry:{attributes:sm.geometry.attributes,morphAttributes:{},index:sm.geometry.index},matrix:sm.matrix}).attributes.position,c=P.count,si=new Uint16Array(c*4),sw=new Float32Array(c*4);
   for(let i=0;i<c;i++){const y=P.getY(i),a=ss(1.355,1.405,y),m=(1-a)*ss(1.305,1.35,y);si.set([H,N,C,0],i*4);sw.set([a,m,1-a-m,0],i*4)}
   geo.setAttribute('skinIndex',new T.BufferAttribute(si,4));geo.setAttribute('skinWeight',new T.BufferAttribute(sw,4));parts.skin=rig('skin',mSkin,geo,false);parts.skin.morphTargetInfluences=[0,0]}
  const mLash=std({name:'calm-lash',color:NEW?0x060303:0x0b0605,roughness:NEW?.95:.6,side:T.DoubleSide});if(NEW){mLash.transparent=true;mLash.depthWrite=false;mLash.alphaMap=la;chain(mLash,'lash2',s=>rep(s,'#include <alphamap_fragment>','#include <alphamap_fragment>\ndiffuseColor.a=min(1.,diffuseColor.a*3.4);'))}parts.lash=put('lash',mLash,bake(T,get(h,NEW?'lash':'Lash')),false);parts.lash.morphTargetInfluences=[0,0];
  /* eyes: the iris sits a little deep and gathers light on the side away from the lamp */
  const mEye=chain(std({name:'calm-eye',map:e,roughness:.35}),'eye',s=>{s.fragmentShader='uniform float uPup,uRot;\n'+s.fragmentShader;
    rep(s,'#include <map_fragment>',`vec2 fq=vMapUv-.5;float fr=length(fq)*2.;{float I=.369,k=fr<I?mix(fr/uPup,I*pow(fr/I,uPup<1.?1.3:.8),smoothstep(.02,.26,fr)):fr;vec2 pa=normalize(vViewPosition).xy*.0;diffuseColor*=texture2D(map,.5+(fq+pa)*(k/max(fr,1e-4)));}
     diffuseColor.rgb*=mix(vec3(.72,.62,.55),vec3(${NEW?'.98,.92,.89':'.76,.69,.66'}),smoothstep(.34,.42,fr));`);
    // the wet shine belongs to the cornea alone: none on the iris under it, or the pupil turns grey
    rep(s,'#include <lights_fragment_end>',`#include <lights_fragment_end>
     {float k=smoothstep(.36,.60,fr)*.5;reflectedLight.directSpecular*=k;reflectedLight.indirectSpecular*=k;}`);
    rep(s,'#include <opaque_fragment>',`{float ir=smoothstep(.385,.33,fr),pu=smoothstep(.15,.12,fr/uPup),up=clamp(-fq.y*2.,-1.,1.);
      outgoingLight*=mix(1.,.50,smoothstep(.02,.44,up)*.9);outgoingLight*=mix(1.,.62,smoothstep(.55,.98,fr));outgoingLight*=1.+ir*(1.-pu)*(.12+.62*smoothstep(.0,.30,-up));outgoingLight*=1.-uRot*.35*(1.-ir);}
      ${NEW?'{float i_=smoothstep(.385,.33,fr);outgoingLight*=mix(vec3(1.),vec3(.60,.47,.34),i_);outgoingLight*=1.-.45*smoothstep(.27,.35,fr)*smoothstep(.44,.37,fr);}':''}
      #include <opaque_fragment>`)});
  const mCor=chain(std({name:'calm-cornea',color:0,roughness:.04,transparent:true,blending:T.AdditiveBlending,depthWrite:false}),'cor',s=>{
    // a soft window high to one side, always there in the eye, and a faint one low on the other
    rep(s,'#include <opaque_fragment>',`{vec3 n_=normalize(normal),v_=normalize(vViewPosition),rf=reflect(-v_,n_);vec2 a=rf.xy-vec2(-.50,.60),b=rf.xy-vec2(.42,-.40);
      float w=smoothstep(.09,.05,max(abs(a.x),abs(a.y)*.85)),x=smoothstep(.26,.05,length(b));outgoingLight=min(outgoingLight*.05,vec3(.1))+vec3(.85,.80,.74)*w*step(0.,rf.z);}
      #include <opaque_fragment>`)});
  parts.eyes=['L','R'].map((k,i)=>{const a=new T.Group(),c=eyeC(h,k),s=get(h,'Eye'+k),off=new T.Matrix4();off.makeTranslation(-c.x,-c.y,-c.z);a.position.copy(c);a.rotation.order='YXZ';
    const o=new T.Mesh(bake(T,s,off),mEye),g=new T.Mesh(bake(T,get(h,'Cornea'+k),off),mCor);for(const m of[o,g]){m.frustumCulled=false;a.add(m)}o.receiveShadow=true;g.renderOrder=2;head.add(a);return a});
  /* hair: clean, brushed, pinned. Two bands of light along the strands, shaded where it is deep */
  const ta=agnes.hair.material.map,mHair=std({name:'calm-hair',map:NEW?hd:ta,...(NEW?{normalMap:hn}:{}),roughness:.45,side:T.DoubleSide,alphaTest:.42,alphaToCoverage:true});
  if(NEW){mHair.normalScale.set(.45,.45);}const HAIRV=s=>{s.vertexShader='attribute vec3 aHt;attribute vec4 aHc;varying vec3 vHt;varying vec4 vHc;\n'+s.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nvHt=normalMatrix*aHt;vHc=aHc;');s.fragmentShader='varying vec3 vHt;varying vec4 vHc;\n'+s.fragmentShader};
  if(NEW)chain(mHair,'hair2',s=>{HAIRV(s);
    // the combed waves carry their own colour; light runs along the strands in a bright band and a deeper, warmer one below it
    rep(s,'#include <lights_physical_pars_fragment>',`#include <lights_physical_pars_fragment>
     vec3 hT;float hOc,hSh;
     void RE_Hair(const in IncidentLight L,const in vec3 gp,const in vec3 gn,const in vec3 gv,const in vec3 gc,const in PhysicalMaterial mt,inout ReflectedLight Rf){
      vec3 l=L.direction,h=normalize(l+gv);float nl=dot(gn,l),w=saturate(nl*.72+.28);Rf.directDiffuse+=L.color*BRDF_Lambert(mt.diffuseColor)*w*hOc;
      vec3 t1=normalize(hT+gn*(hSh*.30-.10)),t2=normalize(hT+gn*(hSh*.34+.12));float a=dot(t1,h),b=dot(t2,h),sa=sqrt(max(0.,1.-a*a)),sb=sqrt(max(0.,1.-b*b)),v=smoothstep(-.1,.5,nl)*hOc;
      Rf.directSpecular+=L.color*min(vec3(.85,.72,.62)*pow(sa,90.)*.042*(.4+.9*hSh)+vec3(.50,.32,.24)*pow(sb,20.)*.020,vec3(.060,.046,.037))*v;}
     #undef RE_Direct
     #define RE_Direct RE_Hair`);
    rep(s,'#include <map_fragment>','vec4 hA=texture2D(map,vMapUv);diffuseColor.a=hA.a;diffuseColor.rgb=hA.rgb*vec3(.46,.38,.36)*(.35+.65*vHc.r);if(!gl_FrontFacing)diffuseColor.rgb*=.3;hOc=(.12+.88*vHc.r)*(gl_FrontFacing?1.:.2);hSh=clamp(dot(hA.rgb,vec3(.4,.5,.1))*14.,0.,1.);');
    rep(s,'#include <lights_physical_fragment>','#include <lights_physical_fragment>\n{hT=normalize(vHt+vec3(1e-6));hT=normalize(hT-normal*dot(hT,normal));}');
    rep(s,'#include <lights_fragment_end>','#include <lights_fragment_end>\nreflectedLight.indirectDiffuse*=hOc;reflectedLight.indirectSpecular*=.25*hOc;')});
  else chain(mHair,'hair',s=>{s.vertexShader='attribute vec3 aHt;attribute vec4 aHc;varying vec3 vHt;varying vec4 vHc;\n'+s.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nvHt=normalMatrix*aHt;vHc=aHc;');s.fragmentShader='varying vec3 vHt;varying vec4 vHc;\n'+s.fragmentShader;
    rep(s,'#include <lights_physical_pars_fragment>',`#include <lights_physical_pars_fragment>
     vec3 hT,hSp;float hOc;
     void RE_Hair(const in IncidentLight L,const in vec3 gp,const in vec3 gn,const in vec3 gv,const in vec3 gc,const in PhysicalMaterial mt,inout ReflectedLight Rf){
      vec3 l=L.direction,h=normalize(l+gv);float tl=dot(hT,l),nl=dot(gn,l),w=saturate(nl*.7+.3);
      Rf.directDiffuse+=L.color*BRDF_Lambert(mt.diffuseColor)*w*sqrt(max(0.,1.-tl*tl))*hOc;
      vec3 t1=normalize(hT+gn*(hSp.x*.34-.22)),t2=normalize(hT+gn*(hSp.x*.36+.02));float a=dot(t1,h),b=dot(t2,h),sa=sqrt(max(0.,1.-a*a)),sb=sqrt(max(0.,1.-b*b)),v=smoothstep(-.1,.45,nl);
      Rf.directSpecular+=L.color*(vec3(.85,.54,.34)*pow(sa,70.)*.066*hSp.y+vec3(.60,.30,.16)*pow(sb,18.)*.030*(.5+.5*hSp.y))*v*hOc;
      Rf.directSpecular+=L.color*vec3(.45,.22,.13)*pow(saturate(dot(-l,gv)),5.)*(1.-abs(dot(gn,gv))*.6)*.012*hOc;Rf.directSpecular=min(Rf.directSpecular,vec3(.16,.115,.08));}
     #undef RE_Direct
     #define RE_Direct RE_Hair`);
    rep(s,'#include <map_fragment>',`vec4 hA=texture2D(map,vMapUv);{vec2 q=vMapUv*vec2(textureSize(map,0));float l=max(0.,.5*log2(max(dot(dFdx(q),dFdx(q)),dot(dFdy(q),dFdy(q)))));hA.a*=1.+l*.38;}
     diffuseColor.a=hA.a;{float s=hA.r;hOc=(.22+.78*vHc.r)*(.5+.5*s);diffuseColor.rgb=mix(vec3(.0060,.0030,.0020),vec3(.052,.0245,.0135),s*s*(.25+.75*vHc.r));hSp=vec3(hA.b,.35+.85*fract(vHc.r*37.),0.);}`);
    rep(s,'#include <normal_fragment_maps>',`{hT=normalize(vHt+vec3(1e-6));vec3 bu=normalize(cross(hT,normal));if(dot(bu,dFdx(-vViewPosition)*dFdx(vMapUv.x)+dFdy(-vViewPosition)*dFdy(vMapUv.x))<0.)bu=-bu;float q=(hA.g*2.-1.)*.55;normal=normalize(normal*sqrt(1.-q*q)+bu*q);hT=normalize(hT+bu*(hA.b-.5)*.10);}`)});
  {const g=bake(T,get(b,'hair'));strands(T,g);const o=put('hair',mHair,g);if(NEW)o.receiveShadow=false;const dm=o.customDepthMaterial=new T.MeshDepthMaterial({depthPacking:T.RGBADepthPacking,map:NEW?hd:ta,alphaTest:.5,side:T.DoubleSide});dm.name='calm-hair-depth'}
  if(NEW){                                                      // loose fine hairs at the brow and temple, soft at both ends
   const g=bake(T,get(b,'fine'));put('fine',chain(std({name:'calm-fine',color:0x3a2114,roughness:.6,transparent:true,depthWrite:false,side:T.DoubleSide}),'fine',s=>{s.vertexShader='varying vec2 vFi;\n'+s.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nvFi=uv;');s.fragmentShader='varying vec2 vFi;\n'+s.fragmentShader;
    rep(s,'#include <map_fragment>','{float a=1.-abs(vFi.x*2.-1.);float t=1.-vFi.y;diffuseColor.a=smoothstep(0.,.9,a)*smoothstep(0.,.25,t)*smoothstep(1.,.7,t)*.5;}')}),g,false).renderOrder=1}
  else put('under',chain(std({name:'calm-under',color:0x0d0806,roughness:.62,vertexColors:true,side:T.DoubleSide}),'under',s=>rep(s,'#include <lights_fragment_end>','#include <lights_fragment_end>\nreflectedLight.directSpecular*=.03;reflectedLight.indirectSpecular*=.1;')),bake(T,get(b,'under')));
  /* cloth: a fine weave, drawn by the shader so it stays sharp and weighs nothing */
  const weave=(m,k,sc,amp,fuzz)=>chain(m,k,s=>{s.vertexShader='varying vec3 vRp;\n'+s.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nvRp=position;');s.fragmentShader='varying vec3 vRp;\nfloat rvH(vec2 p){return fract(sin(dot(p,vec2(12.9,78.2)))*43758.5);}\nfloat rvV(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(rvH(i),rvH(i+vec2(1,0)),f.x),mix(rvH(i+vec2(0,1)),rvH(i+1.),f.x),f.y);}\n'+s.fragmentShader;
    rep(s,'#include <color_fragment>',`#include <color_fragment>
     {vec2 w=vRp.xy*float(${sc});float fd=clamp(1.3-max(fwidth(w.x),fwidth(w.y))*1.3,0.,1.);diffuseColor.rgb*=1.+fd*float(${amp})*sin(w.x*6.2832)*sin(w.y*6.2832);diffuseColor.rgb*=.94+.10*rvV(vRp.xy*float(${sc})*.021)+.03*rvV(vRp.zy*float(${sc})*.09);}`);
    rep(s,'#include <opaque_fragment>',`{float nv=clamp(dot(normal,normalize(vViewPosition)),0.,1.);outgoingLight+=diffuseColor.rgb*pow(1.-nv,3.)*float(${fuzz})*min(1.,dot(outgoingLight,vec3(2.)));}\n#include <opaque_fragment>`)});
  const white=weave(std({name:'calm-white',color:0xa9a69f,roughness:.82,vertexColors:true,side:T.DoubleSide}),'white','WS','.05','.15'),wsc=scaleOf(M);
  const fix=(m,v)=>{const p=m.onBeforeCompile;m.onBeforeCompile=(s,r)=>{p.call(m,s,r);s.fragmentShader=s.fragmentShader.replaceAll('float(WS)','float('+v+')')};return m};fix(white,(900*wsc).toFixed(5));
  const navy=fix(weave(std({name:'calm-navy',polygonOffset:true,polygonOffsetFactor:1,polygonOffsetUnits:6000,color:0x1c2840,roughness:.86,vertexColors:true,side:T.DoubleSide}),'navy','WS','.16','.6'),(760*wsc).toFixed(5));
  const cap=fix(weave(std({name:'calm-cap',color:0xb4b1a9,roughness:.8,vertexColors:true,side:T.DoubleSide}),'cap','WS','.05','.15'),'900.');
  const wear=(k,m)=>{if(NEW)return rig(k,m,worn(b,k));const s=get(b,k),g=bake(T,s,Mi);g.setAttribute('skinIndex',s.geometry.attributes.skinIndex);g.setAttribute('skinWeight',s.geometry.attributes.skinWeight);return rig(k,m,g)};
  wear('navy',navy);wear('white',white);wear('metal',std({name:'calm-metal',color:0xb9bcc0,roughness:.28,metalness:.65,vertexColors:true,side:T.DoubleSide}));
  put('cap',cap,bake(T,get(b,'cap')));put('red',std({name:'calm-red',color:0x9a1a1c,roughness:.8,vertexColors:true,side:T.DoubleSide}),bake(T,get(b,'red')),false);
  /* arms and hands: her own, from the cuff down, with the blood back in them */
  if(NEW)rig('arms',skinned(std({name:'calm-arms',roughness:.5,vertexColors:true}),'arms'),worn(h,'arms'));
  else{const g=body.geometry,p=g.attributes.position,v=new T.Vector3(),c=p.count,A=new Uint8Array(c),names=skel.bones.map(x=>x.name.replace(/[.-]/g,'')),co=new Float32Array(c*3),J=g.attributes.skinIndex,K=g.attributes.skinWeight,X=g.index,I=[];
   for(let i=0;i<c;i++){let f=0,tip=0;for(let k=0;k<4;k++){const w=K.getComponent(i,k),n=names[J.getComponent(i,k)];if(w>0){if(/^(forearm|hand|f_|thumb|upper_arm)/.test(n))f+=w;if(/^(f_.*0[23]|thumb0[23])/.test(n))tip+=w}}
    v.fromBufferAttribute(p,i).applyMatrix4(M);A[i]=f>.6&&v.y<1.215?1:0;co.set([1,1-.13*tip,1-.12*tip],i*3)}
   for(let i=0;i<X.count;i+=3){const a=X.getX(i),b=X.getX(i+1),d=X.getX(i+2);if(A[a]&&A[b]&&A[d])I.push(a,b,d)}
   const o=new T.BufferGeometry();for(const k of['position','skinIndex','skinWeight'])o.setAttribute(k,g.attributes[k]);o.setAttribute('normal',g.attributes.normal);o.setAttribute('color',new T.BufferAttribute(co,3));o.setIndex(I);
   {const t=new T.BufferGeometry();t.setAttribute('position',p);t.setIndex(I);t.computeVertexNormals();o.setAttribute('normal',t.attributes.normal)}
   // slimmer than what she has become, and closer in under the narrower sleeves
   {const q=new T.BufferAttribute(new Float32Array(c*3),3),bin={},key=v=>(v.x>0?1:-1)*Math.round(v.y*80);for(let i=0;i<c;i++)if(A[i]){v.fromBufferAttribute(p,i).applyMatrix4(M);const b=bin[key(v)]||(bin[key(v)]=[0,0,0]);b[0]+=v.x;b[1]+=v.z;b[2]++}
    for(let i=0;i<c;i++){v.fromBufferAttribute(p,i).applyMatrix4(M);const b=bin[key(v)];if(A[i]&&b){let hand=0;for(let k=0;k<4;k++)if(/^(hand|f_|thumb)/.test(names[J.getComponent(i,k)]))hand+=K.getComponent(i,k);const k=mix(.90,1,cl(hand));v.x=b[0]/b[2]+(v.x-b[0]/b[2])*k-Math.sign(v.x)*.014;v.z=b[1]/b[2]+(v.z-b[1]/b[2])*k}v.applyMatrix4(Mi);q.setXYZ(i,v.x,v.y,v.z)}o.setAttribute('position',q)}
   rig('arms',skinned(std({name:'calm-arms',color:0xdcae97,roughness:.5,vertexColors:true}),'arms'),o)}
  B={head,cloth,parts,tx:[d,n,r,e,hd,hn,la].filter(Boolean)};
  for(const t of B.tx)V.ren.initTexture?.(t)}
 const eyeC=(h,k)=>{if(NEW)return new T.Vector3(...h.scene.getObjectByName('lash').userData['eye'+k]);const m=h.scene.getObjectByName('Eye'+k);m.geometry.computeBoundingBox();const b=m.geometry.boundingBox,v=new T.Vector3((b.min.x+b.max.x)/2,(b.min.y+b.max.y)/2,0);return v.applyMatrix4(m.matrix).setZ(EYZ)};
 const scaleOf=M=>new T.Vector3().setFromMatrixScale(M).x;

 /* ---- which of the two is there */
 const old=()=>[agnes.body,agnes.face.skin,agnes.face.node,agnes.hair.node,...agnes.hair.nails];
 function show(k){if(shown===k||!B)return;shown=k;const a=k==='calm';for(const o of old())o.visible=!a;B.head.visible=a;for(const o of B.cloth)o.visible=a}

 /* ---- the break-up: the film pass is swapped for this one while it lasts */
 let G=null;const ren=()=>V.ren;
 function glass(){
  const f=V.film?.material;if(!f||G)return;const c=document.createElement('canvas');
  const u={...f.uniforms,uOld:{value:null},uG:{value:0},uSd:{value:0},uDip:{value:0},uMix:{value:0}};
  const m=new T.ShaderMaterial({depthTest:false,depthWrite:false,uniforms:u,vertexShader:f.vertexShader,fragmentShader:f.fragmentShader
   .replace('void main(){',`uniform sampler2D uOld;uniform float uG,uSd,uDip,uMix;
    float gh(float n){return fract(sin(n*91.345+uSd*17.13)*47453.55);}float gh2(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7))+uSd*7.31)*43758.55);}
    float gO=0.,gA=0.;vec3 gP(vec2 q){return mix(texture2D(tD,q).rgb,texture2D(uOld,q).rgb,gO);}
    void main(){vec2 u=u0();`)
   .replace('varying vec2 u;','varying vec2 u;vec2 u0();').replace(/texture2D\(tD,u\+s\)\.r,texture2D\(tD,u\)\.g,texture2D\(tD,u-s\)\.b/,'gP(u+s+vec2(gA,0.)).r,gP(u).g,gP(u-s-vec2(gA*.8,0.)).b')
   +`\nvec2 u0(){vec2 q=u;if(uG>0.){float a=floor(q.y*(7.+gh(1.)*9.)+gh(2.)*3.),b=floor(q.y*(46.+gh(3.)*40.));float ta=gh(a+3.),tb=gh(b+40.);
      // slabs slide sideways, thin lines tear further, some blocks land in the wrong place
      q.x+=(ta-.5)*step(.52,gh(a+9.))*.17*uG+(tb-.5)*step(.90-.12*uG,gh(b+77.))*.34*uG+sin(q.y*900.)*.0009*uG;
      vec2 k=floor(q*vec2(15.*max(asp,.6)/1.7,11.)+gh(5.)*4.);float r=gh2(k);if(r>1.-.17*uG){q+=vec2(gh2(k+3.)-.5,(gh2(k+8.)-.5)*.35)*.24*uG;}
      gO=clamp(uMix+(step(.55,gh2(k+21.))-.5)*1.3*uG*step(.02,uMix)*step(uMix,.98)+step(1.-.30*uG,gh(a+31.))*uG,0.,1.);
      gA=(.0035+.020*gh(8.)*step(.3,gh(a+15.)))*uG;}else gO=uMix;return q;}`});
  // the noise, the dip and the grey lines go on after the film look
  m.fragmentShader=m.fragmentShader.replace('float g=h(u*vec2(917.,613.))-.5;',`{float z=gh2(floor(u*vec2(420.*asp,420.))),ln=gh(floor(u.y*230.)+5.);gl_FragColor.rgb*=1.-uDip*(.55+.25*gh(floor(u.y*9.)));gl_FragColor.rgb+=uG*(z-.5)*(.055+.16*step(.965,ln))*vec3(.9,1.,1.05);gl_FragColor.rgb*=1.-uG*.14*step(.5,fract(u.y*180.));}
   float g=h(u*vec2(917.,613.))-.5;`);
  const cp=new T.ShaderMaterial({depthTest:false,depthWrite:false,uniforms:{t:{value:null}},vertexShader:f.vertexShader,fragmentShader:'varying vec2 u;uniform sampler2D t;void main(){gl_FragColor=texture2D(t,u);}'}),cs=new T.Scene(),cq=new T.Mesh(new T.PlaneGeometry(2,2),cp);cq.frustumCulled=false;cs.add(cq);
  G={film:f,m,u,cp,cs,cam:new T.OrthographicCamera(-1,1,1,-1,0,1),rt:null}}
 // keeps the last picture of the face that is leaving
 function keep(){const src=G?.film.uniforms.tD.value;if(!src||V.q<1)return false;const w=src.image.width,h=src.image.height,r=ren();if(!G.rt)G.rt=new T.WebGLRenderTarget(w,h,{type:T.HalfFloatType,depthBuffer:false});else if(G.rt.width!==w||G.rt.height!==h)G.rt.setSize(w,h);
  G.cp.uniforms.t.value=src;const t=r.getRenderTarget(),tm=r.toneMapping;r.toneMapping=T.NoToneMapping;r.setRenderTarget(G.rt);r.render(G.cs,G.cam);r.setRenderTarget(t);r.toneMapping=tm;G.u.uOld.value=G.rt.texture;return true}
 const film=x=>{if(!G||!V.film)return;const m=x?G.m:G.film;if(V.film.material!==m)V.film.material=m};
 const cv=()=>ren().domElement,logo=()=>document.querySelector('#menu .logo');
 let dirty=false;
 function page(g,sd){                                         // the title twitches with it; without the film pass the whole picture jumps instead
  const l=logo(),c=cv();if(g<=.01){if(dirty){dirty=false;if(l){l.style.transform=l.style.clipPath=l.style.filter=''}c.style.transform=c.style.filter=''}return}
  dirty=true;const r=k=>{const x=Math.sin((sd+k)*127.1)*43758.5;return x-Math.floor(x)};
  if(l){const a=r(1),y=r(2)*80;l.style.transform=`translate(${((r(3)-.5)*26*g).toFixed(1)}px,${((r(4)-.5)*5*g).toFixed(1)}px) skewX(${((r(5)-.5)*16*g).toFixed(1)}deg)`;l.style.clipPath=a>.62?`polygon(0 0,100% 0,100% ${y}%,0 ${y}%,0 ${y+7}%,100% ${y+7}%,100% 100%,0 100%)`:'';l.style.filter=`drop-shadow(${(4*g).toFixed(1)}px 0 0 rgba(255,20,40,.55)) drop-shadow(${(-4*g).toFixed(1)}px 0 0 rgba(40,220,255,.4))`}
  if(V.q<1){c.style.transform=`translateX(${((r(6)-.5)*30*g).toFixed(1)}px) skewX(${((r(7)-.5)*5*g).toFixed(1)}deg)`;c.style.filter=`contrast(${1+.5*g}) brightness(${1-.35*g})`}}

 /* ---- when. A break-up is a short list: at time t show face k, with the picture broken by g dying away over d seconds */
 const T0=()=>{const x=6+Math.pow(R(),1.35)*12;return first?(first=false,rnd(5,10)):x+rnd(-.4,.4)};
 const PLAN={                                                  // never more than three dips in a second: the first return of a double is a clean cut
  flick(){const a=rnd(.08,.20);return[[0,'scary',1,.13],[a,'calm',.85,.22]]},
  double(){const a=rnd(.08,.13),b=a+rnd(.16,.34),c=b+rnd(.10,.20);return[[0,'scary',.9,.10],[a,'calm',0,.1],[b,'scary',1,.12],[c,'calm',.9,.26]]},
  hold(){const a=rnd(.6,1.2);return[[0,'scary',1,.20],[a-.10,null,.5,.12],[a,'calm',1,.28]]},
  slow(){const a=rnd(6,8);return[[0,'rot',0,a],[a+.6,'scary',.8,.12],[a+.6+rnd(.08,.14),'calm',.8,.3]]}};
 const roll=()=>{const x=R();return x<.42?'flick':x<.66?'double':x<.92?'hold':'slow'};
 let brk={g:0,d:1,t:9},mx={t:9,d:.1},rot=0,rotA=0,rotT=0,seed=0,seedT=0,e0=9;
 function begin(kind){q={kind,t:0,list:(PLAN[kind]||PLAN.flick)()};
  // in a hold she is caught in the act: the grin still spreading, or the head just going over
  e0=kind==='hold'?(R()<.5?2.1:4.1):rnd(4.4,8)}
 function flip(k,g,d){
  const soft=still.matches,s=soft?0:g;const had=keep();
  agnes.snap(k==='scary'?'menu':'calm',k==='scary'?e0:9);if(last)agnes.update(1e-4,last);show(k);if(k==='calm')rot=rotA=0;
  hideSprites();brk={g:s,d,t:0};mx={t:0,d:had?(soft?.55:.055):0};if(g)S?.glitch?.(soft?g*.4:g)}
 const hideSprites=()=>{if(shown==='calm')for(const e of agnes.eyes)e.visible=false};
 // agnes.update() needs the pose the game gave her; it is the same every frame on the title page
 let last=null;{const u=agnes.update;agnes.update=(dt,s)=>{last=s;return u(dt,s)}}

 /* ---- being alive: breath is in the pose; here the eyes, lids and mouth */
 const L={bt:2.5,b:0,bd:0,gx:0,gy:0,tx:0,ty:0,gt:1,jx:0,jy:0,jt:0,sm:1,st:1,smt:4},v=new T.Vector3(),mi=new T.Matrix4();
 function live(dt){
  const p=B.parts;if((L.bt-=dt)<0){L.bd=1;L.bt=R()<.14?.32:2.6+R()*4.2}if(L.bd){L.b+=dt/(L.b<1?.075:.16)*1;if(L.b>=2){L.b=0;L.bd=0}}const bl=L.b<1?ss(0,1,L.b):1-ss(1,2,L.b);
  // she looks at whoever is looking, now and then past them
  if((L.gt-=dt)<0){const away=R()<.22&&!rot;L.tx=away?rnd(-.16,.16):0;L.ty=away?rnd(-.02,.10):0;L.gt=away?rnd(.5,1.1):rnd(2.5,6)}if((L.jt-=dt)<0){L.jt=rnd(.25,1.1);L.jx=rnd(-.012,.012);L.jy=rnd(-.008,.008)}
  const k=1-Math.exp(-dt*38);L.gx+=(L.tx+L.jx-L.gx)*k;L.gy+=(L.ty+L.jy-L.gy)*k;
  if((L.smt-=dt)<0){L.st=rnd(.85,1.2);L.smt=rnd(3,7)}L.sm+=(L.st-L.sm)*(1-Math.exp(-dt*.9));
  agnes.mount.updateWorldMatrix(true,false);mi.copy(agnes.mount.matrixWorld).invert();v.copy(V.camera.position).applyMatrix4(mi);
  p.eyes.forEach(e=>{const dx=v.x-e.position.x,dy=v.y-e.position.y,dz=Math.max(.05,v.z-e.position.z);e.rotation.set(cl(-Math.atan2(dy,Math.hypot(dx,dz)),-.22,.22)+L.gy*(1-rot),cl(Math.atan2(dx,dz),-.40,.40)+L.gx*(1-rot),0)});
  const sm=L.sm*(NEW?.8:1)*(1-rot)+rot*1.35,b=mix((NEW?.03:.145)+.02*Math.sin(clock*.5),NEW?1.34:1,bl)*(1-rot);p.skin.morphTargetInfluences[0]=p.lash.morphTargetInfluences[0]=b-rot*.13;p.skin.morphTargetInfluences[1]=p.lash.morphTargetInfluences[1]=sm;U.uRot.value=rot;U.uPup.value=1.06+.05*Math.sin(clock*.7)-rot*.45}

 // the same lamps, turned a little kinder while she is herself
 const spill0=V.spill.color.clone();                          // in play this lamp is the torch's own: given back on the way out
 function lamps(){const g=agnes.group.position;
  // key from high on her right, a cold edge from behind on the other side
  // a soft warm key from the front, a little to her right and above the eyes; a weak fill beside the camera; a warm edge from behind
  V.red.position.set(g.x-.80,1.78,g.z-.52);V.red.color.set(0xffe8d4);V.red.intensity=NEW?.74:.84;V.spill.position.set(g.x-.85,1.50,g.z+.20);V.spill.color.set(0xffcfae);V.spill.intensity=.22;
  V.torch.position.set(g.x+1.05,2.45,g.z+.85);V.torch.target.position.set(g.x,1.45,g.z);V.torch.target.updateMatrixWorld();V.torch.color.set(0xffdcb8);V.torch.intensity=7}

 // nothing happens behind an open page (how to play, what's new)
 const ovl=document.getElementById('overlay'),covered=()=>!!ovl&&!ovl.hidden;
 function update(dt,inMenu){
  if(!inMenu){if(on){on=false;q=null;held=false;film(false);page(0);show('scary');agnes.snap('menu',9);V.spill.color.copy(spill0);wait=rnd(5,10)}return}
  if(!B)return;dt=Math.min(dt,.1);clock+=dt;
  if(!on){on=true;first=true;wait=T0();glass();agnes.snap('calm',0);if(last)agnes.update(1e-4,last);show('calm');brk.t=9;mx.t=9;rot=0;if(!warmed)warm()}
  if(!q&&!held&&!document.hidden&&!covered()&&!document.documentElement.classList.contains('nrl')&&(wait-=dt)<0)begin(still.matches?'hold':roll());
  if(q){q.t+=dt;while(q&&q.list.length&&q.t>=q.list[0][0]){const[,k,g,d]=q.list.shift();if(k==='rot'){rotT=d;rotA=1e-4}else if(k)flip(k,g,d);else{brk={g:still.matches?0:g,d,t:0}}if(!q.list.length){q=null;wait=T0()}}}
  if(rotA){rotA=Math.min(1,rotA+dt/Math.max(1,rotT));rot=ss(0,1,rotA)}
  brk.t+=dt;mx.t+=dt;const g=brk.g*Math.pow(Math.max(0,1-brk.t/brk.d),1.4),m=mx.d?Math.max(0,1-mx.t/mx.d):0,busy=g>.01||m>0;
  if((seedT-=dt)<0||brk.t===dt){seedT=.034;seed=R()*50}
  if(G){film(busy);if(busy){G.u.uG.value=g;G.u.uSd.value=seed;G.u.uDip.value=g*.62;G.u.uMix.value=still.matches?ss(0,1,m):m}}page(g,seed);
  if(shown==='calm'){hideSprites();live(dt);lamps()}}
 function warm(){if(!B)return;warmed=true;glass();const a=shown,vis=[...old(),B.head,...B.cloth],was=vis.map(o=>o.visible),gv=agnes.group.visible;agnes.group.visible=true;for(const o of vis)o.visible=true;try{ren().setRenderTarget(V.rt||null);/* for the target it is really drawn to: without this a whole second set of shaders was built and never used */ren().compile(V.scene,V.camera);ren().setRenderTarget(null);if(G){const m=V.film.material;V.film.material=G.m;ren().compile(V.film,G.cam);V.film.material=m}}catch(e){ren().setRenderTarget(null);console.warn('reveal warm',e)}vis.forEach((o,i)=>o.visible=was[i]);agnes.group.visible=gv;shown=a}
 const ready=load().catch(e=>{console.warn('reveal: the calm face did not load, she stays as she is',e);B=null});
 return{update,ready,warm,force(k){held=false;q=null;rot=rotA=0;if(k==='scary'||k==='calm'){held=true;e0=9;flip(k,.9,.2)}else if(k)begin(k)},auto(){held=false;wait=T0()},dispose(){film(false);page(0);show('scary');G?.rt?.dispose();if(B){B.head.removeFromParent();for(const o of B.cloth)o.removeFromParent();for(const t of B.tx)t.dispose();B=null}},debug:{get B(){return B},get G(){return G},get wait(){return wait},set wait(x){wait=x},get shown(){return shown},get rot(){return rot},set rot(x){rot=x},L,U}}}

// strand direction at every point, root to tip, from the way v runs over the triangles
function strands(T,g){const P=g.attributes.position,N=P.count,uv=g.attributes.uv,ix=g.index,t=new Float32Array(N*3),I=[0,0,0];
 for(let f=0;f<ix.count;f+=3){for(let k=0;k<3;k++)I[k]=ix.getX(f+k);const[a,b,c]=I,u1=uv.getX(b)-uv.getX(a),v1=uv.getY(b)-uv.getY(a),u2=uv.getX(c)-uv.getX(a),v2=uv.getY(c)-uv.getY(a),d=Math.sign(u1*v2-u2*v1)||1,q=['getX','getY','getZ'].map(m=>((P[m](c)-P[m](a))*u1-(P[m](b)-P[m](a))*u2)*d),l=Math.hypot(...q)||1;for(const i of I)for(let k=0;k<3;k++)t[i*3+k]+=q[k]/l}
 for(let i=0;i<N;i++){const l=Math.hypot(t[i*3],t[i*3+1],t[i*3+2])||1;for(let k=0;k<3;k++)t[i*3+k]/=l}g.setAttribute('aHt',new T.BufferAttribute(t,3));g.setAttribute('aHc',g.attributes.color);g.deleteAttribute('color')}
