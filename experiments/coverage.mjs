// Rerun the whole fixed-budget player on every potentially affected choice.
// Stop at first divergence in each replay. No test labels are used for decisions.
import {readFileSync,writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
import {parse,play,replay,pop,text} from '../website/rules.mjs';
import {player} from '../website/master.mjs';
import {aggregate} from './metrics.mjs';
const dir=process.argv[2],read=k=>readFileSync(join(dir,k),'utf8'),get=k=>JSON.parse(read(k+'.json'));
const lines=k=>read(k+'.jsonl').trim().split('\n').map(JSON.parse);
const name=get('conclusion').selected;
assert.equal(name,'g12-trap');
const actions=lines('blind-'+name+'-answers').flatMap(x=>x.rows);
const boards=get('final-blind'),openings=get('final-openings'),games=lines('final-'+name+'-games').flatMap(x=>x.games);
const start=performance.now(),agent=player(Infinity);
function inspect(p,move,s) {
  s.checked++;
  if(p.h||p.k||Math.max(pop(p.a),pop(p.b))>5)return move;
  const r=agent.choose(p);
  assert.ok(r.graph!=null);
  s.solved++;
  if(r.match==null)s.declined++;
  if(r.changedRank)s.changedRank++;
  if(r.move!==move)s.changed++;
  return r.move;
}
const init=()=>({checked:0,solved:0,changed:0,changedRank:0,declined:0});
const report={name,blind:init(),matches:init(),stress:init(),confirmation:init(),diverged:[],sources:{}};
for(const file of ['agents/five.mjs','agents/clock.mjs','agents/guard.mjs','website/master.mjs'])
  report.sources[file]=createHash('sha256').update(readFileSync(file)).digest('hex');
const picks=boards.map((board,i)=>inspect(parse(board),actions[i][0],report.blind));
console.log('blind',report.blind);
function test(key,game,prefix) {
  let p=replay('start',prefix).at(-1);
  for(const m of game.moves) {
    if(p.side===game.seat&&inspect(p,m,report[key])!==m) {
      report.diverged.push([key,game.opening,game.seat,game.opponent??'strong']);
      return;
    }
    p=play(p,m);
  }
  if(game.last)assert.equal(text(p),game.last);
}
for(const g of games)test('matches',g,openings[g.opening].prefix);
console.log('matches',report.matches);
for(const g of get('fortress-games')) {
  const prefix=openings[g.opening].prefix;
  test('stress',{...g,moves:g.moves.slice(prefix.length)},prefix);
}
const audit=get('audit-openings');
for(const opponent of ['classic-reduce','linear-trap','a12-trap']) {
  const rows=lines('final-confirm-'+opponent+'-games').flatMap(x=>x.games);
  assert.equal(rows.length,64);
  for(const g of rows)test('confirmation',g,audit[g.opening].prefix);
  console.log(opponent,report.confirmation);
}
const label=get('final-roots');
report.metrics=aggregate(label,picks).all;
report.seconds=(performance.now()-start)/1000;
report.cpuSeconds=Object.values(process.cpuUsage()).reduce((a,b)=>a+b)/1e6;
report.peakRssKiB=process.resourceUsage().maxRSS;
console.log('stress',report.stress,'diverged',report.diverged,'metrics',report.metrics);
writeFileSync(join(dir,'coverage-five.json'),JSON.stringify(report));
