// Deterministic tree of the release player's first replies. Never read a
// label, opening book, experiment table or previous result in this process.
import {writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {player} from '../website/master.mjs';
import {position,play,turns,key} from '../website/rules.mjs';
const dir=process.argv[2],limit=Number(process.argv[3]);
if(![1,2].includes(limit))throw Error('Use one or two arbitrary opponent moves');
const agent=player(Infinity),started=performance.now(),cache=new Map();
const totals=[0,0];
let nodes=0;
function visit(p,seat,opponentTurns) {
  if(p.side!==seat) {
    for(const m of turns(p))visit(play(p,m),seat,opponentTurns+1);
    return;
  }
  totals[seat]++;
  const k=key(p).toString();
  if(!cache.has(k)) {
    const d=agent.choose(p);
    if(!turns(p).includes(d.move)||d.nodes>120000)throw Error('Invalid decision');
    cache.set(k,[d.move,d.nodes,d.depth]);
    nodes+=d.nodes;
  }
  const q=play(p,cache.get(k)[0]);
  if(opponentTurns<limit)visit(q,seat,opponentTurns);
}
for(const seat of [0,1]) {
  visit(position(),seat,0);
  console.log('Seat',seat,totals[seat],cache.size,Math.round((performance.now()-started)/1000));
}
const stats={node:process.version,nodes,totals,positions:cache.size,seconds:(performance.now()-started)/1000,
  cpuSeconds:Object.values(process.cpuUsage()).reduce((a,b)=>a+b)/1e6,peakRssKiB:process.resourceUsage().maxRSS};
writeFileSync(join(dir,'prefix-'+limit+'-choices.json'),JSON.stringify({stats,byKey:Object.fromEntries(cache)}));
