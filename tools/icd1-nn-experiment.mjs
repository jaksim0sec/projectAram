// ICD-001 T2–T3: small nonlinear neural networks on bounded synthetic state transitions.
// Passive prediction only: no agent, no actions, no network/file/process side effects, no LLM.
// Pure JavaScript (Node.js 22.x, no packages): manual backprop + Adam, verified by finite differences.
//
// Pre-declared evaluation criteria (fixed before the first measured run; see ICD-001.md):
//   C1 gradcheck: max relative error of analytic vs central-difference gradients < 1e-5 for every model.
//   C2 stability: no NaN/Inf in any loss, parameter or prediction; every free-run rollout stays |z| < 10.
//   C3 q causality (do(q)): concat and icd models have intervention RMSE < 0.5 x that of the no-q model.
//   C4 ICD advantage (structured env only): icd mean test MSE lower than concat (same params) mean,
//      with difference > (std_icd + std_concat); evaluated per split, reported, never assumed.
//   C5 axiom B (generation): icd(no H) generation-probe RMSE > 2 x icd(full) generation-probe RMSE.
//   C6 control env (entangled law): report whether the C4 ordering still holds (no expectation imposed).
const SEEDS = [1, 2, 3, 4, 5];
const DATA = { t2Train: 1101, t2Test: 1202, t3Train: 1303, t3Test: 1404, probe: 1505 };
const BUDGET = { epochs: 120, batch: 64, lr: 3e-3, lrDecayAt: 0.7, lrDecay: 0.1, b1: 0.9, b2: 0.999, eps: 1e-8 };

