// Color-relative, invariant to D4 and inner/outer ring exchange.
import {adj,first,second,low,ALL,pop,from,to,victim,closes} from '../website/rules.mjs';
import {features} from '../website/search.mjs';
import {structure} from '../agents/structure.mjs';

export const V=44, P=44;
export function vector(a,b,h,k,out) {
  features(a,b,h,k,out);
  const own=out[0],other=out[14],delta=own-other;
  out[28]=h;out[29]=k;
  out[30]=delta;out[31]=Math.abs(delta);
  out[32]=+(h>0);out[33]=+(h===1);
  out[34]=+(own===4);out[35]=+(other===4);
  out[36]=+(out[8]>0);out[37]=+(out[22]>0);
  out[38]=+(out[8]>=2);out[39]=+(out[22]>=2);
  out[40]=+(out[9]>0);out[41]=+(out[23]>0);
  out[42]=pop(a&0xff00);out[43]=pop(b&0xff00);
  if(out.length===64)structure(a,b,h,k,out);
  return out;
}

// Root-conditioned facts about a legal action. No child value, child input
// vector, principal variation or exact opponent label is a model input.
function local(i,p,us,them,x) {
  if(p===31) {
    for(let n=i;n<i+10;n++) x[n]=0;
    return;
  }
  const neighbors=adj[p],empty=ALL&~(us|them);
  x[i]=pop(neighbors);x[i+1]=pop(neighbors&empty);
  x[i+2]=pop(neighbors&us);x[i+3]=pop(neighbors&them);
  const l=first[p],r=second[p];
  x[i+4]=+((us&l)===l)+ +((us&r)===r);
  x[i+5]=+((them&l)===l)+ +((them&r)===r);
  x[i+6]=+(!(them&l)&&!!(us&l))+ +(!(them&r)&&!!(us&r));
  x[i+7]=+(!(us&l)&&!!(them&l))+ +(!(us&r)&&!!(them&r));
  x[i+8]=+((empty&l)===l)+ +((empty&r)===r);
  x[i+9]=+(p>=8&&p<16);
}
export function actionVector(a,b,h,k,m,x) {
  const f=from(m),t=to(m),v=victim(m),base=a&~(1<<f);
  local(0,t,base,b,x);
  local(10,f,a,b,x);
  local(20,v,b,a,x);
  x[30]=pop(a)+h; x[31]=pop(b)+k;
  x[32]=+(v!==31);x[33]=+(h>0);x[34]=h;x[35]=+(x[30]===3);
  x[36]=+(x[31]===3);x[37]=+(x[31]===4);
  x[38]=+(f!==31 && closes(b,f));
  x[39]=+(!!(adj[t] & (1<<v)));
  let trap=0,pressure=0,unblock=0;
  for(let n=adj[t]&b;n;n&=n-1) {
    const i=low(n);
    if(!(adj[i]&~(a|b|(1<<t)))) trap++;
  }
  const a2=base|1<<t;
  for(let n=adj[t]&~(a2|b);n;n&=n-1)
    if(closes(a2,low(n))) pressure++;
  if(f!==31) for(let n=adj[f]&b;n;n&=n-1)
    if(!(adj[low(n)]&~(a|b))) unblock++;
  x[40]=trap;x[41]=pressure;x[42]=unblock;
  x[43]=+(v!==31 && !!(adj[v]&a2));
  return x;
}
