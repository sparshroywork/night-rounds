// Runs the real game.js in Node with the picture and sound stubbed. sim(seed) gives a fresh night.
import fs from 'fs';import path from 'path';
const D=path.resolve(path.dirname(new URL(import.meta.url).pathname),'../../next')+'/',SRC=process.env.GAME||D+'game.js';
const HL={};globalThis.HL=HL;const lis=(t,f)=>(HL[t]=HL[t]||[]).push(f);
const el=()=>{const e={style:{},textContent:'',classList:{s:new Set(),add(c){this.s.add(c)},remove(c){this.s.delete(c)},contains(c){return this.s.has(c)},toggle(c,f){f??=!this.s.has(c);f?this.s.add(c):this.s.delete(c)}},addEventListener(){},setAttribute(){},requestPointerLock(){},value:''};let h='';Object.defineProperty(e,'innerHTML',{get:()=>h,set(v){h=v}});e.children=[0,1].map(()=>({style:{},textContent:'',classList:e.classList}));Object.defineProperty(e,'firstElementChild',{get:()=>e.children[0]});return new Proxy(e,{get:(o,k)=>k in o?o[k]:(typeof k==='string'&&k!=='then'?()=>{}:undefined)})};
const els={};globalThis.window=globalThis;globalThis.addEventListener=lis;globalThis.innerWidth=960;globalThis.innerHeight=540;
const any=()=>new Proxy(function(){},{get:(o,k)=>k===Symbol.toPrimitive?()=>0:k==='then'?undefined:any(),apply:()=>any(),set:()=>true});
globalThis.document={createElement:()=>any(),getElementById:i=>els[i]??=el(),body:el(),querySelectorAll:()=>[],addEventListener:lis,pointerLockElement:1,exitPointerLock(){},hidden:false};globalThis.els=els;
globalThis.MutationObserver=class{observe(){}};globalThis.location={search:'?q=0'};globalThis.matchMedia=()=>({matches:false});globalThis.requestAnimationFrame=()=>{};globalThis.localStorage={getItem:()=>1,setItem(){}};
const st=globalThis.setTimeout;globalThis.setTimeout=(f,t)=>0;
export function seed(a){Math.random=()=>{a|=0;a=a+0x6D2B79F5|0;let t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296}}
let s=fs.readFileSync(SRC,'utf8').replace("'./lib/three.nr.js'","'"+D+"lib/three.nr.js'").replace('async function build(){','async function build(){'+`
 L=JSON.parse(__lev);scene=new T.Scene();cam=new T.PerspectiveCamera(70,1.7,.04,45);cam.rotation.order='YXZ';L.mv={};for(const k in L.movers){const[x,y,z,r]=L.movers[k],g=new T.Group();g.position.set(x,y,z);L.mv[k]={g,o:g.position.clone(),dir:new T.Vector3(Math.sin(r),0,Math.cos(r)),t:0,v:0}}
 X.mb=new T.Group();X.mbl={intensity:0};X.cyl=new T.Group();N.o=new T.Group();N.cl=new Proxy({},{get:(o,k)=>o[k]??={time:0,timeScale:1,reset(){return this},setEffectiveWeight(){return this},play(){return this},crossFadeTo(){return this}}});grid();return}
async function build0(){`).replace(/\bresize\(\);\$\('play'\)/,"$('play')").replace('window.NR2={','window.NR2={get target(){return target},get msgs(){return MSGS},grid,')+`
const MSGS=[];globalThis.simcam=()=>{const b=P.bed;cam.position.set(P.x,P.crouch?.95:1.62,P.z);cam.rotation.set(P.pitch,P.yaw,0);cam.updateMatrixWorld()};`;
s=s.replace("function msg(a,b='',t=4.5){","function msg(a,b='',t=4.5){MSGS.push([+G.t.toFixed(1),a,b]);");
globalThis.__lev=fs.readFileSync(D+'assets/level.json','utf8');
const f=path.join(path.dirname(new URL(import.meta.url).pathname),'.run'+process.pid+'.mjs');fs.writeFileSync(f,s);try{await import(f)}finally{fs.unlinkSync(f)}
for(let i=0;i<50&&!window.NR2;i++)await new Promise(r=>st(r,10));
export const R=window.NR2;
export const key=(code,down)=>{const c=HL[down?'keydown':'keyup'];for(const h of c)h({code,preventDefault(){}})};
export const mouse=(dx,dy)=>{for(const h of HL.mousemove)h({movementX:dx,movementY:dy})};
export const DT=1/30;
export function start(sd){seed(sd);R.msgs.length=0;for(const k in R.K)R.K[k]=false;R.begin()}
export const step=()=>{simcam();R.tick(DT)};
