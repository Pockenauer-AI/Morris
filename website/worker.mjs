// An isolated worker per active player. Termination cancels even a synchronous search.
import {createEngine} from './search.mjs';
import {player} from './master.mjs';
import {position,result} from './rules.mjs';
import {levels,casual} from './levels.mjs';
let master,engine;
self.onmessage=({data})=>{
  const {id,p,level}=data;
  try {
    position(p.a,p.b,p.h,p.k,p.side);
    if(!levels.includes(level) || !Array.isArray(p.past) || p.quiet!==p.past.length ||
        !p.past.every(Number.isSafeInteger) || result(p)) throw Error('Bad search request');
    const start=performance.now();
    const decision=level==='master'?(master??=player()).choose(p):
      casual(engine??=createEngine(),p,level,data.seed);
    decision.ms=performance.now()-start;
    self.postMessage({id,decision});
  } catch {
    self.postMessage({id,error:true});
  }
};
