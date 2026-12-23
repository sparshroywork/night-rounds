// Sister Agnes' face: skin, eyes, teeth, gums, tongue. Built by tools/blender/agnes_face.py into assets/hd/face.glb + face_*.webp
//   const f=await loadFace({T,gl,tex,patch,low,body});       body: the OldLady SkinnedMesh of nurse.glb, still in its rest pose
//   headGroup.add(f.node); body.parent.add(f.skin);           node: eyes + mouth, rest space of nurse.glb (metres, y up, +z ahead), rides on the `head` bone
//                                                             skin: SkinnedMesh on the body's own skeleton, so the cut at the neck stays shut
//   each frame: f.set({jaw,grin,brow,wide,blink,glow,look:{x,y}}); f.update(dt,t)
//     jaw 0-1.25  grin, brow, wide, blink 0-1  glow 0-1.5 (eye shine)  look: radians, x = her left, y = down
// Old parts this replaces: the face, eyeballs, lids and mouth bag inside OldLady are cut out of its index here (cutBody);
// hide yourself: the simple teeth meshes, the makeJaw morph, the red eye sprites. Hair, cap, ears and neck stay.
import * as THREE from '../next/lib/three.nr.js';
export const EYES={x:.0302,y:1.4862,z:.1822,r:.0158};
const CUTZ=.112,CUTY=1.379;                                  // same numbers as CUTY/CUTZ in agnes_face.py (axes swapped)
const cl=(x,a,b)=>x<a?a:x>b?b:x,ease=(a,b,k,dt)=>a+(b-a)*(1-Math.exp(-k*dt));

// rest space (metres) from the body mesh's own packed coordinates
export function restMatrix(T,body,root){
  if(!root){root=body;while(root.parent&&!(Math.abs(root.parent.scale.x-1)>1e-4&&root!==body&&root.children.some(c=>c.isBone||c.children.some(d=>d.isBone||d.isSkinnedMesh))))root=root.parent}
  root.updateWorldMatrix(true,true);const i=0,b=body.skeleton.bones[i];
  return root.matrixWorld.clone().invert().multiply(b.matrixWorld).multiply(body.skeleton.boneInverses[i]).multiply(body.bindMatrix)}

// takes the old face off the body; returns rest positions for the weights below
export function cutBody(T,body,M){
  const g=body.geometry,p=g.attributes.position,n=p.count,ix=g.index,R=new Float32Array(n*3),v=new T.Vector3,id=new Int32Array(n),at=new Map,par=[];
  for(let i=0;i<n;i++){v.fromBufferAttribute(p,i).applyMatrix4(M).toArray(R,i*3);const k=Math.round(v.x*2e5)+','+Math.round(v.y*2e5)+','+Math.round(v.z*2e5);let j=at.get(k);if(j===undefined){j=par.length;at.set(k,j);par.push(j)}id[i]=j}
  const top=a=>{while(par[a]!==a)a=par[a]=par[par[a]];return a};
  for(let i=0;i<ix.count;i+=3){const a=top(id[ix.getX(i)]);par[top(id[ix.getX(i+1)])]=a;par[top(id[ix.getX(i+2)])]=a}
  const cnt=new Map,out=new Map;for(let i=0;i<par.length;i++){const r=top(i);cnt.set(r,(cnt.get(r)||0)+1)}
  for(let i=0;i<n;i++){const r=top(id[i]),x=R[i*3],y=R[i*3+1],z=R[i*3+2];if(!(Math.abs(x)<.05&&z>.165&&y>1.395&&y<1.515))out.set(r,true)}
  const keep=[],face=i=>R[i*3+1]>CUTY&&R[i*3+2]>CUTZ;let cut=0;
  for(let i=0;i<ix.count;i+=3){const a=ix.getX(i),b=ix.getX(i+1),c=ix.getX(i+2),r=top(id[a]);if(cnt.get(r)>3000?face(a)&&face(b)&&face(c):!out.get(r)){cut++;continue}keep.push(a,b,c)}
  g.setIndex(new T.BufferAttribute(n>65535?new Uint32Array(keep):new Uint16Array(keep),1));return{R,cut,big:i=>cnt.get(top(id[i]))>3000}}

