// Local bounded player. Accept only complete turn histories, never labels.
import {createInterface} from 'node:readline';
import {result,replay,text} from '../website/rules.mjs';
import {player} from '../website/master.mjs';

const agent=player(Infinity);
const input=createInterface({input:process.stdin,crlfDelay:Infinity});
for await(const line of input) {
  const turns=JSON.parse(line);
  if(!Array.isArray(turns)||turns.length>=600)throw Error('History');
  const p=replay('start',turns).at(-1);
  if(result(p))throw Error('Terminal request');
  const r=agent.choose(p);
  console.log(JSON.stringify({move:r.move,nodes:r.nodes,depth:r.depth,score:r.score,ms:r.ms,
    pos:text(p),clock:p.quiet,peakRssKiB:process.resourceUsage().maxRSS,usage:process.cpuUsage()}));
}
