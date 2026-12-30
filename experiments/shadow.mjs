// Replay the frozen decisions, with no access to the test key during correction.
// An unchanged replay is identical by induction. Changed trajectories require new games.
import {readFileSync,writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {createHash} from 'node:crypto';
import {parse,play,position,replay,text} from '../website/rules.mjs';
import {solveThree,threeMove} from '../agents/three.mjs';
import {shield} from '../agents/guard.mjs';
import {aggregate} from './metrics.mjs';
const dir=process.argv[2],read=k=>readFileSync(join(dir,k),'utf8'),get=k=>JSON.parse(read(k+'.json'));
const lines=k=>read(k+'.jsonl').trim().split('\n').map(JSON.parse);
const name=get('conclusion').selected;
const actions=lines('blind-'+name+'-answers').flatMap(x=>x.rows);
const boards=get('final-blind'),openings=get('final-openings'),games=lines('final-'+name+'-games').flatMap(x=>x.games);
const db=solveThree(),check=shield(db);
function inspect(p,move,s) {
  const prior=threeMove(db,p);
  if(prior&&prior.move!==move)throw Error('3v3 mismatch');
  const r=check(p,prior??{move});
  s.checked++;
  if(!prior&&r.graph!=null)s.more++;
  if(r.move!==move)s.changed++;
  return r.move;
}
const init=()=>({checked:0,more:0,changed:0});
const report={name,blind:init(),matches:init(),stress:init(),diverged:[],code:
  createHash('sha256').update(readFileSync('agents/guard.mjs')).digest('hex')};
const picks=boards.map((board,i)=>inspect(parse(board),actions[i][0],report.blind));
for(const game of games) {
  let p=replay('start',openings[game.opening].prefix).at(-1);
  for(const m of game.moves) {
    if(p.side===game.seat&&inspect(p,m,report.matches)!==m)
      report.diverged.push([game.opening,game.seat,game.opponent]);
    p=play(p,m);
  }
  if(text(p)!==game.last)throw Error('Mismatch');
}
for(const g of get('fortress-games')) {
  let p=position();
  for(let i=0;i<g.moves.length;i++) {
    const m=g.moves[i];
    if(p.side===g.seat&&i>=openings[g.opening].prefix.length)inspect(p,m,report.stress);
    p=play(p,m);
  }
}
report.metrics=aggregate(get('final-roots'),picks).all;
console.log(report);
writeFileSync(join(dir,'shadow.json'),JSON.stringify(report));
