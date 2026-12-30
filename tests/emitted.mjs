// Compare every *shipped* graph action, including ties and sacrificial replies,
// to an independent native forward traversal. Pin the exact release, then add
// an export list at load time. No deployed operation or dependency is rewritten.
import {registerHooks} from 'node:module';
import {pathToFileURL} from 'node:url';
import {join,resolve} from 'node:path';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';

const level=Number(process.argv[2]);
assert.ok([1,6].includes(level));
const manifest=JSON.parse(readFileSync('docs/research/campaign/public-five.json')).manifest;
assert.equal(manifest.commit,'e8dcaf5253442718b813e82a05c0871a2898c049');
const base=resolve('build/site/builds',manifest.version,'public');
function emitted(name) {
  const file=manifest.names[name],path=join(base,file),src=readFileSync(path);
  const sha=createHash('sha256').update(src).digest('hex');
  assert.equal(sha,manifest.files[file].sha256);
  return {url:pathToFileURL(path).href,src,sha};
}
const worker=emitted('worker.mjs'),rules=emitted('rules.mjs');
const inspected=new Set();
const hooks=registerHooks({load(url,ctx,regular) {
  if(url===worker.url||url===rules.url) {
    inspected.add(url);
    const source=url===worker.url?Buffer.concat([worker.src,
      Buffer.from('\nexport {Ot as three,Ae as four,pe as five,ve as evaluate,xe as settle,he as fly,ke as shield};\n')]):rules.src;
    return {source,format:'module',shortCircuit:true};
  }
  return regular(url,ctx);
}});
globalThis.self={};
const {three,four,five,evaluate,settle,fly,shield}=await import(worker.url);
hooks.deregister();
assert.equal(inspected.size,2);
assert.equal(typeof self.onmessage,'function');
const started=performance.now(),db3=three(),db=five(four(db3)),guard=shield(db3);
const receipts=JSON.parse(readFileSync('docs/research/campaign/native-five.json'))['closed-6'];
const groups=receipts.checker.report.filter(g=>g.sector&&(level===6||g.sector==='33'));
let roots=0,edges=0,total=0,guardChecks=0,alternate=0,changed=0,terminals=0;
let remaining=Buffer.alloc(0);
let idx=0,group=groups[idx],done=0,turns=0,blocked=0;
const signed=x=>x<128?x:x-256;
const pop=x=>{let k=0;for(;x;x&=x-1)k++;return k;};
for await(const chunk of process.stdin) {
  total+=chunk.length;
  const bytes=remaining.length?Buffer.concat([remaining,chunk]):chunk;
  let i=0;
  while(i+9<=bytes.length) {
    const count=bytes[i+7],best=bytes[i+8],expected=signed(bytes[i+6]);
    if(i+9+count*3>bytes.length)break;
    const a=bytes.readUIntLE(i,3),b=bytes.readUIntLE(i+3,3);
    if(!group||10*pop(a)+pop(b)!==Number(group.sector))throw Error('Sector/order mismatch');
    i+=9;
    const p={a,b,h:0,k:0,side:roots%2,past:[],quiet:0};
    const {rank,actions}=evaluate(db,p);
    if(rank!==expected||actions.length!==count)throw Error('Graph mismatch '+[a,b,rank,expected]);
    let first=255,proposed=0;
    for(let k=0;k<count;k++) {
      const m=bytes[i]+bytes[i+1]*256,r=signed(bytes[i+2]);
      if(actions[k].move!==m||actions[k].rank!==r)throw Error('Wrong emitted action '+[a,b,k,m,r]);
      if(r===expected&&first===255)first=k;
      if(r!==expected)proposed=k;
      i+=3;
    }
    if(first!==best)throw Error('Ordinal mismatch '+[a,b,first,best]);
    if(!count) {
      if(rank!==-1)throw Error('Nonloss blockade');
      terminals++;blocked++;
    } else {
      const candidate=actions[proposed],want=candidate.rank===rank?candidate.move:actions[best].move;
      const settled=settle(db,p,rank,actions,candidate.move);
      if(settled.match!==Math.sign(rank)||settled.move!==want||settled.changedRank)
        throw Error('Wrong fresh match decision '+[a,b]);
      if(candidate.rank!==rank)changed++;
      if(count>1&&actions[count-1].rank===rank) {
        const last=actions[count-1].move;
        if(settle(db,p,rank,actions,last).move!==last)throw Error('Lost equal-rank tie');
        alternate++;
      }
      if(group.sector==='33') {
        const quick=fly(db3,p);
        if(quick.graph!==rank||quick.move!==actions[best].move||Math.sign(quick.score)!==Math.sign(rank))
          throw Error('3v3 fast path mismatch');
      }
      if(roots%997===0) {
        const output=guard(p,{move:candidate.move});
        if(output.graph!==rank||output.match!==settled.match||output.move!==want)
          throw Error('Guard integration mismatch');
        guardChecks++;
      }
    }
    roots++;edges+=count;done++;turns+=count;
    if(done===group.classes) {
      assert.equal(turns,group.turns);assert.equal(blocked,group.terminal);
      console.error(group.sector,done,turns,Math.round((performance.now()-started)/1000));
      done=turns=blocked=0;
      group=groups[++idx];
    }
  }
  remaining=bytes.subarray(i);
}
assert.equal(remaining.length,0);
assert.equal(idx,groups.length);
assert.equal(total,9*roots+3*edges);
assert.equal(roots,level===1?169626:61612215);
assert.equal(edges,level===1?9304570:679335526);
console.log(JSON.stringify({commit:manifest.commit,node:process.version,worker:worker.sha,rules:rules.sha,
  roots,edges,total,terminals,guardChecks,alternate,changed,level,
  peakRssKiB:process.resourceUsage().maxRSS,elapsed:(performance.now()-started)/1000,
  cpuSeconds:Object.values(process.cpuUsage()).reduce((a,b)=>a+b)/1e6}));
