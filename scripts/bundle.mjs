// Only pure game modules may enter the two browser entry points. No runtime library.
import {readFileSync,lstatSync} from 'node:fs';
import {resolve,dirname,relative,basename,join} from 'node:path';
import {fileURLToPath} from 'node:url';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
import esbuild from '../build/hosting/node_modules/esbuild/lib/main.js';

export const root=resolve(dirname(fileURLToPath(import.meta.url)),'..');
export const web=['app','language','research','study','rules','search','levels','master','parameters','worker'];
const sources=new Set([...web.map(x=>'website/'+x+'.mjs'),
  'agents/compact.mjs','agents/three.mjs','agents/practical.mjs','agents/guard.mjs','agents/four.mjs',
  'agents/five.mjs','agents/clock.mjs']);
const sha=b=>createHash('sha256').update(b).digest('hex');
const read=f=>readFileSync(join(root,f),'utf8');

export const parameters=bytes=>'export const weights='+(bytes?"'"+bytes.toString('base64')+"'":'null')+';\n';
export function approval() {
  const config=JSON.parse(read('configs/release-model.json'));
  const {candidates,hashes}=JSON.parse(read('configs/contenders.json'));
  const {candidate,bytes,sha256}=config;
  assert.ok(candidates.includes(candidate));
  const module=read('website/parameters.mjs');
  if(candidate==='classic-reduce') {
    assert.equal(module,parameters(null));
    assert.equal(bytes,0);assert.equal(sha256,null);
  } else {
    const [,base64]=module.match(/^export const weights='([A-Za-z0-9+/=]+)';\n$/)||[];
    assert.ok(base64);
    const decoded=Buffer.from(base64,'base64');
    assert.equal(module,parameters(decoded));
    assert.equal(decoded.length,bytes);
    assert.ok(bytes>0 && bytes<=16384 && decoded.toString('ascii',0,4)==='MNN1');
    assert.equal(decoded[4],8);
    assert.equal(sha(decoded),sha256);
    assert.equal(sha256,hashes[candidate.split('-')[0]]);
    assert.equal(config.source,'egwy7@a08e2ecd05590ffaf6c045efcac3c5b06b914e10');
    assert.ok(config.approved===true && config.evidence && config.license==='MIT');
    assert.equal(sha(read('docs/EGWY7_LICENSE.txt')),config.notice);
  }
  return {candidate,bytes,sha256};
}

// Optional in-memory substitutions are used only for offline size comparisons.
// This function never writes output. site.mjs always uses the reviewed source.
export async function bundle(overrides=new Map()) {
  assert.equal(esbuild.version,'0.28.2');
  const build=await esbuild.build({
    absWorkingDir:root,entryPoints:['website/app.mjs','website/worker.mjs'],
    bundle:true,format:'esm',target:'es2022',platform:'browser',splitting:true,
    entryNames:'[name]',chunkNames:'rules',outExtension:{'.js':'.mjs'},
    write:false,outdir:'build/site',metafile:true,minify:true,charset:'utf8',
    legalComments:'none',logLevel:'silent',sourcemap:false,
    plugins:[{name:'release-boundary',setup(api) {
      api.onLoad({filter:/.*/},({path})=>{
        const file=relative(root,path).replaceAll('\\','/');
        assert.ok(sources.has(file),'Unreviewed dependency '+file);
        assert.ok(lstatSync(path).isFile());
        const contents=overrides.get(file)??read(file);
        assert.ok(!/\b(?:fetch|XMLHttpRequest|sendBeacon|WebSocket|eval|importScripts|import)\s*\(/.test(contents));
        return {contents,loader:'js',resolveDir:dirname(path)};
      });
    }}]
  });
  assert.equal(build.warnings.length,0);
  for(const [name,input] of Object.entries(build.metafile.inputs)) {
    assert.ok(sources.has(name));
    for(const dep of input.imports)assert.ok(!dep.external&&sources.has(dep.path));
  }
  if(!overrides.size)assert.deepEqual(new Set(Object.keys(build.metafile.inputs)),sources);
  const files=new Map(build.outputFiles.map(f=>[basename(f.path),Buffer.from(f.contents)]));
  assert.deepEqual([...files.keys()].sort(),['app.mjs','rules.mjs','worker.mjs']);
  for(const info of Object.values(build.metafile.outputs))
    for(const imp of info.imports)assert.ok(!imp.external&&basename(imp.path)==='rules.mjs');
  const css=esbuild.transformSync(read('website/style.css'),{loader:'css',minify:true,charset:'utf8',
    target:['chrome110','firefox115','safari16.4'],legalComments:'none',logLevel:'silent'});
  assert.equal(css.warnings.length,0);
  files.set('style.css',Buffer.from(css.code));
  return {files,meta:build.metafile};
}

// Resolve each dependency before naming its consumers. When a release changes
// the worker, the app and HTML must request the new file on their first load.
export function versioned(compiled) {
  const files=new Map(),names={};
  for(const name of ['rules.mjs','worker.mjs','app.mjs','style.css']) {
    let source=compiled.files.get(name).toString('utf8');
    for(const [old,fresh] of Object.entries(names)) {
      if(source.includes('./'+old))source=source.replaceAll('./'+old,'./'+fresh);
    }
    const bytes=Buffer.from(source);
    const fresh=name.replace('.', '-'+sha(bytes).slice(0,16)+'.');
    files.set(fresh,bytes);
    names[name]=fresh;
  }
  for(const [caller,callees] of [['app.mjs',['rules.mjs','worker.mjs']],['worker.mjs',['rules.mjs']]]) {
    const source=files.get(names[caller]).toString('utf8');
    for(const callee of callees)assert.ok(source.includes('./'+names[callee]),caller+' links '+callee);
  }
  return {files,names,version:sha(JSON.stringify(names)).slice(0,20)};
}
