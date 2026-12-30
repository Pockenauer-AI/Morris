import {readFileSync} from 'node:fs';
import {join} from 'node:path';
import {decode} from '../agents/value.mjs';
import {hybrid,loadModel,variants} from './candidates.mjs';
import {solveThree} from '../agents/three.mjs';
import {practical} from '../agents/practical.mjs';
export const fast=(dir,name,bits=8,fixed=false)=>decode(readFileSync(join(dir,name+'-'+bits+'.bin')),fixed);

export async function extended(plan,dir) {
  const options={};
  if(plan.startsWith('scale-')) {
    const id=plan.slice(6);
    if(!['a12','a24','g12','g24','s12','s24'].includes(id))throw Error('Scale identity');
    const solver=solveThree();
    for (const nodes of [30000,120000,240000]) {
      const base={...hybrid(fast(dir,id),null,nodes),maxDepth:16,reduce:1};
      options[id+'-'+nodes]={...base,amount:35,agent:practical(base,solver,35)};
    }
    return options;
  }
  if(plan==='practice'||plan==='practice-time'){
    const solver=solveThree();
    for (const id of ['a12','a24','g8','g12','g24','s12','s24']) {
      const base=hybrid(fast(dir,id),null,plan==='practice'?3200:300000);
      base.reduce=1;
      if(plan==='practice-time')base.ms=24;
      options[id]={...base,agent:practical(base,solver)};
    }
    return options;
  }
  if(plan==='refine'||plan==='stress') {
    const n=plan==='refine'?6000:22500,solver=solveThree();
    const base=hybrid(fast(dir,'a12'),null,n);
    const offer=(id,change={},amount=0,db=solver)=>{
      const opts={...base,...change};
      options[id]={...opts,agent:practical(opts,db,amount),amount,certified:!!db};
    };
    offer('plain',{},0,null);
    offer('exact');
    offer('aspire',{aspiration:65});
    offer('reduce',{reduce:1});
    offer('late',{reduce:2});
    offer('shape',{},-12);
    offer('pressure',{},20);
    offer('trap',{reduce:1},35);
    return options;
  }
  if(plan==='four') {
    for(const id of ['linear','v24','a12','a24']) for (const [label,name,bits] of [
        ['8',id,8],['4',id,4],['4c',id+'c',4]]) options[id+'-'+label]=hybrid(fast(dir,name,bits),null,1800);
    return options;
  }
  if(plan==='integer') {
    for(const id of ['a12','a24']) for (const [key,model] of [
       ['generic',loadModel(dir,id)],['unroll',fast(dir,id)],['integer',fast(dir,id,8,true)]])
       options[id+'-'+key]=hybrid(model,null,4200);
    return options;
  }
  return variants(plan,dir);
}
