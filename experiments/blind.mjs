// Frozen standalone decision process. Input rows contain a position string only.
import {join} from 'node:path';
import {readFileSync,appendFileSync,existsSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {parse,turns} from '../website/rules.mjs';
import {solveThree} from '../agents/three.mjs';
import {decode} from '../agents/value.mjs';
import {practical} from '../agents/practical.mjs';
import {vector} from '../training/features.mjs';

const [dir,file]=process.argv.slice(2);
if(!/^(blind|rehearse)-[a-z0-9-]+$/.test(file))throw Error('Study identifier');
const read=f=>readFileSync(join(dir,f)),hash=b=>createHash('sha256').update(b).digest('hex');
const spec=JSON.parse(read(file+'-spec.json'));
const bytes=read(spec.split+'-blind.json');
if(hash(bytes)!==spec.boardsHash)throw Error('Wrong inputs');
const inputs=JSON.parse(bytes);
if(inputs.length!==spec.boards || !inputs.every(k=>typeof k==='string'))throw Error('Unexpected labels');
const start=performance.now();
const {model,reduce,amount,aspiration}=spec.tuning;
let net=null;
if(model!=='classic') {
  const b=read(model+'-8.bin');
  if(hash(b)!==spec.hashes[model])throw Error('Unapproved weight');
  net=decode(b);
}
const opts={nodes:spec.nodes,maxDepth:16,q:0,reduce,aspiration,scorer:net?.value};
const db=spec.exact?solveThree():null;
const decide=practical(opts,db,amount);
const initMs=performance.now()-start;
const path=join(dir,file+'-answers.jsonl');
const previous=existsSync(path)?readFileSync(path,'utf8').trim().split('\n').filter(Boolean).map(JSON.parse):[];
let offset=0;
for(const item of previous) {
  if(item.offset!==offset||item.token!==spec.token||!item.rows.length)throw Error('Checkpoint mismatch');
  offset+=item.rows.length;
}
const scratch=net?new Float32Array(net.dims[0]):null;
let b=0;
for(let i=offset;i<inputs.length;i+=48) {
  const cpu=process.cpuUsage(),clock=performance.now(),rows=[];
  for(const name of inputs.slice(i,i+48)) {
    const p=parse(name);
    let pred=null;
    if(net) {
      const z=net.infer(vector(p.a,p.b,p.h,p.k,scratch));
      pred=z.indexOf(Math.max(...z))-1;
    }
    const before=performance.now(),r=decide(p);
    const micros=Math.round(1000*(performance.now()-before));
    if(r.nodes>spec.nodes||!turns(p).includes(r.move)||micros>15000000)throw Error('Invalid decision');
    rows.push([r.move,r.score,r.nodes,r.depth,r.probeHits,r.leaves,micros,pred]);
  }
  const elapsed=(performance.now()-clock)/1000,usage=process.cpuUsage(cpu);
  const piece={offset:i,token:spec.token,rows,elapsed,initMs,cpu:(usage.user+usage.system)/1e6,
               peakRssKiB:process.resourceUsage().maxRSS,node:process.version};
  appendFileSync(path,JSON.stringify(piece)+'\n');
  if(++b%10===0||i+rows.length===inputs.length)console.log(file,i+rows.length,'/',inputs.length);
}
