// Preserve the proposed move if it has optimal graph rank and match result.
// Bound extra history analysis. Never label an incomplete match proof as exact.
import {pop} from '../website/rules.mjs';
import {solveFour,graphMoves} from './four.mjs';
import {solveFive} from './five.mjs';
import {settle} from './clock.mjs';

export function shield(three) {
  let db;
  return (p,answer)=>{
    if(p.h||p.k||pop(p.a)>5||pop(p.b)>5)return answer;
    if(answer.graph!=null)return {...answer,match:Math.sign(answer.score)};
    const {rank,actions}=graphMoves(db??=solveFive(solveFour(three)),p);
    const proven=settle(db,p,rank,actions,answer.move);
    const sign=proven.match??Math.sign(rank);
    return {...answer,...proven,graph:rank,score:sign*(30001-Math.abs(rank)),
            probeHits:(answer.probeHits||0)+1};
  };
}
