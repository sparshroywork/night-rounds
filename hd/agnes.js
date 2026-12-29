import * as THREE from '../next/lib/three.nr.js';
import {loadHair,wetBody} from './agnes-hair.js';
import {loadFace} from './agnes-face.js';
// Night Nurse Agnes. No clips: every state is a pose with motion in it, the poses are blended by weight,
// and the legs and arms are solved on top. A planted foot is fixed in the world, so it can't slide at any speed.
const V=THREE.Vector3,Q=THREE.Quaternion,sin=Math.sin,cos=Math.cos,PI=Math.PI,TAU=PI*2;
const cl=(x,a=0,b=1)=>x<a?a:x>b?b:x,ss=(a,b,x)=>{x=cl((x-a)/(b-a));return x*x*(3-2*x)},mix=(a,b,k)=>a+(b-a)*k;
const HT=1.10,BALL=.108,HEEL=-.055,ANK=.074,LEG=.7495;                      // scale; foot and leg measures of the model
// eyelids, wide open and shut
const LIDS={uplidL:[[.6649,0,0,.7469],[.9631,0,0,.2691]],uplidR:[[.6649,-.0011,.0009,.7469],[.9631,-.0005,.0013,.2691]],lolidL:[[.8979,-.002,.0035,.4401],[.8038,-.0026,.0031,.5949]],lolidR:[[.8979,.002,-.0035,.4401],[.8038,.0026,-.0031,.5949]]};
// ---- pose: radians and metres of the model (before HT). +pitch leans or looks down, +yaw to her left, +roll to her right
// L and R: x is outward from the middle, y up, z ahead, from the chest (or from the head by `face`); d fingers, p palm, e elbow
const ARM={x:.27,y:-.40,z:.05,dx:.05,dy:-1,dz:.2,px:-1,py:0,pz:-.1,ex:.6,ey:-.2,ez:-1,c1:.25,c2:.35,sp:0,face:0};
const BODY={hx:0,hy:0,hz:0,hp:0,hw:0,hr:0,sp:0,sw:0,sr:0,np:0,nw:0,nr:0,su:0,sf:0,ua:.10,grin:0,trk:0,lid:.4,ep:0,ew:0,jaw:0,brow:0,glow:0,wide:.105,sway:1};
const KEYS=[...Object.keys(BODY),...Object.keys(ARM).map(k=>'L'+k),...Object.keys(ARM).map(k=>'R'+k)],IX=Object.fromEntries(KEYS.map((k,i)=>[k,i]));
const base=new Float32Array(KEYS.map(k=>k in BODY?BODY[k]:ARM[k.slice(1)]));
const arm=(o,s,a)=>{for(const k in a)o[s+k]=a[k]},arms=(o,a)=>{arm(o,'L',a);arm(o,'R',a)};
// c: t clock, e seconds since the state began, g gait phase (0-1, left foot lands at 0), a gait amount, v speed
// Head low and tilted, chin forward, eyes rolled up at you: np + looks down, ep - looks up. grin 0-1, trk how far head and eyes follow the player.
export const CALM={turn:.34};                                              // how far her head is off the camera on the title page (hd/reveal.js)
const POSES={
  idle(c){const b=sin(c.t*1.25),o={sp:.30+.02*b,hp:.06,hy:-.02,np:.30-.02*b,nr:.24+.03*sin(c.t*.43),nw:.05*sin(c.t*.31),su:.42+.10*b,sf:.30,ua:.30,hr:.05,hx:.02,lid:-.08,ep:-.30,glow:.6,grin:.08,trk:.8};
    arms(o,{x:.255,y:-.36,z:.13,dx:.05,dy:-1,dz:.30,c1:.10,c2:.62,sp:.16});o.Ry=-.40;o.Rc2=.75;return o},
  menu(c){const e=c.e,turn=ss(.2,1.8,e),wide=ss(1.6,3.6,e),b=sin(c.t*1.15);                               // half turned; the head comes round to you, then the grin grows
    const o={sp:.27+.025*b,hp:.04,hy:-.015,hw:.42,sw:mix(.30,-.10,turn),np:mix(.36,.22,turn)-.02*b,nw:mix(.95,.02,turn),nr:mix(.10,-.30,ss(3.6,6.4,e))+.02*sin(c.t*.4),su:.40+.14*b,sf:.25,ua:.34,hr:-.05,hx:-.02,lid:mix(.15,-.24,turn),ep:-.24,glow:mix(.6,1,turn),grin:mix(.12,1,wide),jaw:.10*wide,brow:.5*wide};
    arms(o,{x:.262,y:-.35,z:.13,dx:.02,dy:-1,dz:.38,c1:.02,c2:.66,sp:.20});o.Ry=-.39;return o},
  // the title page before anything is wrong: same feet, same place, same turn of the head to you, but easy and upright (hd/reveal.js)
  calm(c){const e=c.e,turn=ss(.2,2.2,e),b=sin(c.t*1.05);
    const o={sp:.11+.016*b,hp:.02,hy:-.012,hz:.02,hw:.30,sw:mix(.10,-.04,turn),np:mix(.10,.035,turn)-.010*b+.012*sin(c.t*.37),nw:mix(.95,CALM.turn,turn)+.022*sin(c.t*.23),nr:mix(.02,-.085,ss(1.4,4,e))+.014*sin(c.t*.31),su:.02+.035*b,sf:.02,ua:.06,hr:-.03,hx:-.02,lid:.1,glow:0,grin:0,trk:0};
    arms(o,{x:.215,y:-.40,z:.09,dx:.0,dy:-1,dz:.16,c1:.16,c2:.26,sp:.05});return o},
  patrol(c){const w=TAU*c.g,l=sin(w),b=sin(c.t*1.3),limp=ss(.50,.62,c.g)*(1-ss(.78,.98,c.g))*c.a;
    const o={sp:.29+.05*limp+.015*b,sw:-.09*l*c.a,sr:.03*cos(w)*c.a-.07*limp,hw:.11*l*c.a,hr:-.045*cos(w)*c.a-.06*limp,hp:.06,hy:-.018-.014*limp-.012*cos(2*w)*c.a,hx:.026*sin(w+.25)*c.a,np:.31,nr:.27+.05*limp,nw:.04*sin(c.t*.53),su:.36,sf:.28,ua:.32,lid:-.02,ep:-.28,glow:.55,wide:.085,grin:.0,trk:.7};
    arm(o,'L',{x:.215,y:-.15+.012*b,z:.29-.03*l*c.a,dx:-.05,dy:-.62,dz:.80,px:-.3,py:-.6,pz:-.75,c1:-.02,c2:.70,sp:.20,ex:.6,ey:-.6,ez:-1});
    arm(o,'R',{x:.285,y:-.375,z:.12+.05*l*c.a,dx:.02,dy:-1,dz:.3,px:-.9,py:0,pz:-.4,c1:.12,c2:.78,sp:.16});return o},
  hunt(c){const w=TAU*c.g,l=sin(w),b=sin(c.t*2.1),                              // investigate: low, quick, head pushed forward
    o={sp:.42+.02*b,hp:.15,hy:-.040-.014*cos(2*w)*c.a,hx:.020*sin(w+.25)*c.a,hz:-.02,sw:-.13*l*c.a,hw:.13*l*c.a,hr:-.05*cos(w)*c.a,np:.20,nr:.26+.10*sin(c.t*.9),nw:.22*sin(c.t*1.1),su:.42,sf:.34,ua:.26,lid:-.12,ew:.25*sin(c.t*1.7),ep:-.26,glow:.8,wide:.08,jaw:.06,grin:.2,trk:.8};
    arms(o,{x:.185,y:-.05,z:.345,dx:-.06,dy:-.22,dz:.95,px:-.2,py:-.95,pz:-.3,c1:-.05,c2:.72,sp:.24,ex:.45,ey:-.8,ez:-.8});
    o.Lz-=.05*l*c.a;o.Rz+=.05*l*c.a;o.Ry-=.07;return o},
  search(c){const b=sin(c.t*1.4),q=c.e*.62,h=sin(q)+.32*sin(q*2.7),k=ss(.55,.95,Math.abs(sin(q))),       // stops to listen at each end of the turn
    o={sp:.26+.02*b,hp:.07,hy:-.02,sw:.22*h,hw:.06*h,np:.22+.06*k,nw:.66*h,nr:-.42*k*Math.sign(sin(q))-.06*h,su:.40+.08*b,sf:.30,ua:.28,lid:-.14,ew:.38*sin(q+.5),ep:-.22,glow:.75,wide:.095,jaw:.03,grin:.12,trk:.4};
    arm(o,'L',{x:.135,y:-.01,z:.25,dx:-.22,dy:.25,dz:.9,px:-.1,py:-.95,pz:.2,c1:0,c2:.62+.12*sin(c.t*2.3),sp:.22,ex:.6,ey:-1,ez:-.3});
    arm(o,'R',{x:.255,y:-.37,z:.12,dx:0,dy:-1,dz:.35,c1:.08,c2:.72+.1*sin(c.t*1.9),sp:.16});return o},
  check(c){const b=sin(c.t*1.6),q=c.e*1.5,w=TAU*c.g,l=sin(w),                   // bends to look into a locker or under a bed
    o={sp:.46+.02*b,hp:.18,hy:-.050-.012*cos(2*w)*c.a,hx:.018*sin(w+.25)*c.a,hz:-.03,sw:.10*sin(q)-.08*l*c.a,hw:.1*l*c.a,np:.16+.08*sin(q*.7),nw:.32*sin(q),nr:.34*sin(q*.6),su:.35,sf:.34,ua:.22,lid:-.20,ew:.2*sin(q*1.3),ep:-.16,glow:.9,wide:.09,jaw:.10,grin:.65,trk:.2};
    arm(o,'L',{x:.15,y:.03,z:.34,dx:-.12,dy:.1,dz:1,px:0,py:-1,pz:.1,c1:-.05,c2:.55+.15*sin(c.t*3),sp:.26,ex:.6,ey:-1,ez:-.2});
    arm(o,'R',{x:.21,y:-.10,z:.31,dx:-.05,dy:-.35,dz:.9,px:-.3,py:-.9,pz:-.3,c1:0,c2:.65,sp:.22,ex:.45,ey:-.8,ez:-.6});return o},
  chase(c){const w=TAU*c.g,l=sin(w),b=sin(w*2),j=sin(c.t*17)*.012,q=c.spot?ss(.42,.62,c.e):1,             // the first half second: dead still above the waist, only the grin moves
    o={sp:mix(.24,.44,q)+.035*b*q,hp:mix(.10,.18,q),hy:-.02-.016*cos(2*w)*c.a,hx:.012*sin(w+.3)*c.a,hz:-.03,sw:-.20*l*c.a*q,hw:.17*l*c.a,hr:-.06*cos(w)*c.a,sr:.05*cos(w)*c.a*q,np:mix(.30,.06,q)+.03*b*q,nr:mix(.38,.20,q)+(.09*sin(c.t*3.1)+j)*q,nw:.07*sin(c.t*2.3)*q,su:mix(.35,.42,q),sf:mix(.25,.45,q),ua:.25,lid:-.26,ep:mix(-.34,-.16,q),glow:mix(.9,1.25,q),wide:.075,jaw:mix(.04,.42,q)+.12*sin(c.t*5)*q,brow:1,grin:mix(1,.9,q),trk:1};
    arms(o,{x:mix(.25,.160,q),y:mix(-.34,.125,q),z:mix(.14,.40,q),dx:-.08,dy:mix(-1,.18,q),dz:mix(.35,1,q),px:mix(-.8,-.05,q),py:mix(-.1,-.95,q),pz:mix(-.3,.3,q),c1:-.14,c2:.62,sp:.28,ex:.7,ey:-1,ez:-.1});
    o.Lz-=.07*l*c.a*q;o.Rz+=.07*l*c.a*q;o.Ly+=.035*b*q;o.Ry-=(.035*b+.05)*q;o.Lc2+=.2*sin(c.t*9)*q;o.Rc2+=.2*sin(c.t*8+1)*q;return o},
  stun(c){const r=(1-ss(.25,1.1,c.e)),k=ss(4,5,c.e),y=sin(c.e*2.1),z=sin(c.e*7)*.02*(1-k),                // reels back, hands over her eyes, then lets go
    o={sp:mix(.24,-.38,r)+.03*y,hp:mix(.06,-.12,r),hy:-.045,sw:.16*sin(c.e*1.4)+.25*r,sr:.12*y,hr:.05*y,hx:.03*y,np:mix(.36,-.42,r)+z,nw:.22*sin(c.e*2.7)+.3*r+z,nr:.16*sin(c.e*1.9),su:.45,sf:.3,ua:.15,lid:1-.8*k,glow:.12+.5*k,wide:.13,jaw:.35+.35*r,grin:.6*k};
    arm(o,'L',{x:.040,y:-.080,z:.168,dx:-.12,dy:1,dz:-.16,px:-.06,py:-.12,pz:-1,c1:.14,c2:.26,sp:.16,ex:1,ey:-1,ez:.5,face:1});
    arm(o,'R',{x:.048,y:-.098,z:.178,dx:-.22,dy:1,dz:-.12,px:-.05,py:-.10,pz:-1,c1:.16,c2:.34,sp:.18,ex:1,ey:-1,ez:.5,face:1});
    if(k){for(const s of'LR'){o[s+'z']+=.09*k;o[s+'y']-=.10*k;o[s+'x']+=.06*k}}return o},
  scare(c){const e=c.e,h=ss(.04,.40,e),t=ss(.34,.52,e),g=ss(.62,.76,e),x=e>.62?Math.exp(-(e-.62)*1.8):0,q=sin(e*43)*.030*x,s=sin(e*61)*.024*x,   // comes up from below, tilts her head, the grin tears open
    o={sp:mix(.95,.05,h)+.05*g,hp:mix(.55,.02,h)+.03*g,hy:mix(-.22,.01,h),hz:mix(-.24,.08,h)+.075*g,np:mix(.62,.02,h)-.32*g+q,nr:mix(-.10,.46,t)-.22*g+s+.05*sin(e*2.6),nw:s,su:.5,sf:.4,ua:.2,lid:-.28,ep:mix(-.42,-.10,h),glow:mix(.9,1.5,g),wide:.12,jaw:mix(.05,1.25,g)+.12*sin(e*33)*x,brow:1,grin:mix(1,.22,g)};
    arms(o,{x:mix(.28,.225,h),y:mix(-.05,.06,h)+.05*g,z:mix(.10,.30,h),dx:-.42,dy:.55,dz:.72,px:-.55,py:-.35,pz:.35,c1:-.18,c2:mix(.9,.62,h)+.12*sin(e*19),sp:.32,ex:1,ey:-.8,ez:-.1});
    o.Ly+=.05;o.Rz-=.03;return o}
};
const PICK=s=>s.mode==='menu'?(s.calm?'calm':'menu'):s.mode==='scare'||s.state==='caught'?'scare':s.state==='stun'?'stun':s.state==='chase'?'chase':s.state==='check'?'check':s.state==='investigate'?(s.spd>.1?'hunt':'search'):s.state==='search'?(s.spd>.1?'hunt':'search'):s.spd>.05?'patrol':'idle';
const RIM='{float rf=1.-abs(dot(normalize(normal),normalize(vViewPosition)));float lit=dot(outgoingLight,vec3(.33));gl_FragColor.rgb+=uRimC*uRim*(pow(rf,3.2)*.24+.012)*(.22+dot(diffuseColor.rgb,vec3(.5)))/(1.+14.*lit);}';
const RATE={scare:22,stun:9,chase:6.5,menu:6,calm:6,hunt:4.5,check:4.5,search:3.6,patrol:3.2,idle:3};
// ---- gait: seconds per cycle, share of it on the ground, by speed (m/s)
const tab=(v,a)=>{if(v<=a[0][0])return a[0][1];for(let i=1;i<a.length;i++)if(v<a[i][0])return mix(a[i-1][1],a[i][1],(v-a[i-1][0])/(a[i][0]-a[i-1][0]));return a[a.length-1][1]};
const CYC=[[0,1.25],[.55,1.05],[1.9,.86],[2.4,.75],[2.9,.66],[4.1,.54],[4.4,.52]],DUTY=[[0,.68],[1.9,.60],[2.4,.56],[2.9,.52],[4.1,.37],[4.4,.35]];

