# PA300ONE S2 routing review

[Prior design](../PA300ONE-S1/) · [Editable PCB](PA300ONE_S2.kicad_pcb) · [Timing study](TESTS.md) · [Manufacturing review](REVIEW.md)

![S1 and S2 selected nets in matched windows](review/routing.png)

## What the tracks show

[KiCad measurements](review/routes.csv) sum stored centerlines in each group. They include branch tracks, exclude vias, pad lengths, copper pours and footprint graphics, and describe neither loop area nor propagation delay. S1 totals include any duplicate segments present in its database. The [per-net file](review/route-nets.csv) includes paths that grew, including the small ADC_I adjustment.

| Group | S1 mm | S2 mm | Change |
| --- | ---: | ---: | ---: |
| Request from U201 through R206 to C204 | 365.01 | 307.03 | −15.9%, four signal vias removed |
| FIRE_CMD and FIRE_LINE | 102.86 | 73.73 | −28.3% |
| EDGE_OK and HW_OK | 44.85 | 29.14 | −35.0% |
| EXT_EN and SOURCE_OK | 921.44 | 780.13 | −15.3% |
| Gate drive and pull-down at Q201 | 17.03 | 11.83 | −30.5% |
| Both bridge legs, high and low gate nets | 116.89 | 105.19 | −10.0% |
| LINK_P | 140.20 | 132.85 | −5.2% |
| KICK | 44.21 | 28.75 | −35.0% |

Moving R206 near U201 puts most of the request line capacitance on the far side of the resistor. P_REQ shrank to 6.44 mm while P_DIFF grew to 300.59 mm. Comparing the two nets together avoids overstating the reduction. The RP2350-to-isolator SHOT_REQ section remains about 93.51 mm. There are still two vias on that separate logic-domain route.

The [ngspice comparison](simulation/request.json) predicts a smaller worst unclamped source peak and a later receiver crossing. Keep the delay and input slew in the timing budget. Lower EMI, ringing, switch dissipation and overshoot remain hypotheses. The existing pulse and transfer simulations use separate circuit models. They do not validate this copper geometry.

## Return paths and tradeoffs

* R1, R2, R5 and R6 moved toward their switches. C2 and C6 gained a nearby ground via each. U202 through U205 and their bypass parts moved closer to the stage they control. C201 and D201 now line up with the feed. The wide return runs on the back. The printed windings and their openings are unchanged.
* The request travels on F.Cu with primary reference copper below. The supply crossing uses a short rear-layer section and two VHOT vias. Seven additional primary stitches connect the return corridor by the guard circuitry. The existing 182 designated fence vias are reported separately. No fence bridges two isolation domains.
* The [return screen](review/return-samples.csv) samples track centerlines at intervals up to 0.1 mm against saved PRI_GND fill polygons. For inner traces it checks only the other inner layer. Request length with neither inner ground fill below it fell from 44.12 mm to zero. About 16.27 mm of the new request still relies on the farther plane. FIRE_CMD and FIRE_LINE have adjacent fill at all samples.
* Uncovered samples on EXT_EN and SOURCE_OK total 41.04 mm, down from 373.75 mm. Local pad and via clearances contribute. GL_A and GL_B still have about 4.18 mm each with no inner ground fill. A point above a polygon does not prove an uninterrupted return or a low-inductance path. High-side gate return uses the switching node and is excluded from this ground comparison.
* The [audit](review/routing.json) reports zero duplicate straight segments and zero non-45° or non-orthogonal segments at 2 nm tolerance, down from 3 and 53 respectively. The via count rose from 634 to 639. Four request and two redundant buffer vias were removed. Nine primary ground and two rail vias were added.

## Cross-checks

The [comparison script](tools/routing_audit.py) checks the outline and slots, pin ledger, population, fixed references, custom design rules, angle cleanup, via changes and selected return coverage. It records both PCB hashes. The [test record](TESTS.md) gives reproduction commands. [KiStack](https://github.com/BackplaneWorks/kistack/tree/91834a1b11c71c28939be9d23f670f174557a523) informed placement, bypass routing, copper inspection and export. KiCad 10 generated the files. The export pipeline ran the KiStack position converter. Backplane desktop was unavailable.

The [schematic](review/schematic.pdf) retains all intentional inhibits. Do not power or order this revision. The full [review](REVIEW.md) covers manufacturing and equipment limits.
