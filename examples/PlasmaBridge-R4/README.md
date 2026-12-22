# PlasmaBridge R4 · R4Q converter and R4R limiter review

**[Manufacturing path](manufacturing/README.md)** · Start with a written feasibility decision on the isolated [C01 process coupon](manufacturing/C01/checks.json) and a separate [five-converter budget request](manufacturing/BUDGET-REQUEST.txt). Both are quotation studies. No production board has been released.

**[Start with R4Q](R4Q/README.md)** · [Open work](READINESS.md) · [Tracker #38](https://github.com/jonahsaunders/planar-studio/issues/38) · [Backplane](BACKPLANE.md) · [Reproduce checks](source/README.md)

> [!CAUTION]
> **Engineering hold.** No order, fabrication, assembly, USB or mains connection, programming or power. Leave J7, R31–R34, R201 and R211 empty. Keep J123 and J124 unterminated. The fit boards are also on hold.

**[Issue 39 · R4R limiter](R4R/README.md)** adds a separate KiCad board and tests the [previous ideal result](R4Q/transfer/README.md) with switch capacitance. The forced cold transfer still exceeds 300 W in 216 of 648 cases. The [new protection study](R4R/review/summary.csv) blocks a full-preload start and tests an earlier trip. Independent sensing and interruption remain external assumptions. R4Q retains the three load-side discharge paths, all inhibits and six unresolved short-circuit cases.

R4N adds D209 to the output network. Review [the board change](R4N/README.md) and [offline load transitions](R4N/review/index.html?raw=true) for issues 39–41. The assembly image, fit study and quote history below cover the previous R4M.

R4M is the preceding 390 × 370 mm converter study. It adds two local fiducials near U4, a lot marking area, connector markings and inspection aids to the R4P design. The four copper layers, five planar transformer positions and finished Renco choke remain. There is no validated protection system, approved load or measured hardware performance.

[![PlasmaBridge R4M with five planar transformers, the Renco choke and the split capacitor bank](R4M/review/assembly.png)](R4M/README.md#3d-view)

[Download the R4M 3D model for KiCad 10](R4M/review/PlasmaBridge-R4M-3D-HOLD.zip?raw=true) · [Controller detail](R4M/review/registration.png)

## Get the project

Keep this entire directory together. For a small checkout from the repository, run the following in a new working directory.

```sh
git clone --depth 1 --filter=blob:none --sparse --branch plasma-r4m-protection-review https://github.com/jonahsaunders/planar-studio.git
cd planar-studio
git sparse-checkout set examples/PlasmaBridge-R4
```

Select the **R4Q subdirectory** for the converter or **R4R** for the issue 39 limiter in KiStack Backplane. Each contains its own KiCad 10 project. Opening the parent selects the original R4. Keep parent libraries available. A full checkout is needed to regenerate the earlier studies.

| Task | Start here |
| --- | --- |
| Inspect the inhibited converter | [Project](R4Q/PlasmaBridge_R4Q.kicad_pro) · [Schematic](R4Q/PlasmaBridge_R4Q.kicad_sch) · [PCB](R4Q/PlasmaBridge_R4Q.kicad_pcb) · [Native results](R4Q/review/summary.json) |
| Understand the OSCAR reference | [Ground use and data format](R4M/oscar/README.md) · [Offline HTML](R4M/review/index.html?raw=true) · [Synthetic CSV](R4M/oscar/synthetic.csv) |
| Compare mechanical fit | [Separate ten-position board](R4M/fit/README.md) · [Inspection record](R4M/review/fit-trace.csv) |
| Review R4M sourcing and cost | [Purchasing scope](PURCHASE.md) · [Supplier brief](RFQ.md) · [PartFinder input](R4M/review/R4M-partfinder-HOLD.csv) |
| Check release blockers | [Readiness](READINESS.md) · [Engineering evidence](R4P/review/evidence.csv) · [Interface questions](R4M/oscar/interface-review.csv) · [Factory questions](R4M/review/factory-review.csv) |

## Previous full-board candidate · R4M

R4M preserves the R4P electrical design. The positive path stops at J123 on `OUT_P`. J124 and J5 share the separate `LOAD_P` node. J6 shares the return, so the gap provides no galvanic isolation. The comparison that brought all 108 simulated cases below 300 W assumed external intervention within 4 µs. That equipment is absent. The modeled sense input alone can take 4.80 µs in a separate test. See [what the studies establish](READINESS.md#r4m-decision).

The NASA OSCAR reference supports review of recorded ground data. The viewer can compare an event with one heater command, pressure, four temperatures and an optional voltage/current pair. It cannot control a heater or establish compatibility with NASA hardware.

## Unpowered fit study

Use the [R4Q fit-only project](R4Q/fit/R4Q-Fit-Only-HOLD.kicad_pro) for the latest isolated mechanical review. It has 126 front paste openings and none on the rear. Reject the full converter's native FIT-HOLD paste export, which retains 919 front openings. See [fit comparisons](PROTOTYPE.md).

## R4M five-board quote package

Five boards are the smallest of four independent inquiry sizes. The [volume inquiry](R4M/review/tier-inquiry.csv) covers 5, 25, 100 and 1,000 boards. Each tier has 102 component groups and 11 additional charges. No tier has a confirmed price. The [five-board form](R4M/review/vendor-response.csv) is an alternative for a single scenario.

## Backplane review

Open [R4Q](R4Q/) and confirm the [configuration](R4Q/.backplane.json) points to `PlasmaBridge_R4Q`. Compare the [saved ERC](R4Q/review/erc.json), [DRC](R4Q/review/drc.json) and [refill with parity](R4Q/review/drc-refill.json). The earlier R4N replay only covers that design.

## Revision guide

| Project | What changed | Main evidence |
| --- | --- | --- |
| [R4R](R4R/README.md) | Separate transfer limiter, cold entry and independent trip budget | [Circuit](R4R/review/limiter.pdf) · [Cases](R4R/review/summary.csv) |
| [R4Q](R4Q/README.md) | Load-side bleed, pre-fault power, synchronized shutdown and isolated fit | [Power](R4Q/review/power-summary.csv) · [Stop tests](R4Q/review/stop-summary.csv) |
| [R4N](R4N/README.md) | Second charging diode and independent fault comparisons | [Terminal stop cases](R4N/review/tail.csv) |
| [R4M](R4M/README.md) | Registration and inspection, separate full-size fit study, offline OSCAR review and lot comparisons | [Factory questions](R4M/review/factory-review.csv) |
| [R4P](R4P/README.md) | Split positive path, return diodes and sensing changes | [Interruption comparison](R4P/review/shutdown-cases.csv) |
| [R4D](R4D/README.md) | Damped capacitor bank with separate bleed paths | [Preloaded interruption](R4D/review/interruption.csv) |
| [R4S](R4S/README.md) | Input filters and contact review | [Sense replay](R4S/review/sense-summary.csv) |
| [R4G](R4G/README.md) | Two guard decisions with remaining common inputs | [Guard fault cases](R4G/review/guard-faults.csv) |
| [Original R4](PlasmaBridge_R4.kicad_pro) | Finished Renco L1, earlier guard, bank, fitting and purchasing studies | [Original report](review/backplane/index.html?raw=true) · [Bank study](BANK-STUDY.md) |

## Hardware baseline

The [original R4 ZIP](https://github.com/jonahsaunders/planar-studio/raw/refs/heads/main/examples/PlasmaBridge-R4-HOLD.zip) predates R4M. The [original board](PlasmaBridge_R4.kicad_pcb), [schematic](PlasmaBridge_R4.kicad_sch), [L1 selection](L1/README.md), [transformer study](magnetics/README.md) and figures below document that baseline.

[![Original R4 with the finished Renco choke at right](review/assembly.png)](review/assembly.png)

## Five-board planning budget

<details>
<summary>Original R4 only · archived five-board estimate</summary>

The USD 2,317.71 subtotal (USD 463.54 per board) covers the original design and excludes open costs. The R4M population and manufacturing scope have changed. Do not use this estimate for R4M.

<!-- R4-BUDGET:START -->

**$2,317.71 for five boards · $463.54 per board before open quotes.** The December 16–17, 2026 estimate combines the earlier JLCPCB panel price with separate parts, labor and test estimates. Six costs remain open, so the turnkey price is still unknown.

[Priced BOM](BOM/priced-Renco-HOLD.csv) · [Open quotes](BOM/unquoted-HOLD.csv) · [Sourcing gaps](BOM/supplier-review.csv) · [Calculation](source/budget.py) · [Manufacturing tracker](https://github.com/jonahsaunders/planar-studio/issues/44)

| Cost | Five boards (USD) | Per board (USD) | Basis |
| --- | ---: | ---: | --- |
| PCB fabrication | 502.27 | 100.45 | [JLCPCB R2 panel estimate](https://github.com/jonahsaunders/planar-studio/blob/061f9702609be0f560750dc9caf98eb1c8011e76/examples/PlasmaBridge-R2/review/jlcpcb-quote.csv) with two handling rails per board |
| Surface-mount parts | 467.70 | 93.54 | 290 placements per board in 83 groups |
| Through-hole parts | 524.08 | 104.82 | 21 placements per board in 9 groups |
| Top-side processing | 250.46 | 50.09 | [Standard service estimate](https://github.com/jonahsaunders/planar-studio/blob/061f9702609be0f560750dc9caf98eb1c8011e76/examples/PlasmaBridge-R2/review/assembly-estimate.json) including setup, feeders and X-ray |
| Through-hole labor | 7.84 | 1.57 | One $3.58 setup plus 260 joints at $0.0164 |
| L1 finished choke | 126.25 | 25.25 | 5 × $25.25 from [DigiKey](https://www.digikey.com/en/products/detail/renco-electronics-inc/RL-1256-6-2200/22599392) |
| T1 and T2 ferrite | 229.40 | 45.88 | 20 halves × $11.47 from [Mouser](https://www.mouser.com/en/c/passive-components/ferrites/ferrite-cores-accessories/?accessory+type=EILP+102+Core+Set) |
| T321, T341 and T361 ferrite | 89.70 | 17.94 | 30 halves × $2.99 from [Mouser](https://www.mouser.com/en/c/passive-components/emi-filters-emi-suppression/ferrites/ferrite-cores-accessories/?series=ELP43%2F10%2F28) |
| QA and auxiliary test | 120.00 | 24.00 | [Project allowance](https://github.com/jonahsaunders/planar-studio/blob/061f9702609be0f560750dc9caf98eb1c8011e76/examples/PA300ONE-S4/tools/cost_breakdown.py) of $18 + $6 per board |
| **Priced subtotal** | **2,317.71** | **463.54** | **Excludes open quotes** |

**Largest costs.** Five sets of 311 components cost $991.78. D3–D7 and D201 account for $204.27, and Q201 adds $143.93. Panels and top-side processing together cost $752.73. Those amounts are already in the table. Totals use unrounded values, so displayed rows can differ by a cent.

**Still to quote.** Five boards need 10 S100, 5 S130 and 5 S175 spacers, 5 insulated T2 secondary assemblies, retention and fitting for 30 magnetic assemblies, and one lot of magnetic and high-voltage qualification. Shipping, tax, duties, enclosure, protection equipment, instrumentation and the reactor are also outside this subtotal.

<details>
<summary>PCB fabrication, assembly and testing fees</summary>

The [R2 fee record](https://github.com/jonahsaunders/planar-studio/blob/061f9702609be0f560750dc9caf98eb1c8011e76/examples/PlasmaBridge-R2/review/jlcpcb-fees.csv) covers green, unplated 390 × 370 mm boards, 2.0 mm FR-4, four 2 oz copper layers, ENIG and filled and capped vias. Two 5 mm rails increase each panel to 390 × 380 mm. The rail difference comes from the two calculator totals. R4 needs a new quote for its changed drills and selective via treatment.

| Fabrication charge | Five boards (USD) |
| --- | ---: |
| Board | 112.30 |
| Engineering | 66.00 |
| Large size | 71.40 |
| Edge plating | 0.00 |
| Color | 0.00 |
| ENIG surface finish | 33.30 |
| Outer copper | 80.90 |
| Inner copper | 86.79 |
| Epoxy filling and capping | 34.44 |
| Via plating method | 5.10 |
| Confirm production file | 1.05 |
| Bare boards | 491.28 |
| Difference with rails | 10.99 |
| **Panels with rails** | **502.27** |

| Top-side processing | Calculation | Lot USD |
| --- | --- | ---: |
| Setup | Once | 25.56 |
| Stencil | Once | 8.21 |
| Fixtures | 2 × $8.21 | 16.42 |
| Large panel fee | Once for the lot | 57.46 |
| Feeder loads | 83 × $1.53 | 126.99 |
| Estimated joints | 862 × 5 × $0.0016 | 6.90 |
| U4 X-ray | 5 × $1.64 | 8.20 |
| Packing | USD 0.50 + 7,410 cm² × 0.00003 | 0.72 |
| **Top-side total** | Excludes components and hand soldering | **250.46** |

The [assembly model](https://github.com/jonahsaunders/planar-studio/blob/061f9702609be0f560750dc9caf98eb1c8011e76/examples/PlasmaBridge-R2/tools/quote_check.py) uses [JLCPCB service rates](https://jlcpcb.com/help/article/pcb-assembly-price). The large-panel charge would add $229.84 if billed per panel instead of once. The 52 through-hole joints per board exclude special lead forming and magnetic installation. The $120 QA allowance covers general and auxiliary checks only.

</details>

<details>
<summary>L1 and all five transformers by manufacturer part number</summary>

| References | Manufacturer part | Per PCB | Buy for five | Unit USD | Lot USD |
| --- | --- | ---: | ---: | ---: | ---: |
| L1 | [Renco RL-1256-6-2200](https://www.digikey.com/en/products/detail/renco-electronics-inc/RL-1256-6-2200/22599392) | 1 | 5 | 25.25 | 126.25 |
| T1 T2 | [TDK B66297G0000X187](https://www.mouser.com/en/c/passive-components/ferrites/ferrite-cores-accessories/?accessory+type=EILP+102+Core+Set) | 4 | 20 | 11.47 | 229.40 |
| T321 T341 T361 | [TDK B66291G0000X187](https://www.mouser.com/en/c/passive-components/emi-filters-emi-suppression/ferrites/ferrite-cores-accessories/?series=ELP43%2F10%2F28) | 6 | 30 | 2.99 | 89.70 |
| **Priced magnetic parts** |  |  |  |  | **445.35** |

L1 is a complete DigiKey 5594-RL-1256-6-2200-ND choke. Each transformer uses two E halves. The [Mouser snapshot](BOM/transformer-core-prices.csv) uses the 10-piece and 25-piece price tiers. PCB fabrication includes the printed windings. The [transformer study](magnetics/README.md) describes the spacers and external T2 winding still required.

</details>

<details>
<summary>Price sources, minimum orders and the 3% allowance</summary>

The [historical price ledger](https://github.com/jonahsaunders/planar-studio/blob/061f9702609be0f560750dc9caf98eb1c8011e76/examples/plasmabridge-study/parts.csv) and [cost model](https://github.com/jonahsaunders/planar-studio/blob/061f9702609be0f560750dc9caf98eb1c8011e76/examples/plasmabridge-study/model.py) provide the unit prices, minimums and order multiples. The table below groups the same $991.78 of components by pricing method.

| Price source | Groups | Parts per board | Lot USD |
| --- | ---: | ---: | ---: |
| Catalog, listed | 54 | 209 | 435.31 |
| Catalog, short | 2 | 4 | 153.87 |
| Catalog, preorder | 13 | 37 | 159.61 |
| Distributor tiers | 6 | 11 | 72.61 |
| Earlier allowances | 17 | 50 | 170.39 |

- **Need** is the installed quantity for five boards. **Buy** applies the saved order minimum or pack multiple. Listed, short and preorder refer to the [S4 catalog snapshot](https://github.com/jonahsaunders/planar-studio/blob/061f9702609be0f560750dc9caf98eb1c8011e76/examples/PA300ONE-S4/tools/jlcpcb_cost.py). Catalog and distributor costs use the greater of Buy and 103% of Need, multiplied by the unit price. Actual checkout rounding may differ.
- **Distributor prices** use [four saved connector tiers](https://github.com/jonahsaunders/planar-studio/blob/061f9702609be0f560750dc9caf98eb1c8011e76/examples/PlasmaBridge-R2/tools/prices.csv), [J120 from LCSC](https://www.lcsc.com/product-detail/C160354.html) and [Panasonic capacitors from DigiKey](https://www.digikey.com/en/products/detail/panasonic-industry/EEH-ZU1E471P/14114075).
- **Allowance** or **older spec** means a [previous estimate](https://github.com/jonahsaunders/planar-studio/blob/061f9702609be0f560750dc9caf98eb1c8011e76/examples/PA300ONE-S4/review/cost-ledger.csv) was used. The formula is Need × (unit price × 1.03 + $0.12). A dash in Buy indicates no confirmed purchasing quantity. R367 lacks a final part number.
- **Example.** Thirty C6D10170H diodes at $6.6108 each cost 30 × 1.03 × $6.6108 = $204.27. The earlier allowance for C35 and C36 gives 10 × ($5.60 × 1.03 + $0.12) = $58.88.

An optional sourcing reserve of USD 179.24 brings the subtotal to **USD 2,496.95** before open quotes. It covers positive differences against earlier allowances for short or preorder lines. The [21 placements without assembly codes](BOM/supplier-review.csv) already have estimated prices. Seven do-not-fit positions and 57 interface, test and mechanical features carry no separate component price.

</details>

<details>
<summary>Through-hole parts · 9 groups · USD 524.08 for five</summary>

| References | Part or specification | Per PCB | Need | Buy | Unit USD | Lot USD | Basis / code |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| D3 D4 D5 D6 D7 D201 | C6D10170H | 6 | 30 | 30 | 6.6108 | 204.27 | Listed C20427275 |
| Q201 | IPW65R019C7 | 1 | 5 | 5 | 27.9469 | 143.93 | Short C537484 |
| C35 C36 | B32774P6225J000 · 2u2 630V | 2 | 10 | — | 5.6 | 58.88 | Allowance |
| Q1 Q2 Q3 Q4 | IRFP4868PBF | 4 | 20 | 20 | 1.9403 | 39.97 | Listed C415700 |
| Q321 Q341 Q361 | STP6N60M2 · 600V NMOS | 3 | 15 | 15 | 1.6227 | 25.07 | Preorder C501046 |
| D8 | 30KPA350A | 1 | 5 | 5 | 4.8099 | 24.77 | Preorder C3709880 |
| C201 | B32654A4335J000 · 3u3 400V | 1 | 5 | 8 | 1.2210 | 9.77 | Preorder C3796857 |
| U115 | VO617A-3X016 | 1 | 5 | 34 | 0.2563 | 8.71 | Preorder C17252083 |
| C4 C8 | B32652A3105J000 · 1u 250V | 2 | 10 | 25 | 0.3481 | 8.70 | Preorder C3802366 |

</details>

<details>
<summary>Surface-mount parts · 83 groups · USD 467.70 for five</summary>

| References | Part or specification | Per PCB | Need | Buy | Unit USD | Lot USD | Basis / code |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| C324 C325 C344 C345 C364 C365 | EEH-ZU1E471P · 470u 25V | 6 | 30 | 30 | 1.996 | 61.68 | DigiKey |
| U107 | ISO7840FDWWR | 1 | 5 | 5 | 8.8329 | 45.49 | Listed C2863858 |
| R41 R42 R43 R44 R45 R46 R203 R204 | HVC4020V3303FET · 330k | 8 | 40 | — | 0.42 | 22.10 | Older spec |
| U3 U201 | ISO6740FDWR | 2 | 10 | 10 | 2.0641 | 21.26 | Listed C5216422 |
| D324 D344 D364 | SK1010C · 10A 100V | 3 | 15 | — | 1.25 | 21.11 | Allowance C65020 |
| U1 U2 | UCC27714DR | 2 | 10 | 10 | 1.8848 | 19.41 | Preorder C473332 |
| U101 U102 U116 U117 | TLV3201AIDBVR | 4 | 20 | 20 | 0.7478 | 15.40 | Listed C105188 |
| C321 C341 C361 | UUX2D100MNL1GS · 10u 200V | 3 | 15 | — | 0.83 | 14.62 | Older spec |
| SW1 SW2 SW3 | 434133025816 · BOOTSEL | 3 | 15 | 15 | 0.8732 | 13.49 | Listed C5504987 |
| U321 U341 U361 | UCC28704DBVR-1 · UCC28704 | 3 | 15 | 15 | 0.8325 | 12.86 | Listed C2864380 |
| D322 D342 D362 | SMCJ110A · TVS 110V | 3 | 15 | — | 0.66 | 12.00 | Allowance C5125682 |
| R101 R102 R103 R104 R105 R106 R108 R109 R110 R111 R112 R113 | TNPW120643K0BEEA · 43k | 12 | 60 | 60 | 0.1777 | 10.98 | Preorder C1713483 |
| D321 D323 D341 D343 D361 D363 | ES1J · UF 600V | 6 | 30 | — | 0.22 | 10.40 | Allowance C19184 |
| D9 D102 D401 D402 D403 D404 | APT1608LSECK/J3-PRV | 6 | 30 | 30 | 0.3276 | 10.12 | Listed C5357909 |
| U105 U112 U114 | TPS3809I50DBVR | 3 | 15 | 15 | 0.6435 | 9.94 | Short C202195 |
| L2 | AOTA-B201610S3R3-101-T · 3.3uH DOT | 1 | 5 | 31 | 0.2841 | 8.81 | Preorder C42411119 |
| U5 | AP2112K-3.3TRG1 · AP2112K-3.3 | 1 | 5 | 71 | 0.1236 | 8.78 | Preorder C51118 |
| C210 | C4532C0G2J103K160KA · 10n 630V | 1 | 5 | 16 | 0.5462 | 8.74 | Preorder C3862427 |
| U8 U106 U113 U202 | SN74LVC1G17DBVR | 4 | 20 | 67 | 0.1301 | 8.72 | Preorder C7836 |
| C31 C32 C33 C34 C211 C212 | GRM1885C1H221JA01D · 220p | 6 | 30 | 1254 | 0.0069 | 8.65 | Preorder C77032 |
| R107 R114 R140 R141 R143 | TNPW08052K00BEEA · 2k | 5 | 25 | 25 | 0.3339 | 8.60 | Listed C844681 |
| R27 R28 | RC0402FR-0727RL · 27 | 2 | 10 | 2654 | 0.0032 | 8.49 | Preorder C138021 |
| U103 U104 | REF3125AIDBZR | 2 | 10 | 10 | 0.8064 | 8.31 | Listed C33297 |
| U6 | W25Q32JVSSIQ | 1 | 5 | 5 | 1.5574 | 8.02 | Listed C82344 |
| D202 | SMDJ150A | 1 | 5 | — | 1.3 | 7.30 | Allowance |
| J3 | USB4110-GF-A · USB-C 2.0 | 1 | 5 | 5 | 1.3815 | 7.11 | Listed C5143397 |
| R212 | CRCW25122R20FKEGHP · 2R2 HP | 1 | 5 | 5 | 1.3440 | 6.92 | Listed C4168885 |
| U4 | RP2350A | 1 | 5 | 5 | 1.3082 | 6.74 | Listed C42411118 |
| C322 C342 C362 | EEE-FK1V220R · 22u 35V | 3 | 15 | — | 0.24 | 5.51 | Older spec C336199 |
| R324 R344 R364 | CS121WF430LT4E · 0R43 1W | 3 | 15 | — | 0.19 | 4.74 | Older spec C2772302 |
| J122 | B8B-PH-SM4-TB(LF)(SN) · REACTOR I/O | 1 | 5 | 5 | 0.88 | 4.53 | DigiKey C495642 |
| U108 | SN74HC21DR | 1 | 5 | 5 | 0.5425 | 2.79 | Listed C75398 |
| R321 R341 R361 | 25121WF3303T4E · 330k | 3 | 15 | — | 0.04 | 2.42 | Older spec C620879 |
| R322 R342 R362 | 0805W8F100JT5E · 10R | 3 | 15 | — | 0.03 | 2.26 | Older spec C17415 |
| R325 R345 R365 | 0805W8F1500T5E · 150R | 3 | 15 | — | 0.03 | 2.26 | Older spec C17471 |
| R323 R343 R363 | 0805W8F4702T5E · 47k | 3 | 15 | — | 0.03 | 2.26 | Older spec C17713 |
| R326 R346 R366 | 0805W8F6802T5E · 68k | 3 | 15 | — | 0.03 | 2.26 | Older spec C17801 |
| U109 | SN74AHC74DR | 1 | 5 | 5 | 0.4301 | 2.22 | Listed C7621 |
| J118 | B6B-PH-SM4-TB(LF)(SN) · FAULT CHAIN | 1 | 5 | 5 | 0.4278 | 2.20 | LCSC C471518 |
| Y1 | ABM8-272-T3 | 1 | 5 | 5 | 0.3944 | 2.03 | Listed C20625731 |
| U7 | SN74LVC125ADR | 1 | 5 | 5 | 0.3796 | 1.95 | Listed C7661 |
| C11 C15 C107 C108 C109 C121 | GRM21BR71C105KA01L · 1u | 6 | 30 | 30 | 0.0523 | 1.62 | Listed C77079 |
| Q101 Q102 Q103 Q104 | AO3400A | 4 | 20 | 20 | 0.0781 | 1.61 | Listed C20917 |
| J120 | B4B-PH-SM4-TB(LF)(SN) · STOP + ARM | 1 | 5 | 5 | 0.3104 | 1.60 | LCSC C160354 |
| U205 | UCC27517DBVR · UCC27517 | 1 | 5 | 5 | 0.2974 | 1.53 | Listed C99395 |
| C1 C5 C51 C52 C53 C209 | CL31B105KBHNNNE · 1u 50V | 6 | 30 | 30 | 0.0494 | 1.53 | Listed C1848 |
| C9 C10 C30 C37 C103 C104 C105 C106 C110 C112 C113 C114 C115 C116 C117 C118 C119 C120 C122 C123 C124 C202 C203 C205 C206 C207 C208 C323 C343 C363 | CL21B104KBCNNNC · 100n 50V | 30 | 150 | 150 | 0.0087 | 1.34 | Listed C1711 |
| C2 C3 C6 C7 | CL31B106KAHNNNE · 10u 25V | 4 | 20 | 20 | 0.0639 | 1.32 | Listed C14860 |
| J8 | B3B-PH-SM4-TB(LF)(SN) · FEEDBACK | 1 | 5 | 5 | 0.2541 | 1.31 | LCSC C160353 |
| J121 | L396VH-03PS · COIL | 1 | 5 | 5 | 0.2498 | 1.29 | LCSC C5140515 |
| U110 U111 U203 U204 | SN74LVC1G08DBVR | 4 | 20 | 20 | 0.0486 | 1.00 | Listed C7666 |
| D10 | USBLC6-2SC6 | 1 | 5 | 5 | 0.1613 | 0.83 | Listed C7519 |
| R367 | MPN pending · 21k9 | 1 | 5 | — | 0.03 | 0.75 | Allowance |
| R327 | 0805W8F1502T5E · 15k | 1 | 5 | — | 0.03 | 0.75 | Older spec C17475 |
| R347 | RC0805FR-0716K5L · 16k5 | 1 | 5 | — | 0.03 | 0.75 | Older spec C273820 |
| D101 | SS14-E3/5AT · SS14 | 1 | 5 | 5 | 0.1434 | 0.74 | Listed C511349 |
| D203 | BAT54WS-7-F · BAT54WS | 1 | 5 | 5 | 0.1405 | 0.72 | Listed C124205 |
| R1 R2 R5 R6 | 25121WJ047JT4E · 4R7 | 4 | 20 | 20 | 0.0341 | 0.70 | Listed C25489 |
| D204 D205 | BAS70-04,215 · BAS70-04 | 2 | 10 | 10 | 0.0659 | 0.68 | Listed C389351 |
| R3 R4 R7 R8 R9 R10 R11 R12 R13 R14 R15 R16 R115 R116 R120 R121 R122 R123 R126 R127 R128 R129 R130 R131 R132 R133 R135 R137 R142 R144 R145 R146 R205 R207 R209 R210 R403 R404 | 0805W8F1002T5E · 10k | 38 | 190 | 190 | 0.0031 | 0.61 | Listed C17414 |
| R18 R19 | 25121WJ022JT4E · 2R2 | 2 | 10 | 10 | 0.0496 | 0.51 | Listed C25480 |
| C101 C102 C111 | C0805C220J5GACTU · 22p | 3 | 15 | 15 | 0.0292 | 0.45 | Listed C22401914 |
| R118 R208 | CRCW0805100RFKEAHP · 100 | 2 | 10 | 10 | 0.0434 | 0.45 | Listed C844813 |
| R202 | RC2512FK-0710KL · 10k 1W | 1 | 5 | 5 | 0.0651 | 0.34 | Listed C309604 |
| C204 | C0805C102J5GACTU · 1n | 1 | 5 | 5 | 0.0624 | 0.32 | Listed C2167084 |
| C16 C17 C19 C20 | GRM155R60J475ME47D · 4.7u | 4 | 20 | 20 | 0.0127 | 0.26 | Listed C82453 |
| D1 D2 | ES2J | 2 | 10 | 10 | 0.0219 | 0.23 | Listed C19190519 |
| C38 C39 | GRM1885C1H102JA01D · 1n | 2 | 10 | 10 | 0.0163 | 0.17 | Listed C77026 |
| C12 C18 C21 C22 C23 C24 C25 C26 C27 C28 | GRM155R71C104KA88D · 100n | 10 | 50 | 50 | 0.0032 | 0.16 | Listed C71629 |
| R17 R47 R48 R49 R50 R134 R138 R139 R206 R401 R402 | 0805W8F1001T5E · 1k | 11 | 55 | 55 | 0.0028 | 0.16 | Listed C17513 |
| R124 R125 | RC0805FR-074R7L · 4R7 | 2 | 10 | 10 | 0.0096 | 0.10 | Listed C137513 |
| R35 R36 R37 R38 R39 | RC0603FR-074K7L · 4k7 | 5 | 25 | 25 | 0.0031 | 0.08 | Listed C99782 |
| C13 C14 | GRM1555C1H150JA01D · 15p | 2 | 10 | 10 | 0.0072 | 0.07 | Listed C76950 |
| R40 R53 R54 | RC0603FR-071KL · 1k | 3 | 15 | 15 | 0.0036 | 0.06 | Listed C22548 |
| R117 | RC1206FR-07330RL · 330 | 1 | 5 | 5 | 0.0074 | 0.04 | Listed C114944 |
| R136 | RC0805FR-07560RL · 560 | 1 | 5 | 5 | 0.0048 | 0.02 | Listed C114536 |
| R119 | RC0805FR-07680RL · 680 | 1 | 5 | 5 | 0.0045 | 0.02 | Listed C114549 |
| R55 R56 | RC0603FR-07100KL · 100k | 2 | 10 | 10 | 0.0018 | 0.02 | Listed C14675 |
| R22 R24 R26 | RC0402FR-071KL · 1k | 3 | 15 | 15 | 0.0011 | 0.02 | Listed C106235 |
| R51 R52 | RC0603FR-075K1L · 5k1 | 2 | 10 | 10 | 0.0015 | 0.02 | Listed C105580 |
| R25 | RC0402FR-0733RL · 33 | 1 | 5 | 5 | 0.0025 | 0.01 | Listed C138002 |
| R30 | RC0402JR-070RL · 0 | 1 | 5 | 5 | 0.0024 | 0.01 | Listed C60485 |
| R21 | RC0402FR-0710KL · 10k | 1 | 5 | 5 | 0.0011 | 0.01 | Listed C60490 |

</details>

<!-- R4-BUDGET:END -->

</details>

[Population](BOM/Renco-population.csv) · [Secondary assembly](BOM/Renco-secondary-assembly-HOLD.csv) · [SMT BOM](BOM/SMT-BOM-HOLD.csv) · [Placement](BOM/SMT-CPL-HOLD.csv) · [21 sourcing positions](BOM/supplier-review.csv) · [Open RFQs](BOM/unquoted-HOLD.csv) · [DNP list](BOM/do-not-fit.csv) · [Summary](BOM/cost-summary.json)

## What changed in KiCad

The original R4 board measures 390 × 370 × 2.0 mm with four nominal 2 oz layers, green solder mask and unplated edges. L1 has two 2.20 mm plated holes 35.56 mm apart and a separate 4.80 mm nonplated center hole. The RECT_P and OUT_P routes terminate on the new pair. The geometry comparison to R3 checks the other pads, 668 copper graphics, board profile and 63 zone outlines. The 290 front-side SMT positions match between BOM, placement file and population. No fabrication package is released.

[Geometry checks](review/checks.json) · [Saved board DRC](review/drc-saved.txt) · [Refilled DRC and schematic parity](review/drc.txt) · [ERC](review/erc.txt) · [Schematic export](review/schematic.csv) · [Reproduce](source/README.md) · [Notices](NOTICE.md) · [License](LICENSE)
