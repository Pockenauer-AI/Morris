// Check the compressed in-memory reconstructor against a native solution and an
// independent M1 forward checker. One sector per process, no teacher reads.
import assert from 'node:assert/strict';
import {readFileSync,writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {createHash} from 'node:crypto';
import {ALL,pop,position,turns,text,notation} from '../website/rules.mjs';
import {solveFour,graphMoves} from '../agents/four.mjs';
import {solveFive} from '../agents/five.mjs';

const [dir,s]=process.argv.slice(2);
assert.ok(['35','53','45','54','55'].includes(s));
const source=readFileSync('agents/five.mjs');
const sha=b=>createHash('sha256').update(b).digest('hex');
const name=s.includes('3')?'closed-4':'closed-6';
const report=JSON.parse(readFileSync(join(dir,name+'.json')));
const load=k=>{
  const b=readFileSync(join(dir,name,s+'.'+k));
  assert.equal(sha(b),report.files[s][k].sha256);
  return b;
};
const val=load('rank'),pol=load('pick');
const ref=report.checker.report.find(group=>group.sector===s);
const start=performance.now(),db=solveFive(solveFour()),ready=performance.now();
assert.throws(()=>db.lookup(0,7));
assert.throws(()=>db.lookup(63,448));
assert.throws(()=>db.lookup(31,992+2**32));
assert.throws(()=>db.lookup(7,248.25));
assert.throws(()=>db.lookup(7,31));
assert.equal(db.lookup(31,992),0);
assert.equal(db.count,44566);
const initialized=performance.now();
const sets={3:[],4:[],5:[]};
for(let m=1;m<=ALL;m++) {
  const count=pop(m);
  if(count!==Number(s[0])&&count!==Number(s[1]))continue;
  const images=[];
  for(const flip of [false,true])for(const reflection of [false,true])
    for(const rotation of [0,2,4,6]) {
      let x=0;
      for(let j=0;j<24;j++)if(m&(1<<j)) {
        const ring=Math.floor(j/8);
        const point=flip?2-ring:ring;
        x|=1<<(8*point+((rotation+(reflection?24-j:j))%8));
      }
      images.push(x);
    }
  sets[count].push(images);
}
let i=0,images=0,edges=0,blocked=0,longest=null,loss=null;
for(const x of sets[s[0]]) {
  if(Math.min(...x)!==x[0])continue;
  const fixes=x.map((m,i)=>m===x[0]?i:-1).filter(k=>k>=0);
  for(const y of sets[s[1]]) {
    const a=x[0],b=y[0];
    if((a&b)||fixes.some(k=>y[k]<b))continue;
    const p=position(a,b,0,0,0),expected=val.readInt8(i);
    const {rank,actions}=graphMoves(db,p);
    if(rank!==expected)throw Error('Wrong rank '+[s,a,b,i,expected,rank]);
    const choice=actions.findIndex(m=>m.rank===rank);
    if((choice<0?255:choice)!==pol[i]||(!actions.length)!==(rank===-1))
      throw Error('Wrong policy '+[s,a,b,i,choice,pol[i]]);
    const legal=turns(p);
    if(actions.length!==legal.length||actions.some(({move},j)=>move!==legal[j]))throw Error('Legal set');
    // Rank ordering from scratch, including max-length losses and all drawing turns.
    const quality=v=>v<0?-256-v:v>0?256-v:0;
    for(const q of actions)if(quality(q.rank)>quality(rank))throw Error('Better action '+[s,a,b,i,q.rank]);
    if(rank>0&&(!longest||rank>longest.rank))longest={rank,board:text(p),move:notation(legal[choice])};
    if(rank<-1&&(!loss||rank<loss.rank))loss={rank,board:text(p),move:notation(legal[choice])};
    for(let k=0;k<16;k++) {
      if(db.lookup(x[k],y[k])!==rank)throw Error('Image inconsistency '+[s,a,b,k,i,expected]);
      images++;
    }
    blocked+=Number(!legal.length);
    edges+=actions.length;
    i++;
    if(i%2000000===0)console.log(s,i,Math.round((performance.now()-start)/1000));
  }
}
assert.equal(i,ref.classes);assert.equal(edges,ref.turns);assert.equal(blocked,ref.terminal);
assert.equal(images*2,ref.checks);
const record={sha256:sha(source),node:process.version,sourceBytes:source.length,sector:s,
  rank:sha(val),policy:sha(pol),ready:ready-start,extraMs:initialized-ready,
  classes:i,images,edges,blocked,longest,loss,seconds:(performance.now()-start)/1000,
  cpuSeconds:Object.values(process.cpuUsage()).reduce((a,b)=>a+b)/1e6,peakRssKiB:process.resourceUsage().maxRSS};
console.log(record);
writeFileSync(join(dir,'five-'+s+'.json'),JSON.stringify(record));
