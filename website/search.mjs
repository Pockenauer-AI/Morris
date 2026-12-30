// Standalone negamax. Both the browser worker and Node experiments use this file.
import {adj,ALL,MAX,first,second,masks,generate,left,moved,from,to,victim,identity,
        low,pop,result,turns,closes} from './rules.mjs';

const MATE=30000, INF=32000, STOP=Symbol('budget'), STRIDE=MAX, LIMIT=64;
const CENTER=0x005500, SIDE=0x555555;
const grade=new Int8Array(24);
for (let i=0;i<24;i++) grade[i]=pop(adj[i])-2;

// Features for a single color. Playable threats cannot break their own pair.
// A fly can close any open pair by moving the third man.
export const WIDTH=14;
function profile(a,b,h,out,i) {
  const count=pop(a),empty=ALL^(a|b),fly=!h && count===3;
  let closed=0,open=0,attacks=0,protectedMask=0,links=0,loose=0;
  let threats=0,forks=0,access=0,blocked=0,freedom=0,shuttles=0;
  for (let j=0;j<16;j++) {
    const m=masks[j],c=a&m;
    if (c===m) {
      closed++;
      protectedMask|=m;
    } else if (c && (c&(c-1))) {
      links++;
      if (!(b&m)) {
        const gap=m^c;
        forks+=+(!!(threats&gap));
        threats|=gap;
        open++;
        const sources=adj[low(gap)] & a & ~m;
        if (h || fly || sources) {
          access|=gap;
          attacks+=h||fly?1:pop(sources);
        }
      }
    } else if (c && !(m&b)) loose++;
  }
  for (let stones=a;stones;stones&=stones-1) {
    const f=low(stones),dest=adj[f]&empty;
    freedom+=pop(dest);
    blocked+=+(dest===0);
    if ((1<<f)&protectedMask && (dest&access)) {
      for (let ends=dest&access;ends;ends&=ends-1)
        if (closes(a^(1<<f),low(ends))) shuttles++;
    }
  }
  out[i]=count+h; out[i+1]=closed; out[i+2]=open; out[i+3]=attacks;
  out[i+4]=fly?8:freedom; out[i+5]=fly?0:blocked; out[i+6]=links;
  out[i+7]=forks; out[i+8]=pop(access); out[i+9]=shuttles;
  out[i+10]=pop(a&SIDE); out[i+11]=pop(a&CENTER); out[i+12]=loose;
  out[i+13]=+fly;
}
export function features(a,b,h,k,out=new Int32Array(WIDTH*2)) {
  profile(a,b,h,out,0);
  profile(b,a,k,out,WIDTH);
  return out;
}
const PLACE=[145,6,12,4,3,-4,4,9,13,10,5,8,2,0];
const SLIDE=[142,4,7,9,7,-6,3,4,17,28,2,4,1,65];
export function heuristic(f,h) {
  const w=h?PLACE:SLIDE;
  let score=0;
  for(let i=0;i<WIDTH;i++) score+=w[i]*(f[i]-f[WIDTH+i]);
  // The mover has the first chance to close a pair. This is a soft bonus.
  return score + (f[8]?75:0) - (f[WIDTH+8]?17:0) + 4;
}
export function evaluate(a,b,h,k) {return heuristic(features(a,b,h,k),h);}

