/* Night Rounds, the game. Rules, map, HUD and Sister Agnes' behaviour; hd/world.js draws it, hd/sound.js plays it. */
import {T,makeWorld,canvasTex,rnd} from './world.js';
import {loadAgnes} from './agnes.js';
import {makeSound} from './sound.js';
import {makeReveal} from './reveal.js';
import {makeHands} from './hands.js';
window.NR_RUN=function(){
const $=id=>document.getElementById(id);
/* touch the page only when something really changed: the same value written 60 times a second still costs time */
const put=(e,k,v)=>{v=String(v);if(k==='text'){if(e.textContent!==v)e.textContent=v}else if(e.style[k]!==v)e.style[k]=v};
const coarse=matchMedia('(pointer:coarse)').matches;
if(coarse)document.body.classList.add('coarse');

/* grain */
{const c=document.createElement('canvas');c.width=c.height=160;const x=c.getContext('2d'),d=x.createImageData(160,160);for(let i=0;i<d.data.length;i+=4){const v=Math.random()*255;d.data[i]=d.data[i+1]=d.data[i+2]=v;d.data[i+3]=255}x.putImageData(d,0,0);$('grain').style.backgroundImage=`url(${c.toDataURL()})`}

{const c=document.createElement('canvas');c.width=c.height=220;const x=c.getContext('2d');x.fillStyle='#fff';x.fillRect(0,0,220,220);x.globalCompositeOperation='destination-out';for(let i=0;i<260;i++){x.globalAlpha=Math.random()*0.6;const r=Math.random()*1.5;x.beginPath();x.arc(Math.random()*220,Math.random()*220,r,0,7);x.fill()}x.globalAlpha=0.45;x.lineWidth=1;for(let i=0;i<6;i++){x.beginPath();const a=Math.random()*220,b=Math.random()*220;x.moveTo(a,b);x.lineTo(a+Math.random()*60-30,b+Math.random()*60-30);x.stroke()}document.documentElement.style.setProperty('--grunge',`url(${c.toDataURL()})`)}

/* ---------- map ---------- */
const S=2;
const MAP=[
"#################################",
"#.....#......D#.......#.........#",
"#.B.B.#L.........B.B..#...k.....#",
"#..........2..#.......#..nnn....#",
"#.B.B.#.......#.....1.#.........#",
"#.....#.....L.#.L.....#L........#",
"###.#####.#########.#####O#######",
"#...............................#",
"#..P..........n.................#",
"#.............c.................#",
"#####.#######.#######.######.####",
"#.......#.......#......D#.......#",
"#L......#.B.B...#.......#...G...#",
"#.......#.......#...3...#.......#",
"#.......#.B.B...#L......#.....M.#",
"#......D#.......#......D#......L#",
"####.##########.#########.#######",
"#...............................X",
"#..L..........L.................#",
"#################################"];
const R=MAP.length,C=MAP[0].length;
const grid=MAP.map(s=>s.split(''));
const W=c=>c*S+S/2;
const cellOf=v=>Math.floor(v/S);
const ch=(c,r)=>(r<0||r>=R||c<0||c>=C)?'#':grid[r][c];
const G={power:false,gate:false};
const solid=(c,r)=>{const k=ch(c,r);if(k==='X')return !G.open;return '#LBnGXD'.includes(k)||(k==='O'&&!G.gate)};
const blocksSight=(c,r)=>{const k=ch(c,r);return '#LGXnD'.includes(k)||(k==='O'&&!G.gate)};
const ents={};
grid.forEach((row,r)=>row.forEach((k,c)=>{if('PMc123k'.includes(k)){(ents[k]=ents[k]||[]).push([c,r]);grid[r][c]='.'}}));
const floorCells=[];grid.forEach((row,r)=>row.forEach((k,c)=>{if(!solid(c,r)&&k!=='O')floorCells.push([c,r])}));
const PANEL={x:W(25)+1.22,y:1.3,z:W(6)+1.02};// the gate's push button
const N4=[[1,0],[-1,0],[0,1],[0,-1]];
const roomName=(c,r)=>{
 if(r>=7&&r<=9)return 'Main corridor';if(r>=17)return 'Ambulance corridor';
 if(r<6){if(c<6)return 'Ward A';if(c<14)return 'Linen store';if(c<22)return 'Ward B';return "Matron's office"}
 if(c<8)return 'Changing room';if(c<16)return 'Ward C';if(c<24)return 'Pharmacy';return 'Generator room'};

/* ---------- picture and sound ---------- */
let V,scene,camera,agnes,reveal,lockIn,hands,tSalt,puff;const S_=makeSound({lean:coarse}),A=S_.A,sfx=S_.sfx;
const cv=$('world');
const meshes={genFuses:[]},items=[],deco=[],drawers=[],hides=[],chevs=[],cellBox=new Map();let routeKey='',route=[];
const lit=o=>V.patch(new T.MeshStandardMaterial(o));
/* pickups: a ceramic cartridge fuse with brass caps, and the matron's photo ID keycard on a lanyard */
function fuseModel(){const g=new T.Group(),b=new T.Group();g.add(b);
 const lab=canvasTex(256,64,(x,w,h)=>{x.fillStyle='#e9e2cf';x.fillRect(0,0,w,h);x.fillStyle='#a3261f';x.fillRect(0,0,w,13);x.fillRect(0,h-13,w,13);x.fillStyle='#211d18';x.font='bold 26px Archivo,Arial,sans-serif';x.textAlign='center';x.fillText('30A · 415V',w/2,43);for(let i=0;i<40;i++){x.fillStyle='rgba(90,70,40,'+Math.random()*.12+')';x.fillRect(Math.random()*w,Math.random()*h,3,3)}});
 const cer=lit({map:lab,roughness:.45}),brass=lit({color:0xc39a42,roughness:.3,metalness:.65,emissive:0x1a0f00});
 const body=new T.Mesh(new T.CylinderGeometry(.042,.042,.17,20),cer);b.add(body);
 [-1,1].forEach(sg=>{const cap=new T.Mesh(new T.CylinderGeometry(.048,.048,.04,20),brass);cap.position.y=sg*.1;b.add(cap);const rim=new T.Mesh(new T.TorusGeometry(.046,.005,6,20),brass);rim.rotation.x=Math.PI/2;rim.position.y=sg*.08;b.add(rim);
  const tag=new T.Mesh(new T.BoxGeometry(.055,.05,.006),brass);tag.position.y=sg*.14;b.add(tag);const hole=new T.Mesh(new T.CylinderGeometry(.011,.011,.008,10),new T.MeshBasicMaterial({color:0x14100a}));hole.rotation.x=Math.PI/2;hole.position.set(0,sg*.148,0);b.add(hole)});
 b.rotation.z=Math.PI/2;b.position.y=.048;b.scale.setScalar(1.1);return g}
function cardModel(){const g=new T.Group();
 const face=canvasTex(340,216,(x,w,h)=>{x.fillStyle='#f1ede2';x.fillRect(0,0,w,h);x.fillStyle='#8f1d1d';x.fillRect(0,0,w,46);x.fillStyle='#fff';x.font='bold 21px Archivo,Arial,sans-serif';x.fillText("ST. BRIGID'S HOSPITAL",16,31);
  x.fillStyle='#b9b4a6';x.fillRect(16,62,92,116);x.fillStyle='#57534a';x.beginPath();x.arc(62,104,24,0,7);x.fill();x.beginPath();x.ellipse(62,170,40,34,0,Math.PI,0);x.fill();x.fillStyle='#e8e3d4';x.fillRect(38,76,48,12);
  x.fillStyle='#1d1b17';x.font='bold 24px Archivo,Arial,sans-serif';x.fillText('SISTER AGNES',124,86);x.font='15px Archivo,Arial,sans-serif';x.fillStyle='#4b473f';x.fillText('Matron · Ward 13',124,110);x.fillText('Staff no. 0013',124,131);
  x.fillStyle='#8f1d1d';x.font='bold 17px Archivo,Arial,sans-serif';x.fillText('ALL ACCESS',124,162);x.fillStyle='#1d1b17';for(let i=0,xx=124;xx<322;i++){const bw=1+Math.floor(Math.random()*3);x.fillRect(xx,176,bw,26);xx+=bw+1+Math.floor(Math.random()*3)}
  x.fillStyle='rgba(120,80,40,.18)';x.beginPath();x.ellipse(290,70,26,18,.4,0,7);x.fill()});
 const white=lit({color:0xe8e4d8,roughness:.4}),top=lit({map:face,roughness:.35});
 const card=new T.Mesh(new T.BoxGeometry(.2,.005,.127),[white,white,top,white,white,white]);card.position.y=.004;g.add(card);
 const clip=new T.Mesh(new T.BoxGeometry(.03,.008,.022),lit({color:0x9aa0a4,roughness:.3,metalness:.6}));clip.position.set(-.115,.006,0);g.add(clip);
 const strap=new T.Mesh(new T.TorusGeometry(.14,.011,4,36),lit({color:0x7a1414,roughness:.9}));strap.rotation.x=Math.PI/2;strap.scale.set(1,.6,1);strap.position.set(-.27,.006,.01);g.add(strap);
 return g}
async function build(progress){
 V=await makeWorld({cv,coarse,S,C,R,ch,roomName,cellOf,progress});scene=V.scene;camera=V.camera;try{if(coarse)V.lv=Math.max(V.lv,Math.min(3,+sessionStorage.getItem('nr-lost')||0))}catch(e){}progress(.4);
 agnes=await loadAgnes({T,gl:V.gl,tex:V.tex,patch:m=>V.patch(m),coarse});scene.add(agnes.group);V.her={o:agnes.group,x:()=>agnes.group.position.x,z:()=>agnes.group.position.z};agnes.group.traverse(o=>{if(o.material?.defines){o.material.defines.NR_HER='';o.material.needsUpdate=true}});
 // the landing page shows her as she was; now and then the picture breaks and the real face looks out
 reveal=makeReveal({T,V,agnes,S:S_});try{await reveal.ready}catch(e){console.warn(e)}
 const up=new T.Vector3(0,1,0),L=V.L;
 const addBox=(c,r,b)=>{const k=c+','+r;b&&(cellBox.get(k)||cellBox.set(k,[]).get(k)).push({x0:b.x0+.02,x1:b.x1-.02,z0:b.z0+.02,z1:b.z1-.02})};
 // hiding places and furniture footprints, same cells and rules as before
 grid.forEach((row,r)=>row.forEach((k,c)=>{
  if(k==='L'||k==='B'){const free=([dx,dy])=>!solid(c+dx,r+dy)&&ch(c+dx,r+dy)!=='O';let o=k==='L'?N4.find(([dx,dy])=>ch(c-dx,r-dy)==='#'&&free([dx,dy])):null;o=o||N4.find(free);if(!o)return;
   const[dx,dz]=o,yaw=Math.atan2(-dx,-dz);
   if(k==='L'){const bank=[],ry=Math.atan2(dx,dz),doors=V.find('locker_door',c,r);
    const at=(x,z)=>new T.Vector3(x,0,z).applyAxisAngle(up,ry).add(new T.Vector3(W(c),0,W(r)));
    const p=at(-1,-1),q=at(1,.955);addBox(c,r,{x0:Math.min(p.x,q.x),x1:Math.max(p.x,q.x),z0:Math.min(p.z,q.z),z1:Math.max(p.z,q.z)});
    for(let i=0;i<4;i++){const lx=-.75+i*.5,cam=at(lx,.66),front=at(lx,1.35),out=at(lx,2),d=doors.find(d=>d.i===i);const node=d?d.node:new T.Group();
     const h={kind:'locker',c,r,ex:c+dx,er:r+dz,yaw,uses:0,hx:cam.x,hz:cam.z,hy:1.6,fx:front.x,fz:front.z,px:out.x,pz:out.z,reach:1.5,label:'Hide in locker',door:node,ry:node.rotation.y,open:0,want:0,bank};
     const hinge=new T.Group();if(d){hinge.position.copy(node.position);hinge.quaternion.copy(node.quaternion);node.parent.add(hinge);hinge.add(node);node.position.set(0,0,0);node.rotation.set(0,0,0)}h.door=node;bank.push(h);hides.push(h)}}
   else{const bed=V.find('bed',c,r)[0];if(bed)addBox(c,r,V.box(bed));
    hides.push({kind:'bed',c,r,ex:c+dx,er:r+dz,yaw,uses:0,hx:W(c)+dx*.1,hz:W(r)+dz*.1,hy:.28,fx:W(c),fz:W(r),px:W(c+dx),pz:W(r+dz),reach:2,label:'Hide under bed'})}}
  if(k==='n')V.find('desk',c,r).forEach(o=>addBox(c,r,V.box(o)));
  if(k==='D'){const cb=V.find('cabinet',c,r)[0];if(!cb)return console.warn('no cabinet',c,r);addBox(c,r,V.box(cb));const dn=cb.sub.drawer,dd=cb.sub.door;
   drawers.push({x:cb.x,z:cb.z,fx:W(c),fz:W(r),reach:2.1,label:'Search the drawers',o:0,want:0,node:dn,base:dn?.position.z,dist:.3,door:dd,swing:1.5})}
  if(k==='G'){V.find('generator',c,r).forEach(o=>addBox(c,r,V.box(o)));const fb=V.find('fuse_board',c,r)[0];if(fb){addBox(c,r,V.box(fb));
    const g=new T.Group();g.applyMatrix4(fb.mat);scene.add(g);const o=new T.Vector3(0,0,1).applyQuaternion(g.quaternion);
    const led=new T.Mesh(new T.SphereGeometry(.028,12,8),new T.MeshBasicMaterial({color:0xff2020}));led.position.set(.43,1.57,.155);g.add(led);meshes.genLed=led;
    for(let i=0;i<3;i++){const w=new T.Group(),f=fuseModel();f.children[0].rotation.z=0;f.children[0].position.y=0;f.children[0].scale.setScalar(1.02);w.add(f);w.position.copy(g.localToWorld(new T.Vector3(-.29+i*.29,1.085,.20)));w.quaternion.copy(g.quaternion);w.visible=false;w.userData={home:w.position.clone(),out:o,in:1};scene.add(w);meshes.genFuses.push(w)}}}
 }));
 if(!meshes.genLed)meshes.genLed=new T.Mesh(new T.BoxGeometry(.01,.01,.01),new T.MeshBasicMaterial());
 V.parts.filter(o=>o.role==='deco'||o.role==='nightstand').forEach(o=>{const d={n:o.n,x:o.x,z:o.z,r:o.rad||0,box:null};const b=d.r&&V.box(o);if(b)d.box={x0:b.x0+.02,x1:b.x1-.02,z0:b.z0+.02,z1:b.z1-.02};deco.push(d);
  if(o.role==='nightstand'){const fx=Math.sin(o.ry),fz=Math.cos(o.ry),n=o.sub.drawer;drawers.push({x:o.x,z:o.z,fx:o.x+fx*.62,fz:o.z+fz*.62,reach:1.7,label:'Search the bedside drawer',o:0,want:0,node:n,base:n?.position.z,dist:.29})}});
 // office gate, exit shutter, reader
 {const g=V.find('gate')[0];meshes.gate={doors:[],open:0};if(g)for(const s of['left','right']){const n=g.sub[s+'_door'];n&&meshes.gate.doors.push({pv:n,sgn:s==='left'?1:-1})}if(g)try{latch(g)}catch(e){console.warn("latch",e)}
  // the push button beside it: dead without power, green with it
  const lx=PANEL.x,lz=PANEL.z,pg=new T.Group(),pm=(q,m,y,z)=>{const o=new T.Mesh(q,m);o.position.set(0,y,z);pg.add(o);return o};pg.position.set(lx,PANEL.y,lz);scene.add(pg);
  pm(new T.BoxGeometry(.20,.32,.05),lit({color:0x5b625c,roughness:.5,metalness:.35}),.035,0);
  pm(new T.PlaneGeometry(.165,.0825),lit({roughness:.7,map:canvasTex(256,128,(x,w,h)=>{x.fillStyle='#d8d0b8';x.fillRect(0,0,w,h);x.strokeStyle='#23211c';x.lineWidth=6;x.strokeRect(6,6,w-12,h-12);x.fillStyle='#23211c';x.textAlign='center';x.font='bold 54px Archivo,Arial,sans-serif';x.fillText('GATE',w/2,64);x.font='bold 24px Archivo,Arial,sans-serif';x.fillText('PUSH TO OPEN',w/2,100)})}),.132,.0262);
  pm(new T.TorusGeometry(.049,.008,10,28),lit({color:0x9aa09c,roughness:.3,metalness:.7}),0,.027);
  const cap=pm(new T.CylinderGeometry(.041,.044,.026,28),lit({color:0x33403a,roughness:.4,emissive:0x30ff60,emissiveIntensity:0}),0,.036);cap.rotation.x=Math.PI/2;meshes.push=cap;meshes.pushGlow=V.halo(lx,PANEL.y,lz+.07,.42,0x30ff60,.55);
  meshes.shutter=V.find('shutter')[0]?.node;const dawn=new T.Mesh(new T.PlaneGeometry(2.4,L.H),new T.MeshBasicMaterial({fog:false,map:canvasTex(64,128,(x,w,h)=>{const g=x.createLinearGradient(0,0,0,h);g.addColorStop(0,'#7d8fa3');g.addColorStop(.55,'#c4c4bb');g.addColorStop(.63,'#3b3f3c');g.addColorStop(1,'#26292a');x.fillStyle=g;x.fillRect(0,0,w,h)})}));dawn.position.set(W(32)+1.02,L.H/2,W(17));dawn.rotation.y=-Math.PI/2;scene.add(dawn);V.dawn.position.set(W(32)+.3,1.6,W(17));
  const bx=lit({color:0x20262a,roughness:.5}),hs=new T.Mesh(new T.BoxGeometry(.05,.24,.16),bx);hs.position.set(W(32)-1.03,1.3,W(17)+1.18);scene.add(hs);const rd=new T.Mesh(new T.BoxGeometry(.02,.03,.09),new T.MeshBasicMaterial({color:0xff2020}));rd.position.set(W(32)-1.063,1.37,W(17)+1.18);scene.add(rd);meshes.reader=rd}
 // soft "E" nudges over things you can use
 const nT=canvasTex(128,128,x=>{const g=x.createRadialGradient(64,64,10,64,64,62);g.addColorStop(0,'rgba(255,200,90,.4)');g.addColorStop(1,'rgba(255,200,90,0)');x.fillStyle=g;x.fillRect(0,0,128,128);x.lineWidth=5;x.strokeStyle='rgba(250,220,150,1)';x.fillStyle='rgba(22,17,8,.86)';x.beginPath();x.arc(64,64,42,0,7);x.fill();x.stroke();x.fillStyle='#f6dc96';if(coarse){x.beginPath();x.arc(64,64,13,0,7);x.fill()}else{x.font='800 50px Archivo, Arial, sans-serif';x.textAlign='center';x.textBaseline='middle';x.fillText('E',64,67)}});
 const nud=s=>{const sp=new T.Sprite(new T.SpriteMaterial({map:nT,transparent:true,depthWrite:false,opacity:0,fog:false,toneMapped:false}));sp.scale.setScalar(s);sp.visible=false;sp.renderOrder=5;scene.add(sp);V.noMirror.push(sp);return sp};
 drawers.forEach(d=>{const k=d.reach<2?.35:.4;d.nudge=nud(.3);d.nudge.position.set(d.x+(d.fx-d.x)*k,d.reach<2?.98:1.12,d.z+(d.fz-d.z)*k)});
 const add=(type,[c,r],mesh,label)=>{scene.add(mesh);mesh.traverse(o=>{if(o.isMesh)o.castShadow=true});const it={type,c,r,x:W(c),z:W(r),mesh,label,taken:false,base:0};it.halo=V.halo(0,0,0,.6,type==='key'?0x8fd0ff:0xffa930,.2);it.nudge=nud(.28);items.push(it)};
 ['1','2','3'].forEach(n=>add('fuse',ents[n][0],fuseModel(),'Take the fuse'));add('key',ents.k[0],cardModel(),"Take the matron's keycard");
 // your own arms and hands, and the bottle that leaves them (hd/hands.js)
 try{hands=await makeHands({T,V,coarse,fuse:fuseModel,card:cardModel,salt:saltModel})}catch(e){console.warn(e)}
 hands=hands||{act:{take:(k,w,f)=>f(),pocket:(a,f)=>f(),press(){},fit(){},toss(f){f(camera.position.clone());return .1},swipe(){},push(){},click(){}},update(){},reset(){}};
 tSalt=saltModel();tSalt.visible=false;scene.add(tSalt);puff=makePuff();scene.add(puff);
 const chevT=canvasTex(128,128,x=>{x.strokeStyle='#cdb877';x.lineWidth=14;x.lineCap='round';x.lineJoin='round';x.shadowColor='#ffcf5a';x.shadowBlur=14;x.beginPath();x.moveTo(26,86);x.lineTo(64,46);x.lineTo(102,86);x.stroke()}),chevG=new T.PlaneGeometry(.75,.75);
 for(let i=0;i<10;i++){const m=new T.Mesh(chevG,new T.MeshBasicMaterial({map:chevT,transparent:true,depthWrite:false}));m.rotation.order='YXZ';m.visible=false;scene.add(m);V.noMirror.push(m);chevs.push(m)}
 // inside of a locker: solid walls, light only through the slits in the door
 {const gr=(x,w,h,n,a)=>{for(let i=0;i<n;i++){x.fillStyle=`rgba(40,28,12,${rnd(0,a)})`;x.beginPath();x.ellipse(rnd(0,w),rnd(0,h),rnd(2,14),rnd(3,24),0,0,7);x.fill()}};
  const wt=canvasTex(64,256,(x,w,h)=>{x.fillStyle='#161b19';x.fillRect(0,0,w,h);gr(x,w,h,30,.35);x.fillStyle='rgba(0,0,0,.35)';for(let y=20;y<h;y+=58)x.fillRect(0,y,w,3)});
  const inM=new T.MeshBasicMaterial({map:wt,side:T.BackSide,color:0x4a4f4c}),none=new T.MeshBasicMaterial({visible:false});
  const box=new T.Mesh(new T.BoxGeometry(.44,2.1,.52),[inM,inM,inM,inM,none,inM]);box.position.y=1.09;
  const Hh=2.1,gT=canvasTex(128,512,(x,w,h)=>{x.fillStyle='#1d2321';x.fillRect(0,0,w,h);gr(x,w,h,30,.3);const slit=(y0,y1,n)=>{const step=(y1-y0)/n;for(let i=0;i<n;i++){const yy=h-(y0+i*step+step*.55)/Hh*h;x.clearRect(w*.05,yy-step*.74/Hh*h,w*.90,step*.74/Hh*h);x.fillStyle='rgba(120,135,128,.5)';x.fillRect(w*.05,yy,w*.90,1.5)}};slit(1.26,1.94,6);slit(.18,.5,4)});
  const door=new T.Mesh(new T.PlaneGeometry(.47,Hh),new T.MeshBasicMaterial({map:gT,transparent:true,alphaTest:.5,side:T.DoubleSide,color:0x5a605d}));door.position.set(0,1.09,0.255);lockIn=new T.Group();lockIn.add(box,door);lockIn.visible=false;scene.add(lockIn);V.noMirror.push(lockIn)}
 V.onStrike=l=>sfx.tube({x:l.x,z:l.z});
 dSalt=saltModel();dJunk=junkModel();scene.add(dSalt,dJunk);
 agnes.group.visible=false;progress(.6);await V.warm(1);progress(.75);V.finish([W(10),1.6,W(8)]);agnes.group.visible=true;
 // compile everything up front so nothing hitches in play
 camera.position.set(W(5),1.55,W(8));camera.rotation.set(0,-1.57,0);animMatron(0,0);V.tick(0);progress(.85);await V.warm();reveal.warm();dSalt.removeFromParent();dJunk.removeFromParent();puff.visible=false;
}
/* the latch in the middle of the gate comes in one piece with the posts, so it hung in the air when the doors swung away. Cut it out and hang it on the right door */
function latch(g){const door=g.sub.right_door;let m=null;g.node.updateMatrixWorld(true);g.node.traverse(o=>{if(!o.isMesh||m)return;for(let p=o;p;p=p.parent)if(p===door||p===g.sub.left_door)return;m=o});if(!m||!door)return;
 const q=m.geometry,pos=q.attributes.position,ix=q.index,n=ix?ix.count:pos.count,v=new T.Vector3(),mid=[],rest=[];
 for(let i=0;i<n;i+=3){const t=[0,1,2].map(k=>ix?ix.getX(i+k):i+k);let x=0;for(const k of t)x+=v.fromBufferAttribute(pos,k).applyMatrix4(m.matrixWorld).x/3;(Math.abs(x-W(25))<.5?mid:rest).push(...t)}
 if(!mid.length||!rest.length)return;const part=a=>{const c=new T.BufferGeometry();for(const k in q.attributes)c.setAttribute(k,q.attributes[k]);c.setIndex(a);c.computeBoundingBox();c.computeBoundingSphere();return c};
 const l=m.clone(false);l.geometry=part(mid);m.geometry=part(rest);m.parent.add(l);l.updateMatrixWorld(true);door.attach(l);meshes.latch=l}
/* ---------- state ---------- */
const P={x:0,z:0,yaw:0,pitch:0,stam:1,torch:true,hidden:null,bob:0,stepT:0};
const M={x:0,z:0,face:0,state:'patrol',path:[],tgt:null,t:0,sus:0,lost:0,stun:0,saw:null,repath:0,calm:0,check:null,stepT:0};
let st=null;// progress
let itemOn=null,itemK=0,hideK=0;const leanP=new T.Vector3();
let mode='menu',lt=6,scan=0,keys={},prompt=null,toastT=0,subT=0,shake=0,scareT=0,fxA=0,lastChase=0,beatT=0,beatA=0;
function fresh(){return{v:2,phase:1,fuses:0,fitted:0,taken:[],key:false,power:false,gate:false,salts:0,stash:null,searched:[],guide:null,t:0,spots:null,sv:3,open:0}}
/* random item spots each new game: fuses anywhere but the locked office, hallways too, well apart from each other; keycard in the office; salts hidden in four drawers */
function surfaceSpots(){const out=[];const add=(x,z,kind)=>out.push({x,z,kind,room:roomName(cellOf(x),cellOf(z))});
 hides.forEach(h=>{if(h.kind==='bed')add(W(h.c),W(h.r),'bed')});
 deco.forEach(d=>{if(/nightstand|tool_cart|cardboard_box|medical_box|vintage_suitcase/.test(d.n))add(d.x,d.z,'top')});
 grid.forEach((row,r)=>row.forEach((k,c)=>{if(k==='n')add(W(c),W(r),'desk')}));return out}
function pickSpots(){const[pc,pr]=ents.P[0],[mc,mr]=ents.M[0];
 const ok=(c,r)=>!solid(c,r)&&ch(c,r)!=='O'&&!hides.some(h=>h.ex===c&&h.er===r)&&!(c===mc&&r===mr);
 const cells=floorCells.filter(([c,r])=>ok(c,r));const office=cells.filter(([c,r])=>roomName(c,r)==="Matron's office");const rest=cells.filter(([c,r])=>roomName(c,r)!=="Matron's office");
 const surf=surfaceSpots().filter(p=>V.surfaceY(p.x,p.z)<1.2);
 // draw a part of the hospital first, then a place in it, so small rooms count as much as long corridors
 const zone=(x,z)=>{const n=roomName(cellOf(x),cellOf(z));return /corridor/i.test(n)?n+(cellOf(x)/11|0):n};
 const all=[...rest.map(([c,r])=>({x:W(c),z:W(r),kind:'floor'})),...surf.filter(p=>p.room!=="Matron's office")].map(p=>({...p,zone:zone(p.x,p.z)})),start=p=>Math.hypot(p.x-W(pc),p.z-W(pr));
 const fuses=[];for(let gap=16;fuses.length<3;gap-=2){for(let t=0;t<40&&fuses.length<3;t++){const near=all.filter(p=>start(p)>9&&!fuses.some(f=>f.zone===p.zone||Math.hypot(f.x-p.x,f.z-p.z)<gap));if(!near.length)break;const z=pick([...new Set(near.map(p=>p.zone))]),here=near.filter(p=>p.zone===z),top=here.filter(p=>p.kind!=='floor');
   const p={...pick(top.length&&Math.random()<.6?top:(here.some(p=>p.kind==='floor')?here.filter(p=>p.kind==='floor'):here))};const j=p.kind==='bed'?.25:p.kind==='floor'?.55:0;let ok_=false;for(let k=0;k<12&&!ok_;k++){const x=p.x+rnd(-j,j),q=p.z+rnd(-j,j);if(p.kind!=='floor'||!collide(x,q,.2,false)){p.x=x;p.z=q;ok_=true}}if(ok_)fuses.push(p)}}
 const desk=surf.filter(p=>p.room==="Matron's office"&&p.kind==='desk');const d=desk.length?pick(desk):{x:W(26),z:W(3)};
 return[...fuses.map(p=>[p.x,p.z]),[d.x+rnd(-.3,.3),d.z+rnd(-.1,.1)]]}
/* rest each pickup on whatever is under it: a bed, desk, cabinet top or the floor */
let itemsSettled=true;
function settleItems(){items.forEach((it,i)=>{const y=V.surfaceY(it.x,it.z);it.base=y+.004;it.mesh.position.set(it.x,it.base,it.z);it.mesh.rotation.y=it.rot??(it.rot=Math.random()*Math.PI*2);it.halo.position.set(it.x,y+.08,it.z);it.nudge.position.set(it.x,y+.42,it.z)})}
function pickStash(){const ix=drawers.map((_,i)=>i).sort(()=>Math.random()-0.5);return ix.slice(0,Math.min(4,ix.length))}
function placeItems(sp){items.forEach((it,i)=>{const[x,z]=sp[i];it.x=x;it.z=z;it.c=cellOf(x);it.r=cellOf(z);it.rot=undefined});settleItems()}
const inRoom=(c,r)=>{const n=roomName(c,r);return /^Ward/.test(n)?n:'the '+n.toLowerCase()};
function resetWorld(save){dLook=null;soon.length=soon.fit=soon.card=soon.gate=0;fly=null;if(tSalt)tSalt.visible=false;if(puff)puff.visible=false;hands?.reset();dSalt?.removeFromParent();dJunk?.removeFromParent();$('scare').style.opacity=0;$('fx').style.opacity=0;fxA=0;shake=0;
 st=save&&save.v===2?Object.assign(fresh(),save):fresh();if(st.fuses>1){st.fitted=Math.min(2,st.fitted+st.fuses-1);st.fuses=1}
 G.power=st.power;/* shifts saved before the gate had a button */if(st.power&&(st.key||save&&roomName(cellOf(save.px),cellOf(save.pz))==="Matron's office"))st.gate=true;G.gate=!!st.gate;if(!st.stash)st.stash=pickStash();
 if(st.sv!==3||!st.spots||st.spots.length!==items.length){st.spots=pickSpots();st.sv=3}placeItems(st.spots);
 items.forEach((it,i)=>{it.taken=st.taken.includes(i);it.mesh.visible=!it.taken;it.halo.visible=!it.taken});G.open=false;setShutter(st.open>=1?1:0);if(st.open&&st.open<1)st.open=0.001;if(meshes.gate)meshes.gate.open=st.gate?1:0;
 meshes.genFuses.forEach((f,i)=>{f.visible=i<st.fitted;f.userData.in=1});
 applyPower();
 const[pc,pr]=ents.P[0];P.x=save?.px??W(pc);P.z=save?.pz??W(pr);P.yaw=save?.yaw??-Math.PI/2;P.pitch=0;P.stam=1;P.torch=true;P.hidden=null;if(lockIn)lockIn.visible=false;hides.forEach(h=>{if(h.mark)h.mark.visible=true;if(h.door)h.door.visible=true});drawers.forEach(d=>{d.left=0;d.o=d.want=d.pend=0;if(d.node)d.node.position.z=d.base;if(d.door)d.door.rotation.y=0});
 const[mc,mr]=ents.M[0];M.x=W(mc);M.z=W(mr);Object.assign(M,{state:'patrol',path:[],tgt:null,t:0,sus:0,stun:0,saw:null,check:null,calm:0,grace:20,blind:0,face:Math.PI,hit:0});
 hides.forEach(h=>{h.uses=0;h.want=h.open=0;if(h.door)h.door.rotation.y=0});M.checkList=[];lastChase=performance.now();
 $('slats').className='';updHud();
}
function gateLight(){const on=G.power&&!st?.gate;meshes.push.material.emissiveIntensity=!G.power?0:on?1.5:.25;meshes.pushGlow.visible=on}
function applyPower(anim){
 gateLight(); meshes.genLed.material.color.set(G.power?0x30ff60:0xff2020);
 meshes.reader?.material.color.set(0xff2020);V.setPower(G.power,anim,GEN);
}

/* ---------- helpers ---------- */
function los(ax,az,bx,bz){const dx=bx-ax,dz=bz-az,d=Math.hypot(dx,dz),n=Math.ceil(d/0.25),ac=cellOf(ax),ar=cellOf(az),bc=cellOf(bx),br=cellOf(bz);for(let i=1;i<n;i++){const x=ax+dx*i/n,z=az+dz*i/n,c=cellOf(x),r=cellOf(z);if(((c===bc&&r===br)||(c===ac&&r===ar))&&ch(c,r)!=='#')continue;if(blocksSight(c,r))return false}return true}
function bfs(sc,sr,tc,tr){if(solid(tc,tr))return null;const key=(c,r)=>r*C+c,prev=new Map([[key(sc,sr),-1]]),q=[[sc,sr]];
 while(q.length){const[c,r]=q.shift();if(c===tc&&r===tr){const out=[];let k=key(c,r);while(k!==-1){out.unshift([k%C,Math.floor(k/C)]);k=prev.get(k)}return out}
  for(const[dx,dy]of N4){const nc=c+dx,nr=r+dy,k=key(nc,nr);if(!prev.has(k)&&!solid(nc,nr)){prev.set(k,key(c,r));q.push([nc,nr])}}}return null}
function goTo(x,z){let tc=cellOf(x),tr=cellOf(z),snap=false;if(solid(tc,tr)){snap=true;let best=null,bd=1e9;for(const[dx,dy]of[[1,0],[-1,0],[0,1],[0,-1]]){if(solid(tc+dx,tr+dy))continue;const q=Math.hypot(W(tc+dx)-x,W(tr+dy)-z);if(q<bd){bd=q;best=[tc+dx,tr+dy]}}if(best){tc=best[0];tr=best[1]}}const p=bfs(cellOf(M.x),cellOf(M.z),tc,tr);M.path=p?p.slice(1).map(([c,r])=>[W(c),W(r)]):[];if(M.path.length){if(!snap)M.path[M.path.length-1]=[x,z]}else if(p&&!snap&&!collide(x,z,0.2))M.path=[[x,z]];M.tgt=[x,z]}
function nearestFloor(x,z){let b=null,bd=1e9;for(const[c,r]of floorCells){const d=(W(c)-x)**2+(W(r)-z)**2;if(d<bd){bd=d;b=[c,r]}}return b}
function say(t,d=3){$('sub').textContent=t;$('sub').style.opacity=1;subT=d}
/* Sister Agnes speaks: a subtitle plus her recorded line, played from where she stands */
const LINES={
 patrol:['Lights out, children. Lights out.','Who has been out of bed?','Hush now. Sister Agnes is on her rounds.','I can smell you, dear. Soap and fear.','Time for your medicine.','Ward thirteen never sleeps.','Such a long night. Such a long, long night.','Mother always said, never leave a bed unmade.','Lights out. Soap and fear.','One. By. One.','Such a long, long night. Hush now.'],
 spot:['Out of bed again, are we?','There you are, dear.','No visitors after midnight.','Hold still. It is only a little pinch.','I see you, sweetheart.','Back to bed. Now.','I saw that. You wicked, wicked child!'],
 chase:['Do not run in my corridors!','Come back to bed!','You will catch your death out here!','Naughty, naughty.','Running only makes it hurt more.','I have all night, dear.'],
 lost:['Where did you go, sweetheart?','Hide and seek, is it? I love hide and seek.','I will find you. I always do.','You cannot hide in my hospital.','Such a long night. I love hide and seek.'],
 search:['Come out, come out.','I hear your little heart.','Are you under the bed again?','Do not make me look for you.','Hush now. I can smell you, dear.','Knock knock. Come out, come out.'],
 check:['Are you hiding, sweetheart?','Let us see what is in here.'],
 lockers:['Into the lockers, is it? One. By. One.','I saw that. Which door, dear?','Knock knock.'],
 empty:['Not this one.','Empty. Hmm.','Peekaboo... no.'],
 stun:['Ah! What... where am I?','Ugh! That smell! Who did that?','Oh... oh, my head. Why am I up?','Ammonia! You wicked, wicked child!'],
 caught:['There you are.','Lights out, dear.','Time for your injection.'],
 power:['Who turned the lights on? It is past lights-out!'],
 heard:['Do not run in my corridors!','Who has been out of bed?','Running only makes it hurt more.'],
 key:['Who has been in my office?!','That is mine. Give it back!']};
// lines she already has a recording for under another name
const SAID={heard:['chase0','patrol1','chase4']};
const TK={next:0,last:'',still:0,must:0};
// an open drawer is about the drawer: nothing from her for a while, or it sounds as if she were talking about what is in it. A chase is never silenced
function herQuiet(s){if(/^(chase|stun|caught)$/.test(M.state))return;TK.still=performance.now()/1000+s;lt=Math.max(lt,s+rnd(.5,3));if(busy()&&performance.now()/1000>TK.must)hush(.35);S_.still?.(s)}
function talk(kind,force){const now=performance.now()/1000;if(!force&&(now<TK.next||HR.D>24||busy()||now<TK.still&&M.state!=='chase'))return;TK.must=force?now+5:0;if(mode!=='play'&&!force)return;
 const all=LINES[kind],pool=all.filter(l=>l!==TK.last);const line=pick(pool.length?pool:all);TK.last=line;TK.next=now+(force?2.5:4);
 say('“'+line+'”',Math.max(2.4,line.length*0.075));
 if(!muted)S_.mouth(SAID[kind]?.[all.indexOf(line)]||kind+all.indexOf(line),kind==='stun'||kind==='chase'?1.5:1.25)}
const hush=t=>S_.hush(t),busy=()=>S_.busy(),cackle=g=>S_.cackle(g);
function toast(a,b,k){const t=$('toast');t.querySelector('small').textContent=k||'Found';t.querySelector('strong').textContent=a;t.querySelector('span').textContent=b||'';t.style.opacity=1;t.classList.add('on');toastT=3.2}
const pick=a=>a[Math.floor(Math.random()*a.length)];
/* how far a sound from her really travels to you. In plain sight: the straight line. Otherwise round through the doors, or dulled through the walls,
   whichever is shorter; and it seems to come from the last doorway on that way that you can see */
const HR={D:99,wall:false,x:0,z:0,t:0};
function hearHer(dt){HR.t-=dt;const d=Math.hypot(M.x-P.x,M.z-P.z);if(HR.t>0)return;HR.t=.15;
 if(los(M.x,M.z,P.x,P.z)){HR.wall=false;HR.D=d;HR.x=M.x;HR.z=M.z;return}
 HR.wall=true;HR.x=M.x;HR.z=M.z;let far=d+6;const p=d<30&&bfs(cellOf(P.x),cellOf(P.z),cellOf(M.x),cellOf(M.z));
 if(p){const way=Math.max(d,(p.length-1)*S*.82)+1.5;if(way<=far){far=way;for(let i=1;i<p.length&&los(P.x,P.z,W(p[i][0]),W(p[i][1]));i++){HR.x=W(p[i][0]);HR.z=W(p[i][1])}}}HR.D=far}
/* running is loud: within a room and a half she hears it, says so, and comes to where it was */
const RUN=18;let runSaid=-99;
function hearRun(){if(/^(chase|stun|caught)$/.test(M.state)||Math.hypot(M.x-P.x,M.z-P.z)>=RUN||M.grace>14)return;const now=performance.now()/1000,was=M.state;noise(P.x,P.z,RUN);
 if(now-runSaid>14&&was!=='investigate'&&!(busy()&&now<TK.must)){runSaid=now;talk('heard',true)}}
function noise(x,z,rad){if(M.state==='chase'||M.state==='stun'||M.state==='caught')return;if(Math.hypot(M.x-x,M.z-z)<rad){M.state='investigate';goTo(x,z);M.t=0}}

/* ---------- tasks: done in any order; the guide shows only for the task you pick ---------- */
const GEN={x:W(28),z:W(12)},EXIT={x:W(32),z:W(17)};
function nearestDrawer(){let b=null,bd=1e9;drawers.forEach((d,i)=>{if(st.searched.includes(i))return;const q=Math.hypot(d.x-P.x,d.z-P.z);if(q<bd){bd=q;b=d}});return b}
const capRoom=t=>t.replace(/^the /,'').replace(/^./,c=>c.toUpperCase());
function tasks(){const fz=items.filter(i=>i.type==='fuse'),key=items.find(i=>i.type==='key');
 return[...fz.map((f,i)=>({id:'fuse'+i,icon:'fuse',title:'Fuse '+(i+1),where:capRoom(inRoom(f.c,f.r)),done:f.taken,locked:!f.taken&&st.fuses>0,lock:'Fit the fuse you are carrying first',tg:f,lab:'Fuse'})),
  {id:'gen',icon:'gen',title:st.fuses?'Fit your fuse in the generator':'Fit the fuses, one at a time',where:'Generator room · '+st.fitted+'/3 fitted'+(st.fuses?' · 1 in your hand':''),done:st.power,tg:GEN,lab:'Generator'},
  {id:'gate',icon:'gate',title:"Open the gate to the matron's office",where:'Green button beside the gate, main corridor',done:!!st.gate,locked:!st.power,lock:'The button is dead until all three fuses are in',tg:PANEL,lab:'Gate'},
  {id:'key',icon:'key',title:"Take the matron's keycard",where:"Matron's office",done:st.key,locked:!st.gate,lock:'It is in her office, behind the locked gate',tg:key,lab:'Keycard'},
  {id:'exit',icon:'exit',title:'Escape through the ambulance bay',where:'Far east end of the lower corridor',done:st.phase>=5,locked:!st.key,lock:'The shutter needs her keycard',tg:EXIT,lab:'Exit'},
  {id:'salts',icon:'salt',title:'Smelling salts',where:(st.salts?st.salts+' carried · ':'')+(drawers.length-st.searched.length)+' drawers left to search',optional:true,done:st.searched.length>=drawers.length,tg:nearestDrawer(),lab:'Drawer'}]}
const TASKS=7;
function progress(){if(!st)return 0;return tasks().filter(t=>!t.optional&&t.done).length}
function guided(){if(!st||!st.guide)return null;const t=tasks().find(t=>t.id===st.guide);if(!t||t.done||t.locked||!t.tg){st.guide=null;return null}return t}
function objective(){const g=guided(),n=progress();
 if(st.open&&st.open<1)return['The shutter is opening','Hold out. She heard it.',null,''];
 if(st.open>=1)return['Get out!','The way through the ambulance bay is open.',EXIT,'Exit'];
 if(g)return[g.title,g.where,g.tg,g.lab];
 if(st.fuses)return['Fuse in hand','Fit it in the generator, then go back for the next.',null,''];
 return[n>=TASKS?'Shift over':`${n} of ${TASKS} tasks done`,coarse?'Tap the list button to see your tasks and light the way to one.':'Press Tab to see your tasks and light the way to one.',null,''];}
let lastObj='';
function updHud(){const[o,s]=objective(),n=progress(),g=guided();$('objT').textContent=o;$('objS').textContent=s;
 $('objN').textContent=n;$('objP').textContent=g?'Guide on':(coarse?'':'Tab · task list');$('obj').classList.toggle('guiding',!!g);
 $('prog').innerHTML=Array.from({length:TASKS},(_,i)=>`<i class="${i<n?'done':''}"></i>`).join('');
 if(o!==lastObj){if(lastObj){const ob=$('obj');ob.classList.remove('pop');void ob.offsetWidth;ob.classList.add('pop')}lastObj=o}
 [...$('charges').children].forEach((p,i)=>p.classList.toggle('on',i<st.salts));$('charges').parentElement.style.opacity=st.salts?1:.45;
 $('torchSt').textContent=P.torch?'Torch on · T':'Torch off · T';$('torchSt').classList.toggle('off',!P.torch);const tf=$('tSalt'),tt=$('tTorch');if(tf){tf.textContent=st.salts?'Salts '+st.salts:'Salts';tf.classList.toggle('dim',!st.salts);tt.classList.toggle('dim',!P.torch)}}
const TICON={fuse:'<path d="M9 3h6v4H9zM8 7h8v10H8zM9 17h6v4H9z"/>',gate:'<path d="M4 21V7a8 5 0 0 1 16 0v14M8 21V5M12 21V3M16 21V5M4 13h16"/>',gen:'<path d="M13 2 4 14h7l-1 8 9-12h-7z"/>',key:'<rect x="3" y="6" width="18" height="12" rx="2"/><path d="M7 10h6M7 14h3"/>',exit:'<path d="M14 4h5v16h-5M10 8l-4 4 4 4M6 12h10"/>',salt:'<path d="M10 2h4v5l3 4v10H7V11l3-4z"/><path d="M7 14h10"/>'};
function taskRows(){return tasks().map(t=>{const state=t.done?'done':t.locked?'locked':'open',on=st.guide===t.id;
 return `<li class="tk ${state}${on?' on':''}${t.optional?' opt':''}"><span class="ti"><svg viewBox="0 0 24 24">${t.done?'<path d="M5 12.5 10 17 19 7"/>':t.locked?'<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/>':TICON[t.icon]}</svg></span><span class="tx"><b>${t.title}${t.optional?' <em>optional</em>':''}${t.optional&&st.salts?' <em>'+st.salts+' carried</em>':''}</b></span>`+
  (state==='open'&&t.tg&&!t.optional?`<button class="find${on?' on':''}" data-task="${t.id}" aria-label="${on?'Turn off the guide':'Show the way to '+t.title}" title="${on?'Guide on. Tap to turn off':'Show the way'}"><svg viewBox="0 0 24 24"><circle cx="11" cy="11" r="6.5"/><path d="m16 16 5 5"/></svg><span>${on?'Guiding':'Find'}</span></button>`:'')+'</li>'}).join('')}
function openTasks(){if(mode!=='play')return;mode='paused';hush();unlock();const n=progress();
 openOverlay({eye:`Night shift · ${n} of ${TASKS} done`,title:'Your tasks',where:st.fuses?'You carry one fuse at a time. Fit it in the generator first.':'Any order. Tap the magnifier to light the way.',body:`<ul class="tasks">${taskRows()}</ul>`,go:'Back to the shift',onGo:resume,close:resume,menu:false});
 $('ovBody').querySelectorAll('.find').forEach(b=>b.onclick=()=>{const id=b.dataset.task;st.guide=st.guide===id?null:id;routeKey='';updHud();$('overlay').hidden=true;resume();if(st.guide){const t=guided();t&&say('Follow the gold arrows to the '+t.lab.toLowerCase()+'.',2.5)}})}
function taskDone(id){sfx.task();if(st.guide===id){st.guide=null;routeKey='';setTimeout(()=>say(coarse?'Done. Open the task list for the next one.':'Done. Press Tab for the next task.',3),1200)}updHud()}

/* ---------- route guidance ---------- */
function updRoute(){const tg=objective()[2];if(!tg){route=[];routeKey='';return}
 let tc=cellOf(tg.x),tr=cellOf(tg.z);const pc=cellOf(P.hidden?W(P.hidden.ex):P.x),pr=cellOf(P.hidden?W(P.hidden.er):P.z);
 const key=[pc,pr,tc,tr,G.power,G.gate].join();if(key===routeKey)return;routeKey=key;
 if(solid(tc,tr)){let b=null,bd=1e9;for(const[dx,dy]of N4){const c=tc+dx,r=tr+dy;if(!solid(c,r)){const d=Math.abs(c-pc)+Math.abs(r-pr);if(d<bd){bd=d;b=[c,r]}}}if(b)[tc,tr]=b}
 route=bfs(pc,pr,tc,tr)||[]}
function drawGuide(t){
 const show=mode==='play'&&!P.hidden&&!!guided();
 chevs.forEach((m,i)=>{const a=route[i+1],b=route[i+2]||a,pv=route[i];
  if(!show||!a){m.visible=false;return}
  const dx=(b===a?a[0]-pv[0]:b[0]-pv[0]),dz=(b===a?a[1]-pv[1]:b[1]-pv[1]);
  m.visible=true;m.position.set(W(a[0]),0.03,W(a[1]));m.rotation.set(-Math.PI/2,Math.atan2(-dx,-dz),0);
  m.material.opacity=Math.max(0.08,0.45-i*0.04)*.85});
 const pin=$('pin');if(!show){pin.style.display='none';return}
 const[, ,tg,lab]=objective();if(!tg){pin.style.display='none';return}pin.style.display='';
 const dist=Math.max(1,(route.length-1)*S);$('dist').textContent=`${lab} · ${dist} m`;
 const v=new T.Vector3(tg.x,1.3,tg.z).applyMatrix4(camera.matrixWorldInverse);
 const w=innerWidth,h=innerHeight,mx=70,my=80;let x,y,edge=false,ang=0;
 if(v.z<-0.1){const n=new T.Vector3(tg.x,1.3,tg.z).project(camera);x=(n.x+1)/2*w;y=(1-n.y)/2*h;if(x<mx||x>w-mx||y<my||y>h-my)edge=true}else edge=true;
 if(edge){let ex=v.x,ey=v.y;if(v.z>=-0.1){ey=-Math.abs(ey)-0.3}ang=Math.atan2(ex,ey);const sx=Math.sin(ang),sy=-Math.cos(ang);const k=Math.min((w/2-mx)/Math.abs(sx||1e-6),(h/2-my)/Math.abs(sy||1e-6));x=w/2+sx*k;y=h/2+sy*k}
 pin.classList.toggle('edge',edge);$('arrow').style.transform=`rotate(${ang}rad)`;pin.style.left=x+'px';pin.style.top=y+'px'}

/* ---------- interaction ---------- */
function findTarget(){
 if(P.hidden)return{label:'Leave hiding spot',act:unhide};
 const fx=-Math.sin(P.yaw),fz=-Math.cos(P.yaw);let best=null,bs=-1;
 const consider=(x,z,o,reach=2.2,bonus=0)=>{const dx=x-P.x,dz=z-P.z,d=Math.hypot(dx,dz);if(d>reach)return;const dot=d<0.25?1:(dx*fx+dz*fz)/d;const need=d<1.3?-0.15:0.45;const s=dot-d*0.1+bonus;if(dot>need&&s>bs){bs=s;best=o}};
 items.forEach(it=>{if(!it.taken)consider(it.x,it.z,{label:it.type==='fuse'&&st.fuses?'Hands full. Fit your fuse first':it.label,act:()=>take(it),item:it},2.3,it.type==='fuse'&&st.fuses?-.6:.35)});
 drawers.forEach((d,i)=>{const done=st.searched.includes(i);const o={label:done?'Searched. Nothing left':d.label,act:()=>search(i),drawer:i};consider(d.fx,d.fz,o,d.reach);consider(d.x,d.z,o,d.reach)});
 hides.forEach(h=>{const o={label:h.label,act:()=>hide(h),hide:h};consider(h.fx,h.fz,o,h.reach);consider(h.hx,h.hz,o,h.reach)});
 consider(W(28),W(12),{label:st.power?'The generator hums':st.fuses?'Fit the fuse':`Generator · ${st.fitted}/3 fuses fitted`,act:fitFuses},2.4);
 if(!st.gate){const o={label:G.power?'Push the green button':'Gate button. No power',act:pushGate};consider(PANEL.x,PANEL.z,o,2.2,.1);consider(W(25),W(6),G.power?{label:'Locked. Push the green button beside the gate',act:()=>{sfx.deny();say('Locked. The green button is on the wall beside the gate.')}}:{label:'Locked. The gate has no power',act:()=>{sfx.deny();say('It won\'t budge. The gate needs power: fit all three fuses.')}},2)}
 if(!st.open)consider(W(31.5),W(17),{label:st.key?'Swipe keycard':'Shutter locked. Needs a keycard',act:exitTry},2.4);
 return best;
}
/* things the hands do take a moment to happen: the hand has to get there first. Counted in play time, so a pause holds them */
const soon=[],later=(t,fn)=>soon.push({t,fn}),soonTick=dt=>{for(const k of soon.slice())if((k.t-=dt)<=0){const i=soon.indexOf(k);if(i>=0){soon.splice(i,1);k.fn()}}};
function take(it){if(it.type==='fuse'&&st.fuses){sfx.full();say('You can only carry one fuse. Fit it in the generator, then come back.',3);if(!st.guide){st.guide='gen';routeKey=''}updHud();return}
 if(it.type==='key')setTimeout(()=>talk('key',true),600);it.taken=true;{const m=it.mesh;hands.act.take(it.type==='key'?'card':it.type,m.getWorldPosition(new T.Vector3()).add(new T.Vector3(0,.04,0)),()=>{m.visible=false})}it.halo.visible=false;it.nudge.visible=false;st.taken.push(items.indexOf(it));it.type==='fuse'?sfx.fuseTake():sfx.card();noise(it.x,it.z,4);
 if(it.type==='fuse'){st.fuses++;const n=items.filter(i=>i.type==='fuse'&&i.taken).length;toast('Fuse '+n+' of 3','Take it to the generator. You can only carry one.');taskDone('fuse'+items.filter(i=>i.type==='fuse').indexOf(it))}
 if(it.type==='key'){st.key=true;st.phase=4;toast('Keycard','Now get to the ambulance bay.','Taken');taskDone('key')}
 updHud()}
function search(i){if(st.searched.includes(i)){sfx.deny();return}const d=drawers[i];if(d.want)return;st.searched.push(i);herQuiet(5);sfx.rummage(d);d.want=1;d.left=2.4;fillDrawer(d,st.stash.includes(i)?(st.salts>=3?'keep':'salt'):'junk');noise(d.x,d.z,5);
 if(st.stash.includes(i)){if(st.salts>=3){st.searched.pop();say('There is an ampoule here, but your pockets are full.',2.5);return}st.salts++;st.found=(st.found||0)+1;
  setTimeout(()=>{sfx.found();toast('Smelling salts',st.found===1?(coarse?'When she is a few steps away, tap Salts to throw it in her face.':'When she is a few steps away, press F to throw it in her face.'):`${st.salts} carried`)},800)}
 else setTimeout(()=>{sfx.empty();say(pick(['Empty. Old gauze and a rusted spoon.','Nothing. Just yellowed forms.','Empty, apart from a dead moth.','Only a broken thermometer.']),2.4)},750);
 if(st.searched.length>=drawers.length)taskDone('salts');setTimeout(updHud,460)}
/* what lies in the drawer: a brown bottle of smelling salts you see, then take; or rubbish */
let dSalt=null,dJunk=null;
function saltModel(){const g=new T.Group(),b=new T.Group();g.add(b);const lab=canvasTex(256,128,(x,w,h)=>{x.fillStyle='#a89e82';x.fillRect(0,0,w,h);x.fillStyle='#8a1c16';x.fillRect(0,0,w,20);x.fillRect(0,h-14,w,14);x.fillStyle='#1d1a16';x.textAlign='center';x.font='bold 31px Georgia,serif';for(const c of[w*.25,w*.75]){x.font='bold 23px Georgia,serif';x.fillText('SMELLING',c,54);x.fillText('SALTS',c,80);x.font='12px Georgia,serif';x.fillText('AMMONIA',c,102)}});
 const gl=lit({color:0x6b3410,roughness:.3,emissive:0x1c0a02}),cap=lit({color:0x8f897a,roughness:.6}),lb=lit({map:lab,roughness:.8});
 const m=(q,a,y)=>{const o=new T.Mesh(q,a);o.position.y=y;b.add(o)};m(new T.CylinderGeometry(.028,.028,.082,20),gl,0);m(new T.CylinderGeometry(.0287,.0287,.052,20,1,true),lb,-.004);m(new T.CylinderGeometry(.014,.027,.014,20),gl,.048);m(new T.CylinderGeometry(.017,.017,.026,18),cap,.067);b.rotation.set(0,0,1.45);b.rotation.order='ZYX';return g}
function junkModel(){const g=new T.Group(),pap=lit({color:0xb9ae8e,roughness:1,side:T.DoubleSide}),rust=lit({color:0x5a3520,roughness:.75,metalness:.3}),ga=lit({color:0xc9c2ae,roughness:1});const p=new T.Mesh(new T.PlaneGeometry(.15,.10),pap);p.rotation.set(-1.57,0,.5);p.position.set(-.05,.004,-.01);g.add(p);const p2=p.clone();p2.rotation.z=-.3;p2.position.set(.03,.007,.02);g.add(p2);
 const r=new T.Mesh(new T.CylinderGeometry(.021,.021,.045,16),ga);r.rotation.z=1.57;r.position.set(.075,.026,-.01);g.add(r);const s=new T.Mesh(new T.CylinderGeometry(.003,.003,.10,8),rust);s.rotation.set(0,.5,1.57);s.position.set(-.03,.013,.035);g.add(s);const bo=new T.Mesh(new T.SphereGeometry(.014,12,8),rust);bo.scale.set(1.4,.35,1);bo.rotation.y=.5;bo.position.set(-.078,.014,.061);g.add(bo);return g}
function fillDrawer(d,what){if(!d.node)return;dSalt||=saltModel();dJunk||=junkModel();const big=d.reach>2,o=what==='junk'?dJunk:dSalt;(what==='junk'?dSalt:dJunk).removeFromParent();
 if(!d.fl)d.fl=big?{y:-.085,z:.135}:{y:-.030,z:-.055};o.position.set(0,d.fl.y+(what==='junk'?0:.030),d.fl.z-(big?.11:.055));o.rotation.set(0,what==='junk'?rnd(-.12,.12):rnd(-.2,.2),0);o.scale.setScalar(big?1.45:1.15);o.visible=true;d.node.add(o);dLook={o,d,t:0};
 if(what==='salt')hands.act.pocket(()=>(o.parent===d.node?o:d.node).getWorldPosition(new T.Vector3()),()=>{dSalt.visible=false;if(dLook&&dLook.o===dSalt)dLook=null})}
let dLook=null;function drawerTick(dt){
 // the view stays yours: only a small light shows what is inside. Walk or turn away whenever you like
 if(dLook){const k=dLook;k.t+=dt;if(k.t>2.2||Math.hypot(P.x-k.d.x,P.z-k.d.z)>3.2)dLook=null;else k.o.getWorldPosition(leanP)}}
/* the thrown bottle, and the cloud of salts it bursts into: ninety soft specks in one draw, a few of them glass */
let fly=null;
function makePuff(){const n=90,a=new Float32Array(n*3),b=new Float32Array(n*2);for(let i=0;i<n;i++){const u=rnd(-1,1),f=rnd(0,6.283),r=Math.sqrt(1-u*u);a.set([Math.cos(f)*r,u,Math.sin(f)*r],i*3);b.set([Math.random(),i<14?1:0],i*2)}
 const g=new T.BufferGeometry();g.setAttribute('position',new T.BufferAttribute(a,3));g.setAttribute('k',new T.BufferAttribute(b,2));
 const m=new T.ShaderMaterial({transparent:true,depthWrite:false,uniforms:{t:{value:0},o:{value:new T.Vector3()},d:{value:new T.Vector3()},h:{value:700},li:{value:1}},
  vertexShader:'attribute vec2 k;uniform float t,h;uniform vec3 o,d;varying float a,g,q;void main(){g=k.y;q=k.x*40.;float e=1.-exp(-t*(3.+5.*k.x));vec3 p=o+(position*(.05+.55*k.x*k.x+.12*fract(k.x*7.))*vec3(1.2,.8,1.2)+d*.45*k.x)*e*(g>.5?1.5:1.);p.y-=g>.5?t*t*3.6:t*t*.16;vec4 v=viewMatrix*vec4(p,1.);gl_Position=projectionMatrix*v;gl_PointSize=(g>.5?.010:.10+.36*e*(.3+k.x))*h/max(.25,-v.z);a=g>.5?1.-smoothstep(.5,.7,t):(1.-smoothstep(.05,1.0+.6*k.x,t))*.13*smoothstep(0.,.03,t);}',
  fragmentShader:'uniform float li;varying float a,g,q;void main(){vec2 c=gl_PointCoord-.5;float r=length(c);vec2 w=c*9.+q;float n=.5+.5*sin(w.x+1.7*sin(w.y*.8+q))*sin(w.y*1.2+1.3*sin(w.x*.7));float s=g>.5?step(r,.4):smoothstep(.5,.05,r)*n*n;gl_FragColor=vec4((g>.5?vec3(.42,.22,.09):vec3(.40,.39,.35))*li,a*s);}'});
 const p=new T.Points(g,m);p.frustumCulled=false;return p}
function flyTick(dt){if(fly){fly.t+=dt;const e=Math.min(1,fly.t/fly.d);tSalt.position.set(fly.a.x+(M.x-fly.a.x)*e,fly.a.y+(1.52-fly.a.y)*e+Math.sin(e*3.14)*fly.h,fly.a.z+(M.z-fly.a.z)*e);tSalt.rotation.set(fly.t*19,1,fly.t*7);if(e>=1){tSalt.visible=false;fly=null}}
 if(puff.visible){const u=puff.material.uniforms;u.t.value+=dt;if(u.t.value>1.8)puff.visible=false}}
function fitFuses(){if(st.power||soon.fit){return}if(!st.fuses){sfx.deny();say(st.fitted?`${st.fitted} of 3 fitted. Find the next one.`:'Three empty fuse sockets. Bring the fuses here one at a time.',2.6);return}
 const slot=meshes.genFuses[st.fitted];soon.fit=1;hands.act.fit(slot?slot.userData.home.clone():new T.Vector3(GEN.x,1.1,GEN.z));later(.40,()=>{soon.fit=0;fuseIn(slot)})}
function fuseIn(slot){st.fitted++;st.fuses=0;if(slot){slot.visible=true;slot.userData.in=.55}sfx.fuseFit(st.fitted);shake=Math.max(shake,.18);
 if(st.fitted<3){toast('Fuse fitted',`${st.fitted} of 3. Go back for the next one.`,'Generator');if(st.guide==='gen'){st.guide=null;routeKey=''}}
 if(st.fitted>=3){st.power=true;st.phase=3;G.power=true;applyPower(true);sfx.power();shake=0.6;toast('Power restored',"Push the green button beside the matron's gate.",'Generator');taskDone('gen');
  setTimeout(()=>talk('power',true),1400);M.state='investigate';goTo(W(28),W(13));}
 updHud()}
/* the gate: only the button opens it, and the button is dead until the generator runs */
function pushGate(){if(st.gate||soon.gate)return;soon.gate=1;hands.act.press(new T.Vector3(PANEL.x,PANEL.y,PANEL.z+.05));
 later(.30,()=>{soon.gate=0;meshes.push.position.z=.026;later(.16,()=>{meshes.push.position.z=.036});if(!G.power){sfx.deny();say('Dead. Fit all three fuses in the generator first.');return}
  sfx.beep(true);st.gate=true;gateLight();routeKey='';toast('Gate open','The keycard is on a desk inside.',"Matron's office");taskDone('gate')})}
function exitTry(){if(!st.key){sfx.beep(false);say('The card reader blinks red. You need the matron\'s keycard.');return}if(st.open||soon.card)return;st.guide=null;
 soon.card=1;hands.act.swipe(meshes.reader.getWorldPosition(new T.Vector3()));later(.5,()=>{soon.card=0;openExit()})}
function openExit(){
 meshes.reader.material.color.set(0x30ff60);sfx.beep(true);st.open=0.001;sfx.grind({x:EXIT.x,z:EXIT.z});shake=0.35;toast('Shutter','It is grinding open. Hold out a few seconds.','Ambulance bay');
 if(M.state!=='stun'&&M.state!=='caught'){M.state='investigate';M.grace=0;goTo(EXIT.x-3,EXIT.z);M.t=0}setTimeout(()=>{if(mode==='play')talk('chase',true)},900);updHud()}
function setShutter(f){const sh=meshes.shutter;if(!sh)return;const k=Math.max(0.06,1-f);sh.scale.y=k;sh.position.y=2.59*(1-k);V.dawn.intensity=f*9;G.open=f>=1}
function hide(h){if(M.state==='chase'){const seen=Math.hypot(M.x-P.x,M.z-P.z)<16&&los(M.x,M.z,P.x,P.z);if(seen)M.saw=h}
 h.uses++;P.hidden=h;P.prevYaw=P.yaw;P.yaw=h.yaw;P.pitch=h.kind==='bed'?0.05:0;P.torch=false;sfx.hide(h.kind);$('slats').className=h.kind;if(h.mark)h.mark.visible=false;if(h.kind==='locker'&&lockIn){lockIn.position.set(h.hx,0,h.hz);lockIn.rotation.y=h.yaw+Math.PI;lockIn.visible=true;h.door.visible=false}if(coarse)$('hideHint').textContent='Hidden · tap Use to leave';$('hideHint').style.opacity=1;updHud()}
function unhide(){const h=P.hidden;if(!h)return;P.hidden=null;if(h.kind==='locker')hands.act.push();if(h.mark)h.mark.visible=true;if(lockIn)lockIn.visible=false;if(h.door)h.door.visible=true;P.x=h.px;P.z=h.pz;/* a door next to a wall would leave you inside it: step towards the middle of the cell */{const cx=W(cellOf(h.px)),cz=W(cellOf(h.pz));for(let i=0;i<20&&collide(P.x,P.z,.33,false);i++){P.x+=(cx-P.x)*.15;P.z+=(cz-P.z)*.15}}$('slats').className='';sfx.unhide(h.kind);$('hideHint').style.opacity=0;noise(P.x,P.z,3)}
/* smelling salts: a bottle of ammonia, thrown in her face. Only works from a step or two away. She jolts awake, staggers and is lost for a few seconds. */
const SALT_REACH=7;
function saltReady(){if(!st||!st.salts||P.hidden||M.hit||M.state==='caught'||M.state==='stun')return false;const dx=M.x-P.x,dz=M.z-P.z,d=Math.hypot(dx,dz);/* further than a few steps you have to be facing her */return d<SALT_REACH&&(d<2.5||(-Math.sin(P.yaw)*dx-Math.cos(P.yaw)*dz)/d>.6)&&los(P.x,P.z,M.x,M.z)}
function useSalts(){if(mode!=='play')return;if(!st.salts){sfx.deny();say('No smelling salts. Search the drawers for ammonia ampoules.',2.6);return}
 if(P.hidden||M.hit){M.hit||sfx.deny();return}
 if(!saltReady()){sfx.deny();say(Math.hypot(M.x-P.x,M.z-P.z)<SALT_REACH&&los(P.x,P.z,M.x,M.z)?'Face her, then throw.':'Too far. Let her come a little closer.',2);return}
 // from the moment you throw, she can't catch you: the bottle is on its way
 st.salts--;M.hit=1;updHud();const air=Math.max(.12,Math.hypot(M.x-P.x,M.z-P.z)/20),t=hands.act.toss(a=>{fly={a,t:0,d:air,h:.03+air*.7};tSalt.visible=true;tSalt.position.copy(a)});later(t+air,saltHit)}
function saltHit(){const u=puff.material.uniforms,dx=M.x-P.x,dz=M.z-P.z,d=Math.hypot(dx,dz)||1;u.t.value=0;u.o.value.set(M.x-dx/d*.16,1.52,M.z-dz/d*.16);u.d.value.set(dx/d,.1,dz/d);u.h.value=V.ren.domElement.height*.7;u.li.value=P.torch?1:.3;puff.visible=true;
 sfx.snap();fxA=Math.max(fxA,0.18);M.hit=0;M.state='stun';M.stun=5;M.sus=0;M.path=[];M.saw=null;updHud();setTimeout(()=>talk('stun',true),250)}

/* ---------- matron AI ---------- */
/* ---- how she walks. The route is a list of floor squares; she looks along it for the furthest one she can reach in a straight line, and walks a curve
   towards it: her heading turns at a limited rate, she slows into a turn, and gathers speed out of it */
const turn=a=>Math.atan2(Math.sin(a),Math.cos(a));
function roomFor(x,z,r){if(collide(x,z,r,false))return false;for(const d of deco){if(!d.r)continue;const b=decoBox(d);if(b){if(hitBox(x,z,.3,b))return false}else if((d.x-x)**2+(d.z-z)**2<(d.r+.25)**2)return false}return true}
function clearWalk(ax,az,bx,bz,r=.45){const n=Math.ceil(Math.hypot(bx-ax,bz-az)/.22);if(n>50)return false;for(let i=1;i<=n;i++)if(!roomFor(ax+(bx-ax)*i/n,az+(bz-az)*i/n,r))return false;return true}
function walkOn(dt,spd){const ch_=M.state==='chase',pa=M.path;
 // cut the corners the room allows (a few looks a frame are plenty)
 for(let i=0;i<3&&pa.length>1&&clearWalk(M.x,M.z,pa[1][0],pa[1][1]);i++)pa.shift();
 const[tx,tz]=pa[0],vx=tx-M.x,vz=tz-M.z,vd=Math.hypot(vx,vz),last=pa.length===1;
 if(vd<(last?.25:.4)){pa.shift();M.near=1e9;return M.v>.1}
 // not getting closer for a while (a tight spot): walk straight at it for a moment
 if(M.wp!==pa[0]){if(!M.wp||Math.hypot(M.wp[0]-tx,M.wp[1]-tz)>.8){M.near=1e9;M.slow=0}M.wp=pa[0]}if(vd<M.near-.05){M.near=vd;M.slow=0}else if(Math.abs(turn(Math.atan2(vx,vz)-(M.dir??M.face)))<.8||M.slow>0&&M.v>1)M.slow=(M.slow||0)+dt;else M.slow=(M.slow||0)+dt*.3;const plain=M.slow>1.1;if(M.slow>2.4){M.slow=0;M.near=vd}
 // left alone on her rounds she drifts a little from side to side, and her pace is never quite even
 let want=Math.atan2(vx,vz);const calm=M.state==='patrol'||M.state==='investigate';M.ph=(M.ph||0)+dt;
 if(calm&&!plain&&vd>2.2){const k=Math.sin(M.ph*.83)*.6+Math.sin(M.ph*.37+2)*.4,o=k*.17;if(roomFor(M.x+Math.sin(want+o)*.9,M.z+Math.cos(want+o)*.9,.45))want+=o}
 if(M.dir===undefined)M.dir=M.face;const e=turn(want-M.dir),A=Math.abs(e),mw=ch_?5.2:calm?2.3:3;
 M.w=(M.w||0)+(Math.max(-mw,Math.min(mw,e*(ch_?7:3.6)))-(M.w||0))*Math.min(1,dt*(ch_?14:7));M.dir=plain?turn(M.dir+Math.max(-6*dt,Math.min(6*dt,e))):turn(M.dir+M.w*dt);
 let v=spd*(calm?1+.07*Math.sin(M.ph*.61)+.05*Math.sin(M.ph*1.7):1)*Math.max(.12,A<.35?1:Math.cos(Math.min(1.5,(A-.35)*(ch_?.85:1.05))));
 if(A>.3)v=Math.min(v,Math.max(.35,vd*mw*.8));// tight circle rather than orbiting the spot
 if(last&&!ch_)v=Math.min(v,.55+vd*1.7);
 M.v=(M.v||0)+(v-(M.v||0))*Math.min(1,dt*(v<(M.v||0)?6:3.2));
 const s=Math.min(vd,Math.max(.25,M.v)*dt),nx=M.x+Math.sin(M.dir)*s,nz=M.z+Math.cos(M.dir)*s;if(!collide(nx,M.z,.25,false))M.x=nx;if(!collide(M.x,nz,.25,false))M.z=nz;
 M.face=turn(M.face+turn(M.dir-M.face)*Math.min(1,dt*9));return true}
function updateMatron(dt){
 const dx=P.x-M.x,dz=P.z-M.z,d=Math.hypot(dx,dz);
 if(M.state==='caught')return;
 if(M.grace>0)M.grace-=dt;
 if(M.state==='stun'){M.stun-=dt;// she reels back, swaying, then stands lost for a moment
  const k=Math.min(1,M.stun/5),bx=-Math.sin(M.face)*dt*0.55*k,bz=-Math.cos(M.face)*dt*0.55*k;if(!collide(M.x+bx,M.z,0.25,false))M.x+=bx;if(!collide(M.x,M.z+bz,0.25,false))M.z+=bz;M.face+=Math.sin(performance.now()/420)*dt*0.9;
  if(M.stun<=0){M.state='search';M.t=0;M.blind=2.5;M.sus=0;M.path=[]}animMatron(dt,0.25*k);return}
 if(M.blind>0)M.blind-=dt;
 // perception
 let see=false;
 if(!P.hidden&&!(M.grace>14)&&!(M.blind>0)){
  const fx=Math.sin(M.face),fz=Math.cos(M.face),dot=(dx*fx+dz*fz)/(d||1);
  const lit=G.power&&cellOf(P.z)>=7&&cellOf(P.z)<=9;
  const range=P.torch?24:lit?16:11;
  const clear=los(M.x,M.z,P.x,P.z)||los(M.x+Math.sin(M.face)*0.3,M.z+Math.cos(M.face)*0.3,P.x,P.z);if(d<3.5&&clear)see=true;else if(d<range&&(dot>0.2||M.sus>0.15)&&clear)see=true;
 }
 M.see=see;if(see)M.sus=Math.min(1.2,M.sus+dt*(d<8?6:3.5)*(M.state==='chase'?3:1));else M.sus=Math.max(0,M.sus-dt*(M.state==='chase'?0.15:0.4));
 if(see&&M.sus>=1&&M.state!=='chase'){M.state='chase';M.lost=0;M.repath=0;sfx.sting();talk('spot',true);lt=rnd(2.5,4);lastChase=performance.now()}
 // the moment she glimpses you she turns and heads your way
 else if(see&&M.state!=='chase'&&M.state!=='check'&&M.sus>0.25){M.face+=Math.atan2(Math.sin(Math.atan2(dx,dz)-M.face),Math.cos(Math.atan2(dx,dz)-M.face))*Math.min(1,dt*6);if(M.repath<=0){M.state='investigate';goTo(P.x,P.z);M.repath=0.4}}
 const spd={patrol:2.05,investigate:2.9,search:0,check:2.4,chase:G.power?4.4:4.1}[M.state]||1.9;
 M.repath-=dt;
 if(M.state==='chase'){
  lastChase=performance.now();if(Math.random()<dt*0.18)talk('chase');
  if(M.saw&&M.saw.bank){// she saw you get into a locker: open the bank door by door
   const list=M.saw.bank.slice().sort(()=>Math.random()-0.5);M.saw=null;M.state='check';M.check=null;M.checkList=list;M.t=0;talk('lockers')}
  else if(M.saw){if(M.repath<=0){goTo(M.saw.px,M.saw.pz);M.repath=0.5}
   if(Math.hypot(M.x-M.saw.px,M.z-M.saw.pz)<0.6){if(P.hidden===M.saw)return caught(true);M.saw=null}}
  else if(see){M.lost=0;M.last=[P.x,P.z];if(M.repath<=0){goTo(P.x,P.z);M.repath=0.35}}
  // out of sight but not hidden: close by she hears you, and for a moment she keeps your scent around corners and furniture
  else if(!P.hidden&&(d<7||M.lost<1.6)){M.lost+=dt*(d<7?0.15:1);M.last=[P.x,P.z];if(M.repath<=0){goTo(P.x,P.z);M.repath=0.35}}
  else{M.lost+=dt;if(M.repath<=0&&M.last){goTo(M.last[0],M.last[1]);M.repath=0.5}if(M.lost>3||(!M.path.length&&M.lost>0.5)){M.state='investigate';talk('lost',true);M.t=0;M.path.length||goTo(M.last?.[0]??P.x,M.last?.[1]??P.z)}}
 }
 if(M.state==='patrol'&&Math.random()<dt*0.05)talk('patrol');
 if(M.state==='patrol'&&!M.path.length){M.t+=dt;if(M.t>1.6){M.t=0;let c;
   if(!(M.grace>0)&&performance.now()-lastChase>30000&&Math.random()<0.6){const near=floorCells.filter(([c,r])=>Math.hypot(W(c)-P.x,W(r)-P.z)<12);c=pick(near.length?near:floorCells)}else{const far=floorCells.filter(([c,r])=>Math.hypot(W(c)-P.x,W(r)-P.z)>(M.grace>0?18:0));c=pick(far.length?far:floorCells)}
   goTo(W(c[0]),W(c[1]))}}
 if(M.state==='investigate'&&!M.path.length){M.state='search';M.t=0}
 if(M.state==='search'){M.t+=dt;if(Math.random()<dt*0.12)talk('search');M.face+=dt*1.6*Math.sin(M.t*1.3);
  if(M.t>3){M.t=0;const h=P.hidden;
   if(h&&Math.hypot(W(h.c)-M.x,W(h.r)-M.z)<9&&Math.random()<0.2+0.3*(h.uses-1)){M.state='check';M.check=null;M.checkList=h.bank?h.bank.slice().sort(()=>Math.random()-0.5).slice(0,2):[h];M.t=0;talk('check')}
   else{M.state='patrol'}}}
 if(M.state==='check'){const h=M.check;
  if(!h){const n=M.checkList&&M.checkList.shift();if(!n){M.state='search';M.t=0;talk('lost')}else{M.check=n;M.t=0;goTo(n.px,n.pz)}}
  else if(!M.path.length){M.t+=dt;const want=Math.atan2(h.fx-M.x,h.fz-M.z);let df=want-M.face;df=Math.atan2(Math.sin(df),Math.cos(df));M.face+=df*Math.min(1,dt*8);
   if(h.door){if(M.t>0.4&&!h.want){h.want=1;sfx.creak({x:h.fx,z:h.fz})}if(M.t>0.85&&P.hidden===h)return caught(true);if(M.t>1.5){h.want=0;M.check=null;sfx.slam({x:h.fx,z:h.fz});if(M.checkList.length&&Math.random()<0.5)talk('empty')}}
   else if(M.t>1.2){if(P.hidden===h)return caught(true);M.check=null}}}
 // move along path
 let moving=false;if(M.path.length&&spd>0)moving=walkOn(dt,M.hit?Math.min(spd,1.2):spd);
 // at the end of her route but you are still out of reach, pressed in among the furniture: she comes the last step
 if(!moving&&!M.hit&&M.state==='chase'&&see&&!M.saw&&d>1){const s=1.7*dt,nx=M.x+dx/d*s,nz=M.z+dz/d*s;if(!collide(nx,M.z,.25,false)){M.x=nx;moving=true}if(!collide(M.x,nz,.25,false)){M.z=nz;moving=true}if(moving){M.v=1.7;M.w=0;M.dir=M.face}}
 if(!moving){M.v=Math.max(0,(M.v||0)-dt*4);M.w=0;M.dir=M.face}
 if(M.state==='chase'&&see&&d<4){const want=Math.atan2(dx,dz);let df=want-M.face;df=Math.atan2(Math.sin(df),Math.cos(df));M.face+=df*Math.min(1,dt*8)}
 if(!M.hit&&!P.hidden&&d<(solid(cellOf(P.x),cellOf(P.z))?2.15:1.05)&&los(M.x,M.z,P.x,P.z))return caught(false);
 animMatron(dt,moving?M.v:0);
}
const pose={};
function animMatron(dt,spd){const t=performance.now()/1000;Object.assign(pose,{x:M.x,z:M.z,face:M.face,state:M.state,spd,mode,dist:Math.hypot(M.x-P.x,M.z-P.z),px:P.x,pz:P.z,hidden:!!P.hidden,t,scareT});
 if(agnes.update(dt,pose)&&mode==='play')sfx.mstep(M.state==='chase');
 const l=V.red,ch=M.state==='chase',f=.62,sx=mode==='scare';l.position.set(M.x+Math.sin(M.face)*f-Math.cos(M.face)*.28,sx?1.75:1.78,M.z+Math.cos(M.face)*f+Math.sin(M.face)*.28);l.color.set(0xe6ecea);l.intensity+=((mode==='menu'?0:sx?1.1:ch?.8:.55)-l.intensity)*Math.min(1,dt*(sx?20:3))}

/* ---------- end states ---------- */
let caughtBy='';
function caught(dragged){if(mode!=='play')return;talk('caught',true);setTimeout(()=>{if(!muted)cackle(1.6)},1300);mode='scare';dLook=null;soon.length=soon.fit=soon.card=soon.gate=0;M.hit=0;fly=null;tSalt.visible=false;dSalt?.removeFromParent();M.state='caught';P.hidden=null;if(lockIn)lockIn.visible=false;hides.forEach(h=>{if(h.mark)h.mark.visible=true;if(h.door)h.door.visible=true});$('hud').hidden=true;$('slats').className='';$('hideHint').style.opacity=0;scareT=0;sfx.scare();shake=1.2;caughtBy=dragged?'dragged':'';
 const fx=-Math.sin(P.yaw),fz=-Math.cos(P.yaw);if(dragged){camera.position.y=1.6}
 M.x=P.x+fx*0.62;M.z=P.z+fz*0.62;M.face=Math.atan2(-fx,-fz);P.pitch=0.12;P.torch=true;
 st.deaths=(st.deaths||0)+1;st.over=true;
 setTimeout(()=>{endPanel('lose',dragged)},1800)}
function win(){mode='won';st.over=true;sfx.win();const t=st.t;let best=null;try{best=+localStorage.getItem('nr-best')||null;if(!best||t<best){localStorage.setItem('nr-best',t);best=t}}catch(e){}
 st.phase=5;endPanel('win',best)}
const fmt=s=>`${Math.floor(s/60)}:${String(Math.floor(s%60)).padStart(2,'0')}`;
function endPanel(kind,extra){mode='over';unlock();$('hud').hidden=true;$('scare').style.opacity=0;
 if(kind==='lose')openOverlay({eye:'Shift ended · '+fmtLong(st.t),title:extra?'She pulled you out':'Lights out',where:`${progress()} of ${TASKS} tasks done`,body:`<p>${extra?'She watched where you went, or she had checked that hiding spot one time too many.':'Sister Agnes tucks you in for good.'} Break her line of sight before you hide, and keep your smelling salts ready.</p>`,go:'Try again',onGo:()=>startGame(null)});
 else openOverlay({eye:'Ambulance bay · 05:58',title:'You made it out',where:`All ${TASKS} tasks done`,body:`<p>The shutter rattles up into grey dawn. Behind you, somewhere in Ward 13, the cackling stops.</p><div class="stat">${fmt(st.t)}</div><p>${extra?'Best escape: '+fmt(extra):''}</p>`,go:'Play again',onGo:()=>startGame(null)})}

/* ---------- overlay ---------- */
let ovGo=null,ovX=null;
const KEYS_PLAY=()=>[['T','Torch'],['WASD','Move'],['Mouse','Look'],['Shift','Sprint'],['E','Use, hide or leave'],['F','Salts ×'+(st?st.salts:0)],['Tab','Task list'],['Esc','Pause & map'],['M','Mute']];
const KEYS_TOUCH=()=>[['Stick','Move, edge to sprint'],['Drag','Look around'],['Use','Use, hide or leave'],['Torch','Torch on or off'],['Salts','Salts ×'+(st?st.salts:0)],['☰','Task list']];
const KEYS_ALL=[['WASD','Move'],['Mouse','Look'],['Shift','Sprint'],['E','Use / hide'],['T','Torch'],['F','Salts'],['Tab','Tasks'],['M','Mute'],['Esc','Map']];
const kgrid=(list,cls='')=>`<div class="kgrid ${cls}">${list.map(([k,t])=>`<div><kbd>${k}</kbd>${t}</div>`).join('')}</div>`;
function openOverlay({eye,title,where,body,go,onGo,map,bright,close,menu=true}){
 $('ovEye').textContent=eye||'';$('ovTitle').textContent=title;$('ovWhere').textContent=where||'';$('ovWhere').hidden=!where;
 $('ovBody').innerHTML=body||'';$('ovBody').querySelectorAll('[data-keys]').forEach(el=>{el.outerHTML=coarse?'':kgrid(KEYS_ALL,'compact')});
 $('ovGo').innerHTML='<span>'+go+'</span>';ovGo=onGo;ovX=close||null;$('ovClose').hidden=!close;$('ovMenu').hidden=!menu;
 $('ovSide').hidden=!map;$('ovSide').closest('.sheet').classList.toggle('split',!!map);$('brWrap').hidden=!bright;
 if(map)drawMap();$('overlay').hidden=false;const sh=$('ovSide').closest('.sheet');sh.dataset.w=map?'split':/class="hb"/.test(body||'')?'wide':/class="tasks"/.test(body||'')?'mid':'narrow';sh.scrollTop=0;$('ovGo').focus({preventScroll:true})}
function goLandscape(){if(window.NR_INNER){try{const d=parent.document,el=d.documentElement;if(d.fullscreenEnabled&&!d.fullscreenElement)el.requestFullscreen().catch(()=>{})}catch(_){}return}try{const el=document.documentElement,o=screen.orientation;const lockIt=()=>o&&o.lock&&o.lock('landscape').catch(()=>{});
 if(!(document.fullscreenElement||document.webkitFullscreenElement)&&(el.requestFullscreen||el.webkitRequestFullscreen)){const r=(el.requestFullscreen||el.webkitRequestFullscreen).call(el,{navigationUI:'hide'});r&&r.then?r.then(lockIt,()=>{}):lockIt()}else lockIt()}catch(e){}}
const PORTRAIT=matchMedia('(orientation:portrait)');
const portraitCheck=()=>{if(coarse&&PORTRAIT.matches&&mode==='play')pause()};PORTRAIT.addEventListener?PORTRAIT.addEventListener('change',portraitCheck):PORTRAIT.addListener(portraitCheck);
const fmtLong=t=>[t/3600,t/60%60,t%60].map(v=>String(Math.floor(v)).padStart(2,'0')).join(':');
$('ovGo').onclick=()=>{$('overlay').hidden=true;ovGo&&ovGo()};
$('ovClose').onclick=()=>{$('overlay').hidden=true;ovX&&ovX()};
$('ovMenu').onclick=()=>{$('overlay').hidden=true;toMenu()};
function drawMap(){const c=$('mapCv'),x=c.getContext('2d'),s=20;x.clearRect(0,0,c.width,c.height);
 const here=roomName(cellOf(P.x),cellOf(P.z));
 grid.forEach((row,r)=>row.forEach((k,cc)=>{if(k==='#')return;x.fillStyle=k==='O'?(st?.gate?'#2b5a3d':'#5a2b2b'):k==='X'?'#1f9a55':roomName(cc,r)===here?'#2c5446':'#22332c';x.fillRect(cc*s,r*s,s,s);if(k==='L'||k==='B'){x.fillStyle='#3d9cff';x.fillRect(cc*s+6,r*s+6,s-12,s-12)}if(k==='G'){x.fillStyle=G.power?'#30ff60':'#ff3030';x.fillRect(cc*s+4,r*s+4,s-8,s-8)}}));
 x.font='600 12px Archivo,sans-serif';x.fillStyle='#b9c6bb';[['Ward A',1,1],['Linen',7,1],['Ward B',15,1],['Office',23,1],['Changing',1,11],['Ward C',9,11],['Pharmacy',17,11],['Generator',25,11],['Exit →',27,18]].forEach(([t,c2,r2])=>x.fillText(t,c2*s+3,r2*s+12));
 if(route.length>1){x.strokeStyle='rgba(232,226,160,.7)';x.lineWidth=3;x.setLineDash([6,5]);x.beginPath();route.forEach(([c2,r2],i)=>x[i?'lineTo':'moveTo'](c2*s+s/2,r2*s+s/2));x.stroke();x.setLineDash([])}
 drawers.forEach((d,i)=>{if(st.searched.includes(i))return;x.fillStyle='#c9a6ff';x.fillRect(d.x/S*s-3,d.z/S*s-3,6,6)});
 tasks().forEach(t=>{if(t.done||t.locked||t.optional||!t.tg)return;const on=st.guide===t.id,tx=t.tg.x/S*s,tz=t.tg.z/S*s;x.save();x.translate(tx,tz);x.rotate(Math.PI/4);x.fillStyle=on?'#ffd36a':'#b98323';x.shadowColor='#f0a63a';x.shadowBlur=on?14:0;const q=on?7:5;x.fillRect(-q,-q,q*2,q*2);x.restore()});
 const px=P.x/S*s,pz=P.z/S*s;x.save();x.translate(px,pz);x.rotate(-P.yaw);x.fillStyle='#fff';x.beginPath();x.moveTo(0,-9);x.lineTo(6,6);x.lineTo(-6,6);x.fill();x.restore()}
function pause(){if(mode!=='play')return;mode='paused';hush();unlock();const[o,sub]=objective(),n=progress();
 const here=roomName(cellOf(P.x),cellOf(P.z));const status=P.hidden?'Hidden':M.state==='chase'?'She is hunting you':Math.hypot(M.x-P.x,M.z-P.z)<14?'She is close':'Quiet';
 openOverlay({eye:'Night Rounds · St. Brigid\'s',title:'Game paused',where:here+' · '+status,
  body:`<p class="task">${n} of ${TASKS} tasks done${guided()?' <em>·</em> Guiding to the '+guided().lab.toLowerCase():''}</p><p>${guided()?o+'. '+sub:sub}</p>`+kgrid(coarse?KEYS_TOUCH():KEYS_PLAY()),
  go:'Resume',onGo:resume,map:true,bright:true,close:resume})}
function resume(){mode='play';$('hud').hidden=false;lock()}
$('bright').oninput=e=>{const v=+e.target.value;$('brOut').textContent=v+'%';$('bright').style.setProperty('--p',((v-60)/140*100)+'%');cv.style.filter=v===100?'':`brightness(${v/100})`;try{localStorage.setItem('nr-bright',v)}catch(_){}};
try{const v=+localStorage.getItem('nr-bright');if(v){$('bright').value=v;$('bright').oninput({target:$('bright')})}}catch(_){}

/* ---------- flow ---------- */
let built=false,saved=null;
function ensure(){return built}
function startGame(save){if(!ensure())return;startAudio();document.body.classList.add('ingame');if(coarse)goLandscape();resetWorld(save);$('menu').hidden=true;
 if(!save&&!sessionSeen){sessionSeen=true;openOverlay({eye:'03:12 · Ward 13 · Your first night',title:'How to survive the shift',body:document.getElementById('tplHelp').innerHTML,go:'Start the shift',onGo:begin});return}
 begin()}
let sessionSeen=false;
function begin(){mode='play';$('hud').hidden=false;lock();updHud();setTimeout(()=>say('Somewhere down the corridor, someone is laughing.',3.5),800);portraitCheck()}
function canResume(){return st?!st.over&&st.phase<5:!!saved}
function menuButtons(){const can=canResume();$('cont').hidden=!can;const p=$('play');p.className=can?'link alt':'primary brush';p.innerHTML=!built?p.innerHTML:can?'New game':'<svg class="pi" viewBox="0 0 12 14" aria-hidden="true"><path d="M1 1l10 6-10 6z" fill="currentColor"/></svg><span>Begin shift</span>'}
function toMenu(){document.body.classList.remove('ingame');mode='menu';hush();unlock();$('hud').hidden=true;$('menu').hidden=false;menuButtons();showBest()}
function showBest(){try{const b=+localStorage.getItem('nr-best');if(b)$('best').textContent=`Best escape ${fmt(b)} · Sudden scares and flashing light`}catch(e){}}
$('play').onclick=()=>startGame(null);
$('cont').onclick=()=>{if(!ensure())return;startAudio();$('menu').hidden=true;if(st&&mode==='menu'&&canResume()){begin()}else{sessionSeen=true;startGame(saved)}};
const VERSIONS=[['v2.0','A new look for all of St. Brigid\'s: rebuilt rooms, furniture and Sister Agnes, real light and shadow, wet floors and moonlight. New sound throughout, with footsteps, doors, machinery and echo. Fuses are heavy now, so you carry one at a time and fit it before you fetch the next. A new loading screen, a landing page that hides something, and a voice that is not always hers. Her calmer face is new, and your footsteps no longer jingle.'],['v1.14','The drawer cabinets are now a painted cupboard: its drawer slides out and its door swings open together, so nothing looks stuck. Drawers also close properly when you start a new game.'],['v1.13','Drawers really open now: cabinets are a vintage chest of drawers and bedside tables have a working drawer, each sliding out when you search and shutting again.'],['v1.12','Drawers now use real recorded sounds: a wooden drawer sliding open, then pushed shut.'],['v1.11','Phones held upright are asked about Play sideways as soon as the game opens, Android gets a fullscreen button in sideways mode, the credit no longer overlaps, and bed hiding spots are marked with clean floor tape.'],['v1.10','A Play sideways button turns the game for you, so phones with rotation lock still play in landscape. Your game carries over, and the phone icon on the main menu turns it back upright.'],['v1.9','Phones play in landscape with a turn-your-phone prompt, smaller text on small screens, and no Find button for the optional salts.'],
 ['v1.8','Cleaner corner buttons, version notes, a handwritten credit, clearer drawer sounds and a nurse who chases you round the desk.'],
 ['v1.7','An iron gate on the matron\'s office, a roller shutter that grinds open for the escape, and glowing fuses and keycard resting on real furniture.'],
 ['v1.6','A new ROUNDS logo, E to hide and leave, eleven different laughs and calmer pop-ups.'],
 ['v1.5','A simpler handbook, real-size furniture collision, E markers on drawers and solid lockers.'],
 ['v1.4','Smelling salts, a task list you can do in any order, 67 hospital props and a spoken voice for Sister Agnes.'],
 ['v1.3','Music, footsteps, spoken lines, the pause map and mobile controls.'],
 ['v1.0','The first night shift in Ward 13.']];
$('verBtn').onclick=()=>{openOverlay({eye:'Night Rounds · versions',title:"What's new",body:'<ul class="vers">'+VERSIONS.map(([v,t])=>`<li><b>${v}</b><span>${t}</span></li>`).join('')+'</ul>'+'<p style="font-size:12.5px;opacity:.75;margin:0 0 16px">Sister Agnes\'s hair is adapted from "50s updo" by Elvaerwyn, CC BY. <a href="https://github.com/sparshroywork/night-rounds#credits" target="_blank" rel="noopener" style="color:inherit">All credits</a></p>',go:'Back',onGo:()=>{$('menu').hidden=false},close:()=>{$('menu').hidden=false},menu:false});$('menu').hidden=true};
{const c=$('credit'),show=()=>c.classList.add('in');if(document.fonts&&document.fonts.load){Promise.race([document.fonts.load("700 25px Caveat"),new Promise(r=>setTimeout(r,2500))]).then(show,show)}else show()}
$('sideBtn').onclick=()=>{try{const sv=canResume()&&st?snap().save:null;if(sv)sessionStorage.setItem('nr-carry',JSON.stringify(sv));localStorage.setItem('nr-sideways','1')}catch(e){}location.reload()};
if(window.NR_INNER){document.body.classList.add('inner');const u=$('uprightBtn');u.hidden=false;u.onclick=()=>{try{localStorage.setItem('nr-sideways','0');const sv=canResume()&&st?snap().save:null;if(sv)sessionStorage.setItem('nr-carry',JSON.stringify(sv))}catch(e){}window.top.location.reload()}}
$('helpBtn').onclick=()=>{openOverlay({eye:'Night porter handbook',title:'How to survive the shift',body:document.getElementById('tplHelp').innerHTML,go:'Got it',onGo:()=>{$('menu').hidden=false},close:()=>{$('menu').hidden=false},menu:false});$('menu').hidden=true};
$('pauseBtn').onclick=pause;$('tasksBtn').onclick=e=>{e.stopPropagation();openTasks()};
let muted=false;try{muted=localStorage.getItem('nr-muted')==='1'}catch(_){}
function showMute(){const off=muted||!A.ctx||A.ctx.state!=='running';for(const b of[$('muteBtn'),$('menuMute'),$('ovMute')]){b.classList.toggle('muted',off);b.setAttribute('aria-label',off?'Unmute sound':'Mute sound');b.title=(off?'Unmute':'Mute')+' sound (M)'}}
function startAudio(){S_.init(muted);S_.setMuted(muted);if(A.ctx){const r=A.ctx.resume();r&&r.then&&r.then(showMute);if(!A.hooked){A.hooked=1;A.ctx.onstatechange=showMute}}showMute()}
function toggleMute(){if(!muted)hush();const live=A.ctx&&A.ctx.state==='running';muted=live?!muted:false;if(!muted)startAudio();try{localStorage.setItem('nr-muted',muted?'1':'0')}catch(_){}S_.setMuted(muted);showMute()}
document.addEventListener('click',e=>{if(e.target.closest?.('button')&&mode!=='play')sfx.ui()},true);
const FSD=window.NR_INNER?parent.document:document;const fsOK=!!(FSD.fullscreenEnabled||FSD.webkitFullscreenEnabled);if(!fsOK)document.body.classList.add('nofs');
function toggleFS(e){e?.stopPropagation?.();const el=FSD.documentElement;try{if(FSD.fullscreenElement||FSD.webkitFullscreenElement){(FSD.exitFullscreen||FSD.webkitExitFullscreen).call(FSD)}else{const r=(el.requestFullscreen||el.webkitRequestFullscreen).call(el);r?.catch?.(()=>{})}}catch(_){}}
for(const ev of['fullscreenchange','webkitfullscreenchange'])FSD.addEventListener(ev,()=>{const on=!!(FSD.fullscreenElement||FSD.webkitFullscreenElement);document.body.classList.toggle('fs',on);document.querySelectorAll('.fsBtn').forEach(b=>{b.setAttribute('aria-label',on?'Exit full screen':'Full screen');b.title=on?'Exit full screen':'Full screen'});setTimeout(resize,50)});
document.querySelectorAll('.fsBtn').forEach(b=>b.onclick=toggleFS);
// a browser keeps a page silent until it is clicked, so the landing page opens muted: the speaker button starts the music, or the shift starts the sound
addEventListener('pointerdown',e=>{if(!muted&&(A.ctx||mode!=='menu')&&!e.target.closest('#muteBtn,#menuMute,#ovMute'))startAudio()},{capture:true});
$('muteBtn').onclick=e=>{e.stopPropagation();toggleMute()};$('menuMute').onclick=toggleMute;$('ovMute').onclick=toggleMute;showMute();

/* ---------- input ---------- */
let locked=false;
function lock(){if(coarse)return;try{const p=cv.requestPointerLock?.();p?.catch?.(()=>{})}catch(e){}}
function unlock(){if(document.pointerLockElement)document.exitPointerLock()}
document.addEventListener('pointerlockchange',()=>{const was=locked;locked=document.pointerLockElement===cv;if(was&&!locked&&mode==='play')pause()});
cv.addEventListener('click',()=>{if(mode==='play'&&!locked)lock()});
let drag=null;
cv.addEventListener('mousedown',e=>{if(!locked&&!coarse)drag=[e.clientX,e.clientY]});
addEventListener('mouseup',()=>drag=null);
addEventListener('mousemove',e=>{if(mode!=='play')return;let mx=0,my=0;if(locked){mx=e.movementX;my=e.movementY}else if(drag){mx=e.clientX-drag[0];my=e.clientY-drag[1];drag=[e.clientX,e.clientY]}look(mx*0.0022,my*0.0022)});
function look(dx,dy){P.yaw-=dx;P.pitch=Math.max(-1.3,Math.min(1.3,P.pitch-dy));if(P.hidden){let d=P.yaw-P.hidden.yaw;d=Math.atan2(Math.sin(d),Math.cos(d));P.yaw=P.hidden.yaw+Math.max(-0.7,Math.min(0.7,d));P.pitch=Math.max(-0.3,Math.min(0.4,P.pitch))}}
addEventListener('keydown',e=>{const k=e.key.toLowerCase();keys[k]=true;if(e.code==='ShiftLeft'||e.code==='ShiftRight')keys.shift=true;
 if(mode==='play'){
  if(k==='e'){prompt?.act()}
  else if(k==='t'&&!P.hidden){P.torch=!P.torch;hands.act.click();sfx.torch(P.torch);updHud()}
  else if(k==='f')useSalts();
  else if(k==='tab'){e.preventDefault();openTasks()}
  else if(k==='p'||k==='escape')pause();
  else if(k==='m')toggleMute();
  if(['arrowup','arrowdown','arrowleft','arrowright',' '].includes(k))e.preventDefault();
 }else if(mode==='paused'&&(k==='p'||k==='tab')){e.preventDefault();$('ovGo').click()}else if(k==='m'&&mode!=='play')toggleMute()});
addEventListener('keyup',e=>{keys[e.key.toLowerCase()]=false;if(e.key==='Shift')keys.shift=false});
addEventListener('blur',()=>{keys={};if(mode==='play'&&coarse)pause()});

// touch
const stick={id:null,x:0,y:0,cx:0,cy:0};let lookT=null;
$('stick').addEventListener('touchstart',e=>{const t=e.changedTouches[0],r=$('stick').getBoundingClientRect();stick.id=t.identifier;stick.cx=r.left+r.width/2;stick.cy=r.top+r.height/2;moveStick(t);e.preventDefault()},{passive:false});
function moveStick(t){let x=(t.clientX-stick.cx)/55,y=(t.clientY-stick.cy)/55;const m=Math.hypot(x,y);if(m>1.25){x/=m/1.25;y/=m/1.25}stick.x=x;stick.y=y;$('stick').firstElementChild.style.transform=`translate(${x*40}px,${y*40}px)`}
addEventListener('touchmove',e=>{for(const t of e.changedTouches){if(t.identifier===stick.id)moveStick(t);else if(lookT&&t.identifier===lookT.id&&mode==='play'){look((t.clientX-lookT.x)*0.006,(t.clientY-lookT.y)*0.006);lookT.x=t.clientX;lookT.y=t.clientY}}},{passive:false});
addEventListener('touchend',e=>{for(const t of e.changedTouches){if(t.identifier===stick.id){stick.id=null;stick.x=stick.y=0;$('stick').firstElementChild.style.transform=''}if(lookT&&t.identifier===lookT.id)lookT=null}});
cv.addEventListener('touchstart',e=>{const t=e.changedTouches[0];if(t.clientX>innerWidth*0.35)lookT={id:t.identifier,x:t.clientX,y:t.clientY}},{passive:true});
$('tSalt').onclick=useSalts;$('tTorch').onclick=()=>{if(!P.hidden){P.torch=!P.torch;hands.act.click();sfx.torch(P.torch);updHud()}};
$('tUse').onclick=()=>prompt?.act();

/* ---------- loop ---------- */
function resize(){V&&V.resize()}
addEventListener('resize',resize);
// player collision uses each object's real footprint; the nurse keeps whole-cell blocking for pathfinding
const OBJ_CELLS='BDnGL';
const cellBoxes=(c,r)=>cellBox.get(c+','+r),decoBox=d=>d.box;
const hitBox=(x,z,r,b)=>{const qx=Math.max(b.x0,Math.min(x,b.x1)),qz=Math.max(b.z0,Math.min(z,b.z1));return (qx-x)**2+(qz-z)**2<r*r};
function collide(x,z,r=0.32,props=true){const c0=cellOf(x-r),c1=cellOf(x+r),r0=cellOf(z-r),r1=cellOf(z+r);const rp=0.26;
 for(let c=c0;c<=c1;c++)for(let rr=r0;rr<=r1;rr++){if(!solid(c,rr))continue;
  if(props&&OBJ_CELLS.includes(ch(c,rr))){const bs=cellBoxes(c,rr);if(bs&&bs.length){for(const b of bs)if(hitBox(x,z,rp,b)&&!hitBox(P.x,P.z,rp,b))return true;continue}}
  return true}
 if(props)for(const d of deco){if(!d.r)continue;const b=decoBox(d);if(b){if(hitBox(x,z,rp,b)&&!hitBox(P.x,P.z,rp,b))return true;continue}
  const rr=d.r+r;if((d.x-x)**2+(d.z-z)**2<rr*rr&&(d.x-P.x)**2+(d.z-P.z)**2>=rr*rr)return true}return false}
let last=0;const eye=new T.Vector3(),hv=new T.Vector3(),bobV=new T.Vector3();let runK=0,moving=false;
/* how much of the beam comes back at you: a lot from a wall in front of your nose, little from the far end of a corridor */
let glowK=.5;function beamGlow(dt){let d=0;const x=-Math.sin(P.yaw)*.25,z=-Math.cos(P.yaw)*.25;for(;d<9;d+=.25){const k=d*4;if(solid(cellOf(P.x+x*k),cellOf(P.z+z*k)))break}d=Math.min(d,1.5/Math.max(.05,-Math.tan(P.pitch-.12)));glowK+=(1/(1+d*.55)-glowK)*Math.min(1,dt*5);return .4+1.25*glowK}
function frame(){requestAnimationFrame(frame);if(!built)return;const t=performance.now()/1000,raw=t-last;if(coarse&&raw<.0095)return;/* a 120 Hz phone runs at a steady 60: twice the pictures only makes it hot, and a hot phone slows down */if(mode==='paused'&&raw<.09)return;/* nothing moves behind the pause screen */const dt=Math.min(.05,raw);last=t;
 if(mode==='play'){
  st.t+=dt;
  // move
  let ix=0,iz=0;if(keys.w||keys.arrowup)iz-=1;if(keys.s||keys.arrowdown)iz+=1;if(keys.a)ix-=1;if(keys.d)ix+=1;if(keys.arrowleft)look(-dt*1.8,0);if(keys.arrowright)look(dt*1.8,0);
  if(stick.id!==null){ix+=stick.x;iz+=stick.y}
  const mag=Math.min(1.25,Math.hypot(ix,iz));moving=mag>.05&&!P.hidden;
  if(P.hidden){ix=iz=0}
  const sprint=(keys.shift||(stick.id!==null&&mag>1.05))&&P.stam>0.05&&iz<0.2&&mag>0.1;
  P.stam=Math.max(0,Math.min(1,P.stam+(sprint?-dt/3.6:dt/6)));
  if(mag>0.05){const sp=(sprint?4.6:2.7)*Math.min(1,mag),n=Math.max(1,Math.hypot(ix,iz)),fx=-Math.sin(P.yaw),fz=-Math.cos(P.yaw),rx=Math.cos(P.yaw),rz=-Math.sin(P.yaw);
   const vx=(rx*ix-fx*iz)/n*sp*dt,vz=(rz*ix-fz*iz)/n*sp*dt;if(!collide(P.x+vx,P.z))P.x+=vx;if(!collide(P.x,P.z+vz))P.z+=vz;
   P.bob+=dt*sp*2.2;P.stepT-=dt*sp;if(P.stepT<=0){P.stepT=sprint?1.75:1.5;sfx.step(sprint);if(sprint)hearRun()}}
  runK+=((sprint&&mag>.05?1:0)-runK)*Math.min(1,dt*5);
  soonTick(dt);updateMatron(dt);
  prompt=findTarget();if(prompt&&drawers[prompt.drawer]?.want)prompt=null;drawerTick(dt);
  drawers.forEach(d=>{if(d.left>0&&(d.left-=dt)<=0)d.want=0;if(!d.node||d.o===d.want)return;const sp=d.want?2.4:3.2;d.o=d.want?Math.min(1,d.o+dt*sp):Math.max(0,d.o-dt*sp);const e=d.o*d.o*(3-2*d.o);d.node.position.z=d.base+e*d.dist;if(d.door)d.door.rotation.y=e*(d.swing||1.5)});
  {const tt=performance.now()/1000;drawers.forEach((d,i)=>{const sp=d.nudge;if(!sp)return;const q=Math.hypot(d.fx-P.x,d.fz-P.z);const on=mode==='play'&&!P.hidden&&!st.searched.includes(i)&&q<5.5&&!(prompt&&prompt.drawer===i);
   const a=on?Math.min(1,(5.5-q)/1.5)*.9:0;sp.material.opacity+=(a-sp.material.opacity)*0.25;sp.visible=sp.material.opacity>0.02})}
const pe=$('prompt');if(prompt){put(pe,'text',(coarse?'':'E · ')+prompt.label);pe.classList.add('on')}else pe.classList.remove('on');
  // hud
  put($('stam').firstElementChild,'width',+(P.stam*100).toFixed(1)+'%');$('stam').classList.toggle('low',P.stam<0.25);
  put($('eye'),'opacity',M.sus>0.02||M.state==='chase'?1:0);put($('eye').firstElementChild,'width',+Math.min(100,M.sus*100).toFixed(1)+'%');
  updRoute();
  {const r=saltReady();$('saltHint').classList.toggle('on',r);if(r)put($('saltHint'),'text',coarse?'Tap Salts now':'F · Throw the salts');const b=$('tSalt');b&&b.classList.toggle('ready',r)}
  const mins=12+Math.floor(st.t/20);put($('time'),'text',`0${3+Math.floor(mins/60)}:${String(mins%60).padStart(2,'0')}`);
  if(st.t%2<dt)saveSnap();
 }
 if(mode==='scare'){scareT+=dt;$('scare').style.opacity=Math.min(1,scareT*2)*.3;animMatron(dt,0)}
 // camera
 const bobY=P.hidden?0:Math.sin(P.bob)*0.045;bobV.set(0,mode==='scare'?0:bobY,0);
 const cx=P.hidden?P.hidden.hx:P.x,cz=P.hidden?P.hidden.hz:P.z,cy=P.hidden?P.hidden.hy:1.62+bobY;
 const sh=shake*shake,sw=Math.sin(t*31)*sh,sv=Math.cos(t*37)*sh;
 camera.position.set(cx+sw*.05,mode==='scare'?1.7:cy+sv*.05,cz);
 if(!P.hidden&&mode!=='scare'){const k=Math.sin(P.bob*.5)*(.018+.014*runK);bobV.x=Math.cos(P.yaw)*k;bobV.z=-Math.sin(P.yaw)*k;camera.position.x+=bobV.x;camera.position.z+=bobV.z}
 camera.rotation.set(P.pitch,P.yaw,Math.sin(P.bob*.5)*(.0028+.004*runK)+sw*.02);
 if(mode==='scare'){agnes.headPos(hv);const k=1-Math.exp(-scareT*16);eye.set(0,0,-1).applyQuaternion(camera.quaternion).multiplyScalar(.6).add(camera.position).lerp(hv,k);camera.lookAt(eye);camera.rotation.z+=Math.sin(t*23)*.05*Math.max(0,1-scareT)}
 camera.updateMatrixWorld();drawGuide(t);
 shake=Math.max(0,shake-dt);
 // one steady level. Near walls, the floor and her face are eased inside the light itself (top of world.js), never by dimming the torch
 const beam=P.torch?16:0;
 V.torch.color.set(0xffe6c0);V.torch.angle=.56;V.torch.decay=mode==='scare'?.9:.86;V.lampX=mode==='play'||mode==='paused'?-.2:.2;V.aim(dt,mode==='scare'?4.6:beam,bobV);V.dust.material.uniforms.on.value=beam/16;
 {hideK+=((P.hidden?1:0)-hideK)*Math.min(1,dt*(P.hidden?1.6:6));/* eyes get used to the dark in a hiding place */V.ren.toneMappingExposure=2.6*(1+hideK*.7);const k=(G.power?.55:1)*(1+hideK*2.4);V.U.uFill.value.set(.0062,.0075,.0084).multiplyScalar(k)}
 flyTick(mode==='paused'?0:dt);hands.update(mode==='paused'?0:dt,{play:(mode==='play'||mode==='paused')&&!!st&&!P.hidden,carry:!!st&&st.fuses>0,torch:P.torch,yaw:P.yaw,pitch:P.pitch,bob:P.bob,run:runK,moving,glow:beamGlow(dt)});
 meshes.genFuses.forEach((f,i)=>{const k=f.userData.in??1;if(k<1){f.userData.in=Math.min(1,k+dt*3.2);const e=1-(1-f.userData.in)**3;f.position.copy(f.userData.home).addScaledVector(f.userData.out,(1-e)*.22)}});
 let near=null,nd=1e9;
 items.forEach((it,i)=>{if(it.taken)return;const q=Math.hypot(it.x-P.x,it.z-P.z);it.halo.material.opacity=.21;it.halo.scale.setScalar(.56);if(q<nd){nd=q;near=it}
  const on=mode==='play'&&!P.hidden&&q<5.5&&!(prompt&&prompt.item===it);const a=on?Math.min(1,(5.5-q)/1.5)*.9:0;
  it.nudge.material.opacity+=(a-it.nudge.material.opacity)*0.25;it.nudge.visible=it.nudge.material.opacity>0.02});
 // one small light serves the nearest pickup (or the open drawer): it fades out before it moves to another, so nothing pops
 {const w=dLook?'drawer':near&&nd<16?near:null;if(w!==itemOn){itemK=Math.max(0,itemK-dt*(dLook?8:3));if(!itemK)itemOn=w}else itemK=Math.min(1,itemK+dt*(dLook?8:2));
  if(itemOn==='drawer'){V.item.position.copy(leanP);V.item.position.y+=.22;V.item.color.set(0xffe2b8);V.item.intensity=.07*itemK}
  else if(itemOn){V.item.position.set(itemOn.x,itemOn.base+.45,itemOn.z+.2);V.item.color.set(itemOn.type==='key'?0x8fd0ff:0xffa930);V.item.intensity=.67*itemK*Math.max(0,Math.min(1,(16-Math.hypot(itemOn.x-P.x,itemOn.z-P.z))/4))}else V.item.intensity=0}
 if(meshes.gate){const gt=meshes.gate,w=st?.gate?1:0;G.gate=!!w&&gt.open>.5;if(gt.open!==w){const was=gt.open;gt.open+=Math.sign(w-gt.open)*Math.min(Math.abs(w-gt.open),dt*0.45);if(was===0&&w===1&&mode==='play')sfx.gate({x:W(25),z:W(6)})}const e=gt.open*gt.open*(3-2*gt.open);gt.doors.forEach(d=>d.pv.rotation.y=d.sgn*e*1.5)}
 if(st&&st.open&&st.open<1&&mode==='play'){st.open=Math.min(1,st.open+dt/7);setShutter(st.open);if(st.open>=1){sfx.shutterEnd();say('It is open. Run!',2.5);routeKey='';updHud()}}
 if(st&&st.open>=1&&mode==='play'&&P.x>W(32)-0.45&&cellOf(P.z)===17)win();
 hides.forEach(h=>{if(h.door){h.open+=(h.want-h.open)*Math.min(1,dt*7);h.door.rotation.y=-h.open*1.75}});
 fxA=Math.max(0,fxA-dt*2.5);put($('fx'),'opacity',+fxA.toFixed(3));put($('slats'),'visibility',mode==='play'?'':'hidden');put($('hideHint'),'visibility',mode==='play'?'':'hidden');
 if(mode==='play'){const v=Math.max(0,1-HR.D/18);G.hbT=(G.hbT||0)-dt;
  if(v>0&&G.hbT<=0){G.hbT=1.15-v*0.8;sfx.heart(0.35+v*0.9);if(v>0.45&&coarse&&navigator.vibrate)try{navigator.vibrate([25,110,18])}catch(_){}}
}
 // the dark red edge grows as she comes near and stays steady; it does not beat with the heart
 beatA+=((mode==='play'?.5*Math.max(0,1-Math.hypot(M.x-P.x,M.z-P.z)/18):0)-beatA)*Math.min(1,dt*2);put($('beat'),'opacity',+beatA.toFixed(2));
 if(toastT>0){toastT-=dt;if(toastT<=0){$('toast').style.opacity=0;$('toast').classList.remove('on')}}
 if(subT>0){subT-=dt;if(subT<=0)$('sub').style.opacity=0}
 const inMenu=mode==='menu';V.dust.material.uniforms.on.value*=inMenu?0:1;
 if(inMenu){const a=t*0.1,wide=camera.aspect>1.15,cx=W(5),cz=W(8)-0.2;camera.position.set(cx+Math.sin(a)*0.12,1.55,cz);camera.rotation.set(wide?0.03:-.17,-Math.PI/2+(wide?-0.06:0)+Math.sin(a*0.7)*0.015,0);
  // pose only the model for the landing scene; the real nurse (M) stays where the game put her
  const keep={x:M.x,z:M.z,face:M.face,state:M.state},mx=cx+(wide?.92:1.15),mz=cz+(wide?.36:.02);
  M.x=mx;M.z=mz;M.face=Math.atan2(cx-mx,cz-mz)-(wide?.42:.2);M.state='patrol';animMatron(dt,0);Object.assign(M,keep);V.spill.intensity=0;
  V.red.position.set(mx-.75,1.72,mz-.42);V.red.color.set(0xffe9d2);V.red.intensity=.9;V.item.intensity=0;
  V.torch.color.set(0xb9d0f2);V.torch.angle=.42;V.torch.decay=.9;V.torch.intensity=9;V.torch.position.set(mx-1.75,2.75,mz+.95);V.torch.target.position.set(mx+.1,1.25,mz);V.torch.target.updateMatrixWorld()}
 reveal.update(dt,inMenu);
 // audio
 {const d=Math.hypot(M.x-P.x,M.z-P.z);
  if(mode==='play')hearHer(dt);else{HR.D=d;HR.wall=false;HR.x=M.x;HR.z=M.z;HR.t=0}
  if(A.ctx){eye.set(0,0,-1).applyQuaternion(camera.quaternion);S_.listener({x:camera.position.x,y:camera.position.y,z:camera.position.z,fx:eye.x,fy:eye.y,fz:eye.z},{x:M.x,z:M.z,state:M.state,wall:HR.wall,D:HR.D,px:HR.x,pz:HR.z,call:performance.now()/1000<TK.must});
   let nl=null;for(const l of V.lamps)if(l.g==='C'&&l.lv>.2){const q=Math.hypot(l.x-camera.position.x,l.z-camera.position.z);if(nl===null||q<nl)nl=q}
   S_.update(dt,{mode,state:M.state,dist:HR.D,sus:M.sus,power:G.power,stam:P.stam,sprint:runK>.5,hidden:!!P.hidden,room:roomName(cellOf(P.x),cellOf(P.z)),near:{generator:Math.hypot(GEN.x-P.x,GEN.z-P.z),lamps:nl}});
   // her cackle drifts through the wards: closer means more often
   if(mode==='play'){lt-=dt;if(lt<=0&&M.state!=='caught'&&M.state!=='stun'&&!(M.grace>14)){if(HR.D<24&&!busy()&&!muted)cackle(M.state==='chase'?1.4:1.1);lt=M.state==='chase'?rnd(5,8):6+d*.35+rnd(0,6)}}}}
 V.hurt.value+=((mode==='scare'?.12:0)-V.hurt.value)*Math.min(1,dt*4);
 V.tick(t);V.render();if(mode==='play'||inMenu)V.auto(raw);
}

/* ---------- save across reloads ---------- */
function snap(){if(!st||st.phase>=5||mode==='scare'||mode==='won')return{};return{save:{v:2,phase:st.phase,fuses:st.fuses,fitted:st.fitted,taken:st.taken.slice(),key:st.key,power:st.power,gate:st.gate,salts:st.salts,stash:st.stash,searched:st.searched.slice(),guide:st.guide,found:st.found,t:st.t,spots:st.spots,sv:st.sv,px:P.hidden?W(P.hidden.ex):P.x,pz:P.hidden?W(P.hidden.er):P.z,yaw:P.yaw}}}
function saveSnap(){}
/* phones: a phone may close the page or take its graphics away when it runs short. The shift is written down every few seconds, and the page comes back with Continue */
if(coarse){const keep=()=>{try{if(mode==='over'||mode==='won'||st?.over)sessionStorage.removeItem('nr-keep');else if(st&&(mode==='play'||mode==='paused')){const s=snap().save;if(s)sessionStorage.setItem('nr-keep',JSON.stringify(s))}}catch(e){}};
 setInterval(keep,4000);addEventListener('pagehide',keep);document.addEventListener('visibilitychange',()=>{if(document.hidden)keep()});
 cv.addEventListener('webglcontextlost',e=>{e.preventDefault();keep();let n=1;try{n=+(sessionStorage.getItem('nr-lost')||0)+1;sessionStorage.setItem('nr-lost',n)}catch(e){}if(mode==='play')pause();
  if(n>4){$('blurb').hidden=false;$('blurb').textContent='This phone ran out of graphics memory. Close other tabs or apps, then reload the page.';return}
  setTimeout(()=>(window.NR_INNER?window.top:window).location.reload(),500)})}
window.claude?.hot?.snapshot?.(snap);window.__nr={get hands(){return hands},P,M,A,G,items,hides,drawers,deco,meshes,get scene(){return scene},get V(){return V},get S(){return S_},get agnes(){return agnes},get reveal(){return reveal},pushGate,pickSpots,placeItems,HR,roomName,applyPower:a=>applyPower(a),tasks,take,fitFuses,findTarget,caught,startGame,goTo,los,collide,bfs,solid,noise,hide,unhide,useSalts,saltReady,exitTry,search,progress,W,cellOf,get prompt(){return prompt},get st(){return st},get mode(){return mode}};
function boot(data){try{const c=sessionStorage.getItem('nr-carry');if(c){sessionStorage.removeItem('nr-carry');data={save:JSON.parse(c)}}else if(coarse){const k=sessionStorage.getItem('nr-keep');if(k)data={save:JSON.parse(k)}}}catch(e){}saved=data?.save&&data.save.phase>0&&data.save.phase<5?data.save:null;menuButtons();
 showBest();const pb=$('play'),html=pb.innerHTML;pb.disabled=true;const cb=$('cont');cb.disabled=true;
 const NL=window.NR_LOAD,show=()=>cv.classList.add('ready');NL?.step(0);
 build(k=>{NL?.step(k)}).then(()=>{built=true;pb.disabled=cb.disabled=false;pb.innerHTML=html;menuButtons();last=performance.now()/1000;requestAnimationFrame(frame);NL?NL.done(show):show()}).catch(e=>{console.error(e);NL?.fail();pb.innerHTML=html;$('blurb').hidden=false;$('blurb').textContent='The hospital could not load. Check your connection and reload the page. If it keeps happening, this browser may not support WebGL 2.'})}
window.claude?.hot?.ready?window.claude.hot.ready(boot):boot(window.claude?.hot?.data??{});
};
if(!window.NR_WRAP&&!window.NR_ASK)NR_RUN();
