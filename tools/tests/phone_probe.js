// paste-in helper for phone checks: adds up what the page keeps in memory. Used from the browser's console on localhost only.
window.phoneProbe=()=>{const N=window.__nr,V=N.V,ren=V.ren,tx=new Set(),geo=new Set();
 const add=t=>{if(t&&t.isTexture)tx.add(t)},mat=m=>{for(const k in m)add(m[k]);if(m.uniforms)for(const k in m.uniforms)add(m.uniforms[k]?.value)};
 const walk=o=>o&&o.traverse(q=>{for(const m of[].concat(q.material||[]))mat(m);if(q.geometry)geo.add(q.geometry);if(q.instanceMatrix)geo.add({attributes:{i:q.instanceMatrix}});if(q.skeleton)add(q.skeleton.boneTexture)});
 walk(V.scene);for(const k in V.U)add(V.U[k].value);for(const l of[V.torch])add(l.map);
 let t=0;const top=[];const src=new Set();for(const x of tx){const i=x.image||{},w=i.width||i.videoWidth||0,h=i.height||0,d=i.depth||1;if(!w||src.has(x.source))continue;src.add(x.source);const b=w*h*d*(x.type===1016?8:4)*(x.generateMipmaps?4/3:1)/1e6;t+=b;top.push([Math.round(b*10)/10,w,h])}
 let g=0;const bufs=new Set();for(const q of geo){for(const k in q.attributes){const a=q.attributes[k].data||q.attributes[k];if(a.array&&!bufs.has(a.array)){bufs.add(a.array);g+=a.array.byteLength}}if(q.index&&!bufs.has(q.index.array)){bufs.add(q.index.array);g+=q.index.array.byteLength}}
 let a=0,an=0;for(const k in N.S.A.buf){const b=N.S.A.buf[k];if(!b)continue;an++;a+=b.length*b.numberOfChannels*4/1e6}
 const s={x:ren.domElement.width,y:ren.domElement.height};
 return{q:V.q,draw:[s.x,s.y],texMB:Math.round(t),texN:src.size,geoMB:Math.round(g/1e6),sndMB:Math.round(a),sndN:an,info:{...ren.info.memory},calls:ren.info.render.calls,tris:ren.info.render.triangles,heap:performance.memory&&Math.round(performance.memory.usedJSHeapSize/1e6),top:top.sort((p,q)=>q[0]-p[0]).slice(0,10).map(x=>x.join('/'))}};
