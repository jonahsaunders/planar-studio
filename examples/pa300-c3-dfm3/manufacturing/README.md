# PA300 C3 DFM3B · JLCPCB engineering review

**HOLD. No order, assembly, programming or energized testing.** The review uses a 484 × 160 mm four-layer board. The combined JLCPCB process needs written confirmation. The board must pass a separate power and safety review even if the stack is accepted.

[**DFM3B CAM review sheet**](CAM-REVIEW.md) · [Population](population-review.csv) · [Full candidate BOM](bom-review.csv) · [Top-side BOM](smt-bom-review.csv) · [Top-side placement](smt-cpl-review.csv) · [Supplier references](catalog.csv) · [Reproduction](../README.md#reproduction)

## Review inputs

- Identify the design by **LAB HOLD / C3 DFM3B**. Refill zones and regenerate all plots, drills, paste and drawings together. Use the board's auxiliary origin. Older Gerbers, PDFs, stencil files and ZIPs do not match this revision.
- The 133 footprints include 81 SMT components, mixed-technology J3, 20 through-hole parts, five deliberately open positions, 11 fiducials and test pads, eight mounts, five harness positions and two magnetics. There are 102 component candidates on 41 BOM lines. The SMT pair covers 82 positions including J3. R17, R47 and R48 use the same [1 kΩ 0805 candidate](https://jlcpcb.com/partdetail/C17513). Confirm dissipation, availability and tolerances. No substitutions are approved.
- The JLCPCB files have explicit HOLD fields. Confirm pickup centres, J3 slots, polarity, feeder angle, stencil reductions and component matching in the supplier preview. The [94-origin check](../checks/placement-review.csv) includes non-SMT sites. Confirm [Standard PCBA handling](https://jlcpcb.com/capabilities/pcb-assembly-capabilities) and tooling rails with selective plating. C4/C8, C35/C36 and R41–R46 require separate sourcing. Confirm D1/D2's SMBG package against the SMB footprint.
- Expected plots cover four copper layers, two masks, top silk and the profile with three internal cutouts. Check 336 round plated hits and four plated slots. Inspect the 298 paste flashes separately, including U4's 60 perimeter and four exposed-pad windows. Leave J7 and R31–R34 open with no paste. Keep the primary and control domains isolated.
- The [nominal fit data](../checks/fit.csv) retain the earlier lead envelopes. H1–H8 now have 3.40 mm bores and 0.25 mm nominal radial room around the 2.90 mm model. R47 and R48 are surface mount. The assembled model check treats a part as a bounding box. Lead forming, tolerances, insulated mounting, heatsinks, external hardware and full solid intersections require separate review.

## Questions for JLCPCB before a fabrication release

Use [the FAB-01 drawing generator](../scripts/fab_drawing.py) with the [rigid PCB limits](https://jlcpcb.com/capabilities/Capabilities), [four-layer specifications](https://jlcpcb.com/features/4-layer-pcb), [copper guide](https://jlcpcb.com/help/article/jlcpcb-copper-weight), [edge-plating instructions](https://jlcpcb.com/help/article/pcb-design-instructions-for-edge-plating) and [via treatment instructions](https://jlcpcb.com/help/article/pcb-via-covering). The following are requests for review.

| Item | Design and evidence | Confirmation needed |
| --- | --- | --- |
| Stack | One routed 484 × 160 mm FR-4 board, nominal 2.00 mm, black mask, white top legend, ENIG. Four 70 µm finished copper layers with 0.24 / 1.24 / 0.24 mm dielectric targets. | Supply a buildable stack drawing, pressed dielectric ranges, copper limits, material data, bow and twist limits and a representative cross-section. Recheck T1 leakage, self-capacitance, losses, field stress and USB impedance on that construction. Do not silently accept the default inner foil. |
| Etch | The two bridge return diagonals now clear the adjacent parallel copper by 0.375 mm before joining. Controller routing meets a 0.16 mm track and clearance floor. All 120 former 0.15 mm tracks were widened. Local pours have a 0.16 mm minimum width and clearance or greater. | Confirm actual etched tolerances, isolated same-net slivers and USB impedance on the approved build. USB copper lengths excluding series parts are 15.782 and 16.119 mm. |
| U4 | 0.20 × 0.875 mm perimeter lands at 0.40 mm pitch. The 0.20 mm minimum nominal mask web is at the published 2 oz limit. The general SMD minimum lists 0.25 × 0.25 mm. | Confirm elongated QFN lands, 1:1 mask, registration, etch and mask dams. Widening the pads without changing pitch would reduce the web. Confirm [57.39% nominal stencil coverage](CAM-REVIEW.md#assembly-exceptions), X-ray and solder-void criteria. |
| Special holes | Nine Ø0.25 mm component drills in U4 pad 61. The other 66 Ø0.25 mm drills are ordinary vias. | Confirm epoxy fill, planarization and copper cap on the nine marked holes by XY position. The generic via setting alone does not select component drills. Do not fill the lead holes. |
| Edges | Six plated sections. The two 16 mm interruptions on each long edge and both short edges are unplated. J3 is at the unplated end. | Confirm selective plating, routing radii, panel support, overhang, short-end clearance, and section boundaries. No V-score. Preserve separate CASE_N and CASE_S rails. Confirm winding continuity test pairs T1.1–2 and T1.3–4, separation between windings and no extra shorts. |
| Legend and drilling | Minimum legend text height 1.0 mm, stroke and silk clearance 0.15 mm. Component annular rings start at 0.26 mm against 0.254 mm. J3 has two 0.65 × 1.30 mm and two 0.70 × 1.40 mm slots. | Check finished plated sizes, actual connector tabs, solder access, mounting hardware and tooling clearances. Keep all four retention slots separate from the seven paste apertures. |

## Lead clearance review

The table records the retained hole-size changes. The screening calculation uses the supplier's lower hole-size tolerance of 0.08 mm and a 0.075 mm position allowance at each hole. For two-lead film parts, half the 0.40 mm lead spacing tolerance is charged to each side. The radial remainder is (requested bore − 0.08 − lead envelope) / 2 − 0.075 − half the spacing tolerance, in mm. Positive results still require actual lead position, shoulder, forming, solder fill and retention checks.

| References | Bore change | Lead envelope used | Radial remainder |
| --- | ---: | --- | ---: |
| [C4, C8](https://www.tdk-electronics.tdk.com/inf/20/20/db/fc_2009/MKP_B32651_658.pdf#page=3) | 1.20 → 1.60 | 0.80 ±0.05 | 0.060 |
| [C35, C36](https://www.tdk-electronics.tdk.com/inf/20/20/db/fc_2009/b3277xp.pdf#page=3) | 1.60 → 1.80 | 1.05 max | 0.060 |
| [D3–D7](https://assets.wolfspeed.com/uploads/2024/02/Wolfspeed_C6D10170H_data_sheet.pdf#page=5) | 1.80 → 2.00 | 1.33 × 0.68 diagonal | 0.138 |
| [D8](https://www.littelfuse.com/assetdocs/littelfuse_tvs_diode_30kpa_datasheet.pdf?assetguid=79942834-59ae-4f4e-978d-abfaf38dffcf) | 1.60 → 1.80 | 1.36 max | 0.105 |
| [Q1–Q4](https://www.infineon.com/dgdl/irfp4868pbf.pdf?fileid=5546d462533600a40153562c9c822023#page=8) | 1.80 → 2.10 | 1.40 × 0.89 diagonal | 0.106 |

C4/C8 now use [TDK B32652A3105J000](https://www.tdk-electronics.tdk.com/inf/20/20/db/fc_2009/MKP_B32651_658.pdf#page=13) as a sourcing candidate. The 1 µF ±5%, 250 V DC part has a 15 ±0.4 mm pitch. Its model uses an 18 × 11 × 18.5 mm box, 0.25 mm assumed standoff and nominal 0.8 mm leads. Confirm actual length, retention, ripple, temperature, repetitive pulses and voltage derating on the intended bus. Check the exact ES2J package against D1/D2, R18/R19 surge and repetitive ratings, DC-biased ceramics, QFN silicon revision, flash, oscillator and L2 polarity. Confirm [R41–R46](https://www.vishay.com/docs/28724/mrs16m25.pdf#page=3) forming at 10.16 mm pitch against the 10 mm minimum.

## Power design release blockers

Read the [DFM3B tests and limits](../VALIDATION.md) before considering any hardware review.

| Evidence | Required closure |
| --- | --- |
| [Matched runs](../../pa300-c3/checks/matched.csv) exceed 300 W in 71 final cycles and in at least one complete cycle in 91 of 162 cases. | Validate real regulation, output limits, current and voltage sensing, startup, input variation, pulse balance and stability with the intended head, harness and arc conditions. The firmware only exercises logic. |
| [Six of 18 cable-loss replays](../checks/open-steps.csv) exceed 340 V, all at the 375 Ω stress point. D8 has a minimum breakdown of 391 V. The [continuous-source model](../../pa300-c3/checks/stuck.csv) reaches a limit in as little as 5.08 µs. | Design and verify independent hardware shutdown, disconnect sensing, fault latching, failed-switch isolation and monitored discharge. Include short circuits, backfeed, sensor faults, loss of control power, detached load and primary storage. Retain the open links. |
| No complete safety or thermal design is released. The repeated same-layer track and pad screen found 7.25 mm between logic and primary and 8.775 mm between primary and secondary. | Establish applicable product standards and insulation class, pollution degree, altitude, material group, working and transient waveforms. Review creepage, clearances, solid insulation, core, live tabs, chassis bonding and enclosure. Evaluate high-frequency stress at 130 kHz. See [IEC 62477-1](https://webstore.iec.ch/en/publication/28936) and [IEC 60664-4](https://webstore.iec.ch/en/publication/2804) for scope. A same-layer gap cannot certify the barrier. |
| The PCB BOM excludes custom L1, T1 core and retention hardware, harnesses, protected input, auxiliary supply, cooling and the remote head assembly. | Obtain controlled drawings, tolerances and test records. Resolve rectifier ringing, inductance at hot current, ferrite and switching losses, insulated heatsink attachment, loss of airflow, cable strain relief and fault energy. Require independent review before a first article and documented isolation, functional, temperature and fault results before production. |

