// Small MNN1 WDL implementation. Scratch arrays are owned by one dedicated worker.
import {features} from '../website/search.mjs';
import {pop} from '../website/rules.mjs';
import {structure} from './structure.mjs';

export function decode(bytes,fixed=false) {
  const view=new DataView(bytes.buffer,bytes.byteOffset,bytes.byteLength);
  const bits=bytes[4],n=bytes[5];
  if(view.getUint32(0)!==0x4d4e4e31||![8,4].includes(bits)||![2,3].includes(n)||
     view.getUint16(6)!==0) throw Error('MNN1');
  let i=8,allocated=0;
  const array=size=>{allocated+=4*size;return new Float32Array(size);};
  const real=()=>{
    const x=view.getFloat32(i,true);
    i+=4;
    if(!Number.isFinite(x))throw Error('Nonfinite parameter');
    return x;
  };
  const dims=Array.from({length:n},()=>{i+=2;return view.getUint16(i-2,true);});
  if(![44,64].includes(dims[0])||dims.at(-1)!==3||n===3&&(dims[1]%4||dims[1]<4||dims[1]>64))throw Error('Dimensions');
  const layers=[];
  for(let l=1;l<n;l++) {
    const d=dims[l-1],h=dims[l],s=array(h),b=array(h),w=array(h*d);
    const quantized=fixed&&l===1;
    for(let j=0;j<h;j++){s[j]=real();if(!(s[j]>0))throw Error('Scale');}
    for(let j=0;j<w.length;j++) {
      const t=bits===8?view.getInt8(i++):(view.getUint8(i+(j>>1))>>((j&1)<<2))<<28>>28;
      w[j]=quantized?t:t*s[(j/d)|0];
    }
    if(bits===4)i+=w.length>>1;
    for(let j=0;j<h;j++)b[j]=real();
    layers.push({w,b,s,h,d,y:array(h),quantized});
  }
  if(i!==bytes.length)throw Error('MNN1 length');
  const x=array(dims[0]);
  function infer(input) {
    for(let l=0;l<layers.length;l++) {
      const {w,b,h,d,y,s,quantized}=layers[l];
      let z=0;
      for(let j=0;j<h;j++) {
        let v=quantized?0:b[j];
        for(let k=0;k<d;k+=4)
          v=v+input[k]*w[z++]+input[k+1]*w[z++]+input[k+2]*w[z++]+input[k+3]*w[z++];
        if(quantized)v=v*s[j]+b[j];
        y[j]=l===layers.length-1||v>0?v:0;
      }
      input=y;
    }
    return input;
  }
  function value(a,b,h,k) {
    features(a,b,h,k,x);
    const u=x[0],v=x[14];
    x[28]=h;x[29]=k;x[30]=u-v;x[31]=Math.abs(u-v);
    x[32]=+(h>0);x[33]=+(h===1);x[34]=+(u===4);x[35]=+(v===4);
    x[36]=+(x[8]>0);x[37]=+(x[22]>0);x[38]=+(x[8]>=2);x[39]=+(x[22]>=2);
    x[40]=+(x[9]>0);x[41]=+(x[23]>0);x[42]=pop(a&0xff00);x[43]=pop(b&0xff00);
    if(x.length===64)structure(a,b,h,k,x);
    const y=infer(x),max=Math.max(y[0],y[1],y[2]);
    const loss=Math.exp(y[0]-max),draw=Math.exp(y[1]-max),win=Math.exp(y[2]-max);
    return Math.round((win-loss)/(loss+win+draw)*270+9*Math.min(24,Math.max(-24,y[2]-y[0])));
  }
  return {value,infer,dims,bits,allocated};
}