export const LEVELS=Object.freeze({
  gentle:{nodes:360,ms:90,maxDepth:1,q:0},
  club:{nodes:6000,ms:300,maxDepth:8,q:0},
  master:{nodes:120000,ms:1100,maxDepth:16,q:0}
});
export function createEngine(bits=16) {
  if (!Number.isInteger(bits)||bits<8||bits>21) throw Error('Bad table size');
  const count=1<<bits,mask=count-1;
  const keysA=new Int32Array(count),keysB=new Int32Array(count);
  const scores=new Int16Array(count),depths=new Uint8Array(count),bounds=new Uint8Array(count);
  const hashMoves=new Uint16Array(count);
  const pool=new Uint16Array(LIMIT*STRIDE),priority=new Int32Array(pool.length);
  const history=new Int32Array(2*1024),killer=new Uint16Array(LIMIT);
  const path=new Float64Array(50+LIMIT),scratch=new Int32Array(2*WIDTH);
  const buffers=[keysA,keysB,scores,depths,bounds,hashMoves,pool,priority,history,killer,path,scratch];
  const bytes=buffers.reduce((sum,b)=>sum+b.byteLength,0);
  const slots=Array.from({length:LIMIT},(_,i)=>pool.subarray(i*STRIDE,(i+1)*STRIDE));
  let nodes,leaves,ttHits,cutoffs,deadline,nodeLimit,maxQ,table,order,pvs;
  let rootMove,scorer,customOrder,exact,symmetry,rootDepth,probeHits,reduce,bonus,reduced,reopened;
  function value(a,b,h,k) {
    leaves++;
    if (scorer) return scorer(a,b,h,k);
    return heuristic(features(a,b,h,k,scratch),h);
  }
  function visit(a,b,h,k,side,q,ply,depth,alpha,beta) {
    if (nodes>=nodeLimit || (!(nodes&255) && performance.now()>=deadline)) throw STOP;
    nodes++;
    if (pop(a)+h<3) return ply-MATE;
    const moves=slots[ply],leaf=depth<=-maxQ;
    let n=0;
    if(!leaf) {
      n=generate(a,b,h,moves);
      if (!n) return ply-MATE;
    } else if(!h && pop(a)>3) {
      // A leaf must still see a blockade, even on the clock boundary.
      let origins=a;
      while(origins && !(adj[low(origins)]&~(a|b))) origins&=origins-1;
      if(!origins) return ply-MATE;
    }
    if (!h) {
      const cursor=50+ply,id=identity(a,b,side);
      path[cursor]=id;
      if (q>=50) return 0;
      if (q>=8) {
        let repeats=1;
        for (let i=4;i<=q;i+=2)
          if (path[cursor-i]===id && ++repeats===3) return 0;
      }
      if (exact && ply && pop(a)===3 && pop(b)===3) {
        const v=exact(a,b,q,ply);
        if (v!=null) { probeHits++;return v; }
      }
    }
    if(leaf) return value(a,b,h,k);
    const tactical=depth<=0;
    let best=-INF,bestMove=0;
    if (tactical) {
      const stand=value(a,b,h,k);
      if (stand>=beta) return stand;
      // Stand pat is a quiescence estimate. Zugzwang remains a source of error.
      best=stand;
      if (stand>alpha) alpha=stand;
    }
    let ka=a|(h<<24), kb=b|(k<<24),hit=0,index=0,hashMove=0,transform=null;
    const original=alpha;
    if (table && !tactical) {
      if (symmetry) {
        transform=symmetry(a,b);
        ka=transform.a | h<<24; kb=transform.b | k<<24;
      }
      index=(Math.imul(ka,0x9e3779b1)^Math.imul(kb,0x85ebca77))>>>0;
      index=(index^(index>>>16)) & mask;
      if (keysA[index]===ka && keysB[index]===kb) {
        hit=bounds[index];
        hashMove=transform?transform.inverse(hashMoves[index]):hashMoves[index];
        // Nonempty reversible histories may differ. Only reuse the move there.
        if (ply && !q && hit && depths[index]>=depth) {
          const s=scores[index],score=s>29000?s-ply:s< -29000?s+ply:s;
          if (hit===1 || (hit===2 && score>=beta) || (hit===3 && score<=alpha)) {
            ttHits++;
            return score;
          }
        }
      }
    }
    const offset=ply*STRIDE;
    const slot=side<<10;
    let used=0;
    for (let i=0;i<n;i++) {
      const m=moves[i],v=victim(m);
      if (tactical && v===31) continue;
      const t=to(m);
      let rating=0;
      if (order) {
        if (m===hashMove) rating=100000000;
        else {
          const hist=history[slot+(m&1023)];
          rating=hist+(grade[t]<<1);
          if (v!==31) rating+=1000000+grade[v]*6;
          if (closes(b,t)) rating+=50000;
          if (killer[ply]===m) rating+=10000;
          if (customOrder) rating+=customOrder(a,b,h,k,m,ply,depth);
        }
      }
      moves[used]=m;
      priority[offset+used++]=rating;
    }
    for (let i=0;i<used;i++) {
      if (order) {
        let pivot=i;
        for(let j=i+1;j<used;j++)
          if (priority[offset+j]>priority[offset+pivot]) pivot=j;
        if (pivot!==i) {
          const swap=moves[pivot]; moves[pivot]=moves[i]; moves[i]=swap;
          priority[offset+pivot]=priority[offset+i];
        }
      }
      const m=moves[i], na=left(b,m),nb=moved(a,m);
      const nq=h||victim(m)!==31?0:q+1;
      const nk=h?h-1:0;
      const bump=!ply&&bonus?bonus[m]:0;
      const lo=bump&&Math.abs(alpha)<29000?alpha-bump:alpha;
      const hi=bump&&Math.abs(beta)<29000?beta-bump:beta;
      let s,full=true;
      if (reduce && ply && depth>=3 && i>=(reduce===1?5:3) && victim(m)===31 &&
          !closes(b,to(m)) && m!==killer[ply]) {
        reduced++;
        const skip=reduce>1&&depth>=5&&i>=9?2:1;
        s=-visit(na,nb,k,nk,side^1,nq,ply+1,depth-1-skip,-lo-1,-lo);
        full=s>lo;
        if(full)reopened++;
      }
      if(full) {
        if (pvs && i>0 && depth>1 && hi>lo+1) {
          s=-visit(na,nb,k,nk,side^1,nq,ply+1,depth-1,-lo-1,-lo);
          if (s>lo && s<hi)
            s=-visit(na,nb,k,nk,side^1,nq,ply+1,depth-1,-hi,-lo);
        } else {
          s=-visit(na,nb,k,nk,side^1,nq,ply+1,depth-1,-hi,-lo);
        }
      }
      if(bump&&Math.abs(s)<29000) s+=bump;
      if (s>best) {
        best=s;
        bestMove=m;
        if (!ply) rootMove=m;
      }
      if (s>alpha) alpha=s;
      if (alpha>=beta) {
        cutoffs++;
        if (depth>0 && victim(m)===31) {
          killer[ply]=m;
          const i=slot+(m&1023);
          history[i]=Math.min(8000,history[i]+depth*depth);
        }
        break;
      }
    }
    if (!tactical && table && bestMove) {
      keysA[index]=ka; keysB[index]=kb;
      hashMoves[index]=transform?transform.forward(bestMove):bestMove;
      depths[index]=depth;
      scores[index]=best>29000?best+ply:best< -29000?best-ply:best;
      bounds[index]=q?0:best>=beta?2:best<=original?3:1;
    }
    return best;
  }
  function choose(p,opts=LEVELS.master) {
    const start=performance.now();
    const legal=turns(p);
    if (result(p,legal)) throw Error('Game over');
    const {maxDepth=15,ms=Infinity,nodes:budget=25000,q=1}=opts;
    if (![maxDepth,q,budget].every(Number.isSafeInteger) || maxDepth<1 || q<0 ||
        maxDepth+q>=LIMIT || budget<1 || !(ms>0) || p.quiet!==p.past.length)
      throw Error('Invalid search options or history');
    nodeLimit=budget;maxQ=q;deadline=start+ms;
    order=opts.order!==false;table=opts.table!==false;pvs=opts.pvs!==false;
    scorer=opts.scorer;customOrder=opts.customOrder;exact=opts.exact;symmetry=opts.symmetry;
    reduce=opts.reduce||0;bonus=opts.bonus;
    const band=opts.aspiration||0;
    if(![0,1,2].includes(reduce)||!Number.isInteger(band)||band<0||band>500||
       bonus&&(!(bonus instanceof Int16Array)||bonus.length!==32768)) throw Error('Bad search controls');
    path.set(p.past,50-p.quiet);
    keysA.fill(0);keysB.fill(0);history.fill(0);killer.fill(0);
    nodes=leaves=ttHits=cutoffs=probeHits=reduced=reopened=0;
    let move=legal[0],depth=0,score=null;
    try {
      for (rootDepth=1;rootDepth<=maxDepth;rootDepth++) {
        const banded=band&&rootDepth>=3;
        const lo=banded?score-band:-INF,hi=banded?score+band:INF;
        let s=visit(p.a,p.b,p.h,p.k,p.side,p.quiet,0,rootDepth,lo,hi);
        if(banded&&(s<=lo||s>=hi))
          s=visit(p.a,p.b,p.h,p.k,p.side,p.quiet,0,rootDepth,-INF,INF);
        if (!legal.includes(rootMove)) throw Error('Bad root move');
        move=rootMove;score=s===0?0:s;depth=rootDepth;
        if (Math.abs(s)>29000) break;
      }
    } catch (e) {
      if (e!==STOP) throw e;
    }
    return {move,score,depth,nodes,leaves,ttHits,cutoffs,probeHits,reduced,reopened,ms:performance.now()-start};
  }
  return {choose,bytes};
}
