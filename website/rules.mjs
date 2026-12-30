// M1 wire v1. The hot path uses two 24-bit masks in mover order.
// A move is always a completed turn, with the victim in the high five bits.
export const ALL = 0xffffff, NONE = 31, MAX = 324;
export const points = 'a4 a7 d7 g7 g4 g1 d1 a1 b4 b6 d6 f6 f4 f2 d2 b2 c4 c5 d5 e5 e4 e3 d3 c3'.split(' ');
export const adj = new Int32Array(24), lines = [], masks = [];
export const first = new Int32Array(24), second = new Int32Array(24);
function line(a,b,c) {
  lines.push([a,b,c]);
  const m = 1<<a | 1<<b | 1<<c;
  masks.push(m);
  adj[a] |= 1<<b; adj[c] |= 1<<b; adj[b] |= 1<<a | 1<<c;
  for (const p of [a,b,c]) (first[p] ? second : first)[p] = m ^ (1<<p);
}
for (const r of [0,8,16]) for (let i=0;i<8;i+=2)
  line(r+(i+7)%8, r+i, r+i+1);
for (let i=0;i<8;i+=2) line(i,i+8,i+16);

export function pop(x) {
  x -= x>>>1 & 0x55555555;
  x = (x & 0x33333333) + (x>>>2 & 0x33333333);
  return ((x+(x>>>4) & 0x0f0f0f0f)*0x1010101)>>>24;
}
export function low(x) { return 31-Math.clz32(x&-x); }
export function closes(a,t) {
  return (a&first[t])===first[t] || (a&second[t])===second[t];
}
export function victims(b) {
  let removable=b;
  for (let i=0;i<16;i++) if ((b&masks[i])===masks[i]) removable &= ~masks[i];
  return removable || b;
}

export function generate(a,b,hand,out) {
  const count=pop(a);
  if (count+hand<3) return 0;
  let n=0, eligible=0, origins=hand ? 1<<31 : a;
  const empty=ALL^(a|b);
  while (origins) {
    const f=low(origins), base=a&~(1<<f);
    origins &= origins-1;
    let ends=(hand || count===3) ? empty : empty&adj[f];
    while (ends) {
      const t=low(ends), m=f | t<<5;
      ends &= ends-1;
      if (b && closes(base,t)) {
        if (!eligible) eligible=victims(b);
        for (let v=eligible;v;v&=v-1) out[n++]=m | low(v)<<10;
      } else out[n++]=m | 31<<10;
    }
  }
  return n;
}
export const from=m=>m&31, to=m=>m>>5&31, victim=m=>m>>10;
export const moved=(a,m)=>(a&~(1<<from(m))) | (1<<to(m));
export const left=(b,m)=>b&~(1<<victim(m));
export function notation(m) {
  return (from(m)===NONE?'':points[from(m)]+'–')+points[to(m)]+
    (victim(m)===NONE?'':'×'+points[victim(m)]);
}
export function position(a=0,b=0,h=9,k=9,side=0) {
  if (![a,b,h,k,side].every(Number.isInteger) || a<0 || a>ALL || b<0 || b>ALL ||
      (a&b) || side<0 || side>1 || h<0 || k<0 || pop(a)+h<2 || pop(a)+h>9 ||
      pop(b)+k<3 || pop(b)+k>9 || ((h||k) && h!==k+side)) throw Error('Invalid position');
  return {a,b,h,k,side,quiet:0,past:[]};
}
export function parse(text) {
  if (text==='start') return position();
  if (!/^[\da-f]{6}\/[\da-f]{6}\/\d\d\/[wb]$/i.test(text)) throw Error('Invalid position notation');
  const [w,b,h,s]=text.toLowerCase().split('/');
  return s==='w' ? position(parseInt(w,16),parseInt(b,16),+h[0],+h[1],0)
    : position(parseInt(b,16),parseInt(w,16),+h[1],+h[0],1);
}
const hex=x=>x.toString(16).padStart(6,'0');
export function text({a,b,h,k,side}) {
  return side ? hex(b)+'/'+hex(a)+'/'+k+h+'/b' : hex(a)+'/'+hex(b)+'/'+h+k+'/w';
}
export function key(p) {
  const {a,b,h,k,side}=p;
  return BigInt(side?b:a) | BigInt(side?a:b)<<24n | BigInt(side?k:h)<<48n |
    BigInt(side?h:k)<<52n | BigInt(side)<<56n;
}
export function phase(p) { return p.h?'Place':pop(p.a)===3?'Fly':'Slide'; }
export function turns(p) {
  const list=[];
  generate(p.a,p.b,p.h,list);
  return list;
}
// For quiet plies only, reserves are both zero. Integer identity remains exact
// below 2^49 and includes literal side. Placements and captures reset the suffix.
export function identity(a,b,side) { return a + 16777216*b + 281474976710656*side; }
export function occurrences(p) {
  const id=identity(p.a,p.b,p.side);
  let count=1;
  for (const k of p.past) count+=+(k===id);
  return count;
}
export function result(p,moves=turns(p)) {
  if (pop(p.a)+p.h<3) return 1;
  if (!moves.length) return 2;
  if (occurrences(p)>=3) return 3;
  return p.quiet>=50?4:0;
}
export function advance(p,m) {
  const irreducible=p.h || victim(m)!==NONE;
  return {a:left(p.b,m),b:moved(p.a,m),h:p.k,k:p.h? p.h-1:0,side:p.side^1,
    quiet:irreducible?0:p.quiet+1,
    past:irreducible?[]:p.past.concat(identity(p.a,p.b,p.side))};
}
export function play(p,m) {
  const list=turns(p);
  if (result(p,list) || !list.includes(m)) throw Error('Illegal or expired turn');
  return advance(p,m);
}
export function replay(start,moves) {
  if (!Array.isArray(moves) || moves.length>1024) throw Error('Invalid replay');
  const states=[parse(start)];
  for (const m of moves) states.push(play(states.at(-1),m));
  return states;
}
