# PA300 C3 DFM1 · JLCPCB review

**HOLD — do not order, assemble or energize.** The CAD checks passed. The converter failed simulation limits and lacks independent protection. JLCPCB has neither reviewed nor accepted the combined process. No build variant is released.

[Fabrication drawing](PA300-C3-JLCPCB.pdf) · [Bare-board artwork](cam-review/) · [Candidate BOM](bom-review.csv) · [All footprints](population-review.csv) · [Schematic](../checks/PA300-C3.pdf) · [Fault studies](../README.md)

## What is in this revision

Identify the board by **LAB HOLD / C3 DFM1** on the top legend. DFM1 changes fabrication details within C3. It leaves the power routing, four printed winding sections and control functions unchanged. Keep this artwork with its own drill file and BOM.

- The Gerbers cover four copper layers, both masks, the top legend and the profile. The underside legend is empty. One metric plated drill file contains 336 round holes and four G85 slots. All three internal cutouts are unplated routes. There are no unplated drill hits.
- The [separate stencil](stencil-review.gtp) covers the full design for inspection. The former U4 pin 6 opening was missing on the [DVDD supply pin](https://datasheets.raspberrypi.com/rp2350/rp2350-datasheet.pdf#page=16). The corrected export has all 60 perimeter lands and four exposed-pad windows. R31–R34 have no paste. They and J7 are marked do-not-populate in both CAD files. **Never bridge J7.**
- The BOM groups 100 candidate components into 41 lines. The population table lists 79 surface-mount parts, J3 with mixed technology, 20 through-hole parts, five DNP locations, 11 fiducials and test pads, eight chassis mounts, five harness positions and two magnetics. The 48 new sourcing entries match the controller values and footprints. Manufacturer codes are candidates pending qualification.
- All component origins are on top, measured from the lower left in mm with positive Y up and KiCad counterclockwise degrees. These are footprint origins. Through-hole origins can be at pin 1. Neither the population table nor the [92-position CAD comparison](../checks/placement-review.csv) is an assembly machine file. Actual feeder orientation, stencil reductions, manual operations and the assembly supplier are open.

## Questions for JLCPCB before a fabrication release

Use [FAB-01](PA300-C3-JLCPCB.pdf) with the [rigid PCB limits](https://jlcpcb.com/capabilities/Capabilities), [four-layer specifications](https://jlcpcb.com/features/4-layer-pcb), [copper guide](https://jlcpcb.com/help/article/jlcpcb-copper-weight), [edge-plating instructions](https://jlcpcb.com/help/article/pcb-design-instructions-for-edge-plating) and [via treatment instructions](https://jlcpcb.com/help/article/pcb-via-covering). The following are requests for review.

| Item | Design and evidence | Confirmation needed |
| --- | --- | --- |
| Stack | One routed 484 × 160 mm FR-4 board, nominal 2.00 mm, black mask, white top legend, ENIG. Four 70 µm finished copper layers with 0.24 / 1.24 / 0.24 mm dielectric targets. | Supply a buildable stack drawing, pressed dielectric ranges, copper limits, material data, bow and twist limits and a representative cross-section. Recheck T1 leakage, self-capacitance, losses, field stress and USB impedance on that construction. Do not silently accept the default inner foil. |
| Etch | The four-layer table lists 0.15 mm width and space at 2 oz. C3 uses 120 tracks at 0.15 mm and approaches 0.15 mm separation. The general copper guide says 0.16 mm. | Obtain written acceptance for this exact combination, including same-net spacing. If 0.16 mm is required, reroute the controller and retest the differential pair and power returns. |
| U4 | 0.20 × 0.875 mm perimeter lands at 0.40 mm pitch. The 0.20 mm minimum nominal mask web is at the published 2 oz limit. The general SMD minimum lists 0.25 × 0.25 mm. | Confirm elongated QFN lands, 1:1 mask, registration, etch and mask dams. Widening the pads without changing pitch would reduce the web. Confirm X-ray and solder-void criteria. |
| Special holes | Nine Ø0.25 mm component drills in U4 pad 61. The other 66 Ø0.25 mm drills are ordinary vias. | Confirm epoxy fill, planarization and copper cap on the nine marked holes by XY position. The generic via setting alone does not select component drills. Do not fill the lead holes. |
| Edges | Six plated sections. The two 16 mm interruptions on each long edge and both short edges are unplated. J3 is at the unplated end. | Confirm selective plating, routing radii, panel support, overhang, short-end clearance, and section boundaries. No V-score. Preserve separate CASE_N and CASE_S rails. Confirm winding continuity test pairs T1.1–2 and T1.3–4, separation between windings and no extra shorts. |
| Legend and drilling | Minimum legend text height 1.0 mm, stroke and silk clearance 0.15 mm. Component annular rings start at 0.26 mm against 0.254 mm. J3 has two 0.65 × 1.30 mm and two 0.70 × 1.40 mm slots. | Check finished plated sizes, actual connector tabs, solder access, mounting hardware and tooling clearances. Keep all four retention slots separate from the seven paste apertures. |

## Lead clearance review

32 holes changed diameter. Pad centers and outside land dimensions stayed fixed. The screening calculation uses the supplier's lower hole-size tolerance of 0.08 mm and a 0.075 mm position allowance at each hole. For two-lead film parts, half the 0.40 mm lead spacing tolerance is charged to each side. The radial remainder is (requested bore − 0.08 − lead envelope) / 2 − 0.075 − half the spacing tolerance, in mm. Positive results still require actual lead position, shoulder, forming, solder fill and retention checks.

| References | Bore, before → now | Lead envelope used | Radial remainder |
| --- | ---: | --- | ---: |
| [C4, C8](https://yageogroup.com/component-documentation/download/specsheet/PHE426HB7100JR06) | 1.20 → 1.60 | 0.80 nominal, add 0.05 as an allowance | 0.060 |
| [C35, C36](https://www.tdk-electronics.tdk.com/inf/20/20/db/fc_2009/b3277xp.pdf#page=3) | 1.60 → 1.80 | 1.05 max | 0.060 |
| [D3–D7](https://assets.wolfspeed.com/uploads/2024/02/Wolfspeed_C6D10170H_data_sheet.pdf#page=5) | 1.80 → 2.00 | 1.33 × 0.68 diagonal | 0.138 |
| [D8](https://www.littelfuse.com/assetdocs/littelfuse_tvs_diode_30kpa_datasheet.pdf?assetguid=79942834-59ae-4f4e-978d-abfaf38dffcf) | 1.60 → 1.80 | 1.36 max | 0.105 |
| [Q1–Q4](https://www.infineon.com/dgdl/irfp4868pbf.pdf?fileid=5546d462533600a40153562c9c822023#page=8) | 1.80 → 2.10 | 1.40 × 0.89 diagonal | 0.106 |

KEMET lists C4 and C8 as not for new design. Qualify an available pulse-rated part before freezing these holes. Check the exact ES2J package against D1/D2, R18/R19 surge and repetitive ratings, DC-biased ceramics, QFN silicon revision, flash, oscillator and L2 polarity. Confirm [R41–R46](https://www.vishay.com/docs/28724/mrs16m25.pdf#page=3) forming at 10.16 mm pitch against the 10 mm minimum.

A fresh STEP export succeeded. The [nominal model envelopes](../checks/fit.csv) are from the earlier fit analysis with radial clearance recalculated for the current bores. The [body gaps](../checks/assembly-gaps.csv) carry forward unchanged placements and models. The full solid-intersection pass was not repeated. The smallest recorded body gap is 0.45 mm at C16/C17. The C16–U4 gap of 0.83 mm is below the 1.0 mm chip-to-QFN recommendation. If JLCPCB assembles the board, obtain a clearance review or revise the placement. See [JLCPCB spacing recommendations](https://jlcpcb.com/help/article/minimum-spacing-for-smd-components). Generic lead models do not define permitted finished holes.

## Power design release blockers

| Evidence | Required closure |
| --- | --- |
| [Matched runs](../checks/matched.csv) exceed 300 W in 71 final cycles and in at least one complete cycle in 91 of 162 cases. | Validate real regulation, output limits, current and voltage sensing, startup, input variation, pulse balance and stability with the intended head, harness and arc conditions. The firmware only exercises logic. |
| [Two of six cable-loss cases](../checks/no-trip.csv) exceed 340 V, both at the 375 Ω stress point. D8 has a minimum breakdown of 391 V. The [continuous-source model](../checks/stuck.csv) reaches a limit in as little as 5.08 µs. | Design and verify independent hardware shutdown, disconnect sensing, fault latching, failed-switch isolation and monitored discharge. Include short circuits, backfeed, sensor faults, loss of control power, detached load and primary storage. Retain the open links. |
| No complete safety or thermal design is released. The same-layer track and pad screen found 7.25 mm between logic and primary and 8.775 mm between primary and secondary. | Establish applicable product standards and insulation class, pollution degree, altitude, material group, working and transient waveforms. Review creepage, clearances, solid insulation, core, live tabs, chassis bonding and enclosure. Evaluate high-frequency stress at 130 kHz. See [IEC 62477-1](https://webstore.iec.ch/en/publication/28936) and [IEC 60664-4](https://webstore.iec.ch/en/publication/2804) for scope. A same-layer gap cannot certify the barrier. |
| The PCB BOM excludes custom L1, T1 core and retention hardware, harnesses, protected input, auxiliary supply, cooling and the remote head assembly. | Obtain controlled drawings, tolerances and test records. Resolve rectifier ringing, inductance at hot current, ferrite and switching losses, insulated heatsink attachment, loss of airflow, cable strain relief and fault energy. Require independent review before a first article and documented isolation, functional, temperature and fault results before production. |

## Reproduce the review

From the C3 directory, run `python scripts/verify.py` and `python -m unittest discover -s tests`. With KiCad 10 Python and `kicad-cli` on PATH, run `python scripts/dfm.py` to check fresh exports and the stored tables. Use `--write` only in a disposable checkout to regenerate the review files. The drawing uses `python scripts/fab_drawing.py` with ReportLab. Plot and drill coordinates use the same auxiliary origin. After any edits, re-review the evidence before renewing the manifest. The expected order check exits 2.

The four supplied ngspice 46 decks were replayed. Board peaks were 316.06 V loaded, 350.76 V with no trip, 322.69 V with a modeled latch and 317.32 V with modeled cable detection. The unprotected case first exceeded 340 V at about 286 µs. The complete grids were checked from their stored records. No new full sweep, physical build or powered test was performed.
