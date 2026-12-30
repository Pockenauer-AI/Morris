// Optional teacher-free extension. No entries are stored on disk. A three-stone
// flyer facing five has no losing opponent outside a capture and can only lose
// in two. These simplifications are tested over the entire sector.
import {ALL,pop,low,adj,closes,victims,masks,moved,left,victim,turns} from '../website/rules.mjs';

// Destinations where the slider could take a stone if the opponent left the point open.
function holes(a) {
  let bits=0;
  for(let f=a;f;f&=f-1)
    for(let to=adj[low(f)]&~a;to;to&=to-1)
      if(closes(a^(f&-f),low(to)))bits|=to&-to;
  return bits;
}
function lost(a,b,h=holes(b)) {
  // With at most one hole a quiet flight can always cover it, or keep it covered.
  if(!(h&(h-1)))return false;
  for(let from=a;from;from&=from-1) {
    for(let to=ALL^(a|b);to;to&=to-1) {
      const after=a^(from&-from)^(to&-to);
      if(!closes(after,low(to))) {
        if(!(h&~after))return false;
      } else {
        for(let v=victims(b);v;v&=v-1)
          if(!(holes(b^(v&-v))&~after))return false;
      }
    }
  }
  return true;
}
function flying(a,b,four) {
  let best=0;
  for(const line of masks)if(!(line&b)&&pop(a&line)===2) {
    for(let v=victims(b);v;v&=v-1) {
      const x=four.lookup(b^(v&-v),line);
      if(x<0&&(!best||best>1-x))best=1-x;
    }
  }
  return best||(lost(a,b)?-3:0);
}
function sliding(a,b) {
  if(holes(a)&~b)return 2;
  for(let f=a;f;f&=f-1)for(let t=adj[low(f)]&~(a|b);t;t&=t-1)
    if(lost(b,a^(f&-f)^(t&-t)))return 4;
  return 0;
}

const ring=new Uint8Array(8*256);
for(let s=0;s<8;s++)for(let m=1;m<256;m++)
  ring[256*s+m]=ring[256*s+(m&(m-1))]|1<<(((s&4?-low(m):low(m))+2*s)&7);
function transform(a,s) {
  const offset=(s&7)<<8;
  const x=ring[offset+(a&255)],z=ring[offset+(a>>>16)];
  return (ring[offset+((a>>>8)&255)]<<8)|(s&8?z|(x<<16):x|(z<<16));
}
function key(a,b) {
  let x=a,y=b;
  for(let s=1;s<16;s++) {
    const t=transform(a,s);
    if(t>x)continue;
    const u=transform(b,s);
    if(t<x||u<y){x=t;y=u;}
  }
  return x*16777216+y;
}
function pieces(n,canonical=false) {
  const sets=[];
  for(let m=(1<<n)-1;m<=ALL;) {
    if(!canonical||key(m,0)===m*16777216)sets.push(m);
    const end=m+(m&-m);
    m=end|(((m^end)>>>2)/(m&-m));
  }
  return sets;
}
function reverse(a,b,take,apply) {
  for(let t=a;t;t&=t-1) {
    const j=low(t);
    if(closes(a,j)!==take)continue;
    for(let f=adj[j]&~(a|b);f;f&=f-1)apply(a^(1<<j)^(f&-f),b);
  }
}

// Only decisive 4v5, 5v4 and 5v5 classes have entries. Generate winning
// captures in reverse, then discover losses when all escapes have closed.
function sparse(four) {
  const solved=new Map(),events=Array.from({length:128},()=>[]);
  const rows=[,,null,null,pieces(4,true),pieces(5,true)];
  const score=(a,b)=>solved.get(key(a,b))||0;
  function win(a,b,v) {events[v].push([a,b]);}
  function loss(a,b) {
    const id=key(a,b);
    if(solved.has(id))return;
    let last=0;
    for(const m of turns({a,b,h:0})) {
      const us=left(b,m),them=moved(a,m);
      const child=victim(m)===31||pop(us)+pop(them)===9 ? score(us,them):
        pop(us)===3?flying(us,them,four):four.lookup(us,them);
      if(child<=0)return;
      last=Math.max(last,child);
    }
    solved.set(id,-last-1);
    events[last+1].push([a,b]);
  }
  function origins(a,b,v) {
    if(v>=0)return;
    for(let t=ALL^(a|b);t;t&=t-1) {
      const taken=t&-t,prior=b|taken;
      if(victims(prior)&taken)reverse(a,prior,true,(u,w)=>win(u,w,1-v));
    }
  }
  function captures(n) {
    // Enumerate the side that just closed a mill in its own representative orientation.
    const options=pieces(n===4?4:3);
    for(const a of rows[n]) {
      if(!masks.some(line=>(a&line)===line))continue;
      const h=holes(a);
      if(n===5&&!(h&(h-1)))continue;
      for(const b of options)if(!(a&b)) {
        const v=n===4?four.lookup(b,a):lost(b,a,h)?-3:0;
        if(v<0)origins(a,b,v);
      }
    }
  }
  function initial(n,m) {
    function fill(a,b,left,k) {
      if(!k){loss(a,b);return;}
      while(left) {
        const bit=left&-left;
        left-=bit;
        fill(a,b|bit,left,k-1);
      }
    }
    for(const a of rows[n]) {
      let needed=0;
      for(let f=a;f;f&=f-1)
        for(let t=adj[low(f)]&~a;t;t&=t-1)
          if(!closes(a^(f&-f),low(t)))needed|=t&-t;
      if(pop(needed)<=m)fill(a,needed,ALL^(a|needed),m-pop(needed));
    }
  }
  function propagate() {
    for(let d=1;d<events.length;d++) {
      for(const [a,b] of events[d]) {
        if(d&1)reverse(b,a,false,(u,v)=>win(u,v,d+1));
        else {
          const id=key(a,b);
          if(solved.has(id))continue;
          solved.set(id,d);
          reverse(b,a,false,loss);
        }
      }
      events[d].length=0;
    }
  }
  captures(4);captures(5);
  initial(4,5);initial(5,4);
  propagate();
  // A 5v5 capture wins only if its 4v5 child is lost.
  for(const [id,v] of solved)if(v<0&&pop(id%16777216)===5)
    origins(id%16777216,Math.floor(id/16777216),v);
  initial(5,5);
  propagate();
  return {score,count:solved.size};
}

export function solveFive(four) {
  let table;
  return {lookup(a,b) {
    const n=pop(a),m=pop(b);
    if(!Number.isInteger(a)||!Number.isInteger(b)||a<0||b<0||a>ALL||b>ALL||
      (a&b)||n<3||m<3||n>5||m>5)throw Error('Endgame domain');
    if(n!==5&&m!==5)return four.lookup(a,b);
    if(n===3)return flying(a,b,four);
    if(m===3)return sliding(a,b);
    return (table??=sparse(four)).score(a,b);
  },get count(){return table?.count;}};
}
