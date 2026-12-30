// Render, measure and discard each artifact in memory. No publication or model copies.
import {bundle,parameters,versioned} from '../scripts/bundle.mjs';
import {readFileSync,writeFileSync} from 'node:fs';
import {gzipSync,brotliCompressSync} from 'node:zlib';
import {createHash} from 'node:crypto';
import {basename,join} from 'node:path';
import assert from 'node:assert/strict';
import {createEngine} from '../website/search.mjs';
import {solveThree} from '../agents/three.mjs';

const dir=process.argv[2];
const config=JSON.parse(readFileSync('configs/contenders.json'));
const sha=b=>createHash('sha256').update(b).digest('hex');
const classical=exact=>[
  "import {createEngine,LEVELS} from './search.mjs';",
  exact?"import {solveThree,entry,threeMove} from '../agents/three.mjs';":"",
  "export function player(ms=LEVELS.master.ms){const engine=createEngine();",
  exact?"let solved;const db={lookup(a,b){return (solved??=solveThree()).lookup(a,b);}};":"",
  "const opts={...LEVELS.master,ms"+(exact?",reduce:1,exact:entry(db)":"")+"};",
  "return {choose(p){return "+(exact?"threeMove(db,p)||":"")+"engine.choose(p,opts);}};}"
].join('\n');

const report={node:process.version,step:'esbuild 0.28.2 ES2022, minified, per-file gzip -9 and Brotli defaults',
  code:sha(readFileSync('scripts/bundle.mjs')),programs:{}};
function measure(b) {
  return {bytes:b.length,gzip:gzipSync(b,{level:9}).length,br:brotliCompressSync(b).length,sha256:sha(b)};
}
for(const name of ['classic-base',...config.candidates]) {
  const net=name.split('-')[0];
  const overrides=new Map();
  let weights=0,expanded=0;
  if(net==='classic')overrides.set('website/master.mjs',classical(name!=='classic-base'));
  else {
    const b=readFileSync(join(dir,net+'-8.bin'));
    assert.equal(sha(b),config.hashes[net]);
    overrides.set('website/parameters.mjs',parameters(b));
    weights=b.length;
    expanded=4*(44+(net==='linear'?135+3:579+15));
  }
  const compiled=await bundle(overrides),meta=compiled.meta;
  const {files,names}=versioned(compiled);
  const program={weights,expanded,files:{},sources:{},bytes:0,gzip:0,br:0};
  for(const name of ['worker.mjs','rules.mjs']) {
    const m=measure(files.get(names[name]));
    program.files[name]=m;
    for(const k of ['bytes','gzip','br'])program[k]+=m[k];
  }
  for(const [path,output] of Object.entries(meta.outputs)) {
    if(!program.files[basename(path)])continue;
    for(const [src,info] of Object.entries(output.inputs))
      program.sources[src]=(program.sources[src]||0)+info.bytesInOutput;
  }
  report.programs[name]=program;
  console.log(name,program.bytes,program.gzip,program.br);
}
const three=solveThree();
report.memory={search:createEngine().bytes,pressure:2*32768+4*28,geometry:3*4*24+24,
  solverConstruction:three.allocated,solverPersistent:three.permanent};
report.modules={};
for(const file of ['website/rules.mjs','website/search.mjs','agents/compact.mjs','agents/three.mjs',
    'agents/practical.mjs','agents/four.mjs','agents/five.mjs','agents/clock.mjs','agents/guard.mjs',
    'website/levels.mjs','website/master.mjs','website/worker.mjs']) {
  report.modules[file]=measure(readFileSync(file));
}
writeFileSync(join(dir,'footprint-five.json'),JSON.stringify(report));
