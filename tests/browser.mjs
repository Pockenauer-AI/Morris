// Production-like browser regression. Only our emitted files are served.
// Run with the local project copy of Playwright Core and an installed Chrome.
import http from 'node:http';
import {readFileSync,writeFileSync,existsSync} from 'node:fs';
import {resolve,join,extname} from 'node:path';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
import {chromium} from '../build/weblab/node_modules/playwright-core/index.mjs';
import {position,play,turns,result,points,from,to,victim,replay,text} from '../website/rules.mjs';
const arg=process.argv[2]||'preview',live=arg.startsWith('https://');
const quick=process.argv.includes('--quick');
const snap=process.argv.includes('--snap');
const base=resolve('build',live?'public':arg);
const manifest=JSON.parse(readFileSync(base+'.json'));
const pages=['/','/index.html'];
const mime={'.html':'text/html; charset=utf-8','.css':'text/css','.mjs':'text/javascript',
            '.svg':'image/svg+xml','.woff2':'font/woff2','.txt':'text/plain; charset=utf-8'};
const headers=Object.fromEntries(readFileSync(join(base,'_headers'),'utf8').trim().split('\n').slice(1).map(l=>{
  const i=l.indexOf(':');return [l.slice(0,i).trim(),l.slice(i+1).trim()];
}));
let url,server,browser;
const metrics={commit:manifest.commit,live,requests:[],errors:[],screens:{},games:[]};
const guard=setTimeout(()=>{console.error('Timeout');process.exit(2);},160000);
const sha=b=>createHash('sha256').update(b).digest('hex');
try {
  if(live) {
    assert.match(arg,/^https:\/\/morris-ai[a-z0-9-]*\.pages\.dev\/?$/);
    url=new URL(arg).href;
  } else {
    server=http.createServer((req,res)=>{
      const file=pages.includes(req.url)?'index.html':req.url.slice(1);
      if(!Object.hasOwn(manifest.files,file)||file==='_headers') {res.writeHead(404);res.end();return;}
      res.writeHead(200,{...headers,'Content-Type':mime[extname(file)]});
      res.end(readFileSync(join(base,file)));
    });
    await new Promise(ok=>server.listen(0,'127.0.0.1',ok));
    url='http://127.0.0.1:'+server.address().port+'/';
  }
  const opts={headless:true,channel:'chrome',timeout:15000};
  if(process.env.MORRIS_CHROME) {delete opts.channel;opts.executablePath=process.env.MORRIS_CHROME;}
  browser=await chromium.launch(opts);
  metrics.browser=browser.version();
  const context=await browser.newContext({viewport:{width:1440,height:920},acceptDownloads:true});
  const page=await context.newPage();
  page.setDefaultTimeout(5000);
  page.on('pageerror',e=>metrics.errors.push(e.message));
  page.on('console',m=>{if(m.type()==='error')metrics.errors.push(m.text().slice(0,230));});
  context.on('request',req=>{
    if(req.url().startsWith('blob:')) return;
    if(!req.url().startsWith(url)) metrics.errors.push('Unexpected request origin');
    metrics.requests.push(new URL(req.url()).pathname);
  });
  context.on('response',r=>{if(r.status()>=400)metrics.errors.push([r.status(),new URL(r.url()).pathname]);});
  const start=performance.now();
  const response=await page.goto(url,{waitUntil:'networkidle',timeout:30000});
  assert.equal(response.status(),200);
  assert.equal(await page.locator('meta[name=revision]').getAttribute('content'),manifest.commit);
  assert.equal(await page.locator('.point').count(),24);
  metrics.readyMs=performance.now()-start;
  const click=async selector=>page.locator(selector).click();
  const point=async i=>click('[data-point="'+points[i]+'"]');
  async function snapshot(id,width,height) {
    await page.setViewportSize({width,height});
    await page.evaluate(()=>document.fonts.ready);
    await page.waitForTimeout(100);
    const layout=await page.evaluate(()=>{
      const r=document.querySelector('#board').getBoundingClientRect();
      return {scroll:document.body.scrollWidth,inner:innerWidth,board:r.width,
        screenBottom:r.bottom,controls:document.getElementById('new').getBoundingClientRect().bottom};
    });
    metrics.screens[id]=layout;
    assert.ok(layout.scroll<=width,'horizontal overflow '+id);
    await page.locator('#squares .depart').first().waitFor({state:'detached'});
    await page.evaluate(()=>Promise.all(document.getAnimations().filter(a=>
      Number.isFinite(a.effect?.getTiming().iterations)).map(a=>a.finished.catch(()=>{}))));
    for (const stone of await page.locator('#play:not([hidden]) #squares .point .stone').all()) {
      const {width:w,height:h}=await stone.boundingBox();
      assert.ok(w>layout.board*.08 && w<layout.board*.12 && Math.abs(w-h)<1,
        'Rendered stone size '+[id,w,h,layout.board]);
    }
    await page.screenshot({path:'build/'+id+'.png',fullPage:true,animations:'disabled'});
  }
  await snapshot('desktop',1440,920);
  await snapshot('phone',390,844);
  await snapshot('small',320,705);
  await snapshot('tablet',820,1080);
  await page.setViewportSize({width:1280,height:800});
  async function setup(mode,level='gentle',color='0') {
    await click('#new');
    await click('label:has(input[name="mode"][value="'+mode+'"])');
    if(mode==='solo') await click('label:has(input[name="color"][value="'+color+'"])');
    if(mode!=='local') await click('label:has(input[name="level"][value="'+level+'"])');
    await click('#chooseForm .primary');
  }
  const count=async n=>page.locator('#moveCount').getByText(String(n),{exact:true}).count();
  const waitPly=async n=>page.waitForFunction(n=>Number(document.getElementById('moveCount').textContent)===n,n);
  const clicks=async m=>{
    if(from(m)!==31) await point(from(m));
    await point(to(m));
    if(victim(m)!==31) await point(victim(m));
  };
  await setup('local');
  for(const i of [1,9,2,11,3]) await point(i);
  await page.locator('#phase.capture').waitFor();
  assert.equal(await page.locator('.take').count(),2);
  await snapshot('capture',1280,800);
  await page.keyboard.press('Escape');
  await waitPly(4);
  await point(3);await point(9);await waitPly(5);
  assert.equal(await page.locator('.point .dark').count(),1);
  await click('#back');await waitPly(4);
  await click('#reset');await click('#again');await waitPly(0);
  await page.locator('[data-point=d7]').focus();
  await page.keyboard.press('ArrowRight');await page.keyboard.press('Enter');await waitPly(1);
  assert.equal(await page.locator('[data-point=g7] .light').count(),1);
  await click('#prefs');await click('#coords');await page.keyboard.press('Escape');
  await page.locator('#coordinates').waitFor();
  await setup('solo','master');
  const begin=performance.now();
  await point(2);
  await waitPly(2);
  metrics.masterFirstReply=performance.now()-begin;
  await click('#back');await waitPly(0);
  await point(1);await click('#back');await page.waitForTimeout(700);await waitPly(0);
  await point(1);await click('#reset');await click('#again');await page.waitForTimeout(700);await waitPly(0);
  await click('#suggest');await page.getByText('Suggested move',{exact:false}).waitFor();
  await click('#suggest');
  await setup('solo','club','1');await waitPly(1);
  assert.equal(await page.locator('#back').isDisabled(),true);
  await setup('watch','gentle');await waitPly(2);await click('#suggest');
  await page.waitForTimeout(950);await waitPly(2);
  await click('#suggest');await waitPly(3);
  await setup('local');
  let state=position(),rng=38939;
  const path=[];
  while(!result(state)&&path.length<240){
    const choices=turns(state),takes=choices.filter(x=>victim(x)!==31);
    const subset=takes.length?takes:choices;
    const m=subset[(rng=Math.imul(rng,1664525)+1013904223>>>0)%subset.length];
    path.push(m);
    await clicks(m);
    state=play(state,m);
    if(path.length===16) await snapshot('midgame',1366,830);
    if(quick && path.length===22) break;
  }
  if(!quick) assert.ok(result(state));
  await waitPly(path.length);
  metrics.games.push({mode:'local',plies:path.length,end:result(state)});
  await click('#historyPanel summary');
  const download=page.waitForEvent('download');
  await click('#download');
  const exported=JSON.parse(readFileSync(await (await download).path()));
  assert.deepEqual(exported.moves,path);
  assert.equal(exported.position,text(state));
  assert.equal(exported.result,result(state));
  assert.equal(text(replay('start',exported.moves).at(-1)),exported.position);
  await click('#review');await click('#reviewNext');
  assert.equal(await page.locator('#phase').textContent(),'Review 1 / '+path.length);
  assert.equal(await page.locator('#squares .point .stone').count(),1);
  await click('#reviewPrev');await click('#reviewExit');
  await waitPly(path.length);
  await click('#new');
  const upload=data=>page.locator('#upload').setInputFiles({name:'match.json',mimeType:'application/json',
    buffer:Buffer.from(JSON.stringify(data))});
  await upload({...exported,moves:[456000]});
  await page.locator('#fileError').waitFor();
  await waitPly(path.length);
  await upload(exported);await page.locator('#reviewNext').waitFor();
  await click('#reviewNext');await click('#reviewNext');await click('#resumeHere');
  await waitPly(2);
  await clicks(path[2]);await waitPly(3);
  await click('#historyPanel summary');
  await click('#new');await click('#editor');await click('#blank');
  assert.ok(await page.locator('#applyEdit').isDisabled());
  await point(3);assert.equal(await page.locator('#whiteTotal').textContent(),'1');
  await click('label:has(input[name=brush][value="1"])');
  await point(3);assert.equal(await page.locator('#whiteTotal').textContent(),'0');
  await click('#sampleWin');
  await snapshot('study',1280,800);
  await snapshot('study-phone',390,844);
  await click('#applyEdit');await waitPly(0);
  assert.equal(await page.locator('#phase').textContent(),'Flying');
  await click('#suggest');await page.locator('#insight').waitFor();
  await snapshot('flying-hint',390,844);
  if(manifest.files['three.mjs'])assert.match(await page.locator('#insight').textContent(),/White wins in 25 turns/);
  await click('#suggest');
  await click('#new');await click('#editor');await click('#sampleDraw');
  await click('label:has(input[name=mover][value="1"])');
  await click('#applyEdit');
  assert.equal(await page.locator('#status').textContent(),'Black to play');
  await click('#new');await click('#editor');await click('#blank');await click('#cancelEdit');
  assert.equal(await page.locator('#squares .point .stone').count(),6);
  await setup('local');
  assert.equal(await page.locator('#squares .point .stone').count(),0);
  await click('nav a[href="#rules"]');await page.locator('#rules').waitFor();
  await snapshot('guide',390,844);
  await click('nav a[href="#research"]');await page.locator('#research').waitFor();
  await snapshot('research',1100,900);
  await click('footer a[href="#about"]');await page.locator('#owner').waitFor();
  if(manifest.public) assert.equal(await page.locator('#owner a[href^="mailto:"]').count(),1);
  await click('nav a[href="#play"]');
  if(!quick) {
    await page.setViewportSize({width:390,height:844});
    await setup('solo','master','0');
    let human=position(),done=0,turn=0;
    while(turn<135) {
      const ms=turns(human),capt=ms.find(x=>victim(x)!==31);
      const m=capt??ms[0];
      await clicks(m);
      human=play(human,m);
      turn++;
      if(result(human)) break;
      await waitPly(++turn);
      const textMove=await page.locator('#list div:last-child span:last-child').textContent();
      const {notation}=await import('../website/rules.mjs');
      const reply=turns(human).find(code=>notation(code)===textMove);
      assert.ok(reply);
      human=play(human,reply);
      if(result(human)) break;
    }
    done=result(human);
    assert.ok(done);
    await page.getByText('Game over',{exact:true}).waitFor();
    metrics.games.push({mode:'master',plies:turn,end:done});
    await snapshot('phone-end',390,844);
  }
  for(const [name,info] of Object.entries(manifest.files)) {
    if(name==='_headers') continue;
    const asset=await context.request.get(new URL(name==='index.html'?'':name,url).href,{timeout:15000});
    assert.equal(asset.status(),200,name);
    assert.equal(sha(await asset.body()),info.sha256,name);
  }
  metrics.requests=Array.from(new Set(metrics.requests)).sort();
  assert.deepEqual(metrics.errors,[]);
  console.log('Passed',metrics.browser,metrics.readyMs,metrics.masterFirstReply,metrics.games,metrics.requests.length);
  await context.close();
} finally {
  if(metrics.errors.length) console.log(metrics.errors.slice(0,4));
  writeFileSync('build/'+(live?'live':arg)+'-browser.json',JSON.stringify(metrics,null,2));
  await browser?.close();
  server?.closeAllConnections();
  server?.close();
  clearTimeout(guard);
}
