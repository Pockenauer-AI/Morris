// Training-distribution play only. Every action here is independent of the teacher.
import {join} from 'node:path';
import {writeFileSync} from 'node:fs';
import {position,turns,result,play,victim} from '../website/rules.mjs';
import {createEngine} from '../website/search.mjs';
import {loadModel,hybrid,direct} from './candidates.mjs';
const [dir,file,count]=process.argv.slice(2);
if(!['practice','practice-small'].includes(file) || ![64,4096].includes(+count))throw Error('Pilot or full');
const start=performance.now(),cpu=process.cpuUsage();
const engine=createEngine(11),a12=loadModel(dir,'a12'),prior=direct(loadModel(dir,'v24'));
const specs=[hybrid(a12,null,180),{nodes:330,q:0},hybrid(a12,null,480),{nodes:1000,maxDepth:2,q:0}];
const games=[];
const seed=3823;
let x=seed;
const r=()=>{x^=x<<13;x^=x>>>17;x^=x<<5;return (x>>>0)/4294967296;};
const pick=l=>l[Math.floor(r()*l.length)];
let nodes=0,steps=0;
for(let g=0;g<+count;g++) {
  const opening=2+g%9,ids=[Math.floor(4*r()),Math.floor(4*r())];
  const moves=[];
  let p=position();
  for(let i=0;i<180;i++) {
    const list=turns(p);
    if(result(p,list))break;
    const takes=list.filter(v=>victim(v)!==31);
    let m;
    if(i<opening||r()<.095) m=pick(takes.length&&r()<.85?takes:list);
    else {
      const t=r()<.17?prior(p):engine.choose(p,specs[ids[p.side]]);
      m=t.move;
      nodes+=t.nodes;
    }
    p=play(p,m);
    moves.push(m);
    steps++;
  }
  games.push(moves);
  if(g%512===511)console.log(g+1,steps,Math.round((performance.now()-start)/1000));
}
const usage=process.cpuUsage(cpu);
const timing={steps,seed,nodes,count:games.length,seconds:(performance.now()-start)/1000,
  cpuSeconds:(usage.user+usage.system)/1e6,peakRssKiB:process.resourceUsage().maxRSS};
writeFileSync(join(dir,file+'-lines.json'),JSON.stringify(games));
writeFileSync(join(dir,file+'-play.json'),JSON.stringify(timing));
console.log(timing);
