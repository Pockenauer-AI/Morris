// Seat-swapped difficulty study, using the corresponding browser source.
import {position,play,turns,result,victim} from '../website/rules.mjs';
import {createEngine} from '../website/search.mjs';
import {casual} from '../website/levels.mjs';
import {readFileSync,writeFileSync} from 'node:fs';
import {join} from 'node:path';
const [dir,file]=process.argv.slice(2);
if(!['steps','steps2','steps3','champion','interim'].includes(file))throw Error('Study name');
const engine=createEngine(),start=performance.now();
const seed=4253;
let master;
if(file==='champion'||file==='interim') master=(await import('../website/master.mjs')).player();
const pairs=master?[['master','expert']]:[
  ['beginner','random'],['capture','beginner'],['gentle','beginner'],['gentle','capture'],
  ['regular','gentle'],['club','gentle'],['club','regular'],['expert','club']];
const openings=JSON.parse(readFileSync(join(dir,'dev-openings.json')));
const records=[],summary=[];
for(const [a,b] of pairs) {
  let w=0,d=0,l=0,cut=0,tm=0,n=0;
  let idx=0;
  for(const {prefix} of openings)for(let swap=0;swap<2;swap++) {
    let p=position();
    for(const m of prefix)p=play(p,m);
    const moves=prefix.slice();
    const id=idx++,base=seed+Math.floor(id/2)*3109;
    while(!result(p)&&moves.length<600) {
      const me=p.side===swap,level=me?a:b;
      const t=performance.now(),salt=Math.imul(base+203,moves.length+1)^Math.imul(base,1442695);
      let m;
      if(level==='random'||level==='capture') {
        const list=turns(p),takes=list.filter(m=>victim(m)!==31);
        const pool=level==='capture'&&takes.length?takes:list;
        m=pool[(Math.imul(salt,1664525)>>>0)%pool.length];
      } else if(level==='craft')m=engine.choose(p,{maxDepth:1,nodes:360,q:0}).move;
      else if(level==='master')m=master.choose(p).move;
      else m=casual(engine,p,level,salt).move;
      if(me){n++;tm+=performance.now()-t;}
      p=play(p,m);moves.push(m);
    }
    const r=result(p);
    if(!r)cut++;
    else if(r>2)d++;
    else if(p.side===swap)l++;else w++;
    records.push({a,b,base,swap,moves,r});
  }
  const stat={a,b,w,d,l,cut,n,meanMs:tm/n};
  console.log(stat);summary.push(stat);
}
writeFileSync(join(dir,file+'-replays.json'),JSON.stringify(records));
writeFileSync(join(dir,file+'-tiers.json'),JSON.stringify({seed,summary,elapsed:(performance.now()-start)/1000,
  rssKiB:process.resourceUsage().maxRSS,node:process.version}));
