/* Geometry-based, narrowband hairpin equivalent. Dimensions are in mm.
 *
 * A resonator is a U: two arms at opposite voltage, joined by a bend. The arms
 * are an odd-mode coupled pair. Each open end carries extra length from the
 * round track end and its fringing field. Current cuts the inside of the bend,
 * so the bend acts much shorter than its centerline.
 *
 * Coupling is the modal energy shared between two resonators. It uses the full
 * capacitance and inductance matrices of all four arms. The far arm of each U
 * carries the opposite voltage and cancels much of what the facing arms couple,
 * most of all when the slot inside the U is narrow.
 *
 * Tap distance is measured ALONG the centerline from its midpoint, not from an
 * open end. Layout and simulation must use the same clamped tap coordinates.
 *
 * Not modeled: the feed junction, radiation and coupling between resonators
 * that are not neighbors. See
 * docs/engineering-models.md for the model, its checks and its limits.
 */
import { stripLines, openEnd } from './coupled-strips.js';
import { microstrip } from './microstrip.js';

const TAU = 2 * Math.PI, C0 = 299792458;
const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));
export const hairpinBendLength = (r) => Math.PI * (r.armGap + r.w) / 2;
export const hairpinLength = (r) => 2 * r.armLen + hairpinBendLength(r);

/* Odd-mode arm length that has half the inductance of the bend. Fitted to a
 * magnetostatic solution of a U over ground for w/h from 0.25 to 4 and slot/h
 * from 0.1 to 4, where it holds to 7 %. */
export const hairpinBendExtension = (r, h) => 0.75 * r.armGap + r.w * (0.2 + 0.2 * Math.sqrt(r.armGap / h));

/* Odd-mode line of one U, with the lengths added at each end of an arm. */
function hairpinLines(r, sub, f) {
  const { C, L } = stripLines([0, r.w + r.armGap], [r.w, r.w], sub, f);
  const c = C[0][0] - C[0][1], l = L[0][0] - L[0][1];
  const { epsEff } = microstrip(r.w, sub.h, sub.er, { t: sub.t, f });
  return { C, L, c, y: Math.sqrt(c / l), slow: Math.sqrt(l * c),
    end: openEnd(r.w, sub, epsEff), bend: hairpinBendExtension(r, sub.h) };
}

/* Fundamental mode of one U. The bend's midpoint is at zero volts, so each arm
 * is a quarter wave from there to its open end. Voltages are relative to the
 * open end. */
function modeOf(r, lines) {
  const length = r.armLen + lines.end + lines.bend, beta = Math.PI / (2 * length);
  const w = beta * 1e3 / lines.slow;
  // Total electric energy form, integral of V' C V along the whole resonator.
  return { w, frequency: w / TAU, beta, end: lines.end, y: lines.y, cap: lines.c * length * 1e-3,
    joint: Math.sin(beta * lines.bend) };
}

/** Fundamental resonance of one isolated U and its field profile. */
export const hairpinMode = (r, sub, f) => modeOf(r, hairpinLines(r, sub, f));

/* Feed position on the straight arm. The feed's side may run into the bend,
 * but its center stays on the arm and its copper stays short of the open end. */
export function hairpinTap(r, tap, feedWidth) {
  const halfLength = hairpinLength(r) / 2;
  const requested = tap.length;
  if (!(requested >= 0) || !Number.isFinite(requested)) throw new Error('Hairpin tap distance must be finite and nonnegative.');
  const margin = feedWidth / 2;
  if (!(r.armLen > 2 * margin)) throw new Error('Hairpin arm is too short for the feed width.');
  // First find the distance from the open end, then reflect flipped U's.
  const fromOpen = clamp(halfLength - requested, margin, r.armLen);
  const distance = halfLength - fromOpen;
  return { y: r.flipped ? r.armLen - fromOpen : fromOpen, fromOpen, distance,
    clamped: Math.abs(distance - requested) > 1e-9 };
}

const tapVoltage = (mode, fromOpen) => Math.cos(mode.beta * (fromOpen + mode.end));

