// Deliberately difficult graph probes. Enumerate *all* longest mixed-sector
// decisions and all decisive 4-by-4 roots. Used only after selecting the player.
import assert from 'node:assert/strict';
import {readFileSync,writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {createHash} from 'node:crypto';
import {pop,position,ALL,text,notation} from '../website/rules.mjs';
import {LEVELS} from '../website/search.mjs';
import {solveThree} from '../agents/three.mjs';
import {solveFour,graphMoves} from '../agents/four.mjs';
import {shield} from '../agents/guard.mjs';
import {practical} from '../agents/practical.mjs';
import {unpack} from '../agents/compact.mjs';
import {weights} from '../website/parameters.mjs';

const dir=process.argv[2],cert=JSON.parse(readFileSync(join(dir,'closed-3.json')));
const started=performance.now(),sha=b=>createHash('sha256').update(b).digest('hex');
const three=solveThree(),check=shield(three),oracle=solveFour(three);
const choose=practical({...LEVELS.master,ms:Infinity,reduce:1,scorer:unpack(weights)},three,35);
const groups={},sets={3:[],4:[]};
for(let m=1;m<=ALL;m++) {
  if(!sets[pop(m)])continue;
  const images=[];
  for(const flip of [false,true])for(const reflection of [false,true])
    for(const rotation of [0,2,4,6]) {
      let x=0;
      for(let j=0;j<24;j++)if(m&(1<<j)) {
        const ring=Math.floor(j/8);
        x|=1<<(8*(flip?2-ring:ring)+((rotation+(reflection?24-j:j))%8));
      }
      images.push(x);
    }
  sets[pop(m)].push(images);
}
for(const sector of ['34','43','44']) {
  const ranks=readFileSync(join(dir,'closed-3',sector+'.rank'));
  assert.equal(sha(ranks),cert.files[sector].rank.sha256);
  const group=groups[sector]={tested:0,blocked:0,wdlErrors:0,rankErrors:0,fixed:0,nodes:0};
  let i=0;
  for(const x of sets[sector[0]]) {
    if(x[0]!==Math.min(...x))continue;
    const fixes=x.map((m,i)=>m===x[0]?i:-1).filter(k=>k>=0);
    for(const y of sets[sector[1]]) {
      const a=x[0],b=y[0];
      if((a&b)||fixes.some(k=>y[k]<b))continue;
      const rank=ranks.readInt8(i++);
      if(sector==='44'?!rank:rank!==(sector==='34'?34:-33))continue;
      if(rank===-1) {group.blocked++;continue;}
      const p=position(a,b,0,0,0),answer=choose(p),fixed=check(p,answer);
      const scored=graphMoves(oracle,p);
      const got=scored.actions.find(x=>x.move===answer.move).rank;
      assert.equal(scored.rank,rank);
      assert.equal(fixed.graph,rank);
      assert.equal(scored.actions.find(x=>x.move===fixed.move).rank,rank);
      assert.equal(fixed.move!==answer.move,rank!==got);
      group.tested++;group.nodes+=answer.nodes;
      group.wdlErrors+=Math.sign(got)!==Math.sign(rank);
      group.rankErrors+=got!==rank;
      group.fixed+=answer.move!==fixed.move;
      if(got!==rank&&!group.example)
        group.example={board:text(p),got,rank,proposed:notation(answer.move),chosen:notation(fixed.move)};
    }
  }
  assert.equal(i,ranks.length);
  console.log(sector,group);
}
assert.equal(groups['34'].tested,304);
assert.equal(groups['43'].tested,33);
assert.equal(groups['44'].tested+groups['44'].blocked,188);
const record={node:process.version,groups,seconds:(performance.now()-started)/1000,
  cpuSeconds:Object.values(process.cpuUsage()).reduce((a,b)=>a+b)/1e6,
  peakRssKiB:process.resourceUsage().maxRSS};
writeFileSync(join(dir,'edge.json'),JSON.stringify(record));
