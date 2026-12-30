// Frozen comparison. The only change within the 120k player is the root bonus.
import {join} from 'node:path';
import {readFileSync,existsSync,appendFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
import {player} from '../website/master.mjs';
import {position,play,turns,result,text} from '../website/rules.mjs';
import {LEVELS} from '../website/search.mjs';
import {solveThree} from '../agents/three.mjs';
import {shield} from '../agents/guard.mjs';
import {weights} from '../website/parameters.mjs';
import {unpack} from '../agents/compact.mjs';
import {practical} from '../agents/practical.mjs';

const [dir,file,size]=process.argv.slice(2);
assert.match(file,/^final-preference-(direct|on|off)$/);
const read=name=>readFileSync(join(dir,name));
const sha=b=>createHash('sha256').update(b).digest('hex');
const spec=JSON.parse(read(file+'-spec.json'));
const raw=read('preference-openings.json');
assert.equal(sha(raw),spec.digest);
const openings=JSON.parse(raw);
const opponent=spec.opponents[0];
assert.ok([1,spec.count].includes(Number(size)));
assert.equal(sha(Buffer.from(weights,'base64')),spec.g12);
const clock=performance.now(),used=process.cpuUsage();
function custom(nodes,amount) {
  let solved;
  const db={lookup(a,b){return (solved??=solveThree()).lookup(a,b);}};
  const check=shield(db);
  const decide=practical({...LEVELS.master,scorer:unpack(weights),ms:Infinity,nodes,reduce:1},db,amount);
  return p=>check(p,decide(p));
}
const self=spec.variant==='off'?custom(spec.nodes,0):player(Infinity).choose;
const other=spec.variant==='direct'?custom(spec.nodes,0):custom(spec.small,35);
const buildMs=performance.now()-clock;
function match(opening,seat) {
  let p=position();
  for(const m of opening.prefix)p=play(p,m);
  const seed=spec.seed*104729+opening.id*15401;
  assert.equal(text(p),opening.pos);
  const moves=[],times=[],nodes=[],depth=[],probes=[],searchScores=[];
  while(!result(p)&&moves.length+opening.prefix.length<spec.maxPlies) {
    const start=performance.now();
    const r=p.side===seat?self(p):other(p);
    const ms=performance.now()-start;
    const budget=p.side===seat||spec.variant==='direct'?spec.nodes:spec.small;
    assert.ok(ms<=15000&&r.nodes>0&&r.nodes<=budget&&turns(p).includes(r.move));
    moves.push(r.move);times.push(Math.round(ms*1000));nodes.push(r.nodes);
    depth.push(r.depth);probes.push(r.probeHits||0);searchScores.push(r.score);
    p=play(p,r.move);
  }
  const status=result(p);
  return {opening:opening.id,seat,opponent,seed,moves,nodes,depth,times,probes,searchScores,
          status,last:text(p),wdl:!status?null:status>2?0:p.side===seat?-1:1};
}
const path=join(dir,file+'-games.jsonl'),done=new Set();
if(existsSync(path))for(const row of readFileSync(path,'utf8').trim().split('\n').map(JSON.parse)){
  assert.equal(row.spec,spec.token);assert.equal(row.revision,spec.revision);
  done.add(row.pair);
}
let n=0;
for(const opening of openings.slice(0,Number(size))) {
  const pair=opening.id+'-0';
  if(done.has(pair))continue;
  const games=[match(opening,0),match(opening,1)];
  appendFileSync(path,JSON.stringify({revision:spec.revision,spec:spec.token,pair,games})+'\n');
  if(++n%8===0)console.log(file,n,'new pairs',((performance.now()-clock)/1000).toFixed(1),'s');
}
const usage=process.cpuUsage(used);
const timing={node:process.version,pairs:n,elapsed:(performance.now()-clock)/1000,buildMs,
              cpuSeconds:(usage.user+usage.system)/1e6,peakRssKiB:process.resourceUsage().maxRSS};
if(n)appendFileSync(join(dir,file+'-timing.jsonl'),JSON.stringify(timing)+'\n');
console.log(file,timing);
