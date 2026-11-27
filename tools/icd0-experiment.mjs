// ICD-0: passive synthetic state-transition prediction; no agent or action execution.
function runICD0(){
  function rng(seed){let s=seed>>>0;return()=>{s=(Math.imul(1664525,s)+1013904223)>>>0;return s/4294967296}}
  const obs=(z,x,q)=>[.55*z[0]+(.22+.18*q)*x[0]+.11*q*x[1]+.09*q,.60*z[1]+(.20-.14*q)*x[1]-.12*q*x[0]-.07*q];
  function data(seed,n){const r=rng(seed),v=()=>2*r()-1;return Array.from({length:n},()=>{const z=[v(),v()],x=[v(),v()],q=v();return {z,x,q,y:obs(z,x,q)}})}
  const train=data(41,3000),test=data(87,1000);
  function features(o,kind){const {z,x,q}=o;const h=[1,...z,...x];return kind==="none"?h:kind==="additive"?[...h,q]:[...h,q,...h.slice(1).map(v=>q*v)]}
  function fit(kind){const d=features(train[0],kind).length,w=Array.from({length:2},()=>Array(d).fill(0));let initial;
    const predict=o=>{const f=features(o,kind);return w.map(row=>row.reduce((s,v,i)=>s+v*f[i],0))};
    const mse=rows=>rows.reduce((s,o)=>{const y=predict(o);return s+((y[0]-o.y[0])**2+(y[1]-o.y[1])**2)/2},0)/rows.length;
    initial=mse(test);
    for(let epoch=0;epoch<140;epoch++){const g=w.map(row=>row.map(()=>0));for(const o of train){const f=features(o,kind),y=predict(o);for(let j=0;j<2;j++)for(let k=0;k<d;k++)g[j][k]+=(y[j]-o.y[j])*f[k]}for(let j=0;j<2;j++)for(let k=0;k<d;k++)w[j][k]-=.45*g[j][k]/train.length}
    const pair=test.slice(0,200).map(o=>{const a={...o,q:-.7},b={...o,q:.7};const pa=predict(a),pb=predict(b),ya=obs(a.z,a.x,a.q),yb=obs(b.z,b.x,b.q);return ((pb[0]-pa[0]-yb[0]+ya[0])**2+(pb[1]-pa[1]-yb[1]+ya[1])**2)/2});
    return {parameters:d*2,initialMSE:initial,testMSE:mse(test),interventionRMSE:Math.sqrt(pair.reduce((a,b)=>a+b,0)/pair.length)}
  }
  const result={train:train.length,test:test.length,trainSeed:41,testSeed:87,epochs:140,none:fit("none"),additive:fit("additive"),modulated:fit("modulated")};
  if(!(result.modulated.testMSE<1e-5&&result.modulated.interventionRMSE<.01&&result.modulated.testMSE<result.additive.testMSE*.05))throw Error("ICD-0 synthetic regression gate failed");
  return result;
}
console.log(JSON.stringify(runICD0(), null, 2));
