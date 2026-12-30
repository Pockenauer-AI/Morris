import {decode} from '../agents/value.mjs';
import {model} from '../training/infer.mjs';
import {parse,advance,turns} from '../website/rules.mjs';
import {readFileSync} from 'node:fs';
import {join} from 'node:path';
import assert from 'node:assert/strict';
const dir=process.argv[2];
const read=file=>readFileSync(join(dir,file));
const boards=[];
for(const {pos} of JSON.parse(read('dev-roots.json'))) {
  const p=parse(pos);
  boards.push(p);
  for(const m of turns(p))boards.push(advance(p,m));
}
// Independent slow unpacker lifts 4-bit streams into the existing generic byte decoder.
function expand(b) {
  const n=b[5],out=[...b.slice(0,8+2*n)];
  out[4]=8;
  let ptr=out.length;
  for(let l=1;l<n;l++) {
    const d=b.readUInt16LE(6+2*l),h=b.readUInt16LE(8+2*l);
    out.push(...b.slice(ptr,ptr+4*h));ptr+=4*h;
    for(let i=0;i<d*h/2;i++) {
      const t=b[ptr++];
      out.push((t%16+8)%16-8,(Math.floor(t/16)+8)%16-8);
    }
    out.push(...b.slice(ptr,ptr+4*h));ptr+=4*h;
  }
  assert.equal(ptr,b.length);
  return Buffer.from(out);
}
const extra=process.argv.includes('--extended');
for(const name of extra?['g8','g12','g24','s12','s24']:['linear','v24','a12','a24'])for(const tail of extra?['-8']:['-8','-4','c-4']) {
  const b=read(name+tail+'.bin'),base=model(b[4]===4?expand(b):b),fast=decode(b),fixed=decode(b,true);
  assert.throws(()=>decode(b.slice(0,-1)));
  assert.throws(()=>decode(Buffer.concat([b,Buffer.of(0)])));
  const corrupt=Buffer.from(b);corrupt[6]=1;
  assert.throws(()=>decode(corrupt));
  let changed=0,delta=0;
  for(const {a,b,h,k} of boards) {
    const expected=base.value(a,b,h,k),actual=fast.value(a,b,h,k),integer=fixed.value(a,b,h,k);
    assert.equal(actual,expected);
    delta=Math.max(delta,Math.abs(integer-expected));changed+=+(integer!==expected);
  }
  console.log(name+tail,boards.length,'matches',changed,'integer differences',delta,'max',fast.allocated,'working bytes');
}
