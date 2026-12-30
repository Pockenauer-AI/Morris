// Byte comparison on the concrete certificate. Keep SHA digests, no board data.
import {readFileSync} from 'node:fs';
import {join} from 'node:path';
import {gzipSync,brotliCompressSync,constants} from 'node:zlib';
import {createHash} from 'node:crypto';
const [dir,...groups]=process.argv.slice(2);
const sizes={};
for(const name of groups) {
  sizes[name]={};
  for(const kind of ['rank','pick','reduced','outcome']) {
    const b=readFileSync(join(dir,name+'.'+kind));
    const data={bytes:b.length,gzip:gzipSync(b,{level:9}).length,
      br9:brotliCompressSync(b,{params:{[constants.BROTLI_PARAM_QUALITY]:9}}).length,
      sha256:createHash('sha256').update(b).digest('hex')};
    sizes[name][kind]=data;
  }
}
console.log(JSON.stringify(sizes));
