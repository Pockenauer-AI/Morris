// Check a proposed turn against the independently solved graph. Never discard an
// equally ranked choice. Do not promise clock or repetition results from a graph.
import {pop,identity} from '../website/rules.mjs';
import {solveFour,graphMoves} from './four.mjs';

export function shield(three) {
  let db;
  return (p,answer)=>{
    if(p.h||p.k||answer.graph!=null||pop(p.a)>4||pop(p.b)>4||
       new Set([...p.past,identity(p.a,p.b,p.side)]).size!==p.quiet+1)return answer;
    const {rank,actions}=graphMoves(db??=solveFour(three),p);
    const d=Math.abs(rank)-1;
    // A win that can cross the clock boundary needs history-dependent analysis.
    if(rank&&d+p.quiet>50)return answer;
    const original=actions.find(x=>x.move===answer.move);
    const optimal=original.rank===rank?original:actions.find(x=>x.rank===rank);
    if(!optimal)throw Error('Missing endgame witness');
    return {...answer,move:optimal.move,graph:rank,score:rank?Math.sign(rank)*(30000-d):0,
            probeHits:(answer.probeHits||0)+1};
  };
}
