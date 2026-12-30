// Read the audited rank stream only in analysis, never in the player.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {join} from 'node:path';
import {createHash} from 'node:crypto';
import {ALL,low,position} from '../website/rules.mjs';
function images(n) {
  const x=[];
  for(let m=(1<<n)-1;m<=ALL;) {
    const row=new Int32Array(16);
    for(let b=m;b;b&=b-1) {
      const t=low(b);
      for(let f=0;f<16;f++) {
        const r=f&8?2-(t>>3):t>>3;
        row[f]|=1<<(8*r+((2*(f%4)+(f&4?-t:t)+24)%8));
      }
    }
    x.push(row);
    const top=m+(m&-m);
    m=top|(((top^m)>>>2)/(m&-m));
  }
  return x;
}
const tables=[,,,images(3),images(4),images(5)];
export function normalize(a,b) {
  let x=ALL,y=ALL;
  for(let k=0;k<16;k++) {
    function apply(bits) {
      let m=0;
      for(let i=bits;i;i&=i-1) {
        const t=low(i);
        const row=k&8?2-(t>>3):t>>3;
        m|=1<<(8*row+((2*(k%4)+(k&4?-t:t)+24)%8));
      }
      return m;
    }
    const u=apply(a);
    if(u>x)continue;
    const v=apply(b);
    if(u<x||v<y) {x=u;y=v;}
  }
  return x*16777216+y;
}
export function* roots(dir,s,include=rank=>!!rank) {
  const proof=JSON.parse(readFileSync(join(dir,'closed-6.json')));
  const val=readFileSync(join(dir,'closed-6',s+'.rank'));
  assert.equal(createHash('sha256').update(val).digest('hex'),proof.files[s].rank.sha256);
  let i=0;
  for(const x of tables[s[0]]) {
    if(Math.min(...x)!==x[0])continue;
    const fixes=[];
    for(let k=1;k<16;k++)if(x[k]===x[0])fixes.push(k);
    other:for(const y of tables[s[1]]) {
      const a=x[0],b=y[0];
      if(a&b)continue;
      for(const k of fixes)if(y[k]<b)continue other;
      const rank=val[i]<128?val[i]:val[i]-256;
      if(include(rank,i))yield {p:position(a,b,0,0,0),rank,i};
      i++;
    }
  }
  assert.equal(i,val.length);
}
