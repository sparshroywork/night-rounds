/* Sister Agnes' soaked hair, crooked cap and cracked nails, and the marks on her skin and gown. Built by tools/blender/agnes_hair.py.
   Hide these old meshes of nurse.glb: "Hair" and "Cap" (visible=false). The scalp and bun painted on the body mesh stay: the new hair covers them.
     const hair=await loadHair({T,gl,tex,patch,low}); hair.attach(g.scene) once, before she is posed; scene.add(hair.node);
     each frame, after the bones are written and world matrices updated: hair.update(dt,t,headBone.matrixWorld,velocity)   (head and velocity may be left out)
     hair.rim.value = faint red edge in the dark (0..1). hair.reset() after a teleport is automatic.
     const wet=wetBody({T,tex,low}); wet(material) last, after patch() and your own onBeforeCompile, on the body material (needs .map). */
const NH=[1.475,1.40,1.33,1.26,1.18,1.09],NG=12,NN=NH.length,cl=(x,a=0,b=1)=>x<a?a:x>b?b:x;
const tab=(x,t)=>{if(x<=t[0][0])return t[0];for(let i=1;i<t.length;i++)if(x<t[i][0]){const a=t[i-1],b=t[i],k=(x-a[0])/(b[0]-a[0]);return a.map((v,j)=>v+(b[j]-v)*k)}return t[t.length-1]};
// her trunk, in the model at rest: height, half width, half depth, middle (z ahead)
const TRUNK=[[1.0,.150,.108,.055],[1.18,.168,.128,.060],[1.25,.180,.112,.060],[1.29,.182,.096,.062],[1.33,.122,.072,.070],[1.37,.066,.062,.088],[1.41,.056,.056,.090]];
const HAIRLINE=[[0,22],[30,20],[44,17],[54,6],[64,-12],[78,-30],[180,-36]];   // where the old scalp is cut: under the new forehead in front, under the new hair elsewhere
const FACE=[[1.30,.030],[1.35,.052],[1.40,.060],[1.44,.066],[1.50,.068]];

