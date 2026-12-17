# PlasmaBridge unpowered fit reviews

**Engineering hold.** No order, fabrication, assembly, programming, cable connection or power. These are virtual checks. No physical fit, stencil process or hardware performance has been demonstrated.

## Choose the correct design

| Scope | Native front paste openings | Intended use |
| --- | ---: | --- |
| [R4M separate full-size witness](R4M/fit/README.md) | 126 | Current ten-position fit study. Preserves main-board placement coordinates and five fiducials. |
| [R4M converter](R4M/README.md) with FIT-HOLD | 913 | Reject for fit use. Includes 787 unwanted openings. |
| [Original R4](PlasmaBridge_R4.kicad_pro) with FIT-HOLD | 865 | Historical comparison only. Includes 739 unwanted openings. |
| [Original compact witness](witness/R4-Witness-HOLD.kicad_pro) | 126 | Earlier 80 × 55 mm coupon. Different origins and hole locations. |

For R4M use the [current selection](R4M/review/fit-only.csv), [trace form](R4M/review/fit-trace.csv) and [native witness check](R4M/fit/summary.json). Matching counts alone cannot establish matching locations, orientation or aperture shapes.

## Original R4 studies

The rest of this page describes the original R4 and the compact witness. Their forms, coordinates and mechanical gauge belong to that revision.

[Offline review](review/fit/index.html) · [Inspection record](review/fit/inspection-HOLD.csv) · [STEP gauge](review/fit/PlasmaBridge-R4-Fit-Gauge-HOLD.step) · [Stored-energy study](BANK-STUDY.md)

## First review item

The [80 × 55 mm witness board](witness/R4-Witness-HOLD.kicad_pro) lets a board house evaluate the hardest assembly features on about 3% of R4’s rectangular area. It has no converter, power distribution, signals, planes, active circuits or programming path. Its ten footprints represent six connectors, three switches and the U4 package. Never connect a cable to it. Review the finished USB peg fit and U4 fill process before considering the full panel.

![KiCad view of the isolated ten-position footprint witness](witness/assembly.png)

| Review item | Isolated witness | Full-size FIT-HOLD |
| --- | --- | --- |
| Native design | [Separate PCB-only project](witness/R4-Witness-HOLD.kicad_pcb) | [Select FIT-HOLD in the main project](PlasmaBridge_R4.kicad_pro) |
| Geometry | 80 × 55 mm, one chamfer | 390 × 370 mm, four corners, 15 cutouts |
| Placement coordinates | [Witness origins](witness/witness-positions-HOLD.csv) | [Full-size origins](review/fit/positions-HOLD.csv) |
| Nine fill locations | [Witness only](witness/witness-fill-HOLD.csv) | [Full board only](review/purchase/selective-fill.csv) |
| Paste | 126 openings on the native witness | 126 only after filtering the native export |
| Review limits | Local land geometry, alignment and paste | Also includes panel fit, spacing and core openings |

The two boards have different coordinates. Placement tables use the lower left with Y up. Fill tables use the upper left with Y down. Positions are footprint origins. The assembler still needs to approve centroid offsets and reel rotations. Keep the whole project tree together so the witness can resolve the parent footprint libraries and models.

### What the witness checks

The generator copies the actual R4 instances, retaining rotations, pad shapes, drills, mask, paste and modeled heights. J3 remains on the same left edge. Three fiducials, a single chamfer and front pin-1 or A1 dots provide orientation. The only named copper groups are U4’s exposed pad with nine bores and J3’s four pairs of labels sharing physical lands. No traces or pours connect distinct lands. The witness has no schematic and makes no electrical claim. Its [standalone DRC](witness/drc.json) checks the physical layout without exclusions. The [comparison](witness/summary.json) covers 145 pad objects, including the fiducials and paste-only shapes.

The proposed four-layer, 2 mm ENIG construction with 70 µm copper matches R4’s nominal stack. The coupon omits R4’s copper distribution, thermal mass, panel bow, external wiring and magnetic loads. Local print or assembly results cannot qualify the full board’s reflow profile, stack, insulation or loading. Witness prices and work are outside the five-board estimate.

