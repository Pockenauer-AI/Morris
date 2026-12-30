// Static release boundary. Copy a closed allowlist to a clean output directory.
// Omitting --public always produces a local draft with no publisher fields.
import {readFileSync,writeFileSync,mkdirSync,readdirSync,lstatSync,existsSync} from 'node:fs';
import {join,relative} from 'node:path';
import {bundle,approval,root,versioned} from './bundle.mjs';
import {createHash} from 'node:crypto';
import {gzipSync,brotliCompressSync} from 'node:zlib';
import {execFileSync} from 'node:child_process';
import assert from 'node:assert/strict';
const pub=process.argv.includes('--public');
const model=approval(),compiled=versioned(await bundle());
const {version,names}=compiled,kind=pub?'public':'preview';
const source=join(root,'website'),out=join(root,'build/site/builds',version,kind);
const hash=bytes=>createHash('sha256').update(bytes).digest('hex');
const buildID=execFileSync('git',['rev-parse','HEAD'],{cwd:root,encoding:'utf8'}).trim();
const fontHashes={
  'fonts/dm-sans.woff2':'1bb6b63b6ed0c19c6409557d6c926b6f391f8b17a0d1fcf26e8635d69433f876',
  'fonts/fraunces.woff2':'bbcd950be662f580ab8cc2d1e0108a9cd2a26f6a1e838992cd7e731fe59de09a'
};
export const agent=[names['rules.mjs'],names['worker.mjs']];
const assets=['index.html',names['app.mjs'],names['style.css'],'mark.svg',...agent,'fonts/dm-sans-OFL.txt',
  'fonts/fraunces-OFL.txt',...Object.keys(fontHashes),'egwy7.txt','_headers'];
const reject=/(?:[A-Za-z]:[\\/]Users[\\/]|[A-Za-z]:[\\/]SPEICHER|Morris_Data|(?:file|http):\/\/127\.|localhost|sourceMappingURL|github_pat_|gh[pousr]_[0-9a-zA-Z]{20}|BEGIN [^<\n]*PRIVATE KEY|CF_API_TOKEN|CLOUDFLARE_API_TOKEN|Bearer [\w.-]{16,}|\.sec2\b|\.secval\b|\.mtb\b|\.torrent\b|\.7z\b|\.bin\b)/i;
const sanitize=s=>s.replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'})[c]);
function inject(html) {
  const local=JSON.parse(readFileSync(join(root,'build/publisher.local.json'),'utf8'));
  assert.equal(local.confirmed,true);
  assert.equal(local.municipality,'W\u00f6rgl','Check publisher spelling and UTF-8 before release');
  for(const key of ['name','municipality','email']) {
    assert.equal(typeof local[key],'string');
    assert.ok(local[key].trim() && !/[\n\r<>\uFFFD\u00c3\u00c2]/.test(local[key]));
  }
  assert.ok(/^[\w.+-]+@[\w.-]+\.[\w]{2,}$/.test(local.email));
  const contact='<h2 data-locale="en">Media owner and contact</h2>'+
    '<h2 data-locale="de" hidden>Medieninhaber und Kontakt</h2><p>'+sanitize(local.name)+' · '+sanitize(local.municipality)+
    ', <span data-locale="en">Austria</span><span data-locale="de" hidden>Österreich</span><br>'+
    '<a href="mailto:'+sanitize(local.email)+'">'+sanitize(local.email)+'</a></p>'+
    '<p data-locale="en">Private, noncommercial research project about the rules and computer analysis of Nine Men’s Morris. Disclosure under § 25 MedienG.</p>'+
    '<p data-locale="de" hidden>Privates, nicht kommerzielles Forschungsprojekt zu den Regeln und zur Computeranalyse des Mühlespiels. Offenlegung gemäß § 25 MedienG.</p>';
  const updated=html.replace(/<div id="owner">.*?<\/div>/,'<div id="owner">'+contact+'</div>');
  assert.ok(updated!==html && !updated.includes('Publisher details pending'));
  return updated;
}
function checked(path) {
  assert.ok(!lstatSync(path).isSymbolicLink(),'Unexpected symlink');
}
function list(dir) {
  checked(dir);
  const items=[];
  for(const file of readdirSync(dir,{withFileTypes:true})) {
    const path=join(dir,file.name);
    checked(path);
    if(file.isDirectory()) items.push(...list(path));
    else items.push(relative(out,path).replaceAll('\\','/'));
  }
  return items.sort();
}
const manifest={commit:buildID,public:pub,model,names,version,files:{},agent:{},site:{}};
const payload=new Map();
for (const name of assets) {
  const path=name==='egwy7.txt'?join(root,'docs/EGWY7_LICENSE.txt'):join(source,name);
  if(!compiled.files.has(name))checked(path);
  let bytes=compiled.files.get(name)??readFileSync(path);
  if(name in fontHashes) assert.equal(hash(bytes),fontHashes[name]);
  else {
    let text=bytes.toString('utf8');
    assert.ok(!/(?:[\uFFFD\0]|[\u00C2\u00C3][\u0080-\u00BF])/u.test(text),'Invalid text');
    if(name==='index.html') {
      for(const file of ['app.mjs','style.css']) {
        assert.ok(text.includes('./'+file));
        text=text.replaceAll('./'+file,'./'+names[file]);
      }
      const size=agent.reduce((n,f)=>n+compiled.files.get(f).length,0);
      text=text.replace('</head>','  <meta name="revision" content="'+buildID+'">\n'+
        '  <meta name="agent-size" content="'+size+'">\n</head>');
      if(pub) text=inject(text);
    }
    assert.ok(!reject.test(text),'Forbidden release content in '+name);
    if(name.endsWith('.mjs')) {
      assert.ok(!/\b(?:fetch|XMLHttpRequest|sendBeacon|WebSocket|eval|importScripts)\s*\(/.test(text));
      for(const [,dependency] of text.matchAll(/(?:from\s*|import\s*\(|new URL\()['"]([^'"]+)/g)) {
        assert.ok(dependency.startsWith('./')&&assets.includes(dependency.slice(2)),dependency);
      }
    }
    bytes=Buffer.from(text);
  }
  assert.ok(bytes.length>0&&bytes.length<1024*1024,'Review asset size');
  manifest.files[name]={bytes:bytes.length,gzip:gzipSync(bytes,{level:9}).length,
      br:brotliCompressSync(bytes).length,sha256:hash(bytes)};
  payload.set(name,bytes);
}
for (const key of ['bytes','gzip','br']) {
  manifest.agent[key]=agent.reduce((n,f)=>n+manifest.files[f][key],0);
  manifest.site[key]=assets.reduce((n,f)=>n+manifest.files[f][key],0);
}
assert.ok(!existsSync(out)||list(out).every(f=>assets.includes(f)),'Unexpected output. Inspect manually.');
mkdirSync(join(out,'fonts'),{recursive:true});
for (const [file,bytes] of payload) {
  writeFileSync(join(out,file),bytes);
  assert.equal(hash(readFileSync(join(out,file))),manifest.files[file].sha256);
}
assert.deepEqual(list(out),[...assets].sort());
writeFileSync(join(root,'build/site',kind+'.json'),JSON.stringify(manifest,null,2)+'\n');
console.log(pub?'Public':'Preview',buildID,assets.length,'files',manifest.site,'Agent',manifest.agent);
