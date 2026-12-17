# PlasmaBridge R3 · Planar output inductor and catalog ferrite

R3 uses three TDK part numbers across L1 and all five transformers. The new [Planar Studio winding](L1/README.md) sits on a separate stack of PCBs so the 390 × 370 mm main board keeps its four 2 oz copper layers, 2.0 mm thickness, green mask, unplated edges and existing transformer windings. The ferrite requires no machining. Four transformers still need fixed spacers, and T2 needs an external high-voltage secondary.

> [!CAUTION]
> **Engineering hold. Do not order, fabricate, assemble, program or energize.** R3 is an unbuilt design study. The model still exceeds 300 W in 112 of 324 high-bank cases. Magnetic, thermal, insulation and mechanical performance remain unverified.

[Review ZIP](https://github.com/jonahsaunders/planar-studio/raw/refs/heads/plasmabridge-r3-magnetics/examples/PlasmaBridge-R3-HOLD.zip) · [KiCad project](PlasmaBridge_R3.kicad_pro) · [Board](PlasmaBridge_R3.kicad_pcb) · [Schematic](PlasmaBridge_R3.kicad_sch) · [L1 PCB](L1/PB3_L1.kicad_pcb) · [Priced BOM](BOM/priced-BOM-HOLD.csv)

[![PlasmaBridge R3, with the stacked planar inductor near the right edge and five pairs of ferrite E cores](review/assembly.png)](review/assembly.png)

[Top](review/top.png) · [Bottom](review/bottom.png) · [L1 close-up](review/L1-stack.png) · [L1 winding face](review/L1-face.png) · [Core and spacer dimensions](magnetics/README.md)

## Five-board budget

The **$2,382.54 subtotal** includes the core halves and the new winding boards. A finished five-board price still needs [ten magnetic parts and services quoted](BOM/unquoted-HOLD.csv). The conventional estimate alone exceeds the $1,000 goal.

| Cost for five | USD | Basis |
| --- | ---: | --- |
| Conventional parts | 991.78 | 92 price groups covering 311 placements per board |
| Main boards with assembly rails | 502.27 | R2 JLCPCB panel estimate |
| Conventional assembly and general QA | 378.30 | R2 service model, including $120 for QA |
| Ferrite | 368.00 | 60 individual halves at Mouser US volume prices |
| L1 winding PCBs | 142.18 | [JLCPCB calculator breakdown](BOM/winding-fab.csv), 120 required plus 5 spare |
| **Subtotal before open quotes** | **2,382.54** | **$476.51 per board**, calculated before rounding |
| With optional conventional stock reserve | 2,561.78 | Adds $179.24 before open quotes |

The [line-item BOM](BOM/priced-BOM-HOLD.csv) carries each source and quantity. Blank RFQ cells are unknown. Sum the unrounded Lot_USD column once. Conventional values come from the [December 16 R2 study](https://github.com/jonahsaunders/planar-studio/tree/061f9702609be0f560750dc9caf98eb1c8011e76/examples/plasmabridge-study) and include its purchasing assumptions and unresolved estimates. The new ferrite and winding PCB prices are December 17, 2026 snapshots in USD. No supplier has accepted these files. Freight, taxes, duties and design changes are excluded.

R2 budgeted $3,163.38 including fitted magnetic assemblies. R3 has approximately **$780.85 for all ten open lines combined** before reaching that earlier estimate. For L1 alone, the $191.08 in cores and PCBs leaves **$70.87 across all five units** against the prior $261.95 allowance. That must cover five stacks, 115 series joints, insulating sheets, leads and associated fitting and testing. There is no demonstrated saving yet.

## Ferrite purchase basis

Each reference uses **two identical E halves**. The MPN in the schematic and board identifies one core half. The [Mouser price table](BOM/core-prices.csv) lists stock, tiers and datasheet links. Confirm pack units and the paired inductance factor with the distributor.

| References | TDK part number | Pieces for five | USD each | USD for five |
| --- | --- | ---: | ---: | ---: |
| T1, T2 | [B66297G0000X187](https://www.mouser.com/c/?q=B66297G0000X187) | 20 | 11.47 | 229.40 |
| T321, T341, T361 | [B66291G0000X187](https://www.mouser.com/c/?q=B66291G0000X187) | 30 | 2.99 | 89.70 |
| L1 | [B66335Q0250K187](https://www.mouser.com/c/?q=B66335Q0250K187) | 10 | 4.89 | 48.90 |

[Population by reference](BOM/population.csv) · [Native schematic export](review/schematic.csv) · [Secondary operations](BOM/secondary-assembly-HOLD.csv) · [SMT BOM](BOM/SMT-BOM-HOLD.csv) · [Placements](BOM/SMT-CPL-HOLD.csv) · [Unresolved SMT](BOM/quotes-SMT.csv) · [Do not fit](BOM/do-not-fit.csv) · [Cost summary](BOM/cost-summary.json)

## What passed and what remains open

KiCad 10.0.6 reports zero violations and zero unconnected pads on both boards. The main schematic has zero ERC messages and the main PCB passed schematic parity. The [geometry check](review/checks.json) compares 2,470 main-board tracks and vias, 1,041 pads, 668 footprint copper items, outline geometry and saved zones against R2. All match. The 3D models are nominal envelopes. They omit mounting hardware, detailed insulation, the T2 secondary and the internal gap structure of the E55.

| Averaged transfer screen | High-bank cases above 300 W | Highest cycle average | Low-bank cases above 300 W |
| --- | ---: | ---: | ---: |
| R2 replay | 112/324 | 695.71 W | 0/324 |
| R3 nominal | 112/324 | 698.12 W | 0/324 |
| R3 low inductance sensitivity | 116/324 | 736.97 W | 0/324 |

The [replay](review/transfer-screen.csv) changes L1 inductance and resistance and scales the inherited series inductance by the T2 estimate. It cannot qualify saturation, leakage, transients, control stability or high-voltage isolation. L1 resistance is estimated at 0.489 Ω cold before its joints, above the 0.400 Ω simulation assumption. The supplier must confirm stack assembly and actual materials. A qualified engineering review must resolve the overshoot and confirm inductance under bias, heating, dielectric strength, creepage, clearance and retention.

All [R2 holds](https://github.com/jonahsaunders/planar-studio/tree/061f9702609be0f560750dc9caf98eb1c8011e76/examples/PlasmaBridge-R2#engineering-hold) continue, including the dielectric stack, U4 selective via fill, chassis bonding, open sourcing positions, harness checks, sense-rail excursions and pulse shortfalls. No main-board fabrication package is released for R3.

## Inspect or reproduce

Extract the whole review ZIP and open the project in KiCad 10 with its standard 3D libraries, or use the [Backplane configuration](.backplane.json). The custom magnetic models are local to the project. The ZIP is sufficient for inspecting the design. Rebuilding requires the rest of the repository at this revision.

[Main DRC and parity](review/drc.txt) · [ERC](review/erc.txt) · [L1 DRC](review/L1-drc.txt) · [Rebuild and verification](source/README.md) · [Notices](NOTICE.md) · [License](LICENSE)
