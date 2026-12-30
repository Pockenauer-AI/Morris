import * as R from './rules.mjs';

const $=id=>document.getElementById(id);
const names=['White','Black'],tones=['light','dark'];
const xy=R.points.map(t=>[62+(t.charCodeAt(0)-97)*96,62+(7-Number(t[1]))*96]);
const coord=i=>xy[i].join(' ');
const board=$('board'),squares=$('squares');
const modes={mode:'solo',color:0,level:'master'};
let states=[R.position()],moves=[],p=states[0],source=null,pending=[],tip=null;
let levelInfo='',paused=false,failure=false,focus=2,sideAI=false;
let worker=null,ticket=0,timer=0,waiting=null,sound=false,audio;
const cap=s=>s[0].toUpperCase()+s.slice(1);
const bot=side=>modes.mode==='watch'||(modes.mode==='solo'&&modes.color!==side);
const watcher=()=>modes.mode==='watch';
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
    catch { $('audio').title='Audio unavailable';return; }
  }
  sound=!sound;tap();$('audio').setAttribute('aria-pressed',String(sound));
  $('audio').querySelector('use').setAttribute('href',sound?'#sound':'#mute');
};

function stop() {
  ticket++;
  clearTimeout(timer);
  worker?.terminate();worker=null;waiting=null;
}
function clear() { source=null;pending=[];tip=null; }
function interrupted() {
  stop();failure=true;
  render();
}
function request(hint=false) {
  if (!onBoard()||waiting||R.result(p)||failure) return;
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
      levelInfo='Depth '+d.depth+' · '+d.nodes.toLocaleString('en')+' nodes · '+Math.round(d.ms)+' ms';
      const finish=()=>{
        if(id!==ticket||!onBoard()) return;
        waiting=null;
        if(hint) { tip=d.move;render(); }
        else commit(d.move);
      };
      timer=setTimeout(finish,Math.max(0,(hint?0:watcher()?770:430)-(performance.now()-begin)));
    };
    timer=setTimeout(()=>{if(id===ticket) interrupted();},8500);
    worker.postMessage({id,p,level:hint?'master':modes.level});
  } catch {interrupted();}
}
function schedule() {
  if (onBoard()&&!failure&&!R.result(p)&&bot(p.side)&&!paused) request();
}
function commit(m) {
  p=R.play(p,m);
  states.push(p);moves.push(m);clear();tap(R.victim(m)!==31);
  render(true);
  schedule();
}

