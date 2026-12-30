// The same options as the frozen final. A wall clock also protects slow devices.
import {practical} from '../agents/practical.mjs';
import {unpack} from '../agents/compact.mjs';
import {solveThree} from '../agents/three.mjs';
import {shield} from '../agents/guard.mjs';
import {LEVELS} from './search.mjs';
import {weights} from './parameters.mjs';

export function player(ms=LEVELS.master.ms) {
  const scorer=weights?unpack(weights):null;
  let solved;
  const db={lookup(a,b){return (solved??=solveThree()).lookup(a,b);}};
  const decide=practical({...LEVELS.master,ms,reduce:1,scorer},db,scorer?35:0);
  const check=shield(db);
  return {choose(p) {
    const t=performance.now(),answer=check(p,decide(p));
    answer.ms=performance.now()-t;
    return answer;
  }};
}
