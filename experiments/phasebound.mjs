// Independently derive the largest number of turns before the next capture
// or terminal along ANY graph-optimal winning policy against arbitrary replies.
// Upper bounds alone do not decide positions with earlier repeated histories.
import {roots,normalize} from './material.mjs';
import {solveFour,graphMoves} from '../agents/four.mjs';
import {solveFive} from '../agents/five.mjs';
import {victim,moved,text} from '../website/rules.mjs';
import assert from 'node:assert/strict';
import {join} from 'node:path';
import {writeFileSync} from 'node:fs';

const dir=process.argv[2],db=solveFive(solveFour()),start=performance.now();
const results={};
for(const pair of [['34','43'],['44'],['35','53'],['45','54'],['55']]) {
  const ordered=[],scores=new Map();
  for(const s of pair) {
    results[s]={tested:0,nontrivial:0,edges:0,maxFull:0,maxBeforeReset:0,overClock:0,byRank:{}};
    const r=results[s];
    for(const {p,rank} of roots(dir,s)) {
      r.tested++;
      r.maxFull=Math.max(r.maxFull,Math.abs(rank)-1);
      if(Math.abs(rank)<=2) {
        r.maxBeforeReset=Math.max(r.maxBeforeReset,Math.abs(rank)-1);
        continue;
      }
      ordered.push({s,p,rank});
    }
  }
  ordered.sort((x,y)=>Math.abs(x.rank)-Math.abs(y.rank));
  for(const {p,rank,s} of ordered) {
    const row=results[s],{rank:v,actions}=graphMoves(db,p);
    assert.equal(rank,v);
    let worst=0;
    for(const {move,rank:choice} of actions) {
      if(rank>0&&choice!==rank)continue;
      assert.ok(choice&&Math.sign(choice)===Math.sign(rank)&&Math.abs(choice)<=Math.abs(rank));
      row.edges++;
      let delay=1;
      if(victim(move)===31) {
        const a=p.b,b=moved(p.a,move);
        const child=db.lookup(a,b);
        assert.equal(choice,-child-Math.sign(child));
        assert.ok(Math.abs(child)<Math.abs(rank));
        delay+=Math.abs(child)<=2?Math.abs(child)-1:scores.get(normalize(a,b));
      }
      assert.ok(Number.isInteger(delay)&&delay<=Math.abs(rank)-1);
      worst=Math.max(worst,delay);
    }
    assert.ok(worst>0);
    row.nontrivial++;
    row.byRank[rank]=Math.max(row.byRank[rank]||0,worst);
    if(worst>row.maxBeforeReset) {
      row.maxBeforeReset=worst;
      row.example={board:text(p),rank};
    }
    if(worst>50)row.overClock++;
    scores.set(p.a*16777216+p.b,worst);
  }
  for(const s of pair)console.log(s,results[s].maxFull,results[s].maxBeforeReset,results[s].overClock);
}
const record={node:process.version,results,seconds:(performance.now()-start)/1000,
  cpuSeconds:Object.values(process.cpuUsage()).reduce((a,b)=>a+b)/1e6,peakRssKiB:process.resourceUsage().maxRSS};
writeFileSync(join(dir,'reset-bound.json'),JSON.stringify(record));
