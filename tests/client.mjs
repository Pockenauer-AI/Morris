// End-to-end parity of the emitted Worker versus the fixed-budget unbundled player.
// Both browser engines receive replayable, unlabeled test positions. No teacher access.
import {strict as assert} from 'node:assert';
import {player} from '../website/master.mjs';
import {parse,position,advance,turns,result,victim} from '../website/rules.mjs';
import {samples} from '../website/study.mjs';

export function sample() {
  const fixtures=[position()];
  let seed=41439;
  for(let i=0;i<5;i++) {
    let p=position();
    for(let j=1;j<=52&&!result(p);j++) {
      const ms=turns(p),captures=ms.filter(m=>victim(m)!==31);
      const pool=captures.length?captures:ms;
      seed=(Math.imul(seed,1664525)+1013904223)>>>0;
      p=advance(p,pool[seed%pool.length]);
      if([4,12,17,19,23,29,39].includes(j)&&!result(p))fixtures.push(p);
    }
  }
  return [fixtures.shift(),...samples.map(parse),...fixtures,...samples.map(parse)];
}
export async function probe(page,context,workerName) {
  const boards=sample();
  const agent=player(Infinity);
  const reference=boards.map(p=>agent.choose(p));
  const init=await page.evaluate(async name=>{
    const start=performance.now();
    const w=new Worker(new URL(name,location.href),{type:'module'});
    let expired;
    window.testMove=(id,p)=>new Promise((resolve,reject)=>{
      const s=performance.now();
      expired=setTimeout(()=>reject(new Error('Worker deadline')),9500);
      w.onmessage=e=>{
        clearTimeout(expired);
        if(e.data.id!==id)return reject(Error('Reply id'));
        resolve({...e.data,elapsed:performance.now()-s});
      };
      w.onerror=()=>reject(Error('Worker'));
      w.postMessage({id,level:'master',p});
    });
    window.stopTest=()=>{clearTimeout(expired);w.terminate();delete window.testMove;delete window.stopTest;};
    const rejection=await window.testMove(0,null);
    if(!rejection.error)throw Error('Missing input accepted');
    return performance.now()-start;
  },workerName);
  const network=[];
  const onRequest=req=>network.push(req.resourceType());
  context.on('request',onRequest);
  let observations;
  try {
    await context.setOffline(true);
    observations=await page.evaluate(async boards=>{
      const answers=[];
      for(let i=0;i<boards.length;i++)answers.push(await window.testMove(i+1,boards[i]));
      return answers;
    },boards);
  } finally {
    context.off('request',onRequest);
    await context.setOffline(false);
    await page.evaluate(()=>window.stopTest());
  }
  assert.deepEqual(network,[]);
  const metrics={boards:boards.length,workerStartupMs:init,offlineRequests:network.length,
    equalMoves:0,equalSearches:0,timeLimited:0,nodes:0,depth:0,solved:0};
  const warm=[],solver=[];
  for(let i=0;i<observations.length;i++) {
    const {decision:d,elapsed}=observations[i],r=reference[i],p=boards[i];
    assert.ok(d&&turns(p).includes(d.move)&&d.nodes<=120000);
    metrics.equalMoves+=+(d.move===r.move);
    const same=['move','score','depth','nodes','probeHits','leaves','graph','match','changedRank'].every(k=>d[k]===r[k]);
    if(!same) {
      // Only a genuinely exhausted wall-clock budget may explain less work.
      assert.ok(d.ms>=1090&&d.nodes<r.nodes&&d.depth<=r.depth,'Unexplained search divergence on fixture '+i);
      metrics.timeLimited++;
    } else metrics.equalSearches++;
    if(d.graph!=null) {
      solver.push(elapsed);metrics.solved++;
    } else {
      metrics.nodes+=d.nodes;metrics.depth+=d.depth;
      if(!i)metrics.firstMoveMs=elapsed;
      else warm.push(elapsed);
    }
  }
  const distribution=t=>[.5,.95,1].map(q=>t.slice().sort((a,b)=>a-b)[Math.ceil(q*t.length)-1]);
  metrics.warmMoveMs=distribution(warm);
  metrics.solverMs=solver;
  metrics.meanDepth=metrics.depth/(boards.length-metrics.solved);
  assert.equal(observations[1].decision.graph,26);
  assert.equal(observations[2].decision.graph,0);
  for(const [index,rank] of [26,0,34,10,4,58].entries()) {
    assert.equal(observations[1+index].decision.graph,rank);
    assert.equal(observations.at(index-samples.length).decision.graph,rank);
    assert.equal(observations[1+index].decision.match,Math.sign(rank));
  }
  assert.ok(metrics.solved>=2*samples.length);
  return metrics;
}

// Separate controlled same-origin reloads give a Resource Timing breakdown
// even where automation does not have byte accounting for worker requests.
export async function encodedSizes(page,manifest) {
  const names=Object.keys(manifest.files).filter(f=>f!=='_headers');
  const result=await page.evaluate(async list=>{
    performance.clearResourceTimings();
    const records={};
    for(const name of list) {
      const url=new URL(name==='index.html'?'/':name,location.href).href;
      const response=await fetch(url,{cache:'reload',credentials:'omit'});
      const bytes=await response.arrayBuffer();
      if(!response.ok||response.url!==url)throw Error('Asset fetch '+name);
      const digest=new Uint8Array(await crypto.subtle.digest('SHA-256',bytes));
      const hash=Array.from(digest,x=>x.toString(16).padStart(2,'0')).join('');
      const entry=performance.getEntriesByName(url).filter(e=>e.initiatorType==='fetch').at(-1);
      records[name]={bytes:bytes.byteLength,hash,encoded:entry?.encodedBodySize||null,
                    encoding:response.headers.get('content-encoding')||'identity'};
    }
    return records;
  },names);
  for(const name of names) {
    const m=result[name],r=manifest.files[name];
    assert.equal(m.bytes,r.bytes);
    assert.equal(m.hash,r.sha256);
  }
  return result;
}

// Capture the first successful resource body per path before any cache reuse.
// Missing browser accounting stays unknown. Never infer transfer size from raw JS.
export function transfers(context,url) {
  const first=new Map();
  const listener=response=>{
    if(response.status()!==200||!response.url().startsWith(url))return;
    const name=new URL(response.url()).pathname.slice(1)||'index.html';
    if(first.has(name))return;
    const measure=async()=>{
      await response.finished();
      const request=response.request();
      const size=await request.sizes().catch(()=>({}));
      const h=response.headers();
      const body=size.responseBodySize>0?size.responseBodySize:null;
      return {body,encoding:h['content-encoding']||'identity',length:Number(h['content-length'])||null,
        headers:size.responseHeadersSize>0?size.responseHeadersSize:null};
    };
    first.set(name,measure().catch(()=>({body:null})));
  };
  context.on('response',listener);
  return async()=>{
    context.off('response',listener);
    const files={};
    for(const [name,value] of first)files[name]=await value;
    return files;
  };
}
