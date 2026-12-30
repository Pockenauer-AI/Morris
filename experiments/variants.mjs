import {readFileSync} from 'node:fs';
import {join} from 'node:path';
import {decode} from '../agents/value.mjs';
import {hybrid,loadModel,variants} from './candidates.mjs';
export const fast=(dir,name,bits=8,fixed=false)=>decode(readFileSync(join(dir,name+'-'+bits+'.bin')),fixed);

export async function extended(plan,dir) {
  const options={};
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
