# PlasmaBridge R4M · purchasing review

**Engineering hold. No order or manufacturing approval.** No supplier has confirmed a complete price or allocated inventory. The [supplier brief](RFQ.md) describes a request for information. The converter, fit witness and external equipment have separate scopes.

## Select a form

| Purpose | Input | Interpretation |
| --- | --- | --- |
| Check part identity | [GitHubPartFinder input](R4M/review/R4M-partfinder-HOLD.csv) and [placements](R4M/review/R4M-placement-review.csv) | Match manufacturer, exact part number, packaging and assembly process. A distributor code alone is insufficient. |
| Compare 5, 25, 100 and 1,000 boards | [Tier inquiry](R4M/review/tier-inquiry.csv) and [status](R4M/review/quote-status.csv) | Four independent scenarios. All 113 lines per tier remain open. A zero subtotal means no priced rows. |
| Review just five boards | [Single-lot form](R4M/review/vendor-response.csv) | Alternative to the five-board tier. Its IDs omit the quantity prefix. Never add both. |
| Resolve manufacturing limits | [Factory review](R4M/review/factory-review.csv) | Twelve open questions including U4, handling, plating, support, inspection and traceability. |
| Review scope exclusions | [Fit witness](R4M/fit/README.md) and [external equipment](R4P/review/equipment-inquiry.csv) | Excluded from the converter totals. Neither scope has build approval. |

## Reconcile the quantities

One converter has 305 SMT locations, 27 ordinary through-hole locations, one finished L1 and five transformer positions. That gives 338 active placements. Each transformer requires two core halves, bringing exact component demand to **343 units per board**. The 102 part groups are separate from 11 additional lines for magnetic work, fabrication, assembly, quality and delivery.

The [volume comparison](R4M/review/volume.csv) uses archived observations. For five boards, 83 groups had sufficient recorded stock, three were short by 24 pieces in total and 16 had no usable quantity. For 1,000 boards, 24 groups were short by 59,244 pieces, with 16 still unknown. Use the [part-level demand](R4M/review/demand.csv) and [sourcing actions](R4M/review/source-actions.csv) to prioritize fresh checks. The illustrative SMT buffer is excluded from exact demand.

### Five-board sourcing priorities

The [archived shortfalls](R4M/review/source-actions.csv) are 13 TPS3809I50DBVR supervisors, 10 ES1J diodes and one IPW65R019C7 transistor for this lot size. The 16 groups with unknown availability need separate checks. Review the [20 priority inquiries](R4M/review/priority-queries.csv) for part-specific constraints. In particular, keep C35 and C36 distinct and confirm magnetic parts and retention separately.

## Validate a response

Save the completed CSV separately. From `examples/PlasmaBridge-R4` run the matching check, replacing the filename and date with the actual response and review date.

```sh
python3 -B source/mfg_gate.py prices response.csv YYYY-MM-DD
python3 -B source/quote_check.py five-boards.csv --r4m --as-of YYYY-MM-DD
```

Use the first command for four tiers and the second for five boards only. Each valid line costs the quoted quantity times the unit price plus its one-time charge. Missing, expired, undersized or entirely unpriced lines leave the scope open. Inspect the actual offer, process exceptions and exclusions separately. A complete file cannot grant purchasing authority.

## Original R4 archive

<details>
<summary>Earlier 95-group inquiry and original RFQ-HOLD variant</summary>

The following forms, 290 SMT positions, checks and substitution proposals apply only to the original R4. Do not mix them with R4M.

