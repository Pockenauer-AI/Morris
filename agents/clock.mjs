// Match proof for the closed {3,4,5} sectors. Starting with an empty history,
// all shortest wins against arbitrary replies reach a capture or terminal
// within 43 turns (see experiments/phasebound.mjs). A capture clears history.
// Even an earlier draw cannot turn a graph win into a loss. For a graph draw
// both players can still defend. In a decisive graph we need only decide
// whether the graph winner can force the next favourable exit in time.
import {identity,turns,victim,moved,pop,left} from '../website/rules.mjs';

export function settle(db,p,rank,actions,best,limit=4096) {
  const preferred=actions.find(q=>q.move===best&&q.rank===rank)??actions.find(q=>q.rank===rank);
  if(!preferred)throw Error('Missing endgame witness');
  const end=(q,outcome)=>({move:q.move,match:outcome,changedRank:q.rank!==rank});
  if(!rank)return end(preferred,0);
  const seen=new Set(),twice=new Set();
  for(const id of [...p.past,identity(p.a,p.b,p.side)]) {
    if(seen.has(id))twice.add(id);
    seen.add(id);
  }
  const time=50-p.quiet,winner=rank>0?p.side:p.side^1;
  let danger=Infinity;
  for(const id of twice) {
    const other=Number(id>=281474976710656);
    const v=db.lookup(id%16777216,Math.floor(id/16777216)%16777216);
    if(v&&(other^Number(v<0))===winner)danger=Math.min(danger,Math.abs(v));
  }
  const guaranteed=(r,t)=>Math.abs(r)<=danger&&Math.min(43,Math.abs(r)-1)<=t;
  if(guaranteed(rank,time))return end(preferred,Math.sign(rank));

  // Fix the twice-seen positions as drawing exits. Ignore *new* repetitions
  // inside this finite reachability test. If the winner succeeds, minimizing
  // time to the next exit yields a strictly descending strategy with no loop.
  // Literal side and masks are part of each key. Cache only proved bounds.
  const memo=new Map(),flying=pop(p.a)===3&&pop(p.b)===3;
  const exhausted={};
  function forced(a,b,side,t,r) {
    if(r===-1)return true; // terminal outranks the clock
    if(!t||flying&&Math.abs(r)-1>t)return false;
    const id=identity(a,b,side);
    if(twice.has(id))return false;
    if(guaranteed(r,t))return true;
    const bounds=memo.get(id)??[0,51];
    if(t>=bounds[1])return true;
    if(t<=bounds[0])return false;
    if(--limit<0)throw exhausted;
    memo.set(id,bounds);
    let ok=r<0;
    for(const m of turns({a,b,h:0})) {
      const after=moved(a,m);
      const child=victim(m)!==31&&pop(b)===3?-1:db.lookup(left(b,m),after);
      if(!child||Math.sign(child)===Math.sign(r))continue;
      if((victim(m)!==31||forced(b,after,side^1,t-1,child))===(r>0)) {
        ok=r>0;
        break;
      }
    }
    if(ok)bounds[1]=Math.min(t,bounds[1]);
    else bounds[0]=Math.max(t,bounds[0]);
    return ok;
  }
  function succeeds(q) {
    return victim(q.move)!==31||forced(p.b,moved(p.a,q.move),p.side^1,time-1,Math.sign(q.rank)-q.rank);
  }
  try {
    // At a graph win prefer a move that still wins. At a loss seek a draw.
    if(succeeds(preferred)===(rank>0))return end(preferred,rank>0?1:0);
    for(const q of actions) {
      if(q===preferred||Math.sign(q.rank)!==Math.sign(rank))continue;
      if(succeeds(q)===(rank>0))return end(q,rank>0?1:0);
    }
    return end(preferred,rank>0?0:-1);
  } catch(e) {
    if(e!==exhausted)throw e;
    return end(preferred,null); // retain graph progress and withhold match claim
  }
}
