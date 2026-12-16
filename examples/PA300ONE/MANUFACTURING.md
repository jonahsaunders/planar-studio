# S0 manufacturing review

**HOLD · No order or release.** The archive and lists are inspection outputs. They lack supplier approval, complete sourcing and a qualified electrical design. No boards have been built.

## Geometry and finishes

| Item | S0 record |
| --- | --- |
| Overall | 484 × 264 mm, chamfered corners, eight chassis contacts, three internal T1 openings |
| Nominal stack | 2.00 mm, four 70 µm copper layers and 0.24 / 1.24 / 0.24 mm FR-4 dielectrics |
| Appearance | Black mask, white legends, ENIG, selective side plating |
| Registration | Front view, lower-left datum in mm, positive Y upward for fabrication coordinates |
| Plate intent | User.1, [sidewall drawing](review/edge-map.svg) and [six spans](edge-map.csv) |
| Fence intent | [86 via centers](fences.csv), 0.85 mm diameter, 0.40 mm drill, 2.5 mm pitch |
| Process review | [U4 selective fill candidates](review/U4-selective-fill.csv) and [candidate placement ledger](review/population.csv) |

**Proposed fabrication remark for engineering review.** Apply selective ENIG side plating on the two straight long edges only at X = 10–105, 121–355 and 371–474 mm on each edge. Preserve independent north and south rails. Omit plating from short ends, bevels, routing tab gaps and all three internal cutouts. Confirm wrap allowance and tooling breaks before CAM acceptance.

The rail lands and mask approach the nominal profile. Gerber strokes and a sidewall request cannot establish plating in a manufactured cross section. Send the separate drawing for review alongside the [JLCPCB edge instructions](https://jlcpcb.com/help/article/pcb-design-instructions-for-edge-plating). Confirm wrap extension, panelization, milling tolerances, inner copper pullback and continuity with the fabricator. No blanket perimeter bond is intended.

The flat outline fits the published [Standard single-board assembly envelope](https://jlcpcb.com/capabilities/pcb-assembly-capabilities) with 484 mm on the 500 mm axis. Confirm the handling margins, warpage, component heights, tooling clearance, panel support and availability of the combined stack, mask, extended side plating and assembly processes. Obtain a supplier DFM review of heavy copper, footprints and annular rings, plugged or capped vias, stencil release for U4, USB fit, clearance around the isolation components and hot tabs, and lead forming for U115. The [KiCad rules](PA300ONE.kicad_dru) check selected geometric constraints only.

## Parts and assembly

The 271 footprint records comprise 190 SMT and 29 through-hole candidates, two custom magnetics, 26 interface lands, 19 tooling, chassis or test features, and five DNPs. J7 and R31 through R34 stay unpopulated. Do not bridge the drive links.

- [BOM-HOLD.csv](review/BOM-HOLD.csv) and [CPL-HOLD.csv](review/CPL-HOLD.csv) agree on 219 references. Through-hole centers are lead-centroid estimates. Review individual rotations, polarity, package fit and placement basis. Top-side assembly only.
- Fourteen placements lack a candidate catalog code. These are C4/C8, C35/C36, PS1–PS3, R41–R46 and U115. Assess sourcing with the supplier or obtain approved parts through a separate process. U115 requires the [10.16 mm lead form](https://www.vishay.com/docs/83430/vo617a.pdf).
- The [catalog](tools/catalog.csv) gives leads for the remaining 205 placements. [TDD C19190519](https://jlcpcb.com/partdetail/TDD-ES2J/C19190519) is an SMB ES2J candidate for D1 and D2. Code matches do not establish stock, manufacturer equivalence, polarity or suitability in this circuit.
- T1 and L1 are outside those placement counts. T1 requires a custom magnetic and insulation assembly around the PCB windings. L1 is a two-terminal choke. Neither has an approved build specification. Confirm all harness hardware, retention and strain relief separately.
- [CAM-HOLD.zip](review/CAM-HOLD.zip) contains the KiCad Gerber and drill review set. It excludes the plating instruction layer. The [CAM audit](cam.json) compares four closed profile loops, 601 front paste flashes, no rear paste and 634 plated plus two nonplated drill hits against the board. The separate check verifies the 24 expected outer copper and mask strokes for the six spans.

## Reproduce the review

Open [PA300ONE.kicad_pro](PA300ONE.kicad_pro) in KiCad 10 with the standard footprint and 3D libraries available. Keep the project libraries alongside the project. The [.backplane.json](.backplane.json) entry selects the board and schematic. The placement export uses the [KiStack export converter](https://github.com/BackplaneWorks/kistack/tree/91834a1b11c71c28939be9d23f670f174557a523/skills/export) under the [included license](tools/KiStack-MIT.txt). Native KiCad 10.0.6 produced the board, schematic, checks and images. Opening in the Backplane desktop application remains unverified.

From this folder, use the matching KiCad Python with pcbnew and kicad-cli on PATH. Save filled zones before running. Keep the sibling PA300FULL directory for the pin baseline and latch model.

```sh
python tools/review.py
python tools/cam_check.py
python tools/check.py
python tools/drawing.py
```

[ERC](review/erc.rpt) · [DRC and schematic parity](review/drc.rpt) · [Population](review/summary.json) · [Connectivity, geometry and models](review/checks.json)

The scripts regenerate review evidence. The editable PCB and schematic are authoritative. For renders use KiCad's board stackup colors. Local envelopes simplify the magnetics, auxiliary converters and some connectors. Their geometry has no fit or clearance approval.
