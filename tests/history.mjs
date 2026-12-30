// Compare the endgame match proof to literal, full-history game trees with a
// short clock. A capture enters a fresh certified lower sector. No teacher.
import assert from 'node:assert/strict';
import {solveFour,graphMoves} from '../agents/four.mjs';
import {solveFive} from '../agents/five.mjs';
import {settle} from '../agents/clock.mjs';
import {ALL,pop,adj,low,closes,turns,from,to,victim,position,advance,play,parse,text,result} from '../website/rules.mjs';

const db=solveFive(solveFour());
const boards=['000112/0000c4/00/w','000105/010202/00/w','000013/080c80/00/w',
  '011802/002401/00/w','000311/0000aa/00/w','000007/0180b0/00/w','000007/0050a8/00/w',
  '00003b/000904/00/w','000511/0000ae/00/w','00000f/000e90/00/w','000117/0040e0/00/w',
  '00001f/001540/00/w','020a90/00004f/00/w'];
let seed=7463,states=0,checked=0,repeated=0,adjusted=0;
function roll(n) {
  seed=(Math.imul(seed,1664525)+1013904223)>>>0;
  return seed%n;
}
// Generate plausible incoming histories without fabricating a suffix. Every
// origin is checked by subsequently replaying the entire sequence forward.
function previous(p,length) {
  for(let trial=0;trial<20;trial++) {
    const list=[];
    let current=p;
    while(list.length<length) {
      const {a,b,side}=current;
      const options=[];
      for(let bits=b;bits;bits&=bits-1) {
        const t=low(bits);
        if(closes(b,t))continue;
        const mask=pop(b)===3?ALL:adj[t];
        for(let l=mask&~(a|b);l;l&=l-1)options.push(low(l)|(t<<5)|(31<<10));
      }
      if(!options.length)break;
      const move=options[roll(options.length)];
      list.push(move);
      current=position(b^(1<<from(move))^(1<<to(move)),a,0,0,side^1);
    }
    if(list.length!==length)continue;
    for(const move of list.reverse()) {
      if(result(current))break;
      current=play(current,move);
    }
    if(result(current)||current.quiet!==length)continue;
    assert.equal(text(current),text(p));
    return current;
  }
}
function literal(p) {
  states++;
  const legal=turns(p),end=result(p,legal);
  if(end)return end<=2?-1:0;
  if(!p.quiet)return Math.sign(db.lookup(p.a,p.b));
  let best=-1;
  for(const move of legal) {
    best=Math.max(best,-literal(advance(p,move)));
    if(best===1)return 1;
  }
  return best;
}
function decision(p,limit=4096) {
  const {rank,actions}=graphMoves(db,p);
  return settle(db,p,rank,actions,actions[roll(actions.length)].move,limit);
}
function verify(p) {
  const {rank,actions}=graphMoves(db,p),values=actions.map(q=>-literal(advance(p,q.move))||0);
  const expected=Math.max(...values);
  const chosen=decision(p);
  assert.equal(chosen.match,expected,'Wrong result '+text(p)+' '+p.quiet);
  assert.equal(values[actions.findIndex(q=>q.move===chosen.move)],expected,'Wrong move '+text(p));
  if(chosen.match!==Math.sign(rank))adjusted++;
  if(new Set(p.past).size!==p.past.length)repeated++;
  checked++;
}
for(const board of boards) {
  const root=parse(board),r=decision(root),rank=db.lookup(root.a,root.b);
  assert.equal(r.match,Math.sign(rank));
  assert.equal(r.changedRank,false);
  for(let i=0;i<32;i++) {
    const horizon=1+i%((pop(root.a)+pop(root.b)===6)?2:3);
    const p=previous(root,50-horizon);
    if(p)verify(p);
  }
}
function at(board,time) {
  const p=previous(parse(board),50-time);
  assert.ok(p,'No legal history for '+board);
  return p;
}
assert.equal(decision(at(boards[0],25)).match,1);
assert.equal(decision(at(boards[0],24)).match,0);
assert.equal(decision(at(boards[2],1)).match,0);
assert.equal(decision(at(boards[4],9)).match,1);
assert.equal(decision(at(boards[4],8)).match,0);
assert.equal(decision(at(boards[5],1)).match,1);
assert.equal(decision(at(boards[7],3)).match,1);
assert.equal(decision(at(boards[7],2)).match,0);
assert.equal(decision(at(boards[4],8),0).match,null);
assert.ok(checked>=300&&adjusted>100);
console.log({seed:7463,checked,states,adjusted,repeated});
