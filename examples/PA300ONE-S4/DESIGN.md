# Design and test record

**S4 is an unpowered review design.** The source handoff for these comparisons is the owner's 16 December 2026 engineering package. The [requirements matrix and NASA references](../PA300ONE-S3/REQUIREMENTS.md) establish the comparison basis and test methods. The FY25 report was not independently verified here. All hardware measurements remain open.

## Planar construction

The three transformers use the board as their common winding substrate, with a separate core set at each site. [TDK ELP 43/10/28 with I 43/4/28](https://www.tdk-electronics.tdk.com/inf/80/db/fer/elp_43_10_28.pdf) provides the candidate mechanical envelope and the 225 mm² effective and 217 mm² minimum areas. The VRML parts illustrate nominal fit. No stock core pair is assumed to deliver the required inductance.

| Reference | Centre from upper left, mm | Rotation | Target effective AL | Primary estimate at 20 °C | Secondary estimate at 20 °C |
|---|---|---:|---:|---:|---:|
| T321 | 254, 280 | 0° | 1,171.88 nH/turn² | 1.574 Ω | 7.49 mΩ |
| T341 | 46, 168 | 180° | 1,171.88 nH/turn² | 1.574 Ω | 53.13 mΩ |
| T361 | 344, 280 | 180° | 925.93 nH/turn² | 1.799 Ω | 53.13 mΩ |

The 300 µH nominal target uses AL = Lp / Np². Obtain characterized gapped pairs, then check gap tolerance, temperature, leakage, magnetizing current under bias, saturation, core loss, fringing, retention and the dielectric stack. The common envelope requires two AL specifications. Include gap and clamp tolerances in the fit study. Each set has a 30.8 × 10.4 mm centre cutout and two 30.8 × 6.2 mm outer cutouts offset 19.65 mm. All nine additional openings are unplated.

| Pins | Function | Physical implementation |
|---|---|---|
| 1 → 2 | Dotted primary input to switch drain | 0.34 mm copper on F.Cu and In1.Cu, series through 7 |
| 3 → 4 | Dotted AUX_RET to bias rectifier and VS divider | 0.45 mm copper on F.Cu and In1.Cu, series through 8 |
| 5 → 6 | Dotted PRI_GND to output rectifier | In2.Cu and B.Cu. T321 uses parallel identical paths. T341 and T361 use series paths through 9. |

Pins 7, 8 and 9 are internal plated transitions. They are deliberately marked NC in the schematic and belong to the appropriate copper net-tie groups inside the footprint. They must never be externally routed or automatically tied to a terminal. The end pads are plated winding connections with no component leads. The turn count check walks the saved geometry from each dot, closing the angle integral mathematically between the two terminals. It checks every internal transition and compares the two T321 branches for identical direction, dimensions and endpoints. [Independent CAM check](review/winding-cam.json) verifies the archived copper strokes.

The smallest measured turn spacing is 0.28 mm. The narrowest primary-to-bias spacing is 2.095 mm. The minimum same-layer separation between the two winding domains, including their plated pads, is 8.435 mm. The nearest opposing-domain pour boundary is 8.135 mm at T341. This leaves only 0.135 mm nominal headroom over the internal spacing screen. Conductors overlap across layers by design. These numbers cannot establish creepage around a slot, dielectric withstand, partial discharge performance or reinforced isolation. Check the actual laminate, registration and milling tolerances, core conductivity, insulation and environmental conditions. No credit is taken for solder mask as a safety barrier.

## Auxiliary power

Each input retains independent upstream protection. J9, J10 and J11 supply AUX1, AUX2 and AUX3. J12 is the common input return. The outputs share PRI_GND. DGND, SEC_GND, H_RET and both chassis rails stay distinct. Loss of J12 is a common fault. The [pin ledger](review/pin-change.csv) preserves 829 assignments from S2 and removes all 18 TRACO pins. The nominal study range is 115–125 V DC. The old module range and isolation approvals do not carry over.

The [TI UCC28704](https://www.ti.com/lit/ds/symlink/ucc28704.pdf) cells use 68 kΩ upper feedback resistors, a 0.43 Ω current shunt and four bias turns. The [corner calculation](simulation/planar_screen.py) reads actual winding turns and divider values. It approximates output voltage as VS × (1 + Rupper/Rlower) × Ns/Na − Vf. R327 is 15 kΩ, R347 is 16.5 kΩ and R367 is 21.9 kΩ. The rail estimates below use 4.06 V and 0.5 V for their nominal case.

| Rail | Allocation at 20 W | Nominal estimate | 128-case range | Largest ideal diode pulse | Largest flux swing |
|---|---:|---:|---:|---:|---:|
| VHOT | 3.92 A | 5.116 V | 4.621–5.416 V | 29.47 A | 0.175 T |
| BIAS | 1.33 A | 15.094 V | 14.344–15.654 V | 9.82 A | 0.175 T |
| P_12V | 1.67 A | 12.000 V | 11.341–12.466 V | 11.05 A | 0.156 T |

The [384 cases](simulation/aux-corners.csv) pair 270/330 µH with 115/125 V, CS and VS limits, 78/94 kHz ceilings, 0.35/0.85 V rectifier drops and opposing divider errors of 1%. The shunt follows the upper resistor's error sign. Using a 1 µs allowance after demagnetization and 80% assumed efficiency gives a minimum energy-rate estimate of 23.15 W. This omits regulation dynamics, leakage, discontinuous and constant-current mode constraints, valley selection, startup, short circuit and thermal limits. The 20 W allocations are unproven. Check VHOT at the minimum and maximum logic supply limits and validate the actual bias loads, including external pilot and simultaneous demand.

T321 is the most demanding secondary. Two coincident one-turn paths reduce the ideal DC resistance from 17.13 mΩ in the earlier 2 mm single-path geometry to 7.49 mΩ with parallel 2.3 mm copper. The revised peak proxy is 12.53 A RMS in the combined secondary. The combined primary and secondary DC loss estimate reaches 1.85 W under the stress assumptions. That number assumes equal current sharing at 20 °C and excludes plated barrels, AC resistance, proximity loss, the bias winding and core loss. The 10 A class rectifier needs repetitive pulse, reverse transient and thermal review.

## Copper and return paths

[Planecheck](tools/planecheck.py) measures each straight routed stroke, including round end caps, against the same-layer zone outlines before KiCad clears the copper. It also checks all copper footprint line segments against all zones. Multiple contacts with a zone count once per offending segment in the headline comparison. A separate test checks the local pour clearance. S4 returns zero for both. The extra drawn rectangles and polygons join same-net regions around the circuits. Zone count alone does not measure continuity. [Original intersections](review/plane-intersections.csv) are included for comparison.

The check has different scope from [reference sampling](tools/routing_audit.py). Sampling uses filled polygons every 0.1 mm or less along the trace centreline. Hole clearances still interrupt return copper. The control comparison retains the S3 definitions and includes all those interruptions. All six priority signal vias have a primary ground via within 2.31 mm.

![Return coverage comparison](review/returns.png)

| Signal | S3 with neither reference, mm | S4 with neither reference, mm | Longest S4 join, mm |
|---|---:|---:|---:|
| SOURCE_OK | 4.6049 | 4.3598 | 1.658 |
| EXT_EN | 8.0738 | 6.7732 | 1.658 |
| PERMIT | 7.8128 | 5.4370 | 0.6955 |

The total fell from 49.9433 mm in S2 to 16.5700 mm, a 66.8% reduction. The 80% reduction objective remains open. The [exceptions](review/exceptions.csv) on these nets all correspond to apertures. EXT_EN now has one signal via and 36.13 mm on the farther reference alone. EXT_OK has an additional layer transition and 8.22 mm uncovered. The two SENSE inputs have continuous sampled secondary reference. The five remaining unclassified entries elsewhere coincide with the three diagonal Q321/Q341/Q361 gate landings and the two pin-to-pin links at J122. Treat those as review items. Filled copper is an imperfect predictor of return impedance.

P_REQ and P_DIFF total 202.94 mm without signal vias. The 48 S4 [request fixtures](simulation/request.json) show no misses or recrossings. The slow case is 58.20 ns, with 58.19 ns at finer resolution. FIRE_CMD and FIRE_LINE total 76.46 mm, up 14 mm relative to S3. Both pairs retain full sampled reference. KICK remains 28.75 mm. The larger printed cells increase drain runs from 18.4 mm to 51–59 mm and output AC runs from 10.46 mm to 30–65 mm. These are important switching-loop and EMI penalties. Check current return geometry, leakage spikes, clamp energy and AC loss before any release.

## Cost and fabrication

The 390 × 370 mm board is 5.71% larger than S3 and 27.28% smaller than S2, below the 148,830 mm² cap. The 20 mm south extension clears the auxiliary return corridor below T2 and retains the two separate case rails. Four 70 µm copper layers, a 2.0 mm stack, black mask, white legend and six selective ENIG edge spans remain. Keep slots, chamfers and short edges unplated. [U4 selective fill](review/U4-selective-fill.csv) still requires a process disposition for nine holes. Its 0.20 mm lands on 0.40 mm pitch preclude simple widening to 0.25 mm at a 0.16 mm gap rule.

| Five-card planning model | S2 | S3 | S4 |
|---|---:|---:|---:|
| Bare card each | $171.29 | $128.82 | $134.03 |
| Auxiliary installed | $193.72 | $80.62 | $80.62 |
| Whole card each | $893.27 | $737.69 | $742.90 |

The S4 bare price interpolates by area between the handoff's $644.09 and $682.48 lots of five. Hold $8.50 per core and retention kit, $1.80 per magnetic assembly, 3% allowance, $0.12 per uncatalogued part and $6 total auxiliary test. At $6 per kit, the [sensitivity](review/cost-risk.csv) predicts $72.90 installed and $2.52 saved per card against S3. Just $25 extra per lot erases that saving. Obtain quotes for both AL variants, the nine slots, retention, inspection, insulation tests and setup before claiming a cost reduction. The [ledger](review/cost-ledger.csv) excludes external equipment, freight, nonrecurring engineering and qualification. [Sourcing gaps](review/sourcing-gaps.csv) and all [radiation equivalents](review/equivalents.csv) remain unverified.

## Performance boundary

The existing active-circuit studies were rerun against their lumped assumptions. They do not include extracted board parasitics or a validated plasma load. The [ngspice results](review/results.png) use a hypothetical enabled research circuit. The inhibited assembly is the negative control.

| Handoff comparison | S4 evidence | Open condition |
|---|---|---|
| Reach 6 kV | [Selected model](simulation/selected.json) gives 8.281 kV peak, 0.758 µs above 6 kV and 5 misses in 972 cases | T2 insulation, load behavior, reverse stress and 148 misses in the wider sweep |
| Transfer after ignition | 165 of 225 proxy loads cross threshold | Sustained operation untested. Four misses in 48 nominal coupled fixtures |
| 300 W for 10 s | [Transfer model](simulation/transfer.json) exceeds 300 W in 112 of 324 high-bank trials. Host command remains 230 W | No demonstrated safe duty cycle or interruption margin. Twelve filtered sense excursions remain |
| Voltage and current map | [Static screen](simulation/vi-map.csv) retains the 325 V cutoff | The upper 340 V comparison is outside this design |
| Efficiency and duration | [Thermal scenarios](simulation/thermal.csv) include 10, 30, 60 and 600 s | No verified efficiency, cooling or continuous rating |
| Telemetry and maturity | USB-C retained. Host logic tests only | Isolated RS-422, actuation firmware, mission screening and laboratory qualification are absent |

The 10 kV and 500 W stretch goals remain outside this revision. Do not raise the 300 W ceiling. T2's [external secondary and bias study](magnetics/screen.json) still needs physical validation. There is no claim of NASA acceptance.
