// Run by itself with Node --expose-gc. Includes the native JS runtime and JIT.
// Record both the transient sample before collection and the retained buffers.
import assert from 'node:assert/strict';
import {writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {parse,position,play,result,turns} from '../website/rules.mjs';
import {player} from '../website/master.mjs';
import {samples} from '../website/study.mjs';

assert.equal(typeof global.gc,'function');
const started=performance.now(),samplesByStage={};
function snapshot(name) {
  const before=process.memoryUsage();
  global.gc();
  global.gc();
  samplesByStage[name]={before,after:process.memoryUsage(),peakKiB:process.resourceUsage().maxRSS};
}
snapshot('loaded');
const t=performance.now(),ai=player(Infinity),setupMs=performance.now()-t;
snapshot('created');
const cases=[position(),...samples.map(parse)],coldMs=[];
for(const [i,p] of cases.entries()) {
  const answer=ai.choose(p);
  assert(turns(p).includes(answer.move));
  if(i)assert(answer.graph!=null);
  coldMs.push(answer.ms);
  snapshot('case'+i);
}
let decisions=cases.length;
for(let series=1;series<=3;series++) {
  for(const root of cases) {
    let p=root;
    for(let i=0;i<8&&!result(p);i++) {
      const move=ai.choose(p).move;
      p=play(p,move);
      decisions++;
    }
  }
  snapshot('series'+series);
}
assert(turns(cases[0]).includes(ai.choose(cases[0]).move));
const record={node:process.version,setupMs,coldMs,samplesByStage,decisions:decisions+1,
  seconds:(performance.now()-started)/1000,peakRssKiB:process.resourceUsage().maxRSS,
  cpuSeconds:Object.values(process.cpuUsage()).reduce((a,b)=>a+b)/1e6};
console.log(setupMs,coldMs,record.peakRssKiB);
for(const [k,v] of Object.entries(samplesByStage))console.log(k,v.after.arrayBuffers,v.after.heapUsed);
writeFileSync(join(process.argv[2],'retained-five.json'),JSON.stringify(record));