// ---- her skirt. The model hangs each half of it on one leg, so a stride sheared it flat. Here the graphics card shapes it instead: at every height it is
// the full ring of cloth the model was made with, centred between the two legs, stretched only as far as they reach, and trailing a little behind her.
const SKIRT_V=`attribute vec4 aSk;uniform mat4 uSkK;uniform vec3 uSkL[6],uSkR[6],uSkH[2];uniform vec4 uSkQ,uSkS;uniform float uSkOn,uSkT;
vec2 skL1(vec3 a,vec3 b,vec3 c,float h){return h>b.y?mix(b,a,clamp((h-b.y)/max(.05,a.y-b.y),0.,1.)).xz:mix(c,b,clamp((h-c.y)/max(.05,b.y-c.y),0.,1.)).xz;}
// where a leg is at some height; cloth cannot turn a sharp corner, so it is averaged up and down, and under a lifted heel it falls back towards her
vec2 skLeg(vec3 a,vec3 b,vec3 c,float h){vec2 p=(skL1(a,b,c,h+.10)+skL1(a,b,c,h+.035)+skL1(a,b,c,h-.035)+skL1(a,b,c,h-.10))*.25;return mix(p,a.xz,min(.45,max(0.,c.y-.13-h)*1.1));}
vec3 skTurn(vec4 q,vec3 v){return v+2.*cross(q.xyz,cross(q.xyz,v)+q.w*v);}
vec3 skirtAt(vec3 r){
 float k=clamp((.84-r.y)/.80,0.,1.),drop=uSkH[1].y-uSkH[0].y,h=max(.02,r.y+drop*(1.-k));
 vec3 top=skTurn(uSkQ,r-uSkH[0])+uSkH[1];
 vec2 A=skLeg(uSkL[0],uSkL[1],uSkL[2],h),B=skLeg(uSkL[3],uSkL[4],uSkL[5],h),m=skLeg(uSkR[0],uSkR[1],uSkR[2],r.y)+skLeg(uSkR[3],uSkR[4],uSkR[5],r.y);
 vec2 c=vec2(0.,.062),q=r.xz-c,mid=(A+B-m)*.5,d=(A-B)*.5;
 float a=mix(.200,.292,k),b=mix(.150,.224,k),l=max(length(d),1e-4);vec2 e=d/l;
 float tw=uSkS.z*k*k+uSkS.w*(1.-k),s=sin(tw),t=cos(tw);q=vec2(q.x*t+q.y*s,q.y*t-q.x*s);
 float have=length(vec2(a*e.x,b*e.y)),x=l+mix(.085,.078,k)-have,ex=.5*(x+sqrt(x*x+.0016))*step(.0001,l);
 vec2 p=q+e*ex*dot(q,e)/have;
 // the leg inside lifts the cloth over it, and the cloth falls into folds beside it
 vec2 u=normalize(q/vec2(a,b)),na=p-(A-mid-c-m*.0),nb=p-(B-mid-c);float g=exp(-dot(na,na)*38.)+exp(-dot(nb,nb)*38.),th=atan(u.y,u.x);
 p+=u*k*(.030*g-.010+.011*sin(th*5.+uSkT)*k+.006*sin(th*8.-uSkT*.7)*k);
 p+=c+mid+uSkS.xy*k*k;
 vec2 hang=p-(q+c+vec2(uSkH[1].x-uSkH[0].x,uSkH[1].z-uSkH[0].z));float D=min(.45,length(hang)),y=h+(.80-sqrt(.64-D*D))*k*.7;
 return mix(top,vec3(p.x,max(y,.012),p.y),smoothstep(.0,.26,k));}
`;
const skirtShader=(sh,U,depth)=>{Object.assign(sh.uniforms,U);let v=sh.vertexShader.replace('#include <common>','#include <common>\n'+SKIRT_V);
  if(!depth)v=v.replace('#include <skinnormal_vertex>',`#include <skinnormal_vertex>
   vec3 skP=vec3(0.);float skW=aSk.w*uSkOn;if(skW>0.){skP=skirtAt(aSk.xyz);vec3 n=normalize(normal),t=normalize(cross(abs(n.y)<.9?vec3(0.,1.,0.):vec3(1.,0.,0.),n)),b=cross(n,t);
    vec3 w=cross(skirtAt(aSk.xyz+t*.012)-skP,skirtAt(aSk.xyz+b*.012)-skP);objectNormal=normalize(mix(normalize(objectNormal),normalize(mat3(uSkK)*w),skW));}`);
  sh.vertexShader=v.replace('#include <skinning_vertex>','#include <skinning_vertex>\n'+(depth?'float skW=aSk.w*uSkOn;if(skW>0.)transformed=mix(transformed,(uSkK*vec4(skirtAt(aSk.xyz),1.)).xyz,skW);':'if(skW>0.)transformed=mix(transformed,(uSkK*vec4(skP,1.)).xyz,skW);'))};

