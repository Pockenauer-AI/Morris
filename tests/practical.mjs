import assert from 'node:assert/strict';
import {solveThree} from '../agents/three.mjs';
import {practical} from '../agents/practical.mjs';
import {position,parse,result,turns,play} from '../website/rules.mjs';
const db=solveThree();
for(const amount of [0,-12,20,35]) {
  const agent=practical({nodes:3000,q:0,reduce:1},db,amount);
  const end=parse('00000b/000070/00/w');
  const decision=agent(end);
  assert.equal(decision.graph,2);
  assert.equal(result(play(end,decision.move)),1);
  let p=position();
  for(let turn=0;turn<35&&!result(p);turn++) {
    const d=agent(p);
    assert.ok(d.nodes>0&&d.nodes<=3000);
    assert.ok(turns(p).includes(d.move));
    assert.equal(d.move,agent(p).move);
    p=play(p,d.move);
  }
  assert.throws(()=>agent(play(end,decision.move)));
}
console.log('Practical ranking, deterministic play and terminal checks passed');
