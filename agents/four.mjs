// Optional analysis for the closed {3,4} × {3,4} graph. No stored position data.
// The independent native certificate checks the two omissions used here:
// 3 against 4 has no losses. 4 against 3 wins only with an immediate capture.
import {adj,ALL,masks,low,pop,closes,victims,turns,moved,left,victim} from '../website/rules.mjs';
import {solveThree} from './three.mjs';

function rank(x,four) {
  let n=0;
  if(four) {
    const t=31-Math.clz32(x);
    x^=1<<t;
    n=t*(t-1)*(t-2)*(t-3)/24;
  }
  const i=31-Math.clz32(x);
  x^=1<<i;
  const j=31-Math.clz32(x);
  return (n+i*(i-1)*(i-2)/6+j*(j-1)/2+low(x^(1<<j)))|0;
}
function pieces(four) {
  const size=four?10626:2024,sets=new Uint32Array(size),rows=[],base=new Int16Array(size);
  const images=new Uint16Array(16*size),ops=new Uint16Array(size);
  let count=0;
  for(let m=four?15:7;m<=ALL;) {
    const i=count++;
    sets[i]=m;
    let best=size;
    for(let s=0;s<16;s++) {
      let x=0;
      for(let bits=m;bits;bits&=bits-1) {
        const p=low(bits),r=p>>3;
        x|=1<<((s&8?2-r:r)*8+(((s&4?-p:p)+2*(s&3))&7));
      }
      const j=images[16*i+s]=rank(x,four);
      if(j<best){best=j;ops[i]=0;}
      if(j===best)ops[i]|=1<<s;
    }
    if(i===best){base[i]=rows.length;rows.push(i);}
    else base[i]=base[best];
    const end=m+(m&-m);
    m=end|(((m^end)>>>2)/(m&-m));
  }
  if(count!==size)throw Error('Endgame masks');
  return {sets,rows,base,images,ops,size,four};
}
function pair(a,b) {
  function slot(i,j) {
    let moves=a.ops[i];
    let best=b.images[16*j+low(moves)];
    while((moves&=moves-1)) {
      const t=b.images[16*j+low(moves)];
      if(t<best)best=t;
    }
    return a.base[i]*b.size+best;
  }
  function mass(id) {
    const i=a.rows[id/b.size|0],j=id%b.size;
    let f=0;
    for(let bits=a.ops[i];bits;bits&=bits-1)f+=+(b.images[j*16+low(bits)]===j);
    return 16/f;
  }
  return {slot,mass,size:a.rows.length*b.size,
    key:(u,v)=>slot(rank(u,a.four),rank(v,b.four)),
    us:id=>a.sets[a.rows[id/b.size|0]],them:id=>b.sets[id%b.size]};
}

// Undo a quiet slide of the second side. Completing a mill would have taken a stone.
function reverse(a,b,add) {
  const empty=ALL^(a|b);
  for(let m=b;m;m&=m-1) {
    const t=low(m);
    if(closes(b,t))continue;
    for(let f=adj[t]&empty;f;f&=f-1)add((b^(1<<t))|(f&-f),a);
  }
}