/** External Q of a feed at a distance from the open end. */
export const hairpinTapQ = (mode, fromOpen, z0) => mode.w * mode.cap * z0 / tapVoltage(mode, fromOpen) ** 2;

/** Tap that gives an external Q, before the straight-arm limit is applied. */
export function hairpinTapFor(q, r, mode, z0) {
  const voltage = Math.sqrt(mode.w * mode.cap * z0 / q);
  const fromOpen = Math.acos(Math.min(1, voltage)) / mode.beta - mode.end;
  return { length: Math.max(0, hairpinLength(r) / 2 - fromOpen), reachable: voltage < 1 && voltage >= mode.joint };
}

/* Coupling of two neighbors, and how far each detunes the other. Both follow
 * from the change in stored energy when the second U is brought up. */
function coupleModes(a, b, gap, sub, f, la, lb, ma, mb) {
  if (!(gap > 0) || !Number.isFinite(gap)) throw new Error('Hairpin coupling gap must be positive.');
  const pitchA = a.w + a.armGap, first = pitchA + (a.w + b.w) / 2 + gap;
  const { C, L } = stripLines([0, pitchA, first, first + b.w + b.armGap], [a.w, a.w, b.w, b.w], sub, f);
  // Sum of sign_p sign_q M_pq over one block of arms.
  const block = (M, i, j) => M[i][j] - M[i][j + 1] - M[i + 1][j] + M[i + 1][j + 1];
  const alone = (lines, key) => 2 * (lines[key][0][0] - lines[key][0][1]);
  const cm = block(C, 0, 2), lm = block(L, 0, 2) * (!!a.flipped === !!b.flipped ? 1 : -1);
  const overlap = Math.min(a.armLen, b.armLen), steps = 32, dy = overlap / steps;
  const phase = (r, m, y) => m.beta * ((r.flipped ? r.armLen - y : y) + m.end);
  const sum = { cm: 0, lm: 0, ca: 0, sa: 0, cb: 0, sb: 0 };
  for (let j = 0; j <= steps; j++) {
    const weight = (j === 0 || j === steps ? 1 : j % 2 ? 4 : 2) * dy * 1e-3 / 3;
    const pa = phase(a, ma, j * dy), pb = phase(b, mb, j * dy);
    sum.cm += weight * Math.cos(pa) * Math.cos(pb);
    sum.lm += weight * Math.sin(pa) * Math.sin(pb) * ma.y * mb.y;
    sum.ca += weight * Math.cos(pa) ** 2; sum.sa += weight * (ma.y * Math.sin(pa)) ** 2;
    sum.cb += weight * Math.cos(pb) ** 2; sum.sb += weight * (mb.y * Math.sin(pb)) ** 2;
  }
  // Change in each resonator's own electric and magnetic energy.
  const da = { c: (block(C, 0, 0) - alone(la, 'C')) * sum.ca, l: (block(L, 0, 0) - alone(la, 'L')) * sum.sa };
  const db = { c: (block(C, 2, 2) - alone(lb, 'C')) * sum.cb, l: (block(L, 2, 2) - alone(lb, 'L')) * sum.sb };
  return {
    k: cm * sum.cm / Math.sqrt((ma.cap + da.c) * (mb.cap + db.c)) + lm * sum.lm / Math.sqrt((ma.cap + da.l) * (mb.cap + db.l)),
    shiftA: -(da.c + da.l) / (2 * ma.cap), shiftB: -(db.c + db.l) / (2 * mb.cap),
  };
}

export function hairpinCoupling(a, b, gap, sub, f) {
  const la = hairpinLines(a, sub, f), lb = hairpinLines(b, sub, f);
  return coupleModes(a, b, gap, sub, f, la, lb, modeOf(a, la), modeOf(b, lb));
}

