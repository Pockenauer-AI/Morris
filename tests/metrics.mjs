import assert from 'node:assert/strict';
import {measures,controls,check} from '../experiments/metrics.mjs';
import {turns,position,text} from '../website/rules.mjs';
for (const w of [-1,0,1]) for (let v=-1;v<=w;v++) {
  const x=measures({w,d:w?3:-1,y:[v],t:[v?3:-1]},0);
  assert.equal(x.harm,+(w!==v));
  assert.equal(x.safe,+(w===v));
  assert.equal(x.drop,w-v);
}
assert.equal(measures({w:1,d:1,y:[1,0],t:[1,-1]},1).winDraw,1);
assert.equal(measures({w:-1,d:6,y:[-1,-1],t:[4,6]},0).progress,0);
// Synthetic score harness, deliberately unrelated to the actual opening value.
const m=turns(position()),y=m.map((_,i)=>i===0?1:0),t=m.map((_,i)=>i===0?3:-1);
const r={m,y,t,w:1,d:3,source:-1,pos:text(position())};
const a=controls([r]);
assert.equal(a.random.all.safe,1/24);
assert.equal(a.worst.all.winDraw,1);
assert.equal(a.strong.unique.n,1);
assert.throws(()=>check({...r,d:2}));
assert.throws(()=>check({...r,m:m.slice(1)}));
console.log('Metrics OK');
