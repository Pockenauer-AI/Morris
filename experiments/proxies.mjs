// Standalone counterfactual replies. The input file contains only positions.
import {readFileSync,writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {parse,turns,victim} from '../website/rules.mjs';
import {createEngine,evaluate} from '../website/search.mjs';
import {loadModel,direct} from './candidates.mjs';
const [dir,file]=process.argv.slice(2);
if(!/^pressure-(pilot|dev)-(1|2)$/.test(file))throw Error('Bad request');
const keys=JSON.parse(readFileSync(join(dir,file+'-input.json')));
const net=direct(loadModel(dir,'v24')),agent=createEngine(),output={};
for(const key of keys) {
  const p=parse(key);
  let seed=3413;
  for(const char of key)seed=Math.imul(seed^char.charCodeAt(0),0x1000193);
  const r=()=>{seed^=seed<<13;seed^=seed>>>17;seed^=seed<<5;return (seed>>>0)/4294967296;};
  const list=turns(p),takes=list.filter(m=>victim(m)!==31);
  const sample=a=>a[Math.floor(r()*a.length)];
  output[key]={uniform:sample(list),capture:sample(takes.length?takes:list),
    craft:agent.choose(p,{q:0,nodes:500,maxDepth:1}).move,
    shallow:agent.choose(p,{q:0,nodes:350,maxDepth:3}).move,
    noise:agent.choose(p,{q:0,table:false,nodes:700,scorer:(a,b,h,k)=>evaluate(a,b,h,k)+Math.floor(101*r())-50}).move,
    learned:net(p).move,
    search:agent.choose(p,{q:0,nodes:2400}).move};
  if(Object.values(output[key]).some(m=>!list.includes(m)))throw Error('Illegal proxy response');
}
writeFileSync(join(dir,file+'-output.json'),JSON.stringify(output));
console.log(file,keys.length,process.resourceUsage().maxRSS);
