import assert from 'node:assert/strict';
import {parse,advance,result,turns,position,play,victim} from '../website/rules.mjs';
import {createEngine,evaluate} from '../website/search.mjs';
import {canonical} from '../experiments/symmetry.mjs';

const engine=createEngine(12);
function plain(p,d,ply=0) {
  const moves=turns(p),r=result(p,moves);
  if(r) return r<=2?ply-30000:0;
  if(!d) return evaluate(p.a,p.b,p.h,p.k);
  let best=-Infinity;
  for(const m of moves) best=Math.max(best,-plain(advance(p,m),d-1,ply+1));
  return best;
}
const fixtures=['start','000003/000008/22/w','941200/42c0a0/22/w','000015/000068/00/w','00000b/000070/00/w',
                '800006/10a000/00/w','00000e/000610/00/w'].map(parse);
let seed=9,g=position();
for(let i=0;i<52;i++){
  const moves=turns(g);
  if(result(g,moves)) g=position();
  else {
    g=play(g,moves[(seed=Math.imul(seed,48271)>>>0)%moves.length]);
    if(i%4===0 && !result(g)) fixtures.push(g);
  }
}
let n=0;
for(const p of fixtures) {
  const transform=canonical(p.a,p.b);
  for(const m of turns(p)) assert.equal(transform.inverse(transform.forward(m)),m);
  const d=turns(p).length<27?3:2;
  const expected=plain(p,d);
  for(const options of [{},{table:false,order:false,pvs:false},{symmetry:canonical},{aspiration:2}]) {
    const r=engine.choose(p,{q:0,nodes:1e6,maxDepth:d,...options});
    assert.equal(r.score,expected);
    assert.equal(-plain(advance(p,r.move),d-1,1),expected);
    n++;
  }
}
const q=parse('000015/000068/00/w');
q.quiet=49;q.past=Array(49).fill(1);
assert.ok(turns(q).every(m=>victim(m)===31));
assert.equal(engine.choose(q).score,0);
const p=parse('00000b/000070/00/w');
p.quiet=49;p.past=q.past;
const winning=engine.choose(p);
assert.equal(winning.score,29999);
assert.equal(result(play(p,winning.move)),1);
for(const nodes of [1,100,3000]){
  const a=engine.choose(position(),{nodes}),b=engine.choose(position(),{nodes});
  assert.equal(a.nodes,nodes);
  assert.equal(a.move,b.move);
  assert.equal(a.depth,b.depth);
}
assert.throws(()=>engine.choose(p,{nodes:0}));
assert.throws(()=>engine.choose({...p,quiet:50}));
assert.throws(()=>engine.choose(play(p,winning.move)));
const early=parse('000003/000008/22/w');
assert.equal(engine.choose(early,{nodes:200,maxDepth:1,q:0}).score,29999);
assert.throws(()=>engine.choose(early,{reduce:3}));
assert.throws(()=>engine.choose(early,{bonus:new Int16Array(3)}));
const selective=engine.choose(position(),{nodes:16000,q:0,reduce:2});
assert.ok(selective.reduced>0 && selective.reopened<=selective.reduced);
assert.ok(turns(position()).includes(selective.move));
console.log(n,'search references OK');
