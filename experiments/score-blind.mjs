// Only after standalone decisions have been committed to complete checkpoints.
import {readFileSync,writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {aggregate,quantile} from './metrics.mjs';
import {createHash} from 'node:crypto';
const [dir,file]=process.argv.slice(2);
const read=name=>readFileSync(join(dir,name));
const spec=JSON.parse(read(file+'-spec.json'));
const roots=JSON.parse(read(spec.rootFile+'-roots.json')).slice(0,spec.boards);
const boards=JSON.parse(read(spec.split+'-blind.json'));
const log=read(file+'-answers.jsonl');
const blocks=log.toString().trim().split('\n').map(JSON.parse);
let rows=[],cpu=0,seconds=0;
for(const b of blocks) {
  if(b.token!==spec.token||b.offset!==rows.length)throw Error('Invalid block');
  cpu+=b.cpu;seconds+=b.elapsed;rows.push(...b.rows);
}
if(rows.length!==spec.boards || roots.some((r,i)=>r.pos!==boards[i]))throw Error('Wrong data');
const m=aggregate(roots,rows.map(r=>r[0]));
const matrix=[[0,0,0],[0,0,0],[0,0,0]];
if(rows[0][7]!=null)for(let i=0;i<rows.length;i++)matrix[roots[i].w+1][rows[i][7]+1]++;
const total=i=>rows.reduce((s,r)=>s+r[i],0),nodes=total(2);
const report={spec,sha256:createHash('sha256').update(log).digest('hex'),metrics:m,
   value:rows[0][7]==null?null:matrix,
   node:blocks[0].node,initMs:blocks[0].initMs,cpu,seconds,nodes,nps:nodes/seconds,meanDepth:total(3)/rows.length,
   probeHits:total(4),leaves:total(5),fallbacks:rows.filter(r=>!r[3]&&!r[4]).length,
   peakRssKiB:Math.max(...blocks.map(b=>b.peakRssKiB)),
   latencyMs:[.5,.95,.99,1].map(p=>quantile(rows.map(r=>r[6]/1000),p))};
writeFileSync(join(dir,file+'-scores.json'),JSON.stringify(report));
console.log(file,m.all.harm,'errors',m.unique?.safe,'unique',report.latencyMs,'p50/95/99/max');