export async function loadAgnes({T=THREE,gl,tex,patch=m=>m,low=false,coarse=false,url='assets/hd/nurse.glb'}={}){
  low=low||coarse;
  const [g,nd,nn,nm,hair]=await Promise.all([gl.loadAsync(url),tex('nurse_d.webp',{srgb:true,an:8}),low?null:tex('nurse_n.jpg',{an:8}),tex('nurse_m.webp',{an:4}),loadHair({T,gl,tex,patch,low,url:url.replace('nurse.glb','hair.glb')})]),wet=wetBody({T,tex,low});await wet.ready;
  for(const t of[nd,nn,nm])if(t&&t.flipY){t.flipY=false;t.needsUpdate=true}
  const group=new T.Group(),rig=new T.Group();rig.scale.setScalar(HT);rig.add(g.scene);group.add(rig);group.name='agnes';
  const U={uRim:{value:0},uRimC:{value:new T.Color(0x9fb0b8)},uEye:{value:0},uM:{value:nm}};
  const v3=()=>new T.Vector3,SU={uSkK:{value:new T.Matrix4},uSkL:{value:[0,0,0,0,0,0].map(v3)},uSkR:{value:[0,0,0,0,0,0].map(v3)},uSkH:{value:[v3(),v3()]},uSkQ:{value:new T.Vector4(0,0,0,1)},uSkS:{value:new T.Vector4},uSkOn:{value:0},uSkT:{value:0}};
  // ---- materials
  const dress=(m,kind)=>{
    const before=m.onBeforeCompile,key=m.customProgramCacheKey;
    m.onBeforeCompile=(sh,r)=>{before&&before.call(m,sh,r);Object.assign(sh.uniforms,U);
      let f=sh.fragmentShader;
      f=f.replace('#include <common>','#include <common>\nuniform float uRim,uEye;uniform vec3 uRimC;uniform sampler2D uM;\nfloat agN(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);vec4 h=fract(sin(vec4(dot(i,vec2(12.9,78.2)),dot(i+vec2(1,0),vec2(12.9,78.2)),dot(i+vec2(0,1),vec2(12.9,78.2)),dot(i+1.,vec2(12.9,78.2))))*43758.5);return mix(mix(h.x,h.y,f.x),mix(h.z,h.w,f.x),f.y);}');
      if(kind==='nurse'){skirtShader(sh,SU);
        f=f.replace('#include <roughnessmap_fragment>','vec3 agM=texture2D(uM,vMapUv).rgb;float roughnessFactor=agM.r;float agE=length(vMapUv-vec2(.9455,.628));');
        if(!low)f=f.replace('#include <normal_fragment_maps>',`#include <normal_fragment_maps>
          {vec2 w=vMapUv*vec2(620.,620.);float fade=clamp(1.3-max(fwidth(w.x),fwidth(w.y))*1.6,0.,1.);
          vec2 k=vec2(cos(w.x*6.2832)*step(.5,fract((w.x+w.y)*.5)),cos(w.y*6.2832)*step(.5,fract((w.x-w.y)*.5)))*agM.g*.15*fade;
          vec2 q=vMapUv*760.;float fd=clamp(1.4-max(fwidth(q.x),fwidth(q.y)),0.,1.);float n0=agN(q);k+=vec2(agN(q+vec2(.35,0.))-n0,agN(q+vec2(0.,.35))-n0)*agM.b*.38*fd;
          normal=normalize(normal+k.x*normalize(dFdx(vViewPosition)*-1.+1e-6)+k.y*normalize(dFdy(vViewPosition)*-1.+1e-6));}`);
        // thin skin: a little red where the light turns away; eyes: red in the dark
        f=f.replace('#include <opaque_fragment>',`{float nv=clamp(dot(normal,normalize(vViewPosition)),0.,1.);outgoingLight+=diffuseColor.rgb*vec3(.10,.018,.010)*agM.b*pow(1.-nv,2.)*min(1.,dot(outgoingLight,vec3(2.)));
          float ir=smoothstep(.0225,.012,agE)*smoothstep(.0045,.0075,agE);outgoingLight+=uEye*(vec3(.40,.36,.22)*ir);}
          #include <opaque_fragment>`);
      }else if(!low)f=f.replace('#include <color_fragment>','#include <color_fragment>\n{vec3 q=vAgP;float d=agN(q.xy*2.6)*.5+agN(q.zy*2.6+7.)*.5;diffuseColor.rgb*=.70+.35*d;float t=agN(q.xy*.42+3.)*.5+agN(q.zx*.42)*.5;diffuseColor.rgb*=mix(vec3(1.),vec3(.50,.33,.24),smoothstep(.50,.66,t+.12*(d-.5)));}');
      f=f.replace('#include <opaque_fragment>','#include <opaque_fragment>\n'+RIM);
      if(kind!=='nurse'&&!low){f=f.replace('#include <common>','#include <common>\nvarying vec3 vAgP;');sh.vertexShader=sh.vertexShader.replace('#include <common>','#include <common>\nvarying vec3 vAgP;').replace('#include <begin_vertex>','#include <begin_vertex>\nvAgP=(bindMatrix*vec4(position,1.)).xyz*'+(kind==='cap'?'1.':'1.')+';')}
      sh.fragmentShader=f};
    m.customProgramCacheKey=()=>(key?key.call(m):'')+'|agnes-'+kind+(low?'-low':'');return m};
  const meshes=[];let body=null;
  g.scene.traverse(o=>{if(!o.isMesh)return;meshes.push(o);
    const n=o.material.name,nurse=n==='nurse',hair=/hair/i.test(o.name);
    const m=new T.MeshStandardMaterial({name:n,side:T.DoubleSide,metalness:0,roughness:.8});
    if(nurse){m.map=nd;if(nn){m.normalMap=nn;m.normalScale.set(1.15,1.15)}m.color.set(0xd2cec6);if(hair)m.alphaTest=.38;else body=o}
    else m.color.set(n==='band'?0x5a0c0c:0xb9b6a8);
    if(patch)patch(m);dress(m,nurse?'nurse':'cap');if(o===body)wet(m);o.material=m;o.castShadow=o.receiveShadow=true;o.frustumCulled=false});
  hair.attach(g.scene);group.add(hair.node);
  // ---- skeleton at rest, in model space
  group.updateMatrixWorld(true);
  const inv=rig.matrixWorld.clone().invert(),B={},ORDER=[];
  g.scene.traverse(o=>{if(!o.isBone)return;const m=inv.clone().multiply(o.matrixWorld),p=new V,q=new Q,s=new V;m.decompose(p,q,s);
    const b={o,n:o.name,rp:p,rq:q,rqi:q.clone().invert(),par:null,p:p.clone(),D:new Q,q:new Q,l0:o.quaternion.clone()};b.par=B[o.parent.name]||null;B[o.name]=b;ORDER.push(b)});
  const find=n=>B[n]||B[n.replace(/[.-]/g,'')],chestB=B['chest-1']||B.chest1||ORDER.find(b=>/^chest.*1/.test(b.n));
  const root=ORDER[0],rootInv=inv.clone().multiply(root.o.matrixWorld).invert();
  slimArms(T,body,B,rig);
  SU.uSkK.value.copy(skirtMesh(T,body,B,rig));['L','R'].forEach((s,i)=>['thigh','shin','IK_Foot_'].forEach((n,j)=>SU.uSkR.value[i*3+j].copy(B[n+s].rp)));SU.uSkH.value[0].copy(B.hips.rp);
  {const d=body.customDepthMaterial=new T.MeshDepthMaterial({depthPacking:T.RGBADepthPacking,side:T.DoubleSide});d.onBeforeCompile=sh=>skirtShader(sh,SU,true);d.customProgramCacheKey=()=>'agnes-skirt-depth'}
  // ---- face: its skin hangs on her skeleton, eyes and mouth ride on the head; the red edge goes on here so it matches her neck
  const face=await loadFace({T,gl,tex,patch,low,body,root:rig,url:url.replace('nurse.glb','face.glb')});
  body.parent.add(face.skin);
  for(const m of face.mats){const before=m.onBeforeCompile,key=m.customProgramCacheKey;
    m.onBeforeCompile=(sh,r)=>{before&&before.call(m,sh,r);sh.uniforms.uRim=U.uRim;sh.uniforms.uRimC=U.uRimC;
      sh.fragmentShader=sh.fragmentShader.replace('#include <common>','#include <common>\nuniform float uRim;uniform vec3 uRimC;').replace('#include <opaque_fragment>','#include <opaque_fragment>\n'+RIM)};
    m.customProgramCacheKey=()=>(key?key.call(m):'')+'|agnes-rim'}
  // ---- red eyes
  const cv=document.createElement('canvas');cv.width=cv.height=64;{const x=cv.getContext('2d'),r=x.createRadialGradient(32,32,0,32,32,32);r.addColorStop(0,'rgba(255,235,225,1)');r.addColorStop(.10,'rgba(255,90,60,.9)');r.addColorStop(.3,'rgba(255,30,16,.28)');r.addColorStop(1,'rgba(255,0,0,0)');x.fillStyle=r;x.fillRect(0,0,64,64)}
  const ct=new T.CanvasTexture(cv);ct.colorSpace=T.SRGBColorSpace;
  const eyes=['L','R'].map(()=>{const s=new T.Sprite(new T.SpriteMaterial({map:ct,color:0xe8dfb0,blending:T.AdditiveBlending,transparent:true,depthWrite:false,fog:false,opacity:0}));s.scale.setScalar(.06);group.add(s);return s});

  // things made in the model's rest space (face, hair, cap) ride on the head in here
  const mount=new T.Group();mount.name='agnes-head';rig.add(mount);mount.add(face.node);

  // ---- state
  const P=base.slice(),W={},E={};let cur='idle',first=true,clock=0,ph=0,vx=0,vz=0,px=0,pz=0,amt=0,twT=1,twK=0;const tw=[0,0,0],tn=[0,0,0];
  const feet=['L','R'].map((n,i)=>({n,s:i?-1:1,x:0,z:0,yaw:0,pitch:0,lift:0,air:false,u:0,fx:0,fz:0,fp:0,fy:0,time:0,own:false,tx:0,tz:0}));
  const o={};let hipY=0,jT=1,jK=false,jR=1,own=0,spotted=true,hdT=2,trY=0,trP=0,fT=.5,fI=0;const hold=[0,0],hn=[0,0],fv=new Float32Array(8),ft=new Float32Array(8);
  const tq=new Q,tq2=new Q,tq3=new Q,ta=new V,tb=new V,tc=new V,td=new V,m1=new T.Matrix4,XA=new V(1,0,0),YA=new V(0,1,0),ZA=new V(0,0,1);
  const eul=(q,p,w,r)=>q.setFromAxisAngle(YA,w).multiply(tq3.setFromAxisAngle(XA,p)).multiply(tq3.setFromAxisAngle(ZA,r));
  const fk=(b,D)=>{const p=b.par;b.p.copy(b.rp).sub(p.rp).applyQuaternion(p.D).add(p.p);b.D.copy(D)};     // D: turn from rest, model axes
  const write=b=>{const p=b.par;b.o.quaternion.copy(p.rqi).multiply(tq.copy(p.D).invert()).multiply(b.D).multiply(b.rq)};
  const place=b=>b.o.position.copy(ta.copy(b.p).applyMatrix4(rootInv));
  const basis=(q,d,n)=>{ta.copy(d).normalize();tb.copy(n).addScaledVector(ta,-n.dot(ta));if(tb.lengthSq()<1e-8)tb.set(0,0,1);tb.normalize();tc.crossVectors(ta,tb);return q.setFromRotationMatrix(m1.makeBasis(ta,tb,tc))};
  const limb=(a,b,e,bend)=>{const u=b.rp.clone().sub(a.rp),l=e.rp.clone().sub(b.rp),q=new Q;return{lu:u.length(),ll:l.length(),qu:basis(q,u,bend).clone().invert(),qw:basis(q,l,bend).clone().invert()}};
  const BD={L:new V(),R:new V()};
  const legs=[],armsR=[];
  for(const s of['L','R']){
    legs.push({t:B['thigh'+s],k:B['shin'+s],f:B['IK_Foot_'+s],foot:B['foot'+s],toe:B['toe'+s],r:limb(B['thigh'+s],B['shin'+s],B['IK_Foot_'+s],ZA)});
    const up=B['upper_arm'+s],fo=B['forearm'+s],ha=B['hand'+s],ax=ha.rp.clone().sub(up.rp).normalize(),bend=fo.rp.clone().sub(up.rp);bend.addScaledVector(ax,-bend.dot(ax)).normalize();
    const d=B[`f_middle03${s}`].rp.clone().sub(ha.rp).normalize(),ac=B[`f_index01${s}`].rp.clone().sub(B[`f_pinky01${s}`].rp),palm=new V().crossVectors(d,ac).multiplyScalar(s==='L'?1:-1).normalize();
    const fing=[];for(const n of['index','middle','ring','pinky'])for(let i=1;i<4;i++)fing.push({n:['index','middle','ring','pinky'].indexOf(n),b:B[`f_${n}0${i}${s}`],i,sp:{index:1,middle:.3,ring:-.4,pinky:-1.1}[n]*(s==='L'?1:-1),k:{index:.92,middle:1,ring:1.05,pinky:1.1}[n]});
    armsR.push({s,sh:B['shoulder'+s],up,fo,ha,r:limb(up,fo,ha,bend),qh:basis(new Q,d,palm).clone().invert(),d,palm,axis:new V().crossVectors(d,palm).normalize(),fing,th:[1,2,3].map(i=>B[`thumb0${i}${s}`])});
  }
  const lids=Object.entries(LIDS).map(([n,[a,b]])=>({b:B[n],a:new Q().fromArray(a),s:new Q().fromArray(b)}));
  const brows=['Brow1_L','Brow1_R','Brow2_L','Brow2_R'].map(n=>B[n]).filter(Boolean).map(b=>({b,p0:b.o.position.clone()}));
  const done=new Set();

  // two bones to a target; pole is where the knee or elbow points. Returns how far short it fell.
  const dirV=new V,poleV=new V,mid=new V,nq=new Q;
  const ik=(a,b,r,end,pole)=>{
    dirV.copy(end).sub(a.p);let d=dirV.length();const L=r.lu+r.ll,full=d;d=Math.min(d,L*.9985);dirV.divideScalar(full||1);
    poleV.copy(pole).addScaledVector(dirV,-pole.dot(dirV));if(poleV.lengthSq()<1e-6)poleV.set(0,0,1);poleV.normalize();
    const x=(r.lu*r.lu-r.ll*r.ll+d*d)/(2*d),h=Math.sqrt(Math.max(0,r.lu*r.lu-x*x));
    mid.copy(a.p).addScaledVector(dirV,x).addScaledVector(poleV,h);
    a.D.copy(basis(nq,td.copy(mid).sub(a.p),poleV)).multiply(r.qu);b.p.copy(mid);
    td.copy(a.p).addScaledVector(dirV,d).sub(mid);b.D.copy(basis(nq,td,poleV)).multiply(r.qw);return full-d};
  // her trunk as an ellipse at each height (model units, from the chest): hands and elbows are pushed out of it
  const trunk=y=>[tab(y,[[-1,.33],[-.7,.27],[-.4,.215],[-.2,.175],[0,.165],[.08,.13],[.16,.085],[.4,.10]]),tab(y,[[-1,.33],[-.7,.27],[-.4,.21],[-.2,.175],[0,.16],[.08,.12],[.16,.10],[.4,.15]]),tab(y,[[-1,.02],[-.4,.045],[0,.05],[.2,.05],[.4,.06]])];
  const push=(p,pad)=>{tc.copy(p).sub(chestB.p).applyQuaternion(tq.copy(chestB.D).invert());const[a,b,z0]=trunk(tc.y),A=a+pad,Bz=b+pad,k=Math.hypot(tc.x/A,(tc.z-z0)/Bz);
    if(k<1&&k>1e-4){tc.x/=k;tc.z=(tc.z-z0)/k+z0;p.copy(tc.applyQuaternion(chestB.D).add(chestB.p));return 1-k}return 0};

  // keep the fingers (and so the wrist) outside her skirt: the same ring as the cloth, a finger's width bigger
  const legAt=(l,y,o)=>{const a=l.t.p,b=l.k.p,c=l.f.p;return y>b.y?o.copy(b).lerp(a,cl((y-b.y)/Math.max(.05,a.y-b.y))):o.copy(c).lerp(b,cl((y-c.y)/Math.max(.05,b.y-c.y)))},lA=new V,lB=new V;
  const skirt=(w,dir,out)=>{let sx=0,sz=0;for(const t of[.05,.11,.17]){const x=w.x+dir.x*t+sx,y=w.y+dir.y*t,z=w.z+dir.z*t+sz;if(y>B.hips.p.y+.12)continue;
      legAt(legs[0],y,lA);legAt(legs[1],y,lB);const k=cl((.84-y)/.80),mx=(lA.x+lB.x)/2+sway.x*k*k,mz=(lA.z+lB.z)/2+.03+sway.z*k*k,dx=(lA.x-lB.x)/2,dz=(lA.z-lB.z)/2,l=Math.hypot(dx,dz)||1e-4,ux=dx/l,uz=dz/l,a=mix(.20,.292,k)+.022,b=mix(.15,.224,k)+.022,have=Math.hypot(a*ux,b*uz),q=1+Math.max(0,l+.10-have)/have;
      let px=x-mx,pz=z-mz;const along=px*ux+pz*uz;px-=ux*along*(1-1/q);pz-=uz*along*(1-1/q);const r=Math.hypot(px/a,pz/b);if(r<1){let nx=px/(r||1)+out*.10*(1-r),nz=pz/(r||1);const al=nx*ux+nz*uz;nx+=ux*al*(q-1);nz+=uz*al*(q-1);sx+=nx+mx-x;sz+=nz+mz-z}}
    w.x+=sx;w.z+=sz;return sx||sz};
  // the cloth is heavy and late: it trails when she sets off, swings on when she stops, and winds round her when she turns
  const sway={x:0,z:0,t:0,vx:0,vz:0,vt:0,wx:0,wz:0,f:0,on:false};
  function cloth(dt,s){const f0=sin(s.face),f1=cos(s.face);if(!sway.on){sway.on=true;sway.f=s.face;sway.wx=vx;sway.wz=vz}
    if(dt>1e-5){const ax=(vx-sway.wx)/dt,az=(vz-sway.wz)/dt,w=Math.max(-9,Math.min(9,wrap(s.face-sway.f)/dt)),lx=ax*f1-az*f0,lz=ax*f0+az*f1,v=Math.hypot(vx,vz);
      sway.vx+=(-sway.x*46-sway.vx*7-Math.max(-12,Math.min(12,lx))*.42)*dt;sway.vz+=((-.006*v-sway.z)*46-sway.vz*7-Math.max(-12,Math.min(12,lz))*.42)*dt;sway.vt+=((-w*.05-sway.t)*40-sway.vt*7)*dt;
      sway.x=cl(sway.x+sway.vx*dt,-.05,.05);sway.z=cl(sway.z+sway.vz*dt,-.05,.05);sway.t=cl(sway.t+sway.vt*dt,-.32,.32)}
    sway.wx=vx;sway.wz=vz;sway.f=s.face;
    legs.forEach((l,i)=>{const a=SU.uSkL.value;a[i*3].copy(l.t.p);a[i*3+1].copy(l.k.p);const e=a[i*3+2].copy(l.f.p),ex=e.x-l.k.p.x,ez=e.z-l.k.p.z,k=.12/Math.hypot(ex,e.y-l.k.p.y,ez);e.x+=ex*k;e.z+=ez*k});/* the shoe reaches a little past the ankle */SU.uSkH.value[1].copy(B.hips.p);const q=B.hips.D;SU.uSkQ.value.set(q.x,q.y,q.z,q.w);
    SU.uSkS.value.set(sway.x,sway.z,sway.t,2*Math.atan2(q.y,q.w)*.8);SU.uSkT.value=ph*TAU;SU.uSkOn.value=s.mode==='menu'?0:1}
  function step(dt,s,c){                                                     // feet, in world metres
    const v=Math.hypot(vx,vz),f0=sin(s.face),f1=cos(s.face),moving=v>.13,duty=tab(v,DUTY),T_=tab(v,CYC),run=ss(3.1,3.9,v);let landed=false;
    const wide=P[IX.wide]*HT,dx=v>.05?vx/v:f0,dz=v>.05?vz/v:f1,back=dx*f0+dz*f1,trav=v*T_*duty;
    if(dt>1e-5){const w=step.f===undefined?0:wrap(s.face-step.f)/dt;step.w=mix(step.w||0,cl(w,-5,5),1-Math.exp(-dt*10))}step.f=s.face;
    if(moving&&!step.on){                                                     // set off with the foot that is further back
      const a=feet.map(f=>(f.x-s.x)*dx+(f.z-s.z)*dz),i=a[0]<a[1]?0:1;ph=(duty+(i?.5:0))%1;step.on=true}
    if(!moving)step.on=false;
    if(moving)ph=(ph+dt/T_)%1;
    amt+=((moving?1:0)-amt)*(1-Math.exp(-dt*7));
    for(const f of feet){
      const i=f.s>0?0:1,p=(ph+(i?.5-.035*(1-run):0))%1,sx=f1*f.s*wide,sz=-f0*f.s*wide,roll=cl(back)*Math.min(1,v/1.2);
      if(moving){
        const stance=p<duty;
        if(stance&&f.air&&(f.own||p<duty*.6)){f.air=false;f.own=false;f.x=f.tx;f.z=f.tz;f.lift=0;landed=true}
        if(!stance&&!f.air){f.air=true;f.fx=f.x;f.fz=f.z;f.fp=f.pitch;f.fy=f.yaw}
        if(f.air){
          const u=stance?1:(p-duty)/(1-duty),left=(1-u)*(1-duty)*T_,lead=trav*.5-.045*HT*roll,e=u*u*(3-2*u),ew=mix(e,1-(1-u)*(1-u),.25);
          const w=step.w,a1=w*left*.5,a2=w*(left+(lead>0?trav*.25/Math.max(v,.3):0)),a3=w*(left+trav*.5/Math.max(v,.3)),c1=cos(a1),s1=sin(a1),c2=cos(a2),s2=sin(a2),c3=cos(a3),s3=sin(a3);   // on a curve the next step lands round the bend
          f.tx=s.x+(vx*c1+vz*s1)*left+(dx*c2+dz*s2)*lead+sx*c3+sz*s3;f.tz=s.z+(vz*c1-vx*s1)*left+(dz*c2-dx*s2)*lead+sz*c3-sx*s3;
          f.x=mix(f.fx,f.tx,ew);f.z=mix(f.fz,f.tz,ew);f.yaw=f.fy+wrap(s.face+a3-f.fy)*e;
          f.lift=(mix(.045,.13,run)*sin(PI*Math.pow(u,.8))+(i&&run<.5?-.018*sin(PI*u):0))*HT*mix(.7,1,roll);
          const up=mix(.75,1.25,run);f.pitch=u<.35?mix(f.fp,up*roll,ss(0,.35,u)):mix(up,mix(-.30,-.06,run),ss(.35,.92,u))*roll}
        else{const u=p/duty,pt=(-mix(.30,.06,run)*(1-ss(0,.22,u))+mix(.78,.95,run)*Math.pow(ss(mix(.52,.30,run),1.06,u),1.3))*roll;f.pitch=mix(f.pitch,pt,1-Math.exp(-dt*45))}
      }else{                                                                  // standing: settle, and step when a foot is far from under her
        const hx=s.x+f1*f.s*wide+f0*.01,hz=s.z-f0*f.s*wide+f1*.01,o2=feet[1-i];
        if(f.air){if(!f.own){f.own=true;f.u=0;f.fx=f.x;f.fz=f.z;f.fp=f.pitch;f.fy=f.yaw;f.l0=f.lift;f.tx=hx;f.tz=hz}
          f.u=Math.min(1,f.u+dt/.36);const e=ss(0,1,f.u);if(f.u<.5){f.tx=hx;f.tz=hz}f.x=mix(f.fx,f.tx,e);f.z=mix(f.fz,f.tz,e);f.yaw=f.fy+wrap(s.face-f.fy)*e;f.pitch=f.fp*(1-e);f.lift=f.l0*(1-e)+.035*HT*sin(PI*f.u);
          if(f.u>=1){f.air=false;f.own=false;f.lift=0;landed=true}}
        else{f.pitch*=Math.exp(-dt*9);const er=Math.hypot(f.x-hx,f.z-hz);if(!o2.air&&(er>.10||Math.abs(wrap(s.face-f.yaw))>.5)){f.air=true;f.own=false;f.lift=0}}
      }
      if(!f.air&&Math.hypot(f.x-s.x,f.z-s.z)>1.1){f.x=s.x+sx;f.z=s.z+sz;f.yaw=s.face}   // moved by the game, not walked
    }
    return landed}
  const wrap=a=>{a=(a+PI)%TAU;return(a<0?a+TAU:a)-PI};
  // ankle and ball of a foot from its flat mark and its roll (over the ball when the heel is up, over the heel when the toes are)
  function footPoint(f,s,out){
    const c=cos(f.pitch),k=sin(f.pitch),pv=f.pitch>0?BALL:HEEL;
    let y=ANK,z=-pv;const y1=y*c-z*k,z1=y*k+z*c;                              // about the contact point
    const fz=(pv+z1)*HT,wy=y1*HT+f.lift,wx=f.x+sin(f.yaw)*fz,wz=f.z+cos(f.yaw)*fz,a=wx-s.x,b=wz-s.z,F=sin(s.face),C=cos(s.face);
    return out.set((a*C-b*F)/HT,wy/HT,(a*F+b*C)/HT)}

  let calm=false;
  // straight into a pose, as if she had held it for e seconds: used for the title page's break-ups
  const snap=(k,e=9)=>{for(const q in W)delete W[q];W[k]=1;E[k]=e;cur=k;calm=k==='calm';for(let i=0;i<3;i++)tw[i]=tn[i]=0;twK=0;twT=.4+Math.random();hipY=-1};
  function update(dt,s){
    s.calm=calm;
    dt=Math.min(dt,.05);clock+=dt;// her own clock: nearly stopped, then a lurch
    if((jT-=dt)<0){jK=!jK;jT=jK?.10+Math.random()*.16:.9+Math.random()*2.4}
    const smooth=s.mode==='menu'||s.mode==='scare'||s.state==='chase'||s.state==='stun';jR+=((smooth?1:jK?6:.22)-jR)*(1-Math.exp(-dt*30));own+=dt*jR;
    const c={t:own,e:0,g:0,a:amt,v:s.spd||0,spot:spotted};
    if(first){first=false;px=s.x;pz=s.z;for(const f of feet){f.x=s.x+cos(s.face)*f.s*.1155;f.z=s.z-sin(s.face)*f.s*.1155;f.yaw=s.face}hipY=B.hips.rp.y}
    // real speed over the ground, so walls and doors slow her legs too
    const jump=Math.hypot(s.x-px,s.z-pz)>.6;
    if(dt>1e-5){const k=1-Math.exp(-dt*(jump?1e3:16));vx+=((jump?0:(s.x-px)/dt)-vx)*k;vz+=((jump?0:(s.z-pz)/dt)-vz)*k}
    px=s.x;pz=s.z;if(jump)for(const f of feet){f.air=false;f.lift=0;f.pitch=0;f.x=s.x+cos(s.face)*f.s*.1155;f.z=s.z-sin(s.face)*f.s*.1155;f.yaw=s.face}
    const want=PICK(s);if(want!==cur||!(want in E)){if(want==='chase')spotted=!(W.scare>.1||W.stun>.4);E[want]=0;cur=want}
    const landed=step(dt,s,c);c.g=ph;c.a=amt;
    // blend the poses
    const r=1-Math.exp(-dt*RATE[want]);let tot=0;if(!(want in W))W[want]=0;
    let any=0;for(const k in W)any+=W[k];if(!any)W[want]=1;
    for(const k in W){W[k]+=((k===want?1:0)-W[k])*r;if(k!==want&&W[k]<.004){delete W[k];continue}E[k]=(E[k]||0)+dt;tot+=W[k]}
    P.fill(0);
    for(const k in W){c.e=E[k];const q=POSES[k](c),w=W[k]/tot;for(let i=0;i<KEYS.length;i++){const v=q[KEYS[i]];P[i]+=(v===undefined?base[i]:v)*w}}
    KEYS.forEach((k,i)=>o[k]=P[i]);
    // twitches of the head
    const hot=want==='chase',easy=want==='menu'||want==='scare'||want==='calm';
    if((twT-=dt)<0){if(twK){twK=0;tn[0]=tn[1]=tn[2]=0;twT=hot?.5+Math.random()*1.1:1.2+Math.random()*2.6}
      else{twK=1;const a=want==='calm'?0:easy?.35:want==='stun'?.2:1;tn[0]=(Math.random()-.5)*.26*a;tn[1]=(Math.random()-.5)*.5*a;tn[2]=(Math.random()-.5)*.62*a;twT=.07+Math.random()*.13}}
    for(let i=0;i<3;i++)tw[i]+=(tn[i]-tw[i])*(1-Math.exp(-dt*(twK?42:14)));
    // a tilt she holds for seconds, then snaps out of
    if((hdT-=dt)<0){hdT=1.6+Math.random()*4;const a=want==='patrol'||want==='idle'?1:want==='hunt'||want==='search'?.6:0;hn[0]=(Math.random()-.5)*.9*a;hn[1]=(Math.random()-.6)*.55*a}
    if(easy||hot||want==='stun')hn[0]=hn[1]=0;for(let i=0;i<2;i++)hold[i]+=(hn[i]-hold[i])*(1-Math.exp(-dt*(easy?6:30)));
    // single fingers twitch
    if((fT-=dt)<0){fT=.05+Math.random()*(hot?.12:.45);fI=Math.random()*8|0;ft[fI]=ft[fI]?0:(Math.random()-.35)*.75}for(let i=0;i<8;i++)fv[i]+=(ft[i]*(want==='stun'?.3:want==='calm'?.06:1)-fv[i])*(1-Math.exp(-dt*28));
    // head and eyes follow the player when she could see them: s.px, s.pz (and s.hidden)
    let yy=0,pp=0,on=0;if(s.px!==undefined&&!s.hidden&&s.mode==='play'){const dx=s.px-s.x,dz=s.pz-s.z,dd=Math.hypot(dx,dz),a=wrap(Math.atan2(dx,dz)-s.face);if(dd<(hot?30:9)&&Math.abs(a)<1.5){on=o.trk;yy=a;pp=-Math.atan2(1.62-1.5,Math.max(.6,dd))}}
    trY+=(yy*on-trY)*(1-Math.exp(-dt*(hot?14:7)));trP+=(pp*on-trP)*(1-Math.exp(-dt*7));const own_=1-on*.85;
    o.nw=o.nw*own_+hold[0]*own_+cl(trY,-1.05,1.05);o.np+=trP*.4;o.nr+=hold[1];o.ew=cl(o.ew*own_+trY-cl(trY,-1.05,1.05)-hold[0]*.4*own_,-.45,.45);
    solve(s);cloth(dt,s);
    mount.quaternion.copy(B.head.D);mount.position.copy(ta.copy(B.head.rp).applyQuaternion(B.head.D).negate().add(B.head.p));
    // light
    const menu=s.mode==='menu',d=s.dist??8;
    U.uRim.value=menu?.30:(hot||want==='scare'?1.15:.7)*Math.max(.3,1-d/32)*.95;
    U.uEye.value=Math.max(0,o.glow)*(1-ss(.75,1,o.lid));
    const open=1-ss(.7,1,o.lid),op=(.04+.10*cl(o.glow-.6))*cl(o.glow*2)*open*(want==='scare'?.3:1);
    for(let i=0;i<2;i++){const b=i?B.eyeR:B.eyeL,e=eyes[i];ta.set(0,-.001,want==='scare'?.013:.017).applyQuaternion(B.head.D).add(b.p).multiplyScalar(HT);e.position.copy(ta);e.material.opacity=op;e.visible=op>.02;e.scale.setScalar((menu?.045:.05+.02*cl(o.glow-.6))*(hot?1.12:1))}
    face.set({jaw:cl(o.jaw,0,1.25),grin:cl(o.grin),brow:cl(o.brow),wide:cl(-o.lid/.28),blink:cl(o.lid),glow:cl(o.glow*.32,0,.5),look:{x:o.ew-tw[1]*.7,y:o.ep-tw[0]*.5}});face.update(dt,clock);
    hair.rim.value=Math.min(1,U.uRim.value)*.6;hair.update(dt,clock);
    return landed}

  const DH=new Q,DS=new Q,pole=new V,tgt=new V,D=new Q,anks=[new V,new V],err=[0,0];
  function solve(s){
    group.position.set(s.x,0,s.z);group.rotation.y=s.face;
    const H=B.hips;eul(DH,o.hp,o.hw,o.hr);H.D.copy(DH);
    // hips as high as the pose wants and the legs allow
    let y=H.rp.y+o.hy;H.p.set(H.rp.x+o.hx,0,H.rp.z+o.hz);
    feet.forEach((f,i)=>{footPoint(f,s,anks[i]);const l=legs[i];tgt.copy(l.t.rp).sub(H.rp).applyQuaternion(DH).add(H.p);const dx=anks[i].x-tgt.x,dz=anks[i].z-tgt.z,L=LEG*(f.air?.999:.990),h=L*L-dx*dx-dz*dz;const top=anks[i].y+Math.sqrt(Math.max(.02,h))-tgt.y;if(!f.air||f.pitch<0)y=Math.min(y,top)});
    hipY=hipY<0?y:y<hipY?mix(hipY,y,.75):mix(hipY,y,.22);H.p.y=Math.min(hipY,y+.012);
    place(H);write(H);
    // back: three joints share the lean
    let p=H;const chain=[B.Bone,B.chest,chestB],sh=[.28,.34,.38];
    chain.forEach((b,i)=>{eul(DS,o.sp*sh[i],o.sw*sh[i],o.sr*sh[i]);D.copy(p.D).multiply(DS);fk(b,D);write(b);p=b});
    // head is set in her own axes, so it holds level whatever her back does
    eul(DS,o.np+tw[0],o.nw+tw[1],o.nr+tw[2]);D.copy(chestB.D).slerp(DS,.42);fk(B.neck,D);write(B.neck);fk(B.head,DS);write(B.head);
    for(const n of['eyeL','eyeR']){const b=B[n];eul(D,o.ep-tw[0]*.5,o.ew-tw[1]*.7,0);D.premultiply(B.head.D);fk(b,D);write(b)}
    for(const l of lids){l.b.o.quaternion.slerpQuaternions(l.a,l.s,o.lid)}
    for(const b of brows)b.b.o.position.y=b.p0.y+(b.b.n.startsWith('Brow1')?-.55:.45)*o.brow;
    // legs
    feet.forEach((f,i)=>{const l=legs[i];fk(l.t,l.t.D);const yaw=f.yaw-s.face;
      const toeOut=f.s*.10;pole.set(sin(yaw*.5+toeOut),0,cos(yaw*.5+toeOut));tgt.copy(anks[i]);err[i]=ik(l.t,l.k,l.r,tgt,pole);write(l.t);write(l.k);
      eul(D,f.pitch,yaw,0);l.f.p.copy(anks[i]);l.f.D.copy(D);place(l.f);write(l.f);
      l.foot.p.copy(l.foot.rp).sub(l.f.rp).applyQuaternion(D).add(l.f.p);l.foot.D.copy(D);write(l.foot);
      eul(D,f.pitch>0?(f.air?f.pitch*.7:0):f.pitch,yaw,0);fk(l.toe,D);write(l.toe)});
    // arms
    for(const a of armsR){const S=a.s,m=S==='L'?1:-1,g_=n=>o[S+n];
      eul(DS,0,-m*o.sf*.6,m*(o.su+(S==='L'?1:-.5)*o.ua)*.75);D.copy(chestB.D).multiply(DS);fk(a.sh,D);write(a.sh);fk(a.up,a.up.D);
      const k=cl(g_('face'));tgt.set(m*g_('x'),g_('y'),g_('z'));const t1=tgt.clone().applyQuaternion(chestB.D).add(chestB.p).lerp(tgt.applyQuaternion(B.head.D).add(td.set(0,1.487,.09).sub(B.head.rp).applyQuaternion(B.head.D)).add(B.head.p),k);
      if(k<.5){push(t1,.045);td.set(m*g_('dx'),g_('dy'),g_('dz')).normalize().applyQuaternion(chestB.D);const dv=td.clone();for(let i=0;i<3;i++)if(!skirt(t1,dv,m))break}
      pole.set(m*g_('ex'),g_('ey'),g_('ez')).applyQuaternion(chestB.D);
      ik(a.up,a.fo,a.r,t1,pole);
      const el=a.fo.p.clone();if(push(el,.05)>0){pole.copy(el).sub(a.up.p);ik(a.up,a.fo,a.r,t1,pole)}
      write(a.up);
      a.ha.p.copy(a.ha.rp).sub(a.fo.rp).applyQuaternion(a.fo.D).add(a.fo.p);
      tgt.set(m*g_('dx'),g_('dy'),g_('dz')).normalize();pole.set(m*g_('px'),g_('py'),g_('pz'));
      DS.copy(basis(nq,tgt,pole)).multiply(a.qh);D.copy(k>.5?B.head.D:chestB.D).multiply(DS);
      // half of the wrist's twist goes to the forearm, so the sleeve doesn't wring
      const ax=a.ha.p.clone().sub(a.fo.p).normalize(),rel=D.clone().multiply(tq.copy(a.fo.D).invert());if(rel.w<0)rel.set(-rel.x,-rel.y,-rel.z,-rel.w);
      const tw_=2*Math.atan2(rel.x*ax.x+rel.y*ax.y+rel.z*ax.z,rel.w);a.fo.D.premultiply(tq2.setFromAxisAngle(ax,cl(wrap(tw_),-2.2,2.2)*.5));write(a.fo);
      a.ha.D.copy(D);write(a.ha);
      for(const f of a.fing){const c=(f.i===1?g_('c1'):g_('c2')*(f.i===3?.8:1))+fv[(S==='L'?0:4)+f.n]*(f.i===1?.55:.8);DS.setFromAxisAngle(a.axis,c*f.k);if(f.i===1)DS.premultiply(tq2.setFromAxisAngle(a.palm,f.sp*g_('sp')*m*-1));f.b.par===a.ha?D.copy(a.ha.D):D.copy(f.b.par.D);D.multiply(DS);f.b.D.copy(D);write(f.b)}
      a.th.forEach((b,i)=>{DS.setFromAxisAngle(a.axis,g_('c2')*[.15,.35,.5][i]);D.copy(b.par.D).multiply(DS);b.D.copy(D);write(b)});
    }
    group.updateMatrixWorld(true)}
  const headPos=v=>v.set(0,1.468,.19).sub(B.head.rp).applyQuaternion(B.head.D).add(B.head.p).multiplyScalar(HT).applyQuaternion(group.quaternion).add(group.position);
  return{group,hair,face,eyes,head:B.head.o,update,headPos,snap,mount,rig,body,poses:Object.keys(POSES),debug:{mount,B,feet,legs,meshes,body,U,err,get phase(){return ph},get pose(){return cur},get v(){return Math.hypot(vx,vz)},o,HT}};
}