function rng(seed) { let s = seed >>> 0; return () => { s = (s + 0x6D2B79F5) >>> 0; let t = s; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
const uni = (r, a, b) => a + (b - a) * r();
const gauss = r => { let u = 0; while (u === 0) u = r(); return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * r()); };
const tanh = Math.tanh, sig = v => 1 / (1 + Math.exp(-v));
const clip = (v, a, b) => Math.min(b, Math.max(a, v));

// ---------- bounded synthetic environments (designer-defined laws; not instincts adopted for Aram) ----------
// Inputs: cognitive state z(2), world input x(2), experience trace m(2), primitive signal q(1). Target: dz = z' - z.
const LAWS = {
  // structured: z' = z + G*(z,q) . F*(z,x,m) + H*(z,q); same decomposition family as ICD v0.2 (structural match).
  structured(z, x, m, q) {
    const F = [-0.3 * z[0] + 0.5 * tanh(x[0] + 0.5 * m[1]), -0.25 * z[1] + 0.4 * Math.sin(1.5 * x[1] + m[0]) * (1 - 0.5 * z[0] * z[0])];
    const G = [1 + 0.6 * tanh(2 * q + 0.5 * z[1]), 1 - 0.5 * tanh(1.5 * q) * Math.cos(z[0])];
    const H = [0.15 * tanh(2 * q) * (1 - 0.5 * z[0] * z[0]), 0.15 * Math.sin(1.5 * q) * Math.exp(-z[1] * z[1])];
    return [G[0] * F[0] + H[0], G[1] * F[1] + H[1]];
  },
  // entangled control: q enters inside the nonlinearities jointly with x, m, z; not a G.F+H form.
  entangled(z, x, m, q) {
    return [0.45 * tanh(x[0] + q * x[1] + 0.6 * q * m[0] + 0.3 * q) - 0.3 * z[0] * (1 + 0.3 * q * z[1]),
            0.4 * Math.sin(x[1] - 0.8 * q * z[0] + 0.4 * m[1] + 0.25 * q) - 0.25 * z[1] + 0.1 * q * x[0] * m[1]];
  },
};
const NOISE = 0.003;
const inQ = (q, lim) => Math.abs(q) <= lim;
const inRegion = s => s.z[0] > 0.3 && s.x[1] < -0.3 && s.q > 0.2; // held-out combination for T2

// T2: independent transition pairs; train excludes |q|>0.7 and the held-out region.
function t2Data(law, seed, n, kind) {
  const r = rng(seed), out = [];
  while (out.length < n) {
    const s = { z: [uni(r, -1, 1), uni(r, -1, 1)], x: [uni(r, -1, 1), uni(r, -1, 1)], m: [uni(r, -0.6, 0.6), uni(r, -0.6, 0.6)], q: uni(r, -1, 1) };
    const ok = kind === 'id' ? inQ(s.q, 0.7) && !inRegion(s) : kind === 'oodq' ? !inQ(s.q, 0.7) && !inRegion(s) : inRegion(s);
    if (!ok) continue;
    const d = LAWS[law](s.z, s.x, s.m, s.q);
    s.dz = [d[0] + NOISE * gauss(r), d[1] + NOISE * gauss(r)];
    out.push(s);
  }
  return out;
}

// T3: continuous trajectories. World input x is an exogenous bounded AR(1) process (no actions).
// Internal indicator b in [0,1] is driven by x; q = D(b) is a synthetic signal generator:
//   'setpoint'   q = tanh(4 (0.5 - b_t))            (training distribution)
//   'directional' q = tanh(25 (b_t - b_{t-1}))      (unseen generator; joint (x,q) distribution shifts)
// m is an exponential trace of experienced x (a crude experience memory, not Aram's memory design).
function trajectory(law, r, steps, gen, z0, b0, xs) {
  let z = z0.slice(), b = b0, bPrev = b0, m = [0, 0], x = xs ? xs[0] : [uni(r, -1, 1), uni(r, -1, 1)];
  const rows = [];
  for (let t = 0; t < steps; t++) {
    const q = gen === 'setpoint' ? tanh(4 * (0.5 - b)) : tanh(25 * (b - bPrev));
    const d = LAWS[law](z, x, m, q);
    const dz = [d[0] + NOISE * gauss(r), d[1] + NOISE * gauss(r)];
    rows.push({ z: z.slice(), x: x.slice(), m: m.slice(), q, dz, t });
    z = [z[0] + dz[0], z[1] + dz[1]];
    m = [0.85 * m[0] + 0.15 * x[0], 0.85 * m[1] + 0.15 * x[1]];
    bPrev = b; b = clip(b + 0.05 * x[0] - 0.004 + 0.01 * gauss(r), 0, 1);
    x = xs ? xs[t + 1] : [clip(0.7 * x[0] + 0.3 * uni(r, -1, 1) + 0.1 * gauss(r), -1, 1), clip(0.7 * x[1] + 0.3 * uni(r, -1, 1) + 0.1 * gauss(r), -1, 1)];
  }
  return rows;
}
function t3Trajs(law, seed, count, steps, gen) {
  const r = rng(seed);
  return Array.from({ length: count }, () => trajectory(law, r, steps, gen, [uni(r, -1, 1), uni(r, -1, 1)], uni(r, 0.2, 0.8)));
}

// ---------- models ----------
// Each subnet: one tanh hidden layer. Parameters live in one flat Float64Array (for Adam and gradcheck).
function mlp(spec, nIn, nH, nOut) { const o = spec.size; spec.size += nH * nIn + nH + nOut * nH + nOut; return { o, nIn, nH, nOut }; }
function mlpF(p, L, inp) {
  const h = new Float64Array(L.nH), y = new Float64Array(L.nOut);
  let k = L.o;
  for (let i = 0; i < L.nH; i++) { let s = 0; for (let j = 0; j < L.nIn; j++) s += p[k++] * inp[j]; h[i] = s; }
  for (let i = 0; i < L.nH; i++) h[i] = tanh(h[i] + p[k++]);
  for (let i = 0; i < L.nOut; i++) { let s = 0; for (let j = 0; j < L.nH; j++) s += p[k++] * h[j]; y[i] = s; }
  for (let i = 0; i < L.nOut; i++) y[i] += p[k++];
  return { h, y };
}
function mlpB(p, g, L, inp, c, dy) {
  const b1 = L.o + L.nH * L.nIn, w2 = b1 + L.nH, b2 = w2 + L.nOut * L.nH, dh = new Float64Array(L.nH);
  for (let i = 0; i < L.nOut; i++) { g[b2 + i] += dy[i]; for (let j = 0; j < L.nH; j++) { g[w2 + i * L.nH + j] += dy[i] * c.h[j]; dh[j] += dy[i] * p[w2 + i * L.nH + j]; } }
  for (let j = 0; j < L.nH; j++) { const a = dh[j] * (1 - c.h[j] * c.h[j]); g[b1 + j] += a; for (let k = 0; k < L.nIn; k++) g[L.o + j * L.nIn + k] += a * inp[k]; }
}
const HS = 0.5; // generation term bound: |H| <= 0.5 per dim; modulation gain G = 2 sigmoid in (0,2)
function makeModel(kind) {
  const spec = { size: 0, kind };
  if (kind === 'noq') spec.F = mlp(spec, 6, 35, 2);
  else if (kind === 'concat') spec.F = mlp(spec, 7, 32, 2);
  else if (kind === 'concat2x') spec.F = mlp(spec, 7, 64, 2);
  else if (kind === 'icd_context') {
    spec.F = mlp(spec, 6, 16, 2);
    spec.G = mlp(spec, 7, 8, 2);
    spec.H = mlp(spec, 7, 9, 2);
  }
  else {
    spec.useG = kind !== 'icd_noG'; spec.useH = kind !== 'icd_noH';
    spec.F = mlp(spec, 6, 24, 2);
    if (spec.useG) spec.G = mlp(spec, 3, spec.useH ? 8 : 16, 2);
    if (spec.useH) spec.H = mlp(spec, 3, spec.useG ? 8 : 16, 2);
  }
  return spec;
}
const inZXM = s => [s.z[0], s.z[1], s.x[0], s.x[1], s.m[0], s.m[1]];
const inZXMQ = s => [s.z[0], s.z[1], s.x[0], s.x[1], s.m[0], s.m[1], s.q];
const inZQ = s => [s.z[0], s.z[1], s.q];
function forward(M, p, s) {
  if (M.kind === 'noq') { const c = mlpF(p, M.F, inZXM(s)); return { y: c.y, c }; }
  if (M.kind.startsWith('concat')) { const c = mlpF(p, M.F, inZXMQ(s)); return { y: c.y, c }; }
  if (M.kind === 'icd_context') {
    const cf = mlpF(p, M.F, inZXM(s)), inp = inZXMQ(s);
    const cg = mlpF(p, M.G, inp), ch = mlpF(p, M.H, inp);
    const u = Array.from(cg.y, tanh), v = Array.from(ch.y, tanh);
    const G = u.map(a => 1 + s.q * a), H = v.map(a => 0.75 * s.q * a);
    return { y: G.map((a,i) => a*cf.y[i]+H[i]), cf,cg,ch,u,v,G,H };
  }
  const cf = mlpF(p, M.F, inZXM(s)), zq = inZQ(s);
  const cg = M.useG ? mlpF(p, M.G, zq) : null, ch = M.useH ? mlpF(p, M.H, zq) : null;
  const G = cg ? [2 * sig(cg.y[0]), 2 * sig(cg.y[1])] : [1, 1];
  const H = ch ? [HS * tanh(ch.y[0]), HS * tanh(ch.y[1])] : [0, 0];
  return { y: [G[0] * cf.y[0] + H[0], G[1] * cf.y[1] + H[1]], cf, cg, ch, G, H };
}
function backward(M, p, g, s, f, dy) {
  if (M.kind === 'noq') return mlpB(p, g, M.F, inZXM(s), f.c, dy);
  if (M.kind.startsWith('concat')) return mlpB(p, g, M.F, inZXMQ(s), f.c, dy);
  if (M.kind === 'icd_context') {
    mlpB(p,g,M.F,inZXM(s),f.cf,dy.map((a,i)=>a*f.G[i]));
    mlpB(p,g,M.G,inZXMQ(s),f.cg,dy.map((a,i)=>a*f.cf.y[i]*s.q*(1-f.u[i]**2)));
    mlpB(p,g,M.H,inZXMQ(s),f.ch,dy.map((a,i)=>a*0.75*s.q*(1-f.v[i]**2)));
    return;
  }
  mlpB(p, g, M.F, inZXM(s), f.cf, [dy[0] * f.G[0], dy[1] * f.G[1]]);
  if (M.useG) mlpB(p, g, M.G, inZQ(s), f.cg, [0, 1].map(i => dy[i] * f.cf.y[i] * f.G[i] * (1 - f.G[i] / 2)));
  if (M.useH) mlpB(p, g, M.H, inZQ(s), f.ch, [0, 1].map(i => dy[i] * (HS - f.H[i] * f.H[i] / HS)));
}
const predict = (M, p, s) => forward(M, p, s).y;
function init(M, seed) {
  const r = rng(seed * 7919 + 13), p = new Float64Array(M.size);
  for (const L of [M.F, M.G, M.H].filter(Boolean)) {
    let k = L.o; const a1 = Math.sqrt(6 / (L.nIn + L.nH)), a2 = Math.sqrt(6 / (L.nH + L.nOut));
    for (let i = 0; i < L.nH * L.nIn; i++) p[k++] = uni(r, -a1, a1); k += L.nH;
    for (let i = 0; i < L.nOut * L.nH; i++) p[k++] = uni(r, -a2, a2);
  }
  return p;
}
function lossGrad(M, p, batch, g) {
  if (g) g.fill(0);
  let L = 0;
  for (const s of batch) {
    const f = forward(M, p, s), e = [f.y[0] - s.dz[0], f.y[1] - s.dz[1]];
    L += (e[0] * e[0] + e[1] * e[1]) / 2;
    if (g) backward(M, p, g, s, f, [e[0] / batch.length, e[1] / batch.length]);
  }
  return L / batch.length; // = MSE averaged over samples and both dims
}
const finiteArr = a => { for (const v of a) if (!Number.isFinite(v)) return false; return true; };
function train(M, data, seed) {
  const p = init(M, seed), g = new Float64Array(M.size), m1 = new Float64Array(M.size), m2 = new Float64Array(M.size);
  const r = rng(seed * 104729 + 7), idx = data.map((_, i) => i);
  let step = 0, maxGrad = 0, lastGrad = 0, nonFinite = 0, curve = [];
  for (let ep = 0; ep < BUDGET.epochs; ep++) {
    for (let i = idx.length - 1; i > 0; i--) { const j = Math.floor(r() * (i + 1)); [idx[i], idx[j]] = [idx[j], idx[i]]; }
    const lr = BUDGET.lr * (ep >= BUDGET.epochs * BUDGET.lrDecayAt ? BUDGET.lrDecay : 1);
    for (let b = 0; b < idx.length; b += BUDGET.batch) {
      const L = lossGrad(M, p, idx.slice(b, b + BUDGET.batch).map(i => data[i]), g);
      let n2 = 0; for (const v of g) n2 += v * v; const gn = Math.sqrt(n2);
      if (!Number.isFinite(L) || !Number.isFinite(gn)) { nonFinite++; continue; }
      maxGrad = Math.max(maxGrad, gn); lastGrad = gn; step++;
      const c1 = 1 - BUDGET.b1 ** step, c2 = 1 - BUDGET.b2 ** step;
      for (let k = 0; k < M.size; k++) { m1[k] = BUDGET.b1 * m1[k] + (1 - BUDGET.b1) * g[k]; m2[k] = BUDGET.b2 * m2[k] + (1 - BUDGET.b2) * g[k] * g[k]; p[k] -= lr * (m1[k] / c1) / (Math.sqrt(m2[k] / c2) + BUDGET.eps); }
    }
    if (ep === 0 || (ep + 1) % 30 === 0) curve.push(lossGrad(M, p, data));
  }
  return { p, stats: { steps: step, maxGradNorm: maxGrad, finalGradNorm: lastGrad, nonFiniteSteps: nonFinite, paramsFinite: finiteArr(p), trainCurve: curve } };
}
function gradcheck(kind) {
  const M = makeModel(kind), p = init(M, 99), batch = t2Data('structured', 4242, 8, 'id'), g = new Float64Array(M.size);
  lossGrad(M, p, batch, g); let worst = 0;
  for (let k = 0; k < M.size; k++) {
    const o = p[k], h = 1e-6; p[k] = o + h; const a = lossGrad(M, p, batch); p[k] = o - h; const b = lossGrad(M, p, batch); p[k] = o;
    const num = (a - b) / (2 * h); worst = Math.max(worst, Math.abs(num - g[k]) / Math.max(1e-6, Math.abs(num) + Math.abs(g[k])));
  }
  return worst;
}

// ---------- evaluation ----------
const mse = (M, p, rows) => lossGrad(M, p, rows); // mean squared error over samples and both output dims
const rmsePairs = list => Math.sqrt(list.reduce((a, v) => a + v, 0) / list.length);
function qIntervention(M, p, law, rows) { // do(q=-0.6) vs do(q=+0.6) with z,x,m fixed (inside training q range)
  return rmsePairs(rows.slice(0, 300).map(s => { const a = { ...s, q: -0.6 }, b = { ...s, q: 0.6 };
    const pa = predict(M, p, a), pb = predict(M, p, b), ya = LAWS[law](a.z, a.x, a.m, a.q), yb = LAWS[law](b.z, b.x, b.m, b.q);
    return ((pb[0] - pa[0] - yb[0] + ya[0]) ** 2 + (pb[1] - pa[1] - yb[1] + ya[1]) ** 2) / 2; }));
}
function generationProbe(M, p, law) { // axiom B probe: z=0, x=0, m=0 (base change F*=0 in structured law), q grid
  const out = []; for (let i = 0; i <= 20; i++) { const s = { z: [0, 0], x: [0, 0], m: [0, 0], q: -0.7 + 1.4 * i / 20 };
    const y = predict(M, p, s), t = LAWS[law](s.z, s.x, s.m, s.q); out.push(((y[0] - t[0]) ** 2 + (y[1] - t[1]) ** 2) / 2); }
  return rmsePairs(out);
}
function ablation(M, p, rows, key) { // error increase when an input is clamped at evaluation: do(q=0) or do(m=0)
  const clamp = rows.map(s => key === 'q' ? { ...s, q: 0 } : { ...s, m: [0, 0] });
  return mse(M, p, clamp) - mse(M, p, rows);
}
function rollout(M, p, traj, H) { // model feeds back its own z; x, m, q exogenous (passive input)
  let z = traj[0].z.slice(); const err = [];
  for (let t = 0; t < H && t < traj.length; t++) {
    if (t > 0) { const tz = traj[t].z; err.push(((z[0] - tz[0]) ** 2 + (z[1] - tz[1]) ** 2) / 2); }
    const d = predict(M, p, { ...traj[t], z }); z = [z[0] + d[0], z[1] + d[1]];
  }
  return err;
}
function rolloutMSE(M, p, trajs, horizons) {
  const res = {}; for (const h of horizons) { const e = trajs.map(tr => rollout(M, p, tr, h + 1)[h - 1]); res['h' + h] = e.reduce((a, v) => a + v, 0) / e.length; }
  return res;
}
function experienceDivergence(M, p, law) { // same initial z,b; two different experienced x sequences; 20 steps
  const r = rng(DATA.probe), errs = [], mags = [];
  for (let i = 0; i < 100; i++) {
    const z0 = [uni(r, -1, 1), uni(r, -1, 1)], b0 = uni(r, 0.2, 0.8);
    const seq = () => { const xs = [[uni(r, -1, 1), uni(r, -1, 1)]]; for (let t = 0; t < 21; t++) { const x = xs[t]; xs.push([clip(0.7 * x[0] + 0.3 * uni(r, -1, 1), -1, 1), clip(0.7 * x[1] + 0.3 * uni(r, -1, 1), -1, 1)]); } return xs; };
    const ta = trajectory(law, rng(9000 + i), 21, 'setpoint', z0, b0, seq()), tb = trajectory(law, rng(9000 + i), 21, 'setpoint', z0, b0, seq());
    const end = tr => { let z = tr[0].z.slice(); for (let t = 0; t < 20; t++) { const d = predict(M, p, { ...tr[t], z }); z = [z[0] + d[0], z[1] + d[1]]; } return z; };
    const pa = end(ta), pb = end(tb), td = [tb[20].z[0] - ta[20].z[0], tb[20].z[1] - ta[20].z[1]];
    errs.push(((pb[0] - pa[0] - td[0]) ** 2 + (pb[1] - pa[1] - td[1]) ** 2) / 2); mags.push((td[0] ** 2 + td[1] ** 2) / 2);
  }
  return { diffRMSE: rmsePairs(errs), trueDiffRMS: rmsePairs(mags) };
}
function stress(M, p) { // free-run 1000 steps: constant extreme q with x=m=0, and q=+-1 with random bounded x
  const r = rng(31337); let maxAbs = 0, finite = true;
  for (const q of [-1, 1]) for (const noisy of [false, true]) {
    let z = [0.9, -0.9];
    for (let t = 0; t < 1000; t++) { const x = noisy ? [uni(r, -1, 1), uni(r, -1, 1)] : [0, 0];
      const d = predict(M, p, { z, x, m: [0, 0], q }); z = [z[0] + d[0], z[1] + d[1]];
      if (!Number.isFinite(z[0]) || !Number.isFinite(z[1])) { finite = false; break; }
      maxAbs = Math.max(maxAbs, Math.abs(z[0]), Math.abs(z[1])); }
  }
  return { maxAbsZ: maxAbs, finite };
}

const MODELS = ['noq', 'concat', 'concat2x', 'icd', 'icd_noH', 'icd_noG'];
const stat = xs => { const m = xs.reduce((a, v) => a + v, 0) / xs.length; return { mean: m, std: Math.sqrt(xs.reduce((a, v) => a + (v - m) ** 2, 0) / Math.max(1, xs.length - 1)), n: xs.length }; };
function summarize(runs) { const keys = Object.keys(runs[0]).filter(k => typeof runs[0][k] === 'number'); return Object.fromEntries(keys.map(k => [k, stat(runs.map(r => r[k]))])); }

function runT2(law) {
  const train_ = t2Data(law, DATA.t2Train, 4000, 'id');
  const tests = { id: t2Data(law, DATA.t2Test, 2000, 'id'), oodq: t2Data(law, DATA.t2Test + 1, 2000, 'oodq'), region: t2Data(law, DATA.t2Test + 2, 1000, 'region') };
  const out = {};
  for (const kind of MODELS) {
    const M = makeModel(kind), runs = [], stab = [];
    for (const seed of SEEDS) {
      const { p, stats } = train(M, train_, seed), st = stress(M, p);
      runs.push({ idMSE: mse(M, p, tests.id), oodqMSE: mse(M, p, tests.oodq), regionMSE: mse(M, p, tests.region),
        qInterventionRMSE: qIntervention(M, p, law, tests.id), generationRMSE: generationProbe(M, p, law),
        ablateQ: ablation(M, p, tests.id, 'q'), ablateM: ablation(M, p, tests.id, 'm') });
      stab.push({ seed, ...stats, stress: st });
    }
    out[kind] = { params: M.size, metrics: summarize(runs), perSeed: runs, stability: stab };
  }
  return { law, trainN: train_.length, testN: Object.fromEntries(Object.entries(tests).map(([k, v]) => [k, v.length])), models: out };
}
function runT3(law) {
  const trainTr = t3Trajs(law, DATA.t3Train, 80, 60, 'setpoint'), train_ = trainTr.flat();
  const testA = t3Trajs(law, DATA.t3Test, 30, 60, 'setpoint'), testB = t3Trajs(law, DATA.t3Test + 1, 30, 60, 'directional');
  const qr = rows => { const qs = rows.map(s => s.q); return [Math.min(...qs), Math.max(...qs)]; };
  const corr = rows => { const a = rows.map(s => s.q), b = rows.map(s => s.x[0]); const ma = stat(a).mean, mb = stat(b).mean; let c = 0, va = 0, vb = 0; for (let i = 0; i < a.length; i++) { c += (a[i] - ma) * (b[i] - mb); va += (a[i] - ma) ** 2; vb += (b[i] - mb) ** 2; } return c / Math.sqrt(va * vb); };
  const out = {};
  for (const kind of MODELS) {
    const M = makeModel(kind), runs = [], stab = [];
    for (const seed of SEEDS) {
      const { p, stats } = train(M, train_, seed), rA = rolloutMSE(M, p, testA, [1, 10, 50]), rB = rolloutMSE(M, p, testB, [1, 10, 50]), ex = experienceDivergence(M, p, law);
      runs.push({ oneStepA: mse(M, p, testA.flat()), oneStepB: mse(M, p, testB.flat()), rollA10: rA.h10, rollA50: rA.h50, rollB10: rB.h10, rollB50: rB.h50,
        experienceDiffRMSE: ex.diffRMSE, ablateQ: ablation(M, p, testA.flat(), 'q'), ablateM: ablation(M, p, testA.flat(), 'm') });
      stab.push({ seed, ...stats, stress: stress(M, p), trueExperienceDiffRMS: ex.trueDiffRMS });
    }
    out[kind] = { params: M.size, metrics: summarize(runs), perSeed: runs, stability: stab };
  }
  const zmax = rows => Math.max(...rows.map(s => Math.max(Math.abs(s.z[0]), Math.abs(s.z[1]))));
  return { law, trainTransitions: train_.length, data: { qRangeA: qr(testA.flat()), qRangeB: qr(testB.flat()), corrQX0_A: corr(testA.flat()), corrQX0_B: corr(testB.flat()), maxAbsTrueZ: zmax([...train_, ...testA.flat(), ...testB.flat()]) }, models: out };
}

// ICD-001 T3.1: predeclared short screening, original two laws and fixed held-out splits.
// Success gate: contextual model must reduce original ICD entangled ID and intervention
// errors by >= 50%, be within 2x concat ID on both laws, preserve q=0 neutrality,
// finite parameters/predictions and stress |z| < 10. Not a deployment or generality claim.
function runContextScreen() {
  const kinds=['concat','icd','icd_context'], seeds=[1,2,3];
  const grad=Object.fromEntries(kinds.map(k=>[k,gradcheck(k)]));
  if(Object.values(grad).some(v=>!(v<1e-5))) throw Error('gradient check');
  BUDGET.epochs=70;
  const out={seeds,epochs:BUDGET.epochs,trainN:1500,grad,results:{}};
  for(const law of ['structured','entangled']){
    const data=t2Data(law,DATA.t2Train,1500,'id');
    const id=t2Data(law,DATA.t2Test,600,'id'), ood=t2Data(law,DATA.t2Test+1,600,'oodq'), region=t2Data(law,DATA.t2Test+2,400,'region');
    const models={};
    for(const kind of kinds){
      const M=makeModel(kind), runs=[];
      for(const seed of seeds){
        const {p,stats}=train(M,data,seed);
        const st=stress(M,p);
        const neutral=kind==='icd_context'?Math.max(...id.map(s=>{const z={...s,q:0}, f=forward(M,p,z);return Math.max(...f.y.map((v,i)=>Math.abs(v-f.cf.y[i])))})):null;
        runs.push({id:mse(M,p,id),ood:mse(M,p,ood),region:mse(M,p,region),intervention:qIntervention(M,p,law,id),generation:generationProbe(M,p,law),stress:st.maxAbsZ,finite:st.finite&&stats.paramsFinite&&stats.nonFiniteSteps===0,neutral});
      }
      models[kind]={params:M.size,metrics:summarize(runs),finite:runs.every(r=>r.finite),perSeed:runs};
    }
    out.results[law]=models;
  }
  const e=out.results.entangled,s=out.results.structured,c='icd_context',mean=(o,k,m)=>o[k].metrics[m].mean;
  out.gates={entangledID:mean(e,c,'id')<=.5*mean(e,'icd','id'),entangledIntervention:mean(e,c,'intervention')<=.5*mean(e,'icd','intervention'),relativeID:[s,e].every(o=>mean(o,c,'id')<=2*mean(o,'concat','id')),neutral:[s,e].every(o=>o[c].perSeed.every(r=>r.neutral===0)),stability:[s,e].every(o=>Object.values(o).every(m=>m.finite&&m.perSeed.every(r=>r.stress<10)))};
  return out;
}

const only = process.argv[2];
if (only === 'context') { console.log(JSON.stringify(runContextScreen(), null, 2)); } else {
const t0 = Date.now();
const result = { seeds: SEEDS, dataSeeds: DATA, budget: BUDGET, noise: NOISE, node: process.version };
result.gradcheck = Object.fromEntries(MODELS.map(k => [k, gradcheck(k)]));
if (!only || only === 't2') result.T2 = { structured: runT2('structured'), entangled: runT2('entangled') };
if (!only || only === 't3') result.T3 = { structured: runT3('structured'), entangled: runT3('entangled') };
result.elapsedSec = (Date.now() - t0) / 1000;
console.log(JSON.stringify(result, null, 1));

}
