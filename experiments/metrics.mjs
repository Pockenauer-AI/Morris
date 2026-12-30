// Consume exact labels only after an agent has chosen a legal move.
import {readFileSync} from 'node:fs';
import {parse,turns,phase,victim} from '../website/rules.mjs';

export const quantile=(values,p)=>values.length?values.slice().sort((a,b)=>a-b)[Math.ceil(p*values.length)-1]:null;
export function check(row) {
  const {w,d,m,y,t}=row,p=parse(row.pos),legal=turns(p);
  if (legal.length!==m.length || !m.length || y.length!==m.length || t.length!==m.length ||
      legal.some((v,i)=>v!==m[i]) || Math.max(...y)!==w || y.some((v,i)=>!(
        [-1,0,1].includes(v) && (v===0?t[i]===-1:Number.isInteger(t[i]) && t[i]>0)))) throw Error('Bad labels '+row.pos);
  const distances=t.filter((_,i)=>y[i]===w);
  if (d!==(w===-1?Math.max(...distances):Math.min(...distances))) throw Error('Bad distance '+row.pos);
  return p;
}
export function measures(row,i) {
  const {w,d,y,t}=row;
  if (!Number.isInteger(i) || i<0 || i>=y.length) throw Error('Bad choice');
  const value=y[i],ok=+(value===w),loss=w-value;
  return {safe:ok,harm:+!ok,progress:+(ok && d===t[i]),drop:loss,
    winDraw:+(w===1 && value===0),winLoss:+(w===1 && value===-1),drawLoss:+(w===0 && value===-1)};
}
export function aggregate(rows,choices) {
  if (rows.length!==choices.length) throw Error('Incomplete decisions');
  const groups={};
  for(let j=0;j<rows.length;j++) {
    const row=rows[j],{w,y,m,source,d}=row,p=check(row);
    const indices=choices[j]===null?m.map((_,i)=>i):[m.indexOf(choices[j])];
    const expected={};
    for (const i of indices) {
      for (const [k,v] of Object.entries(measures(row,i))) expected[k]=(expected[k]||0)+v/indices.length;
    }
    const names=['all',source>=0?'witness':'setup',phase(p),['loss','draw','win'][w+1],p.side?'black':'white'];
    if (y.filter(x=>x===w).length===1) names.push('unique');
    if (!row.overlap) names.push('separated');
    if (d>=50) names.push('long');
    if (m.some(x=>victim(x)!==31)) names.push('capture');
    if (m.length>=40) names.push('wide');
    for (const name of names) {
      const g=groups[name]??={n:0};
      g.n++;
      for(const [k,v] of Object.entries(expected)) g[k]=(g[k]||0)+v;
    }
  }
  for(const g of Object.values(groups)) {
    if (Math.abs(g.safe+g.harm-g.n)>1e-6 || Math.abs(g.winDraw+g.winLoss+g.drawLoss-g.harm)>1e-6 ||
        g.progress>g.safe+1e-6) throw Error('Metric invariant');
  }
  return groups;
}
export function controls(rows) {
  const random=aggregate(rows,rows.map(()=>null));
  const strong=aggregate(rows,rows.map(r=>r.m[r.y.findIndex((v,i)=>r.w===v && r.t[i]===r.d)]));
  const worst=aggregate(rows,rows.map(r=>r.m[r.y.indexOf(Math.min(...r.y))]));
  if (strong.all.harm || strong.all.progress!==rows.length || worst.all.harm<random.all.harm-1e-7)
    throw Error('Control failure');
  return {random,strong,worst};
}
if (process.argv[2]==='--controls') {
  const rows=JSON.parse(readFileSync(process.argv[3]));
  const scores=controls(rows);
  for (const [k,v] of Object.entries(scores)) console.log(k,v.all);
}