export function hairpinGapFor(target, a, b, sub, f) {
  const la = hairpinLines(a, sub, f), lb = hairpinLines(b, sub, f), ma = modeOf(a, la), mb = modeOf(b, lb);
  const at = (s) => Math.abs(coupleModes(a, b, s, sub, f, la, lb, ma, mb).k);
  let lo = sub.minGap || 0.15, hi = Math.max(lo * 2, sub.h * 12);
  let klo = at(lo), khi = at(hi);
  if (klo < target) return { s: lo, achievable: false };
  if (khi > target) return { s: hi, achievable: false };
  // ln(k) is close to linear in the gap. Interpolate, keeping the bracket.
  let s = lo, k = klo;
  for (let i = 0; i < 40 && Math.abs(k / target - 1) > 1e-6 && hi - lo > 1e-9; i++) {
    const t = Math.log(klo / target) / Math.log(klo / khi);
    s = lo + (hi - lo) * (i % 3 === 2 ? 0.5 : clamp(t, 0.02, 0.98));
    k = at(s);
    if (k > target) { lo = s; klo = k; } else { hi = s; khi = k; }
  }
  return { s, achievable: true };
}

/** Arm length that puts an isolated U on a frequency. */
export function hairpinArmFor(frequency, r, sub, f) {
  const lines = hairpinLines(r, sub, f);
  return 1e3 / (4 * frequency * lines.slow) - lines.end - lines.bend;
}

/** Rebuild exclusively from current copper, without nominal-gap normalization. */
export function evaluateHairpin(d, sub) {
  const R = d.resonators, lines = R.map((r) => hairpinLines(r, sub, d.f0)), modes = R.map((r, i) => modeOf(r, lines[i]));
  d.modelWarnings = [];
  const shift = R.map(() => 0);
  d.kCouple = R.slice(1).map((r, i) => {
    const c = coupleModes(R[i], r, r.gapLeft, sub, d.f0, lines[i], lines[i + 1], modes[i], modes[i + 1]);
    shift[i] += c.shiftA; shift[i + 1] += c.shiftB;
    return c.k;
  });
  // `loading` is the detuning by the neighbors. An isolated resonator, as in
  // an exported EM fixture, does not include it.
  const tanks = R.map((r, i) => {
    const w0 = modes[i].w * (1 + shift[i]), b = modes[i].w * modes[i].cap;
    const qu = r.model.alpha > 0 ? Math.PI / (r.model.lambda * 1e-3 * r.model.alpha) : 0;
    return { kind: 'shunt', type: 'LC-parallel', L: 1 / (w0 * b), C: b / w0, qu, b, loading: shift[i], resonator: i };
  });
  d.tapPositions = [[R[0], d.tap, modes[0]], [R.at(-1), d.tapOut || d.tap, modes.at(-1)]].map(([r, tap, mode], i) => {
    const p = hairpinTap(r, tap, d.feed.w), Qe = hairpinTapQ(mode, p.fromOpen, d.Z0);
    if (p.clamped) d.modelWarnings.push(`${i ? 'Output' : 'Input'} tap was limited to the straight arm; estimated external Q is ${Qe.toFixed(2)}.`);
    return { ...p, Qe };
  });
  [d.Qe1, d.Qen] = d.tapPositions.map((p) => p.Qe);
  const G = 1 / d.Z0;
  d.elements = [{ kind: 'inverter', J: Math.sqrt(G * tanks[0].b / d.Qe1) }];
  tanks.forEach((tank, i) => {
    d.elements.push(tank);
    // Avoid the numerical singularity of an exactly disconnected ABCD
    // inverter. 1e-12 S places transmission far below the plot's floor.
    if (i < d.kCouple.length) d.elements.push({ kind: 'inverter', J: Math.max(1e-12, Math.abs(d.kCouple[i]) * Math.sqrt(tank.b * tanks[i + 1].b)) });
  });
  d.elements.push({ kind: 'inverter', J: Math.sqrt(G * tanks.at(-1).b / d.Qen) });
  d.totalLength = R.reduce((sum, x) => sum + hairpinLength(x), 0);
  d.tuningModel = 'Narrowband hairpin estimate from the placed lengths, open ends, bends, taps and the coupling of all four arms of each neighboring pair. The feed junction and harmonics are not modeled. Check a final design with EM.';
  return d;
}
