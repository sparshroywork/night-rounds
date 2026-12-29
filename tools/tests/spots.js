// 600 random layouts: every fuse outside the office, within reach of somewhere you can walk with the gate shut, apart from the others
await speedBoot();{const N=__nr,P=N.P,W=N.W;N.G.gate=false;const seen=new Set(),q=[[N.cellOf(P.x),N.cellOf(P.z)]];while(q.length){const[c,r]=q.pop(),k=c+','+r;if(seen.has(k)||N.solid(c,r))continue;seen.add(k);q.push([c+1,r],[c-1,r],[c,r+1],[c,r-1])}
const cl=[...seen].map(k=>k.split(',').map(Number)),h={},kinds={floor:0,raised:0};let bad=[],minGap=99,maxY=0,same=0;const rn=N.roomName;
for(let i=0;i<600;i++){const s=N.pickSpots();if(s.length!==4)bad.push('count '+s.length);const f=s.slice(0,3);for(const[x,z]of f){const y=N.V.surfaceY(x,z);maxY=Math.max(maxY,y);kinds[y>.08?'raised':'floor']++;const n=rn(N.cellOf(x),N.cellOf(z));h[n]=(h[n]||0)+1;
 if(/office/.test(n))bad.push('office');let ok=false;for(const[c,r]of cl){if(Math.hypot(W(c)-x,W(r)-z)>2.6)continue;for(const[a,b]of[[0,0],[.5,0],[-.5,0],[0,.5],[0,-.5]])if(!N.collide(W(c)+a,W(r)+b)&&Math.hypot(W(c)+a-x,W(r)+b-z)<2){ok=true;break}if(ok)break}if(!ok)bad.push('reach '+x.toFixed(1)+','+z.toFixed(1))}
 for(const[a,b]of[[0,1],[0,2],[1,2]])minGap=Math.min(minGap,Math.hypot(f[a][0]-f[b][0],f[a][1]-f[b][1]))}
window.sp=JSON.stringify({bad:[...new Set(bad)].slice(0,8),nbad:bad.length,minGap:+minGap.toFixed(1),maxY:+maxY.toFixed(2),kinds,h})}
sp
