# PlasmaBridge R2 · five-board cost and copper thickness

**Historical comparison.** This study predates [PlasmaBridge R4M](../PlasmaBridge-R4/R4M/README.md). For current quantities, see the [102-group parts list](../PlasmaBridge-R4/R4M/review/R4M-partfinder-HOLD.csv) and [four-volume review](../PlasmaBridge-R4/PURCHASE.md). No R4M price or availability is confirmed.

For five complete R2 boards, **$3,163.38** is the low estimate and **$3,396.70** is the planning figure. That is **$632.68** or **$679.34** per board before delivery and taxes. Keep nominal 2 oz copper on all four layers. The thinner options save at most 4.7% of the low estimate and increase winding resistance.

> [!CAUTION]
> **[Engineering hold](../PlasmaBridge-R2/README.md#engineering-hold)** remains in effect. Do not order, fabricate, assemble, program or energize. The calculator returned panel prices only. No supplier has committed to the parts, custom magnetics, testing or a minimum turnkey price.

[Five-board scenarios](lots.csv) · [Parts by reference](parts.csv) · [Auxiliary windings](copper.csv) · [T1 and T2 traces](tracks.csv) · [Offline calculation](model.py)

## Five-board comparison

All amounts are USD for five boards unless marked per board. “Complete” covers the assembled board and allowances for separate magnetic fitting and QA. It does not assume JLCPCB can provide all those services.

| Revision and nominal copper, outer / inner | Panels | Conventional PCBA | Complete, low | Low per board | Complete, planning | Change vs. R2 2 / 2 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| R1 black, plated edges · 2 / 2 oz | 621.18 | 1,871.27 | 3,282.29 | 656.46 | 3,515.61 | +118.91 |
| **R2 green, unplated edges · 2 / 2 oz** | **502.27** | **1,752.36** | **3,163.38** | **632.68** | **3,396.70** | **0.00** |
| R2 comparison · 2 / 1 oz | 436.70 | 1,686.79 | 3,097.81 | 619.56 | 3,331.13 | −65.57 |
| R2 comparison · 1 / 1 oz | 354.50 | 1,604.59 | 3,015.61 | 603.12 | 3,248.93 | −147.77 |

The [JLCPCB calculator](https://cart.jlcpcb.com/quote) comparison on 16 December 2026 uses five four-layer 390 × 370 mm boards, each with two 5 mm handling rails (390 × 380 mm panel), Standard top-side assembly, 2.0 mm FR-4, 1 µin ENIG and epoxy-filled, capped vias. No coupon or shipping is included. The R2 comparisons change copper only. Parts and service prices were blank. The [bare-board comparison](../PlasmaBridge-R2/review/jlcpcb-quote.csv) excludes those rails, so the saving there is $117.30. With rails the difference is **$118.91**, or **$23.78 per board**.

The [R1](../PlasmaBridge-R1/review/population.csv) and [R2](../PlasmaBridge-R2/review/population.csv) populations, pin assignments, SMT BOM, placements and secondary assembly lists match. All four scenarios hold non-panel costs constant. The two lighter stacks are price comparisons only. Any redesign, new tooling or testing would reduce those savings.

## What the estimate covers

| R2 cost item | Five boards (USD) | Basis |
| --- | ---: | --- |
| Panels with handling rails | 502.27 | Web calculator |
| Standard top-side processing | 250.46 | [R2 estimate](../PlasmaBridge-R2/review/assembly-estimate.json) using [JLCPCB rates](https://jlcpcb.com/help/article/pcb-assembly-price) |
| Through-hole work | 7.84 | 52 pins × 5 at $0.0164, plus $3.58 once |
| Ordinary components | 991.78 | 290 SMT and 21 through-hole parts per board |
| **Conventional PCBA subtotal** | **1,752.36** | Excludes the six custom magnetic assemblies and test |
| T1, T2 and L1 | 1,130.90 | [S4 fitted allowances](../PA300ONE-S4/review/cost-ledger.csv), including the T2 winding work outside the PCB |
| T321, T341 and T361 | 160.13 | 15 auxiliary kits at $8.50 plus sourcing and fitting |
| QA and auxiliary test | 120.00 | [Project allowances](../PA300ONE-S4/tools/cost_breakdown.py) of $18 and $6 per board |
| **Complete, low estimate** | **3,163.38** | Assumes all sourcing and fabrication issues can be resolved at these costs |
| Sourcing reserve | +179.24 | Higher project allowances where the historical listing was short or preorder |
| Auxiliary kit increase | +54.08 | $12 instead of $8.50 per kit, plus 3% |
| **Planning estimate** | **3,396.70** | Includes both additions |

Totals use unrounded inputs, so displayed rows can differ by a cent. The $752.73 in the R2 review already includes panels and estimated SMT processing. The top-side model counts 83 feeder loads, 862 joints per board, two fixtures, one U4 X-ray per board, setup, stencil, packing and one large-size charge. If the $57.46 large-size charge applies per board, add $229.84 to the lot. The through-hole allowance excludes special lead forming. Seven DNP positions and 57 interface, chassis, tooling or test features have no component cost.

### Component coverage and uncertainty

- **250 placements per board** match both code and manufacturer number in the [S4 catalog snapshot](../PA300ONE-S4/tools/jlcpcb_cost.py). These 69 lines cost $748.79 for five. Of those, 54 were listed in sufficient quantity for nominal demand, two were short and 13 were preorder estimates. No stock is reserved. D8 alone accounts for $114.28 of the reserve.
- **11 placements per board** use $72.61 in distributor estimates for the lot. Four headers use [R2 price tiers](../PlasmaBridge-R2/tools/prices.csv). J120 uses [LCSC C160354](https://www.lcsc.com/product-detail/C160354.html) at $0.3104 for five or more. The 30 [Panasonic EEH-ZU1E471P capacitors](https://www.digikey.com/en/products/detail/panasonic-industry/EEH-ZU1E471P/14114075) use the 10-piece tier of $1.996 each.
- **50 placements per board** use $170.39 in earlier per-reference allowances. These are proxies even where R2 now names a different package or part. The eight 4020 resistors per board still carry an older $0.42 allowance. Every $1 increase in their unit price adds $41.20 for five including attrition. Confirm the exact part before relying on this figure.
- **Six magnetic assemblies per board** account for about 41% of the low estimate. Seek firm prices for T2 and the other custom work first. The [earlier core study](../PA300ONE-S4/COST.md) put raw auxiliary core halves above the low kit allowance, which is one reason to use the planning figure. PCB winding copper is already in fabrication.

The model uses the greater of minimum purchase cost and nominal usage plus 3% for priced components, with pack rounding for the distributor rows. This is a financial allowance. Proxy rows use the S4 material allowance plus 3% and $0.12 per placement. The [parts ledger](parts.csv) distinguishes these pricing gaps from the 19 SMT and two through-hole placements without sourcing codes in R2.

Neither total covers freight, duty, taxes, broker or consignment fees, extra engineering, qualification, a new test fixture, rework, harnesses, cooling, power source, enclosure or reactor. Both assume successful yield. Supplier review is still needed for the stack, U4 land pattern, selective via treatment, support and assembly. The planning figure is not a ceiling.

## Which calculations use 2 oz copper?

The [R2 KiCad stack](../PlasmaBridge-R2/PlasmaBridge_R2.kicad_pcb) specifies **70 µm for all four copper layers**. The model assumptions vary by calculation.

| Calculation | Copper assumption |
| --- | --- |
| [R2 auxiliary winding extraction](../PlasmaBridge-R2/tools/coilcheck.py) | Uses 0.07 mm to calculate resistance from trace length and width at 20 °C. |
| [Inherited auxiliary screen](../PA300ONE-S6/simulation/planar_screen.py) | Uses those primary and secondary resistances for the DC copper loss term. The operating currents are idealized. |
| [S6 T2 audit](../PA300ONE-S6/magnetics/audit.py) | Uses 70 µm to estimate the printed primary's DC resistance. |
| [Pulse circuit](../PA300ONE-S6/simulation/shot.py), [request timing](../PA300ONE-S6/simulation/request.py) and [transfer model](../PA300ONE-S4/simulation/transfer.py) | Use a fixed 0.10 Ω winding term, a lossless line and lumped resistance terms, respectively. Copper thickness does not automatically update these models. |

### Thickness matters more than the option label

Nominal 1 and 2 oz correspond to about 35 and 70 µm ([TI, slide 8](https://www.ti.com/lit/ml/slyp762/slyp762.pdf#page=8)). For the same length, width, temperature and current, halving thickness doubles DC resistance and resistive loss. Each auxiliary primary has equal lengths at the same width on the front and first inner layer. Halving **only** the inner thickness therefore increases primary DC loss by 50%.

The calculator displayed the following example builds for 2.0 mm boards. The web estimates did not lock a specific stack. Obtain the finished copper and dielectric tolerances in writing. Changes to insulation, coupling, leakage inductance and capacitance also need review.

| Stack | Outer / inner copper (µm) | Dielectric gaps (mm) | Auxiliary primary DC resistance vs. CAD |
| --- | ---: | --- | ---: |
| KiCad R2 target | 70 / 70 | 0.24 / 1.24 / 0.24 | baseline |
| JLC042022-3313 · nominal 2 / 2 oz | 70 / 61 | 0.1605 / 1.36 / 0.1605 | +7.4% |
| JLC042021-7628 · nominal 2 / 1 oz | 70 / 30 | 0.203 / 1.43 / 0.203 | +66.7% |
| JLC042011-7628 · nominal 1 / 1 oz | 35 / 30 | 0.203 / 1.43 / 0.203 | +116.7% |

### CAD trace geometry and calculated DC losses

Each row below uses the same currents in [384 inherited operating cases](../PA300ONE-S6/simulation/aux-corners.csv), 128 per transformer. The last three columns are the **individual maximum primary plus secondary DC loss** for each transformer. They do not represent total board dissipation.

| Outer / inner (µm) | T1 primary (mΩ) | T1 secondary (mΩ) | T2 printed primary (mΩ) | T321 (W) | T341 (W) | T361 (W) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| **70 / 70** | **34.81** | **456.62** | **76.30** | **1.85** | **1.61** | **1.97** |
| 70 / 61 | 37.38 | 490.14 | 76.30 | 1.98 | 1.71 | 2.08 |
| 70 / 35 | 52.21 | 683.80 | 76.30 | 2.58 | 2.25 | 2.73 |
| 70 / 30 | 58.01 | 759.53 | 76.30 | 2.78 | 2.46 | 2.98 |
| 35 / 35 | 69.62 | 913.24 | 152.61 | 3.70 | 3.22 | 3.94 |
| 35 / 30 | 75.42 | 988.96 | 152.61 | 4.00 | 3.44 | 4.19 |

- **T1 and T2** use conductor lengths extracted from the R2 board for the [trace resistance calculation](tracks.csv). T1 covers only the continuous 8 mm SW_A and SW_B winding sections (565.325 mm each) and 2.25 mm SEC_A and SEC_B sections (2,096.061 and 2,075.475 mm). The sums exclude bridges, pads, vias, narrower transitions and external connections. T2 uses the 836.510 mm long, 2.7 mm wide front-layer winding. Inner thickness does not change that winding.
- **T321, T341 and T361** use all [630 winding segments](../PlasmaBridge-R2/magnetics/planars.csv). At 20 °C the model sums resistance in ohms as `0.01724 × (length / width) / thickness_µm` for each segment. T321's secondary combines two layer paths in parallel. All nine calculated winding resistances reproduce the [saved R2 values](../PlasmaBridge-R2/magnetics/planars.json) to their recorded precision at 70 / 70 µm.
- **Loss** uses `Ip_rms² × Rp + Is_rms² × Rs`. The calculation excludes bias current, AC effects, heating, core loss, current redistribution and converter feedback. It cannot predict temperature, overall efficiency or whether a board will fail. [Earlier electrical issues](../PA300ONE-S6/VERIFICATION.md) are still open.

## Reproduce

From the repository root, run `python examples/plasmabridge-study/model.py` with Python 3.10 or later. The check reads the adjacent project files and verifies all four CSVs offline. Use `--write` to refresh the four tables in this directory. Panel prices and selected distributor rates are dated inputs, so this does not request a new quote or change any board files.