### What needs a supplier response

1. **U4** has four 1.30 mm rounded windows at 1.55 mm pitch. Their combined projected area covers 57.39% of the rounded 3.4 mm exposed pad. The [nominal geometric overlap](review/fit/U4-overlap.csv) includes four fully covered holes and four partial overlaps of approximately 0.024 mm. The center hole has positive separation. This uses nominal drill projections before filling. It makes no prediction about actual solder transfer. Obtain fill, cap, planarity, inspection and void criteria for all nine. The board setup does not select individual holes automatically.
2. **J3** has two 0.65 mm locating holes on 5.78 mm centers. The local STEP model has 0.50 mm pegs, leaving just 0.075 mm nominal radial clearance. Confirm finished holes, registration, edge profile, overhang and actual connector tolerance against the [GCT drawing](https://datasheet.octopart.com/USB4110-GF-A-Global-Connector-Technology-datasheet-137417970.pdf) for the supplied revision. The duplicate pin labels share four physical lands with a single paste opening per pair.
3. **Mask and placement** require signoff on all [67 nominal 0.20 mm webs](witness/mask-limit.csv). Confirm the [eight proposed part groups](review/fit/parts-HOLD.csv), including J122’s alternate listing C495548, and the exact mating parts. No parts are reserved. All 15 rows in the inspection record remain open.

## Full-size fit and stencil control

![Full R4 fit variant with power components and magnetics omitted](review/fit/assembly.png)

The two existing configurations retain their original population. FIT-HOLD omits 307 normally fitted positions in addition to J7, R31–R34, R201 and R211. The [314 component omissions](review/fit/omit.csv) include all conversion stages and both bank capacitors. The variant also suppresses 54 non-BOM features with illustrative bodies, retaining three board fiducials. Hidden models do not remove copper or mounting holes. KiStack converts the full position export with DNP exclusions. A surface-mount-only export loses U4 because of its plated bores.

**Reject KiCad 10.0.8’s normal FIT-HOLD paste plot.** It retains the full 865 top openings for 290 positions. The review removes paste layer membership from omitted pads in a temporary board, then checks all 126 retained openings by reference, location, aperture definition and macro geometry. The back has zero openings. All 11 unfiltered native layers match the inhibited reference after timestamp normalization. The [summary](review/fit/summary.json) records the comparison. No Gerbers, drill program or stencil are supplied for production.

## Mechanical review

The [STEP file](review/fit/PlasmaBridge-R4-Fit-Gauge-HOLD.step) combines the board profile, ten component envelopes, five removable core gauges, an L1 gauge and a conceptual unpowered inspection base. The magnetic gauges are independent clearance checks. They are absent from the FIT-HOLD BOM. The [solid inventory](review/fit/envelopes.csv) uses the lower left and the top of the board as zero.

The base has six access openings. [Eight seats](review/fit/supports.csv) support the perimeter, with round and X-relieved locating pins at H1 and H4. The model uses the actual board chamfers, all 15 internal contours and only the 13 mechanical holes for H1–H8, J3 and L1. It omits electrical drills, copper, wires and clamps. Connector bodies use conservative bounding boxes with the J3 pegs retained. L1’s axial bore remains illustrative.

All 35 solids passed pairwise volume checks and a STEP readback. The [15 pole checks](review/fit/clearances.csv) use the rectangular bounds from the project verification script, measured against every chamfer as well as each straight wall. The minimum centered clearance is 0.70 mm at the outer legs of the three small cores. Assuming ±0.20 mm of relative displacement on each axis and 0.20 mm inward profile error leaves 0.30 mm. These are study assumptions. Obtain actual tolerances, router radius, support loads, retention design, insulation and deflection limits before making hardware. This base has no electrical, protective-earth or load rating.

See [reproduction](source/README.md) and [open release criteria](READINESS.md). The next decisions are the J3 and U4 supplier response for local geometry and independent resolution of the stored-energy and shutdown failures for the converter.