function square(i) {
  if(sideAI||waiting||failure||R.result(p)) return;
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
    tap();render(true);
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
function draw(last,drop) {
  const placing=p.h>0,taking=!!pending.length;
  const view=taking?R.moved(p.a,pending[0]):p.a;
  const list=taking?pending:R.turns(p);
  const can=!waiting&&!sideAI&&!failure&&!R.result(p);
  const valid=new Set(can?list.map(m=>taking?R.victim(m):placing||source===R.from(m)?R.to(m):R.from(m)):[]);
  const show=$('targets').checked,part=taking?pending[0]:last;
  const showLast=!taking&&last!=null&&$('last').checked;
  $('coordinates').style.display=$('coords').checked?'':'none';
  board.classList.toggle('annotated',$('coords').checked);
  board.classList.toggle('contrast',$('contrast').checked);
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
    const el=cells[i],piece=(view>>i&1)?p.side:(p.b>>i&1)?p.side^1:null;
    const take=taking&&valid.has(i);
    const allowed=valid.has(i)||(!taking&&i===source)||(taking&&i===R.to(pending[0]));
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
    if (drop && part!=null && R.to(part)===i && (taking||R.victim(part)===31)) classes.push('drop');
    el.className=classes.join(' ');
    el.tabIndex=i===focus?0:-1;
    const description=take?'capture':selected?'selected':allowed?(taking?'cancel':piece==null?(placing?'place':'move here'):'select'):'';
    el.setAttribute('aria-label',[R.points[i],piece===null?'empty':names[piece],description].filter(Boolean).join(', '));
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
  row.querySelector('strong').textContent=watcher()?names[i]:bot(i)?'Computer':modes.mode==='solo'?'You':names[i];
  row.querySelector('.role').textContent=bot(i)?cap(modes.level):modes.mode==='solo'?names[i]:'Player '+(i+1);
  row.querySelector('.stock').textContent=remain?remain+' left':stones+' in play';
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
      const empty=document.createElement('p');empty.textContent='Your first move will appear here.';list.append(empty);
    }
    for (let j=0;j<moves.length;j+=2) {
      const row=document.createElement('div');
      for(const value of [(j/2+1)+'.',R.notation(moves[j]),j+1<moves.length?R.notation(moves[j+1]):'']) {
        const item=document.createElement('span');item.textContent=value;row.append(item);
      }
      list.append(row);
    }
    list.scrollTop=list.scrollHeight;
  }
  $('download').disabled=!moves.length;
  $('info').textContent=levelInfo;
}
$('historyPanel').ontoggle=()=>{ $('list').scrollTop=$('list').scrollHeight; };
function render(drop=false) {
  sideAI=bot(p.side);
  const end=R.result(p),taking=!!pending.length;
  const phase=R.phase(p);
  let title=names[p.side]+' to play';
  let prompt=p.h?'Place a stone on an open point.':source===null?'Select one of your stones to move.':
    phase==='Fly'?'Fly to any empty point.':'Select a connected empty point.';
  if(taking) {
    title='Mill formed';
    prompt='Remove one highlighted opposing stone.';
  } else if (end) {
    title=end<=2?names[p.side^1]+' wins':'Draw';
    prompt=['','The opponent has fewer than three stones.','The opponent has no legal move.',
      'The same position occurred three times.','50 turns without a capture.'][end];
  } else if (failure) {
    title='Search stopped';prompt='Select Retry to restart the computer player.';
  } else if (paused&&watcher()) prompt='Paused. Resume to continue the game.';
  else if (waiting==='hint') prompt='Looking for a suggestion…';
  else if (tip!=null) prompt='Suggested move · '+R.notation(tip);
  else if (sideAI) prompt=cap(modes.level)+' is thinking…';
  $('status').textContent=title;
  $('prompt').textContent=prompt;
  $('phase').textContent=end?'Game over':taking?'Capture':{Place:'Placement',Slide:'Movement',Fly:'Flying'}[phase];
  $('phase').classList.toggle('capture',taking);
  $('turn').textContent='Turn '+(moves.length+(end?0:1));
  $('back').disabled=!(taking||source!=null||moves.length>(modes.mode==='solo'&&modes.color===1?1:0));
  $('suggest').disabled=!!end||(!failure&&!watcher()&&(!!waiting||sideAI||taking));
  $('suggest').querySelector('span').textContent=failure?'Retry':watcher()?(paused?'Resume':'Pause'):tip!=null?'Hide':'Hint';
  $('reset').disabled=!moves.length&&!taking&&!waiting;
  draw(moves.at(-1),drop);
  rack(0,end);rack(1,end);history();
}
$('suggest').onclick=()=>{
  if(failure) {failure=false;render();schedule();return;}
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
function reset() {
  stop();clear();levelInfo='';paused=false;failure=false;
  p=R.position();states=[p];moves=[];render();schedule();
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
  $('explain').textContent=({
    gentle:'Looks one move ahead. Good for learning the rules.',
    club:'Plans several moves ahead with a short search.',
    master:'The deepest search. Best for experienced players.'
  })[elements.level.value];
}
$('new').onclick=()=>{
  const elements=$('chooseForm').elements;
  for(const name of ['mode','color','level']) elements[name].value=modes[name];
  setupChange();dialog('setup');
};
$('chooseForm').onchange=setupChange;
$('chooseForm').onsubmit=event=>{
  event.preventDefault();
  const form=new FormData(event.currentTarget);
  modes.mode=form.get('mode');modes.color=Number(form.get('color'));modes.level=form.get('level');
  $('setup').close();
  reset();
};
$('download').onclick=()=>{
  const replay={format:'morris-turns-v1',profile:'std-match-v1',start:'start',players:{...modes},
    moves,notation:moves.map(R.notation),position:R.text(p),result:R.result(p)};
  const link=document.createElement('a');
  link.href=URL.createObjectURL(new Blob([JSON.stringify(replay,null,2)],{type:'application/json'}));
  link.download='morris-game.json';link.click();setTimeout(()=>URL.revokeObjectURL(link.href),1000);
};
document.addEventListener('keydown',e=>{
  if(e.key==='Escape'&&onBoard()&&(pending.length||source!=null||tip!=null)){
    clear();render();
  }
});
function route() {
  const id=['rules','research','about'].includes(location.hash.slice(1))?location.hash.slice(1):'play';
  stop();
  for(const section of document.querySelectorAll('main>section')) section.hidden=section.id!==id;
  for(const a of document.querySelectorAll('nav a')) {
    if(a.hash==='#'+id) a.setAttribute('aria-current','page');
    else a.removeAttribute('aria-current');
  }
  document.title='Nine Men’s Morris · '+({play:'Play',research:'Research',rules:'How to play',about:'Credits & privacy'})[id];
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
route();
