// Float32 and weight-only int8 reference decoder. No dependency on training code.
import {actionVector,vector,V,P} from './features.mjs';
export function model(bytes) {
  const view=new DataView(bytes.buffer,bytes.byteOffset,bytes.byteLength);
  const bits=view.getUint8(4),n=view.getUint8(5);
  if(view.getUint32(0)!==0x4d4e4e31||![8,32].includes(bits)||n<2||n>6) throw Error('MNN1 header');
  let offset=8;
  const u16=()=>{offset+=2;return view.getUint16(offset-2,true);};
  const real=()=>{
    offset+=4;
    const x=view.getFloat32(offset-4,true);
    if(!Number.isFinite(x)) throw Error('MNN1 number');
    return x;
  };
  const dims=Array.from({length:n},u16);
  if (![44,64].includes(dims[0])||dims.some(x=>x<1||x>256)||![1,3,4].includes(dims[n-1])) throw Error('MNN1 dimensions');
  const layers=[];
  for(let l=1;l<n;l++) {
    const h=dims[l],d=dims[l-1];
    const scales=bits===8?Float32Array.from({length:h},real):null;
    const weights=new Float32Array(h*d);
    for(let i=0;i<weights.length;i++) weights[i]=scales?scales[Math.floor(i/d)]*view.getInt8(offset++):real();
    const bias=Float32Array.from({length:h},real);
    layers.push({weights,bias,values:new Float32Array(h),d,h});
  }
  if(offset!==view.byteLength)throw Error('MNN1 trailing data');
  const scratch=new Float32Array(dims[0]);
  function infer(input) {
    for(let k=0;k<layers.length;k++) {
      const {weights,bias,values,d,h}=layers[k];
      let offset=0;
      for(let j=0;j<h;j++) {
        let v=bias[j];
        for(let i=0;i<d;i++) v+=input[i]*weights[offset++];
        values[j]=k===layers.length-1||v>0?v:0;
      }
      input=values;
    }
    return input;
  }
  function value(a,b,h,k) {
    const z=infer(vector(a,b,h,k,scratch));
    const max=Math.max(z[0],z[1],z[2]);
    const l=Math.exp(z[0]-max),w=Math.exp(z[2]-max),r=Math.exp(z[1]-max);
    const v=(w-l)/(l+w+r);
    // Keep room for gradients in saturated positions. Decisive progress is optional.
    const delta=Math.min(24,Math.max(-24,z[2]-z[0]));
    return Math.round(v*(z.length===4?290-Math.min(100,Math.expm1(Math.min(5,3*z[3]))):270)+delta*9);
  }
  function policy(a,b,h,k,m) {
    return infer(actionVector(a,b,h,k,m,scratch))[0];
  }
  return {dims,bits,infer,value,policy,bytes:offset};
}
