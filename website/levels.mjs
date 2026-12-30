// The same low-tier player serves both the worker and the paired tests.
import {turns,victim,result} from './rules.mjs';
export const levels=['beginner','gentle','regular','club','expert','master'];
export function casual(engine,p,level,seed) {
  const started=performance.now();
  let x=seed|0||1;
  function roll() {
    x^=x<<13;x^=x>>>17;x^=x<<5;
    return (x>>>0)/4294967296;
  }
  if(level==='beginner'||(level==='gentle'&&roll()<.75)) {
    const legal=turns(p);
    if(result(p,legal))throw Error('Game over');
    const takes=legal.filter(m=>victim(m)!==31);
    const list=takes.length&&roll()<(level==='beginner'?.30:.65)?takes:legal;
    return {move:list[Math.floor(roll()*list.length)],score:null,depth:0,nodes:1,
      ms:performance.now()-started,casual:true};
  }
  if(level==='gentle'||level==='regular')return engine.choose(p,{q:0,maxDepth:1,nodes:360,ms:90});
  if(level==='club')return engine.choose(p,{q:0,maxDepth:5,nodes:700,ms:165});
  if(level==='expert')return engine.choose(p,{q:0,maxDepth:11,nodes:10000,ms:400,reduce:1});
  throw Error('Unknown difficulty');
}
