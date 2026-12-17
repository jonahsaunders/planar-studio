# PlasmaBridge R4 · Stock and pricing

**Historical comparison.** This study predates [PlasmaBridge R4M](../PlasmaBridge-R4/R4M/README.md). For current quantities, see the [102-group parts list](../PlasmaBridge-R4/R4M/review/R4M-partfinder-HOLD.csv) and [four-volume review](../PlasmaBridge-R4/PURCHASE.md). No R4M price or availability is confirmed.

[95-line price list](PlasmaBridge-R4-JLCPCB.csv) · [Download searchable HTML](PlasmaBridge-R4-JLCPCB.html?raw=true) · [Original board budget](../PlasmaBridge-R4/README.md#five-board-planning-budget) · [Manufacturing review](https://github.com/jonahsaunders/planar-studio/issues/44)

**Five boards · December 17, 2026 · USD**. The public JLCPCB assembly library showed enough stock at regular quantity tiers for 69 groups costing $457.99. The [follow-up review of all 26 flagged groups](STOCK-REVIEW.md) found 14 same-part sources and one packaging variant, eight candidates needing validation and three unresolved groups. No inventory is reserved. The [R4 design](../PlasmaBridge-R4/READINESS.md) remains inhibited and on engineering hold.

**[Review all 95 sourcing decisions](stock-review.csv)** · Including the 69 originally stocked groups, parts for 84 groups total **$1,122.23**. Eleven groups and manufacturing are still excluded. The table below preserves the original JLCPCB comparison.

| Catalog status | Groups | Five-board value | Meaning |
| --- | ---: | ---: | --- |
| In stock | 69 | $457.99 | Displayed quantity covers nominal demand |
| Short | 3 | $149.49 | Full requirement at the displayed tier, assuming replenishment |
| Preorder | 16 | $314.22 | Estimated unit price including order minimums |
| Candidate | 1 | $13.68 | D202 uses a Littelfuse example pending manufacturer selection |
| Unavailable | 1 | $8.88 | J122 price displayed, alternate code offered instead |
| Unpriced | 5 | Unknown | No exact match or incomplete specification |
| **All displayed prices** | **90 of 95** | **$944.28** | **Comparison only, calculated before rounding** |

The original comparison uses 86 R4 codes and four manufacturer searches. Each price uses the highest applicable tier at the greater of the five-board demand and catalog minimum. Minimums add $79.57 over the $864.71 value of the installed quantities alone. Displayed preorder quantities can require supplier lead time.

| Short part | Need | Shown | Gap |
| --- | ---: | ---: | ---: |
| [Q201 · IPW65R019C7](https://jlcpcb.com/parts/componentSearch?searchTxt=C537484) | 5 | 4 | 1 |
| [U105, U112, U114 · TPS3809I50DBVR](https://jlcpcb.com/parts/componentSearch?searchTxt=C202195) | 15 | 2 | 13 |
| [D321, D323, D341, D343, D361, D363 · ES1J](https://jlcpcb.com/parts/componentSearch?searchTxt=C19184) | 30 | 20 | 10 |

The Renco choke, TDK auxiliary core halves, C35/C36, the eight high-voltage 330 kΩ resistors and R367 have no JLCPCB price here. The prior prices and their sources are separate columns. The [board estimate](../PlasmaBridge-R4/BOM/priced-Renco-HOLD.csv) already contains component costs and uses different sourcing allowances. Do not add this comparison to that estimate. Fabrication, assembly, placement losses, special magnetics work, qualification, freight and taxes are outside this comparison.
