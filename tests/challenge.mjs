// Concrete counterexample to perfect play from the usual starting board.
// Drive only Black. White must make every expected move through the public UI.
import {readFileSync,writeFileSync} from 'node:fs';
import {resolve} from 'node:path';
import assert from 'node:assert/strict';
import {chromium,firefox} from '../build/weblab/node_modules/playwright-core/index.mjs';
import {text,points,from,to,victim,notation,result} from '../website/rules.mjs';
import {restore} from '../website/study.mjs';

const file='tests/fixtures/master-loss.json',raw=readFileSync(file,'utf8');
const {states,moves}=restore(raw);
assert.equal(moves.length,60);
assert.equal(text(states[20]),'0e5541/5122a4/00/w');
assert.equal(states[20].quiet,2);
assert.equal(result(states.at(-1)),1);
// Keep the published experiment reproducible after presentation-only releases.
const live=process.argv.includes('--live');
const url=live?'https://morris-ai.pages.dev/':'https://2e46709d.morris-ai.pages.dev/';
const revision=live?'484439c2811709c4be126899dd4dcdce5998450b':'e8dcaf5253442718b813e82a05c0871a2898c049';
const gecko=process.argv.includes('--firefox');
const browser=await (gecko?firefox:chromium).launch({headless:true,timeout:15000,...(gecko?
  {executablePath:resolve('build/browsers/firefox-1589/firefox/firefox.exe')}:
  process.env.MORRIS_CHROME?{executablePath:process.env.MORRIS_CHROME}:{channel:'chrome'})});
const guard=setTimeout(()=>process.exit(2),105000);
const check={browser:browser.version(),commit:null,replies:0,errors:[],offlineRequests:0,exported:false,imported:false};
try {
  const ctx=await browser.newContext({locale:'en-US',viewport:{width:1280,height:840},acceptDownloads:true});
  const page=await ctx.newPage();
  page.setDefaultTimeout(7500);
  page.on('pageerror',e=>check.errors.push(e.message));
  page.on('console',m=>{if(m.type()==='error')check.errors.push(m.text().slice(0,120));});
  const response=await page.goto(url,{waitUntil:'networkidle',timeout:20000});
  assert.equal(response.status(),200);
  check.commit=await page.locator('meta[name=revision]').getAttribute('content');
  assert.equal(check.commit,revision,'Witness targets the five-stone player');
  const click=s=>page.locator(s).click();
  const point=i=>click('[data-point="'+points[i]+'"]');
  const awaitPly=async n=>page.waitForFunction(n=>Number(document.getElementById('moveCount').textContent)===n,n);
  await click('#new');
  for(const [name,value] of [['mode','solo'],['color','1'],['level','master']])
    await click('label:has(input[name="'+name+'"][value="'+value+'"])');
  await click('#chooseForm .primary');
  for(let i=0;i<60;i+=2) {
    await awaitPly(i+1);
    assert.equal(await page.locator('#list [data-ply="'+(i+1)+'"]').textContent(),
      notation(moves[i]),'Unexpected White move on turn '+(i+1));
    check.replies++;
    if(i===0) {
      ctx.on('request',req=>{if(!req.url().startsWith('blob:'))check.offlineRequests++;});
      await ctx.setOffline(true);
    }
    const m=moves[i+1];
    if(from(m)!==31)await point(from(m));
    await point(to(m));
    if(victim(m)!==31)await point(victim(m));
  }
  await awaitPly(60);
  await page.getByText('Game over',{exact:true}).waitFor();
  assert.match(await page.locator('#status').textContent(),/Black wins|You win/);
  if(!await page.locator('#historyPanel').evaluate(el=>el.open))await click('#historyPanel summary');
  const got=page.waitForEvent('download');
  await click('#download');
  const exported=restore(readFileSync(await (await got).path(),'utf8'));
  assert.deepEqual(exported.moves,moves);
  assert.deepEqual(exported.states,states);
  check.exported=true;
  await click('#new');
  await page.locator('#upload').setInputFiles({name:'game.json',mimeType:'application/json',buffer:Buffer.from(raw)});
  await page.locator('#reviewNext').waitFor();
  check.imported=true;
  assert.equal(check.offlineRequests,0);
  assert.deepEqual(check.errors,[]);
  writeFileSync('build/'+(gecko?'firefox-':'')+(live?'live-':'')+'challenge.json',JSON.stringify(check));
  console.log(check);
} finally {clearTimeout(guard);await browser.close();}
