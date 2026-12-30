// Targeted test, protocol fixed in configs/endgame-study.json. Keep outside
// training and the ordinary held-out error-rate estimates.
import {roots} from './material.mjs';
import {readFileSync,writeFileSync} from 'node:fs';
import {join} from 'node:path';
import assert from 'node:assert/strict';
import {text,notation} from '../website/rules.mjs';
import {LEVELS} from '../website/search.mjs';
import {practical} from '../agents/practical.mjs';
import {solveThree} from '../agents/three.mjs';
import {solveFour,graphMoves} from '../agents/four.mjs';
import {solveFive} from '../agents/five.mjs';
import {shield} from '../agents/guard.mjs';
import {unpack} from '../agents/compact.mjs';
import {weights} from '../website/parameters.mjs';
const dir=process.argv[2],cert=JSON.parse(readFileSync(join(dir,'closed-6.json')));
const start=performance.now(),three=solveThree(),check=shield(three),oracle=solveFive(solveFour(three));
const choose=practical({...LEVELS.master,ms:Infinity,reduce:1,scorer:unpack(weights)},three,35);
const groups={};
for(const s of ['35','53','45','54','55']) {
  const ref=cert.solver.report.find(x=>x.sector===s);
  const desired=[ref.longWin+1,-ref.longLoss-1];
  const row=groups[s]={wins:0,losses:0,rankErrors:0,wdlErrors:0,fixes:0,nodes:0};
  for(const {p,rank} of roots(dir,s,r=>r!==-1&&desired.includes(r))) {
    const group=rank>0?'wins':'losses';
    if(row[group]>=32)continue;
    row[group]++;
    const answer=choose(p),correct=check(p,answer);
    const scored=graphMoves(oracle,p);
    const got=scored.actions.find(x=>x.move===answer.move).rank;
    assert.equal(scored.rank,rank);
    assert.equal(correct.graph,rank);
    assert.equal(correct.match,Math.sign(rank));
    assert.equal(scored.actions.find(x=>x.move===correct.move).rank,rank);
    assert.equal(correct.move!==answer.move,rank!==got);
    row.nodes+=answer.nodes;
    row.wdlErrors+=Math.sign(got)!==Math.sign(rank);
    row.rankErrors+=got!==rank;
    row.fixes+=answer.move!==correct.move;
    if(got!==rank&&!row.example)
      row.example={board:text(p),got,rank,proposed:notation(answer.move),chosen:notation(correct.move)};
  }
  console.log(s,row);
}
const record={node:process.version,groups,seconds:(performance.now()-start)/1000,
  cpuSeconds:Object.values(process.cpuUsage()).reduce((a,b)=>a+b)/1e6,
  peakRssKiB:process.resourceUsage().maxRSS};
writeFileSync(join(dir,'edge-five.json'),JSON.stringify(record));
