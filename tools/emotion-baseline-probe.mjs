// Independent scalar baseline probe. NOT the Aram runtime or a learned ICD.
import assert from 'node:assert/strict';
const clip = x => Math.max(-1, Math.min(1, x));
const step = (s, o) => {
  const delta = o - s.E;
  const v = .7*s.v + .3*clip(.5*o+.5*delta);
  const m = .95*s.m + .05*v;
  return { E: s.E+.2*delta, v, m, delta };
};
const start = E => ({E,v:0,m:0});
const A=step(start(.7),-1), B=step(start(-.5),-1);
assert(A.delta < B.delta && A.v < B.v);
let s=start(0);
for(let i=0;i<80;i++) s=step(s,1);
const before=s.m; assert(before>0);
let fastCross=0, slowCross=0;
for(let i=1;i<=200;i++){s=step(s,-1);if(!fastCross&&s.v<0)fastCross=i;if(!slowCross&&s.m<0)slowCross=i;}
assert(fastCross>0&&slowCross>fastCross&&s.v<-.49&&s.m<-.49);
let p=start(0);
for(let i=0;i<1000;i++)p=step(p,-1);
assert(Math.abs(p.delta)<1e-9&&p.v<-.49);
const result={A,B,before,fastCross,slowCross,steadyNegative:p};
console.log(JSON.stringify(result,null,2));
