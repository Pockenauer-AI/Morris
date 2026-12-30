// Recompute both seats of a changed pair from its opening, including all RNG
// draws. Rivals implement the frozen arena.mjs and confirm.mjs controls.
import {readFileSync,writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
import {player} from '../website/master.mjs';
import {turns,replay,play,result,text} from '../website/rules.mjs';
import {createEngine,features} from '../website/search.mjs';
import {practical} from '../agents/practical.mjs';
import {solveThree} from '../agents/three.mjs';
import {decode} from '../agents/value.mjs';

const [dir,file]=process.argv.slice(2);
assert.match(file,/^final-five-(g12|confirm-(classic-reduce|a12-trap|linear-trap))$/);
const start=performance.now();
const read=f=>readFileSync(join(dir,f)),sha=b=>createHash('sha256').update(b).digest('hex');
const spec=JSON.parse(read(file+'-spec.json'));
const openings=read(spec.split+'-openings.json');
assert.equal(sha(openings),spec.digest);
const panel=JSON.parse(openings);
const picker=createEngine(),me=player(Infinity),f=new Int32Array(28);
function traps(a,b,h,k) {
  features(a,b,h,k,f);
  const score=i=>133*f[i]+8*f[i+1]+13*f[i+2]+12*f[i+3]+7*f[i+4]-13*f[i+5]+
    6*f[i+6]+6*f[i+7]+20*f[i+8]+44*f[i+9]+6*f[i+11]+72*f[i+13];
  return score(0)-score(14)+(f[8]?92:0)-(f[22]?30:0);
}
function opponent(id) {
  if(id==='control-search-1700')return p=>picker.choose(p,{nodes:1700,q:0});
  if(id==='control-search-8500-lapse-10')return (p,r)=>{
    if(r()>=.10)return picker.choose(p,{nodes:8500,q:0});
    const options=turns(p);
    return {move:options[Math.floor(r()*options.length)],nodes:1,depth:0};
  };
  if(id==='positional-traps')return p=>picker.choose(p,{nodes:4800,q:1,scorer:traps});
  assert.ok(['classic-reduce','linear-trap','a12-trap'].includes(id));
  const tag=id.split('-')[0];
  let scorer=null;
  if(tag!=='classic') {
    const b=read(tag+'-8.bin');
    assert.equal(sha(b),spec.hashes[tag]);
    scorer=decode(b).value;
  }
  return practical({scorer,nodes:spec.nodes,maxDepth:16,q:0,reduce:1},solveThree(),scorer?35:0);
}
const opponents=spec.opponents.map(opponent);
function playGame(i,j,seat) {
  const opening=panel[i],opponent=spec.opponents[j],seed=spec.seed*104729+i*15401+j*7901;
  let x=seed|0;
  assert.ok(x);
  const r=()=>{x^=x<<13;x^=x>>>17;x^=x<<5;return (x>>>0)/4294967296;};
  let p=replay('start',opening.prefix).at(-1);
  assert.equal(text(p),opening.pos);
  const moves=[],times=[],nodes=[],depth=[],probes=[],searchScores=[];
  while(!result(p)&&moves.length+opening.prefix.length<spec.maxPlies) {
    const t=performance.now(),d=p.side===seat?me.choose(p):opponents[j](p,r);
    const ms=performance.now()-t;
    assert.ok(ms<=15000&&d.nodes>0&&d.nodes<=spec.nodes);
    moves.push(d.move);nodes.push(d.nodes);times.push(Math.round(ms*1000));
    depth.push(d.depth);probes.push(d.probeHits||0);searchScores.push(d.score??null);
    p=play(p,d.move);
  }
  const status=result(p);
  assert.ok(status);
  return {opening:i,seat,opponent,seed,moves,nodes,depth,times,probes,searchScores,
    status,last:text(p),wdl:status>2?0:p.side===seat?-1:1};
}
const rows=[];
for(const [i,j] of spec.affected) {
  const games=[playGame(i,j,0),playGame(i,j,1)];
  console.log(file,i,j,games.map(g=>g.wdl));
  rows.push({pair:i+'-'+j,games});
}
const timing={node:process.version,pairs:rows.length,elapsed:(performance.now()-start)/1000,
  cpuSeconds:Object.values(process.cpuUsage()).reduce((a,b)=>a+b)/1e6,peakRssKiB:process.resourceUsage().maxRSS};
writeFileSync(join(dir,file+'-played.json'),JSON.stringify({rows,timing}));
