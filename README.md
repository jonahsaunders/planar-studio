# Planar Studio

[![KiCad installer](https://github.com/jonahsaunders/planar-studio/actions/workflows/release.yml/badge.svg?branch=main)](https://github.com/jonahsaunders/planar-studio/actions/workflows/release.yml)
[![KiCad 9.0.1+](https://img.shields.io/badge/KiCad-9.0.1%2B-314CB0)](https://www.kicad.org/)
[![MIT license](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

Design PCB coils, motors, sensors and RF circuits inside KiCad. Compare layouts
using your board’s layer stack, then place the copper in one undoable edit.

**[Download v2.0.1 preview](https://github.com/jonahsaunders/planar-studio/releases/download/v2.0.1/planar-studio-2.0.1.zip)** · [Install](#install) · [Offline demo](#offline-demo) · [Documentation](docs/README.md) · [Screenshots](docs/gallery.md) · [Examples and 3D models](#hardware-examples)

<!-- Refresh the overview and all ten previews with `node scripts/render-workspace-gallery.mjs`. -->
[![One hexagonal inductor in four views. Copper layout, separated layers, magnetic field and temperature rise.](docs/workspaces/overview.svg)](docs/studio.md#interpreting-views)

## Explore the workspaces

Select a layout for its guide. Values are model estimates.

<table>
<tr>
<td width="50%" valign="top">
<h3><a href="docs/winding-obstacles.md#design-around-obstacles">Inductors</a></h3>
<a href="docs/winding-obstacles.md#design-around-obstacles"><img src="docs/workspaces/inductor.svg" alt="Circular spiral with 3.227 µH estimated inductance" width="100%"></a>
<p>Route spirals around keepouts and check impedance.</p>
</td>
<td width="50%" valign="top">
<h3><a href="docs/transformer-design.md">Transformers</a></h3>
<a href="docs/transformer-design.md"><img src="docs/workspaces/transformer.svg" alt="Four winding layers with 365.9 µH estimated primary inductance" width="100%"></a>
<p>Stack windings on a ferrite core and compare losses.</p>
</td>
</tr>
<tr>
<td width="50%" valign="top">
<h3><a href="docs/motor-families.md">PCB motors</a></h3>
<a href="docs/motor-families.md"><img src="docs/workspaces/motor.svg" alt="Three-phase rotary stator with 40.2 mN·m estimated torque at 1.5 A" width="100%"></a>
<p>Size a rotary stator or design a linear motor.</p>
</td>
<td width="50%" valign="top">
<h3><a href="docs/studio.md#additional-workspaces">Wireless power</a></h3>
<a href="docs/studio.md#additional-workspaces"><img src="docs/workspaces/wireless.svg" alt="Offset transmitter and receiver coils with a coupling factor of 0.3691" width="100%"></a>
<p>See how coil alignment affects power transfer.</p>
</td>
</tr>
<tr>
<td width="50%" valign="top">
<h3><a href="docs/design-tools.md#filter-tuning">Filters</a></h3>
<a href="docs/design-tools.md#filter-tuning"><img src="docs/workspaces/filter.svg" alt="Hairpin filter with a 2.398 GHz centre frequency" width="100%"></a>
<p>Tune hairpin filters and check passband loss.</p>
</td>
<td width="50%" valign="top">
<h3><a href="docs/gallery.md#antenna-types">Antennas</a></h3>
<a href="docs/gallery.md#antenna-types"><img src="docs/workspaces/antenna.svg" alt="Four patch antennas with estimated resonance at 2.450 GHz" width="100%"></a>
<p>Explore patches, arrays, dipoles and NFC loops.</p>
</td>
</tr>
<tr>
<td width="50%" valign="top">
<h3><a href="docs/studio.md#additional-workspaces">Current sensing</a></h3>
<a href="docs/studio.md#additional-workspaces"><img src="docs/workspaces/current.svg" alt="Rogowski winding with 5.5493 mV/A estimated sensitivity" width="100%"></a>
<p>Adjust turns and bore size to change sensitivity.</p>
</td>
<td width="50%" valign="top">
<h3><a href="docs/studio.md#additional-workspaces">Position sensing</a></h3>
<a href="docs/studio.md#additional-workspaces"><img src="docs/workspaces/position.svg" alt="Four pickup loops and a rotating target" width="100%"></a>
<p>Track a moving target with four pickup coils.</p>
</td>
</tr>
<tr>
<td width="50%" valign="top">
<h3><a href="docs/studio.md#additional-workspaces">Transmission lines</a></h3>
<a href="docs/studio.md#additional-workspaces"><img src="docs/workspaces/transmission.svg" alt="Coplanar waveguide sized for 50 Ω" width="100%"></a>
<p>Match trace width to a target impedance.</p>
</td>
<td width="50%" valign="top">
<h3><a href="docs/studio.md#additional-workspaces">PCB heaters</a></h3>
<a href="docs/studio.md#additional-workspaces"><img src="docs/workspaces/heater.svg" alt="Serpentine heater trace with 1.1317 Ω estimated resistance" width="100%"></a>
<p>Set a target resistance and map temperature rise.</p>
</td>
</tr>
</table>

## Try a design

Choose **Projects → Starter projects → Square impedance coupon**. Press **D** and
drag the outer handle to see how size changes inductance.

- [Search by target inductance](docs/experimental.md#start-with-a-target) and compare winding layouts.
- [Run an impedance sweep](docs/studio.md#simulation-and-evidence) or [check manufacturing tolerances](docs/verification.md#check-variation-and-compare-changes).
- [Export](docs/development.md#export-formats) a KiCad board, footprint, SVG or DXF.

## Install

The **2.0.1 development preview** targets KiCad **9.0.1+** on Windows, macOS and Linux.
Back up your projects and settings before upgrading.

1. [Download the installer ZIP](https://github.com/jonahsaunders/planar-studio/releases/download/v2.0.1/planar-studio-2.0.1.zip) and leave it zipped.
2. In KiCad’s Project Manager, choose **Plugin and Content Manager → Install from File**.
3. Select the ZIP, apply changes and restart KiCad. Open **Planar Studio** in PCB Editor.
4. Choose a workspace from the tabs or open **More designs** for wireless power, sensors, transmission lines and heaters.

<details>
<summary>Upgrading or seeing a metadata error?</summary>

Close Planar Studio and PCB Editor. Remove the older version in **Plugin and Content Manager → Installed**, apply changes and keep your settings. Install the packaged ZIP from [Releases](https://github.com/jonahsaunders/planar-studio/releases). The ZIP under **Code** contains source files.

</details>

### Offline demo

Sign in to GitHub and open a [successful test run](https://github.com/jonahsaunders/planar-studio/actions/workflows/tests.yml?query=branch%3Amain+is%3Asuccess).
Under **Artifacts**, download `planar-studio-demo-<commit SHA>`. Extract it and open `planar-studio-demo.html` in a browser. Live board edits and local solver jobs require the plugin.

## Hardware examples

The repository includes these KiCad 10 projects separately from the plugin installer.

### [PlasmaBridge R5 revision H](examples/PlasmaBridge-R5/README.md)

This single-board plasma power supply uses one planar transformer to strike and sustain the arc.
The gold outline surrounds the RP2040 and USB-C port. The row of eight ultrafast diodes above the strike ladder
replaces revision A’s blocking bridges.

> [!CAUTION]
> **High voltage.** R5 has not been built or powered. The electrical values below are design targets.
> See the [simulation results](examples/PlasmaBridge-R5/sim/results.txt) and [open questions](examples/PlasmaBridge-R5/README.md#what-was-checked).

| DC input | Arc output | Strike | PCB |
| --- | --- | --- | --- |
| 110–125 V, isolated and current-limited | 285 V nominal, 0.3–3 A; 500 W up to 1.8 A, 300 W at 3 A | 6 kV | 254 × 152 mm, 6 layers, 2.0 mm thick, 2 oz copper per layer |

[![KiCad 3D render of PlasmaBridge R5 revision H with the planar transformer in the center and six copper output chokes at the right](examples/PlasmaBridge-R5/review/board-3d.png)](examples/PlasmaBridge-R5/review/board-3d.png)

<table>
<tr>
<td width="50%" align="center" valign="top">
<a href="examples/PlasmaBridge-R5/review/board-top.png"><img src="examples/PlasmaBridge-R5/review/board-top.png" alt="R5 revision H top view with the RP2040 and USB-C inside the gold outline and eight blocking diodes above the strike ladder" width="100%"></a>
<strong>Top</strong> · Controller and strike circuit
</td>
<td width="50%" align="center" valign="top">
<a href="examples/PlasmaBridge-R5/review/board-bottom.png"><img src="examples/PlasmaBridge-R5/review/board-bottom.png" alt="R5 revision H underside showing the winding around the ferrite core and the via fence around the controller" width="100%"></a>
<strong>Underside</strong> · Transformer and via fence
</td>
</tr>
</table>

[![The six copper layers of PlasmaBridge R5 revision H, seen from the top](examples/PlasmaBridge-R5/review/layers/all-layers.png)](examples/PlasmaBridge-R5/review/layers/all-layers.png)

Open [T1.planar.json](examples/PlasmaBridge-R5/magnetics/T1.planar.json) in Planar Studio to explore the
[6:32 winding layout](examples/PlasmaBridge-R5/magnetics/T1-windings.svg). The two outer layers carry the six primary turns.
The four inner layers carry eight secondary turns each.

[KiCad project](examples/PlasmaBridge-R5/PlasmaBridge_R5.kicad_pro) · [PCB](examples/PlasmaBridge-R5/PlasmaBridge_R5.kicad_pcb) · [Schematic](examples/PlasmaBridge-R5/PlasmaBridge_R5.kicad_sch) · [Schematic PDF](examples/PlasmaBridge-R5/review/schematic.pdf) · [Design notes](examples/PlasmaBridge-R5/README.md#how-it-works)

<table>
<tr>
<td width="40%" align="center">
<a href="examples/planar-flyback-5w/README.md"><img src="examples/planar-flyback-5w/evidence/audit/board-3d-assembled.png" alt="A11 flyback with an ELP22 ferrite core between the input and output terminals" width="85%"></a>
</td>
<td width="60%" align="center">
<h3><a href="examples/planar-flyback-5w/README.md">5 W planar flyback · A11</a></h3>
<p><strong>18–36 V DC to 5 V at 1 A</strong><br>44 × 94 mm · 6 layers</p>
<p><a href="examples/planar-flyback-5w/kicad/PS-FLYBACK-5W.kicad_pcb">PCB</a> · <a href="examples/planar-flyback-5w/kicad/PS-FLYBACK-5W.kicad_sch">Schematic</a> · <a href="examples/planar-flyback-5w/PS-FLYBACK-5W-A11-review.pdf">Review PDF</a></p>
<p><strong><a href="examples/PS-FLYBACK-5W-A11-review-package.zip?raw=true">A11 review package (ZIP)</a></strong></p>
<p><a href="examples/planar-flyback-5w/mech/PS-FLYBACK-5W.glb?raw=true">3D model (GLB)</a> · <a href="examples/planar-flyback-5w/mech/PS-FLYBACK-5W.step?raw=true">STEP assembly</a></p>
</td>
</tr>
</table>

### PlasmaBridge research and earlier designs

**[PlasmaBridge 600 W research](examples/PlasmaBridge-600W/README.md)** · A proposed DC supply for one lab prototype, with a planar winding comparison, a power budget and seven papers coauthored by David J. Perreault. Concept only.

The cost estimates below cover earlier boards only.

> [!CAUTION]
> **[PlasmaBridge R4 and R4M remain on engineering hold](examples/PlasmaBridge-R4/READINESS.md).** Do not order, fabricate, assemble, connect USB or mains, program or energize these boards or the R4M fit witness. The OSCAR work covers offline data review only.

<a id="plasmabridge-r4m-cost-and-sourcing"></a>

<details>
<summary>PlasmaBridge R4M · project, cost and sourcing</summary>

For the [R4M converter](examples/PlasmaBridge-R4/R4M/README.md), [get the complete project tree](examples/PlasmaBridge-R4/README.md#get-the-project) and select the **R4M** subdirectory in KiStack Backplane.

<p><a href="examples/PlasmaBridge-R4/R4M/PlasmaBridge_R4M.kicad_pro">KiCad project</a> · <a href="examples/PlasmaBridge-R4/R4M/PlasmaBridge_R4M.kicad_pcb">PCB</a> · <a href="examples/PlasmaBridge-R4/R4M/PlasmaBridge_R4M.kicad_sch">Schematic</a></p>
<p><a href="examples/PlasmaBridge-R4/R4M/review/index.html?raw=true">Offline report</a> · <a href="examples/PlasmaBridge-R4/R4M/fit/README.md">Fit study</a> · <a href="examples/PlasmaBridge-R4/R4M/oscar/README.md">OSCAR reference</a></p>
<p><strong><a href="examples/PlasmaBridge-R4/R4M/review/PlasmaBridge-R4M-3D-HOLD.zip?raw=true">KiCad 3D model (ZIP)</a></strong> · <a href="examples/PlasmaBridge-R4/R4M/review/registration.png">Controller detail</a></p>

**No complete price is available.** The [inquiry](examples/PlasmaBridge-R4/R4M/review/tier-inquiry.csv) has 102 component groups and 11 additional cost lines per lot size. All 452 lines are unpriced. The table compares exact demand against archived observations. Unknown quantities are excluded from the shortfall. No inventory is reserved.

| Boards | Component units | Groups covered | Groups short | Groups unknown | Known units short |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 5 | 1,715 | 83 | 3 | 16 | 24 |
| 25 | 8,575 | 79 | 7 | 16 | 298 |
| 100 | 34,300 | 74 | 12 | 16 | 2,728 |
| 1,000 | 343,000 | 62 | 24 | 16 | 59,244 |

[Supply gaps by volume](examples/PlasmaBridge-R4/R4M/review/source-actions.csv) · [Supplier brief](examples/PlasmaBridge-R4/RFQ.md) · [Factory questions](examples/PlasmaBridge-R4/R4M/review/factory-review.csv) · [Readiness review](examples/PlasmaBridge-R4/READINESS.md)

</details>

<a id="plasmabridge-r4-cost-for-five-boards"></a>
<a id="original-r4-cost-archive"></a>

<details>
<summary>Original R4 only · archived five-board estimate</summary>

The [original R4 ZIP](examples/PlasmaBridge-R4-HOLD.zip?raw=true), [95-group catalog study](examples/plasmabridge-sourcing/README.md) and [follow-up sourcing review](examples/plasmabridge-sourcing/STOCK-REVIEW.md) predate R4M. They remain available for historical comparisons.

The USD 2,317.71 subtotal (USD 463.54 per board) covers the original design and excludes open costs. The R4M population and manufacturing scope have changed. Do not use this estimate for R4M.

<!-- R4-BUDGET:START -->

**$2,317.71 for five boards · $463.54 per board before open quotes.** The December 16–17, 2026 estimate combines the earlier JLCPCB panel price with separate parts, labor and test estimates. Six costs remain open, so the turnkey price is still unknown.

[Priced BOM](examples/PlasmaBridge-R4/BOM/priced-Renco-HOLD.csv) · [Open quotes](examples/PlasmaBridge-R4/BOM/unquoted-HOLD.csv) · [Sourcing gaps](examples/PlasmaBridge-R4/BOM/supplier-review.csv) · [Calculation](examples/PlasmaBridge-R4/source/budget.py) · [Manufacturing tracker](https://github.com/jonahsaunders/planar-studio/issues/44)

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

L1 is a complete DigiKey 5594-RL-1256-6-2200-ND choke. Each transformer uses two E halves. The [Mouser snapshot](examples/PlasmaBridge-R4/BOM/transformer-core-prices.csv) uses the 10-piece and 25-piece price tiers. PCB fabrication includes the printed windings. The [transformer study](examples/PlasmaBridge-R4/magnetics/README.md) describes the spacers and external T2 winding still required.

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

An optional sourcing reserve of USD 179.24 brings the subtotal to **USD 2,496.95** before open quotes. It covers positive differences against earlier allowances for short or preorder lines. The [21 placements without assembly codes](examples/PlasmaBridge-R4/BOM/supplier-review.csv) already have estimated prices. Seven do-not-fit positions and 57 interface, test and mechanical features carry no separate component price.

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

<details>
<summary>Earlier R1 and R2 estimates and copper comparisons</summary>

The older model included fitted magnetics allowances. Its totals are useful for comparing board finishes and copper options within that model. R4 still needs quotes for magnetic assembly and qualification.

| Design · outer / inner copper | Five panels (USD) | Five complete (USD) | Each (USD) | Change for five vs. R2 (USD) |
| --- | ---: | ---: | ---: | ---: |
| R1 · black, plated edges · 2 / 2 oz | 621.18 | 3,282.29 | 656.46 | +118.91 |
| **R2 · green, unplated edges · 2 / 2 oz** | **502.27** | **3,163.38** | **632.68** | **0.00** |
| R2 · 2 / 1 oz · comparison only | 436.70 | 3,097.81 | 619.56 | −65.57 |
| R2 · 1 / 1 oz · comparison only | 354.50 | 3,015.61 | 603.12 | −147.77 |

Estimates as of 16 December 2026 include assembly rails, SMT and through-hole parts and labor, six magnetic assemblies per board and a test allowance. Freight, taxes and qualification are extra. The [earlier $752.73 subtotal](examples/PlasmaBridge-R2/README.md#assembly) covered panels and top-side processing alone.

R2 and R4 specify 70 µm on every layer. At fixed current, changing just the inner layers to 35 µm raises auxiliary primary DC loss by **50%**. Using 35 µm throughout **doubles** it. Some circuit simulations use fixed resistances or ideal lines. Neither thinner option has been qualified.

[Five-board pricing, supplier stackups and copper calculations](examples/plasmabridge-study/README.md)

</details>

[All examples and review files](examples/README.md) · [Measured results](examples/validation/README.md)

## Guides

[Documentation index](docs/README.md) · [Desktop guide](docs/studio.md) · [Design tools](docs/design-tools.md) · [Model limits](docs/engineering-models.md) · [Verification](docs/verification.md) · [Development](docs/development.md) · [Changelog](CHANGELOG.md)

Built on [planar-coil-studio](https://github.com/jonahsaunders/planar-coil-studio). Released under the [MIT license](LICENSE).
