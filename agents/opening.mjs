// Research-only finite policy. The release build never imports this file.
// OP01 order is ascending canonical (mover mask, other mask) at each depth.
import {turns,pop,adj,to,victim,left,moved,position} from '../website/rules.mjs';

const base=2**24,perm=new Uint8Array(4096),inverse=new Uint8Array(16*32);
for(let s=0;s<16;s++) {
  for(let i=0;i<24;i++) {
    const ring=i>>3,slot=((s&4?-i:i)+2*(s%4))&7;
    inverse[32*s+8*((s&8)?2-ring:ring)+slot]=i;
    if(i<8)for(let x=0;x<256;x++)if(x>>i&1)perm[256*s+x]|=1<<slot;
  }
  inverse[32*s+31]=31;
}
function flip(a,s) {
  const offset=s*256,first=perm[offset+(a&255)],last=perm[offset+(a>>16)];
  return (perm[offset+(a>>8&255)]<<8)|(s&8?(first<<16)+last:first+(last<<16));
}
function normalize(a,b) {
  let key=Infinity;
  for(let s=0;s<16;s++) {
    const r=(base*flip(a,s)+flip(b,s))*16+s;
    if(r<key)key=r;
  }
  return key;
}
function priority(m) {
  return (victim(m)===31?16384:0)-1024*pop(adj[to(m)])+to(m)*32+victim(m);
}
function requireOK(ok) { if(!ok)throw Error('Invalid opening strategy'); }

export async function readOpening(binary,expected) {
  const bytes=new Uint8Array(binary);
  const hash=new Uint8Array(await crypto.subtle.digest('SHA-256',bytes));
  requireOK([...hash].map(i=>i.toString(16).padStart(2,'0')).join('')===expected);
  const seat=bytes[4],n=bytes[5];
  requireOK(String.fromCharCode(...bytes.slice(0,4))==='OP01'&&seat<2&&n>=2&&n<=6);
  let at=80;
  function read(width) {
    requireOK(at+width<=8*bytes.length);
    let value=0;
    for(let i=0;i<width;i++,at++)value|=((bytes[at>>3]>>(at&7))&1)<<i;
    return value;
  }
  const policy=new Map();
  let active=new Set([0]);
  const end=2*n+1-seat;
  for(let t=0;t<end;t++) {
    const next=new Set();
    for(const id of Array.from(active).sort((a,b)=>a-b)) {
      const a=Math.floor(id/base),b=id%base;
      let moves=turns({a,b,h:9-Math.floor(t/2)});
      if(t%2===seat) {
        moves.sort((a,b)=>priority(a)-priority(b));
        const ordinal=read(1)?1+read(32-Math.clz32(moves.length-2)):0;
        requireOK(ordinal<moves.length);
        const m=moves[ordinal];
        policy.set(t*base*base+id,m);
        moves=[m];
      }
      for(const m of moves)next.add(Math.floor(normalize(left(b,m),moved(a,m))/16));
    }
    active=next;
  }
  requireOK(policy.size===new DataView(bytes.buffer).getUint32(6,true));
  requireOK(Math.ceil(at/8)===bytes.length&&!read(bytes.length*8-at));
  function choose({a,b,h,k,side}) {
    position(a,b,h,k,side);
    const t=18-h-k;
    if(side!==seat||t>=end)return null;
    const r=normalize(a,b),m=policy.get(t*base*base+Math.floor(r/16));
    if(m===undefined)return null;
    const at=32*(r%16);
    return 31+(inverse[at+to(m)]<<5)+(inverse[at+victim(m)]<<10);
  }
  return {choose,policy};
}
