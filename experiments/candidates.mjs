import {readFileSync} from 'node:fs';
import {join} from 'node:path';
import {turns,advance,result} from '../website/rules.mjs';
import {evaluate,createEngine} from '../website/search.mjs';
import {solveThree,entry,threeMove} from '../agents/three.mjs';
import {model} from '../training/infer.mjs';

export const loadModel=(dir,id,bits=8)=>model(readFileSync(join(dir,id+'-'+bits+'.bin')));
export function direct(net,ruleTerminals=true) {
  const asPolicy=net.dims.at(-1)===1;
  return p=>{
    const list=turns(p);
    let best=-Infinity,move;
    for(const m of list) {
      const c=advance(p,m),check=ruleTerminals?result(c):0;
      const s=check?(check<=2?30000:0):asPolicy?net.policy(p.a,p.b,p.h,p.k,m):-net.value(c.a,c.b,c.h,c.k);
      if(s>best) {best=s;move=m;}
    }
    return {move,nodes:list.length+1,depth:1,leaves:list.length,ttHits:0,cutoffs:0,probeHits:0};
  };
}
export function hybrid(value,policy,nodes,mix=1,q=0) {
  const opts={nodes,q};
  if(value) opts.scorer=mix===1?value.value:(a,b,h,k)=>
    Math.round(mix*value.value(a,b,h,k)+(1-mix)*evaluate(a,b,h,k));
  if(policy) opts.customOrder=(a,b,h,k,m,ply,depth)=>depth>=2?Math.round(600*policy.policy(a,b,h,k,m)):0;
  return opts;
}
export async function variants(plan,dir) {
  const options={};
  if(plan==='active'||plan==='active-time') {
    for (const id of ['classic','linear','v24','al','a12','a24','a40']) {
      options[id]=hybrid(id==='classic'?null:loadModel(dir,id),null,plan==='active'?1800:100000);
      if(plan==='active-time') options[id].ms=18;
    }
    return options;
  }
  if(plan==='mine')return {v24:hybrid(loadModel(dir,'v24'),null,600)};
  if(plan==='endgame') {
    const db=solveThree(),engine=createEngine(),base=hybrid(loadModel(dir,'v24'),null,12000);
    const opts={...base,exact:entry(db)};
    return {classic:{nodes:12000,q:0},v24:base,solver:{...opts,agent:p=>threeMove(db,p)||engine.choose(p,opts)}};
  }
  if (plan==='direct') {
    for(const id of ['linear','v24','v64','vd64','p0','p24','p64'])
      for(const bits of [32,8]) options[id+'-'+bits]={agent:direct(loadModel(dir,id,bits)),id,bits};
    return options;
  }
  if (plan==='hybrid') {
    const v24=loadModel(dir,'v24'),linear=loadModel(dir,'linear'),p0=loadModel(dir,'p0'),p24=loadModel(dir,'p24');
    const n=1800;
    return {
      classic:{nodes:n,q:0},linear:hybrid(linear,null,n),v24:hybrid(v24,null,n),
      blend:hybrid(v24,null,n,.5),order0:hybrid(null,p0,n),order24:hybrid(null,p24,n),
      joint:hybrid(v24,p24,n,.5)
    };
  }
  if (plan==='timed-hybrid') {
    const p0=loadModel(dir,'p0'),v24=loadModel(dir,'v24');
    return {
      classic:{nodes:100000,ms:12,q:0},ordered:{...hybrid(null,p0,100000),ms:12},
      blended:{...hybrid(v24,null,100000,.5),ms:12},joint:{...hybrid(v24,p0,100000,.5),ms:12}
    };
  }
  if (plan==='sustained') {
    const n=250000,ms=25;
    options.classic={nodes:n,ms,q:0};
    for (const id of ['linear','v24','v64','vd64']) options[id]={...hybrid(loadModel(dir,id),null,n),ms};
    options.blend={...hybrid(loadModel(dir,'v24'),null,n,.5),ms};
    return options;
  }
  throw Error(plan);
}
