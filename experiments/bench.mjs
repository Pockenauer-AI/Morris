// Benchmark one serial instance with the same code used by the browser worker.
import {readFileSync,writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {performance} from 'node:perf_hooks';
import {parse,turns} from '../website/rules.mjs';
import {createEngine} from '../website/search.mjs';
import {aggregate,quantile} from './metrics.mjs';
import {canonical} from './symmetry.mjs';

const [dir,file='dev',plan='initial',limit='0']=process.argv.slice(2);
if (!dir || !['dev','final','pilot','related','flying','policy','practice'].includes(file) || !/^[a-z0-9-]+$/.test(plan))
  throw Error('Expected external directory and evaluation partition');
const whole=JSON.parse(readFileSync(join(dir,file+'-roots.json'),'utf8'));
const rows=+limit?whole.filter((_,i)=>i%Math.max(1,Math.round(whole.length/+limit))===0):whole;
const states=rows.map(row=>parse(row.pos));
const initial={
  greedy:{maxDepth:1,nodes:1000,q:0},
  plain:{nodes:1800,q:0,pvs:false,order:false,table:false},
  ordered:{nodes:1800,q:0,pvs:false,table:false},
  cached:{nodes:1800,q:0},
  canonical:{nodes:1800,q:0,symmetry:canonical},
  q1:{nodes:1800,q:1},
  q2:{nodes:1800,q:2},
  deeper:{nodes:9000,q:2},
};
const timed={
  normal:{nodes:1e6,ms:7,q:1},
  symmetry:{nodes:1e6,ms:7,q:1,symmetry:canonical},
  noTable:{nodes:1e6,ms:7,q:1,table:false},
};
const configs=plan==='initial'?initial:plan==='timed'?timed:plan==='fixed'?{
  smooth:{nodes:9000,q:0},deep:{nodes:36000,q:0},tactical:{nodes:36000,q:2}}:
  await (await import('./variants.mjs')).extended(plan,dir);
const engine=createEngine();
const run={plan,file,limit:+limit,node:process.version,bytes:engine.bytes,results:{}};
for(const [id,opts] of Object.entries(configs)) {
  const agent=opts.agent || engine.choose;
  for(const p of states.slice(0,12)) agent(p,opts);
  const start=performance.now(),cpu=process.cpuUsage();
  const picks=[],ms=[],evaluations=[];
  let nodes=0,depth=0,cutoffs=0,ttHits=0,leaves=0,probes=0,fallback=0,reduced=0,reopened=0;
  for (const p of states) {
    const a=performance.now(),r=agent(p,opts);
    ms.push(performance.now()-a);
    if(!turns(p).includes(r.move)) throw Error('Illegal');
    picks.push(r.move);
    if(plan.startsWith('scale-'))evaluations.push([r.score,r.depth,r.nodes]);
    nodes+=r.nodes;leaves+=r.leaves;ttHits+=r.ttHits;cutoffs+=r.cutoffs;
    depth+=r.depth;probes+=r.probeHits;fallback+=+(r.depth===0&&!r.probeHits);
    reduced+=r.reduced||0;reopened+=r.reopened||0;
    if(opts.nodes&&r.nodes>opts.nodes)throw Error('Exceeded node cap');
  }
  const elapsed=(performance.now()-start)/1000,usage=process.cpuUsage(cpu);
  const metrics=aggregate(rows,picks);
  run.results[id]={opts,elapsed,cpu:(usage.user+usage.system)/1e6,nodes,leaves,ttHits,cutoffs,probes,fallback,reduced,reopened,
    meanDepth:depth/rows.length,nps:Math.round(nodes/elapsed),peakRssKiB:process.resourceUsage().maxRSS,
    latencyMs:[.5,.95,.99].map(p=>quantile(ms,p)),metrics};
  console.log(id,metrics.all.harm,'/',rows.length,metrics.unique?.safe,'unique',metrics.all.progress,'progress',
      (depth/rows.length).toFixed(2),'depth',Math.round(nodes/elapsed),'nps',quantile(ms,.95).toFixed(2),'p95');
  writeFileSync(join(dir,file+'-'+plan+'-'+id+'-moves.json'),JSON.stringify(picks));
  if(evaluations.length)writeFileSync(join(dir,file+'-'+plan+'-'+id+'-eval.json'),JSON.stringify(evaluations));
  writeFileSync(join(dir,file+'-'+plan+'.json'),JSON.stringify(run));
}
