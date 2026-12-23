/* leave every hiding place and check you can walk away: uses the start-up of nights.mjs */
import fs from'fs';let s=fs.readFileSync(new URL('./nights.mjs',import.meta.url),'utf8');s=s.slice(0,s.indexOf('const res={win'));
s+=`n.startGame(null);if(n.mode!=='play')ids.ovGo.onclick();let bad=0;for(const h of n.hides){n.hide(h);n.unhide();const x=n.P.x,z=n.P.z;let ok=0;for(const[a,b]of[[.05,0],[-.05,0],[0,.05],[0,-.05]])if(!n.collide(x+a,z+b))ok++;if(ok<2){bad++;console.log('trapped',h.kind,h.c,h.r,x.toFixed(2),z.toFixed(2),ok)}}console.log('hiding places',n.hides.length,'trapped',bad);process.exit(0)`;
const f=new URL('./.run_hides.mjs',import.meta.url);fs.writeFileSync(f,s);await import(f).finally?.(()=>{});
