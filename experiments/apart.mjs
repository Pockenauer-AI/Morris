// Blind second panel. No labels are requested until all decision files close.
import {join} from 'node:path';
import {readFileSync,appendFileSync,existsSync} from 'node:fs';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
import {parse,turns,pop} from '../website/rules.mjs';
import {solveThree} from '../agents/three.mjs';
import {decode} from '../agents/value.mjs';
import {practical} from '../agents/practical.mjs';
import {player} from '../website/master.mjs';

const [dir,id,hash,token]=process.argv.slice(2);
const source=readFileSync(join(dir,'apart-blind.json'));
const sha=b=>createHash('sha256').update(b).digest('hex');
assert.equal(sha(source),hash);
const boards=JSON.parse(source);
const plan=JSON.parse(readFileSync('configs/separation.json'));
const freeze=JSON.parse(readFileSync('configs/contenders.json'));
assert.deepEqual(plan.contenders,freeze.candidates);
assert.ok(plan.contenders.includes(id));
assert.equal(boards.length,1200);
assert.ok(boards.every(b=>typeof b==='string'));
assert.equal(plan.nodes,120000);
const clock=performance.now();
let pick;
if(id==='g12-trap') {
  pick=player(Infinity).choose;
} else {
  const net=id.split('-')[0];
  let scorer=null;
  if(net!=='classic') {
    const bytes=readFileSync(join(dir,net+'-8.bin'));
    assert.equal(sha(bytes),freeze.hashes[net]);
    scorer=decode(bytes).value;
  }
  pick=practical({nodes:plan.nodes,maxDepth:16,q:0,reduce:1,scorer},solveThree(),scorer?35:0);
}
const initMs=performance.now()-clock;
const path=join(dir,'apart-'+id+'.jsonl');
let offset=0;
if(existsSync(path))for(const line of readFileSync(path,'utf8').trim().split('\n')) {
  const chunk=JSON.parse(line);
  assert.equal(chunk.token,token);assert.equal(offset,chunk.offset);
  offset+=chunk.actions.length;
}
for(let i=offset;i<boards.length;i+=40) {
  const cpu=process.cpuUsage(),start=performance.now(),actions=[];
  for(const s of boards.slice(i,i+40)) {
    const p=parse(s);
    assert.ok(p.h||p.k||Math.max(pop(p.a),pop(p.b))>5);
    const t=performance.now(),d=pick(p),us=Math.round(1000*(performance.now()-t));
    assert.ok(turns(p).includes(d.move)&&d.nodes>0&&d.nodes<=plan.nodes&&us<15000000);
    actions.push([d.move,d.nodes,d.depth,us]);
  }
  const elapsed=(performance.now()-start)/1000,total=process.cpuUsage(cpu);
  appendFileSync(path,JSON.stringify({offset:i,actions,token,initMs,node:process.version,
    cpuSeconds:(total.user+total.system)/1e6,elapsed,peakRssKiB:process.resourceUsage().maxRSS})+'\n');
  if(i%400===0||i+40===boards.length)console.log(id,i+40,Math.round((performance.now()-clock)/1000));
}
