// Empty-board matches. Load two verified OP01 artifacts at most, never query a teacher.
import {readFileSync,existsSync,appendFileSync} from 'node:fs';
import {join} from 'node:path';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
import {turns,position,result,play,to,victim,text} from '../website/rules.mjs';
import {createEngine,LEVELS} from '../website/search.mjs';
import {player} from '../website/master.mjs';
import {practical} from '../agents/practical.mjs';
import {unpack} from '../agents/compact.mjs';
import {weights} from '../website/parameters.mjs';
import {readOpening} from '../agents/opening.mjs';

const [dir,arg,howMany,token]=process.argv.slice(2);
const config=JSON.parse(readFileSync('configs/opening-study.json')),n=Number(arg),count=Number(howMany);
assert.ok(config.variants.includes(n)&&count>0&&count<=config.groups&&/^[a-f0-9]{64}$/.test(token));
const path=join(dir,'opening-play-'+n+'.jsonl'),timing=join(dir,'opening-times-'+n+'.jsonl');
const prior=existsSync(path)?readFileSync(path,'utf8').trim().split('\n').filter(Boolean).map(s=>JSON.parse(s)):[];
const restart=prior.length;
assert.ok(restart<=count&&prior.every((v,i)=>v.token===token&&v.group===i&&v.games.length===4));
const started=performance.now();
const sha=b=>createHash('sha256').update(b).digest('hex');
const policies=[];
if(n) {
  const traces=JSON.parse(readFileSync('docs/research/campaign/opening.json'));
  for(const seat of [0,1]) {
    const bytes=readFileSync(join(dir,'opening-'+n+'-'+seat+'.op1'));
    const record=traces['verified-'+n].seats[seat];
    assert.equal(record.trace,traces['opening-js-'+n].policy[seat].trace);
    assert.equal(sha(bytes),record.sha256);
    policies.push(await readOpening(bytes,record.sha256));
  }
}
const setupMs=performance.now()-started;
const hero=player(Infinity),rival=player(Infinity),classic=createEngine(),scorer=unpack(weights);
const cache=new Map();
function rot(x,s) {return x===31?31:8*(s&8?2-(x>>3):(x>>3))+(((s&4?-x:x)+2*(s&3))&7);}
const map=Array.from({length:16},(_,s)=>Array.from({length:24},(_,i)=>rot(i,s)));
function image(a,op) {
  let bits=0;
  for(let f=a;f;f&=f-1)bits|=1<<op[31-Math.clz32(f&-f)];
  return bits;
}
function opponent(p,kind,index,die) {
  if(index>=config.openingPly)return kind===1?rival.choose(p):classic.choose(p,{q:0,nodes:20000,reduce:1});
  assert.equal(p.quiet,0);
  const op=map[die()%16],q=position(image(p.a,op),image(p.b,op),p.h,p.k,p.side);
  const nodes=kind===1?12000+die()%88001:3000+die()%15001;
  // No persistent scores or history across decisions. Reuse the common engine
  // for the classical side. Variable neural budgets are independent per call.
  let decision;
  if(kind===1) {
    if(cache.size>=4)cache.delete(cache.keys().next().value);
    if(!cache.has(nodes))cache.set(nodes,practical({...LEVELS.master,scorer,ms:Infinity,nodes,reduce:1},null,35));
    decision=cache.get(nodes)(q);
  } else decision=classic.choose(q,{q:0,nodes,reduce:1});
  const m=decision.move;
  assert.ok((m&31)===31&&decision.nodes<=nodes);
  return {...decision,move:31+(op.indexOf(to(m))<<5)+((victim(m)===31?31:op.indexOf(victim(m)))<<10)};
}
function match(group,kind,seat) {
  const seed=config.seed+group*100003+kind*7919;
  let x=seed;
  function die() {x^=x<<13;x^=x>>>17;x^=x<<5;return x>>>0;}
  let p=position();
  const moves=[],times=[],nodes=[],depth=[],probes=[],searchScores=[];
  while(!result(p)&&moves.length<config.cap) {
    const start=performance.now(),us=seat===p.side;
    let r;
    if(us) {
      const m=n?policies[seat].choose(p):null;
      assert.equal(m!=null,!!n&&moves.length<2*n+1-seat);
      r=m==null?hero.choose(p):{move:m,nodes:1,depth:0,probeHits:1,score:null};
    } else r=opponent(p,kind,moves.length,die);
    times.push(Math.round(1000*(performance.now()-start)));
    assert.ok(r.nodes>0&&r.nodes<=120000&&turns(p).includes(r.move));
    nodes.push(r.nodes);depth.push(r.depth);probes.push(r.probeHits||0);searchScores.push(r.score);
    moves.push(r.move);
    p=play(p,r.move);
  }
  const status=result(p);
  return {seat,opponent:config.opponents[kind],seed,moves,times,nodes,depth,probes,searchScores,
     status,wdl:!status?null:status>2?0:p.side===seat?-1:1,last:text(p)};
}
for(let group=restart;group<count;group++) {
  const games=[];
  for(const kind of [0,1])for(const seat of [0,1])games.push(match(group,kind,seat));
  appendFileSync(path,JSON.stringify({token,group,games})+'\n');
  console.log(n,group,games.map(g=>g.wdl),Math.round((performance.now()-started)/1000));
}
if(restart<count)appendFileSync(timing,JSON.stringify({token,n,restart,count,node:process.version,setupMs,
  elapsed:(performance.now()-started)/1000,cpuSeconds:Object.values(process.cpuUsage()).reduce((a,b)=>a+b)/1e6,
  peakRssKiB:process.resourceUsage().maxRSS})+'\n');
