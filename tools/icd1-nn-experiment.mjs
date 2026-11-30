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
// T3.1 held-out families (designed before any T3.1 run; never used for model or hyperparameter choice).
LAWS.rotary = (z, x, m, q) => { // q- and memory-dependent rotation mixes the two state dims (not diagonal)
  const th = 0.9 * q + 0.5 * q * m[0], c = Math.cos(th), s = Math.sin(th);
  const b = [0.5 * tanh(x[0] + 0.4 * z[1]), 0.45 * tanh(x[1] - 0.3 * z[0] + 0.5 * m[1])];
  return [c * b[0] - s * b[1] - 0.28 * z[0] + 0.12 * Math.sin(2 * q) * (1 - 0.5 * z[1] * z[1]),
          s * b[0] + c * b[1] - 0.28 * z[1] + 0.096 * q * Math.cos(1.2 * z[0])];
};
LAWS.gated = (z, x, m, q) => { // dead zone |q|<0.35, memory-dependent sign of modulation, q-squared damping
  const sg = Math.sign(q) * Math.max(0, Math.abs(q) - 0.35) / 0.65;
  return [-0.3 * z[0] + 0.5 * tanh(x[0]) * (1 + 0.8 * sg * tanh(3 * m[0])) + 0.15 * sg * (1 - 0.5 * z[0] * z[0]),
          -0.25 * z[1] + 0.4 * Math.sin(1.3 * x[1] + 0.6 * sg * z[0]) + 0.12 * sg * m[1] - 0.1 * sg * sg * z[1]];
};
// T3.1b fresh held-out family, written after T3.1 results and before any T3.1b run: q-gated shear coupling + memory.
LAWS.shear = (z, x, m, q) => {
  const b = [0.45 * tanh(x[0] - 0.3 * z[1]), 0.4 * Math.sin(1.2 * x[1] + 0.4 * m[1])];
  return [b[0] + 0.35 * q * b[1] * Math.cos(m[0]) - 0.27 * z[0] + 0.1 * tanh(2 * q) * Math.cos(z[1]),
          b[1] - 0.25 * q * b[0] - 0.24 * z[1] + 0.1 * tanh(2 * q) * Math.sin(z[0] + 0.5) * (1 - 0.3 * m[0])];
};
// T3.2 fresh held-out family, written before any T3.2 run and excluded from T3.2 stage A (used only in stage B):
// q changes the time constant of relaxation toward an input-driven target (modulates the decay term too).
LAWS.timescale = (z, x, m, q) => {
  const k = 0.3 * (1 + 0.6 * tanh(1.5 * q * (1 + m[1]))), u = [tanh(x[0] + 0.5 * m[0] - 0.3 * z[1]), tanh(0.8 * x[1] - 0.4 * z[0]) * Math.cos(0.5 * q)];
  return [k * (u[0] - z[0]) + 0.08 * Math.sin(2 * q) * (1 - z[1] * z[1]), k * (u[1] - z[1]) + 0.08 * Math.sin(2 * q) * z[0] * m[1]];
};
const NOISE = 0.003;
const inQ = (q, lim) => Math.abs(q) <= lim;
const inRegion = s => s.z[0] > 0.3 && s.x[1] < -0.3 && s.q > 0.2; // held-out combination for T2

