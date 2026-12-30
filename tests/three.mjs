// Validate the actual browser solver output against the teacher-free C++ graph.
// Also regenerate all actions and verify the graph equations using the JS rules.
import {readFileSync,writeFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {performance} from 'node:perf_hooks';
import assert from 'node:assert/strict';
import {solveThree,entry,threeMove} from '../agents/three.mjs';
import {turns,position,advance,result,pop,victim} from '../website/rules.mjs';
import {gzipSync,brotliCompressSync} from 'node:zlib';
const solution=readFileSync('build/teacher/three.bin');
const sha=b=>createHash('sha256').update(b).digest('hex');
assert.equal(sha(solution),'23897697508c36d7c3866c8f26bc536ceb57567f23a4889070d94786f293415d');
const start=performance.now();
const db=solveThree();
const solveMs=performance.now()-start;
console.log(db,solveMs);
assert.throws(()=>db.lookup(1,2));
assert.throws(()=>db.lookup(7+2**32,56));
assert.equal(entry(db)(7,56,1,1),null);
assert.equal(threeMove(db,{...position(7,56,0,0),quiet:2,past:[5,5]}),null);
const N=169626;
const bytes=Buffer.alloc(N),nibbles=Buffer.alloc(N/2),policy=Buffer.alloc(N);
const wdl=Buffer.alloc(Math.ceil(N/4)),rank=Buffer.alloc(N),six=Buffer.alloc(Math.ceil(N*6/8));
const exceptions=Buffer.alloc(N);
const counts=[0,0,0];
let edges=0,removals=0,drawMoves=0,progress=0;
const map=new Map();
for(let i=0;i<N;i++) {
  const a=solution.readUIntLE(i*10,3),b=solution.readUIntLE(i*10+3,3);
  const expected=solution.readInt16LE(i*10+8);
  const v=db.lookup(a,b);
  if(v!==expected) {
    writeFileSync('build/failed-three.json',JSON.stringify({a,b,expected,v}));
    throw Error('Mismatched three-man value '+[i,a,b,expected,v]);
  }
  counts[Math.sign(v)+1]++;
  bytes.writeInt8(v,i);
  wdl[i>>2]|=(Math.sign(v)+1)<<(2*(i%4));
  rank[i]=v===0?0:Math.abs(v)-1;
  nibbles[i>>1]|=(v===0?14:v>0?0:(-v-1)/2)<<(4*(i&1));
  assert.equal(map.has(a+2**24*b),false);
  map.set(a+2**24*b,i);
}
// Exhaust the physical input space including non-minimal images and stabilizers.
let images=0;
const transform=(b,s)=>{
  let t=0;
  for(let j=0;j<24;j++)if(b&(1<<j)) {
    const r=Math.floor(j/8);
    t|=1<<(8*((s&8)?2-r:r)+((24+((s&4)?-j:j)+2*(s%4))%8));
  }
  return t;
};
for (const [k,i] of map) {
  const a=k%2**24,b=Math.floor(k/2**24),orbit=new Set();
  for(let s=0;s<16;s++) {
    const x=transform(a,s),y=transform(b,s);
    assert.ok(x>a||(x===a&&y>=b));
    assert.equal(db.lookup(x,y),bytes.readInt8(i));
    orbit.add(x+2**24*y);
  }
  images+=orbit.size;
}
assert.equal(images,2691920);
const signed=v=>v<0?1-v:v>0?-1-v:0;
const better=(a,b)=>Math.sign(a)>Math.sign(b)||(Math.sign(a)===Math.sign(b)&&a<b);
for(let i=0;i<N;i++) {
  const a=solution.readUIntLE(i*10,3),b=solution.readUIntLE(i*10+3,3),v=bytes.readInt8(i);
  const p=position(a,b,0,0,0),moves=turns(p);
  let best=-1,pick=-1;
  for(let j=0;j<moves.length;j++) {
    edges++;
    const m=moves[j],c=advance(p,m);
    let s;
    if(victim(m)===31) {
      assert.equal(pop(c.a),3);assert.equal(pop(c.b),3);
      s=signed(db.lookup(c.a,c.b));
    } else {
      assert.equal(result(c),1);
      s=2;removals++;
    }
    if(best===-1||better(s,best)) {best=s;pick=j;}
    if(v===s) {progress++;drawMoves+=+(s===0);}
  }
  assert.equal(best,v);
  assert.ok(pick>=0 && pick<64);
  const actual=threeMove(db,p);
  assert.equal(actual.move,moves[pick]);
  assert.equal(actual.score,entry(db)(a,b,0,0));
  if(v===26||v===-27) {
    const aged={...p,quiet:49,past:Array.from({length:49},(_,n)=>n)};
    assert.equal(threeMove(db,aged).score,0);
  }
  policy[i]=pick;
  const z=i*6;
  six[z>>3]|=pick<<(z&7);
  if((z&7)>2)six[(z>>3)+1]|=pick>>(8-(z&7));
  // WDL with winning progress only. Choose first capture if available,
  // otherwise choose move 0 unless an exception is stored.
  if(v>=0&&v!==2) exceptions[i]=pick;
}
assert.equal(edges,9304570);assert.equal(removals,217149);
assert.equal(progress,552024);
assert.deepEqual(counts,[28736,269,140621]);
console.log(edges,progress,counts,performance.now()-start);
const artifacts={};
for(const [name,b] of Object.entries({values:bytes,wdl,rank,nibbles,policy,six,exceptions})) {
  writeFileSync('build/teacher/'+name+'.packed',b);
  artifacts[name]={size:b.length,gzip:gzipSync(b,{level:9}).length,brotli:brotliCompressSync(b).length,sha256:sha(b)};
}
const source=readFileSync('agents/three.mjs');
const summary={solveMs,classes:N,solver:sha(source),sourceBytes:source.length,gzip:gzipSync(source,{level:9}).length,
  scanMs:performance.now()-start,allocated:db.allocated,permanent:db.permanent,visits:db.visits,counts,edges,
  removals,progress,drawMoves,images,artifacts,peakRssKiB:process.resourceUsage().maxRSS};
writeFileSync('build/three-check.json',JSON.stringify(summary,null,2));
console.log(artifacts);
