/* finds places where the player can stand and a chasing nurse never catches them: node tools/tests/safe.mjs */
import fs from'fs';let s=fs.readFileSync(new URL('./nights.mjs',import.meta.url),'utf8');s=s.slice(0,s.indexOf('const res={win'));
s+=`n.startGame(null);if(n.mode!=='play')ids.ovGo.onclick();const {P,M}=n,G=.1;n.G.gate=n.st.gate=n.G.power=n.st.power=true;
const seen=new Map([['0,0',[P.x,P.z]]]),q=[[0,0,P.x,P.z]];for(let h=0;h<q.length;h++){const[a,b,x,z]=q[h];for(const[i,j]of[[1,0],[-1,0],[0,1],[0,-1]]){const k=(a+i)+','+(b+j);if(seen.has(k))continue;P.x=x;P.z=z;const X=x+i*G,Z=z+j*G;if(!n.collide(X,Z)){seen.set(k,[X,Z]);q.push([a+i,b+j,X,Z])}}}
const pts=[...seen.values()].filter(([x,z])=>n.solid(n.cellOf(x),n.cellOf(z)));const cells={};for(const[x,z]of pts){const k=n.cellOf(x)+','+n.cellOf(z);(cells[k]??=[]).push([x,z])}
console.log('walkable points',seen.size,'inside furniture cells',pts.length,'cells',Object.keys(cells).length);
let tried=0,safe=0;for(const[k,ps]of Object.entries(cells)){const[c,r]=k.split(',').map(Number);let bad=[],n0=0;const nb=[[1,0],[-1,0],[0,1],[0,-1]].map(([a,b])=>[c+a,r+b]).filter(([a,b])=>!n.solid(a,b));
 for(const[x,z]of ps.filter((_,i)=>i%6===0)){n0++;tried++;const[a,b]=[...nb].sort((p,q)=>Math.hypot(n.W(q[0])-x,n.W(q[1])-z)-Math.hypot(n.W(p[0])-x,n.W(p[1])-z))[0]||[c,r];
  n.startGame(null);if(n.mode!=='play')ids.ovGo.onclick();n.G.gate=n.st.gate=n.G.power=n.st.power=true;P.x=x;P.z=z;Object.assign(M,{x:n.W(a),z:n.W(b),state:'chase',grace:0,sus:1.2,lost:0,saw:null,path:[],repath:0});let t=0;while(n.mode==='play'&&t<450){P.x=x;P.z=z;tick();t++}
  if(n.mode==='play'){safe++;bad.push([+x.toFixed(1),+z.toFixed(1),M.state,+Math.hypot(M.x-x,M.z-z).toFixed(2)])}while(n.mode==='scare')tick()}
 if(bad.length)console.log('cell',k,MAP[r][c],bad.length+'/'+n0,'safe, e.g.',JSON.stringify(bad[0]),JSON.stringify(bad.at(-1)))}
console.log('tried',tried,'never caught in 15 s',safe);process.exit(0)`;
const f=new URL('./.run_safe.mjs',import.meta.url);fs.writeFileSync(f,s);await import(f);
