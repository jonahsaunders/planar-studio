# PA300ONE S5   /   Assembly and manufacturing audit

**Engineering hold · 16 December 2026.** Do not order, assemble or energize. The design fits the published JLCPCB Standard single-board size range. The 2 mm connector interfaces and fine-pitch controller process still require engineering decisions. No vendor review or hardware trial has taken place.

[Full resolution](review/assembly/S5-assembled.jpg) · [Rotatable GLB in ZIP](review/assembly/PA300ONE-S5.zip) · [Model inventory](review/assembly/model-inventory.csv) · [Schematic](review/schematic.pdf)

[![Assembled S5 from the front](review/assembly/S5-assembled.jpg)](review/assembly/S5-assembled.jpg)

| Top | Reverse perspective | Underside |
|---|---|---|
| [![Top](review/assembly/S5-top.jpg)](review/assembly/S5-top.jpg) | [![Reverse](review/assembly/S5-reverse.jpg)](review/assembly/S5-reverse.jpg) | [![Bottom](review/assembly/S5-bottom.jpg)](review/assembly/S5-bottom.jpg) |

The scene includes all 265 SMT parts, 46 through-hole parts and six magnetic assemblies. Five interface models and eight mounting models bring the total to 330 instances. Twenty-three harness land positions have no resolved wire model. They are bare solder connections in this render. Eighteen test points and three fiducials are board features. J7, R31–R34, R201 and R211 are intentionally unpopulated. No external T2 secondary, harness, thermal hardware or enclosure is implied. The GLB has reference-named objects and uses metres. Its finishes are illustrative. The schematic and PCB are unchanged.

## Decisions before release

### 1. Resolve five header interfaces on the 2 mm stack