export async function loadHair({T,gl,tex,patch=m=>m,low=false,url='assets/hd/hair.glb'}){
  const[g,ta,tc]=await Promise.all([gl.loadAsync(url),tex('hair_a.webp',{an:8}),tex('hair_cap.webp',{srgb:true,an:4})]);
  for(const t of[ta,tc])if(t.flipY){t.flipY=false;t.needsUpdate=true}
  const node=new T.Group();node.name='agnes-hair';node.matrixAutoUpdate=node.matrixWorldAutoUpdate=false;
  g.scene.updateMatrixWorld(true);let hair,cap;const nails=[];
  g.scene.traverse(o=>{if(!o.isMesh)return;const n=o.name;o.geometry.applyMatrix4(o.matrixWorld);if(n==='hair')hair=o;else if(n==='cap')cap=o;else nails.push(o)});
  const geo=hair.geometry,P=geo.attributes.position,N=P.count,col=geo.attributes.color;geo.setAttribute('aHc',col);geo.deleteAttribute('color');
  // ---- 12 guides round her head, 6 points down each; every vertex follows its two nearest
  const rest=[];for(let i=0;i<NG*NN;i++)rest.push(new T.Vector3());const cnt=new Float32Array(NG*NN),ag=new Float32Array(N*4);
  const A0=30,A1=330,az=(x,z)=>{let a=Math.atan2(x,z-.09)*180/Math.PI;if(a<0)a+=360;return cl((cl(a,A0,A1)-A0)/(A1-A0)*(NG-1),0,NG-1.001)};
  const lv=y=>{for(let i=1;i<NN;i++)if(y>NH[i])return i-1+cl((NH[i-1]-y)/(NH[i-1]-NH[i]));return NN-1};
  for(let i=0;i<N;i++){const x=P.getX(i),y=P.getY(i),z=P.getZ(i),a=az(x,z),ga=Math.floor(a),n=lv(y);ag.set([ga,a-ga,Math.min(n,NN-1.001),0],i*4);
    const j=Math.round(a)*NN+Math.round(n);if(Math.abs(y-NH[Math.round(n)])<.035){rest[j].x+=x;rest[j].z+=z;cnt[j]++}}
  for(let gI=0;gI<NG;gI++)for(let n=0;n<NN;n++){const j=gI*NN+n;if(cnt[j]>2){rest[j].x/=cnt[j];rest[j].z/=cnt[j]}else{const a=(A0+(A1-A0)*gI/(NG-1))*Math.PI/180;if(n)rest[j].copy(rest[j-1]);else rest[j].set(Math.sin(a)*.1,0,.09+Math.cos(a)*.1)}rest[j].y=NH[n]}
  // smooth strand direction for every vertex (root to tip), from the way v runs over the triangles
  {const uv=geo.attributes.uv,ix=geo.index,t=new Float32Array(N*3),I=[0,0,0];for(let f=0;f<ix.count;f+=3){for(let k=0;k<3;k++)I[k]=ix.getX(f+k);const[a,b,c]=I,u1=uv.getX(b)-uv.getX(a),v1=uv.getY(b)-uv.getY(a),u2=uv.getX(c)-uv.getX(a),v2=uv.getY(c)-uv.getY(a),d=Math.sign(u1*v2-u2*v1)||1;let q=['getX','getY','getZ'].map(g=>((P[g](c)-P[g](a))*u1-(P[g](b)-P[g](a))*u2)*d);const l=Math.hypot(...q)||1;for(const i of I)for(let k=0;k<3;k++)t[i*3+k]+=q[k]/l}
   for(let i=0;i<N;i++){const l=Math.hypot(t[i*3],t[i*3+1],t[i*3+2])||1;for(let k=0;k<3;k++)t[i*3+k]/=l}geo.setAttribute('aHt',new T.BufferAttribute(t,3))}
  geo.setAttribute('aHg',new T.BufferAttribute(ag,4));
  const D=rest.map(()=>new T.Vector3()),rim={value:0},U={uHD:{value:D},uHt:{value:0},uHr:rim};
  const VS=`attribute vec4 aHg;attribute vec4 aHc;varying vec4 vHc;uniform vec3 uHD[${NG*NN}];uniform float uHt;
   vec3 hrD(vec4 g){int a=int(g.x+.5)*${NN},b=a+${NN},n=int(g.z),p=max(n-1,0),q=n+1,r=min(n+2,${NN-1});float f=g.z-float(n),h=g.y*g.y*(3.-2.*g.y);   // cubic down the strand: no corners
    vec4 w=vec4(((-f+2.)*f-1.)*f,((3.*f-5.)*f)*f+2.,((-3.*f+4.)*f+1.)*f,((f-1.)*f)*f)*.5;
    return mix(uHD[a+p]*w.x+uHD[a+n]*w.y+uHD[a+q]*w.z+uHD[a+r]*w.w,uHD[b+p]*w.x+uHD[b+n]*w.y+uHD[b+q]*w.z+uHD[b+r]*w.w,h);}\n`;
  const VB=`#include <begin_vertex>\nvHc=aHc;transformed+=hrD(aHg);{float k=aHg.z*.0009+step(.4,aHc.b)*step(aHc.b,.6)*aHc.g*.004;transformed+=k*vec3(sin(uHt*1.9+position.y*21.+aHc.r*40.),0.,cos(uHt*1.6+position.x*37.+aHc.r*31.));}`;
  // small mips lose thin strands: give cover back with distance, then sharpen to one pixel for alpha to coverage
  const AL=`vec4 hA=texture2D(map,vMapUv);float hU=step(.7,vHc.b);{vec2 q=vMapUv*vec2(textureSize(map,0));float l=max(0.,.5*log2(max(dot(dFdx(q),dFdx(q)),dot(dFdy(q),dFdy(q)))));hA.a=mix(hA.a*(1.+l*.38),1.,hU);}`;
  const m=new T.MeshStandardMaterial({name:'agnes-hair',map:ta,roughness:.42,metalness:0,side:T.DoubleSide,alphaTest:.5,alphaToCoverage:true});patch(m);
  const prev=m.onBeforeCompile,pk=m.customProgramCacheKey;
  m.onBeforeCompile=(s,r)=>{prev&&prev.call(m,s,r);Object.assign(s.uniforms,U);s.vertexShader='attribute vec3 aHt;varying vec3 vHt;\n'+VS+s.vertexShader.replace('#include <begin_vertex>',VB+'vHt=normalMatrix*aHt;');
    s.fragmentShader='varying vec4 vHc;varying vec3 vHt;uniform float uHr;\n'+s.fragmentShader
    .replace('#include <lights_physical_pars_fragment>',`#include <lights_physical_pars_fragment>
     vec3 hT,hSp;float hOc;
     /* wet strands: light runs along them in two lobes, one white and sharp, one red and wide, and shines through at the edges */
     void RE_Hair(const in IncidentLight L,const in vec3 gp,const in vec3 gn,const in vec3 gv,const in vec3 gc,const in PhysicalMaterial mt,inout ReflectedLight R){
      vec3 l=L.direction,h=normalize(l+gv);float tl=dot(hT,l),nl=dot(gn,l),w=saturate(nl*.7+.3);
      R.directDiffuse+=L.color*BRDF_Lambert(mt.diffuseColor)*w*sqrt(max(0.,1.-tl*tl))*hOc;
      vec3 t1=normalize(hT+gn*(hSp.x*.50-.32+hSp.z)),t2=normalize(hT+gn*(hSp.x*.4-.02+hSp.z));float a=dot(t1,h),b=dot(t2,h),sa=sqrt(max(0.,1.-a*a)),sb=sqrt(max(0.,1.-b*b)),v=smoothstep(-.15,.35,nl);
      R.directSpecular+=L.color*(vec3(.90,.92,.92)*pow(sa,220.)*.050*hSp.y*hSp.y*hSp.y+vec3(.30,.125,.085)*pow(sb,30.)*.0042)*v*hOc;
      float th=pow(saturate(dot(-l,gv)),5.);R.directSpecular+=L.color*vec3(.40,.17,.10)*th*(1.-abs(dot(gn,gv))*.6)*.022*hOc;}
     #undef RE_Direct
     #define RE_Direct RE_Hair`)
    .replace('#include <map_fragment>',AL+`diffuseColor.a=hA.a;{float s=hA.r,k=mix(vHc.r,.25,hU);hOc=mix(.30+.70*k,.32,hU)*(.45+.55*s);diffuseColor.rgb=mix(vec3(.0024,.0013,.0011),vec3(.0105,.0042,.0030),s*s*k)*(1.+.3*vHc.g);hSp=vec3(hA.b,(.35+.65*s)*mix(.45,1.1,fract(vHc.r*37.)),(fract(vHc.r*91.)-.5)*.55);}`)
    .replace('#include <normal_fragment_maps>',`{hT=normalize(vHt+vec3(1e-6));vec3 bu=normalize(cross(hT,normal));if(dot(bu,dFdx(-vViewPosition)*dFdx(vMapUv.x)+dFdy(-vViewPosition)*dFdy(vMapUv.x))<0.)bu=-bu;float q=(hA.g*2.-1.)*.8;normal=normalize(normal*sqrt(1.-q*q)+bu*q);hT=normalize(hT+bu*(hA.b-.5)*.16);}`)
    .replace('#include <opaque_fragment>','outgoingLight+=vec3(.55,.62,.66)*uHr*.03*pow(1.-abs(dot(normal,normalize(vViewPosition))),2.);\n#include <opaque_fragment>')};
  m.customProgramCacheKey=()=>(pk?pk.call(m):'')+'|hair1';
  hair.material=m;hair.castShadow=true;hair.receiveShadow=true;hair.frustumCulled=false;
  const dm=new T.MeshDepthMaterial({depthPacking:T.RGBADepthPacking,map:ta,alphaTest:.5,side:T.DoubleSide});
  dm.onBeforeCompile=s=>{Object.assign(s.uniforms,U);s.vertexShader=VS+s.vertexShader.replace('#include <begin_vertex>',VB);s.fragmentShader='varying vec4 vHc;\n'+s.fragmentShader.replace('#include <map_fragment>',AL+'diffuseColor.a=hA.a;')};hair.customDepthMaterial=dm;
  cap.material=new T.MeshStandardMaterial({name:'agnes-cap',map:tc,roughness:.88,side:T.DoubleSide});patch(cap.material);cap.castShadow=cap.receiveShadow=true;cap.frustumCulled=false;
  const nm=new T.MeshStandardMaterial({name:'agnes-nail',color:0x3a3020,roughness:.28,side:T.DoubleSide});patch(nm);
  {const p=nm.onBeforeCompile,k=nm.customProgramCacheKey;nm.defines={...nm.defines,USE_UV:''};nm.onBeforeCompile=(s,r)=>{p&&p.call(nm,s,r);s.fragmentShader=s.fragmentShader.replace('#include <color_fragment>','#include <color_fragment>\n{float a=vUv.y,b=vUv.x;float c=smoothstep(.02,.0,abs(b-.36-.10*sin(a*9.)-.04*sin(a*31.)))*step(.35,a);diffuseColor.rgb*=mix(.25,1.25,smoothstep(.0,.35,a))*(.8+.2*sin(b*60.));diffuseColor.rgb*=1.-.9*c;diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.05,.007,.004),smoothstep(.35,.0,a)*.7);}')};nm.customProgramCacheKey=()=>(k?k.call(nm):'')+'|nail'}
  for(const o of[hair,cap]){o.position.set(0,0,0);o.quaternion.identity();o.scale.set(1,1,1);o.updateMatrix();o.matrixAutoUpdate=o.matrixWorldAutoUpdate=false;node.add(o)}

  // ---- movement
  const B={},M4=()=>new T.Matrix4(),nM=M4(),nI=M4(),cM=M4(),cI=M4(),v=new T.Vector3(),w=new T.Vector3(),hI=M4(),kI=M4(),oI=M4(),dM=M4();
  const X=rest.map(p=>p.clone()),O=rest.map(p=>p.clone()),R=rest.map(p=>p.clone());let first=true;const last=new T.Vector3(),bf=new T.Vector3();
  const LEN=rest.map((p,i)=>i%NN?p.distanceTo(rest[i-1]):0);
  function attach(root){root.updateMatrixWorld(true);const inv=root.matrixWorld.clone().invert(),bones={};root.traverse(o=>{if(o.isBone)bones[o.name.replace(/[.-]/g,'')]=o});
    const rel=b=>inv.clone().multiply(b.matrixWorld).invert();B.head=bones.head;B.chest=bones.chest1||bones.chest;hI.copy(rel(B.head));kI.copy(rel(B.chest));
    for(const o of nails){const b=bones[o.name.slice(5).replace(/[.-]/g,'')];if(!b){console.warn('no bone for',o.name);continue}o.position.set(0,0,0);o.quaternion.identity();o.scale.set(1,1,1);o.geometry.applyMatrix4(rel(b));o.material=nm;o.castShadow=true;o.frustumCulled=false;b.add(o)}
    root.traverse(o=>{if(o.isMesh&&(/^(Hair|Cap)/.test(o.name)||/^(Hair|Cap)$/.test(o.parent?.name||'')))o.visible=false});
    // her old painted hair is a thick shell round the skull: take it out where the new under-layer covers it (also from her shadow)
    root.traverse(o=>{if(!o.isSkinnedMesh||!/^OldLady/.test(o.name)||o.userData.cutHair)return;o.userData.cutHair=true;const ge=o.geometry,ix=ge.index,n=ge.attributes.position.count,c=new Uint8Array(n),m=inv.clone().multiply(o.matrixWorld);
      for(let i=0;i<n;i++){o.getVertexPosition(i,v).applyMatrix4(m);if(v.y<1.40)continue;const x=v.x,y=v.y-1.5,z=v.z-.09,a=Math.abs(Math.atan2(x,z))*57.2958,e=Math.atan2(y,Math.hypot(x,z))*57.2958;c[i]=e>tab(a,HAIRLINE)[1]?1:0}
      const k=[];for(let i=0;i<ix.count;i+=3){const p=ix.getX(i),q=ix.getX(i+1),r=ix.getX(i+2);if(!(c[p]&&c[q]&&c[r]))k.push(p,q,r)}o.geometry=ge.clone();o.geometry.setIndex(k)});
    return api}
  // keep a point out of her trunk (in the model at rest, seen from the chest) and out of her face and skull (seen from the head)
  function keepOut(p,i){
    v.copy(p).applyMatrix4(cI);const g=rest[i],q=tab(v.y,TRUNK);
    if(v.y<1.40&&v.y>.95){const rz=tab(g.y,TRUNK),fr=Math.min(1.12,Math.max(1.01,Math.hypot(g.x/rz[1],(g.z-rz[3])/rz[2])));
      // locks that hang in front stay in front, those behind stay behind, however fast she turns or runs
      const ux=v.x/(q[1]*fr);if(v.y<1.33&&Math.abs(ux)<.97&&(g.z>.125||g.z<.03)){const e=Math.sqrt(1-ux*ux)*q[2]*fr,f=g.z>.125;if(f?v.z<q[3]+e:v.z>q[3]-e){const d=(f?q[3]+e:q[3]-e)-v.z,k=cl((.97-Math.abs(ux))/.35);v.z+=Math.sign(d)*Math.min(Math.abs(d),.010)*k;p.copy(v.applyMatrix4(cM));v.applyMatrix4(cI)}}
      const k=Math.hypot(v.x/q[1],(v.z-q[3])/q[2])/fr;if(k<1){const m=1/Math.max(k,.80);v.x*=m;v.z=(v.z-q[3])*m+q[3];p.copy(v.applyMatrix4(cM))}}
    v.copy(p).applyMatrix4(nI);
    if(v.y>1.36){const dx=v.x,dy=(v.y-1.5)*.85,dz=v.z-.09,d=Math.hypot(dx,dy,dz);if(d<.098){const k=.098/Math.max(d,1e-3);v.set(dx*k,1.5+dy*k/.85,.09+dz*k);p.copy(v).applyMatrix4(nM)}}
    if(v.z>.12&&v.y>1.31&&v.y<1.56){const f=tab(v.y,FACE)[1]+.006;if(Math.abs(v.x)<f){v.x=(g.x<0?-f:f);p.copy(v.applyMatrix4(nM))}}}
  function update(dt,t,head,vel){
    if(!B.head)return;dt=Math.min(dt||0,.05);U.uHt.value=(t||0)%1000;
    nM.multiplyMatrices(head||B.head.matrixWorld,hI);nI.copy(nM).invert();cM.multiplyMatrices(B.chest.matrixWorld,kI);cI.copy(cM).invert();const sc=nM.getMaxScaleOnAxis();
    for(let i=0;i<R.length;i++)R[i].copy(rest[i]).applyMatrix4(nM);
    v.set(0,1.5,.09).applyMatrix4(nM);if(first||v.distanceTo(last)>.8){first=false;for(let i=0;i<R.length;i++){X[i].copy(R[i]);O[i].copy(R[i])}oI.copy(nI);for(let k=0;k<30;k++)sub(sc,1/60,0)}
    last.set(0,1.5,.09).applyMatrix4(nM);dM.copy(oI).premultiply(nM);for(let i=0;i<X.length;i++){w.copy(X[i]).applyMatrix4(dM).sub(X[i]).multiplyScalar(.90);X[i].add(w);O[i].add(w)}oI.copy(nI);   // most of her head's movement carries the wet hair along
    const n=dt>0?Math.max(1,Math.round(dt*60)):0;for(let i=0;i<n;i++)sub(sc,Math.min(1/50,dt/n),1);
    for(let i=0;i<D.length;i++){if(i%NN===0){D[i].set(0,0,0);continue}w.copy(X[i]).applyMatrix4(nI).sub(rest[i]);const L=w.length();if(L>.55)w.multiplyScalar(.55/L);D[i].copy(w)}
    node.matrixWorld.copy(nM);for(const o of node.children)o.matrixWorld.copy(nM)}
  const PV=rest.map(p=>p.clone());
  function sub(sc,h,live){for(let i=0;i<X.length;i++)PV[i].copy(X[i]);                                                    // heavy, wet: little bounce
    for(let g=0;g<NG;g++){for(let n=0;n<NN;n++){const i=g*NN+n;if(!n){X[i].copy(R[i]);O[i].copy(R[i]);continue}
        w.copy(X[i]).sub(O[i]).multiplyScalar(live*.94);{const L=w.length();if(L>.028)w.multiplyScalar(.028/L)}O[i].copy(X[i]);X[i].add(w);X[i].y-=9.8*h*h*.75;X[i].lerp(R[i],n===1?.16:n===2?.04:.010)}
      for(let it=0;it<3;it++)for(let n=1;n<NN;n++){const i=g*NN+n;w.copy(X[i]).sub(X[i-1]);const L=w.length()||1e-6,l=LEN[i]*sc,e=(L-l)/L;if(n===1)X[i].addScaledVector(w,-e);else if(L>l||L<l*.5){X[i].addScaledVector(w,-e*.6);X[i-1].addScaledVector(w,e*.4)}if(it!==1){bf.copy(X[i]);keepOut(X[i],i);O[i].add(bf.subVectors(X[i],bf))}}}   // a push never adds speed
    // neighbours cling together, so the hair moves as one wet mass
    for(let n=1;n<NN;n++)for(let g=0;g<NG-1;g++){const a=g*NN+n,b=a+NN;w.copy(X[b]).sub(R[b]).sub(X[a]).add(R[a]).multiplyScalar(.10);X[a].add(w);X[b].sub(w)}
    if(live)for(let i=0;i<X.length;i++)if(i%NN>1){w.subVectors(X[i],PV[i]);const L=w.length();if(L>.032){X[i].copy(PV[i]).addScaledVector(w,.032/L);O[i].copy(X[i])}}   // never a jump
    for(let i=0;i<X.length;i++)if(i%NN){w.subVectors(X[i],X[i-1]);const L=w.length(),l=LEN[i]*sc*1.12;if(L>l){w.multiplyScalar(l/L-1);X[i].add(w);O[i].add(w)}}}   // never stretched
  const api={node,hair,cap,nails,attach,update,reset(){first=true},rim,material:m,points:X};return api}

