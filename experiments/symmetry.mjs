// Optional mover-normalized transposition ordering experiment. History stays literal.
const point=(x,s)=>x===31?31:(((s&8)?2-(x>>3):(x>>3))*8+(((s&4?-x:x)+2*(s&3))&7));
const maps=Array.from({length:8},(_,s)=>Uint8Array.from({length:256},(_,b)=>{
  let v=0;
  for(let i=0;i<8;i++) if (b&(1<<i)) v|=1<<point(i,s);
  return v;
}));
function mask(a,s) {
  const x=maps[s&7],lo=x[a&255],mid=x[(a>>8)&255]<<8,hi=x[a>>16];
  return s&8?(lo<<16|mid|hi):(lo|mid|hi<<16);
}
const translate=Array.from({length:16},(_,s)=>m=>point(m&31,s)|(point(m>>5&31,s)<<5)|(point(m>>10,s)<<10));
export function canonical(a,b) {
  let x=a,y=b,t=0;
  for(let s=1;s<16;s++) {
    const z=mask(a,s);
    if(z>x) continue;
    const w=mask(b,s);
    if(z<x || w<y) { x=z;y=w;t=s; }
  }
  return {a:x,b:y,forward:translate[t],inverse:translate[t&4?t:(t&8)|(-t&3)]};
}
