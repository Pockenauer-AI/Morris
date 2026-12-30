// An isolated worker per active player. Termination cancels even a synchronous search.
import {createEngine,LEVELS} from './search.mjs';
import {position,result} from './rules.mjs';
const engine=createEngine();
self.onmessage=({data})=>{
  const {id,p,level}=data;
  try {
    position(p.a,p.b,p.h,p.k,p.side);
    if(!Object.hasOwn(LEVELS,level) || !Array.isArray(p.past) || p.quiet!==p.past.length ||
        !p.past.every(Number.isSafeInteger) || result(p)) throw Error('Bad search request');
    const decision=engine.choose(p,LEVELS[level]);
    self.postMessage({id,decision,bytes:engine.bytes});
  } catch {
    self.postMessage({id,error:true});
  }
};
