// Exact no-hand three-against-three graph, built entirely from the board.
// The sign is mover WDL and nonzero magnitude is one plus distance in turns.
import {masks,ALL,low,pop,turns,victim,moved,identity,result} from '../website/rules.mjs';

export function solveThree() {
  const N=2024,L=158*N;
  const sets=new Uint32Array(N),trans=new Uint16Array(N*16),ops=new Uint16Array(N);
  const base=new Uint32Array(N),value=new Int8Array(L),reps=new Uint16Array(158);
  const total=a=>a.reduce((x,v)=>x+v.byteLength,0);
  const permanent=total([trans,base,ops,value]);
  // Fixed-popcount colex rank. The highest point contributes C(i,3).
  function rank(m) {
    const i=31-Math.clz32(m);
    m^=1<<i;
    const j=31-Math.clz32(m);
    return (i*(i-1)*(i-2)/6 + j*(j-1)/2 + low(m^(1<<j)))|0;
  }
  function slot(i,j) {
    let rotations=ops[i];
    let best=trans[(j<<4)+low(rotations)];
    while ((rotations&=rotations-1)) {
      const t=trans[(j<<4)+low(rotations)];
      if(t<best) best=t;
    }
    return base[i]+best;
  }
  function lookup(a,b) {
    if(!Number.isInteger(a)||!Number.isInteger(b)||a<0||b<0||a>ALL||b>ALL||
        (a&b)||pop(a)!==3||pop(b)!==3) throw Error('Expected three per side');
    return value[slot(rank(a),rank(b))];
  }
  let n=0,r=0;
  for(let i=2;i<24;i++) for(let j=1;j<i;j++) for(let k=0;k<j;k++)
    sets[n++]=(1<<i)|(1<<j)|(1<<k);
  for(let i=0;i<N;i++) {
    let best=N;
    for(let s=0;s<16;s++) {
      let m=0;
      for(let bits=sets[i];bits;bits&=bits-1) {
        const p=low(bits),ring=p>>3;
        const x=(s&8?2-ring:ring)*8+(((s&4?-p:p)+2*(s&3))&7);
        m|=1<<x;
      }
      const t=trans[(i<<4)+s]=rank(m);
      if(t<best){best=t;ops[i]=0;}
      if(t===best) ops[i]|=1<<s;
    }
    if(i===best){reps[r]=i;base[i]=r++*N;}
    else base[i]=base[best];
  }
  if(n!==N||r!==158) throw Error('Invalid orbit count');

  // Do not store edges. Every non-capture flight can be reversed unless
  // the last mover now has a mill, in which case that turn had to capture.
  const orbit=new Uint8Array(L),remaining=new Uint16Array(L);
  const queue=new Int32Array(169626),mill=new Uint8Array(N);
  const allocated=permanent+total([sets,reps,orbit,remaining,queue,mill]);
  let tail=0,classes=0,raw=0;
  for(let i=0;i<N;i++) mill[i]=+masks.includes(sets[i]);
  for(let a=0;a<r;a++) {
    const i=reps[a],us=sets[i];
    let threat=0;
    for(const line of masks) if(pop(line&us)===2) threat|=line&~us;
    for(let j=0;j<N;j++) {
      const them=sets[j],id=a*N+j;
      if((us&them)||id!==slot(i,j))continue;
      let fixed=0;
      for(let x=ops[i];x;x&=x-1) fixed+=+(trans[(j<<4)+low(x)]===j);
      const weight=orbit[id]=16/fixed;
      raw+=weight;classes++;
      if(threat&~them) {value[id]=2;queue[tail++]=id;}
      else remaining[id]=54*weight;
    }
  }
  if(classes!==queue.length||raw!==2691920) throw Error('Incomplete quotient');
  let visits=0;
  for(let head=0;head<tail;head++) {
    const id=queue[head],j=id%N;
    if(mill[j])continue;
    const i=reps[(id/N)|0],b=sets[j],empty=ALL^(sets[i]|b);
    const v=value[id],weight=orbit[id];
    for(let origins=b;origins;origins&=origins-1) {
      const pair=b^(origins&-origins);
      for(let ends=empty;ends;ends&=ends-1) {
        const parent=slot(rank(pair|(ends&-ends)),i);
        if(value[parent])continue;
        // A reverse edge represents orbit(child) physical forward edges.
        // Counting only a single representative on both ends is incorrect.
        if(v<0) value[parent]=1-v;
        else {
          if(remaining[parent]<weight) throw Error('Edge count underflow');
          if((remaining[parent]-=weight)>0)continue;
          value[parent]=-1-v;
        }
        queue[tail++]=parent;
      }
    }
    visits+=54;
  }
  if(classes-tail!==269) throw Error('Draw count mismatch');
  return {lookup,allocated,permanent,visits,classes,raw};
}

// A 4v3 capture resets both the literal suffix and clock. Probe on entry only.
export function entry(db) {
  return (a,b,q,ply)=>{
    if(q) return null;
    const v=db.lookup(a,b);
    return v===0?0:Math.sign(v)*(30001-ply-Math.abs(v));
  };
}

// Every decisive continuation under optimal play strictly decreases rank.
// Decline the shortcut when past duplicates could supply an earlier draw.
export function threeMove(db,p) {
  if(p.h||p.k||pop(p.a)!==3||pop(p.b)!==3||p.quiet!==p.past.length) return null;
  const start=performance.now(),list=turns(p);
  if(result(p,list)) throw Error('Game over');
  if(new Set([...p.past,identity(p.a,p.b,p.side)]).size!==p.quiet+1) return null;
  const v=db.lookup(p.a,p.b);
  for(const m of list) {
    const child=victim(m)!==31?-1:db.lookup(p.b,moved(p.a,m));
    const t=child===0?0:Math.sign(-child)-child;
    if(t!==v) continue;
    const d=Math.abs(v)-1;
    return {move:m,score:v&&d+p.quiet<=50?Math.sign(v)*(30000-d):0,
      graph:v,depth:0,nodes:1,leaves:0,ttHits:0,cutoffs:0,probeHits:1,ms:performance.now()-start};
  }
  throw Error('No rank witness');
}
