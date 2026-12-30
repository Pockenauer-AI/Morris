// File import is local. Rebuild every state and discard untrusted annotations.
import {position,pop,parse,text,result,replay,notation} from './rules.mjs';
export const samples=['000112/0000c4/00/w','000105/010202/00/w','000013/080c80/00/w',
  '000311/0000aa/00/w','00003b/000904/00/w','005502/3c0010/00/w'];
export function masksOf(p) {
  return p.side?[p.b,p.a]:[p.a,p.b];
}
export function setup([w,b],side) {
  if(![0,1].includes(side)||![w,b].every(x=>Number.isSafeInteger(x)&&pop(x)>=3&&pop(x)<=9)) {
    throw Error('Place 3 to 9 stones of each color.');
  }
  const p=side?position(b,w,0,0,1):position(w,b,0,0,0);
  if(result(p))throw Error('The player to move must have a legal turn.');
  return p;
}
export function record(states,moves,players) {
  const end=states.at(-1),first=text(states[0]);
  return {format:'morris-turns-v1',profile:'std-match-v1',start:first===text(position())?'start':first,
    players:{...players},moves,notation:moves.map(notation),position:text(end),result:result(end)};
}
export function restore(raw) {
  if(typeof raw!=='string'||raw.length>131072)throw Error('Replay size');
  const data=JSON.parse(raw);
  if(data?.format!=='morris-turns-v1'||data.profile!=='std-match-v1'||typeof data.start!=='string'||
     !Array.isArray(data.moves)||data.moves.length>1024||!data.moves.every(Number.isSafeInteger))
    throw Error('Replay format');
  if(data.start!=='start') {
    const p=parse(data.start);
    if(p.h||p.k||text(setup(masksOf(p),p.side))!==data.start)throw Error('Setup');
  }
  const states=replay(data.start,data.moves),last=states.at(-1);
  if(data.position!==text(last)||data.result!==result(last))throw Error('Replay result');
  return {states,moves:data.moves};
}
