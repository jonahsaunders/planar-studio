/* Static capacitance of any number of parallel strips on a grounded substrate.
 *
 * The closed-form pair in microstrip.js drifts high once the gap passes about
 * one substrate height: by 15 % at 1.35 h and 30 % at 2.5 h. It also covers
 * two strips only. Coupled-resonator filters live at exactly those gaps, and a
 * hairpin's arms carry opposite voltages, so all four arms of a pair matter.
 *
 * This solves the charge integral equation instead. The kernel is the exact
 * image series for a line charge on the substrate surface. Each strip's charge
 * is a polynomial over the 1/sqrt(1 - x²) edge singularity, sampled at Gauss-
 * Chebyshev nodes, so eight nodes per strip are enough. Strips have no
 * thickness. Dimensions are in mm, results in F/m.
 */
import { microstrip, microstripWidth, CONSTANTS } from './microstrip.js';

const { C0, EPS0 } = CONSTANTS;

/* Solve A X = B in place for several right-hand sides, with partial pivoting. */
function solveMatrix(A, B) {
  const n = A.length, m = B[0].length;
  for (let k = 0; k < n; k++) {
    let p = k;
    for (let i = k + 1; i < n; i++) if (Math.abs(A[i][k]) > Math.abs(A[p][k])) p = i;
    [A[k], A[p]] = [A[p], A[k]]; [B[k], B[p]] = [B[p], B[k]];
    for (let i = k + 1; i < n; i++) {
      const f = A[i][k] / A[k][k];
      if (!f) continue;
      for (let j = k; j < n; j++) A[i][j] -= f * A[k][j];
      for (let j = 0; j < m; j++) B[i][j] -= f * B[k][j];
    }
  }
  for (let k = n - 1; k >= 0; k--) for (let j = 0; j < m; j++) {
    let v = B[k][j];
    for (let i = k + 1; i < n; i++) v -= A[k][i] * B[i][j];
    B[k][j] = v / A[k][k];
  }
  return B;
}

/**
 * Maxwell capacitance matrix. Mutual terms are negative.
 * @param {number[]} centres strip centers across the line, mm
 * @param {number[]} widths  strip widths, mm
 */
export function stripCapacitance(centres, widths, h, er) {
  let nearest = Infinity;
  for (let i = 1; i < centres.length; i++) {
    nearest = Math.min(nearest, (centres[i] - centres[i - 1] - (widths[i] + widths[i - 1]) / 2) / Math.max(widths[i], widths[i - 1]));
  }
  if (!(nearest > 0) || !(h > 0) || !(er >= 1) || widths.some((w) => !(w > 0))) {
    throw new Error('Coupled strips need positive widths, gaps and substrate height.');
  }
  const n = nearest < 0.1 ? 16 : nearest < 0.3 ? 11 : 8;
  const K = (er - 1) / (er + 1), N = centres.length, size = N * n;
  const nodes = Array.from({ length: n }, (_, i) => Math.cos((2 * i + 1) * Math.PI / (2 * n)));
  const x = [];
  for (let i = 0; i < N; i++) for (const t of nodes) x.push((centres[i] + t * widths[i] / 2) / h);

  // Images below the ground plane alternate in sign and shrink by K.
  const images = (d2) => {
    let sum = 0, a = 1 + K;
    for (let m = 1; Math.abs(a) > 1e-7; m++, a *= -K) sum += a * Math.log(d2 + 4 * m * m);
    return sum;
  };
  // -ln|t - t'| over one strip, expanded in Chebyshev polynomials.
  const self = nodes.map((_, j) => nodes.map((__, k) => {
    let sum = Math.LN2;
    for (let m = 1; m < n; m++) {
      sum += (2 / m) * Math.cos(m * (2 * j + 1) * Math.PI / (2 * n)) * Math.cos(m * (2 * k + 1) * Math.PI / (2 * n));
    }
    return sum;
  }));
  const A = Array.from({ length: size }, () => new Float64Array(size));
  for (let p = 0; p < size; p++) for (let q = 0; q <= p; q++) {
    const i = Math.floor(p / n), same = i === Math.floor(q / n), d2 = (x[p] - x[q]) ** 2;
    const near = same ? 2 * (self[p % n][q % n] - Math.log(widths[i] / (2 * h))) : -Math.log(d2);
    A[p][q] = A[q][p] = (near + images(d2)) / n;
  }
  const B = Array.from({ length: size }, (_, p) => Array.from({ length: N }, (__, j) => (Math.floor(p / n) === j ? 1 : 0)));
  const rho = solveMatrix(A, B), scale = 2 * Math.PI * EPS0 * (1 + er) / n;
  const C = Array.from({ length: N }, () => new Array(N).fill(0));
  for (let p = 0; p < size; p++) for (let j = 0; j < N; j++) C[Math.floor(p / n)][j] += scale * rho[p][j];
  return C;
}

export function invert(M) {
  return solveMatrix(M.map((row) => [...row]), M.map((_, i) => M.map((__, j) => (i === j ? 1 : 0))));
}

