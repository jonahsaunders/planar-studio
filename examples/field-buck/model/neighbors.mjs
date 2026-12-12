// Estimate coupling among the four closed guards on the shared PCB.
// Inactive primaries and split guards are treated as open circuits.
import fs from 'node:fs';
import { mutualOf, toFilaments } from '../../../web/js/engine/coil.js';

const { core, obs, cases } = JSON.parse(fs.readFileSync('study.json', 'utf8'));
const z = core.A[0][2];
const step = 0.24;
const mutual = (a, b) => mutualOf(a, b, 0);
const rowY = i => 27.5 + 40.5 * i;
const strips = [];
const points = obs.slice(0, 27);

// The passive column has the same geometry rotated 180 degrees in plane.
// Keep the separate loop coordinates and all seven sub-strips in each guard.
for (const sign of [1, -1]) {
  for (const row of [1, 2]) {
    const g = cases[row === 1 ? 0 : 13];
    const rx = (g.left + g.right) / 2;
    const x0 = (sign === 1 ? 35 : 109) + sign * (g.right - g.left) / 2;
    for (let j = 0; j < g.N; ++j) {
      const offset = ((j + 0.5) / g.N - 0.5) * g.width;
      const poly = g.ring.map((_, index) => {
        const t = 2 * Math.PI * index / (g.ring.length - 1);
        return [x0 + sign * (rx + offset) * Math.cos(t),
                rowY(row) + sign * (g.b + offset) * Math.sin(t), -z];
      });
      strips.push({ fil: toFilaments([poly], step, 8000),
                    L: g.L[j][j], R: g.strip[j].R });
    }
  }
}
const L = strips.map((s, i) => strips.map((t, j) =>
  i === j ? s.L : mutual(s.fil, t.fil)));
const sources = [0, 1, 2, 3].map(row => {
  const path = [...core.A, ...core.B].map(([x, y, zz]) => [35+x, rowY(row)+y, zz]);
  const primary = toFilaments([path], 0.25, 8000);
  const probes = points.map(({x, y, h}) => {
    const poly = Array.from({length: 65}, (_, i) => {
      const t = i * Math.PI / 32;
      return [35+x+2*Math.cos(t), rowY(row)+y+2*Math.sin(t), z+h];
    });
    return toFilaments([poly], 0.22, 8000);
  });
  return {
    direct: probes.map(p => mutual(primary, p)),
    M: strips.map(s => mutual(primary, s.fil)),
    V: strips.map(s => probes.map(p => mutual(s.fil, p))),
  };
});
fs.writeFileSync('neighbors.json', JSON.stringify({L, R: strips.map(s => s.R), sources}));
