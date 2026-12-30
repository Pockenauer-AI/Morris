// Check the emitted links offline. With --live, follow them from the public site in a fresh profile.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {resolve} from 'node:path';
import {chromium,firefox} from '../build/weblab/node_modules/playwright-core/index.mjs';

const live=process.argv.includes('--live'),gecko=process.argv.includes('--firefox');
const origin=live?'https://morris-ai.pages.dev':'http://localhost';
const github='https://github.com/Pockenauer-AI/Morris';
const paths=['website/master.mjs','docs/milestones/M3_M15_REPORT.md','docs/EXPERIMENT_REGISTRY.md',
             'docs/BEST_AGENTS.md','docs/research/FIVE_ENDINGS.md'];
const targets=[github,...paths.map(p=>github+'/blob/main/'+p),github];
const labels={
  en:['Player source code','Methods','Experiments','Results','Endgame proof'],
  de:['Quellcode der KI','Methodik','Experimente','Ergebnisse','Endspielbeweis']
};
const kind=live?'public':'preview';
const manifest=JSON.parse(readFileSync('build/site/'+kind+'.json'));
const browser=gecko?await firefox.launch({executablePath:resolve('build/browsers/firefox-1589/firefox/firefox.exe')}):
  await chromium.launch({channel:'chrome'});
let opened=0;
try {
  for(const width of [320,390,721,768,881,1024,1366]) {
    const context=await browser.newContext({viewport:{width,height:844},hasTouch:width<721,
      isMobile:width<721&&!gecko,locale:'en-US',reducedMotion:'reduce'});
    const errors=[];
    if(!live)await context.route('**/*',route=>{
      const url=new URL(route.request().url()),file=url.pathname.slice(1)||'index.html';
      if(url.origin!==origin||!Object.hasOwn(manifest.files,file)){
        errors.push('Unexpected request '+url.origin);return route.abort();
      }
      return route.fulfill({path:resolve('build/site/builds',manifest.version,kind,file)});
    });
    const page=await context.newPage();
    page.setDefaultTimeout(12000);
    page.on('pageerror',err=>errors.push(err.message));
    const response=await page.goto(origin+'/?lang=en');
    assert.equal(response.status(),200);
    assert.equal(await page.locator('meta[name=revision]').getAttribute('content'),manifest.commit);
    await page.locator('nav a[href="#research"]').click();
    await page.locator('#research').waitFor();
    for(const lang of ['en','de']){
      if(lang==='de')await page.locator('#language').click();
      assert.equal(await page.locator('html').getAttribute('lang'),lang);
      await page.evaluate(()=>document.fonts.ready);
      const links=page.locator('a[href^="https://github.com/"]');
      const info=await links.evaluateAll(nodes=>nodes.map(a=>{
        const {left,right,width,height}=a.getBoundingClientRect();
        return [a.href,a.target,a.rel,a.getAttribute('aria-label')||a.textContent.trim(),
          left>=0&&right<=innerWidth&&width>=24&&height>=24&&a.scrollWidth<=a.clientWidth+1];
      }));
      assert.deepEqual(info.map(row=>row[0]),targets);
      assert.equal(await page.locator('nav a.github svg path').count(),1);
      assert.equal(await page.locator('footer a[href="'+github+'"]').count(),1);
      assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'overflow '+width+' '+lang);
      assert(await page.evaluate(()=>{
        const items=[...document.querySelectorAll('nav a,.tools')].map(a=>a.getBoundingClientRect());
        return items.every((a,i)=>items.slice(i+1).every(b=>a.right<=b.left||a.bottom<=b.top||b.bottom<=a.top));
      }),'header overlap '+width+' '+lang);
      if(process.argv.includes('--snap')&&[390,1366].includes(width)){
        await page.evaluate(()=>scrollTo(0,0));
        await page.screenshot({path:'build/links-'+kind+'-'+width+'-'+lang+'.png'});
      }
      for(const [i,[url,target,rel,label,fits]] of info.entries()){
        assert.equal(target,'_blank');
        assert.equal(rel,'noopener noreferrer');
        assert(fits,JSON.stringify({width,lang,i,label}));
        if(url===github)assert.match(label,lang==='de'?/auf GitHub .*neuen Tab/:/on GitHub .*new tab/);
        else assert.equal(label,labels[lang][i-1]+' ↗');
        const a=links.nth(i);
        await a.click({trial:true});
        if(live&&[390,1366].includes(width)){
          const [tab,doc]=await Promise.all([
            page.waitForEvent('popup',{timeout:30000}),
            context.waitForEvent('response',{predicate:r=>r.url()===url&&r.request().isNavigationRequest(),timeout:30000}),
            width===390?a.tap():a.click()
          ]);
          assert.equal(doc.status(),200,url);
          await tab.waitForLoadState('domcontentloaded');
          assert.equal(tab.url(),url);
          assert.equal(await tab.evaluate(()=>window.opener),null);
          assert.match(await tab.title(),/Morris/i);
          await tab.close();
          assert.equal(new URL(page.url()).hash,'#research');
          opened++;
        }
      }
      await page.evaluate(()=>scrollTo(0,0));
    }
    await page.locator('footer a[href="#about"]').click();
    await page.locator('#about').waitFor();
    if(live)assert.match(await page.locator('#owner').innerText(),/W\u00f6rgl/);
    await page.locator('nav a[href="#play"]').click();
    await page.locator('#play').waitFor();
    assert.deepEqual(errors,[]);
    await context.close();
    console.log(width,'en/de OK',opened,'public links opened');
  }
}finally{await browser.close()}
