/* The player's own arms. One modelled right arm (tools/blender/hands.py), mirrored for the left. Nothing here is a recorded clip: every action is a short
   list of places for the hand to be, joined by eased moves and followed by a spring; the arm is solved behind the hand, and for each object the fingers were
   closed until they touched it, so they hold it and never pass through it.
   Space: the camera's (x right, y up, -z ahead), in metres, seen through a slightly longer lens (K) so the arms do not stretch at the picture's edge.
   Everything for the left arm is written as if it were a right arm and mirrored at the end. */
const K=1.2,PI=Math.PI,cl=(x,a=0,b=1)=>x<a?a:x>b?b:x,mj=u=>u*u*u*(10+u*(6*u-15)),ss=(a,b,x)=>{x=cl((x-a)/(b-a));return x*x*(3-2*x)};
export async function makeHands({T,V,coarse,fuse,card,salt}){
 const V3=T.Vector3,Q=T.Quaternion,cam=V.camera,root=new T.Group();root.name='hands';cam.add(root);root.visible=false;
 const[ga,gb,md,mn,mr]=await Promise.all([V.gl.loadAsync('assets/hd/hand.glb'),V.gl.loadAsync('assets/hd/hand.glb'),V.tex('hand_d.webp',{srgb:true,an:4}),V.tex('hand_n.webp',{an:4}),V.tex('hand_r.webp',{an:2})]);
 /* drawn in front of the room at its true size, so a wall you stand against never cuts through an arm */
 const HB={value:new T.Vector4()};const near=(m,skin)=>{m=m.clone();if(m.isMeshStandardMaterial)V.patch(m);m.defines={...m.defines,NR_HAND:''};const prev=m.onBeforeCompile,key=m.customProgramCacheKey;
  m.onBeforeCompile=(s,r)=>{prev&&prev.call(m,s,r);s.vertexShader=s.vertexShader.replace('#include <project_vertex>',`#include <project_vertex>\ngl_Position.xy*=${K};gl_Position.z=(gl_Position.z+gl_Position.w)*.05-gl_Position.w;`);
   /* what lights them is the room ahead, where the beam lands: from the front and above, so the near side falls into shade */
   s.uniforms.uHB=HB;s.fragmentShader='uniform vec4 uHB;\n'+s.fragmentShader.replace('#include <lights_fragment_begin>',`#include <lights_fragment_begin>
    {IncidentLight hl;hl.visible=true;hl.color=vec3(1.,.87,.68)*uHB.x;hl.direction=normalize(vec3(uHB.y,.62,-.60));RE_Direct(hl,geometryPosition,geometryNormal,geometryViewDir,geometryClearcoatNormal,material,reflectedLight);
     hl.color=vec3(1.,.9,.76)*uHB.x*.09;hl.direction=normalize(vec3(-.45,.75,.45));RE_Direct(hl,geometryPosition,geometryNormal,geometryViewDir,geometryClearcoatNormal,material,reflectedLight);}`);
   if(skin)s.fragmentShader=s.fragmentShader.replace('#include <opaque_fragment>','{float nv=saturate(dot(normal,normalize(vViewPosition)));outgoingLight+=diffuseColor.rgb*vec3(.16,.035,.015)*pow(1.-nv,2.)*min(1.,dot(outgoingLight,vec3(2.)));}\n#include <opaque_fragment>')};
  m.customProgramCacheKey=()=>(m.isMeshStandardMaterial&&key?key.call(m):'basic')+(skin?'|skin':'|near');return m};
 const skin=near(new T.MeshStandardMaterial({map:md,normalMap:mn,roughnessMap:mr,roughness:1,metalness:0,normalScale:new T.Vector2(1,-1)}),true);
 const fit=o=>{const seen=new Map();o.traverse(m=>{if(!m.isMesh)return;m.castShadow=m.receiveShadow=false;m.frustumCulled=false;const f=x=>{if(!seen.has(x))seen.set(x,near(x));return seen.get(x)};m.material=Array.isArray(m.material)?m.material.map(f):f(m.material)});return o};

 /* ---- skeleton at rest */
 const basis=(d,n)=>{const a=d.clone().normalize(),b=n.clone().addScaledVector(a,-n.dot(a)).normalize(),c=new V3().crossVectors(a,b);return new Q().setFromRotationMatrix(new T.Matrix4().makeBasis(a,b,c))};
 const rig=g=>{const s=g.scene,B={},O=[];s.updateMatrixWorld(true);const inv=s.matrixWorld.clone().invert();
  s.traverse(o=>{if(o.isMesh){o.material=skin;o.frustumCulled=false;o.castShadow=o.receiveShadow=false}if(!o.isBone)return;const m=inv.clone().multiply(o.matrixWorld),rp=new V3(),rq=new Q();m.decompose(rp,rq,new V3());const n=o.name.replace(/_\d+$/,''),b={o,n,rp,rq,D:new Q(),p:rp.clone(),par:null};B[n]=b;O.push(b)});
  for(const b of O){let q=b.o.parent;while(q&&!q.isBone)q=q.parent;b.par=q?O.find(x=>x.o===q):null}
  const r0=B.upper.o.parent.matrixWorld.clone();B.ri=inv.clone().multiply(r0).invert();return{scene:s,B}};
 const R0=rig(ga),L0=rig(gb),B=R0.B,wr=B.hand.rp;
 const F=B.f31.rp.clone().sub(wr).normalize(),X=B.f21.rp.clone().sub(B.f51.rp);X.addScaledVector(F,-X.dot(F)).normalize();const N=new V3().crossVectors(X,F).normalize();if(B.e3.rp.clone().sub(B.f31.rp).dot(N)<0)N.negate();
 const qR=basis(F,N).invert(),at=(f,n,x)=>new V3().addScaledVector(F,f).addScaledVector(N,n).addScaledVector(X,x);
 const G=at(.088,.034,0);// the middle of the grip, from the wrist
 // which way each finger bends
 const ax=[];for(let f=1;f<6;f++){const pad=f>1?N:N.clone().addScaledVector(X,-.9);ax[f]=[1,2,3].map(j=>{const d=B[j<3?`f${f}${j+1}`:`e${f}`].rp.clone().sub(B[`f${f}${j}`].rp).normalize();return new V3().crossVectors(d,pad).normalize()})}
 const opp=(()=>{const d=B.f12.rp.clone().sub(B.f11.rp);return d.clone().applyAxisAngle(F,.3).dot(N)>d.dot(N)?1:-1})();
 const q1=new Q(),q2=new Q(),v1=new V3(),v2=new V3();
 const joint=(out,f,j,a)=>{/* turn of joint j of finger f, in the rest frame. a: 4 numbers; first is spread (or, for the thumb, how far it swings over the palm) */
  if(j===0)f===1?out.setFromAxisAngle(F,a[0]*opp).multiply(q2.setFromAxisAngle(ax[1][0],a[1])):out.setFromAxisAngle(N,a[0]).multiply(q2.setFromAxisAngle(ax[f][0],a[1]));else out.setFromAxisAngle(ax[f][j],a[j+1]);return out};
 const chain=(f,a)=>{const P=[B[`f${f}1`].rp.clone()],D=new Q();for(let j=0;j<3;j++){D.multiply(joint(q1,f,j,a));const e=B[j<2?`f${f}${j+2}`:`e${f}`].rp;P.push(e.clone().sub(B[`f${f}${j+1}`].rp).applyQuaternion(D).add(P[j]))}return P};
 const RAD=f=>f===1?[.0115,.0108,.0095]:[.0096,.0086,.0076].map(r=>r*(f===5?.86:1));

 /* ---- poses: 20 numbers, thumb first */
 const pose=(th,f)=>Float32Array.from([...th,...f.flat()]);
 const POSE={
  relax:pose([.30,.05,.25,.2],[[.02,.28,.42,.18],[0,.36,.50,.22],[-.02,.44,.56,.25],[-.05,.50,.58,.25]]),
  reach:pose([.10,-.18,.05,.05],[[.05,.02,.24,.12],[0,.06,.28,.14],[-.04,.10,.30,.15],[-.10,.14,.32,.15]]),
  point:pose([.62,.16,.42,.35],[[.02,.06,.14,.08],[0,1.0,1.25,.7],[0,1.08,1.3,.75],[0,1.14,1.3,.75]]),
  open:pose([-.05,-.25,-.05,0],[[.09,-.14,.10,.05],[.01,-.10,.10,.05],[-.06,-.08,.12,.06],[-.15,-.05,.15,.06]]),
  fist:pose([.75,.25,.55,.55],[[0,1.15,1.35,.75],[0,1.2,1.4,.8],[0,1.22,1.42,.8],[0,1.25,1.4,.8]]),
  pinch:pose([.28,.21,.20,-.10],[[.02,.80,.55,.25],[0,.86,.55,.25],[0,1.02,.82,.40],[-.02,1.12,.95,.45]])};
 // close the fingers round a rod until each part of each finger rests on it; then find the thumb the most natural place that touches
 const gap=(p,o)=>{const t=v1.copy(p).sub(o.c).dot(o.a),r=Math.sqrt(Math.max(0,v1.lengthSq()-t*t))-o.r,e=Math.abs(t)-o.h;return e<=0?r:Math.hypot(Math.max(0,r),e)};
 const segGap=(a,b,o)=>{let m=9;for(let i=1;i<=6;i++)m=Math.min(m,gap(v2.lerpVectors(a,b,i/6),o));return m};
 const grasp=o=>{const out=[];
  for(let f=2;f<6;f++){const a=[[.02,0,-.02,-.04][f-2],-.1,0,0],R=RAD(f),lim=[1.55,1.8,1.15],sp=[.02,.024,.014];let fr=0;
   for(let n=0;n<140&&fr<3;n++){const b=a.slice();for(let k=fr;k<3;k++)b[k+1]=Math.min(lim[k],b[k+1]+sp[k]);const P=chain(f,b);let hit=-1;for(let k=fr;k<3;k++)if(segGap(P[k],P[k+1],o)<R[k]*.92)hit=k;
    if(hit>=0){fr=hit+1;continue}for(let k=1;k<4;k++)a[k]=b[k]}out[f]=a}
  let best=null,bs=1e9;const R=RAD(1);for(let s=-.2;s<1.5;s+=.1)for(let a=-.35;a<.7;a+=.15)for(let b=-.1;b<1;b+=.18)for(let c=-.1;c<1;c+=.2){const P=chain(1,[s,a,b,c]),g=[0,1,2].map(k=>segGap(P[k],P[k+1],o)-R[k]);if(Math.min(...g)<-.0016)continue;
   const tip=gap(P[3],o)-R[2];let q=Math.abs(tip)*90+Math.abs(g[2])*60+.10*(s*s+a*a+b*b+c*c);if(o.tip)q+=P[3].distanceTo(o.tip)*40;if(q<bs){bs=q;best=[s,a,b,c]}}
  return pose(best||[.6,.1,.3,.3],out.slice(2))};
 const rod=(a,c,r,h)=>({a:a.clone().normalize(),c:wr.clone().add(c),r,h}),IT={};
 const upTo=a=>new Q().setFromUnitVectors(new V3(0,1,0),a);
 const item=(n,o,obj,g)=>{const h=new T.Group();h.add(fit(obj));h.visible=false;IT[n]={o:h,c:o.c.clone().sub(wr),q:upTo(o.a),rod:o};POSE[n]=g||grasp(o);return h};
 // the fuse, the bottle and the card you see are the same ones that lie about in the hospital
 {const f=fuse();const b=f.children[0];b.rotation.set(0,0,0);b.position.set(0,0,0);b.scale.setScalar(.60);item('fuse',rod(X.clone().addScaledVector(F,.26),at(.086,.040,.002),.0254,.093),f)}
 {const f=salt();const b=f.children[0];b.rotation.set(0,0,0);b.scale.setScalar(.92);item('salt',rod(X.clone().addScaledVector(F,.42),at(.094,.040,.004),.0262,.05),f)}
 const tq=(()=>{/* torch: black metal, a knurled grip, a rubber switch under the thumb */
  const g=new T.Group(),bm=document.createElement('canvas');bm.width=bm.height=64;const x=bm.getContext('2d');x.fillStyle='#777';x.fillRect(0,0,64,64);x.strokeStyle='#222';x.lineWidth=5;for(let i=-64;i<128;i+=16){x.beginPath();x.moveTo(i,0);x.lineTo(i+64,64);x.moveTo(i+64,0);x.lineTo(i,64);x.stroke()}
  const bt=new T.CanvasTexture(bm);bt.wrapS=bt.wrapT=T.RepeatWrapping;bt.repeat.set(9,7);
  const met=new T.MeshStandardMaterial({color:0x2a2c2f,metalness:.55,roughness:.42}),kn=new T.MeshStandardMaterial({color:0x232527,metalness:.45,roughness:.55,bumpMap:bt,bumpScale:1.4}),rub=new T.MeshStandardMaterial({color:0x15100f,roughness:.85}),chr=new T.MeshStandardMaterial({color:0x9a9c9e,metalness:.8,roughness:.25});
  const lathe=(p,m)=>{const o=new T.Mesh(new T.LatheGeometry(p.map(q=>new T.Vector2(q[0],q[1])),28),m);g.add(o);return o};
  lathe([[0,-.088],[.013,-.088],[.0155,-.085],[.0158,-.070],[.0150,-.068],[.0150,-.064],[.0162,-.062]],met);lathe([[.0162,-.062],[.0162,.034]],kn);
  lathe([[.0162,.034],[.0152,.036],[.0152,.041],[.0168,.043],[.0185,.052],[.0232,.066],[.0240,.070],[.0240,.082],[.0228,.083],[.0228,.087],[.0240,.088],[.0240,.093],[.0222,.095]],met);lathe([[.0222,.095],[.0205,.0945],[.0202,.089],[.008,.074]],chr);
  const lens=new T.Mesh(new T.CircleGeometry(.0204,24),new T.MeshBasicMaterial({color:0xffffff}));lens.rotation.x=-PI/2;lens.position.y=.0915;g.add(lens);g.userData.lens=lens;
  const sw=new T.Mesh(new T.CylinderGeometry(.0062,.0068,.004,16),rub);g.add(sw);g.userData.sw=sw;return g})();
 const TA=1.12,ta=X.clone().multiplyScalar(Math.sin(TA)).addScaledVector(F,Math.cos(TA)).normalize(),tc=at(.084,.0325,.002);
 {const o=rod(ta,tc,.0163,.14);const out=X.clone().addScaledVector(N,.35);out.addScaledVector(o.a,-out.dot(o.a)).normalize();o.tip=o.c.clone().addScaledVector(o.a,.034).addScaledVector(out,.026);item('torch',o,tq);IT.torch.o.children[0].position.y+=.028;/* held a little back from the lamp */
  const loc=out.applyQuaternion(IT.torch.q.clone().invert()),sw=tq.userData.sw;sw.position.set(loc.x*.0172,.006,loc.z*.0172);sw.quaternion.setFromUnitVectors(new V3(0,1,0),new V3(loc.x,0,loc.z).normalize());IT.torch.lens=IT.torch.o.children[0].userData.lens;POSE.press=POSE.torch.slice();POSE.press[2]+=.10;POSE.press[3]+=.16}
 // the card goes between the pads of the thumb and the first two fingers
 {const p=POSE.pinch,a=chain(1,[...p.slice(0,4)]),b=chain(2,[...p.slice(4,8)]),c=chain(3,[...p.slice(8,12)]),f=b[2].clone().lerp(b[3],.7).lerp(c[2].clone().lerp(c[3],.7),.45),t=a[2].clone().lerp(a[3],.7),n=f.clone().sub(t).normalize(),l=F.clone().multiplyScalar(.75).addScaledVector(N,.5).addScaledVector(X,.3);l.addScaledVector(n,-l.dot(n)).normalize();
  const k=card();k.children[k.children.length-1].removeFromParent();k.scale.setScalar(.43);const h=new T.Group();h.add(fit(k));h.visible=false;const z=new V3().crossVectors(l,n);IT.card={o:h,c:f.clone().lerp(t,.5).addScaledVector(l,.030).sub(wr),q:new Q().setFromRotationMatrix(new T.Matrix4().makeBasis(l.clone().negate(),n.clone().negate(),z)),flat:1};POSE.card=p}

 /* ---- one arm */
 const lu=B.upper.rp.distanceTo(B.fore.rp),ll=B.fore.rp.distanceTo(wr),bend=(()=>{const a=wr.clone().sub(B.upper.rp).normalize(),e=B.fore.rp.clone().sub(B.upper.rp);return e.addScaledVector(a,-e.dot(a)).normalize()})();
 const qu=basis(B.fore.rp.clone().sub(B.upper.rp),bend).invert(),qf=basis(wr.clone().sub(B.fore.rp),bend).invert(),fdir=wr.clone().sub(B.fore.rp).normalize(),SH=new V3(.17,-.27,.12),REACH=lu+ll-.012;
 const ori=(d,n)=>basis(new V3(...d),new V3(...n)).multiply(qR);
 const mk=(g,side)=>{const grp=new T.Group();grp.scale.x=side;grp.add(g.scene);root.add(grp);return{g:grp,B:g.B,side,p:new V3(.24,-.62,-.2),q:ori([0,.2,-1],[-.6,-.7,0]),f:POSE.relax.slice(),vp:new V3(),sp:new V3(.24,-.62,-.2),pole:new V3(.95,-.75,.2),item:null,act:null,grow:1}};
 const Rt=mk(R0,1),Lt=mk(L0,-1);for(const k of['fuse','salt','card'])Rt.g.add(IT[k].o);Lt.g.add(IT.torch.o);
 const e1=new V3(),e2=new V3(),e3=new V3(),qa=new Q(),qb=new Q(),qc=new Q(),qd=new Q(),mm=new T.Matrix4(),bq=(q,d,n)=>{e1.copy(d).normalize();e2.copy(n).addScaledVector(e1,-n.dot(e1)).normalize();e3.crossVectors(e1,e2);return q.setFromRotationMatrix(mm.makeBasis(e1,e2,e3))};
 const W_=new V3(),dv=new V3(),pv=new V3(),el=new V3(),tv=new V3();
 const write=b=>b.o.quaternion.copy(b.par?qa.copy(b.par.D).multiply(b.par.rq).invert():qa.copy(b.B0)).multiply(b.D).multiply(b.rq);
 for(const A of[Rt,Lt]){const u=A.B.upper;u.B0=new Q().setFromRotationMatrix(A.B.ri.clone())}
 const qw=new Q(),qh=new Q();const solve=(A,p,q0,f)=>{const b=A.B,q=qw.copy(q0);let d,S;
  for(let n=0;n<4;n++){
  W_.copy(G).applyQuaternion(q).negate().add(p);// wrist
  dv.copy(W_).sub(SH);d=dv.length();dv.divideScalar(d);S=tv.copy(SH);if(d>REACH)S.addScaledVector(dv,d-REACH),d=REACH;/* the shoulder gives a little */
  pv.copy(A.pole).addScaledVector(dv,-A.pole.dot(dv)).normalize();const x=(lu*lu-ll*ll+d*d)/(2*d),h=Math.sqrt(Math.max(0,lu*lu-x*x));el.copy(S).addScaledVector(dv,x).addScaledVector(pv,h);
  // a wrist only bends so far: past that the whole hand turns with the forearm, about what it holds
  if(A===Lt||n===3)break;const BENT=A.item==='card'?.95:.62;e1.copy(W_).sub(el).normalize();e2.copy(F).applyQuaternion(q);const an=Math.acos(cl(e1.dot(e2),-1,1));if(an<=BENT+.01)break;e3.crossVectors(e2,e1).normalize();q.premultiply(qh.setFromAxisAngle(e3,an-BENT))}
  b.upper.D.copy(bq(qa,v1.copy(el).sub(S),pv)).multiply(qu);b.fore.D.copy(bq(qa,v1.copy(W_).sub(el),pv)).multiply(qf);
  // the hand's turn about the forearm is shared along it, as the two bones there do
  qb.copy(b.fore.D).invert().multiply(q);let tw=2*Math.atan2(qb.x*fdir.x+qb.y*fdir.y+qb.z*fdir.z,qb.w);if(tw>PI)tw-=2*PI;if(tw<-PI)tw+=2*PI;const base=b.fore.D;
  qc.copy(base).multiply(qd.setFromAxisAngle(fdir,tw*.62));b.twist.D.copy(qc);b.fore.D.multiply(qd.setFromAxisAngle(fdir,tw*.18));b.hand.D.copy(q);
  b.upper.o.position.copy(v1.copy(S).applyMatrix4(b.ri));write(b.upper);write(b.fore);write(b.twist);write(b.hand);
  for(let k=1;k<5;k++){const m=b['m'+k];m.D.copy(q);if(k>2){/* the palm cups a little as the outer fingers close */const c=f[k*4+1];m.D.multiply(qd.setFromAxisAngle(ax[k+1][0],cl(c)*(k-2)*.07))}write(m)}
  for(let k=1;k<6;k++)for(let j=0;j<3;j++){const o=b[`f${k}${j+1}`],a=f.subarray((k-1)*4,k*4);o.D.copy(o.par.D).multiply(joint(q1,k,j,a));write(o)}
  if(A.item){const i=IT[A.item];i.o.position.copy(i.c).applyQuaternion(q).add(W_);i.o.quaternion.copy(q).multiply(i.q);if(A.grow<1)i.o.scale.setScalar(A.grow);else i.o.scale.setScalar(1)}};

 /* ---- moves */
 const reachP=(w,back=0)=>{/* a point in the room, as the hand sees it: same place on the screen, as far out as the arm goes */const p=cam.worldToLocal(w.clone());p.x/=K;p.y/=K;if(p.z>-.28){p.z=-.28}
  p.x=cl(p.x,-.5,.62);p.y=cl(p.y,-.62,.34);let a=.05,b=1;const M=REACH+.045;if(v1.copy(p).sub(SH).length()>M){for(let i=0;i<14;i++){const m=(a+b)/2;v1.copy(p).multiplyScalar(m).sub(SH).length()>M?b=m:a=m}p.multiplyScalar(a)}p.z+=back;return p};
 const key=(t,p,o,f,x={})=>({t,p:Array.isArray(p)?new V3(...p):p,q:o.isQuaternion?o:ori(...o),f:POSE[f],...x});
 const LOW=[[.27,-.60,-.22],[[-.1,.1,-1],[-.75,-.6,.1]]],GRAB=[[-.12,-.22,-.95],[-.55,-.72,.25]],CARRY=[[-.42,.42,-.80],[-.62,.30,.60]];
 const play=(A,keys,done)=>{A.act&&A.act.done&&A.act.done();A.act={t:0,i:0,k:[{t:0,p:A.p.clone(),q:A.q.clone(),f:A.f.slice()},...keys],done}};
 const setItem=(A,n)=>{if(A.item===n)return;if(A.item)IT[A.item].o.visible=false;A.item=n;if(n)IT[n].o.visible=true};
 // lower whatever the right hand carries before it does something else
 const stow=s=>Rt.item?[key(.15,LOW[0],LOW[1],Rt.item==='fuse'?'fuse':'relax',{on:()=>setItem(Rt,s||null)})]:(setItem(Rt,s||null),[]);
 // a thing taken from further off than the arm is long starts at the size it had there
 const far=w=>cl(.62/Math.max(.62,w.distanceTo(cam.getWorldPosition(new V3()))),.5,1);
 const T0=k=>k.length?.15:0;
 const act={
  /* pick something up: reach, close the fingers on it, bring it up to look at. got() is the moment it leaves its place */
  take(kind,w,got){const pre=stow(null),t=T0(pre),fn=()=>reachP(w);let g=0;const once=()=>{if(!g){g=1;got&&got()}};
   const k=[...pre,key(t+.24,fn,GRAB,'reach'),key(t+.35,fn,GRAB,kind,{on:()=>{setItem(Rt,kind);Rt.grow=far(w);once()}})];
   if(kind==='fuse')k.push(key(t+.72,[.10,-.135,-.40],[[-.75,.35,-.55],[-.35,.35,.86]],'fuse',{arc:.03}),key(t+1.12,[.11,-.140,-.40],[[-.70,.45,-.55],[-.35,.25,.90]],'fuse'));
   else k.push(key(t+.75,[.10,-.125,-.36],[[-.62,.30,-.72],[-.72,.15,.68]],'card',{arc:.03}),key(t+1.45,[.105,-.120,-.355],[[-.66,.27,-.70],[-.70,.12,.70]],'card'),key(t+1.85,LOW[0],LOW[1],'card',{on:()=>setItem(Rt,null)}));
   play(Rt,k,once)},
  /* the drawer slides open by itself; the hand only comes for the smelling salts: down into it, round the bottle, away into the pocket */
  pocket(inside,got){const pre=stow(null),t=Math.max(.16,T0(pre)),n=()=>reachP(inside()),DN=[[-.10,-.62,-.78],[-.35,-.70,.55]];let g=0;const once=()=>{if(!g){g=1;got&&got()}};
   play(Rt,[...pre,key(t+.30,n,DN,'reach',{arc:.05}),key(t+.44,n,DN,'salt',{on:()=>{setItem(Rt,'salt');Rt.grow=far(inside());once()}}),key(t+.76,[.13,-.17,-.38],[[-.72,.42,-.55],[-.40,.30,.86]],'salt',{arc:.03}),key(t+.96,[.15,-.19,-.36],[[-.66,.40,-.62],[-.40,.24,.89]],'salt'),key(t+1.26,LOW[0],LOW[1],'salt',{on:()=>setItem(Rt,null)})],once)},
  /* push the fuse home. hit() is the moment it seats */
  fit(w){const UP=[[-.42,.06,-.90],[-.90,.05,.42]],fn=b=>()=>reachP(w,b);
   play(Rt,[key(.20,fn(.09),UP,'fuse',{arc:.02}),key(.34,fn(.03),UP,'fuse',{lin:1}),key(.40,fn(0),UP,'fuse',{on:()=>setItem(Rt,null)}),key(.52,fn(-.012),UP,'open'),key(.62,fn(-.02),UP,'open'),key(1.0,LOW[0],LOW[1],'relax')])},
  /* throw the smelling salts: up by the shoulder, over and through. away(p) is the moment it leaves the fingers, with the place in the room */
  toss(away){const pre=stow('salt'),t=T0(pre);
   play(Rt,[...pre,key(t+.17,[.27,.035,-.20],[[.12,.90,.42],[-.35,.35,-.87]],'salt',{arc:.02}),key(t+.285,[.055,.015,-.56],[[-.10,.45,-.89],[-.20,-.86,-.46]],'salt',{lin:1,on:()=>{const p=IT.salt.o.position.clone();p.x*=K;p.y*=K;setItem(Rt,null);away&&away(cam.localToWorld(p))}}),key(t+.36,[-.05,-.10,-.58],[[-.30,-.15,-.94],[-.25,-.95,.10]],'open',{lin:1}),key(t+.52,[-.10,-.24,-.46],[[-.40,-.50,-.77],[-.30,-.80,.50]],'open'),key(t+.95,LOW[0],LOW[1],'relax')]);return t+.285},
  /* one finger on a button */
  press(w){const pre=stow(null),t=T0(pre),PT=[[-.20,.50,-.84],[-.60,-.75,-.30]],fn=b=>()=>{const p=reachP(w);p.x+=.058;p.y-=.035;p.z+=.10+b;return p};
   play(Rt,[...pre,key(t+.20,fn(.07),PT,'point',{arc:.02}),key(t+.30,fn(0),PT,'point',{lin:1}),key(t+.42,fn(-.006),PT,'point'),key(t+.56,fn(.08),PT,'point'),key(t+.92,LOW[0],LOW[1],'relax')])},
  /* the card through the reader, top to bottom */
  swipe(w){const pre=stow('card'),t=T0(pre),C=[[-.30,.48,-.82],[-.62,-.74,-.22]],fn=(y,b)=>()=>{const p=reachP(w,b);p.x+=.062;p.y+=y;return p};
   play(Rt,[...pre,key(t+.28,fn(.055,.07),C,'card',{arc:.03}),key(t+.38,fn(.055,.0),C,'card'),key(t+.56,fn(-.065,0),C,'card'),key(t+.70,fn(-.08,.09),C,'card'),key(t+1.05,LOW[0],LOW[1],'card',{on:()=>setItem(Rt,null)})])},
  /* out of a locker: palm against the door */
  push(){const PU=[[-.10,.90,-.42],[-.05,-.42,-.90]];if(Rt.item)return;Rt.p.set(.12,-.20,-.27);Rt.sp.copy(Rt.p);Rt.q.copy(ori(...PU));play(Rt,[key(.10,[.10,-.10,-.36],PU,'open'),key(.34,[.13,-.09,-.55],PU,'open'),key(.46,[.16,-.11,-.54],PU,'open'),key(.85,LOW[0],LOW[1],'relax')])},
  click(){Lt.clk=.16}};

 /* ---- every frame */
 let yaw=null,pit=0,sx=0,sy=0,run=0,walk=0,clock=0,was=false,lit=1;const tp=new V3(),tq_=new Q(),tf=new Float32Array(20),off=new V3(),eu=new T.Euler(),bp=new V3(),qs=new Q();
 const LQ=ori([-.30,-.36,-.88],[-.80,-.36,.42]),LP=new V3(.205,-.198,-.40),CP=new V3(.215,-.195,-.40),CQ=ori(...CARRY),LWQ=ori(...LOW[1]),LWP=new V3(...LOW[0]),RP=new V3(.20,-.235,-.38),RQ=ori([-.35,.50,-.80],[-.90,-.10,.35]);
 // turn the torch hand so the beam points where you look
 {const a=ta.clone().applyQuaternion(LQ),q=new Q().setFromUnitVectors(a,new V3(-.10,.05,-1).normalize());LQ.premultiply(q).premultiply(new Q().setFromAxisAngle(new V3(-.10,.05,-1).normalize(),1.5))}
 const spring=(A,p,dt,w)=>{/* follows with a little weight; exact for any frame length */const e=Math.exp(-w*dt);for(const c of'xyz'){const x=A.sp[c]-p[c],v=A.vp[c]+w*x;A.sp[c]=p[c]+(x+v*dt)*e;A.vp[c]=(A.vp[c]-w*v*dt)*e}};
 /* s: play (are the arms in the picture), carry (a fuse), torch, yaw, pitch, bob, run 0-1, moving */
 function update(dt,s){
  root.visible=!!s.play;if(!s.play){if(was){Rt.act&&Rt.act.done&&Rt.act.done();Rt.act=null;setItem(Rt,null)}was=false;return}
  dt=Math.min(dt,.05);clock+=dt;
  if(!was){was=true;yaw=s.yaw;pit=s.pitch;for(const A of[Rt,Lt]){if(A.act)continue;A.p.copy(LWP);A.sp.copy(LWP);A.vp.set(0,0,0);A.q.copy(LWQ)}setItem(Lt,'torch')}
  // the arms trail a turn of the head and drift with the breath and the steps
  let dy=s.yaw-yaw;dy=Math.atan2(Math.sin(dy),Math.cos(dy));const dp=s.pitch-pit;yaw=s.yaw;pit=s.pitch;const k=1-Math.exp(-dt*9);sx+=(cl(dy/Math.max(dt,.004)*.010,-.045,.045)-sx)*k;sy+=(cl(dp/Math.max(dt,.004)*.010,-.035,.035)-sy)*k;
  run+=((s.run||0)-run)*(1-Math.exp(-dt*7));walk+=((s.moving?1:0)-walk)*(1-Math.exp(-dt*8));
  const ph=s.bob*.5,br=Math.sin(clock*1.35),st=Math.sin(ph),dn=Math.abs(Math.cos(ph));
  Rt.grow+=(1-Rt.grow)*(1-Math.exp(-dt*9));if(Rt.grow>.995)Rt.grow=1;
  for(const A of[Rt,Lt]){const L=A===Lt,m=L?1:-1;let f;
   if(A.act){const a=A.act;a.t+=dt;while(a.i<a.k.length-1&&a.t>=a.k[a.i+1].t){a.i++;const o=a.k[a.i];if(o.on)o.on();if(A.act!==a)break}
    if(A.act===a&&a.i>=a.k.length-1){const e=a.k[a.i];A.act=null;a.done&&a.done();tp.copy(typeof e.p==='function'?e.p():e.p);tq_.copy(e.q);tf.set(e.f)}
    else if(A.act===a){const c=a.k[a.i],n=a.k[a.i+1],u=cl((a.t-c.t)/(n.t-c.t)),w=n.lin?u*u*(1.6-.6*u):mj(u);bp.copy(typeof c.p==='function'?c.p():c.p);tp.copy(typeof n.p==='function'?n.p():n.p);tp.lerpVectors(bp,tp,w);if(n.arc)tp.y+=Math.sin(u*PI)*n.arc;tq_.slerpQuaternions(c.q,n.q,w);for(let i=0;i<20;i++)tf[i]=c.f[i]+(n.f[i]-c.f[i])*ss(.05,.95,u)}f=.35}
   if(!A.act){f=1;if(L){tp.copy(LP);tq_.copy(LQ);tf.set(A.clk>0?POSE.press:POSE.torch);tp.z+=run*.02}
    else if(s.carry){if(!A.item)setItem(A,'fuse');tp.copy(CP);tq_.copy(CQ);tf.set(POSE.fuse);tp.y-=run*.03}
    else{if(A.item&&!s.carry)setItem(A,null);const r=ss(.25,.9,run);tp.lerpVectors(LWP,RP,r);tq_.slerpQuaternions(LWQ,RQ,r);for(let i=0;i<20;i++)tf[i]=POSE.relax[i]+(POSE.fist[i]*.8-POSE.relax[i])*r}}
   if(A.clk>0){A.clk-=dt;tp.y-=.004;tp.z+=.003}
   const act_=!!A.act;spring(A,tp,dt,act_?46:15);A.p.copy(A.sp);const qk=1-Math.exp(-dt*(act_?34:11)),fk=1-Math.exp(-dt*(act_?30:14));A.q.slerp(tq_,qk);for(let i=0;i<20;i++)A.f[i]+=(tf[i]-A.f[i])*fk;
   const pump=run*st*m;off.set((sx+st*.0055*walk)*A.side*f,sy*f+br*.0022*f-(dn*(.007+.010*run))*walk*f+(L?0:pump*.055*(s.carry?.35:1))*f+(L?pump*.012:0),(L?pump*.014:-pump*.075*(s.carry?.3:1))*f);
   tp.copy(A.p).add(off);qs.setFromEuler(eu.set((sy*1.6+br*.006+(L?0:pump*.25))*f,sx*1.8*A.side*f,(st*.018*walk+sx*.8)*A.side*f)).multiply(A.q);
   const seen=tp.y>-.52||act_;A.g.visible=seen;if(seen)solve(A,tp,qs,A.f)}
  lit+=((s.torch?1:0)-lit)*(1-Math.exp(-dt*40));HB.value.set(s.glow*lit,-.12,0,0);IT.torch.lens.material.color.setRGB(3.2*lit+.05,2.9*lit+.05,2.3*lit+.055)}
 return{root,update,dbg:{LQ,LP,CP,CQ,ta,HB},act,arms:{R:Rt,L:Lt},POSE,IT,reset(){Rt.act=null;Rt.p.copy(LWP);setItem(Rt,null);was=false},busy:()=>!!Rt.act}}
