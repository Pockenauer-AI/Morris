import {approval,bundle,versioned} from '../scripts/bundle.mjs';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';

const key='website/worker.mjs';
const source=readFileSync(key,'utf8');
const candidate=approval();
const first=versioned(await bundle());
for(const [file,b] of first.files) {
  const sha=createHash('sha256').update(b).digest('hex');
  assert.ok(file.includes('-'+sha.slice(0,16)+'.'));
  assert.ok(!b.includes('sourceMappingURL')&&!b.includes('Morris_Data'));
}
const changed=versioned(await bundle(new Map([[key,source+'\nself.testVersion=2;\n']])));
assert.notEqual(first.version,changed.version);
for(const name of ['app.mjs','worker.mjs'])assert.notEqual(first.names[name],changed.names[name]);
for(const name of ['rules.mjs','style.css'])assert.equal(first.names[name],changed.names[name]);
for(const bad of ["import '../experiments/arena.mjs';","fetch('/unreviewed-data');"])
  await assert.rejects(bundle(new Map([[key,source+'\n'+bad+'\n']])));
console.log('Versioned imports and rejection checks passed',candidate.candidate);
