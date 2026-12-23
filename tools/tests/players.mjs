import{run,sum}from'./bot.mjs';
const S={careful:{},bold:{bold:1},bellrun:{bellrun:1,upright:1},upright:{upright:1},slow:{dwell:4,read:7,react:1.1},wrong:{wrong:1},nobreath:{nobreath:1},ignore:{ignore:1},sprint:{sprint:1},sprintignore:{sprint:1,ignore:1},wrongbold:{wrong:1,bold:1,nobreath:1},box:{box:'use',bold:1}};
const[,,names,n,off]=process.argv;for(const k of names.split(',')){const rs=[];for(let i=1;i<=+n;i++)rs.push(run(i+(+off||0),S[k]));sum(rs,k);for(const r of rs)if(r.stuck.length||r.mode==='play')console.log(JSON.stringify(r))}
