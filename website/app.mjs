import * as R from './rules.mjs';
import {samples,masksOf,setup,record,restore} from './study.mjs';
import {de,tr,word,localize} from './language.mjs';
import {research} from './research.mjs';

const $=id=>document.getElementById(id);
localize();
const names=[word('White'),word('Black')],tones=['light','dark'];
const xy=R.points.map(t=>[62+(t.charCodeAt(0)-97)*96,62+(7-Number(t[1]))*96]);
const coord=i=>xy[i].join(' ');
const board=$('board'),squares=$('squares');
const modes={mode:'solo',color:0,level:'master',blackLevel:'same'};
let states=[R.position()],moves=[],p=states[0],source=null,pending=[],tip=null;
let levelInfo='',paused=false,failure=false,focus=2,sideAI=false;
let worker=null,ticket=0,timer=0,waiting=null,sound=false,audio;
let retimeMove=null;
let draft=null,cursor=null,insight='',lastSearch=null,seed=Math.floor(Math.random()*2**31);
const reviewing=()=>cursor!==null;
const cap=s=>word(({beginner:'Beginner',gentle:'Easy',regular:'Normal',club:'Club',expert:'Expert',master:'Master'})[s]);
const bot=side=>modes.mode==='watch'||(modes.mode==='solo'&&modes.color!==side);
const watcher=()=>modes.mode==='watch';
const botLevel=side=>watcher()&&side===1&&modes.blackLevel!=='same'?modes.blackLevel:modes.level;
const onBoard=()=>!$('play').hidden&&!document.querySelector('dialog[open]');
const namespace='http://www.w3.org/2000/svg';

function tap(take=false) {
  if(!sound||!audio) return;
  const n=Math.floor(.07*audio.sampleRate);
  const buffer=audio.createBuffer(1,n,audio.sampleRate),data=buffer.getChannelData(0);
  let y=0;
  for(let i=0;i<n;i++) {
    y=.62*y+(Math.random()-.5)*.8;
    data[i]=y*Math.exp(-(take?7:11)*i/n);
  }
  const noise=audio.createBufferSource(),filter=audio.createBiquadFilter();
  noise.buffer=buffer;
  filter.type='bandpass';filter.frequency.value=take?660:1120;
  noise.connect(filter).connect(audio.destination);
  noise.start();
}
$('audio').onclick=async()=>{
  if (!sound) {
    try {audio??=new AudioContext();await audio.resume();}
    catch { $('audio').title=tr('Audio unavailable','Kein Ton verfügbar');return; }
  }
  sound=!sound;tap();$('audio').setAttribute('aria-pressed',String(sound));
  $('audio').querySelector('use').setAttribute('href',sound?'#sound':'#mute');
};

