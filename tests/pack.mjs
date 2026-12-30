// Byte and decision parity between the two independent INT8 implementations.
// With no external directory, only the approved release module is loaded.
import {strict as assert} from 'node:assert';
import {readFileSync} from 'node:fs';
import {join} from 'node:path';
import {createHash} from 'node:crypto';
import {unpack} from '../agents/compact.mjs';
import {decode} from '../agents/value.mjs';
import {position,result,turns,advance,parse} from '../website/rules.mjs';
import {weights} from '../website/parameters.mjs';
import {player} from '../website/master.mjs';
import {solveThree} from '../agents/three.mjs';
import {shield} from '../agents/guard.mjs';
import {practical} from '../agents/practical.mjs';

const dir=process.argv[2],data=JSON.parse(readFileSync('configs/release-model.json'));
const {hashes}=JSON.parse(readFileSync('configs/contenders.json'));
const networks=dir?['linear','a12','g12']:weights?[data.candidate.split('-')[0]]:[];
const boards=[];
let seed=41381;
for(let g=0;g<400;g++) {
  let p=position();
  for(let i=0;i<110&&!result(p);i++) {
    boards.push(p);
    const ms=turns(p);
    seed=Math.imul(seed,1664525)+1013904223>>>0;
    p=advance(p,ms[seed%ms.length]);
  }
}
assert.throws(()=>unpack(''));
assert.throws(()=>unpack('ffff'));
for(const name of networks) {
  const b=dir?readFileSync(join(dir,name+'-8.bin')):Buffer.from(weights,'base64');
  const hash=createHash('sha256').update(b).digest('hex');
  assert.equal(hash,hashes[name]);
  const check=decode(b).value;
  const score=unpack(b.toString('base64'));
  for(const {a,b,h,k} of boards)assert.equal(score(a,b,h,k),check(a,b,h,k));
  for (const index of [0,4,5,6,8,10]) {
    const bad=Buffer.from(b);
    bad[index]^=1;
    assert.throws(()=>unpack(bad.toString('base64')));
  }
  console.log(name,boards.length,'identical static evaluations');
}
if(!dir) {
  const candidate=player(Infinity);
  const db=solveThree(),check=shield(db);
  const reference=practical({nodes:120000,q:0,maxDepth:16,reduce:1,
    scorer:weights?decode(Buffer.from(weights,'base64')).value:null},db,weights?35:0);
  const sample=[...Array.from({length:18},(_,i)=>boards[(i*1009)%boards.length]),
    parse('000007/000038/00/w'),parse('000013/080c80/00/w'),parse('000311/0000aa/00/w')];
  for(const p of sample) {
    const x=check(p,reference(p)),y=candidate.choose(p);
    for(const k of ['move','score','depth','nodes','leaves','probeHits','graph'])assert.equal(x[k],y[k],k);
  }
  console.log('Fixed-budget full decisions matched',sample.length);
}
