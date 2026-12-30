// From the initial board, can people using only one simple tactic win?
// These literal rule-following controls are proxies, not tested humans.
import {position,turns,result,victim,closes,to,play} from '../website/rules.mjs';
import {casual} from '../website/levels.mjs';
import {createEngine} from '../website/search.mjs';
import {writeFileSync} from 'node:fs';
import {join} from 'node:path';

const tag='access',seed=5381,dir=process.argv[2],started=performance.now(),engine=createEngine();
let state=seed;
function next() {
  state^=state<<13;state^=state>>>17;state^=state<<5;
  return state>>>0;
}
function simple(p,kind,random) {
  let list=turns(p);
  if(kind!=='random') {
    const take=list.filter(m=>victim(m)!==31);
    if(take.length)list=take;
    else if(kind==='block'&&p.k>0) {
      // Only block a mill that could immediately be placed, never look ahead.
      const stop=list.filter(m=>closes(p.b,to(m)));
      if(stop.length)list=stop;
    }
  }
  return list[Math.floor(list.length*random/2**32)];
}
const starts=Array.from({length:120},()=>({ai:next()>>>1,casual:next()}));
const records=[],summary=[];
for(const a of ['random','capture','block'])for(const b of ['beginner','gentle','regular']) {
  const count={w:0,d:0,l:0,cut:0};
  const white={...count},black={...count};
  let lengths=0,missed=0,possible=0;
  for(const s of starts)for(let swap=0;swap<2;swap++) {
    state=s.casual;
    let p=position();
    const moves=[];
    while(!result(p)&&moves.length<600) {
      const me=p.side===swap,turn=moves.length+1;
      const m=me?simple(p,a,next()):casual(engine,p,b,s.ai^Math.imul(turn,1442695)).move;
      if(!me&&turns(p).some(x=>victim(x)!==31)) {
        possible++;
        missed+=victim(m)===31;
      }
      p=play(p,m);
      moves.push(m);
    }
    const r=result(p);
    const outcome=!r?'cut':r>2?'d':p.side===swap?'l':'w';
    count[outcome]++;(swap?black:white)[outcome]++;
    lengths+=moves.length;
    records.push({a,b,base:s,swap,moves,r});
  }
  const stat={a,b,...count,white,black,meanTurns:lengths/(starts.length*2),missed,possible};
  console.log(a,b,count,missed,possible);summary.push(stat);
}
writeFileSync(join(dir,tag+'-replays.json'),JSON.stringify(records));
writeFileSync(join(dir,tag+'-tiers.json'),JSON.stringify({seed,summary,elapsed:(performance.now()-started)/1000,
  rssKiB:process.resourceUsage().maxRSS,node:process.version,
  cpuSeconds:Object.values(process.cpuUsage()).reduce((a,b)=>a+b)/1e6}));