function stop() {
  ticket++;
  clearTimeout(timer);
  retimeMove=null;
  worker?.terminate();worker=null;waiting=null;
}
function clear() { source=null;pending=[];tip=null;insight=''; }
function interrupted() {
  stop();failure=true;
  render();
}
function describe(d,side,hint) {
  const depth=tr('Depth ','Tiefe ')+d.depth;
  const line=d.graph!=null?tr('Solved endgame','Gelöstes Endspiel'):d.casual?tr('Casual move','Freier Zug'):
    depth+' · '+d.nodes.toLocaleString(de?'de-AT':'en')+tr(' nodes',' Knoten');
  levelInfo=names[side]+' · '+line+' · '+Math.round(d.ms)+' ms';
  if(!hint)return;
  if(d.graph!=null) {
    const color=names[d.graph<0?side^1:side],distance=Math.abs(d.graph)-1;
    insight=tr('Exact without clocks · ','Exakt ohne Remisregeln · ')+(d.graph?color+
      tr(' wins in ',' gewinnt in ')+distance+(distance===1?tr(' turn',' Zug'):tr(' turns',' Zügen')):tr('Draw','Remis'));
    if(d.graph&&d.match===0) insight+=tr(' · Draw under match rules',' · Remis nach Spielregeln');
    if(d.changedRank&&d.match>0)insight=tr('Forced win for ','Erzwungener Sieg für ')+color;
  } else if(d.score!=null) {
    const winner=names[d.score<0?side^1:side];
    insight=tr('Estimate · ','Schätzung · ')+(Math.abs(d.score)<24?
      tr('Close position','Ausgeglichen'):winner+tr(' favored',' im Vorteil'))+' · '+depth;
  }
}
function request(hint=false) {
  if (!onBoard()||draft||waiting||R.result(p)||failure) return;
  const id=++ticket;
  waiting=hint?'hint':'ai';
  render();
  const begin=performance.now();
  try {
    worker??=new Worker(new URL('./worker.mjs',import.meta.url),{type:'module'});
    worker.onerror=event=>{
      event.preventDefault();
      if(id===ticket) interrupted();
    };
    worker.onmessage=({data})=>{
      if(id!==ticket||id!==data.id) return;
      clearTimeout(timer);
      if (data.error || !R.turns(p).includes(data.decision?.move)) return interrupted();
      const d=data.decision;
      lastSearch={d,side:p.side};
      describe(d,p.side,hint);
      const finish=()=>{
        if(id!==ticket||!onBoard()) return;
        retimeMove=null;
        waiting=null;
        if(hint) { tip=d.move;render(); }
        else commit(d.move);
      };
      // Count search time toward the interval. Changing speed keeps the same decision.
      const after=ms=>{
        clearTimeout(timer);
        timer=setTimeout(finish,Math.max(0,begin+ms-performance.now()));
      };
      if(!hint&&watcher()&&!paused) {
        retimeMove=()=>after(Number($('watchSpeed').value));
        retimeMove();
      } else after(hint||paused?0:430);
    };
    timer=setTimeout(()=>{if(id===ticket) interrupted();},8500);
    worker.postMessage({id,p,level:hint?'master':botLevel(p.side),seed:seed^Math.imul(moves.length+1,1442695)});
  } catch {interrupted();}
}
function schedule() {
  if (onBoard()&&!draft&&!reviewing()&&!failure&&!R.result(p)&&bot(p.side)&&!paused) request();
}
function commit(m) {
  const alreadyMoved=pending.length>0;
  const removed=R.victim(m)===31?null:cells[R.victim(m)].firstElementChild?.cloneNode(true);
  p=R.play(p,m);
  states.push(p);moves.push(m);clear();tap(R.victim(m)!==31);
  render();
  if(!alreadyMoved)animateTurn(m);
  if(removed&&!reduceMotion.matches) {
    removed.classList.add('depart');
    const [x,y]=xy[R.victim(m)];
    removed.style.left=x/7+'%';removed.style.top=y/7+'%';
    squares.append(removed);
    const animation=removed.animate([{opacity:1,transform:'scale(1)'},{opacity:0,transform:'scale(.42)'}],
      {duration:185,delay:alreadyMoved?0:100,easing:'ease-in',fill:'both'});
    animation.onfinish=()=>removed.remove();
    animation.oncancel=()=>removed.remove();
  }
  schedule();
}
const reduceMotion=matchMedia('(prefers-reduced-motion: reduce)');
function animateTurn(m) {
  if(reduceMotion.matches)return;
  const target=cells[R.to(m)],s=target.firstElementChild;
  if(!s)return;
  const f=R.from(m);
  if(f===31) {
    s.animate([{transform:'scale(1.2) translateY(-9%)',opacity:0},{transform:'scale(.96)',opacity:1},
      {transform:'scale(1)'}],{duration:195,easing:'ease-out'});
  } else {
    const a=cells[f].getBoundingClientRect(),b=target.getBoundingClientRect();
    target.style.zIndex='5';
    const anim=s.animate([{transform:'translate('+(a.x-b.x)+'px,'+(a.y-b.y)+'px)'},{transform:'translate(0,0)'}],
      {duration:222,easing:'cubic-bezier(.22,.62,.27,1)'});
    anim.onfinish=anim.oncancel=()=>target.style.removeProperty('z-index');
  }
}

function square(i) {
  if(draft) {paint(i);return;}
  if(reviewing()||sideAI||waiting||failure||R.result(p)) return;
  if (pending.length) {
    const m=pending.find(m=>R.victim(m)===i);
    if(m!=null) commit(m);
    else if (R.to(pending[0])===i) {clear();render();}
    return;
  }
  const list=R.turns(p);
  if (!p.h && (p.a&(1<<i))) {
    if (list.some(m=>R.from(m)===i)) {
      source=source===i?null:i;
      if (tip!=null && R.from(tip)!==i) tip=null;
      render();
    }
    return;
  }
  const possible=list.filter(m=>R.from(m)===(p.h?31:source) && R.to(m)===i);
  if (!possible.length) return;
  if (R.victim(possible[0])===31) commit(possible[0]);
  else {
    pending=possible;
    if(!possible.includes(tip)) tip=null;
    tap();render();animateTurn(possible[0]);
  }
}

