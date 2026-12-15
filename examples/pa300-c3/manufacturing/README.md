# PA300 C3 DFM2 · JLCPCB review

**HOLD — do not order, assemble or energize.** The CAD checks passed. The converter failed simulation limits and lacks independent protection. JLCPCB has neither reviewed nor accepted the combined process. No build variant is released.

[Fabrication drawing](PA300-C3-JLCPCB.pdf) · [Bare-board artwork](cam-review/) · [Candidate BOM](bom-review.csv) · [All footprints](population-review.csv) · [Schematic](../checks/PA300-C3.pdf) · [Fault studies](../README.md)

## What is in this revision

Identify the board by **LAB HOLD / C3 DFM2** on the top legend. DFM2 updates the controller routing, C4/C8 candidates and their mechanical envelopes. It leaves the power routing, four printed winding sections and control functions unchanged. Keep this artwork with its own drill file and BOM.

- The Gerbers cover four copper layers, both masks, the top legend and the profile. The underside legend is empty. One metric plated drill file contains 336 round holes and four G85 slots. All three internal cutouts are unplated routes. There are no unplated drill hits.
- The [separate stencil](stencil-review.gtp) covers the full design for inspection. The former U4 pin 6 opening was missing on the [DVDD supply pin](https://datasheets.raspberrypi.com/rp2350/rp2350-datasheet.pdf#page=16). The corrected export has all 60 perimeter lands and four exposed-pad windows. R31–R34 have no paste. They and J7 are marked do-not-populate in both CAD files. **Never bridge J7.**
- The BOM groups 100 candidate components into 41 lines. The population table lists 79 surface-mount parts, J3 with mixed technology, 20 through-hole parts, five DNP locations, 11 fiducials and test pads, eight chassis mounts, five harness positions and two magnetics. The 48 new sourcing entries match the controller values and footprints. Manufacturer codes are candidates pending qualification.
- The [catalog](catalog.csv) links 35 of 38 distinct candidate numbers to supplier records. C4/C8, C35/C36 and R41-R46 require separate sourcing. The listing for D1/D2 specifies SMBG. Check that exact lead drawing against the SMB land pattern. No substitutions, inventory or ordering approvals are implied.
- The [top-side BOM](smt-bom-review.csv) and [placement table](smt-cpl-review.csv) cover 79 surface-mount parts and J3. All references have matching candidate codes. Keep the 20 through-hole parts, magnetics, harnesses, mounts, test pads, fiducials and all DNP sites out of these lists. See the [full BOM](bom-review.csv) for manual and through-hole work.
- These are review coordinates from the lower left, in mm, top view, positive Y up and KiCad counterclockwise degrees modulo 360. They use footprint origins. Confirm J3 pickup centre and retention slots, tape orientation, pin 1, polarity, stencil reductions and component matching in the supplier preview. The [92-origin audit](../checks/placement-review.csv) includes some through-hole origins at pin 1. Keep it separate from the SMT list.
- Request [Standard PCBA](https://jlcpcb.com/capabilities/pcb-assembly-capabilities) review if ordering assembly. Confirm single-board handling and tooling rails with selective plating. The underside has no parts. Review the [BOM and placement requirements](https://jlcpcb.com/help/article/component-matching-guidelines-for-pcba-orders) before a future release.

## Questions for JLCPCB before a fabrication release

Use [FAB-01](PA300-C3-JLCPCB.pdf) with the [rigid PCB limits](https://jlcpcb.com/capabilities/Capabilities), [four-layer specifications](https://jlcpcb.com/features/4-layer-pcb), [copper guide](https://jlcpcb.com/help/article/jlcpcb-copper-weight), [edge-plating instructions](https://jlcpcb.com/help/article/pcb-design-instructions-for-edge-plating) and [via treatment instructions](https://jlcpcb.com/help/article/pcb-via-covering). The following are requests for review.

| Item | Design and evidence | Confirmation needed |
| --- | --- | --- |
| Stack | One routed 484 × 160 mm FR-4 board, nominal 2.00 mm, black mask, white top legend, ENIG. Four 70 µm finished copper layers with 0.24 / 1.24 / 0.24 mm dielectric targets. | Supply a buildable stack drawing, pressed dielectric ranges, copper limits, material data, bow and twist limits and a representative cross-section. Recheck T1 leakage, self-capacitance, losses, field stress and USB impedance on that construction. Do not silently accept the default inner foil. |
| Etch | Controller routing now meets a 0.16 mm track and clearance floor. All 120 former 0.15 mm tracks were widened. Local pours have a 0.16 mm minimum width and clearance or greater. | Confirm actual etched tolerances, isolated same-net slivers and USB impedance on the approved build. USB copper lengths excluding series parts are 15.782 and 16.119 mm. |
| U4 | 0.20 × 0.875 mm perimeter lands at 0.40 mm pitch. The 0.20 mm minimum nominal mask web is at the published 2 oz limit. The general SMD minimum lists 0.25 × 0.25 mm. | Confirm elongated QFN lands, 1:1 mask, registration, etch and mask dams. Widening the pads without changing pitch would reduce the web. Confirm X-ray and solder-void criteria. |
| Special holes | Nine Ø0.25 mm component drills in U4 pad 61. The other 66 Ø0.25 mm drills are ordinary vias. | Confirm epoxy fill, planarization and copper cap on the nine marked holes by XY position. The generic via setting alone does not select component drills. Do not fill the lead holes. |
| Edges | Six plated sections. The two 16 mm interruptions on each long edge and both short edges are unplated. J3 is at the unplated end. | Confirm selective plating, routing radii, panel support, overhang, short-end clearance, and section boundaries. No V-score. Preserve separate CASE_N and CASE_S rails. Confirm winding continuity test pairs T1.1–2 and T1.3–4, separation between windings and no extra shorts. |
| Legend and drilling | Minimum legend text height 1.0 mm, stroke and silk clearance 0.15 mm. Component annular rings start at 0.26 mm against 0.254 mm. J3 has two 0.65 × 1.30 mm and two 0.70 × 1.40 mm slots. | Check finished plated sizes, actual connector tabs, solder access, mounting hardware and tooling clearances. Keep all four retention slots separate from the seven paste apertures. |

## Lead clearance review

32 holes changed diameter. Pad centers and outside land dimensions stayed fixed. The screening calculation uses the supplier's lower hole-size tolerance of 0.08 mm and a 0.075 mm position allowance at each hole. For two-lead film parts, half the 0.40 mm lead spacing tolerance is charged to each side. The radial remainder is (requested bore − 0.08 − lead envelope) / 2 − 0.075 − half the spacing tolerance, in mm. Positive results still require actual lead position, shoulder, forming, solder fill and retention checks.

| References | Bore, before → now | Lead envelope used | Radial remainder |
| --- | ---: | --- | ---: |
| [C4, C8](https://www.tdk-electronics.tdk.com/inf/20/20/db/fc_2009/MKP_B32651_658.pdf#page=3) | 1.20 → 1.60 | 0.80 ±0.05 | 0.060 |
| [C35, C36](https://www.tdk-electronics.tdk.com/inf/20/20/db/fc_2009/b3277xp.pdf#page=3) | 1.60 → 1.80 | 1.05 max | 0.060 |
| [D3–D7](https://assets.wolfspeed.com/uploads/2024/02/Wolfspeed_C6D10170H_data_sheet.pdf#page=5) | 1.80 → 2.00 | 1.33 × 0.68 diagonal | 0.138 |
| [D8](https://www.littelfuse.com/assetdocs/littelfuse_tvs_diode_30kpa_datasheet.pdf?assetguid=79942834-59ae-4f4e-978d-abfaf38dffcf) | 1.60 → 1.80 | 1.36 max | 0.105 |
| [Q1–Q4](https://www.infineon.com/dgdl/irfp4868pbf.pdf?fileid=5546d462533600a40153562c9c822023#page=8) | 1.80 → 2.10 | 1.40 × 0.89 diagonal | 0.106 |

C4/C8 now use [TDK B32652A3105J000](https://www.tdk-electronics.tdk.com/inf/20/20/db/fc_2009/MKP_B32651_658.pdf#page=13) as a sourcing candidate. The 1 µF ±5%, 250 V DC part has a 15 ±0.4 mm pitch. Its model uses an 18 × 11 × 18.5 mm box, 0.25 mm assumed standoff and nominal 0.8 mm leads. Confirm actual length, retention, ripple, temperature, repetitive pulses and voltage derating on the intended bus. Check the exact ES2J package against D1/D2, R18/R19 surge and repetitive ratings, DC-biased ceramics, QFN silicon revision, flash, oscillator and L2 polarity. Confirm [R41–R46](https://www.vishay.com/docs/28724/mrs16m25.pdf#page=3) forming at 10.16 mm pitch against the 10 mm minimum.

KiCad exported STEP and GLB files using the revised board. All 6,555 pairs of 115 component model boxes are separate. [Near pairs](../checks/assembly-gaps.csv) use axis-aligned bounding distances up to 12 mm. The nearest pair is C16/C17 at 0.45 mm. Moving C16, C17 and L2 by 0.24 mm increases the modeled C16-to-U4 gap from 0.83 to 1.07 mm against [JLCPCB's 1.0 mm recommendation](https://jlcpcb.com/help/article/minimum-spacing-for-smd-components). C4 and C8 each have at least 2.11 mm modeled clearance to their neighboring power switches. The [nominal lead table](../checks/fit.csv) uses the previous lead analysis with current bores. C4/C8 keep the same pin diameter and pitch. The box test excludes the board body, external hardware, tolerances and distortion. Full solid intersections and lead fit still require verification.

## Power design release blockers

Read the [DFM2 load-step and fault sweeps](../VALIDATION.md) before considering any hardware review.

| Evidence | Required closure |
| --- | --- |
| [Matched runs](../checks/matched.csv) exceed 300 W in 71 final cycles and in at least one complete cycle in 91 of 162 cases. | Validate real regulation, output limits, current and voltage sensing, startup, input variation, pulse balance and stability with the intended head, harness and arc conditions. The firmware only exercises logic. |
| [Two of six cable-loss cases](../checks/no-trip.csv) exceed 340 V, both at the 375 Ω stress point. D8 has a minimum breakdown of 391 V. The [continuous-source model](../checks/stuck.csv) reaches a limit in as little as 5.08 µs. | Design and verify independent hardware shutdown, disconnect sensing, fault latching, failed-switch isolation and monitored discharge. Include short circuits, backfeed, sensor faults, loss of control power, detached load and primary storage. Retain the open links. |
| No complete safety or thermal design is released. The same-layer track and pad screen found 7.25 mm between logic and primary and 8.775 mm between primary and secondary. | Establish applicable product standards and insulation class, pollution degree, altitude, material group, working and transient waveforms. Review creepage, clearances, solid insulation, core, live tabs, chassis bonding and enclosure. Evaluate high-frequency stress at 130 kHz. See [IEC 62477-1](https://webstore.iec.ch/en/publication/28936) and [IEC 60664-4](https://webstore.iec.ch/en/publication/2804) for scope. A same-layer gap cannot certify the barrier. |
| The PCB BOM excludes custom L1, T1 core and retention hardware, harnesses, protected input, auxiliary supply, cooling and the remote head assembly. | Obtain controlled drawings, tolerances and test records. Resolve rectifier ringing, inductance at hot current, ferrite and switching losses, insulated heatsink attachment, loss of airflow, cable strain relief and fault energy. Require independent review before a first article and documented isolation, functional, temperature and fault results before production. |

## Reproduce the review

From the C3 directory, run `python scripts/verify.py` and `python -m unittest discover -s tests`. With KiCad 10 Python and `kicad-cli` on PATH, run `python scripts/dfm.py` to check fresh exports and the stored tables. Use `--write` only in a disposable checkout to regenerate the review files. The drawing uses `python scripts/fab_drawing.py` with ReportLab. Plot and drill coordinates use the same auxiliary origin. After any edits, re-review the evidence before renewing the manifest. The expected order check exits 2.

The original four ngspice 46 decks were replayed. Board peaks were 316.06 V loaded, 350.76 V with no trip, 322.69 V with a modeled latch and 317.32 V with modeled cable detection. The unprotected case first exceeded 340 V at about 286 µs. The fresh parameter sweeps, numerical differences and remaining holds are in the [validation record](../VALIDATION.md). No physical build or powered test was performed.
