# PA300ONE S6

**Engineering hold. Do not fabricate, assemble or energize.** S6 continues [S5](../PA300ONE-S5) as a separate KiCad 10 project. S2 through S5 stay intact. The design boundary remains an independent 120 ± 5 V DC input. Keep J7, R31–R34, R201 and R211 unpopulated. No mains connection is approved.

[Project](PA300ONE_S6.kicad_pro) · [Board](PA300ONE_S6.kicad_pcb) · [Schematic PDF](review/schematic.pdf) · [Component decisions](COMPONENTS.md) · [Verification](VERIFICATION.md) · [Source notices](NOTICE.md)

![S6 assembled, viewed from the component side](review/assembly/S6-assembled.jpg)

[Top](review/assembly/S6-top.jpg) · [Reverse perspective](review/assembly/S6-reverse.jpg) · [Bottom](review/assembly/S6-bottom.jpg) · [3D model with notices](review/assembly/PA300ONE-S6.zip) · [Copper layers](review/layers/stack.png)

## Changes from S5

| Measure | S5 | S6 |
|---|---:|---:|
| SMT placements | 265 | 286 |
| Through-hole placements | 46 | 25 |
| SMT share of 311 regular placements | 85.2% | 92.0% |
| Vias | 668 | 698 |
| Plated holes including vias | 868 | 854 |
| Front paste flashes | 791 | 837 |
| Total length without ground on either inner layer for three priority nets | 16.57 mm | 7.89 mm |

All eight remaining populated axial resistors, twelve auxiliary electrolytics and J120 move to front-side SMT. The five high-energy film capacitors retain their existing footprints because equivalent SMT ratings remain unverified. The four remaining wire headers and eight power MOSFETs retain their footprints after [mechanical and electrical review](COMPONENTS.md). The 390 × 370 mm outline, 2 mm four-layer stack, six custom magnetics and all 1,004 pin-to-net assignments are preserved.

## Routing results

The second pass moves PERMIT to the front, routes EXT_EN over a ground corridor, reduces the rear runs of STOP_OK and EXT_OK and tightens auxiliary capacitor connections. The three priority traces now meet the project review target of less than 10 mm total without reference coverage. That geometric target does not establish EMI, thermal performance or NASA compliance.

![Filled ground near the guard area and full priority signal gaps](review/returns.png)

PERMIT gets continuous adjacent ground and loses four vias. Its total trace length increases by 27.35 mm. The [routing audit](VERIFICATION.md) identifies remaining openings and quantifies the tradeoff.

![Front and rear trace routes over ground for PERMIT](review/permit.png)

## Release status

The CAD and exported manufacturing checks passed for the recorded revision. The [assembly review](review/assembly) contains engineering lists and models only. The four remaining headers, U4 assembly process, edge plating, power component limits, thermal design and sourcing need review. The prior [NASA requirements](../PA300ONE-S3/REQUIREMENTS.md) and [electrical qualification gaps](../PA300ONE-S4/DESIGN.md) remain open. No vendor order or production archive is included.