// plain floats, node transform baked in (then optionally into the body's packed space)
export function bake(T,m,M){
  const g=m.geometry,mat=(M?M.clone():new T.Matrix4).multiply(m.matrix),nm=new T.Matrix3().getNormalMatrix(mat),lin=new T.Matrix3().setFromMatrix4(mat),v=new T.Vector3,o=new T.BufferGeometry;
  const map=(a,f)=>{const r=new Float32Array(a.count*3);for(let i=0;i<a.count;i++)f(v.fromBufferAttribute(a,i)).toArray(r,i*3);return new T.BufferAttribute(r,3)};
  o.setAttribute('position',map(g.attributes.position,q=>q.applyMatrix4(mat)));o.setAttribute('normal',map(g.attributes.normal,q=>q.applyMatrix3(nm).normalize()));
  o.setAttribute('uv',g.attributes.uv);if(g.attributes.color)o.setAttribute('color',g.attributes.color);o.setIndex(g.index);
  const mp=g.morphAttributes.position;
  if(mp){o.morphTargetsRelative=true;o.morphAttributes.position=mp.map(a=>map(a,q=>q.applyMatrix3(lin)));
    // how the light turns with each shape
    const t=new T.BufferGeometry,P=o.attributes.position;t.setIndex(g.index);t.setAttribute('position',P.clone());t.computeVertexNormals();const n0=t.attributes.normal.array.slice();
    o.morphAttributes.normal=o.morphAttributes.position.map(d=>{const q=t.attributes.position;for(let i=0;i<q.array.length;i++)q.array[i]=P.array[i]+d.array[i];t.computeVertexNormals();return new T.BufferAttribute(t.attributes.normal.array.map((x,i)=>x-n0[i]),3)})}
  return o}

