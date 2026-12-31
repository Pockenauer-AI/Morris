// Production-like browser regression. Only our emitted files are served.
// Run with the local project copy of Playwright Core and an installed Chrome.
import http from 'node:http';
import {readFileSync,writeFileSync,existsSync} from 'node:fs';
import {resolve,join,extname} from 'node:path';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
import {chromium,firefox} from '../build/weblab/node_modules/playwright-core/index.mjs';
import {probe,transfers,encodedSizes} from './client.mjs';
const gecko=process.argv.includes('--firefox');
const family=gecko?'firefox-':'';
import {position,play,turns,result,points,from,to,victim,replay,text} from '../website/rules.mjs';
const arg=process.argv[2]||'preview',live=arg.startsWith('https://');
const quick=process.argv.includes('--quick');
const snap=process.argv.includes('--snap');
const kind=live?'public':arg;
assert.ok(['public','preview'].includes(kind));
const manifest=JSON.parse(readFileSync(resolve('build/site',kind+'.json')));
assert.match(manifest.version,/^[0-9a-f]{20}$/);
const base=resolve('build/site/builds',manifest.version,kind);
const pages=['/','/index.html'];
const mime={'.html':'text/html; charset=utf-8','.css':'text/css','.mjs':'text/javascript',
            '.svg':'image/svg+xml','.woff2':'font/woff2','.txt':'text/plain; charset=utf-8'};