[Interactive quote review](review/purchase/index.html?raw=true) · [Original supplier brief](https://github.com/jonahsaunders/planar-studio/blob/d66a2e9eb40acdc6b4eef12fb361842a55a20be5/examples/PlasmaBridge-R4/RFQ.md) · [Quote BOM](review/purchase/quote-bom-HOLD.csv) · [Response form](review/purchase/vendor-response.csv) · [Evidence](review/purchase/summary.json)

## Decision

The package supports a budgetary quote for five units. The [release tracker](https://github.com/jonahsaunders/planar-studio/issues/38) stays open. The immediate purchasing questions are whether the supplier accepts the fine-pitch details in four-layer 2 oz copper, whether a formed TO-220 and exact magnetic hardware can be supplied, and whether the remaining eleven part groups can be quoted without changing the design. Resolve stored energy and independent interruption before any purchase decision.

In KiCad 10, **RFQ-HOLD** is a separate candidate configuration. Leave the default selected for the reference design. The variant changes 17 references in seven groups. Its 1,004 exported net nodes match the default. All 290 top-side positions retain their coordinates and rotation. The exported stencil, copper, mask, legends and profile are identical after removing timestamps. The default parts, historical budget and physical inhibition remain intact.

## Differences to sign off

| References | Proposed for quoting | Evidence and unresolved work |
| --- | --- | --- |
| D1, D2 | Remove C19190519 and retain Taiwan Semiconductor ES2J | [JLCPCB](https://jlcpcb.com/partdetail/TDD-ES2J/C19190519) identifies TDD. The [specified maker's part](https://www.digikey.com/en/products/detail/taiwan-semiconductor-corporation/ES2J/7368180) needs its own supply confirmation. No cross-maker credit. |
| Q321, Q341, Q361 | STP9N60M2, candidate C3280392 | ST lists [STP6N60M2](https://www.st.com/en/power-transistors/stp6n60m2.html) as NRND and [STP9N60M2](https://www.st.com/en/power-transistors/stp9n60m2.html) as active. The KiCad footprints have G/D/S order, 2.54 mm pitch, a 5 mm offset centre hole and 1.25 mm bores. Confirm the actual lead form, exposed drain tab clearance, switching, gate charge, clamps and thermal limits. [Candidate datasheet](https://www.st.com/resource/en/datasheet/stu9n60m2.pdf). |
| R367 | Yageo RT0805BRD0722KL, C865312 | [22 kΩ ±0.1%, 0805](https://www.digikey.com/en/products/detail/yageo/RT0805BRD0722KL/5139281) in place of the unresolved 21.9 kΩ specification. Static sensitivity below. The value change is unapproved. |
| D202 | Jingdao SMDJ150A, C438180 | The [listing](https://item.szlcsc.com/436694.html) gives SMC, unidirectional, 150 V stand-off and 243 V clamp at 12.3 A. The 3 kW rating applies to the stated 10/1000 µs waveform. Verify the original drawing, peak and repetitive pulse energy, clamp path and polarity. The prior Littelfuse price example is excluded. |
| J122 | JST B8B-PH-SM4-TB(LF)(SN), C495548 | Same MPN as the default, alternate listing from the [stock review](https://github.com/jonahsaunders/planar-studio/blob/d00c94cb01d44d85cca80a300d0a72400fec5f08/examples/plasmabridge-sourcing/STOCK-REVIEW.md). Verify reel, latch, mating assembly and access. |
| C321, C341, C361 | Nichicon UUX2D100MNL1GS, C2164696 | [10 µF, 200 V, 10 mm diameter](https://www.digikey.com/en/products/detail/nichicon/UUX2D100MNL1GS/3973983). Confirm height, polarity, ripple, land pattern and lot. |
| C324–325, C344–345, C364–365 | Panasonic EEH-ZU1E471P, C6547406 | [470 µF, 25 V, 10 × 12.5 mm body](https://na.industrial.panasonic.com/products/capacitors/polymer-capacitors/lineup/polymer-hybrid-aluminum-electrolytic-capacitor/series/142648/model/142845). Confirm reflow limits, actual clearance and reel. |

The [21 originally uncoded positions](review/purchase/sourcing-gaps.csv) now have 11 candidate codes and ten direct inquiries. The latter are C35/C36 and eight 4020 resistors. This accounting concerns the original gaps. It excludes the separate D1/D2 code conflict and the separately supplied magnetic assemblies. Each nonempty order code needs a current maker, suffix and package check.

### R367 comparison

The [512-row comparison](review/purchase/R367-corners.csv) reproduces the inherited [128 T361 combinations](https://github.com/jonahsaunders/planar-studio/blob/d00c94cb01d44d85cca80a300d0a72400fec5f08/examples/PA300ONE-S4/simulation/aux-corners.csv) and makes the upper, lower and current-sense resistor errors independent. It uses the PCB's 18:3:4 winding counts and the [S4 static equations](https://github.com/jonahsaunders/planar-studio/blob/d00c94cb01d44d85cca80a300d0a72400fec5f08/examples/PA300ONE-S4/simulation/planar_screen.py), with [R366 at 68 kΩ ±1%](https://www.lcsc.com/product-detail/C17801.html). The inherited baseline assumes ±1% at R367. The quote option uses ±0.1%.

| Static rail estimate | Nominal | Minimum | Maximum |
| --- | ---: | ---: | ---: |
| Default 21.9 kΩ | 12.000 V | 11.341 V | 12.466 V |
| Quote 22.0 kΩ | 11.957 V | 11.382 V | 12.334 V |

Nominal changes by about −43 mV. The candidate stays within the earlier calculated span. That span is a comparison baseline, not an acceptance limit. The [controller](https://www.ti.com/lit/ds/symlink/ucc28704.pdf) still needs startup, brownout, regulation, dynamic load and protection review. The model does not qualify a replacement MOSFET, magnetics or thermal performance.

## Which lines still have a supply gap?

[GitHubPartFinder results](review/purchase/coverage.json) use the [dated source extract](source/quote-sources.csv) from the repository's [catalog comparison](https://github.com/jonahsaunders/planar-studio/blob/d00c94cb01d44d85cca80a300d0a72400fec5f08/examples/plasmabridge-sourcing/PlasmaBridge-R4-JLCPCB.csv) and [distributor review](https://github.com/jonahsaunders/planar-studio/blob/d00c94cb01d44d85cca80a300d0a72400fec5f08/examples/plasmabridge-sourcing/stock-review.csv). These are December 17, 2026 observations. No stock is reserved. The quote basket has 95 groups and 1,610 units before placement losses, minimums or pack rounding. One board accounts for 311 conventional placements, one finished L1 and ten ferrite halves.

**84 groups** have enough observed units at one matching source, including quote candidates. The checker requires exact MPNs and same-code JLCPCB listings. Minimums apply when supplied. Manufacturer matching still requires review. No quantities are pooled across suppliers. GitHubPartFinder returns unknown for the other eleven when alternate sources lack exact observations. The table separates three confirmed listing shortages from eight groups without matching quantity evidence. The archived JLCPCB-only comparison in [Backplane](BACKPLANE.md) uses a different basket.

| Group | Five-board need | Remaining question |
| --- | ---: | --- |
| Q201 | 5 | Four shown. Confirm the FKSA1 order suffix separately. |
| U105, U112, U114 | 15 | Two shown. Review DBVT reel handling before accepting a suffix change. |
| D321, D323, D341, D343, D361, D363 | 30 | Twenty shown. Confirm MDD ES1J package and recovery performance. |
| D1, D2 | 10 | Resolve the manufacturer conflict described above. |
| D8 | 5 | [Littelfuse 30KPA350A](https://www.digikey.com/en/products/detail/littelfuse-inc/30KPA350A/11504403) requires a firm lead time and MOQ. The similarly named 30KP350A has no substitution approval. |
| R101–R106, R108–R113 | 60 | Confirm [TNPW120643K0BEEA](https://www.digikey.com/en/products/detail/vishay-dale/TNPW120643K0BEEA/1608038), tolerance and voltage coefficient for both divider strings. |
| C201 | 5 | Confirm B32654A4335J000 pulse rating, body and lead pitch. |
| C210 | 5 | Confirm the [exact C0G suffix](https://www.digikey.com/en/products/detail/tdk/C4532C0G2J103K160KA/3952212), dielectric and termination. |
| R324, R344, R364 | 15 | Confirm CS121WF430LT4E build, pulse and temperature behavior. |
| C35, C36 | 10 | [TDK B32774P6225J000](https://www.tdk-electronics.tdk.com/en/3191480/products/product-catalog/film-capacitors/capacitors-for-dc-link/search-results-deltacap-capacitors?so=%7B%22orderingCode%22%3A%22B32774P6225J000%22%7D) requires a quote with lead form and tolerance. The footprint pitch is 27.50 mm. |
| R41–R46, R203, R204 | 40 | Ask [Ohmite](https://www.ohmite.com/assets/images/res-hvc.pdf) for the exact 330 kΩ 4020 code, minimum quantity and traceability. The 8.15 mm inner pad gap rules out a 6.35 mm 2512 body on the existing lands. |

## CAM audit

The independent parser compares outputs from temporary KiCad 10.0.8 exports. It checks 826 plated holes including 690 vias, three nonplated holes, 15 internal profile loops and all 668 transformer graphic strokes. This establishes stroke parity, not winding continuity. It checks the centres and counts of 865 front paste flashes on 290 SMT references, no back paste, and mask flash centres. None of the seven DNP references has paste. The older 862-joint costing assumption differs from the aperture count. U4 has four paste windows over one exposed pad. Ask the assembler for its billing convention.

The [67 distinct nominal front mask gaps](review/purchase/mask-limit.csv) at 0.20 mm comprise 56 at U4 and 11 at J3. Four J3 same-net pin pairs occupy coincident lands. The [published 2 oz rule](https://jlcpcb.com/capabilities/Capabilities?type=1) leaves no nominal margin at those locations. Minimum calculated component annular width is 0.260 mm against the published 0.254 mm guideline. The nine [U4 bores](review/purchase/selective-fill.csv) share the same diameter as 176 ordinary vias. Quoting needs an explicit selective-fill disposition. Machine checks do not establish plating tolerance, mask registration, isolation, manufacturability or supplier acceptance.

## Reproduce and review incoming quotes

From this folder with KiCad CLI 10.0.8, matching Python bindings, NumPy and Node 22+, run the commands below. The source scripts check against the adjacent historical project data when available. No network is used.

~~~sh
/usr/bin/python3 -B source/review_r4.py
/usr/bin/python3 -B source/purchase.py
/usr/bin/python3 -B source/test_review.py
/usr/bin/python3 -B source/test_purchase.py
node --test source/test_stock.mjs
~~~

The purchase check uses temporary Gerbers, Excellon and KiCad exports. It verifies that the saved evidence matches. Use its `--write` option only to regenerate the review directory, including the blank response form. Keep incoming quotes outside that directory. Preserve all IDs and item descriptions in a consolidated copy. Use `python3 -B source/quote_check.py my-response.csv --as-of YYYY-MM-DD` with the actual comparison date. Missing values, expired or insufficient quantities and zero line totals stay open. The subtotal includes valid rows only. It never grants a release.

[Backplane checks](BACKPLANE.md) · [Manufacturing issue #44](https://github.com/jonahsaunders/planar-studio/issues/44) · [Remaining system work](READINESS.md)

</details>