// The model wears wide sleeves; bare arms need to be thin. Pulls them in towards the bone, down to the width of the wrist.
function slimArms(T,m,B,rig){
  const g=m.geometry,P=g.attributes.position,si=g.attributes.skinIndex,sw=g.attributes.skinWeight,bn=m.skeleton.bones.map(b=>b.name),n=P.count;
  const M=rig.matrixWorld.clone().invert().multiply(m.skeleton.bones[0].matrixWorld).multiply(m.skeleton.boneInverses[0]).multiply(m.bindMatrix),I=M.clone().invert(),v=new T.Vector3,q=new T.Vector3,ax=new T.Vector3;
  const out=new Float32Array(n*3),s2=(a,b,x)=>{x=Math.min(1,Math.max(0,(x-a)/(b-a)));return x*x*(3-2*x)};
  for(let i=0;i<n;i++){v.fromBufferAttribute(P,i);let f=0,S='';for(let k=0;k<4;k++){const w=sw.getComponent(i,k),b=bn[si.getComponent(i,k)];if(w>0&&/^(forearm|upper_arm)/.test(b)){f+=w;S=b.slice(-1)}}
    if(f>.02){v.applyMatrix4(M);const a=B['upper_arm'+S].rp,b=B['forearm'+S].rp,c=B['hand'+S].rp;
      const near=(p,r)=>{ax.copy(r).sub(p);const L=ax.length();ax.divideScalar(L);const t=q.copy(v).sub(p).dot(ax);return[t/L,q.copy(p).addScaledVector(ax,Math.max(-.02,Math.min(L+.03,t))).distanceTo(v)]};
      const u=near(a,b),w=near(b,c),low=w[0]>.0&&w[1]<u[1]+.02,t=low?w[0]:u[0],[p,r]=low?[b,c]:[a,b];near(p,r);
      const lim=low?.034-.009*s2(.1,.65,t)+.0055*s2(.72,.97,t):.036+.05*(1-s2(.25,.75,t)),d=q.distanceTo(v);if(d>lim)v.sub(q).multiplyScalar((lim+(d-lim)*.12)/d).add(q);v.applyMatrix4(I)}
    out.set([v.x,v.y,v.z],i*3)}
  g.setAttribute('position',new T.BufferAttribute(out,3))}

