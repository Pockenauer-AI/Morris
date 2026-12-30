import {readFileSync} from 'node:fs';
import {join} from 'node:path';
import assert from 'node:assert/strict';
import {model} from '../training/infer.mjs';
import {vector,actionVector,V,P} from '../training/features.mjs';
import {canonical} from '../experiments/symmetry.mjs';
import {parse,turns,play,position,result} from '../website/rules.mjs';
// Three open pairs on a path. Rotating the path changes which line is visited
// last. Both common stones must count even when the middle line arrives last.
for(const a of [0x1b,0xb1])assert.equal(vector(a,0xaa00,0,0,new Float32Array(64))[45],2);
function transform(x,s) {
  let t=0;
  for(let i=0;i<24;i++)if(x&(1<<i)) {
    const r=Math.floor(i/8),u=((s&4?-i:i)+2*(s%4)+24)%8;
    t|=1<<(8*((s&8)?2-r:r)+u);
  }
  return t;
}
let p=position(),seed=442,checked=0;
for(let i=0;i<400;i++){
  const t=canonical(p.a,p.b);
  const a=vector(p.a,p.b,p.h,p.k,new Float32Array(V));
  assert.deepEqual(a,vector(t.a,t.b,p.h,p.k,new Float32Array(V)));
  const rich=vector(p.a,p.b,p.h,p.k,new Float32Array(64));
  for(let s=0;s<16;s++)assert.deepEqual(rich,vector(transform(p.a,s),transform(p.b,s),p.h,p.k,new Float32Array(64)));
  for(const m of turns(p)) {
    const b=actionVector(p.a,p.b,p.h,p.k,m,new Float32Array(P));
    assert.deepEqual(b,actionVector(t.a,t.b,p.h,p.k,t.forward(m),new Float32Array(P)));
    checked++;
  }
  seed=Math.imul(seed,48271)>>>0;
  p=result(p)?position():play(p,turns(p)[seed%turns(p).length]);
}
console.log('Feature maps checked',checked);
const dir=process.argv[2];
if(dir) {
  for (const id of process.argv.slice(3)) {
    const b=readFileSync(join(dir,id+'-32.bin'));
    assert.throws(()=>model(b.subarray(0,b.length-1)));
    assert.throws(()=>model(Buffer.concat([b,Buffer.of(1)])));
    const ref=model(b),small=model(readFileSync(join(dir,id+'-8.bin')));
    const buf=readFileSync(join(dir,id+'-check.npy'));
    const offset=10+buf.readUInt16LE(8),columns=ref.dims[0]+ref.dims.at(-1);
    const raw=new DataView(buf.buffer,buf.byteOffset+offset,buf.length-offset);
    let worst=0,quant=0;
    const count=raw.byteLength/(4*columns);
    assert.ok(count===128);
    for(let j=0;j<count;j++){
      const values=Float32Array.from({length:columns},(_,i)=>raw.getFloat32((j*columns+i)*4,true));
      const y=ref.infer(values),z=small.infer(values);
      for(let i=0;i<y.length;i++) {
        worst=Math.max(worst,Math.abs(y[i]-values[ref.dims[0]+i]));
        quant=Math.max(quant,Math.abs(z[i]-y[i]));
      }
    }
    console.log(id,'max logit error',worst,quant);
    assert.ok(worst<.0005 && Number.isFinite(quant));
  }
}
