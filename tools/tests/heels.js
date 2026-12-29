// how loud her heels are at each distance, against your own footstep (dB). Drawn offline with the real sound code
{const {makeSound}=await import(location.origin+'/hd/sound.js');const SEC=3,own=['own'],sp=[own,...[1.5,3,6,10,15,20,26].map(d=>['open',d]),...[4,8,12,18,26].map(d=>['wall',d])],R=48000,o=new OfflineAudioContext(2,R*SEC*sp.length,R),S=makeSound({ctx:o});
await S.init(false);for(let i=0;i<300&&!S.A.ready;i++)await new Promise(r=>setTimeout(r,50));
const at=(t,f)=>{o.suspend(t).then(()=>{f();o.resume()})};
sp.forEach(([k,d],i)=>{const h=k==='own'?{x:300,z:0,D:99,wall:true}:{x:d,z:0,D:k==='wall'?d+6:d,wall:k==='wall',px:k==='wall'?Math.min(d,5):d,pz:0};
 at(i*SEC+.01,()=>{S.listener({x:0,y:1.62,z:0,fx:0,fy:0,fz:-1},{...h,state:'patrol'});S.update(.001,{mode:'play',room:'Main corridor',dist:99,stam:1,state:'patrol'})});
 for(const q of[.8,1.35,1.9])at(i*SEC+q,()=>k==='own'?S.sfx.step(false):S.sfx.mstep(false))});
const b=await o.startRendering(),L=b.getChannelData(0),Q=b.getChannelData(1);const rms=(c,a,z)=>{let s=0;for(let i=a;i<z;i++)s+=c[i]*c[i];return s/(z-a)};
const res=sp.map(([k,d],i)=>{const a=(i*SEC+.8)*R|0,z=a+R*1.6|0,l=rms(L,a,z),r=rms(Q,a,z);return[k+(d||''),10*Math.log10(l+r+1e-12),10*Math.log10((r+1e-12)/(l+1e-12))]});
window.hl=JSON.stringify(res.map(([k,v,p])=>k+': '+(v-res[0][1]).toFixed(1)+' dB, right '+p.toFixed(1)))}
hl
