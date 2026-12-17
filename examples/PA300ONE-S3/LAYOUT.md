# Layout and assembly review

[PCB](PA300ONE_S3.kicad_pcb) · [Return audit](tools/routing_audit.py) · [Lengths](review/route-nets.csv) · [Gap coordinates](review/exceptions.csv)

![Guard area and full-route gaps measured against actual saved fill](review/returns.svg)

## Reference continuity

Combined uncovered length fell from 49.9432 to 20.4915 mm. The remaining priority intervals are local to through-hole lands and signal vias. These intervals still count. The under-10 mm objective remains open.

| Net | S2 neither, mm | S3 nearest, mm | Farther only, mm | S3 neither, mm | Longest joined gap, mm | Review |
|---|---:|---:|---:|---:|---:|---|
| SOURCE_OK | 26.197 | 96.105 | 0 | 4.605 | 1.658 | J110 and receiver transition at (159, 247). Rear run replaces the long inner crossing. |
| EXT_EN | 14.842 | 307.687 | 2.361 | 8.074 | 1.658 | J4, J108 and transitions at (146, 143) and (156, 246.05). J108 now branches from the front run. |
| PERMIT | 8.905 | 123.558 | 1.300 | 7.813 | 1.478 | Four existing transitions remain. Added fill under the bridge. |
| P_DIFF | 0 | 190.976 | 2.593 | 0 | 0 | Front route around the head isolation boundary. P_REQ adds 6.438 mm adjacent. |
| FIRE_LINE | 0 | 59.509 | 0 | 0 | 0 | FIRE_CMD adds 2.950 mm, also all adjacent. |
| SHOT_REQ | 83.172 | 91.063 | 0.300 | 2.149 | 0.600 | DGND follows the inner trunk with a notch for VLOGIC. |
| H_SENSE | 13.320 | 68.363 | 0 | 6.241 | 1.389 | H_RET extends to the cable end and beneath the isolated monitor. |

[Full coverage](review/coverage.csv) includes digital, isolated secondary, head and auxiliary returns. USB_DM, USB_DP, QSPI_SCLK, LO_A and LO_B have full nearest fill. ADC_I and ADC_V retain about 2 mm each without inner DGND. GL_A and GL_B each have 3.88 mm without either fill at the source area. Other review points include the J122 contact lands, a P_12V crossing beneath MON_OK near (168, 220), 0.5 mm at each divider plane edge and the formed transistor leads of all three flybacks. Inspect common-source coupling around those shunts. Zero unmatched priority spans does not resolve every other net.

The [transition ledger](review/transitions.csv) locates same-domain return vias 1.35 to 2.28 mm from the priority signal transitions. The [floating gates](review/floating.csv) use U1.11 to Q1.3 on SW_A and U2.11 to Q3.3 on SW_B. Neither belongs in a PRI_GND coverage claim. DC connectivity cannot prove a Kelvin connection or low inductance.

Midpoint samples are spaced ≤0.1 mm. Code 0 means nearest inner fill, 1 farther only and 2 neither. An inner trace can only use the opposite inner plane in this screen. Connected missing spans are joined per layer with a conservative sum at branches. Candidate aperture classification requires both endpoints within the same pad or via radius plus 0.65 mm. The [area proxy](review/area-proxy.csv) integrates covered length times copper-center separation, 0.31 mm for adjacent outer routing, 1.31 mm for inner to inner and 1.62 mm to the farther plane. P_DIFF changes from 113.97 to 63.40 mm². Missing spans, vias, field spreading and parallel returns are omitted. Closed-loop area, EMI and impedance remain unmeasured.

## Fit and fabrication

| Option | Area | Assuming 5 mm rails all around | Bare PCB each at five |
|---|---:|---:|---:|
| S2 | 198,440 mm² | 494 × 420 mm | $171.29 |
| S3 | 136,500 mm² | 400 × 360 mm | $128.82 |
| Fallback, dimensions only | 148,000 mm² | 410 × 380 mm | $136.50 |

The fallback buys 11,500 mm² for another $7.68 per card. The selected outline fits all board footprints. Dimensions use the Edge.Cuts centerline, excluding the 0.10 mm pen. J3 projects about 0.53 mm left of the edge, so allow at least 390.53 mm for the unmated card before tolerances. Reserve space for cable bends, top-entry wiring, supports, underside cores, isolated heatsinks and airflow. The models are preliminary envelopes. Mated clearance, enclosure height, mass, retention, interference and warpage remain unverified.

The four-layer 2.0 mm board retains 70 µm copper, black mask, white legend and ENIG. [Sidewall spans](edge-map.csv) use the lower-left datum and User.1 markers. Only the three marked portions on each long edge are proposed. Keep the two case rails separate. The six internal openings, chamfers and short edges remain unplated. Review tab gaps, extension and artwork with the supplier. [Fence coordinates](fences.csv) use the same origin.

**U4 still needs a process decision.** Sixty perimeter lands are 0.20 mm wide at 0.40 mm pitch. Widening to 0.25 mm would leave 0.15 mm between lands, below the 0.16 mm minimum. Retain the original geometry pending written DFM disposition or a qualified package replacement. [Nine holes](review/U4-selective-fill.csv) need a local fill, cap and stencil decision. The global via setting does not specify a selective process.

The [Standard single-board envelope](https://jlcpcb.com/capabilities/pcb-assembly-capabilities) accommodates these dimensions on paper. Review [fabrication](https://jlcpcb.com/capabilities/Capabilities), [sidewalls](https://jlcpcb.com/help/article/pcb-design-instructions-for-edge-plating) and [return paths](https://www.ti.com/lit/an/slla414a/slla414a.pdf). No supplier approval exists. Formed leads, windings, selective soldering, DNP handling, polarity, fixture access, insulation, pollution, altitude and repetitive impulse withstand remain unresolved.
