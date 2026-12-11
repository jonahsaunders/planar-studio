// Independent four-layer sensor. Sensors 22(10), 3815, Tables 1–3.
// https://doi.org/10.3390/s22103815 — 15 coils, 20 repeated readings per coil.
// The design width and gap come from Table 1. Treat the section distances as
// center spacing. Assume 35 µm foils, ideal registration and series routing.
// No exact artwork, calibration fixture or parasitic capacitor is available.
import {defaults,compute} from '../../web/js/ws/inductor.js';
const names=['F.Cu','In1.Cu','In2.Cu','B.Cu'];
const physicalStack=[0,.139,1.105,1.242].map((z,i)=>({
  name:names[i],thicknessMm:.035,centerHeightMm:z+.0175
}));
export function holdout() {
  const config={...defaults(),shape:'circle',layers:4,connection:'series',turns:26,
    traceW:.102,traceS:.102,dOuter:12.7-.102,boardT:1.277,physicalStack,
    viaDrill:.1,viaPad:.23,padDrill:.1,padSize:.3,freq:1e5};
  const r=compute(config,{});
  const uH=r.analysis.L*1e6, measured=54.2;
  return {source:'https://doi.org/10.3390/s22103815',config,measured,sd:.142,devices:15,
    uH,delta:100*(uH/measured-1),turns:r.analysis.turns,routing:r.art.meta.routingError||null,
    note:'Reconstruction of average inductance inferred from resonance. Excluded from fits and oval statistics.'};
}
