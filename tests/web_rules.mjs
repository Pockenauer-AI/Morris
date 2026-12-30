import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import * as R from '../website/rules.mjs';
function perft(p,d) {
  if (!d) return 1;
  const moves=R.turns(p);
  if (d===1) return moves.length;
  let n=0;
  for (const m of moves) n+=perft(R.advance(p,m),d-1);
  return n;
}
assert.equal(perft(R.position(),5),5140800);
assert.equal(R.adj.reduce((v,x)=>v+R.pop(x),0),64);
assert.equal(new Set(R.masks).size,16);
assert.throws(()=>R.parse('000007/000007/00/w'));
assert.throws(()=>R.play(R.position(),0));
const p=R.parse('00000b/000070/00/w');
const literal=R.identity(p.a,p.b,p.side);
assert.equal(R.result({...p,quiet:50,past:[literal,literal]}),3);
assert.equal(R.result({...p,quiet:50}),4);
assert.equal(R.result({...p,quiet:50,a:3}),1);
assert.equal(R.result({...p,past:[literal,R.identity(p.a,p.b,1)]}),0);
assert.equal(R.advance({...p,past:[literal],quiet:41},R.turns(p).find(m=>R.victim(m)<24)).quiet,0);
if (process.argv[2]==='--compare') {
  const rows=JSON.parse(readFileSync(0,'utf8'));
  let n=0;
  for (const [pos,key,status,list] of rows.states) {
    const s=R.parse(pos);
    assert.equal(R.key(s).toString(16),key);
    assert.equal(R.text(s),pos);
    assert.equal(R.result(s),status);
    const moves=R.turns(s);
    assert.equal(moves.length,list.length,pos);
    for (let i=0;i<moves.length;i++) {
      const m=moves[i];
      assert.equal(m,list[i][0],pos);
      assert.equal(R.key(R.advance(s,m)).toString(16),list[i][1],pos);
      n++;
    }
  }
  for(const [pos,moves,expected] of rows.games) {
    const states=R.replay(pos,moves);
    assert.deepEqual(states.map(p=>[R.key(p).toString(16),R.result(p),p.quiet,R.occurrences(p)]),expected);
  }
  console.log({states:rows.states.length,games:rows.games.length,turns:n});
}
console.log('Rules OK');
