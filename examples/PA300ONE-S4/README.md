# PA300ONE S4

**Engineering hold · 16 December 2026**  
Do not order, fabricate, energize, connect mains or attach a chamber. No board, core set or load has been tested. All seven inhibits remain open. This independent research prototype has no flight or NASA qualification.

[Project](PA300ONE_S4.kicad_pro) · [Schematic](PA300ONE_S4.kicad_sch) · [PCB](PA300ONE_S4.kicad_pcb) · [Schematic PDF](review/schematic.pdf) · [Checks and reproduction](VERIFY.md) · [Engineering record](DESIGN.md) · [Cost breakdown](COST.md) · [JLCPCB estimate](JLCPCB.md)

S4 puts all three flyback windings on the main board. Each site needs a gapped ferrite assembly and insulated retention hardware. The converter inputs still enter independently through J9, J10 and J11 and share J12. No TRACO modules remain. [S2](../PA300ONE-S2) and [S3](../PA300ONE-S3) remain separate design baselines.

![Assembled engineering model from KiCad](review/angle.jpg)

## Three integrated planar transformers

| Part | Rail | Primary : secondary : bias | Secondary | Target primary inductance |
|---|---|---|---|---|
| T321 | VHOT 5.1 V | 16 : 1 : 4 | Two identical 2.3 mm paths in parallel | 300 µH |
| T341 | BIAS 15 V | 16 : 3 : 4 | Two turns on B.Cu and one on In2.Cu in series | 300 µH |
| T361 | P_12V 12 V | 18 : 3 : 4 | Two turns on B.Cu and one on In2.Cu in series | 300 µH |

![Footprint copper plotted from the saved board](review/layers/planars.png)

[Editable footprints](Aux.pretty) · [Printed winding paths](magnetics/planars.csv) · [Measured CAD geometry](magnetics/planars.json) · [Gerber comparison](review/winding-cam.json)

## Routing

The bridge and pulse areas now have dedicated ground regions. VHOT, P_12V, enable, shot request and head signals use outer-layer corridors where they previously cut through pours. The auxiliary return passes below T2. Its perimeter route leaves the window free. The existing six plated edge spans and 182 designated fence vias remain.

| Check | S3 | S4 |
|---|---:|---:|
| Board envelope | 390 × 350 mm | 390 × 370 mm |
| Area reduction relative to S2 | 31.21% | 27.28% |
| Segments entering a different net's drawn pour, inner layers | 41 | 0 |
| Same test, all four layers | 423 | 0 |
| Uncovered control length across three priority nets | 20.49 mm | 16.57 mm |
| Unexplained portion on those nets | 0 mm | 0 mm |

All 1,735 routed segments and 668 copper footprint segments clear unrelated pour polygons on their own layer, including the local pour clearance. Vias and pads still require clearance holes. The separate target of less than 10 mm with no primary ground beneath the three control nets remains open. Longer auxiliary switching loops, the larger outline and the added fabrication steps are real tradeoffs.

![All copper layers from KiCad](review/layers/stack.png)

[Top](review/top.jpg) · [Underside](review/bottom.jpg) · [Layer plots](review/layers) · [Return coverage](review/coverage.csv) · [Full stroke test](review/planecheck.json)

## Release decision

- [ERC](review/erc.rpt), [DRC with schematic parity](review/drc.rpt) and unconnected counts are zero. [Assembly reconciliation](review/summary.json) covers 363 footprints and 978 schematic pins. The checked [CAM archive](review/CAM-HOLD.zip) is for inspection only.
- The estimated installed auxiliary subtotal is $80.62 at the carried $8.50 per core kit allowance. At five cards, S4 needs kits at or below about $6.81 each to beat S3 and $6.68 each to reach the $75 auxiliary target, assuming no added charges. No supplier has quoted this design.
- The 115–125 V DC study retains the original 300 W ceiling. Ignition, sustained transfer, protected operation and duration remain unverified. Five simulated open-load cases fall below 6 kV. See [test limits](DESIGN.md), [failed cases](review/regression.json) and the [source requirements matrix](../PA300ONE-S3/REQUIREMENTS.md).
- J7, R31–R34, R201 and R211 remain DNP. The U4 fine-pitch process exception, T2 secondary construction, full insulation design, component sourcing, thermal limits and fault interruption all remain open.