const cells=xy.map(([x,y],i)=>{
  const el=document.createElement('button');
  el.type='button';
  el.style.setProperty('--x',x/7+'%');el.style.setProperty('--y',y/7+'%');
  el.dataset.point=R.points[i];
  el.onclick=()=>square(i);
  el.onfocus=()=>{ cells[focus].tabIndex=-1;focus=i;el.tabIndex=0; };
  el.onkeydown=e=>{
    const d={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]}[e.key];
    if(!d)return;
    e.preventDefault();
    let best=i,distance=Infinity;
    for (let j=0;j<24;j++) {
      const dx=xy[j][0]-x,dy=xy[j][1]-y;
      const along=dx*d[0]+dy*d[1],across=Math.abs(dx*d[1]+dy*d[0]);
      const cost=along+across*6;
      if (along>0 && cost<distance) {best=j;distance=cost;}
    }
    cells[best].focus();
  };
  squares.append(el);
  return el;
});
for (let i=0;i<7;i++) {
  const c=350+91.2*(i-3);
  for(const [x,y,t] of [[c,30,'abcdefg'[i]],[30,c,7-i]]) {
    const node=document.createElementNS(namespace,'text');
    node.setAttribute('x',x);node.setAttribute('y',y);node.textContent=t;
    $('coordinates').append(node);
  }
}
function draw(last) {
  const placing=p.h>0,taking=!!pending.length;
  const view=taking?R.moved(p.a,pending[0]):p.a;
  const list=taking?pending:R.turns(p);
  const can=!draft&&!reviewing()&&!waiting&&!sideAI&&!failure&&!R.result(p);
  const valid=new Set(can?list.map(m=>taking?R.victim(m):placing||source===R.from(m)?R.to(m):R.from(m)):[]);
  const show=$('targets').checked,part=taking?pending[0]:last;
  const showLast=!draft&&!taking&&last!=null&&$('last').checked;
  $('coordinates').style.display=$('coords').checked||draft?'':'none';
  board.classList.toggle('annotated',$('coords').checked||!!draft);
  board.classList.toggle('contrast',$('contrast').checked);
  const arrow=$('hintArrow');
  const showArrow=tip!=null&&!placing&&!taking&&source==null&&!draft;
  arrow.style.display=showArrow?'':'none';
  if(showArrow) {
    const [x,y]=xy[R.from(tip)],[u,v]=xy[R.to(tip)];
    const angle=Math.atan2(v-y,u-x)*180/Math.PI,end=Math.hypot(u-x,v-y)-16;
    arrow.setAttribute('transform','translate('+x+' '+y+') rotate('+angle+')');
    const d='M43 0 H'+end+' m-14 -12 l14 12 -14 12';
    for(const path of arrow.children)path.setAttribute('d',d);
  }
  $('mills').replaceChildren();
  if (taking||showLast) {
    const color=taking?view:p.b;
    R.masks.forEach((mask,l)=>{
      if ((mask&(1<<R.to(part))) && (mask&color)===mask) {
        const [start,,end]=R.lines[l];
        const path=document.createElementNS(namespace,'path');
        path.setAttribute('d','M'+coord(start)+'L'+coord(end));
        $('mills').append(path);
      }
    });
  }
  for (let i=0;i<24;i++) {
    const el=cells[i],piece=draft?((draft[0]>>i&1)?0:(draft[1]>>i&1)?1:null):
      (view>>i&1)?p.side:(p.b>>i&1)?p.side^1:null;
    const take=taking&&valid.has(i);
    const allowed=!!draft||valid.has(i)||(!taking&&i===source)||(taking&&i===R.to(pending[0]));
    const classes=['point'];
    if(allowed) classes.push('valid');
    if(show && valid.has(i) && piece===null) classes.push(placing?'open':'choice');
    if(take) classes.push('take');
    const selected=!taking&&source===i;
    if(selected) classes.push('selected');
    if(!selected&&!take&&showLast) {
      if (i===R.to(last)) classes.push('latest');
      if (i===R.from(last)) classes.push('former');
    }
    if(tip!=null && (taking?R.victim(tip):placing||source!=null?R.to(tip):R.from(tip))===i) classes.push('tip');
    el.className=classes.join(' ');
    el.tabIndex=i===focus?0:-1;
    const description=draft?tr('edit','bearbeiten'):take?tr('capture','schlagen'):selected?tr('selected','ausgewählt'):
      allowed?(taking?tr('cancel','abbrechen'):piece==null?(placing?tr('place','setzen'):tr('move here','hierher ziehen')):tr('select','auswählen')):'';
    const advice=tip==null?'':taking&&R.victim(tip)===i?tr('suggested capture','Schlagvorschlag'):
      !taking&&i===R.from(tip)?tr('suggested stone','vorgeschlagener Stein'):
      !taking&&i===R.to(tip)?tr('suggested destination','vorgeschlagenes Ziel'):'';
    el.setAttribute('aria-label',[R.points[i],piece===null?tr('empty','frei'):names[piece],description,advice].filter(Boolean).join(', '));
    el.setAttribute('aria-disabled',String(!allowed));
    if(el.dataset.color!==String(piece)) {
      el.replaceChildren();
      if(piece!=null) {
        const stone=document.createElement('span');
        stone.className='stone '+tones[piece];
        el.append(stone);
      }
      el.dataset.color=piece;
    }
  }
}
function rack(i,end) {
  const row=$(i?'black':'white'),mine=p.side===i;
  const remain=(mine?p.h:p.k)-(mine&&p.h&&pending.length?1:0);
  const stones=R.pop(mine?p.a:p.b)+(mine&&pending.length&&p.h?1:0);
  row.classList.toggle('current',mine&&!end);
  row.querySelector('strong').textContent=watcher()?names[i]:bot(i)?'Computer':modes.mode==='solo'?tr('You','Du'):names[i];
  row.querySelector('.role').textContent=bot(i)?cap(botLevel(i)):modes.mode==='solo'?names[i]:tr('Player ','Spieler ')+(i+1);
  row.querySelector('.stock').textContent=remain?remain+tr(' left',' übrig'):stones+tr(' in play',' im Spiel');
  const display=remain||stones;
  const rack=row.querySelector('.rack');
  if (rack.dataset.count===String(display)) return;
  rack.dataset.count=display;rack.replaceChildren();
  for(let j=0;j<9;j++){
    const dot=document.createElement('i');
    dot.className=j<display?'stone '+tones[i]:'slot';
    rack.append(dot);
  }
}
function history() {
  const list=$('list');
  if(list.dataset.count!==String(moves.length)) {
    list.dataset.count=moves.length;
    $('moveCount').textContent=moves.length;
    list.replaceChildren();
    if(!moves.length) {
      const empty=document.createElement('p');empty.textContent=tr('Your first move will appear here.','Hier erscheint der erste Zug.');list.append(empty);
    }
    const offset=states[0].side;
    for (let j=-offset;j<moves.length;j+=2) {
      const row=document.createElement('div');
      const number=document.createElement('span');number.textContent=((j+offset)/2+1)+'.';row.append(number);
      for(const n of [j,j+1]) {
        const item=document.createElement('span');
        if(n>=0 && n<moves.length) {
          const button=document.createElement('button');
          button.textContent=R.notation(moves[n]);button.dataset.ply=String(n+1);
          button.setAttribute('aria-label',tr('Review turn ','Zug ansehen ')+(n+1)+', '+names[states[n].side]+' '+button.textContent);
          button.onclick=()=>reviewAt(n+1);
          item.append(button);
        }
        row.append(item);
      }
      list.append(row);
    }
    list.scrollTop=list.scrollHeight;
  }
  $('download').disabled=!moves.length;
  $('review').disabled=!moves.length;
  list.querySelector('[aria-current]')?.removeAttribute('aria-current');
  if(reviewing()) {
    const mark=list.querySelector('[data-ply="'+cursor+'"]');
    if(mark) {
      mark.setAttribute('aria-current','step');
      list.scrollTop=mark.offsetTop-list.clientHeight/2;
    } else list.scrollTop=0;
  }
  $('info').textContent=levelInfo;
  $('drawCount').hidden=!!(p.h||p.k);
  $('drawCount').textContent=tr('Turns without a capture','Züge ohne Schlag')+' '+p.quiet+'/50 · '+
    tr('Position seen','Stellung gesehen')+' '+R.occurrences(p)+'/3';
}
$('historyPanel').ontoggle=()=>{ if(reviewing())history();else $('list').scrollTop=$('list').scrollHeight; };
function render() {
  $('livePanel').hidden=!!draft;$('editPanel').hidden=!draft;
  if(draft) {editStatus();draw(null);return;}
  sideAI=bot(p.side);
  const end=R.result(p),taking=!!pending.length;
  const phase=R.phase(p);
  let title=names[p.side]+tr(' to play',' am Zug');
  let prompt=p.h?tr('Place a stone on an open point.','Setze einen Stein auf einen freien Punkt.'):
    source===null?tr('Select one of your stones to move.','Wähle einen deiner Steine aus.'):
    phase==='Fly'?tr('Fly to any empty point.','Springe auf einen freien Punkt.'):
    tr('Select a connected empty point.','Wähle einen freien Nachbarpunkt.');
  if(taking) {
    title=tr('Mill formed','Mühle!');
    prompt=tr('Remove one highlighted opposing stone.','Entferne einen markierten gegnerischen Stein.');
  } else if (end) {
    title=end<=2?names[p.side^1]+tr(' wins',' gewinnt'):tr('Draw','Remis');
    prompt=tr(['','The opponent has fewer than three stones.','The opponent has no legal move.',
      'The same position occurred three times.','50 turns without a capture.'],
      ['','Die Gegenseite hat weniger als drei Steine.','Die Gegenseite kann nicht mehr ziehen.',
      'Dieselbe Stellung kam dreimal vor.','50 Züge ohne geschlagenen Stein.'])[end];
  } else if (failure) {
    title=tr('Search stopped','Suche beendet');prompt=tr('Select Retry to restart the computer player.','Starte die Suche mit „Erneut“.');
  } else if (waiting==='hint') prompt=tr('Looking for a suggestion…','Suche einen guten Zug …');
  else if (tip!=null) prompt=tr('Suggested move · ','Vorschlag · ')+R.notation(tip);
  else if (reviewing()) prompt=cursor?names[states[cursor-1].side]+tr(' played ',' spielte ')+R.notation(moves[cursor-1]):tr('Starting position','Ausgangsstellung');
  else if (watcher()&&moves.length) prompt=(paused?tr('Paused · ','Pause · '):'')+
    names[p.side^1]+tr(' played ',' spielte ')+R.notation(moves.at(-1));
  else if (paused&&watcher()&&!waiting) prompt=tr('Paused. Step or resume play.','Pausiert. Wähle Einzelzug oder Weiter.');
  else if (sideAI) prompt=cap(botLevel(p.side))+tr(' is thinking…',' denkt nach …');
  $('status').textContent=title;
  $('prompt').textContent=prompt;
  $('insight').textContent=insight;
  $('insight').hidden=!insight||tip==null;
  $('phase').textContent=reviewing()?tr('Review ','Zug ')+cursor+' / '+moves.length:end?tr('Game over','Spielende'):
    taking?tr('Capture','Schlagen'):{Place:tr('Placement','Setzen'),Slide:tr('Movement','Ziehen'),Fly:tr('Flying','Springen')}[phase];
  $('phase').classList.toggle('capture',taking);
  $('turn').textContent=reviewing()?'':tr('Turn ','Zug ')+(moves.length+(end?0:1));
  $('regularActions').hidden=reviewing();
  $('speedControls').hidden=!watcher()||reviewing()||!!end;
  $('stepMove').hidden=!paused||failure;
  $('stepMove').disabled=!!waiting;
  $('reviewBar').hidden=!reviewing();
  $('reviewPrev').disabled=cursor===0;
  $('reviewNext').disabled=cursor===moves.length;
  $('resumeHere').disabled=!!end;
  const hintLabel=failure?tr('Retry','Erneut'):tip!=null?tr('Hide','Ausblenden'):word('Hint');
  $('reviewHint').textContent=hintLabel;
  $('reviewHint').disabled=!!end||!!waiting;
  $('back').disabled=!(taking||source!=null||moves.length>(modes.mode==='solo'&&bot(states[0].side)?1:0));
  $('suggest').disabled=!!end||(!failure&&!watcher()&&(!!waiting||sideAI||taking));
  $('suggest').querySelector('span').textContent=!failure&&watcher()?(paused?tr('Resume','Weiter'):'Pause'):hintLabel;
  $('suggest').querySelector('use').setAttribute('href',failure?'#restart':watcher()?(paused?'#resume':'#pause'):'#hint');
  $('reset').disabled=!moves.length&&!taking&&!waiting;
  draw(reviewing()?moves[cursor-1]:moves.at(-1));
  rack(0,end);rack(1,end);history();
}
$('watchSpeed').onchange=()=>retimeMove?.();
$('stepMove').onclick=()=>{
  if(watcher()&&paused&&!reviewing())request();
};
$('suggest').onclick=()=>{
  if(failure) {failure=false;render();if(paused&&watcher())request();else schedule();return;}
  if(watcher()) {paused=!paused;stop();render();schedule();return;}
  const hide=tip!=null;
  clear();
  if(hide) render();else request(true);
};
$('back').onclick=()=>{
  stop();failure=false;levelInfo='';
  if (pending.length||source!==null) {clear();render();return;}
  if (watcher()) paused=true;
  do {
    moves.pop();states.pop();p=states.at(-1);
  } while (moves.length && modes.mode==='solo' && bot(p.side));
  clear();render();schedule();
};
function reset(root=states[0]) {
  stop();clear();levelInfo='';paused=false;failure=false;
  seed=Math.floor(Math.random()*2**31);
  draft=null;cursor=null;p=root;states=[p];moves=[];render();schedule();
}
function dialog(id) {
  stop();$(id).showModal();render();
}
for (const el of document.querySelectorAll('dialog')) {
  el.querySelector('.icon')?.addEventListener('click',()=>el.close());
  el.addEventListener('close',()=>{render();schedule();});
}
$('prefs').onclick=()=>dialog('settings');
$('reset').onclick=()=>dialog('confirm');
$('keep').onclick=()=>$('confirm').close();
$('again').onclick=()=>{ $('confirm').close();reset(); };
$('settings').onchange=()=>render();
function setupChange() {
  const elements=$('chooseForm').elements;
  $('difficulty').hidden=elements.mode.value==='local';
  $('colors').hidden=elements.mode.value!=='solo';
  const duel=elements.mode.value==='watch';
  $('opponentSetting').hidden=!duel;
  $('setupSpeedSetting').hidden=!duel;
  $('levelCaption').textContent=duel?tr('White strength','Spielstärke Weiß'):word('Computer strength');
  $('explain').textContent=({
    beginner:tr('Mostly plays at random. Try making your first mill.','Spielt meist zufällig. Probiere deine erste Mühle.'),
    gentle:tr('Often overlooks threats and sometimes takes an open mill.','Übersieht oft Gefahren und nutzt gelegentlich eine offene Mühle.'),
    regular:tr('Checks each move, without planning your reply.','Bewertet jeden Zug, ohne deine Antwort einzuplanen.'),
    club:tr('Plans a short sequence and looks for tactics.','Plant kurze Zugfolgen und erkennt taktische Chancen.'),
    expert:tr('Looks deeper for threats and counterplay.','Sucht tiefer nach Drohungen und Gegenangriffen.'),
    master:tr('Deep search and solved endgames. For experienced players.','Tiefe Suche und gelöste Endspiele. Für erfahrene Spieler.')
  })[elements.level.value];
}
$('new').onclick=()=>{
  $('fileError').hidden=true;
  $('setupSpeed').value=$('watchSpeed').value;
  const elements=$('chooseForm').elements;
  for(const name of ['mode','color','level','blackLevel']) elements[name].value=modes[name];
  setupChange();dialog('setup');
};
$('chooseForm').onchange=setupChange;
function saveSettings() {
  const form=new FormData($('chooseForm'));
  modes.mode=form.get('mode');modes.color=Number(form.get('color'));modes.level=form.get('level');
  modes.blackLevel=form.get('blackLevel');
}
$('chooseForm').onsubmit=event=>{
  event.preventDefault();
  saveSettings();
  if(watcher())$('watchSpeed').value=$('setupSpeed').value;
  $('setup').close();
  reset(R.position());
};
$('download').onclick=()=>{
  const replay=record(states,moves,modes);
  const link=document.createElement('a');
  link.href=URL.createObjectURL(new Blob([JSON.stringify(replay,null,2)],{type:'application/json'}));
  link.download='morris-game.json';link.click();setTimeout(()=>URL.revokeObjectURL(link.href),1000);
};
function reviewAt(index) {
  if(index<0||index>=states.length)return;
  stop();clear();levelInfo='';failure=false;
  cursor=index;p=states[index];render();
}
$('review').onclick=()=>reviewAt(0);
$('reviewPrev').onclick=()=>reviewAt(cursor-1);
$('reviewNext').onclick=()=>reviewAt(cursor+1);
$('reviewHint').onclick=()=>{
  const hide=tip!=null;clear();failure=false;
  if(hide)render();else request(true);
};
function leaveReview(branch) {
  if(branch) {
    moves=moves.slice(0,cursor);states=states.slice(0,cursor+1);
    if(watcher())paused=true;
  }
  stop();clear();cursor=null;p=states.at(-1);
  failure=false;levelInfo='';render();schedule();
}
$('reviewExit').onclick=()=>leaveReview(false);
$('resumeHere').onclick=()=>leaveReview(true);
$('load').onclick=()=>{ $('upload').value='';$('upload').click(); };
$('upload').onchange=async()=>{
  const file=$('upload').files[0],id=ticket;
  if(!file)return;
  try {
    if(file.size>131072)throw Error('Size');
    const data=restore(await file.text());
    if(!$('setup').open||id!==ticket)return;
    states=data.states;moves=data.moves;
    modes.mode='local';paused=false;
    $('list').removeAttribute('data-count');
    $('setup').close();
    reviewAt(0);
  } catch {
    $('fileError').hidden=false;
    $('fileError').textContent=tr('That file is not a valid Morris replay. Your current game is unchanged.',
      'Die Datei enthält keine gültige Mühlepartie. Dein Spiel bleibt unverändert.');
  }
};