export function solveFour(three=solveThree()) {
  const t=pieces(false),q=pieces(true),fly=pair(t,q),slide=pair(q,t),both=pair(q,q);
  const wins=new Uint8Array(fly.size),outstanding=new Int16Array(slide.size);
  const losses=new Map(),value44=new Map(),events=Array.from({length:128},()=>[]);
  function win(id,v) {
    if(!wins[id]||wins[id]>v) {wins[id]=v;events[v].push(id);}
  }
  // With three stones, a capturing flight always ends on exactly one full line.
  const allowed=q.sets.map(victims);
  for(let r=0;r<t.rows.length;r++) {
    const i=t.rows[r],a=t.sets[i];
    for(const line of masks)if(pop(a&line)===2) {
      for(let j=0;j<q.size;j++) {
        const b=q.sets[j],id=r*q.size+j;
        if((b&(a|line))||fly.slot(i,j)!==id)continue;
        for(let v=allowed[j];v;v&=v-1) {
          const child=three.lookup(b^(v&-v),line);
          if(child<0)win(id,1-child);
        }
      }
    }
  }
  // A losing four-stone slider must run out of *all* escapes. Every primary
  // move counts once, including a capture which can never be subtracted.
  for(let d=1;d<events.length;d++) {
    for(const id of events[d]) {
      if(wins[id]!==d)continue;
      const weight=fly.mass(id);
      reverse(fly.us(id),fly.them(id),(a,b)=>{
        const parent=slide.key(a,b);
        let n=outstanding[parent];
        if(n===0) {
          for(let men=a;men;men&=men-1)n+=pop(adj[low(men)]&~(a|b));
          n*=slide.mass(parent);
        }
        if(n<weight)throw Error('Reverse edge count');
        outstanding[parent]=n-weight;
        if(n!==weight)return;
        losses.set(parent,-d-1);
        // Generate the previous quiet flights from a single orbit representative.
        const u=slide.us(parent),v=slide.them(parent);
        if(masks.includes(v))return;
        for(let stones=v;stones;stones&=stones-1)
          for(let from=ALL^(u|v);from;from&=from-1)
            win(fly.key((v^(stones&-stones))|(from&-from),u),d+2);
      });
    }
    events[d].length=0;
  }

  // 4 v 4 wins can enter only through a quiet slide to a losing 4 v 4.
  // Start with blocks and states whose every legal action has to capture.
  function forced(a,b) {
    const id=both.key(a,b);
    if(value44.has(id))return;
    let last=0;
    for(const m of turns({a,b,h:0})) {
      const after=moved(a,m);
      const child=victim(m)===31?value44.get(both.key(b,after)):wins[fly.key(left(b,m),after)];
      if(!child||child<0)return;
      last=Math.max(last,child);
    }
    value44.set(id,-last-1);
    events[last+1].push(id);
  }
  for(const i of q.rows) {
    const a=q.sets[i];
    let needed=0;
    for(let men=a;men;men&=men-1) {
      const x=low(men);
      for(let ends=adj[x]&~a;ends;ends&=ends-1)
        if(!closes(a^(1<<x),low(ends)))needed|=ends&-ends;
    }
    if(pop(needed)>4)continue;
    for(const b of q.sets)if(!(a&b)&&(b&needed)===needed)forced(a,b);
  }
  for(let d=1;d<events.length;d++)for(const id of events[d]) {
    const a=both.us(id),b=both.them(id);
    if(value44.get(id)<0)reverse(a,b,(u,v)=>{
      const parent=both.key(u,v);
      if(!value44.has(parent)){value44.set(parent,d+1);events[d+1].push(parent);}
    });
    else reverse(a,b,forced);
  }
  if(losses.size!==3095||value44.size!==188)throw Error('Endgame size');
  function lookup(a,b) {
    const x=pop(a),y=pop(b);
    if(!Number.isInteger(a)||!Number.isInteger(b)||a<0||b<0||a>ALL||b>ALL||
       (a&b)||x<3||x>4||y<3||y>4)throw Error('Endgame domain');
    if(x===3)return y===3?three.lookup(a,b):wins[fly.key(a,b)];
    if(y===4)return value44.get(both.key(a,b))||0;
    const v=losses.get(slide.key(a,b));
    if(v)return v;
    for(let men=a;men;men&=men-1) {
      const f=low(men);
      for(let ends=adj[f]&~(a|b);ends;ends&=ends-1)
        if(closes(a^(1<<f),low(ends)))return 2;
    }
    return 0;
  }
  return {lookup};
}

// Complete-move graph ranking. Deliberately separate from match adjudication.
export function graphMoves(db,p) {
  if(p.h||p.k)throw Error('Unexpected reserves');
  const rank=db.lookup(p.a,p.b);
  return {rank,actions:turns(p).map(m=>{
    const child=victim(m)!==31&&pop(p.b)===3?-1:db.lookup(left(p.b,m),moved(p.a,m));
    return {move:m,rank:child?Math.sign(-child)-child:0};
  })};
}
