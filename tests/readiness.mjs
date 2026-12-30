// Wait only for an older, well-formed revision on the canonical Pages hostname.
// A mixed build, unexpected response or wrong same-revision body fails immediately.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync} from 'node:fs';
import {setTimeout as delay} from 'node:timers/promises';

const sha=b=>createHash('sha256').update(b).digest('hex');
const url='https://morris-ai.pages.dev/';
async function ready(m,load,wait=()=>delay(3500)) {
  assert.match(m.commit,/^[a-f0-9]{40}$/);
  for(let tries=1;tries<=12;tries++) {
    const {status,href,body}=await load();
    assert.equal(href,url);
    assert.equal(status,200);
    const revisions=[...body.toString('utf8').matchAll(/<meta name="revision" content="([a-f0-9]{40})">/g)];
    assert.equal(revisions.length,1,'Missing or ambiguous release revision');
    if(revisions[0][1]===m.commit) {
      assert.equal(sha(body),m.files['index.html'].sha256,'Wrong production HTML');
      return tries;
    }
    if(tries!==12)await wait();
  }
  throw Error('Production still serves another revision. Check propagation and run --verify.');
}

if(process.argv[2]==='--live') {
  const m=JSON.parse(readFileSync('build/site/public.json'));
  assert.ok(m.public);
  const {chromium}=await import('../build/weblab/node_modules/playwright-core/index.mjs');
  const browser=await chromium.launch({headless:true,timeout:15000,...(process.env.MORRIS_CHROME?
    {executablePath:process.env.MORRIS_CHROME}:{channel:'chrome'})});
  try {
    const n=await ready(m,async()=>{
      const ctx=await browser.newContext({javaScriptEnabled:false,serviceWorkers:'block'});
      try {
        const page=await ctx.newPage();
        await page.route('**/*',r=>r.request().url()===url&&r.request().isNavigationRequest()?
          r.continue():r.abort());
        const response=await page.goto(url,{waitUntil:'domcontentloaded',timeout:12000});
        return {href:response.url(),status:response.status(),body:await response.body()};
      } finally {await ctx.close();}
    });
    console.log('Verified production homepage after',n,'check(s)');
  } finally {await browser.close();}
} else {
  const page=id=>Buffer.from('<meta name="revision" content="'+id+'">');
  const commit='1'.repeat(40),body=page(commit),ok={status:200,href:url,body};
  const m={commit,files:{'index.html':{sha256:sha(body)}}};
  const old={...ok,body:page('2'.repeat(40))};
  const retry=async()=>{};
  let count=0;
  assert.equal(await ready(m,async()=>count++<2?old:ok,retry),3);
  assert.equal(await ready(m,async()=>ok,retry),1);
  await assert.rejects(ready(m,async()=>old,retry),/another revision/);
  for(const sample of [{status:403},{href:url+'other'},{body:Buffer.from('bad')},
      {body:Buffer.concat([body,body])},{body:Buffer.concat([body,Buffer.from('x')])}]) {
    let calls=0;
    await assert.rejects(ready(m,async()=>{calls++;return {...ok,...sample};},retry));
    assert.equal(calls,1);
  }
  console.log('Release readiness and stale revision rejection passed');
}