const editForm=$('editPanel');
function setDraft(pos) {
  draft=masksOf(pos);
  editForm.elements.mover.value=String(pos.side);
  editForm.elements.brush.value='0';
  render();
}
function editStatus() {
  $('editSpeedSetting').hidden=$('practice').value!=='watch';
  const {level,blackLevel}=$('chooseForm').elements;
  const ai=cap(level.value),second=blackLevel.value==='same'?ai:cap(blackLevel.value);
  const options=$('practice').options;
  options[1].textContent=names[0]+tr(' vs ',' gegen ')+ai;
  options[2].textContent=names[1]+tr(' vs ',' gegen ')+ai;
  options[3].textContent=tr('Watch · ','Zusehen · ')+ai+' / '+second;
  $('whiteTotal').textContent=R.pop(draft[0]);
  $('blackTotal').textContent=R.pop(draft[1]);
  try {
    const q=setup(draft,Number(editForm.elements.mover.value));
    $('applyEdit').disabled=false;
    $('editMessage').textContent=names[q.side]+(R.pop(q.a)===3?tr(' can fly.',' darf springen.'):tr(' moves along the lines.',' zieht entlang der Linien.'));
  } catch(e) {
    $('editMessage').textContent=tr(e.message,e.message.startsWith('Place')?'Setze 3 bis 9 Steine pro Farbe.':'Die Seite am Zug braucht einen legalen Zug.');
    $('applyEdit').disabled=true;
  }
}
function paint(i) {
  const mask=1<<i,choice=Number(editForm.elements.brush.value);
  const place=choice!==2 && !(draft[choice]&mask);
  if(place&&R.pop(draft[choice])>=9) {
    $('editMessage').textContent=names[choice]+tr(' already has nine stones.',' hat bereits neun Steine.');
    return;
  }
  draft[0]&=~mask;draft[1]&=~mask;
  if(place)draft[choice]|=mask;
  tap(!place);render();
}
$('editor').onclick=()=>{
  const form=$('chooseForm').elements;
  $('practice').value=form.mode.value==='solo'?form.color.value:form.mode.value;
  $('editSpeed').value=$('setupSpeed').value;
  stop();clear();$('setup').close();setDraft(p);
  window.scrollTo(0,0);$('editTitle').focus({preventScroll:true});
};
$('blank').onclick=()=>setDraft(R.position());
$('sampleWin').onclick=()=>setDraft(R.parse(samples[0]));
$('sampleDraw').onclick=()=>setDraft(R.parse(samples[1]));
$('sampleFly').onclick=()=>setDraft(R.parse(samples[2]));
$('sampleBlock').onclick=()=>setDraft(R.parse(samples[3]));
$('sampleShort').onclick=()=>setDraft(R.parse(samples[4]));
$('sampleLong').onclick=()=>setDraft(R.parse(samples[5]));
$('cancelEdit').onclick=()=>{
  draft=null;render();schedule();$('new').focus({preventScroll:true});
};
editForm.onchange=editStatus;
editForm.onsubmit=e=>{
  e.preventDefault();
  const initial=setup(draft,Number(editForm.elements.mover.value));
  saveSettings();
  const choice=$('practice').value;
  modes.mode=choice==='0'||choice==='1'?'solo':choice;
  if(watcher())$('watchSpeed').value=$('editSpeed').value;
  if(modes.mode==='solo')modes.color=Number(choice);
  reset(initial);window.scrollTo(0,0);
};
document.addEventListener('keydown',e=>{
  if(e.key==='Escape'&&onBoard()&&draft){$('cancelEdit').click();return;}
  if(e.key==='Escape'&&onBoard()&&(pending.length||source!=null||tip!=null)){
    clear();render();
  }
});
function heading() {
  const section=location.hash.slice(1);
  const titles={play:word('Play'),research:word('Research'),rules:word('How to play'),about:word('Credits & privacy')};
  document.title=word('Nine Men’s Morris')+' · '+(Object.hasOwn(titles,section)?titles[section]:titles.play);
}
function setLanguage(german) {
  localize(german,true);heading();
  research();
  names[0]=word('White');names[1]=word('Black');
  $('list').removeAttribute('data-count');
  if(levelInfo&&lastSearch)describe(lastSearch.d,lastSearch.side,tip!=null);
  setupChange();render();
}
$('language').onclick=()=>setLanguage(!de);
$('locale').onchange=e=>setLanguage(e.currentTarget.value==='de');
function route() {
  const id=['rules','research','about'].includes(location.hash.slice(1))?location.hash.slice(1):'play';
  stop();
  for(const section of document.querySelectorAll('main>section')) section.hidden=section.id!==id;
  for(const a of document.querySelectorAll('nav a')) {
    if(a.hash==='#'+id) a.setAttribute('aria-current','page');
    else a.removeAttribute('aria-current');
  }
  heading();
  window.scrollTo(0,0);
  render();schedule();
}
window.addEventListener('hashchange',route);
document.addEventListener('visibilitychange',()=>{
  if(document.hidden&&watcher()&&!paused) {stop();paused=true;render();}
});
for (const box of document.querySelectorAll('[data-diagram]')) {
  const kind=box.dataset.diagram;
  const [white,black,origin,target]={
    place:[[1,3],[11,4],-1,2],take:[[1,2,3],[11,4,0],-1,0],
    slide:[[10,8,7,0],[4,11,13,16],10,2],fly:[[1,3,14],[11,16,4,13],14,2]
  }[kind];
  const glyphs=xy.map(([x,y],i)=>{
    const fill=white.includes(i)?'#fffdf1':black.includes(i)?'#1b463b':'#785a34';
    const radius=white.includes(i)||black.includes(i)?34:10;
    return '<circle cx="'+x+'" cy="'+y+'" r="'+radius+'" fill="'+fill+'" stroke="#674a2e" stroke-width="4"/>';
  }).join('');
  const [x,y]=xy[target];
  const mark=kind==='take'?'#af3925':'#187563';
  const highlight='<circle cx="'+x+'" cy="'+y+'" r="46" fill="none" stroke="'+mark+'" stroke-width="11"/>';
  const trail=origin===-1?'':'<path d="M'+coord(origin)+'L'+coord(target)+'" stroke="#187563" stroke-width="12" stroke-dasharray="16 14"/>';
  box.innerHTML='<svg aria-hidden="true" viewBox="0 0 700 700"><rect width="700" height="700" rx="32" fill="#efd29e"/><use href="#network" stroke="#785a34" stroke-width="8" fill="none"/>'+trail+glyphs+highlight+'</svg>';
}
$('research').addEventListener('click',event=>{
  const action=event.target.closest('button[data-puzzle]');
  if(!action)return;
  const elements=$('chooseForm').elements;
  elements.mode.value='local';elements.color.value='0';elements.level.value='master';
  elements.blackLevel.value='same';$('practice').value='local';
  $('editSpeed').value=$('watchSpeed').value;
  stop();clear();setDraft(R.parse(samples[Number(action.dataset.puzzle)]));
  location.hash='play';
});
research();route();
