// An optional 20-feature extension. Local structure, never a table lookup.
import {adj,ALL,masks,pop,low} from '../website/rules.mjs';
function side(a,b,h,k,x,i) {
  const empty=ALL^(a|b),mobile=h||pop(a)===3,free=k||pop(b)===3;
  let targets=0,shared=0,support=0,joint=0,hard=0;
  let builders=0,locked=0,accessible=0,stuck=0,neighbors=0,covered=0,exits=0;
  for(let n=0;n<16;n++) {
    const m=masks[n],own=m&a;
    if(!own)continue;
    if(own===m){covered|=own;continue;}
    if(own&(own-1)) {
      const gap=m^own;
      if(gap&b) {
        shared+=+!!(targets&gap);
        targets|=gap;
        locked+=+!(adj[low(gap)]&empty);
      } else {
        joint+=pop(support&own);
        support|=own;
        const near=adj[low(gap)];
        if(mobile||(near&a&~own))hard+=+!(free||(near&b));
      }
    } else if(!(m&b)) {
      const holes=m^own;
      const into=adj[low(holes)]|adj[low(holes&(holes-1))];
      builders+=+!!(into&a&~own);
    }
  }
  for(let stones=a;stones;stones&=stones-1) {
    const at=low(stones),next=adj[at],dest=next&empty;
    neighbors+=pop(next&a);
    stuck+=+!!(dest&&!(dest&(dest-1)));
    accessible|=dest;
    if(covered&(1<<at))exits+=pop(dest);
  }
  x[i]=shared;x[i+1]=joint;x[i+2]=hard;x[i+3]=builders;x[i+4]=locked;
  x[i+5]=pop(accessible);x[i+6]=stuck;x[i+7]=neighbors/2;x[i+8]=pop(covered);x[i+9]=exits;
}
export function structure(a,b,h,k,x) {
  side(a,b,h,k,x,44);side(b,a,k,h,x,54);return x;
}