// T2: independent transition pairs; train excludes |q|>0.7 and the held-out region.
function t2Data(law, seed, n, kind) {
  const r = rng(seed), out = [];
  while (out.length < n) {
    const s = { z: [uni(r, -1, 1), uni(r, -1, 1)], x: [uni(r, -1, 1), uni(r, -1, 1)], m: [uni(r, -0.6, 0.6), uni(r, -0.6, 0.6)], q: uni(r, -1, 1) };
    const box = s.z[0] > 0.3 && s.x[1] < -0.3; // T3.2 probes: same (z,x) box as the held-out region, other q ranges
    const ok = kind === 'id' ? inQ(s.q, 0.7) && !inRegion(s) : kind === 'oodq' ? !inQ(s.q, 0.7) && !inRegion(s)
      : kind === 'mirror' ? box && s.q < -0.2 && s.q >= -0.7 : kind === 'boxlow' ? box && inQ(s.q, 0.2) : kind === 'regionin' ? inRegion(s) && s.q <= 0.7 : inRegion(s);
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
function mlpB(p, g, L, inp, c, dy, extraDh = null, dInp = null) { // extraDh: upstream grad on hidden h; dInp: receives grad on inputs
  const b1 = L.o + L.nH * L.nIn, w2 = b1 + L.nH, b2 = w2 + L.nOut * L.nH, dh = new Float64Array(L.nH);
  for (let i = 0; i < L.nOut; i++) { g[b2 + i] += dy[i]; for (let j = 0; j < L.nH; j++) { g[w2 + i * L.nH + j] += dy[i] * c.h[j]; dh[j] += dy[i] * p[w2 + i * L.nH + j]; } }
  if (extraDh) for (let j = 0; j < L.nH; j++) dh[j] += extraDh[j];
  for (let j = 0; j < L.nH; j++) { const a = dh[j] * (1 - c.h[j] * c.h[j]); g[b1 + j] += a; for (let k = 0; k < L.nIn; k++) { g[L.o + j * L.nIn + k] += a * inp[k]; if (dInp) dInp[k] += a * p[L.o + j * L.nIn + k]; } }
}
const HS = 0.5; // generation term bound: |H| <= 0.5 per dim; modulation gain G = 2 sigmoid in (0,2)
// T3.1 ablation kinds. icd_context = (ctx, neutral, H). ctx_fact re-implements it through the factorial path (code check only).
const T31_FACTORIAL = {
  ctx_fact:   { ctx: true,  neutral: true,  useH: true,  gH: 8,  hH: 9 }, // 320 params, must equal icd_context
  ctx_free:   { ctx: true,  neutral: false, useH: true,  gH: 8,  hH: 9 }, // 320: context, no q=0 neutrality (G=2sig, H=0.5tanh)
  zq_neutral: { ctx: false, neutral: true,  useH: true,  gH: 8,  hH: 8 }, // 318: neutrality without context (G,H see z,q)
  ctx_noH:    { ctx: true,  neutral: true,  useH: false, gH: 17 },        // 318: context + neutrality, generation term removed
};
const T31_SHARED = ['shared', 'frozen_icd', 'frozen_adapter', 'base', 'mix', 'mix_noH', 'frozen_mix', 'frozen_neutral', 'frozen_neutral_bounded', 'full_neutral', 'full_neutral_bounded'];
const ADDK = ['frozen_adapter', 'frozen_neutral', 'frozen_neutral_bounded', 'full_neutral', 'full_neutral_bounded', 'frozen_nb_s2', 'frozen_nb_w2']; // T3.2: additive heads F + A
// T3.2 stage B mechanism ablations (registered after stage A diagnosis): s2 = bounds doubled (strength), w2 = head width doubled.
const T32B_MODELS = ['frozen_neutral_bounded', 'frozen_nb_s2', 'frozen_nb_w2', 'frozen_mix', 'frozen_mix_s2', 'frozen_mix_w2'];
T31_SHARED.push('frozen_nb_s2', 'frozen_nb_w2', 'frozen_mix_s2', 'frozen_mix_w2');
const MIXK = new Set(['mix', 'mix_noH', 'frozen_mix']);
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
  else if (T31_FACTORIAL[kind]) { // T3.1 factorial ablations of icd_context: context input x q=0 neutrality x generation term
    const f = T31_FACTORIAL[kind]; Object.assign(spec, f, { t31: 'factorial' });
    spec.F = mlp(spec, 6, f.ctx ? 16 : 24, 2);
    spec.G = mlp(spec, f.ctx ? 7 : 3, f.gH, 2);
    if (f.useH) spec.H = mlp(spec, f.ctx ? 7 : 3, f.hH, 2);
  }
  else if (T31_SHARED.includes(kind)) { // T3.1 shared-representation candidate: F hidden layer e(c) is the context read by G/H heads
    spec.t31 = 'shared'; spec.F = mlp(spec, 6, 16, 2);
    if (ADDK.includes(kind)) { spec.A = mlp(spec, 17, kind === 'frozen_nb_w2' ? 18 : 9, 2); if (kind === 'frozen_nb_s2') spec.aB = 1.5; }
    else if (kind === 'frozen_mix_s2' || kind === 'frozen_mix_w2') { spec.mix = true; spec.useH = true; spec.Mod = mlp(spec, 17, kind === 'frozen_mix_w2' ? 14 : 7, 6); if (kind === 'frozen_mix_s2') { spec.tB = 1.0; spec.hB = 1.5; } }
    else if (kind === 'mix' || kind === 'frozen_mix') { spec.mix = true; spec.useH = true; spec.Mod = mlp(spec, 17, 7, 6); }
    else if (kind === 'mix_noH') { spec.mix = true; spec.useH = false; spec.Mod = mlp(spec, 17, 8, 4); }
    else if (kind !== 'base') spec.Mod = mlp(spec, 17, 8, 4);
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
  if (M.t31 === 'factorial') {
    const cf = mlpF(p, M.F, inZXM(s)), inp = M.ctx ? inZXMQ(s) : inZQ(s);
    const cg = mlpF(p, M.G, inp), ch = M.useH ? mlpF(p, M.H, inp) : null;
    const u = Array.from(cg.y, M.neutral ? tanh : sig), v = ch ? Array.from(ch.y, tanh) : [0, 0];
    const G = M.neutral ? u.map(a => 1 + s.q * a) : u.map(a => 2 * a), H = M.neutral ? v.map(a => 0.75 * s.q * a) : v.map(a => HS * a);
    return { y: G.map((a, i) => a * cf.y[i] + H[i]), cf, cg, ch, inp, u, v, G, H };
  }
  if (M.t31 === 'shared') {
    const cf = mlpF(p, M.F, inZXM(s));
    if (M.kind === 'base') return { y: cf.y, cf };
    const inp = [...cf.h, s.q];
    if (M.A) {
      const ca = mlpF(p, M.A, inp);
      const neutral = M.kind !== 'frozen_adapter', bounded = ['frozen_neutral_bounded', 'full_neutral_bounded', 'frozen_nb_s2', 'frozen_nb_w2'].includes(M.kind);
      const delta = Array.from(ca.y, a => bounded ? (M.aB ?? 0.75)*s.q*tanh(a) : neutral ? s.q*a : a);
      return { y: delta.map((v,i)=>cf.y[i]+v), cf, ca, inp, neutral, bounded };
    }
    if (M.mix) { // T3.1b: G = I + q*T, T = 0.5 tanh(U) full 2x2 (||qT||_F <= |q|), H = 0.75 q tanh(V); exact q=0 neutrality
      const tB = M.tB ?? 0.5, hB = M.hB ?? 0.75;
      const cm = mlpF(p, M.Mod, inp), t = [0, 1, 2, 3].map(i => tB * tanh(cm.y[i])), v = M.useH ? [tanh(cm.y[4]), tanh(cm.y[5])] : [0, 0], F = cf.y;
      const y = [F[0] + s.q * (t[0] * F[0] + t[1] * F[1]) + hB * s.q * v[0], F[1] + s.q * (t[2] * F[0] + t[3] * F[1]) + hB * s.q * v[1]];
      return { y, cf, cm, inp, t, v };
    }
    const cm = mlpF(p, M.Mod, inp), u = [tanh(cm.y[0]), tanh(cm.y[1])], v = [tanh(cm.y[2]), tanh(cm.y[3])];
    const G = u.map(a => 1 + s.q * a), H = v.map(a => 0.75 * s.q * a);
    return { y: G.map((a, i) => a * cf.y[i] + H[i]), cf, cm, inp, u, v, G, H };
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
  if (M.t31 === 'factorial') {
    mlpB(p, g, M.F, inZXM(s), f.cf, dy.map((a, i) => a * f.G[i]));
    mlpB(p, g, M.G, f.inp, f.cg, dy.map((a, i) => a * f.cf.y[i] * (M.neutral ? s.q * (1 - f.u[i] ** 2) : 2 * f.u[i] * (1 - f.u[i]))));
    if (M.useH) mlpB(p, g, M.H, f.inp, f.ch, dy.map((a, i) => a * (M.neutral ? 0.75 * s.q : HS) * (1 - f.v[i] ** 2)));
    return;
  }
  if (M.t31 === 'shared') {
    if (M.kind === 'base') return mlpB(p, g, M.F, inZXM(s), f.cf, dy);
    const dInp = new Float64Array(17);
    if (M.A) {
      const da = dy.map((a,i)=>a*(f.bounded?(M.aB ?? 0.75)*s.q*(1-tanh(f.ca.y[i])**2):f.neutral?s.q:1));
      mlpB(p, g, M.A, f.inp, f.ca, da, null, dInp);
      return mlpB(p, g, M.F, inZXM(s), f.cf, dy, dInp.subarray(0, 16));
    }
    if (M.mix) {
      const F = f.cf.y, q = s.q, dt = [dy[0] * q * F[0], dy[0] * q * F[1], dy[1] * q * F[0], dy[1] * q * F[1]];
      const dm = M.tB ? dt.map((a, i) => a * (M.tB - f.t[i] * f.t[i] / M.tB)) : dt.map((a, i) => a * (0.5 - 2 * f.t[i] * f.t[i])); // d(b tanh u)/du = b - t^2/b
      if (M.useH) dm.push(...[0, 1].map(i => dy[i] * (M.hB ?? 0.75) * q * (1 - f.v[i] ** 2)));
      const dF = [dy[0] * (1 + q * f.t[0]) + dy[1] * q * f.t[2], dy[0] * q * f.t[1] + dy[1] * (1 + q * f.t[3])];
      mlpB(p, g, M.Mod, f.inp, f.cm, dm, null, dInp);
      return mlpB(p, g, M.F, inZXM(s), f.cf, dF, dInp.subarray(0, 16));
    }
    const dm = [0, 1].map(i => dy[i] * f.cf.y[i] * s.q * (1 - f.u[i] ** 2)).concat([0, 1].map(i => dy[i] * 0.75 * s.q * (1 - f.v[i] ** 2)));
    mlpB(p, g, M.Mod, f.inp, f.cm, dm, null, dInp);
    return mlpB(p, g, M.F, inZXM(s), f.cf, dy.map((a, i) => a * f.G[i]), dInp.subarray(0, 16));
  }
  mlpB(p, g, M.F, inZXM(s), f.cf, [dy[0] * f.G[0], dy[1] * f.G[1]]);
  if (M.useG) mlpB(p, g, M.G, inZQ(s), f.cg, [0, 1].map(i => dy[i] * f.cf.y[i] * f.G[i] * (1 - f.G[i] / 2)));
  if (M.useH) mlpB(p, g, M.H, inZQ(s), f.ch, [0, 1].map(i => dy[i] * (HS - f.H[i] * f.H[i] / HS)));
}
const predict = (M, p, s) => forward(M, p, s).y;
function init(M, seed) {
  const r = rng(seed * 7919 + 13), p = new Float64Array(M.size);
  for (const L of [M.F, M.G, M.H, M.Mod, M.A].filter(Boolean)) {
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
function train(M, data, seed, opts = {}) { // opts.p0: start params; opts.freeze: params [0, freeze) are not updated
  const fz = opts.freeze || 0, p = opts.p0 ? Float64Array.from(opts.p0) : init(M, seed), g = new Float64Array(M.size), m1 = new Float64Array(M.size), m2 = new Float64Array(M.size);
  const r = rng(seed * 104729 + 7), idx = data.map((_, i) => i);
  let step = 0, maxGrad = 0, lastGrad = 0, nonFinite = 0, curve = [];
  for (let ep = 0; ep < BUDGET.epochs; ep++) {
    for (let i = idx.length - 1; i > 0; i--) { const j = Math.floor(r() * (i + 1)); [idx[i], idx[j]] = [idx[j], idx[i]]; }
    const lr = BUDGET.lr * (ep >= BUDGET.epochs * BUDGET.lrDecayAt ? BUDGET.lrDecay : 1);
    for (let b = 0; b < idx.length; b += BUDGET.batch) {
      const L = lossGrad(M, p, idx.slice(b, b + BUDGET.batch).map(i => data[i]), g);
      let n2 = 0; for (let k = fz; k < M.size; k++) n2 += g[k] * g[k]; const gn = Math.sqrt(n2);
      if (!Number.isFinite(L) || !Number.isFinite(gn)) { nonFinite++; continue; }
      maxGrad = Math.max(maxGrad, gn); lastGrad = gn; step++;
      const c1 = 1 - BUDGET.b1 ** step, c2 = 1 - BUDGET.b2 ** step;
      for (let k = fz; k < M.size; k++) { m1[k] = BUDGET.b1 * m1[k] + (1 - BUDGET.b1) * g[k]; m2[k] = BUDGET.b2 * m2[k] + (1 - BUDGET.b2) * g[k] * g[k]; p[k] -= lr * (m1[k] / c1) / (Math.sqrt(m2[k] / c2) + BUDGET.eps); }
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

// ---------- ICD-001 T3.1: full-budget revalidation, factorial ablations, held-out families, frozen-base test ----------
// Pre-registered before the first T3.1 run (see ICD-001.md T3.1-R). Budget = original BUDGET (120 epochs), seeds 1-5.
//   R1 gradcheck < 1e-5 for every T3.1 kind; ctx_fact reproduces icd_context exactly.
//   R2 no non-finite step/parameter; 1000-step stress |z| < 10; 300-step rollouts finite.
//   R3 neutral kinds: |y(q=0) - F(c)| = 0; frozen_icd: prediction at q=0 equals the frozen base exactly.
//   A-ctx / A-neu: effect present when |mean difference| > std sum (idMSE, oneStepB, rollB50) per env.
//   A-gen (axiom B): ctx_noH generationRMSE > 2 x icd_context in every env.
//   J1 idMSE and oneStepA <= 1.5 x concat in all 4 envs. J2 held-out envs (rotary, gated): oodqMSE, regionMSE,
//   rollB50, long300B <= 1.5 x concat. J3 qInterventionRMSE <= 1.5 x concat in all envs. J4 = A-gen. J5 = R2 and R3.
//   J6 frozen_icd idMSE and oneStepA <= 1.5 x frozen_adapter in all envs.
//   Verdict per candidate (icd_context, shared): all J pass -> conditional yes; J1-J5 pass, J6 fail -> conditional no; else no.
// Rationale for 1.5x parity rather than superiority: the claimed value of ICD is structural (exact q=0 preservation of the
// base dynamics, bounded modulation, separable generation), so it must be competitive, not necessarily more accurate.
const T31_ENVS = ['structured', 'entangled', 'rotary', 'gated'];
const T31_MODELS = ['noq', 'concat', 'concat2x', 'icd', 'icd_context', 'ctx_free', 'zq_neutral', 'ctx_noH', 'shared', 'frozen_icd', 'frozen_adapter'];
const NEUTRAL = new Set(['icd_context', 'zq_neutral', 'ctx_noH', 'shared', 'frozen_icd', 'mix', 'mix_noH', 'frozen_mix']);
const NEUTRAL32 = new Set([...NEUTRAL, 'frozen_neutral', 'frozen_neutral_bounded', 'full_neutral', 'full_neutral_bounded']);
// T3.1b (exploratory follow-up, registered after T3.1 results, before its own run): candidate 'mix' targets the diagonal-
// modulation weakness seen on rotary. Same J1-J6 thresholds; envs = 4 T3.1 envs + fresh 'shear' (held-out set = rotary,
// gated, shear). Change disclosed in advance: J5 is evaluated on the candidate and its frozen variant only (T3.1 J5 failed
// because an ablation model, zq_neutral, exceeded the stress bound). Reference models are retrained with identical seeds.
const T31B_ENVS = ['structured', 'entangled', 'rotary', 'gated', 'shear'];
const T31B_MODELS = ['noq', 'concat', 'concat2x', 'icd', 'icd_context', 'shared', 'mix', 'mix_noH', 'frozen_adapter', 'frozen_icd', 'frozen_mix'];
// ---------- ICD-001 T3.2 (full budget): neutral additive controls + held-out combination diagnosis ----------
// Pre-registered before the first T3.2 run (stage A). Budget = original BUDGET, seeds 1-5, data seeds as T3.1.
// Stage A envs: structured, entangled, rotary, gated, shear. 'timescale' is defined now and is excluded from stage A.
// Q1 (goal 1) per env, metrics idMSE, regionMSE, oodqMSE (t2) and long300B (t3); effect present = |mean diff| > std sum:
//   neutrality effect      = frozen_neutral_bounded vs frozen_adapter (and frozen_neutral vs frozen_adapter)
//   multiplicative effect  = frozen_icd / frozen_mix vs frozen_neutral_bounded (same bound 0.75|q|, same frozen base)
//   full-training analogue = shared / mix vs full_neutral_bounded.
//   Answer rule (idMSE): "multiplicative contributes" if a multiplicative head is significantly better than the bounded
//   neutral additive head in >= 3/5 envs and significantly worse in none; "neutrality alone" if significantly better in
//   0 envs; otherwise "environment-dependent".
// Q2 diagnosis probes (t2): for any model, base(c) = model(c, q=0), residual = model(c,q) - model(c,0); errors against the
//   noise-free law. Sets: region (held-out box, q>0.2), regionin (same, q<=0.7), mirror (same box, -0.7<=q<-0.2, in
//   training), boxlow (same box, |q|<=0.2, in training), id; q sweep over region contexts.
// Stage B (registered after stage A, before running it): at most 2 structural fixes justified by the probes, evaluated on
//   all 5 stage-A envs + timescale with the ORIGINAL J1-J6 (J2 held-out = rotary, gated, shear, timescale; reference =
//   fully trained concat; threshold 1.5x unchanged).
function sq2(a, b) { return ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) / 2; }
function decompose(M, p, law, rows) {
  let tot = 0, base = 0, res = 0;
  for (const s of rows) { const y = predict(M, p, s), y0 = predict(M, p, { ...s, q: 0 }), t = LAWS[law](s.z, s.x, s.m, s.q), t0 = LAWS[law](s.z, s.x, s.m, 0);
    tot += sq2(y, t); base += sq2(y0, t0); res += sq2([y[0] - y0[0], y[1] - y0[1]], [t[0] - t0[0], t[1] - t0[1]]); }
  return { tot: tot / rows.length, base: base / rows.length, res: res / rows.length };
}
function combinationProbes(M, p, law, sets) {
  const out = {};
  for (const [k, rows] of Object.entries(sets)) { const d = decompose(M, p, law, rows); out[k + '_tot'] = d.tot; out[k + '_base'] = d.base; out[k + '_res'] = d.res; }
  const ctx = sets.region.slice(0, 300);
  for (const q of [0.25, 0.45, 0.65, 0.85, 1]) out['sweep_q' + Math.round(q * 100)] = ctx.reduce((a, s) => a + sq2(predict(M, p, { ...s, q }), LAWS[law](s.z, s.x, s.m, q)), 0) / ctx.length;
  return out;
}
const T32A_ENVS = ['structured', 'entangled', 'rotary', 'gated', 'shear'];
const T32A_MODELS = ['concat', 'concat2x', 'icd_context', 'shared', 'mix', 'full_neutral', 'full_neutral_bounded',
  'frozen_adapter', 'frozen_neutral', 'frozen_neutral_bounded', 'frozen_icd', 'frozen_mix'];
function probeSets(law) { return { region: t2Data(law, 2101, 1000, 'region'), regionin: t2Data(law, 2102, 1000, 'regionin'), mirror: t2Data(law, 2103, 1000, 'mirror'), boxlow: t2Data(law, 2104, 1000, 'boxlow'), id: t2Data(law, 2105, 1000, 'id') }; }
function t32Q1(res, envs) {
  const m = (law, task, kind, k) => res.find(r => r.law === law && r.task === task).models[kind].metrics[k];
  const eff = (law, task, a, b, k) => { const x = m(law, task, a, k), y = m(law, task, b, k); return { ratio: x.mean / y.mean, sig: Math.abs(x.mean - y.mean) > x.std + y.std, better: x.mean < y.mean }; };
  const metrics = [['t2', 'idMSE'], ['t2', 'regionMSE'], ['t2', 'oodqMSE'], ['t3', 'long300B']];
  const pairs = { neutrality_bounded: ['frozen_neutral_bounded', 'frozen_adapter'], neutrality_plain: ['frozen_neutral', 'frozen_adapter'],
    mult_icd: ['frozen_icd', 'frozen_neutral_bounded'], mult_mix: ['frozen_mix', 'frozen_neutral_bounded'],
    full_shared: ['shared', 'full_neutral_bounded'], full_mix: ['mix', 'full_neutral_bounded'] };
  const table = {};
  for (const [name, [a, b]] of Object.entries(pairs)) table[name] = Object.fromEntries(envs.map(l => [l, Object.fromEntries(metrics.map(([t, k]) => [k, eff(l, t, a, b, k)]))]));
  const answer = name => { const v = envs.map(l => table[name][l].idMSE), w = v.filter(e => e.sig && e.better).length, worse = v.filter(e => e.sig && !e.better).length;
    return { betterEnvs: w, worseEnvs: worse, rule: w >= 3 && worse === 0 ? 'multiplicative contributes' : w === 0 ? 'neutrality alone' : 'environment-dependent' }; };
  return { table, answers: Object.fromEntries(['mult_icd', 'mult_mix', 'full_shared', 'full_mix'].map(n => [n, answer(n)])) };
}
function q0Deviation(M, p, rows) { // exact neutrality: y(q=0) - F(c)
  let w = 0; for (const s of rows) { const f = forward(M, p, { ...s, q: 0 }); for (let i = 0; i < 2; i++) w = Math.max(w, Math.abs(f.y[i] - f.cf.y[i])); } return w;
}
function t31bGates(res, checks) {
  const get = (law, task) => res.find(r => r.law === law && r.task === task), m = (law, task, kind, k) => get(law, task).models[kind].metrics[k];
  const le = (law, task, a, b, k, f = 1.5) => m(law, task, a, k).mean <= f * m(law, task, b, k).mean;
  const all = f => T31B_ENVS.every(f), held = ['rotary', 'gated', 'shear'];
  const stable = kind => res.every(r => r.models[kind].stability.every(s => s.nonFiniteSteps === 0 && s.paramsFinite && s.stress.finite && s.stress.maxAbsZ < 10 && s.longFinite !== false));
  const neutralOK = kind => res.every(r => r.models[kind].perSeed.every(x => x.q0Deviation === 0));
  const out = { gradOK: Object.values(checks.gradcheck).every(v => v < 1e-5) };
  for (const [c, cH, cF] of [['icd_context', null, 'frozen_icd'], ['shared', null, 'frozen_icd'], ['mix', 'mix_noH', 'frozen_mix']]) {
    const J1 = all(l => le(l, 't2', c, 'concat', 'idMSE') && le(l, 't3', c, 'concat', 'oneStepA'));
    const J2 = held.every(l => le(l, 't2', c, 'concat', 'oodqMSE') && le(l, 't2', c, 'concat', 'regionMSE') && le(l, 't3', c, 'concat', 'rollB50') && le(l, 't3', c, 'concat', 'long300B'));
    const J3 = all(l => le(l, 't2', c, 'concat', 'qInterventionRMSE'));
    const genRatio = cH ? Object.fromEntries(T31B_ENVS.map(l => [l, m(l, 't2', cH, 'generationRMSE').mean / m(l, 't2', c, 'generationRMSE').mean])) : null;
    const J4 = genRatio ? Object.values(genRatio).every(v => v > 2) : 'see T3.1 (ctx_noH)';
    const J5 = out.gradOK && stable(c) && stable(cF) && neutralOK(c) && neutralOK(cF) && res.every(r => r.models[cF].perSeed.every(x => x.baseDrift === 0));
    const J6 = all(l => le(l, 't2', cF, 'frozen_adapter', 'idMSE') && le(l, 't3', cF, 'frozen_adapter', 'oneStepA'));
    const J = { J1, J2, J3, J4, J5, J6 }, ok = v => v === true;
    out[c] = { ...J, genRatio, verdict: [J1, J2, J3, J5, J6].every(ok) && J4 !== false ? 'conditional yes' : [J1, J2, J3, J5].every(ok) && J4 !== false ? 'conditional no' : 'no' };
  }
  return out;
}
function baseDrift(M, p, B, pb, rows) { // MSE between model at q=0 and the frozen base model
  let e = 0; for (const s of rows) { const a = predict(M, p, { ...s, q: 0 }), b = predict(B, pb, s); e += ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) / 2; } return e / rows.length;
}
function jacobianStats(M, p, rows) { // spectral norm of d z'/d z (z' = z + dz) by central differences
  const norms = rows.map(s => { const h = 1e-5, J = [[0, 0], [0, 0]];
    for (let j = 0; j < 2; j++) { const zp = s.z.slice(), zm = s.z.slice(); zp[j] += h; zm[j] -= h;
      const a = predict(M, p, { ...s, z: zp }), b = predict(M, p, { ...s, z: zm });
      for (let i = 0; i < 2; i++) J[i][j] = (i === j ? 1 : 0) + (a[i] - b[i]) / (2 * h); }
    const A = J[0][0] ** 2 + J[1][0] ** 2, Bv = J[0][0] * J[0][1] + J[1][0] * J[1][1], C = J[0][1] ** 2 + J[1][1] ** 2;
    return Math.sqrt((A + C) / 2 + Math.sqrt(((A - C) / 2) ** 2 + Bv * Bv)); });
  return { mean: norms.reduce((a, v) => a + v, 0) / norms.length, max: Math.max(...norms), fracAbove1: norms.filter(v => v > 1).length / norms.length };
}
function longRollout(M, p, trajs) { // mean per-step MSE over the whole horizon and at the final step
  let tot = 0, cnt = 0, fin = 0, finite = true;
  for (const tr of trajs) { const e = rollout(M, p, tr, tr.length); for (const v of e) { if (!Number.isFinite(v)) finite = false; tot += v; cnt++; } fin += e[e.length - 1]; }
  return { mean: tot / cnt, final: fin / trajs.length, finite };
}
function withQ0Targets(rows, seed, law) { const r = rng(seed); return rows.map(s => { const d = LAWS[law](s.z, s.x, s.m, 0); return { ...s, q: 0, dz: [d[0] + NOISE * gauss(r), d[1] + NOISE * gauss(r)] }; }); }
function runT31(law, task, models = T31_MODELS, opt = {}) { // opt.probes: T3.2 diagnostics (T3.1 output unchanged when absent)
  const t0 = Date.now();
  let trainRows, ev;
  if (task === 't2') {
    trainRows = t2Data(law, DATA.t2Train, 4000, 'id');
    ev = { id: t2Data(law, DATA.t2Test, 2000, 'id'), oodq: t2Data(law, DATA.t2Test + 1, 2000, 'oodq'), region: t2Data(law, DATA.t2Test + 2, 1000, 'region') };
  } else {
    trainRows = t3Trajs(law, DATA.t3Train, 80, 60, 'setpoint').flat();
    ev = { A: t3Trajs(law, DATA.t3Test, 30, 60, 'setpoint'), B: t3Trajs(law, DATA.t3Test + 1, 30, 60, 'directional'),
      LA: t3Trajs(law, DATA.t3Test + 2, 20, 301, 'setpoint'), LB: t3Trajs(law, DATA.t3Test + 3, 20, 301, 'directional') };
  }
  const probeRows = task === 't2' ? ev.id : ev.A.flat(), base0 = withQ0Targets(trainRows, 1606, law), B = makeModel('base');
  const out = { law, task, trainN: trainRows.length, models: {} };
  for (const kind of models) {
    const M = makeModel(kind), runs = [], stab = [];
    for (const seed of SEEDS) {
      let p, stats, pb = null, frozen = kind.startsWith('frozen');
      if (frozen) { const bt = train(B, base0, seed); pb = bt.p; const p0 = init(M, seed); p0.set(pb); ({ p, stats } = train(M, trainRows, seed, { p0, freeze: B.size })); stats.baseStats = bt.stats; }
      else ({ p, stats } = train(M, trainRows, seed));
      const r = task === 't2'
        ? { idMSE: mse(M, p, ev.id), oodqMSE: mse(M, p, ev.oodq), regionMSE: mse(M, p, ev.region), qInterventionRMSE: qIntervention(M, p, law, ev.id), generationRMSE: generationProbe(M, p, law) }
        : (() => { const rA = rolloutMSE(M, p, ev.A, [10, 50]), rB = rolloutMSE(M, p, ev.B, [10, 50]), lA = longRollout(M, p, ev.LA), lB = longRollout(M, p, ev.LB);
            stats.longFinite = lA.finite && lB.finite;
            return { oneStepA: mse(M, p, ev.A.flat()), oneStepB: mse(M, p, ev.B.flat()), rollA10: rA.h10, rollA50: rA.h50, rollB10: rB.h10, rollB50: rB.h50,
              long300A: lA.mean, long300B: lB.mean, long300Bfinal: lB.final, experienceDiffRMSE: experienceDivergence(M, p, law).diffRMSE }; })();
      r.ablateQ = ablation(M, p, probeRows, 'q'); r.ablateM = ablation(M, p, probeRows, 'm');
      const jac = jacobianStats(M, p, probeRows.slice(0, 300)); r.jacMean = jac.mean; r.jacMax = jac.max; r.jacFracAbove1 = jac.fracAbove1;
      if (NEUTRAL.has(kind)) r.q0Deviation = q0Deviation(M, p, probeRows);
      if (frozen) r.baseDrift = baseDrift(M, p, B, pb, probeRows);
      if (opt.probes) { if (NEUTRAL32.has(kind)) r.q0Deviation = q0Deviation(M, p, probeRows); if (task === 't2') Object.assign(r, combinationProbes(M, p, law, opt.probes)); }
      runs.push(r); stab.push({ seed, ...stats, stress: stress(M, p) });
    }
    out.models[kind] = { params: M.size, trainable: kind.startsWith('frozen') ? M.size - B.size : M.size, metrics: summarize(runs), perSeed: runs, stability: stab };
  }
  out.elapsedSec = (Date.now() - t0) / 1000;
  return out;
}
function t31Checks() {
  const kinds = [...T31_MODELS, 'ctx_fact', 'base'], grad = Object.fromEntries(kinds.map(k => [k, gradcheck(k)]));
  const A = makeModel('icd_context'), Bm = makeModel('ctx_fact'), p = init(A, 3), rows = t2Data('entangled', 777, 200, 'id');
  let d = 0; if (A.size !== Bm.size) d = Infinity; else for (const s of rows) { const a = predict(A, p, s), b = predict(Bm, p, s); d = Math.max(d, Math.abs(a[0] - b[0]), Math.abs(a[1] - b[1])); }
  return { gradcheck: grad, ctxFactMaxDiff: d, params: Object.fromEntries(kinds.map(k => [k, makeModel(k).size])) };
}
function t31Gates(res, checks) {
  const get = (law, task) => res.find(r => r.law === law && r.task === task), m = (law, task, kind, k) => get(law, task).models[kind].metrics[k];
  const le = (law, task, a, b, k, f = 1.5) => m(law, task, a, k).mean <= f * m(law, task, b, k).mean;
  const eff = (law, task, a, b, k) => { const x = m(law, task, a, k), y = m(law, task, b, k), d = x.mean - y.mean; return { diff: d, ratio: x.mean / y.mean, present: Math.abs(d) > x.std + y.std }; };
  const all = (f) => T31_ENVS.every(f), held = ['rotary', 'gated'];
  const stab = res.every(r => Object.values(r.models).every(mm => mm.stability.every(s => s.nonFiniteSteps === 0 && s.paramsFinite && s.stress.finite && s.stress.maxAbsZ < 10 && s.longFinite !== false)));
  const neutral = res.every(r => Object.entries(r.models).every(([k, mm]) => !NEUTRAL.has(k) || mm.perSeed.every(x => x.q0Deviation === 0)) && r.models.frozen_icd.perSeed.every(x => x.baseDrift === 0));
  const R1 = Object.values(checks.gradcheck).every(v => v < 1e-5) && checks.ctxFactMaxDiff === 0;
  const ablations = {};
  for (const law of T31_ENVS) ablations[law] = {
    context_neutral: Object.fromEntries([['t2', 'idMSE'], ['t3', 'oneStepB'], ['t3', 'rollB50']].map(([t, k]) => [k, eff(law, t, 'icd_context', 'zq_neutral', k)])),
    context_free: Object.fromEntries([['t2', 'idMSE'], ['t3', 'oneStepB'], ['t3', 'rollB50']].map(([t, k]) => [k, eff(law, t, 'ctx_free', 'icd', k)])),
    neutrality_ctx: Object.fromEntries([['t2', 'idMSE'], ['t3', 'oneStepB'], ['t3', 'rollB50']].map(([t, k]) => [k, eff(law, t, 'icd_context', 'ctx_free', k)])),
    neutrality_zq: Object.fromEntries([['t2', 'idMSE'], ['t3', 'oneStepB'], ['t3', 'rollB50']].map(([t, k]) => [k, eff(law, t, 'zq_neutral', 'icd', k)])),
    generation: { ratio: m(law, 't2', 'ctx_noH', 'generationRMSE').mean / m(law, 't2', 'icd_context', 'generationRMSE').mean, idRatio: eff(law, 't2', 'ctx_noH', 'icd_context', 'idMSE') },
  };
  const verdict = {};
  for (const c of ['icd_context', 'shared']) {
    const J1 = all(l => le(l, 't2', c, 'concat', 'idMSE') && le(l, 't3', c, 'concat', 'oneStepA'));
    const J2 = held.every(l => le(l, 't2', c, 'concat', 'oodqMSE') && le(l, 't2', c, 'concat', 'regionMSE') && le(l, 't3', c, 'concat', 'rollB50') && le(l, 't3', c, 'concat', 'long300B'));
    const J3 = all(l => le(l, 't2', c, 'concat', 'qInterventionRMSE'));
    const J4 = all(l => ablations[l].generation.ratio > 2);
    const J5 = stab && neutral && R1;
    const J6 = all(l => le(l, 't2', 'frozen_icd', 'frozen_adapter', 'idMSE') && le(l, 't3', 'frozen_icd', 'frozen_adapter', 'oneStepA'));
    const J = { J1, J2, J3, J4, J5, J6 };
    verdict[c] = { ...J, verdict: Object.values(J).every(Boolean) ? 'conditional yes' : (J1 && J2 && J3 && J4 && J5) ? 'conditional no' : 'no' };
  }
  return { R1, R2: stab, R3: neutral, ablations, verdict };
}

// T3.2: passive frozen-base comparison; J2 and J6 unchanged.
// Full budget by default. Optional short diagnostic (800 rows, 45 epochs, 2 seeds).
function runT32(law, short=false) {
  const kinds=['frozen_adapter','frozen_neutral','frozen_neutral_bounded','frozen_icd','frozen_mix'];
  const seeds=short?[1,2]:SEEDS, oldEpochs=BUDGET.epochs;
  if(short)BUDGET.epochs=45;
  try {
    const n=short?800:4000, rows=t2Data(law,DATA.t2Train,n,'id'), base0=withQ0Targets(rows,1606,law);
    const id=t2Data(law,DATA.t2Test,short?400:2000,'id'), ood=t2Data(law,DATA.t2Test+1,short?400:2000,'oodq'), region=t2Data(law,DATA.t2Test+2,short?300:1000,'region');
    const B=makeModel('base'), models={}, gradients=Object.fromEntries(kinds.map(k=>[k,gradcheck(k)]));
    if(Object.values(gradients).some(v=>!(v<1e-5)))throw Error('gradient check');
    const bases=seeds.map(seed=>train(B,base0,seed).p);
    const baseError=seeds.map((seed,i)=>({id:mse(B,bases[i],withQ0Targets(id,1801,law)),region:mse(B,bases[i],withQ0Targets(region,1802,law))}));
    for(const kind of kinds){
      const M=makeModel(kind), runs=[];
      for(let j=0;j<seeds.length;j++){
        const seed=seeds[j], pb=bases[j], p0=init(M,seed);p0.set(pb);
        const {p,stats}=train(M,rows,seed,{p0,freeze:B.size}), st=stress(M,p);
        runs.push({id:mse(M,p,id),ood:mse(M,p,ood),region:mse(M,p,region),intervention:qIntervention(M,p,law,id),generation:generationProbe(M,p,law),drift:baseDrift(M,p,B,pb,id),stress:st.maxAbsZ,finite:st.finite&&stats.paramsFinite&&stats.nonFiniteSteps===0,frozen:pb.every((v,i)=>p[i]===v)});
      }
      models[kind]={trainable:M.size-B.size,metrics:summarize(runs),runs};
    }
    const pass=Object.entries(models).every(([k,m])=>m.runs.every(r=>r.finite&&r.frozen&&r.stress<10&&(k==='frozen_adapter'||r.drift===0)));
    return {law,seeds,epochs:BUDGET.epochs,trainN:n,gradients,baseError:summarize(baseError),models,pass};
  } finally { BUDGET.epochs=oldEpochs; }
}

const only = process.argv[2];
if (only === 't32-checks') { const kinds = [...new Set([...T32A_MODELS, ...T32B_MODELS, 'base'])]; console.log(JSON.stringify({ gradcheck: Object.fromEntries(kinds.map(k => [k, gradcheck(k)])), params: Object.fromEntries(kinds.map(k => [k, makeModel(k).size])) }, null, 1)); }
else if (only === 't32a-run') console.log(JSON.stringify(runT31(process.argv[3], process.argv[4], T32A_MODELS, { probes: probeSets(process.argv[3]) })));
else if (only === 't32b-run') console.log(JSON.stringify(runT31(process.argv[3], process.argv[4], T32B_MODELS, { probes: probeSets(process.argv[3]) })));
else if (only === 't32a-q1') { const { readFileSync } = await import('node:fs'); console.log(JSON.stringify(t32Q1(process.argv.slice(3).map(f => JSON.parse(readFileSync(f, 'utf8'))), T32A_ENVS), null, 1)); }
else if (only === 't32') console.log(JSON.stringify(runT32(process.argv[3],process.argv[4]==='short'),null,2));
else if (only === 't31b-checks') { const kinds = [...T31B_MODELS, 'base']; console.log(JSON.stringify({ gradcheck: Object.fromEntries(kinds.map(k => [k, gradcheck(k)])), params: Object.fromEntries(kinds.map(k => [k, makeModel(k).size])) }, null, 1)); }
else if (only === 't31b-run') console.log(JSON.stringify(runT31(process.argv[3], process.argv[4], T31B_MODELS)));
else if (only === 't31b-gates') { const { readFileSync } = await import('node:fs'); const files = process.argv.slice(3);
  console.log(JSON.stringify(t31bGates(files.slice(1).map(f => JSON.parse(readFileSync(f, 'utf8'))), JSON.parse(readFileSync(files[0], 'utf8'))), null, 1)); }
else if (only === 't31-checks') console.log(JSON.stringify(t31Checks(), null, 1));
else if (only === 't31-run') console.log(JSON.stringify(runT31(process.argv[3], process.argv[4])));
else if (only === 't31-gates') { const { readFileSync } = await import('node:fs'); const files = process.argv.slice(3);
  const checks = JSON.parse(readFileSync(files[0], 'utf8')), res = files.slice(1).map(f => JSON.parse(readFileSync(f, 'utf8')));
  console.log(JSON.stringify(t31Gates(res, checks), null, 1)); }
else if (only === 'context') { console.log(JSON.stringify(runContextScreen(), null, 2)); } else {
const t0 = Date.now();
const result = { seeds: SEEDS, dataSeeds: DATA, budget: BUDGET, noise: NOISE, node: process.version };
result.gradcheck = Object.fromEntries(MODELS.map(k => [k, gradcheck(k)]));
if (!only || only === 't2') result.T2 = { structured: runT2('structured'), entangled: runT2('entangled') };
if (!only || only === 't3') result.T3 = { structured: runT3('structured'), entangled: runT3('entangled') };
result.elapsedSec = (Date.now() - t0) / 1000;
console.log(JSON.stringify(result, null, 1));

}