/**
 * Capacitance and inductance matrices of parallel strips, tied to the
 * single-line model: an isolated strip has exactly the impedance and
 * permittivity microstrip() reports, including thickness and dispersion.
 */
export function stripLines(centres, widths, sub, f) {
  const C = stripCapacitance(centres, widths, sub.h, sub.er);
  const air = sub.er === 1 ? C : stripCapacitance(centres, widths, sub.h, 1);
  const fix = widths.map((w) => {
    const real = microstrip(w, sub.h, sub.er, { t: sub.t, f }), thin = microstrip(w, sub.h, sub.er, {});
    const root = Math.sqrt(real.epsEff), rootThin = Math.sqrt(thin.epsEffStatic);
    return { c: Math.sqrt(root / real.Z0 * thin.Z0static / rootThin),
      a: Math.sqrt(rootThin * thin.Z0static / (root * real.Z0)) };
  });
  const scaled = (M, key) => M.map((row, i) => row.map((v, j) => v * fix[i][key] * fix[j][key]));
  const L = invert(scaled(air, 'a')).map((row) => row.map((v) => v / (C0 * C0)));
  return { C: scaled(C, 'c'), L };
}

/** Even/odd modes of an equal pair, in the shape coupledMicrostrip() returns. */
export function coupledPair(w, s, sub, f) {
  const { C, L } = stripLines([0, w + s], [w, w], sub, f);
  const mode = (sign) => {
    const c = C[0][0] + sign * C[0][1], l = L[0][0] + sign * L[0][1];
    return { Z: Math.sqrt(l / c), eps: l * c * C0 * C0 };
  };
  const even = mode(1), odd = mode(-1);
  const lambda = (eps) => (f > 0 ? C0 / (f * Math.sqrt(eps)) * 1e3 : Infinity);
  const lambdaEven = lambda(even.eps), lambdaOdd = lambda(odd.eps), mean = (lambdaEven + lambdaOdd) / 2;
  return {
    w, s, Z0e: even.Z, Z0o: odd.Z, epsEffEven: even.eps, epsEffOdd: odd.eps,
    Z0: Math.sqrt(even.Z * odd.Z), coupling: (even.Z - odd.Z) / (even.Z + odd.Z),
    kc: -C[0][1] / C[0][0], kl: L[0][1] / L[0][0],
    lambdaEven, lambdaOdd, lambda: mean, quarterWave: f > 0 ? mean / 4 : NaN,
  };
}

/** Width and gap that realise a target Z0e / Z0o pair. */
export function synthPair(Z0eTarget, Z0oTarget, sub, f) {
  const mean = Math.sqrt(Z0eTarget * Z0oTarget), k = (Z0eTarget - Z0oTarget) / (Z0eTarget + Z0oTarget);
  const lo = [sub.h * 0.02, sub.h * 0.01], hi = [sub.h * 20, sub.h * 12];
  const at = (u) => {
    const pair = coupledPair(Math.exp(u[0]), Math.exp(u[1]), sub, f);
    return { pair, r: [Math.log(pair.Z0 / mean), Math.log(pair.coupling / k)] };
  };
  const inside = (u) => u.map((v, i) => Math.max(Math.log(lo[i]), Math.min(Math.log(hi[i]), v)));
  let u = inside([Math.log(microstripWidth(mean, sub.h, sub.er, { t: sub.t, f })), Math.log(sub.h * Math.max(0.05, -0.75 * Math.log(2.2 * k)))]);
  let now = at(u);
  // Newton on ln(w), ln(s). Both residuals are close to linear in those.
  for (let i = 0; i < 25 && Math.hypot(...now.r) > 1e-7; i++) {
    const d = 1e-3, a = at([u[0] + d, u[1]]).r, b = at([u[0], u[1] + d]).r;
    const J = [[(a[0] - now.r[0]) / d, (b[0] - now.r[0]) / d], [(a[1] - now.r[1]) / d, (b[1] - now.r[1]) / d]];
    const det = J[0][0] * J[1][1] - J[0][1] * J[1][0];
    const step = [(J[1][1] * now.r[0] - J[0][1] * now.r[1]) / det, (J[0][0] * now.r[1] - J[1][0] * now.r[0]) / det];
    const next = inside(u.map((v, j) => v - Math.max(-0.7, Math.min(0.7, step[j]))));
    if (!next.every(Number.isFinite) || Math.hypot(next[0] - u[0], next[1] - u[1]) < 1e-9) break;
    u = next; now = at(u);
  }
  const spread = Z0eTarget - Z0oTarget;
  const error = Math.abs(now.pair.Z0e - now.pair.Z0o - spread) / spread;
  return { ...now.pair, error, converged: error < 0.05, Z0eTarget, Z0oTarget };
}

/**
 * Extra electrical length at an open strip end, mm, measured from the end of
 * the track's centerline: the copper in the round track end plus the fringing
 * field beyond it (Hammerstad).
 */
export function openEnd(w, sub, epsEff) {
  const u = w / sub.h;
  const fringe = 0.412 * sub.h * ((epsEff + 0.3) * (u + 0.264)) / ((epsEff - 0.258) * (u + 0.8));
  return Math.PI * w / 8 + fringe;
}
