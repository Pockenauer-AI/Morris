// Deliberate process boundary. Read only the assigned openings, spec and local contenders.
// No access to a value reader, evaluation labels or even the scorer's arrays.
import {readFileSync,appendFileSync,existsSync} from 'node:fs';
import {join} from 'node:path';
import {createHash} from 'node:crypto';
import {text,position,turns,advance,play,result,victim} from '../website/rules.mjs';
import {createEngine,features,evaluate} from '../website/search.mjs';
import {entry,solveThree,threeMove} from '../agents/three.mjs';
import {loadModel,hybrid,direct} from './candidates.mjs';
import {practical} from '../agents/practical.mjs';
import {decode} from '../agents/value.mjs';

const [dir,file]=process.argv.slice(2);
if(!dir||!/^[a-z0-9-]+$/.test(file))throw Error('Missing arena specification');
const spec=JSON.parse(readFileSync(join(dir,file+'-spec.json')));
const contents=readFileSync(join(dir,spec.split+'-openings.json'));
if(createHash('sha256').update(contents).digest('hex')!==spec.digest)throw Error('Opening digest');
const openings=JSON.parse(contents);
const out=join(dir,file+'-games.jsonl'),started=performance.now(),cpu=process.cpuUsage();
const picker=createEngine();
let solution=null,buildMs=0;
function solve() {
  if(!solution) {
    const t=performance.now();
    solution=solveThree();
    buildMs=performance.now()-t;
  }
  return solution;
}
function rng(seed) {
  let x=seed|0;
  if(!x)throw Error('Empty seed');
  return ()=>{x^=x<<13;x^=x>>>17;x^=x<<5;return (x>>>0)/4294967296;};
}
function sample(list,r) {return list[Math.floor(r()*list.length)];}
const f=new Int32Array(28);
function traps(a,b,h,k) {
  features(a,b,h,k,f);
  const score=i=>133*f[i]+8*f[i+1]+13*f[i+2]+12*f[i+3]+7*f[i+4]-13*f[i+5]+
    6*f[i+6]+6*f[i+7]+20*f[i+8]+44*f[i+9]+6*f[i+11]+72*f[i+13];
  return score(0)-score(14)+(f[8]?92:0)-(f[22]?30:0);
}
function choose(id,n,built) {
  const net=name=>loadModel(dir,name);
  const random=(p,r)=>({move:sample(turns(p),r),nodes:1,depth:0});
  if(id==='random')return random;
  if(id==='capture')return (p,r)=>{
    const moves=turns(p),takes=moves.filter(m=>victim(m)!==31);
    return {move:sample(takes.length?takes:moves,r),nodes:moves.length,depth:1};
  };
  if(id==='craft')return p=>picker.choose(p,{q:0,nodes:500,maxDepth:1});
  if(id==='shallow')return p=>picker.choose(p,{q:0,nodes:450,maxDepth:3});
  if(id==='learned-policy')return direct(net('p64'));
  if(id==='noisy')return (p,r)=>picker.choose(p,{q:0,nodes:3800,table:false,
    scorer:(a,b,h,k)=>evaluate(a,b,h,k)+Math.floor(r()*81)-40});
  if(id==='deeper')return p=>picker.choose(p,{q:0,nodes:28000});
  if(id==='earlier') {
    const opts=hybrid(net('v24'),null,9000);
    return p=>picker.choose(p,opts);
  }
  if(id==='peer') {
    const opts={...hybrid(net('v24'),null,30000),reduce:1};
    return practical(opts,solve());
  }
  if(id==='control-search-1700')return p=>picker.choose(p,{nodes:1700,q:0});
  if(id==='control-search-8500-lapse-10')return (p,r)=>r()<.10?random(p,r):picker.choose(p,{nodes:8500,q:0});
  if(id==='positional-traps')return p=>picker.choose(p,{nodes:4800,q:1,scorer:traps});
  if(!built)throw Error('Unknown control '+id);
  if(spec.tuning) {
    const {model,reduce,amount,aspiration}=spec.tuning;
    if(model!==id.split('-')[0]) throw Error('Candidate identity');
    let brain=null;
    if(model!=='classic') {
      const w=readFileSync(join(dir,model+'-8.bin'));
      if(createHash('sha256').update(w).digest('hex')!==spec.hashes[model])throw Error('Unexpected model');
      brain=decode(w);
    }
    const opts={...hybrid(brain,null,n),reduce,aspiration,maxDepth:16};
    return practical(opts,spec.exact?solve():null,amount);
  }
  if(!['classic','linear','v24','a12','a24','a40','al'].includes(id))throw Error('Unknown contender '+id);
  const options={...hybrid(id==='classic'?null:net(id),null,n),maxDepth:16};
  if(spec.exact)options.exact=entry(solve());
  return p=>(spec.exact&&threeMove(solution,p))||picker.choose(p,options);
}
const me=choose(spec.candidate,spec.nodes,true);
const opponents=spec.opponents.map(id=>choose(id,0,false));
function match(opening,seat,j) {
  const seed=(spec.seed*104729+opening.id*15401+j*7901)|0;
  const r=rng(seed);
  const moves=[],times=[],nodes=[],depth=[],probes=[],searchScores=[];
  let p=position();
  for(const m of opening.prefix)p=play(p,m);
  if(text(p)!==opening.pos)throw Error('Replay mismatch');
  let status;
  for(;;) {
    const legal=turns(p);
    status=result(p,legal);
    if(status||moves.length+opening.prefix.length>=spec.maxPlies)break;
    const player=p.side===seat?me:opponents[j];
    const start=performance.now();
    const d=player(p,r),ms=performance.now()-start;
    if(!legal.includes(d.move)||d.nodes<1||ms>15000)throw Error('Illegal or over budget '+text(p));
    if(p.side===seat&&(d.nodes>spec.nodes||!Number.isInteger(d.nodes)))throw Error('Node budget');
    moves.push(d.move);nodes.push(d.nodes);times.push(Math.round(ms*1000));
    depth.push(d.depth);probes.push(d.probeHits||0);searchScores.push(d.score??null);
    p=advance(p,d.move);
  }
  return {opening:opening.id,seat,opponent:spec.opponents[j],seed,moves,nodes,depth,times,probes,searchScores,
    status,last:text(p),wdl:!status?null:status>2?0:p.side===seat?-1:1};
}
const completed=new Set();
if(existsSync(out))for(const line of readFileSync(out,'utf8').trim().split('\n').filter(Boolean)) {
  const row=JSON.parse(line);
  if(row.revision!==spec.revision||row.spec!==spec.token)throw Error('Checkpoint mismatch');
  completed.add(row.pair);
}
let n=0;
for(const opening of openings.slice(0,spec.count))for(let j=0;j<opponents.length;j++) {
  const pair=opening.id+'-'+j;
  if(completed.has(pair))continue;
  const games=[match(opening,0,j),match(opening,1,j)];
  appendFileSync(out,JSON.stringify({revision:spec.revision,spec:spec.token,pair,games})+'\n');
  if(++n%16===0)console.log(file,n,'new pairs',((performance.now()-started)/1000).toFixed(1),'s');
}
const usage=process.cpuUsage(cpu);
const timing={node:process.version,pairs:n,elapsed:(performance.now()-started)/1000,buildMs,
  cpuSeconds:(usage.user+usage.system)/1e6,peakRssKiB:process.resourceUsage().maxRSS};
if(n)appendFileSync(join(dir,file+'-timing.jsonl'),JSON.stringify(timing)+'\n');
console.log(file,timing);
