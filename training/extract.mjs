// Binary scratch columns are explicit little-endian v1 words on Windows x64.
import {readFileSync,openSync,writeSync,closeSync} from 'node:fs';
import {join} from 'node:path';
import {vector,actionVector,V,P} from './features.mjs';
import {parse,turns} from '../website/rules.mjs';
const [dir,mode]=process.argv.slice(2);
if(!['value','policy','dev','pilot','pilot-values','active','extended'].includes(mode)) throw Error('Bad partition');
const value=mode==='value'||mode==='pilot-values'||mode==='active'||mode==='extended';
const width=mode==='extended'?64:value?V:P;
const out=openSync(join(dir,mode+'-x.f32'),'w');
const block=new Float32Array(4096*width),x=new Float32Array(width);
let n=0;
function append() {
  block.set(x,(n%4096)*width);
  if (!(++n%4096)) writeSync(out,block);
}
if(value) {
  const input=readFileSync(join(dir,mode+'-keys.u64'));
  for(let i=0;i<input.length;i+=8){
    const white=input.readUIntLE(i,3),black=input.readUIntLE(i+3,3),h=input[i+6]&15,k=input[i+6]>>4;
    if(input[i+7]) vector(black,white,k,h,x);
    else vector(white,black,h,k,x);
    append();
  }
} else {
  const rows=JSON.parse(readFileSync(join(dir,mode+'-roots.json'),'utf8'));
  for(const row of rows) {
    const s=parse(row.pos),legal=turns(s);
    if(row.m.length!==legal.length||row.m.some((m,i)=>m!==legal[i])) throw Error('Order mismatch');
    for(const m of legal) {
      actionVector(s.a,s.b,s.h,s.k,m,x);
      append();
    }
  }
}
if(n%4096) writeSync(out,block.subarray(0,(n%4096)*width));
closeSync(out);
console.log(mode,n,width);
