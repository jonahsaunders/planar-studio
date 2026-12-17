# PA300ONE S4 at JLCPCB

**Five boards · USD · 16 December 2026 · Engineering hold**

Budget **$375.48 per board** for the regular assembly if all 303 placements can be sourced and fitted. The six custom magnetic assemblies and separate test allowance bring this to **$657.69 per board**. Allow **about $710 per board** for planning if the auxiliary core kits cost $12 each and the parts with stock problems revert to the higher project allowances. Shipping, taxes, tariffs, special processing and qualification remain open.

Only the bare-board web price came directly from the [JLCPCB calculator](https://cart.jlcpcb.com/quote). Assembly and part costs below are estimates. No CAD, Gerber, BOM or placement file was uploaded. No order or request for quote was submitted. The prices of individual components came from public catalog searches. They are not a stock reservation.

## Five-card budget

| Cost | Per card | Five cards | Basis |
|---|---:|---:|---|
| Bare PCB | $134.01 | $670.04 | Calculator at 390 × 370 mm |
| Handling rails | $2.49 | $12.44 | Increment for a 400 × 370 mm envelope |
| Standard assembly service | $52.14 | $260.71 | Published rates and joint counts below |
| Parts with price leads | $150.79 | $753.96 | 252 placements, including minimum buys and attrition |
| Parts awaiting selection or matching | $36.05 | $180.26 | 51 placements at project allowances |
| **Fabrication, assembly and conventional parts** | **$375.48** | **$1,877.41** | Assumes full regular BOM can be supplied |
| T1, T2 and L1 | $226.18 | $1,130.90 | Custom fabrication and fitting allowance |
| T321, T341 and T361 | $32.03 | $160.13 | $8.50 per core kit plus sourcing and fitting |
| Independent QA and auxiliary tests | $24.00 | $120.00 | Separate project allowance |
| **Complete card estimate** | **$657.69** | **$3,288.43** | Before sourcing reserve and extras |
| Additional sourcing reserve | $39.20 | $195.98 | Protects against lower prices on unavailable or preorder parts |
| **With sourcing reserve** | **$696.88** | **$3,484.41** | Original core allowance retained |
| **With reserve and $12 kits** | **$707.70** | **$3,538.49** | Planning example, no kit quote |

Amounts round independently from unrounded totals. The six custom magnetic assemblies are excluded from the [placement BOM](review/BOM-HOLD.csv). The PCB includes the copper windings. The magnetic allowances cover separate work such as ferrites, gapping, insulation, retention, L1 and the T2 assembly. Confirm the external T2 winding scope with a specialist. There is no extra charge here for printing the same copper twice. A turnkey build at JLCPCB has not been established.

The [previous general budget](COST.md) was $742.90 per card. The nominal JLCPCB case is $85.21 lower. The earlier generic $115 lot setup and regular placement charges have been **replaced** by the JLCPCB fee estimate. Magnetic fitting remains separate. The $24 QA allowance does not duplicate the bare PCB continuity test or assembly X-ray. This is a comparison of estimates, not a realized saving.

## Web calculator inputs

Five single industrial/consumer FR-4 boards, one design, four layers, TG155, 2.0 mm thickness, 2 oz inner and outer copper, black mask and white legend, ENIG 1 µin, regular outline tolerance, 0.25 mm minimum via option, epoxy fill and cap, horizontal electroless copper, edge plating, automatic Kelvin test and file confirmation. No special stackup selection, coupons, desktop discount or freight. The saved board has 61 vias with 0.25 mm drills.

| Calculator charge | Lot USD | Calculator charge | Lot USD |
|---|---:|---|---:|
| Engineering | 66.00 | Board | 112.30 |
| Large board | 71.40 | Plated edges | 109.30 |
| Outer copper | 80.90 | Inner copper | 86.79 |
| Filled vias | 34.44 | Via size | 28.48 |
| Horizontal plating | 5.10 | Four-wire Kelvin | 26.09 |
| Finish | 33.30 | TG155 | 6.89 |
| Black mask | 8.00 | File confirmation | 1.05 |

The exact web price of $670.04 is $0.09 below the previous interpolated five-board figure. [Standard assembly requires rails and fiducials](https://jlcpcb.com/help/article/how-to-add-edge-rails-fiducials-for-pcb-assembly-order). The default rail allowance uses the $682.48 web price for 400 × 370 mm. With 5 mm on all four edges, 400 × 380 mm returned $695.96, another $2.70 per card over the two-rail estimate. These are dimensional proxies. Rail placement and tab clearance around the plated edges, USB connector and core windows need review.

## Standard assembly service

The [assembly capability table](https://jlcpcb.com/capabilities/pcb-assembly-capabilities) permits a 460 × 500 mm single board and mixed assembly. The 2.0 mm thickness and edge plating exclude Economic. The model uses one top-side pass. It counts 257 SMT plus 46 through-hole placements on each board. Assembly pricing needs the vendor's file and BOM analysis.

| [Published fee basis](https://jlcpcb.com/help/article/pcb-assembly-price) | Assumption | Five cards |
|---|---|---:|
| Setup and stencil | $25.56 + $8.21, top only | $33.77 |
| Feeder loading | 62 distinct coded SMT lines + 18 uncoded SMT groups at $1.53 | $122.40 |
| SMT assembly | 775 front paste flashes × 5 at $0.0016 | $6.20 |
| Through-hole work | 116 pins × 5 at $0.0164 + $3.58 labor | $13.09 |
| Large PCBA | 1,443 cm² exceeds 650 cm², charged once in this estimate | $57.46 |
| U4 X-ray | Five QFN packages at $1.64 | $8.20 |
| Rigid fixtures | Two at $8.21, if required | $16.42 |
| Packing and placement check | Per-board packing allowance plus $0.45 | $3.17 |
| **Total** | | **$260.71** |

The feeder and oversize charges account for about 69% of the estimated service cost. The bare-board and assembly oversize rows come from different schedules. The model treats the latter as a single order charge. If billed on each board, add $229.84 per five. Paste openings approximate joints. Split pads can change the count. The manual rate is a proxy for through-hole costs because JLCPCB may use wave soldering. No separate pre-reflow fee, storage, duplicate manual charge or automatic Economic price adjustment was added. Fixture needs, lead forming, extra X-rays, packaging, feeder consolidation and special soldering remain subject to review.

## Component availability

[Individual prices, stock and minimums](review/jlcpcb-parts.md) cover every existing BOM code plus nine additional MPN leads from the [JLCPCB library](https://jlcpcb.com/parts). None of these leads changes the BOM. The 80 lines break down into 63 with nominal stock and regular pricing, 14 with estimated preorder pricing and three regular price lines with insufficient stock. Thirteen lines in total showed stock below nominal five-card demand, including ten already in the preorder group.

| Part | Five-card demand | Stock seen | Price used | Implication |
|---|---:|---:|---:|---|
| D3–D7 and D201, C6D10170H | 30 | 380 | $6.6108 | 30-piece price tier |
| Q1–Q4, IRFP4868PBF | 20 | 4,000 | $1.9403 | Check lifecycle and lot traceability despite listed stock |
| Q201, IPW65R019C7 | 5 | 4 | $27.9469 | One short before attrition |
| D8, 30KPA350A | 5 | 0 | $4.8099 | Estimated preorder price, minimum two |
| U105, U112 and U114, TPS3809I50DBVR | 15 | 2 | $0.6435 | Thirteen short |
| R41–R46, R203 and R204 | 40 | 8 | $0.0602 | Thirty-two short |
| U321, U341 and U361, UCC28704DBVR-1 | 15 | 87 | $0.8325 | New pricing lead, footprint and purchase review pending |

Nominal use of matched material is $672.73 for the lot. Ten lines have minimums above demand, adding $61.84. Another $19.39 covers attrition beyond minimums. For each code the model uses the larger of the displayed minimum or 103% of nominal demand, valued at the observed five-board tier. This is a financial allowance. JLCPCB may require different integer quantities or attrition. For the 17 preorder or short lines the reserve keeps the larger of that amount and the original part material allowance with 3% attrition. For example, D8's reserve alone adds roughly $22.86 per card. It avoids relying on an unavailable price as a saving.

Of the 51 unmatched placements, 36 have only a provisional specification, two are C35/C36 and 13 use diode part numbers with multiple manufacturer choices. Their material allowance retains 3% plus $0.12 per reference. No substitutions have been approved. [Global sourcing](https://jlcpcb.com/help/article/global-sourcing-parts-order-terms-conditions) and [consignment](https://jlcpcb.com/help/article/consignment-part-terms-conditions) can involve additional charges and minimums.

## Volume sensitivity

| Quantity | Calculator bare lot | Bare each | Regular PCBA each | Complete each | With reserve and $12 kits each |
|---:|---:|---:|---:|---:|---:|
| 5 | $670.04 | $134.01 | $375.48 | $657.69 | $707.70 |
| 10 | $1,023.87 | $102.39 | $312.07 | $594.27 | $647.74 |
| 50 | $3,854.33 | $77.09 | $262.84 | $545.05 | $603.07 |

The three bare lots were checked separately in the public calculator. The larger assembly cases hold component unit prices at the five-board tiers, spread order fees, adjust X-ray and fixture counts, reevaluate purchase minimums and scale the rail proxy with bare cost. Inventory and exact assembly pricing are unconfirmed. No volume discount is assumed for magnetic assemblies.

## What still needs a quote

1. Obtain written fabrication review for U4. Its 60 perimeter pads are 0.20 mm wide, below the [general 0.25 mm pad minimum](https://jlcpcb.com/capabilities/Capabilities). Check the nine thermal holes, stencil, 2 oz mask webs, laminated stack, all six plated spans, cutouts, handling rails and support.
2. Resolve uncoded and unavailable components, minimum buys, Q321/Q341/Q361 lead forming, orientation, alternate approvals, sourcing and testing charges.
3. Price the six magnetic assemblies with a supplier, especially T2. The previous [core price screen](COST.md) found $9.91 in raw halves before custom work against $8.50 budgeted for each small kit. The $12 case illustrates the impact only.
4. Add shipping, duties, taxes, extra engineering, fixture revisions and qualification. External source, cooling, enclosure, reactor and harness remain outside this board estimate.

The [offline model](tools/jlcpcb_cost.py) runs from this directory using Python 3. It reads the existing cost and assembly files. Run `python tools/jlcpcb_cost.py` for the baseline or `python tools/jlcpcb_cost.py --kit 12 --extra-lot 0` for the planning case. The optional `--report` flag refreshes the line-item page. The model cannot place an order. Preserve the seven open inhibits. No fabrication or energization release is implied.
