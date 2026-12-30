// Release subset of MNN1. Trained INT8 weights expand once in the worker.
// The offline parity test exercises both supported 44-input layouts.
import {features} from '../website/search.mjs';
import {pop} from '../website/rules.mjs';

export function unpack(encoded) {
  const bytes=Uint8Array.from(atob(encoded),c=>c.charCodeAt(0));
  const view=new DataView(bytes.buffer);
  const hidden=bytes[5]===3;
  if(view.getUint32(0)!==0x4d4e4e31||bytes[4]!==8||view.getUint16(6)||
     view.getUint16(8,true)!==44||view.getUint16(10,true)!==(hidden?12:3)||
     (hidden?view.getUint16(12,true)!==3||bytes.length!==698:bytes[5]!==2||bytes.length!==168))
    throw Error('Model shape');
  let i=hidden?14:12;
  const x=new Float32Array(44);
  function real() {
    const n=view.getFloat32(i,true);
    i+=4;
    if(!Number.isFinite(n))throw Error('Model value');
    return n;
  }
  function layer(d,h) {
    const w=new Float32Array(d*h),y=new Float32Array(h);
    const scale=Array.from({length:h},real);
    for(let j=0;j<w.length;j++)w[j]=view.getInt8(i++)*scale[j/d|0];
    const b=Float32Array.from({length:h},real);
    return input=>{
      let z=0;
      for(let j=0;j<h;j++) {
        let v=b[j];
        for(let k=0;k<d;k+=4)
          v=v+input[k]*w[z++]+input[k+1]*w[z++]+input[k+2]*w[z++]+input[k+3]*w[z++];
        y[j]=h===3||v>0?v:0;
      }
      return y;
    };
  }
  const relu=hidden?layer(44,12):null;
  const output=layer(hidden?12:44,3);
  function value(a,b,h,k) {
    features(a,b,h,k,x);
    const u=x[0],v=x[14];
    x[28]=h;x[29]=k;x[30]=u-v;x[31]=Math.abs(u-v);
    x[32]=+(h>0);x[33]=+(h===1);x[34]=+(u===4);x[35]=+(v===4);
    x[36]=+(x[8]>0);x[37]=+(x[22]>0);x[38]=+(x[8]>=2);x[39]=+(x[22]>=2);
    x[40]=+(x[9]>0);x[41]=+(x[23]>0);x[42]=pop(a&0xff00);x[43]=pop(b&0xff00);
    const y=output(relu?relu(x):x),top=Math.max(y[0],y[1],y[2]);
    const l=Math.exp(y[0]-top),d=Math.exp(y[1]-top),w=Math.exp(y[2]-top);
    return Math.round((w-l)/(l+w+d)*270+9*Math.min(24,Math.max(-24,y[2]-y[0])));
  }
  return value;
}
