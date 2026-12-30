// Exhaustive end-to-end comparison to both native programs' actual certificate.
// Enumerate masks and image tuples directly instead of using the solver's colex addressing.
import {readFileSync,writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
import {solveThree} from '../agents/three.mjs';
import {solveFour,graphMoves} from '../agents/four.mjs';
import {pop,position,turns,parse,ALL} from '../website/rules.mjs';
const dir=process.argv[2],data=join(dir,'closed-3');
const receipt=JSON.parse(readFileSync(join(dir,'closed-3.json')));
const sha=b=>createHash('sha256').update(b).digest('hex');
const source=readFileSync('agents/four.mjs');
const start=performance.now(),three=solveThree(),before=performance.now(),db=solveFour(three);
const record={sha256:sha(source),node:process.version,sourceBytes:source.length,ms33:before-start,
              msNext:performance.now()-before,memory:process.memoryUsage(),groups:{}};
assert.throws(()=>db.lookup(7,7));
assert.throws(()=>db.lookup(7,120.7));
assert.throws(()=>db.lookup(7,120+2**32));
assert.throws(()=>db.lookup(3,120));
assert.throws(()=>graphMoves(db,parse('start')));
assert.equal(db.lookup(0x112,0xc4),26);
const sets={3:[],4:[]};
for(let m=1;m<=ALL;m++) {
  const count=pop(m);
  if(count!==3&&count!==4)continue;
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
for(const s of ['33','34','43','44']) {
  const val=readFileSync(join(data,s+'.rank')),pol=readFileSync(join(data,s+'.pick'));
  assert.equal(sha(val),receipt.files[s].rank.sha256);
  assert.equal(sha(pol),receipt.files[s].pick.sha256);
  let i=0,edges=0,images=0,longest=null;
  const stamp=performance.now();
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
      const correct=turns(p);
      if(actions.length!==correct.length||actions.some(({move},j)=>move!==correct[j]))throw Error('Legal set');
      if(!longest||expected>longest.rank)longest={rank:expected,a,b};
      for(let k=0;k<16;k++) {
        const v=db.lookup(x[k],y[k]);
        if(v!==expected)throw Error('Image inconsistency '+[s,a,b,k,i,expected,v]);
        images++;
      }
      edges+=actions.length;
      i++;
    }
  }
  const ref=receipt.checker.report.find(group=>group.sector===s);
  assert.equal(i,ref.classes);assert.equal(edges,ref.turns);
  console.log(s,record.groups[s]={i,edges,images,longest,seconds:(performance.now()-stamp)/1000});
}
record.seconds=(performance.now()-start)/1000;
record.cpu=Object.values(process.cpuUsage()).reduce((a,b)=>a+b)/1e6;
record.peakRssKiB=process.resourceUsage().maxRSS;
console.log(record.ms33,record.msNext,record.seconds,record.peakRssKiB);
writeFileSync(join(dir,'four-browser.json'),JSON.stringify(record));
