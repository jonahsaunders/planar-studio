# PlasmaBridge R4 · Wound output inductor

R4 removes the 24-board planar inductor and restores the original 2.2 mH output choke terminals. The same board now accepts a second lead pattern for a finished [Renco RL-1256-6-2200](https://www.digikey.com/en/products/detail/renco-electronics-inc/RL-1256-6-2200/22599392). The five planar transformer windings and their [R3 stock ferrite choices](magnetics/README.md) stay in place.

> [!CAUTION]
> **Engineering hold. No release for fabrication, assembly or power.** This is an unbuilt design. The transfer model still exceeds 300 W in 112 of 324 high-bank cases. Neither inductor has been validated in this converter.

[Review ZIP](https://github.com/jonahsaunders/planar-studio/raw/refs/heads/plasmabridge-r4-wound/examples/PlasmaBridge-R4-HOLD.zip) · [Winding plan and buying guide](L1/README.md) · [L1 line items](BOM/L1-choices.csv) · [KiCad project](PlasmaBridge_R4.kicad_pro) · [PCB](PlasmaBridge_R4.kicad_pcb) · [Schematic](PlasmaBridge_R4.kicad_sch)

| Hand-wound L1 on original 46 mm terminals | Finished Renco on new 35.56 mm terminals |
| --- | --- |
| [![Hand-wound E55 option](review/hand.png)](review/hand.png) | [![Renco option](review/Renco.png)](review/Renco.png) |

For a five-unit prototype, the Renco is the first candidate to evaluate. It adds **$1.30 per board** in priced materials compared with winding by hand. It eliminates the personal winding time, separate core assembly and bobbin carrier. It still requires mechanical support and electrical qualification.

## Five-unit cost comparison

USD planning prices reviewed December 17, 2026. The hand-wound option includes a whole 199 ft spool. Prices exclude unresolved items, freight, duties and tax.

| Choice | L1 each | Five L1s | Five board estimate | What is included |
| --- | ---: | ---: | ---: | --- |
| [R2 original](https://github.com/jonahsaunders/planar-studio/blob/061f9702609be0f560750dc9caf98eb1c8011e76/examples/plasmabridge-study/parts.csv) | $52.39 | $261.95 | $3,163.38 | Fitted magnetic allowances, no actual L1 MPN |
| [R3 planar](https://github.com/jonahsaunders/planar-studio/tree/4cce19ad37810c618f7f68962d906bebc2989b4a/examples/PlasmaBridge-R3) | $38.22 | $191.08 | $2,382.54 | Ferrite and PCBs before stack assembly |
| [R4 hand-wound BOM](BOM/priced-hand-HOLD.csv) | $23.95 | $119.75 | $2,311.21 | Two E55DG halves, former and wire per inductor |
| [R4 Renco BOM](BOM/priced-Renco-HOLD.csv) | $25.25 | $126.25 | $2,317.71 | Finished inductors, before installation |

These are alternative budgets. **Do not add the two R4 BOMs together.** R4 shares $2,191.46 of estimated board, conventional components, assembly, QA and transformer ferrite costs. These include the previous panel allowance pending a new quote for the modified drill pattern. Conventional part and service assumptions carry forward from R2. Sum the unrounded Lot_USD column once. Blank RFQ cells are unknown. R2's fitted allowances prevent a direct comparison of finished costs.

Both R4 versions need transformer spacers, T2's separate high-voltage secondary, retention and test. The hand version also needs wire insulation accessories, termination and winding labor. The 46 mm pads take flying leads. The 14-pin TDK bobbin needs an insulating support above the board. The Renco version needs a rated insulated mount through or around the 220 g part. Neither mounting system has been released.

[Hand population](BOM/hand-population.csv) · [Renco population](BOM/Renco-population.csv) · [Cost summary](BOM/cost-summary.json) · [Transformer core prices](BOM/transformer-core-prices.csv) · [SMT BOM](BOM/SMT-BOM-HOLD.csv) · [SMT positions](BOM/SMT-CPL-HOLD.csv) · [Open SMT sourcing](BOM/quotes-SMT.csv) · [Do not fit](BOM/do-not-fit.csv)

## CAD and performance

The hand-wound version is the schematic default. Its MPN identifies a single core half and the quantity is two. For the alternate, use the Renco BOM to replace the complete L1 line. In KiCad's L1 footprint properties under 3D Models, switch visibility from L1_hand.wrl to L1_Renco.wrl to see the alternative. Both are simplified project-local envelopes. The Renco center hole and lead fit require sample verification.

The main board remains 390 × 370 × 2.0 mm, four nominal 2 oz copper layers, green mask and unplated edges. Only the RECT_P and OUT_P routing at L1 changed. Two new plated holes and a center nonplated hole supplement the original terminals. The [comparison](review/checks.json) verifies all original pads, transformer copper artwork, routed board profile and zone outlines against R3. Both DRC runs and the ERC have zero reported violations.

| Averaged model | L1 | Cold resistance input | Peak high-bank cycle average |
| --- | ---: | ---: | ---: |
| R2 | 2.200 mH | 0.400 Ω assumed | 695.71 W |
| R3 | 2.304 mH | 0.489 Ω estimated | 698.12 W |
| R4 hand | 2.209 mH | 0.229 Ω estimated | 698.02 W |
| R4 Renco | 2.200 mH | 0.270 Ω catalog maximum | 698.01 W |

[Model results](review/transfer-screen.csv) cover 324 cases per bank per scenario. The averaged model omits switching ripple, self-resonance, saturation, core losses and insulation. Lower DCR does not resolve the power overshoot. The [earlier electrical and fabrication holds](https://github.com/jonahsaunders/planar-studio/tree/061f9702609be0f560750dc9caf98eb1c8011e76/examples/PlasmaBridge-R2#engineering-hold) still apply, including U4 selective via treatment, stack-up, chassis bonding, missing supplier approvals, pulse shortfalls and sense-rail excursions.

[![R4 board with the hand-wound candidate](review/assembly.png)](review/assembly.png)

[Saved DRC](review/drc-saved.txt) · [Refilled DRC and parity](review/drc.txt) · [ERC](review/erc.txt) · [Schematic BOM](review/schematic.csv) · [Rebuild](source/README.md) · [Notices](NOTICE.md) · [License](LICENSE)