export async function loadFace({T=THREE,gl,tex,patch=m=>m,low=false,body=null,root=null,url='assets/hd/face.glb'}={}){
  const [g,d,n,r,e,md,mn]=await Promise.all([gl.loadAsync(url),tex('face_d.webp',{srgb:true,an:8}),low?null:tex('face_n.webp',{an:8}),tex('face_r.webp',{an:4}),tex('face_eye.webp',{srgb:true,an:4}),tex('face_mouth_d.webp',{srgb:true,an:4}),low?null:tex('face_mouth_n.webp',{an:2})]);
  for(const t of[d,n,r,e,md,mn])if(t&&t.flipY){t.flipY=false;t.needsUpdate=true}
  const get=k=>{const m=g.scene.getObjectByName(k);m.updateMatrix();return m},U={uGlow:{value:0},uPup:{value:1},uWet:{value:1}};
  const chain=(m,k,f)=>{const before=m.onBeforeCompile,key=m.customProgramCacheKey;m.onBeforeCompile=(sh,R)=>{before&&before.call(m,sh,R);Object.assign(sh.uniforms,U);f(sh)};m.customProgramCacheKey=()=>(key?key.call(m):'')+'|face-'+k+(low?'-low':'');return m};
  const std=o=>{const m=new T.MeshStandardMaterial({metalness:0,...o});return patch(m)||m};
  const mSkin=chain(std({name:'face',map:d,normalMap:n,roughnessMap:r,roughness:1,vertexColors:true,side:T.DoubleSide}),'skin',sh=>{sh.fragmentShader=sh.fragmentShader.replace('#include <opaque_fragment>',`{float nv=clamp(dot(normal,normalize(vViewPosition)),0.,1.);
      outgoingLight+=diffuseColor.rgb*vec3(.11,.022,.010)*pow(1.-nv,2.)*min(1.,dot(outgoingLight,vec3(2.)));}
      #include <opaque_fragment>`)});
  if(n)mSkin.normalScale.set(1.25,-1.25);
  const mMouth=std({name:'mouth',map:md,normalMap:mn,roughness:.24,vertexColors:true,side:T.DoubleSide});if(mn)mMouth.normalScale.set(.8,-.8);
  // the iris hands back a little light, straight to whoever looks at it: seen before she is
  const mEye=chain(std({name:'eye',map:e,roughness:.42}),'eye',sh=>{sh.fragmentShader=sh.fragmentShader.replace('#include <common>','#include <common>\nuniform float uGlow,uPup;')
      .replace('#include <map_fragment>',`vec2 fq=vMapUv-.5;float fr=length(fq)*2.;{float k=fr<.44?mix(fr/uPup,.44*pow(fr/.44,uPup<1.?1.35:.8),smoothstep(.02,.30,fr)):fr;diffuseColor*=texture2D(map,.5+fq*(k/max(fr,1e-4)));}`)
      .replace('#include <roughnessmap_fragment>','float roughnessFactor=mix(roughness,.8,smoothstep(.47,.42,fr));')
      .replace('#include <opaque_fragment>',`{float nv=clamp(dot(normal,normalize(vViewPosition)),0.,1.),ir=smoothstep(.45,.36,fr),pu=smoothstep(.17,.13,fr/uPup);
      outgoingLight*=mix(1.,.42,smoothstep(.60,.97,fr+max(0.,-fq.y)*.35));float lit=dot(outgoingLight,vec3(.33));outgoingLight+=uGlow/(1.+22.*lit)*pow(nv,3.)*(ir*(1.-pu)*(.25+diffuseColor.rgb)*vec3(.80,.62,.20)+pu*vec3(.10,.03,.0));}
      #include <opaque_fragment>`)});
  const mCor=chain(std({name:'cornea',color:0x000000,roughness:.03,transparent:true,blending:T.AdditiveBlending,depthWrite:false}),'cornea',sh=>{sh.fragmentShader=sh.fragmentShader.replace('#include <opaque_fragment>','outgoingLight=min(outgoingLight*.45,vec3(1.1));\n#include <opaque_fragment>')});
  const node=new T.Group;node.name='agnes-face';
  const mk=(k,m,geo)=>{const o=new T.Mesh(geo||bake(T,get(k)),m);o.name='face-'+k;o.frustumCulled=false;return o};
  const mouth=mk('Mouth',mMouth);mouth.receiveShadow=true;mouth.morphTargetInfluences=[0];node.add(mouth);
  const eyes=['L','R'].map((s,i)=>{const a=new T.Group,c=new T.Vector3(i?-EYES.x:EYES.x,EYES.y,EYES.z),off=new T.Matrix4().makeTranslation(-c.x,-c.y,-c.z);a.position.copy(c);a.rotation.order='YXZ';
    const b=mk('Eye'+s,mEye,bake(T,get('Eye'+s),off)),k=mk('Cornea'+s,mCor,bake(T,get('Cornea'+s),off));b.receiveShadow=true;k.renderOrder=2;a.add(b,k);node.add(a);return a});
  // ---- skin
  let skin,cut=0,rest=null;const sm=get('Skin'),names=Object.keys(sm.morphTargetDictionary),K=Object.fromEntries(names.map((q,i)=>[q,i]));
  if(body){
    const M=rest=restMatrix(T,body,root),c=cutBody(T,body,M),geo=bake(T,sm,M.clone().invert()),P=bake(T,{geometry:{attributes:{position:sm.geometry.attributes.position,normal:sm.geometry.attributes.normal,uv:sm.geometry.attributes.uv},morphAttributes:{},index:sm.geometry.index},matrix:sm.matrix}).attributes.position.array,N=P.length/3;cut=c.cut;
    const si=new Uint16Array(N*4),sw=new Float32Array(N*4),bn=body.skeleton.bones,hd=bn.findIndex(b=>b.name==='head'),trunk=bn.map(b=>/^(neck|chest|shoulder|spine|hips)/i.test(b.name)),A=body.geometry.attributes,cand=[];
    for(let i=0;i<c.R.length/3;i++)if(c.R[i*3+1]>1.36&&c.R[i*3+1]<1.43&&c.big(i))cand.push(i);
    for(let i=0;i<N;i++){const x=P[i*3],y=P[i*3+1],z=P[i*3+2],w=new Map;
      if(y>1.415)w.set(hd,1);else{let a=-1,b=-1,da=9,db=9;for(const j of cand){const q=(c.R[j*3]-x)**2+(c.R[j*3+1]-y)**2+(c.R[j*3+2]-z)**2;if(q<da){if(a>=0&&da>q+1e-9){b=a;db=da}a=j;da=q}else if(q<db&&q>da+1e-9){b=j;db=q}}
        const fa=1/(Math.sqrt(da)+1e-6),fb=b<0?0:1/(Math.sqrt(db)+1e-6),up=cl((y-1.400)/.015,0,1);
        for(const[j,f]of[[a,fa],[b,fb]])if(j>=0)for(let k=0;k<4;k++){const u=A.skinWeight.getComponent(j,k);if(u>0){let q=A.skinIndex.getComponent(j,k);if(!trunk[q])q=hd;w.set(q,(w.get(q)||0)+u*f/(fa+fb)*(1-up))}}
        if(up)w.set(hd,(w.get(hd)||0)+up)}
      const l=[...w].sort((p,q)=>q[1]-p[1]).slice(0,4),s=l.reduce((p,q)=>p+q[1],0)||1;l.forEach(([q,u],k)=>{si[i*4+k]=q;sw[i*4+k]=u/s})}
    geo.setAttribute('skinIndex',new T.BufferAttribute(si,4));geo.setAttribute('skinWeight',new T.BufferAttribute(sw,4));
    skin=new T.SkinnedMesh(geo,mSkin);skin.bind(body.skeleton,body.bindMatrix);skin.bindMode=body.bindMode;skin.position.copy(body.position);skin.quaternion.copy(body.quaternion);skin.scale.copy(body.scale);
  }else{skin=new T.Mesh(bake(T,sm),mSkin);node.add(skin)}
  skin.name='face-skin';skin.frustumCulled=false;skin.receiveShadow=true;skin.castShadow=false;      // the torch's shadow bias is wider than her lips: casting on herself blacks out the mouth
 skin.morphTargetInfluences=names.map(()=>0);
  // ---- life
  const S={jaw:0,grin:0,brow:0,wide:0,blink:0,glow:0,x:0,y:0},j={x:0,y:0,tx:0,ty:0,t:0},lip={t:2,k:0,a:0},lid={t:3,k:0},pup={v:1,t:1,q:1};let creep=0,bt=5,bk=0,R=Math.random;
  const set=o=>{for(const k of['jaw','grin','brow','wide','blink','glow'])if(o[k]!==undefined)S[k]=o[k];if(o.look){S.x=o.look.x||0;S.y=o.look.y||0}};
  function update(dt,t=0){
    dt=Math.min(dt,.1);const w=skin.morphTargetInfluences;
    // eyes never quite hold still
    if((j.t-=dt)<0){const big=R()<.12;j.t=big?.10:.03+R()*R()*.30;const a=big?.075:.016;j.tx=(R()-.5)*2*a;j.ty=(R()-.5)*1.3*a}
    j.x=ease(j.x,j.tx,60,dt);j.y=ease(j.y,j.ty,60,dt);
    const x=cl(S.x,-.42,.42)+j.x,y=cl(S.y,-.30,.30)+j.y;eyes[0].rotation.set(y,x-.020,0);eyes[1].rotation.set(y+.012,x+.028,0);     // one sits a hair off
    if((pup.t-=dt)<0){pup.t=.4+R()*2.5;pup.q=.85+R()*.5}pup.v=ease(pup.v,S.jaw>.5?.7:pup.q,9,dt);U.uPup.value=pup.v;
    // the longer she stares the wider it gets
    const stare=S.grin>.15&&S.blink<.5&&Math.hypot(S.x,S.y)<.35;creep=stare?Math.min(.32,creep+dt*.022):Math.max(0,creep-dt*.25);
    if((lip.t-=dt)<0){lip.k=1;lip.t=1.2+R()*4.5;lip.a=.05+R()*.11}lip.k=Math.max(0,lip.k-dt*3.2);const tw=lip.k*lip.a*Math.abs(Math.sin(t*41));
    if((lid.t-=dt)<0){lid.k=1;lid.t=2+R()*6}lid.k=Math.max(0,lid.k-dt*2.6);const lt=lid.k*.16*Math.abs(Math.sin(t*47+1));
    w[K.grin]=cl(S.grin+creep+tw+.012*Math.sin(t*1.7),0,1.18);w[K.jaw]=cl(S.jaw+tw*.25+.010*Math.sin(t*1.1)+.004*Math.sin(t*23)*(.3+S.jaw),0,1.25);
    w[K.brow]=cl(S.brow+.05*Math.sin(t*.9),0,1.2);w[K.blink]=cl(S.blink+lt,0,1);w[K.wide]=cl(S.wide-lt*.6,0,1.1)*(1-w[K.blink]);
    mouth.morphTargetInfluences[0]=w[K.jaw];U.uGlow.value=.045+S.glow*.55*(.92+.08*Math.sin(t*13.7))*(1-.9*cl(S.blink,0,1))}
  update(0,0);
  return{node,skin,rest,set,update,mats:[mSkin,mMouth,mEye],cornea:mCor,eyes:EYES,debug:{names,cut,mouth,eyes,U,S}}}