// Marks the cloth of the skirt for its shader (aSk: place at rest, how much it is shaped there), takes out the lid that closed it underneath, and gives her
// dark stockings from the shoes up instead, so a lifted heel shows a leg and not a hole. Returns the way from her own measures into the mesh's (the model's rest pose stands straight in both, so normals need no turning).
function skirtMesh(T,m,B,rig){
  const g=m.geometry,P=g.attributes.position,N=g.attributes.normal,uv=g.attributes.uv,si=g.attributes.skinIndex,sw=g.attributes.skinWeight,bones=m.skeleton.bones,bn=bones.map(b=>b.name),n=P.count;
  const M=rig.matrixWorld.clone().invert().multiply(m.skeleton.bones[0].matrixWorld).multiply(m.skeleton.boneInverses[0]).multiply(m.bindMatrix),I=M.clone().invert(),v=new T.Vector3;
  const RS=10,RN=4,add=2*RS*RN,sk=new Float32Array((n+add)*4),lid=new Uint8Array(n);let shoe=-1,sd=9;
  for(let i=0;i<n;i++){v.fromBufferAttribute(P,i).applyMatrix4(M);let leg=0,foot=0,arm=0;for(let k=0;k<4;k++){const w=sw.getComponent(i,k),b=bn[si.getComponent(i,k)];if(!w)continue;if(/^(thigh|shin|hips)/.test(b))leg+=w;else if(/^(foot|toe|IK)/.test(b))foot+=w;else if(/^(f_|thumb|hand|forearm|upper)/.test(b))arm+=w}
    const rho=Math.hypot(v.x/.292,(v.z-.062)/.224);let w=0;
    if(leg>.5&&arm<.05&&foot<.2&&v.y<.93){if(v.y<.105&&rho<.86)lid[i]=1;else w=Math.min(1,Math.max(0,(.93-v.y)/.10))}
    if(foot>.9&&v.y<.06&&Math.abs(v.y-.045)<sd){sd=Math.abs(v.y-.045);shoe=i}
    sk.set([v.x,v.y,v.z,w],i*4)}
  const grow=(a,s)=>{const o=new Float32Array((n+add)*s);for(let i=0;i<n;i++)for(let k=0;k<s;k++)o[i*s+k]=a.getComponent(i,k);return o};
  const p=grow(P,3),no=grow(N,3),u=grow(uv,2),w=grow(sw,4),j=new Uint16Array((n+add)*4);for(let i=0;i<n;i++)for(let k=0;k<4;k++)j[i*4+k]=si.getComponent(i,k);
  const ix=[],G=g.index;for(let i=0;i<G.count;i+=3){const a=G.getX(i),b=G.getX(i+1),c=G.getX(i+2);if(!(lid[a]||lid[b]||lid[c]))ix.push(a,b,c)}
  const NI=I.clone().setPosition(0,0,0);let o=n;
  for(const s of['L','R']){const k=B['shin'+s].rp,f=B['foot'+s].rp,at=B['IK_Foot_'+s].rp,sh=bn.indexOf('shin'+s),fo=bn.indexOf('foot'+s),z0=.060;
    for(let r=0;r<RN;r++){const y=[.050,.105,.20,.40][r],R=[.026,.030,.037,.050][r],t=(y-at.y)/(k.y-at.y),cx=at.x+(k.x-at.x)*Math.max(0,t),cz=(r?at.z+(k.z-at.z)*Math.max(0,t):at.z)+(r<2?.008:0);
      for(let q=0;q<RS;q++,o++){const a=q/RS*Math.PI*2;v.set(cx+Math.sin(a)*R,y,cz+Math.cos(a)*R).applyMatrix4(I).toArray(p,o*3);v.set(Math.sin(a),0,Math.cos(a)).applyMatrix4(NI).normalize().toArray(no,o*3);
        u[o*2]=uv.getX(shoe);u[o*2+1]=uv.getY(shoe);j[o*4]=sh;j[o*4+1]=fo;w[o*4]=r?1:.3;w[o*4+1]=r?0:.7;if(r){const A=o-RS,b=(q+1)%RS-q;ix.push(A,A+b,o,o,A+b,o+b)}}}}
  g.setAttribute('position',new T.BufferAttribute(p,3));g.setAttribute('normal',new T.BufferAttribute(no,3));g.setAttribute('uv',new T.BufferAttribute(u,2));g.setAttribute('skinWeight',new T.BufferAttribute(w,4));g.setAttribute('skinIndex',new T.BufferAttribute(j,4));g.setAttribute('aSk',new T.BufferAttribute(sk,4));g.setIndex(ix);
  return m.matrixWorld.clone().invert().multiply(rig.matrixWorld)}
