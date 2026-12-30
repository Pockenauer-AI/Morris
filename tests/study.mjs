import assert from 'node:assert/strict';
import {setup,masksOf,record,restore,samples} from '../website/study.mjs';
import {position,parse,result,turns,play,text} from '../website/rules.mjs';
import {solveFour} from '../agents/four.mjs';
import {solveFive} from '../agents/five.mjs';
const db=solveFive(solveFour());
for(const [i,t] of samples.entries()) {
  const p=parse(t);
  assert.equal(db.lookup(p.a,p.b),[26,0,34,10,4,58][i]);
  assert.equal(t,text(setup(masksOf(p),0)));
}
assert.ok(setup([7,2**11-8],0));
for(const bad of [[7,48],[7,7],[0,32],[7,2**13-8]])assert.throws(()=>setup(bad,0));
for(const root of [position(),parse(samples[0]),setup([14,81],1)]) {
  const path=[root],moves=[];
  while(!result(path.at(-1)) && moves.length<64) {
    const p=path.at(-1),m=turns(p).at(-1);
    moves.push(m);
    path.push(play(p,m));
  }
  const game=record(path,moves,{});
  assert.deepEqual(restore(JSON.stringify(game)),{states:path,moves});
  for(const change of [{format:'other'},{start:'arbitrary'},{position:'no'},{result:33},
      {moves:['123']},{moves:[65535]},{moves:Array(1030).fill(0)}])
    assert.throws(()=>restore(JSON.stringify({...game,...change})));
}
assert.throws(()=>restore('X'.repeat(131073)));
console.log('Study positions and replay boundaries passed');
