// Standalone estimates of tactical pressure in near-ties. Never a WDL oracle.
import {turns,advance,victim,pop,result} from '../website/rules.mjs';
import {features,evaluate,createEngine} from '../website/search.mjs';
import {entry,threeMove} from './three.mjs';

export function practical(options,db,amount=0) {
  const engine=createEngine(),bonus=new Int16Array(32768),vector=new Int32Array(28);
  const base=db?{...options,exact:entry(db)}:options;
  const predict=base.scorer||evaluate;
  return p=>{
    const instant=db?threeMove(db,p):null;
    if(instant)return instant;
    if(!amount||p.quiet>=44) return engine.choose(p,base);
    const start=performance.now(),actions=turns(p),cap=Math.floor(base.nodes*.16);
    let work=0,complete=true;
    for(const m of actions) {
      const c=advance(p,m);
      work++;
      if(amount<0) {
        features(c.a,c.b,c.h,c.k,vector);
        // Favour several threats, restrictions on the opponent and mill shuttles.
        const s=vector[22]*2+vector[23]+vector[5]-vector[8]-vector[4]/4;
        bonus[m]=Math.round(-amount*Math.min(1,Math.max(-1,s/7)));
        continue;
      }
      const replies=turns(c);
      if(result(c,replies)){bonus[m]=0;continue;}
      if(work+replies.length>cap) {complete=false;break;}
      const capture=replies.some(r=>victim(r)!==31);
      let weight=0,hazard=0;
      for(const r of replies) {
        const d=advance(c,r);
        const z=pop(d.a)+d.h<3?-500:predict(d.a,d.b,d.h,d.k);
        const attractiveness=capture&&victim(r)===31?.3:1;
        weight+=attractiveness;
        hazard+=attractiveness*Math.max(0,Math.min(1,(z-25)/250));
        work++;
      }
      bonus[m]=Math.round(amount*hazard/weight);
    }
    const ans=engine.choose(p,{...base,nodes:Math.max(1,base.nodes-work),bonus:complete?bonus:null});
    ans.nodes+=work;
    ans.ms=performance.now()-start;
    return ans;
  };
}