The [JST XH](https://www.jst-mfg.com/product/pdf/eng/eXH.pdf) and [VH](https://www.jst-mfg.com/product/pdf/eng/eVH.pdf) drawings specify 1.6 mm boards. [PH](https://www.jst.com/wp-content/uploads/2025/06/ePH.pdf) lists 0.8–1.6 mm. These ratings cover none of the five sites on the present stack. The nominal CAD holes sit within the family drawings. The general through-hole tolerance published by [JLCPCB](https://jlcpcb.com/capabilities/Capabilities) is +0.13/−0.08 mm, wider than each recommended interval.

| Sites | Family | Pins | CAD diameter | Drawing range | General process range | Worst modeled intrusion |
|---|---|---:|---:|---:|---:|---:|
| J8 / J118 / J122 | XH | 17 | 0.95 mm | 0.90–1.00 mm | 0.87–1.08 mm | 0.188 mm |
| J120 | PH | 4 | 0.75 mm | 0.70–0.80 mm | 0.67–0.88 mm | 0.194 mm |
| J121 | VH | 3 | 1.70 mm | 1.65–1.75 mm | 1.62–1.83 mm | None at nominal |

The values above are rigid-model radial intrusions at 1.75 mm below the top surface. The XH and PH formed pins can flex. This is evidence for a seating trial. Actual insertion remains unverified. The model does not include insertion force, lead plating or elastic deformation. JST also notes that drilling method and board material influence required holes.

**Recommended disposition.** Preserve the 2 mm magnetic stack. Obtain written approval for the exact connector variants and finished holes, or change to 2 mm rated headers with matching electrical, retention and harness requirements. Confirm the 24 finished holes and 0.05 mm pitch tolerances on an unpowered coupon of the actual stack. Check seating and lead protrusion with actual parts. Do not simply widen the holes or thin this board. Either change requires another mechanical and electrical review.

[Connector tolerances](review/assembly/connector-fit.csv) · [Sampled board intersections](review/assembly/board-fit.csv)

### 2. Resolve U4 land, mask and via-fill exceptions

- The RP2350A has 60 perimeter lands measuring 0.20 × 0.875 mm on 0.40 mm pitch. Standard assembly lists 0.35 mm minimum IC pitch. The [general PCB process](https://jlcpcb.com/capabilities/Capabilities) lists 0.25 × 0.25 mm minimum SMD lands. Pitch eligibility does not resolve land-width acceptance. A 0.25 mm pad would leave 0.15 mm, under the 0.16 mm project copper rule.
- The [mask screen](review/assembly/mask-web.csv) found 56 U4 and 11 USB-C J3 gaps at 0.20 mm, the stated 2 oz mask-bridge spacing threshold. Four chamfered QFN corners measure about 0.212 mm using KiCad polygons. These have less clearance in a simple rectangular approximation. Four same-net USB power and ground pairs share a land and have a single paste aperture each. Confirm mask registration at both packages.
- **Tool T2 in the PTH drill file** labels the nine exposed-pad holes as ComponentDrill, while T1 is a separate via tool at the very same 0.30 mm diameter. A via-only selection could miss the thermal array. Require explicit epoxy fill, planarization and copper cap at the [nine listed positions](review/U4-selective-fill.csv). These coordinates use the lower-left plot origin. Confirm with a CAM preview and first-article inspection.
- The nominal 3.4 mm square exposed pad uses four 1.30 mm rounded-square stencil openings with 0.20 mm corners. Calculated paste area is 57.29% of the gross square before stencil compensation. A final stencil, voiding limit, X-ray criteria and reflow process still require approval.

Request written exceptions for the 2 oz land pattern and the identified thermal pad. If unavailable, evaluate a separately fabricated controller on a fine-pitch compatible stack or a different fabricator. A controller redesign would need isolation, return-path and system timing reviews.

### 3. Confirm mechanical and panel constraints

The [component envelope screen](review/assembly/scene.json) found zero intersecting component boxes, with C16–C17 closest at 0.45 mm. L1 projects 46.0 mm above the component surface. T1 and T2 extend 21.3 mm below that same surface, or 19.3 mm below the laminate. The modeled overall span is 67.3 mm before tolerances, standoffs, leads, wiring and installation clearance. Keep the lower cores out of a flat SMT support fixture.

**C201 needs 30 mm of body height allowance.** Its generic capacitor model is only 26 mm tall. [TDK B32654A4335J000](https://product.tdk.com/en/search/capacitor/film/snubbering_pfc/info?part_no=B32654A4335J000) lists 31.5 × 19 × 30 mm maximum dimensions and 27.5 mm lead spacing. The extra 4 mm matters for local covers. The generic Q201 body also represents a different TO-247 part. Verify the actual package and thermal interfaces.

At three sampled depths the modeled core-to-window minimum is 1.20 mm on T1/T2 and 1.15 mm on T321/T341/T361. L1 is a simplified choke. The auxiliary electrolytics and three formed TO-220 models omit lead geometry. Confirm those 15 positions against real lead sections, seating and finished drills. The fit check does not establish electrical clearance, core fit under tolerance or dielectric withstand.

[![Selective plating plan](review/assembly/plating-map.png)](review/assembly/plating-map.png)

The original Gerber set does not convey the six selective sidewalls on a dedicated layer. Pair the [drawing](review/assembly/plating-map.png) with the [edge schedule](edge-map.csv) in any later DFM review. The [edge-plating instructions](https://jlcpcb.com/help/article/pcb-design-instructions-for-edge-plating) call for an annotated diagram or separate layer and explicit order remarks. Preserve both 16 mm gaps on each long edge. Do not let panel tabs interrupt the finished spans. All 15 inner profiles are cutouts. Obtain router diameter and corner-radius confirmation for the chamfered windows.

The [Standard PCBA size range](https://jlcpcb.com/capabilities/pcb-assembly-capabilities) includes a 390 × 370 mm single board and supports edge plating. The 250 × 250 mm multi-board panel limit precludes a normal array. A 400 × 370 mm handling envelope with two 5 mm side rails is a review concept only. Check tab positions, J3 access, warpage, heavy-copper thermal balance and handling. [JLCPCB's rail guidance](https://jlcpcb.com/help/article/how-to-add-edge-rails-fiducials-for-pcb-assembly-order) recommends 1 mm fiducials with 2 mm openings. Three existing 1 mm marks have 3 mm openings and 12.5 mm minimum aperture-to-rectangular-edge distance. Confirm recognition before placement.

## Proposed division of work after engineering release

| Stage | Scope | Required review |
|---|---|---|
| Fabrication | Single Standard board, four 2 oz layers, 2 mm FR-4, ENIG, black mask, selective edge plating | Stack, winding geometry, finished holes, U4 process and support drawing |
| Top SMT | [95 BOM groups](review/assembly/SMT-BOM-HOLD.csv) and [265 positions](review/assembly/SMT-CPL-HOLD.csv) | 34 positions still need candidate codes. Review pin one, LED polarity, USB alignment, AOI, X-ray and stencil |
| Secondary assembly | [46 THT and six custom magnetic assemblies](review/assembly/secondary-assembly-HOLD.csv) | 14 THT positions lack candidate codes. Approve formed leads, fixture, soldering process, ferrite retention and insulation separately |
| Qualification | Independent inspection and engineering review | Close interlocks, sensing, magnetic limits, return paths, thermal and NASA requirement gaps |

Use the SMT-only pair together for a future split quote. The [combined BOM](review/BOM-HOLD.csv) and [combined CPL](review/CPL-HOLD.csv) cover the conventional 311 sites. Never combine the split CPL with the full BOM. Candidate codes are sourcing leads. The existing cost model assumes all 311 placements and does not price the split proposal.

## Audit trail

- The [all-track design-rule check](review/assembly/full-drc.rpt) with zone refill and schematic parity returned zero violations, unconnected pads or footprint errors. [ERC](review/erc.rpt) was clean. The [prior return-path target](review/routing.json) is still missed at 16.57 mm against less than 10 mm.
- [CAM comparison](cam.json) recovered 16 closed contours and matched 868 plated holes, two nonplated holes and 791 front paste locations. No bottom paste was present. All [630 auxiliary winding strokes](review/winding-cam.json) matched the plotted artwork. The [DFM screen](review/assembly/dfm.json) found minimum via-to-via, pad-to-pad and mixed bore edge spacings of 0.394, 0.950 and 0.325 mm respectively. Confirm mixed spacing on the selected process.
- The [regression](review/regression.json) rejected 15 injected faults and retained HOLD. Earlier system simulations still contain pulse, sensing and power-limit exceptions. See [verification scope](VERIFICATION.md). No hardware performance was demonstrated.
- Mechanical checks sampled the embedded KiCad VRML model at depths of 0.25, 1.00 and 1.75 mm. The maximum spacing between sample points on each section segment was 0.05 mm. The screen compares mesh boundaries with nominal drill circles and routed openings. It cannot certify connector compliance, mating access, enclosure fit or production tolerances.

To reproduce from the S5 directory after the [KiCad checks](VERIFICATION.md), use KiCad 10.0.6, NumPy and Matplotlib. The scene generator reads the embedded VRML dialect emitted by this version. The review archive is a compressed GLB plus the [source notice](NOTICE.md).

```sh
kicad-cli pcb export vrml --no-dnp --units mm -o board.wrl PA300ONE_S5.kicad_pcb
python tools/assembly_scene.py board.wrl
python-kicad tools/dfm_screen.py
python tools/assembly_review.py
python tools/render_assembly.py
```