/* Skin and gown: pale waxy bare arms and neck with dark veins, black fingertips, dried blood down the front, grime, damp sheen, torn hem. */
export function wetBody({T,tex,low=false}){
  const px=(r,g,b)=>{const t=new T.DataTexture(new Uint8Array([r,g,b,255]),1,1);t.needsUpdate=true;return t},U={uWA:{value:px(0,0,0)},uWB:{value:px(0,0,0)},uWk:{value:1}};
  const ready=Promise.all([tex('hair_body.webp',{an:4}),tex('hair_skin.webp',{an:4})]).then(([a,b])=>{for(const t of[a,b])if(t.flipY){t.flipY=false;t.needsUpdate=true}U.uWA.value=a;U.uWB.value=b}).catch(e=>console.warn('wetBody',e));
  const add=m=>{const prev=m.onBeforeCompile,pk=m.customProgramCacheKey;
    m.onBeforeCompile=(s,r)=>{prev&&prev.call(m,s,r);Object.assign(s.uniforms,U);const ag=s.fragmentShader.includes('vec3 agM');
      s.fragmentShader='uniform sampler2D uWA,uWB;uniform float uWk;\n'+s.fragmentShader
      .replace('#include <color_fragment>',`#include <color_fragment>
       vec3 wA=texture2D(uWA,vMapUv).rgb*uWk,wB=texture2D(uWB,vMapUv).rgb;if(wB.g>.6)discard;float wBare=smoothstep(.35,.65,wB.r),wHand=smoothstep(.15,.25,wB.g)*(1.-smoothstep(.38,.5,wB.g)),wSkin=max(wBare,wHand);
       {vec3 c=diffuseColor.rgb;float mo=wB.b;vec3 sk=vec3(.235,.222,.168)*(.78+.34*mo)*mix(vec3(1.),vec3(.80,.86,.92),smoothstep(.2,.8,wA.r+mo*.3));
        c=mix(c,sk,wBare);c=mix(c,c*vec3(.86,.84,.72),wHand);
        c=mix(c,c*vec3(.50,.40,.46),smoothstep(.02,.30,wA.r));c=mix(c,vec3(.030,.020,.034),smoothstep(.28,.95,wA.r)*.88);
        vec3 gr=mix(c*vec3(.34,.27,.18),mix(c*vec3(.42,.33,.26),vec3(.010,.008,.008),smoothstep(.3,.85,wA.b)),wSkin);c=mix(c,gr,wA.b);
        float bl=smoothstep(.12,.62,wA.g);c=mix(c,mix(vec3(.060,.0045,.0024),vec3(.017,.0020,.0014),smoothstep(.3,.95,wA.g)),bl*.93);c*=mix(1.,.62-.22*mo,1.-wSkin);c=mix(c,vec3(.006,.0032,.0026),smoothstep(.40,.47,wB.g)*(1.-smoothstep(.53,.58,wB.g)));diffuseColor.rgb=c;}`)
      .replace('#include <metalnessmap_fragment>',`#include <metalnessmap_fragment>
       roughnessFactor=mix(roughnessFactor,.66-.10*wB.b,wBare);roughnessFactor=mix(roughnessFactor,roughnessFactor*.85,wB.b*(1.-wSkin));roughnessFactor=mix(roughnessFactor,.66,smoothstep(.2,.7,wA.g));roughnessFactor=mix(roughnessFactor,.42,wHand*.6);`+(ag?'agM.b=max(agM.b,wBare);agM.g*=1.-wBare;':''))
      .replace('#include <lights_physical_fragment>','#include <lights_physical_fragment>\n{float d=1.-.75*smoothstep(.12,.6,wA.g);material.specularColorBlended*=d;}')
      .replace('#include <clearcoat_normal_fragment_begin>',(low?'':`{float hv=wA.r*.0008*wSkin;vec3 vp=-vViewPosition,sx=dFdx(vp),sy=dFdy(vp),r1=cross(sy,normal),r2=cross(normal,sx);float dt_=dot(sx,r1);vec3 gd=sign(dt_)*(dFdx(hv)*r1+dFdy(hv)*r2);normal=normalize(abs(dt_)*normal-gd);}\n`)+'#include <clearcoat_normal_fragment_begin>')};
    m.customProgramCacheKey=()=>(pk?pk.call(m):'')+'|wet1'+(low?'l':'');return m};
  add.ready=ready;add.amount=U.uWk;return add}