const headers=Object.fromEntries(readFileSync(join(base,'_headers'),'utf8').trim().split('\n').slice(1).map(l=>{
  const i=l.indexOf(':');return [l.slice(0,i).trim(),l.slice(i+1).trim()];
}));
let url,server,browser;
const metrics={commit:manifest.commit,live,requests:[],errors:[],screens:{},games:[]};
const longPlay=live||process.argv.includes('--long-play');
const guard=setTimeout(()=>{console.error('Timeout');process.exit(2);},longPlay?215000:160000);
const sha=b=>createHash('sha256').update(b).digest('hex');
try {
  if(live) {
    assert.match(arg,/^https:\/\/morris-ai[a-z0-9-]*\.pages\.dev\/?$/);
    url=new URL(arg).href;
  } else {
    server=http.createServer((req,res)=>{
      const path=req.url.split('?')[0];
      const file=pages.includes(path)?'index.html':path.slice(1);
      if(!Object.hasOwn(manifest.files,file)||file==='_headers') {res.writeHead(404);res.end();return;}
      res.writeHead(200,{...headers,'Content-Type':mime[extname(file)]});
      res.end(readFileSync(join(base,file)));
    });
    await new Promise(ok=>server.listen(0,'127.0.0.1',ok));
    url='http://127.0.0.1:'+server.address().port+'/';
  }
  const opts={headless:true,channel:'chrome',timeout:15000};
  if(process.env.MORRIS_CHROME) {delete opts.channel;opts.executablePath=process.env.MORRIS_CHROME;}
  if(gecko) {
    delete opts.channel;
    opts.executablePath=resolve('build/browsers/firefox-1589/firefox/firefox.exe');
  }
  browser=await (gecko?firefox:chromium).launch(opts);
  metrics.browser=browser.version();
  const context=await browser.newContext({viewport:{width:1440,height:920},acceptDownloads:true,locale:'en-US'});
  const sizes=transfers(context,url);
  const page=await context.newPage();
  page.setDefaultTimeout(5000);
  page.on('pageerror',e=>metrics.errors.push(e.message));
  page.on('console',m=>{if(m.type()==='error')metrics.errors.push(m.text().slice(0,230));});
  context.on('request',req=>{
    if(req.url().startsWith('blob:')) return;
    if(!req.url().startsWith(url)) metrics.errors.push('Unexpected request origin');
    const path=new URL(req.url()).pathname;
    if(path!=='/'&&!Object.hasOwn(manifest.files,path.slice(1)))metrics.errors.push('Unexpected file '+path);
    metrics.requests.push(path);
  });
  context.on('response',r=>{if(r.status()>=400)metrics.errors.push([r.status(),new URL(r.url()).pathname]);});
  const start=performance.now();
  const response=await page.goto(url,{waitUntil:'networkidle',timeout:30000});
  assert.equal(response.status(),200);
  assert.equal(await page.locator('meta[name=revision]').getAttribute('content'),manifest.commit);
  assert.equal(await page.locator('.point').count(),24);
  metrics.readyMs=performance.now()-start;
  if(!quick||process.argv.includes('--measure')){
    metrics.player=await probe(page,context,manifest.names['worker.mjs']);
    console.log('Offline',metrics.player);
  }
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
    await page.screenshot({path:'build/'+family+id+'.png',fullPage:true,animations:'disabled'});
  }
  await snapshot('desktop',1440,920);
  await snapshot('phone',390,844);
  await snapshot('small',320,705);
  await snapshot('tablet',820,1080);
  await click('#language');
  assert.equal(await page.locator('html').getAttribute('lang'),'de');
  assert.equal(new URL(page.url()).searchParams.get('lang'),'de');
  assert.equal(await page.locator('#status').textContent(),'Weiß am Zug');
  assert.equal(await page.locator('#new').innerText(),'Neues Spiel');
  await snapshot('start-de',320,705);
  await click('#new');
  assert.equal(await page.locator('input[name=level]').count(),6);
  assert.ok(await page.locator('#setupSpeed').isHidden());
  assert.equal(await page.locator('#setupTitle').textContent(),'Neues Spiel');
  assert.ok(await page.locator('#setup').evaluate(el=>el.scrollWidth<=el.clientWidth+1));
  await snapshot('setup-de',390,844);
  await click('label:has(input[name="mode"][value="watch"])');
  assert.equal(await page.locator('#levelCaption').innerText(),'Spielstärke Weiß');
  assert.equal(await page.locator('#blackLevel option:checked').innerText(),'Wie Weiß');
  assert.equal(await page.locator('#setupSpeed option:checked').innerText(),'2,5 s pro Zug');
  assert.ok(await page.getByLabel('Zugtempo',{exact:true}).filter({visible:true}).isVisible());
  await snapshot('watch-de',320,705);
  assert.ok(await page.locator('#setup').evaluate(el=>el.scrollWidth<=el.clientWidth+1));
  await page.keyboard.press('Escape');
  await click('nav a[href="#rules"]');await page.locator('#rules').waitFor();
  assert.equal(await page.locator('#rules h1:visible').textContent(),'So geht Mühle');
  await click('footer a[href="#about"]');await page.locator('#about').waitFor();
  assert.equal(await page.locator('#about h1:visible').textContent(),'Impressum & Datenschutz');
  if(manifest.public)assert.ok((await page.locator('#owner').innerText()).includes('W\u00f6rgl, Österreich'));
  await click('nav a[href="#play"]');await click('#prefs');
  await page.locator('#locale').selectOption('en');
  await page.keyboard.press('Escape');
  assert.equal(await page.locator('html').getAttribute('lang'),'en');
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
  await click('#language');
  assert.equal(await page.locator('#status').textContent(),'Mühle!');
  assert.equal(await page.locator('.take').count(),2);
  await click('#language');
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
  for(const [id,title] of [['beginner','Beginner'],['regular','Normal'],['expert','Expert']]) {
    await setup('solo',id,'1');await waitPly(1);
    assert.equal(await page.locator('#white .role').textContent(),title);
    await waitPly(1);
  }
  await click('#new');await click('label:has(input[name="mode"][value="watch"])');
  await click('label:has(input[name="level"][value="gentle"])');
  await page.locator('#blackLevel').selectOption('expert');
  const pace=page.locator('#watchSpeed');
  const initialPace=page.locator('#setupSpeed');
  assert.deepEqual(await initialPace.locator('option').allTextContents(),
    ['0.75','1.5','2.5','4','6'].map(n=>n+' s per move'));
  await initialPace.selectOption('6000');
  await click('#chooseForm .primary');
  assert.equal(await page.locator('#white .role').innerText(),'Easy');
  assert.equal(await page.locator('#black .role').innerText(),'Expert');
  assert.equal(await pace.inputValue(),'6000');
  await page.waitForTimeout(1000);
  assert.equal(await page.locator('#moveCount').textContent(),'0');
  // Shorten the pending wait, then lengthen the next one after the search has returned.
  await pace.selectOption('750');
  await waitPly(1);
  const first=await page.evaluate(()=>performance.now());
  await page.waitForTimeout(200);
  await pace.selectOption('1500');
  await waitPly(2);
  const interval=await page.evaluate(()=>performance.now())-first;
  assert.ok(interval>=1300,'Second turn came too soon: '+interval);
  await click('#suggest');
  await pace.selectOption('750');
  await page.waitForTimeout(950);await waitPly(2);
  await click('#language');
  assert.equal(await pace.locator('option:checked').innerText(),'0,75 s pro Zug');
  assert.equal(await page.locator('#stepMove').textContent(),'Einzelzug');
  await click('#stepMove');await waitPly(3);
  await page.waitForTimeout(950);await waitPly(3);
  await snapshot('paused-de',320,705);
  await page.setViewportSize({width:1280,height:800});
  await click('#language');
  await click('#new');
  assert.equal(await initialPace.inputValue(),'750');
  await initialPace.selectOption('4000');
  await page.keyboard.press('Escape');
  assert.equal(await pace.inputValue(),'750');
  await click('#suggest');await waitPly(4);
  metrics.watch={intervalMs:Math.round(interval),step:true};
  console.log('Watch AI',metrics.watch);
  await setup('local');
  assert.ok(await pace.isHidden());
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
  assert.match(await page.locator('#insight').textContent(),/White wins in 25 turns/);
  await click('#language');
  assert.equal(await page.locator('#phase').textContent(),'Springen');
  assert.match(await page.locator('#prompt').textContent(),/^Vorschlag/);
  assert.match(await page.locator('#insight').textContent(),/Weiß gewinnt in 25 Zügen/);
  await snapshot('hint-de',320,705);
  await click('#language');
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
  assert.match(await page.locator('#research h1').textContent(),/strong/);
  assert.equal(await page.locator('meta[name=agent-size]').getAttribute('content'),String(manifest.agent.bytes));
  assert.equal(await page.locator('#plot meter').count(),4);
  assert.equal(await page.locator('#plot meter').last().getAttribute('value'),'67');
  const audit=JSON.parse(readFileSync('docs/research/campaign/confirm.json'))['confirm-summary'];
  const matches=['classic-reduce','linear-trap','a12-trap'].flatMap(id=>
    ['won','drawn','lost'].map(k=>String(audit.opponents[id].clusters.reduce((sum,c)=>sum+c[k],0))));
  assert.deepEqual(await page.locator('#equal tbody td').allTextContents(),matches);
  await click('#measures [data-metric="won"]');
  assert.equal(await page.locator('#plot meter').last().getAttribute('value'),'171');
  await click('#measures [data-metric="bytes"]');
  assert.equal(await page.locator('#plot meter').last().getAttribute('value'),'15093');
  await click('#language');
  assert.match(await page.locator('#research h1').textContent(),/stark/);
  assert.equal(await page.locator('#research .puzzles button').count(),6);
  assert.ok((await page.locator('#research').innerText()).includes('43 Zügen'));
  await snapshot('research-de',320,705);
  await click('#research button[data-puzzle="1"]');
  await page.locator('#editPanel').waitFor();
  assert.equal(await page.locator('#whiteTotal').textContent(),'3');
  assert.equal(await page.locator('#practice').inputValue(),'local');
  await click('#sampleLong');
  assert.equal(await page.locator('#whiteTotal').textContent(),'5');
  assert.equal(await page.locator('#blackTotal').textContent(),'5');
  await snapshot('study-de',320,705);
  await page.locator('#practice').selectOption('0');
  assert.equal(await page.locator('#practice option:checked').innerText(),'Weiß gegen Meister');
  await click('#applyEdit');await click('#suggest');
  await page.locator('#insight').waitFor();
  assert.match(await page.locator('#insight').textContent(),/Weiß gewinnt in 57 Zügen/);
  assert.match(await page.locator('#prompt').textContent(),/d2–d3/);
  assert.ok(await page.locator('#hintArrow').isVisible());
  assert.match(await page.locator('[data-point=d3]').getAttribute('aria-label'),/vorgeschlagenes Ziel/);
  await snapshot('solution-de',390,844);
  await click('#new');await click('#editor');
  await page.locator('#practice').selectOption('watch');
  assert.equal(await page.locator('#editSpeed').inputValue(),'750');
  await page.locator('#editSpeed').selectOption('4000');
  await click('#sampleShort');await click('#applyEdit');
  assert.equal(await pace.inputValue(),'4000');
  await pace.selectOption('750');await waitPly(3);
  assert.equal(await page.locator('#moveCount').textContent(),'3');
  if(longPlay) {
    await click('nav a[href="#research"]');
    await click('#research button[data-puzzle="5"]');
    await page.locator('#practice').selectOption('watch');
    await page.locator('#editSpeed').selectOption('750');
    await click('#applyEdit');
    await page.getByText('Spielende',{exact:true}).waitFor({timeout:84000});
    assert.equal(await page.locator('#moveCount').textContent(),'57');
    assert.equal(await page.locator('#status').textContent(),'Weiß gewinnt');
    await click('#historyPanel summary');
    const saved=page.waitForEvent('download');
    await click('#download');
    const line=JSON.parse(readFileSync(await (await saved).path()));
    assert.equal(line.start,'005502/3c0010/00/w');
    const steps=replay(line.start,line.moves);
    const {solveFive}=await import('../agents/five.mjs'),{solveFour}=await import('../agents/four.mjs');
    const certificate=solveFive(solveFour());
    const captures=[];
    for(let i=0;i<57;i++) {
      const {a,b}=steps[i];
      assert.equal(certificate.lookup(a,b),(i%2?-1:1)*(58-i));
      if(victim(line.moves[i])!==31)captures.push(i+1);
    }
    assert.equal(result(steps.at(-1)),line.result);
    const peak=Math.max(...steps.map(p=>p.quiet));
    assert.ok(peak<=43&&captures.length);
    metrics.games.push({mode:'solved',plies:57,end:line.result,captures,peak});
    await click('#historyPanel summary');
  }
  await click('nav a[href="#research"]');
  await click('#research button[data-puzzle="1"]');
  await page.locator('#editPanel').waitFor();
  await click('#sampleBlock');
  assert.equal(await page.locator('#whiteTotal').textContent(),'4');
  assert.equal(await page.locator('#blackTotal').textContent(),'4');
  await click('#sampleFly');
  assert.equal(await page.locator('#whiteTotal').textContent(),'3');
  await click('#applyEdit');await click('#suggest');
  await page.locator('#insight').waitFor();
  assert.match(await page.locator('#insight').textContent(),/Weiß gewinnt in 33 Zügen/);
  await click('#new');await click('#editor');
  await click('#cancelEdit');await click('#language');
  await click('footer a[href="#about"]');await page.locator('#owner').waitFor();
  if(manifest.public) {
    assert.equal(await page.locator('#owner a[href^="mailto:"]').count(),1);
    assert.ok((await page.locator('#owner').innerText()).includes('W\u00f6rgl, Austria'));
  }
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
  metrics.transfer=await sizes();
  if(live||process.argv.includes('--measure'))metrics.reload=await encodedSizes(page,manifest);
  metrics.requests=Array.from(new Set(metrics.requests)).sort();
  for(const name of Object.values(manifest.names))assert.ok(metrics.requests.includes('/'+name));
  assert.deepEqual(metrics.errors,[]);
  // Visit without a locale parameter with a German browser. Then verify that
  // the explicit choice survives a reload and takes priority over the default.
  const german=await browser.newContext({locale:'de-AT',viewport:{width:375,height:720}});
  const fresh=await german.newPage();
  fresh.setDefaultTimeout(5000);
  fresh.on('pageerror',e=>metrics.errors.push(e.message));
  await fresh.goto(url+'#about',{timeout:20000});
  await fresh.locator('#about h1:visible').waitFor();
  assert.equal(await fresh.locator('html').getAttribute('lang'),'de');
  if(manifest.public)assert.ok((await fresh.locator('#owner').innerText()).includes('W\u00f6rgl, Österreich'));
  await fresh.locator('#language').click();
  assert.equal(new URL(fresh.url()).searchParams.get('lang'),'en');
  await fresh.reload({timeout:20000});
  await fresh.locator('#about h1:visible').waitFor();
  assert.equal(await fresh.locator('html').getAttribute('lang'),'en');
  if(manifest.public)assert.ok((await fresh.locator('#owner').innerText()).includes('W\u00f6rgl, Austria'));
  await german.close();
  assert.deepEqual(metrics.errors,[]);
  metrics.germanLocaleAndReload=true;
  console.log('Passed',metrics.browser,metrics.readyMs,metrics.masterFirstReply,metrics.games,metrics.requests.length);
  await context.close();
} finally {
  if(metrics.errors.length) console.log(metrics.errors.slice(0,4));
  writeFileSync('build/'+family+(live?'live':arg)+'-browser.json',JSON.stringify(metrics,null,2));
  await browser?.close();
  server?.closeAllConnections();
  server?.close();
  clearTimeout(guard);
}
