# PlasmaBridge R4 · Commercial output choke

**[Open the release tracker](https://github.com/jonahsaunders/planar-studio/issues/38)** · [Remaining work and evidence](READINESS.md) · [Original R4 ZIP before this review](https://github.com/jonahsaunders/planar-studio/raw/refs/heads/main/examples/PlasmaBridge-R4-HOLD.zip) · [Project](PlasmaBridge_R4.kicad_pro) · [Board](PlasmaBridge_R4.kicad_pcb) · [Schematic](PlasmaBridge_R4.kicad_sch)

> [!CAUTION]
> **Engineering hold. Do not order, assemble, program or energize.** The converter is unbuilt and inhibited. The schematic has no approved reactor connection, independent interruption system or live controller firmware. Keep J7, R31–R34, R201 and R211 unpopulated. Never connect mains to this card.

## Latest full-board candidate · R4M

**[R4M manufacturing review](R4M/README.md)** · [OSCAR study](R4M/oscar/README.md) · [KiCad project](R4M/PlasmaBridge_R4M.kicad_pro) · [PCB](R4M/PlasmaBridge_R4M.kicad_pcb) · [Offline review and data viewer](R4M/review/index.html) · [Fit-only project](R4M/fit/R4M-Fit-Only-HOLD.kicad_pro)

Open R4M in KiStack Backplane. This revision adds local alignment targets and identification, verifies the full-size unpowered fit layout, and compares sourcing at four lot sizes. The OSCAR reference is a ground data study. There is no approved NASA heater or flight interface. Keep the seven inhibits and the positive interruption boundary open.

[![PlasmaBridge R4M with five planar transformers, the Renco choke and the split capacitor bank](R4M/review/assembly.png)](R4M/README.md#3d-view)

[Download the R4M 3D model for KiCad 10](R4M/review/PlasmaBridge-R4M-3D-HOLD.zip?raw=true) · [Controller detail](R4M/review/registration.png)

## Earlier full-board candidate · R4P

**[Open the R4P review](R4P/README.md)** · [KiCad project](R4P/PlasmaBridge_R4P.kicad_pro) · [PCB](R4P/PlasmaBridge_R4P.kicad_pcb) · [Schematic](R4P/PlasmaBridge_R4P.kicad_sch) · [Offline dashboard](R4P/review/index.html) · [Remaining evidence](R4P/review/evidence.csv)

Open the R4P directory in KiStack Backplane. The output path is physically open. J123 replaces the previous upstream J5 land. J5 and J124 are downstream. No external interruption system is provided. Keep all inhibits open. The lower simulated shutdown peak depends on independent actions with unverified timing. Use the [R4P inquiry](R4P/review/vendor-response.csv) and [inspection record](R4P/review/inspection.csv) for this revision only.

## Previous full-board candidate · R4D

**[Read the R4D review](R4D/README.md)** · [KiCad project](R4D/PlasmaBridge_R4D.kicad_pro) · [Board](R4D/PlasmaBridge_R4D.kicad_pcb) · [Schematic](R4D/PlasmaBridge_R4D.kicad_sch) · [Offline comparison](R4D/review/index.html) · [Five-board inquiry](R4D/review/vendor-response.csv)

Open R4D in Backplane with this directory intact. The revised output splits the capacitor bank and gives each node its own bleed chain. All 648 modeled nominal transfers settled, with a peak cycle average of 269.21 W. The preloaded shutdown study still exceeds 300 W in 16 of 108 distinct cases. Failures under delayed interruption, component faults and sensor coupling keep the design on hold. The older R4 prices and placement files below do not apply to R4D.

## Previous full-board candidate · R4S

**[Read the R4S design review](R4S/README.md)** · [KiCad project](R4S/PlasmaBridge_R4S.kicad_pro) · [Board](R4S/PlasmaBridge_R4S.kicad_pcb) · [Schematic](R4S/PlasmaBridge_R4S.kicad_sch) · [Offline report](R4S/review/index.html) · [Five-board inquiry](R4S/review/vendor-response.csv)

Open the R4S subfolder in Backplane. This revision adds local filtering and bias at both overvoltage comparators. The matched simulation moved from 12 rail excursions to zero in 42 cases. Passive delay increased. Direct coupling, component faults, undetected demands and stored energy still block release. The [interruption study](R4S/review/isolation-summary.csv) models an ideal device absent from the board. Keep all seven inhibits open and use only the revision-specific review files.

## Previous full-board candidate · R4G

**[Open the R4G review](R4G/README.md)** · [KiCad project](R4G/PlasmaBridge_R4G.kicad_pro) · [Board](R4G/PlasmaBridge_R4G.kicad_pcb) · [Schematic](R4G/PlasmaBridge_R4G.kicad_sch) · [Offline report](R4G/review/index.html) · [Five-board inquiry](R4G/review/vendor-response.csv)

R4G adds a second guard decision circuit, cross-checks the two latch outputs and revises the logic supply divider and request bias. It retains all seven inhibited positions. Open the R4G folder in Backplane. The parent project, fit review and prices below describe the earlier R4 design.

[![Guard area on the full-size R4G board](R4G/review/guard.png)](R4G/README.md)

R4G passes the saved and refilled KiCad checks. The guard still shares upstream inputs and the source-off study still exceeds the 300 W ceiling. Keep both designs on engineering hold.

## Unpowered fit study

**[Prototype review](PROTOTYPE.md)** · [Isolated witness board](witness/R4-Witness-HOLD.kicad_pcb) · [Mechanical STEP gauge](review/fit/PlasmaBridge-R4-Fit-Gauge-HOLD.step) · [Inspection form](review/fit/inspection-HOLD.csv) · [Offline report](review/fit/index.html)

The 80 × 55 mm witness copies ten footprints from the full-size **FIT-HOLD** variant. It preserves U4’s exposed-pad geometry and J3’s locating holes without converter circuitry. Both designs remain on hold. The normal full-board paste export includes 739 unwanted openings for this variant.

[![Unpowered ten-position footprint study](witness/assembly.png)](PROTOTYPE.md)

The [paired stored-energy experiment](BANK-STUDY.md) stayed below 300 W in all 20,736 normal sensitivity cases. Faults exceeded the limits and 504 cases missed the settling target. The electrical design is unchanged.

## Five-board quote package

**[Purchase review](PURCHASE.md)** · [Interactive quote report](review/purchase/index.html?raw=true) · [Supplier brief](RFQ.md) · [Quote BOM](review/purchase/quote-bom-HOLD.csv) · [Response form](review/purchase/vendor-response.csv)

Select **RFQ-HOLD** in KiCad 10 to inspect the proposed parts. The default circuit remains inhibited. The separate quote basket covers 95 groups. Archived observations cover 84, identify three listing shortages and leave eight without a matching quantity. No quote, substitution or purchase has been approved. The historical budget below predates these proposals.

## Backplane review

Open this folder in [Backplane](https://github.com/BackplaneWorks/Backplane) to inspect the saved board, schematic and native ERC and DRC results. Download the [offline report](review/backplane/index.html?raw=true) and open it in a browser for cycle plots, a guard fault matrix, a placement map and a searchable five-board inventory replay.

**[Review findings, limits and reproduction](BACKPLANE.md)** · [Energy by case](review/backplane/energy.csv) · [Pin map](review/backplane/contacts.csv) · [GitHubPartFinder input](review/backplane/partfinder-HOLD.csv)

The six coarse misses reduce to one passive condition. Its exact cycle peak is **300.257 W**. A separate logic model shows that both buffer paths share READY. A stuck-high READY defeats all seven modeled trip demands. Neither finding resolves the release blockers.

## Hardware baseline

R4 now specifies **one finished Renco RL-1256-6-2200** on the only L1 pin pair. The 46 mm holes and alternate winding assembly have been retired. Five planar transformers remain. The [L1 selection](L1/README.md) and [transformer study](magnetics/README.md) describe the separate qualification tasks.

[![PlasmaBridge R4 with the finished Renco choke at the right of the main board](review/assembly.png)](review/assembly.png)

## Next decision

Resolve [stored energy after interruption](https://github.com/jonahsaunders/planar-studio/issues/39) and [define the reactor and lab boundary](https://github.com/jonahsaunders/planar-studio/issues/40) before considering a build. An offline comparison found that **108 of the 112 high-bank cases** that exceeded the 300 W cycle-average ceiling still exceeded it with zero bridge command. An independent passive model confirmed those 108 cases. The [readiness review](READINESS.md) separates modeled failures from untested hardware and defines the evidence needed for a sustained plasma claim.

## Five-board planning budget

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

[Population](BOM/Renco-population.csv) · [Secondary assembly](BOM/Renco-secondary-assembly-HOLD.csv) · [SMT BOM](BOM/SMT-BOM-HOLD.csv) · [Placement](BOM/SMT-CPL-HOLD.csv) · [21 sourcing positions](BOM/supplier-review.csv) · [Open RFQs](BOM/unquoted-HOLD.csv) · [DNP list](BOM/do-not-fit.csv) · [Summary](BOM/cost-summary.json)

## What changed in KiCad

The main board stays 390 × 370 × 2.0 mm with four nominal 2 oz layers, green solder mask and unplated edges. L1 has two 2.20 mm plated holes 35.56 mm apart and a separate 4.80 mm nonplated center hole. The RECT_P and OUT_P routes terminate on the new pair. The geometry comparison to R3 checks the other pads, 668 copper graphics, board profile and 63 zone outlines. The 290 front-side SMT positions match between BOM, placement file and population. No fabrication package is released.

[Geometry checks](review/checks.json) · [Saved board DRC](review/drc-saved.txt) · [Refilled DRC and schematic parity](review/drc.txt) · [ERC](review/erc.txt) · [Schematic export](review/schematic.csv) · [Reproduce](source/README.md) · [Notices](NOTICE.md) · [License](LICENSE)
