// Check the emitted minified OP01 reader against the independent diagram trace.
import {readFileSync,writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {createHash} from 'node:crypto';
import {gzipSync,brotliCompressSync} from 'node:zlib';
import assert from 'node:assert/strict';
import esbuild from '../build/hosting/node_modules/esbuild/lib/main.js';
import {points,position,turns,moved,left} from '../website/rules.mjs';

const [dir,ns]=process.argv.slice(2),n=Number(ns);
assert.ok([2,3,4,5,6].includes(n));
const raw=readFileSync(join(dir,'verified-'+n+'.json'),'utf8'),verified=JSON.parse(raw);
const sha=b=>createHash('sha256').update(b).digest('hex');
const sizes=b=>({bytes:b.length,gzip:gzipSync(b,{level:9}).length,br:brotliCompressSync(b).length,sha256:sha(b)});
const script=Buffer.from((await esbuild.build({entryPoints:['agents/opening.mjs'],bundle:true,format:'esm',
  platform:'browser',minify:true,target:'es2022',write:false,legalComments:'none'})).outputFiles[0].contents);
const {readOpening}=await import('data:text/javascript;base64,'+script.toString('base64'));
const report={node:process.version,n,source:sha(readFileSync('agents/opening.mjs')),verification:sha(raw),
  code:sizes(script),esbuild:esbuild.version,policy:[]};
const base=2**24;
const maps=[];
for(let flip of [true,false])for(let sign of [1,-1])for(let i=0;i<4;i++) {
  maps.push(points.map(p=>{
    let x=(p.charCodeAt(0)-100)*sign,y=Number(p[1])-4;
    for(let j=0;j<i;j++)[x,y]=[y,-x];
    if(flip) {
      const d=Math.max(Math.abs(x),Math.abs(y));
      x=x/d*(4-d);y=y/d*(4-d);
    }
    const idx=points.indexOf(String.fromCharCode(100+x)+String(y+4));
    assert.ok(idx>=0);
    return 1<<idx;
  }));
}
function convert(mask,map) {
  let bits=0;
  while(mask) {
    bits|=map[31-Math.clz32(mask&-mask)];
    mask&=mask-1;
  }
  return bits;
}
const buf=Buffer.alloc(10);
let start=performance.now();
for(let seat=0;seat<2;seat++) {
  const b=readFileSync(join(dir,'opening-'+n+'-'+seat+'.op1')),ref=verified.seats[seat];
  assert.equal(sha(b),ref.sha256);
  const tamper=Buffer.from(b);tamper[tamper.length-1]^=1;
  await assert.rejects(readOpening(tamper,ref.sha256));
  await assert.rejects(readOpening(b.subarray(0,b.length-1),ref.sha256));
  const setup=performance.now(),{choose,policy}=await readOpening(b,ref.sha256);
  const setupMs=performance.now()-setup;
  const trace=createHash('sha256');
  let images=0;
  assert.equal(policy.size,ref.decisions);
  for(const [id,m] of policy) {
    buf.writeBigUInt64LE(BigInt(id));buf.writeUInt16LE(m,8);trace.update(buf);
    const t=Math.floor(id/(base*base)),a=Math.floor(id/base)%base,other=id%base;
    assert.equal(t%2,seat);
    const h=9-Math.floor(t/2),k=9-Math.ceil(t/2);
    const original=position(a,other,h,k,seat);
    assert.equal(choose(original),m);
    const us=moved(a,m),them=left(other,m);
    const orbit=new Set(maps.map(table=>convert(us,table)*base+convert(them,table)));
    for(const table of maps) {
      const p=position(convert(a,table),convert(other,table),h,k,seat);
      const played=choose(p);
      assert.ok(turns(p).includes(played));
      assert.ok(orbit.has(moved(p.a,played)*base+left(p.b,played)));
      images++;
    }
  }
  const actual=trace.digest('hex');
  assert.equal(actual,ref.trace);assert.equal(images,16*ref.decisions);
  if(seat)assert.equal(choose(position()),null);
  const row={seat,...sizes(b),hashMetadata:32,setupMs,trace:actual,images};
  report.policy.push(row);
  console.log(n,seat,policy.size,images,setupMs);
}
Object.assign(report,{seconds:(performance.now()-start)/1000,peakRssKiB:process.resourceUsage().maxRSS,
  cpuSeconds:Object.values(process.cpuUsage()).reduce((a,b)=>a+b)/1e6});
writeFileSync(join(dir,'opening-js-'+n+'.json'),JSON.stringify(report));
