# JLCPCB review and five-board budget

**HOLD · 16 December 2026 · USD.** These are engineering estimates based on the [S4 dated calculator and materials snapshot](../PA300ONE-S4/JLCPCB.md), [current Standard service schedule](https://jlcpcb.com/help/article/pcb-assembly-price) and S5 CAD counts. The calculator was unavailable for a fresh S5 run. No files went to JLCPCB. No price, stock, fabrication exception or assembly process is confirmed.

## Decision

Carry **$376.11 per assembled PCB** for the conventional parts and **$658.31 per complete card** with custom magnetics and independent testing. Keep **$708.32** per card as a planning case with the S4 sourcing reserve and $12 auxiliary core kits. Freight, duties, tax, engineering labor, rework and qualification are extra.

| Five identical boards | S4 each | S5 each, no drill credit | S5 each, full drill credit |
|---|---:|---:|---:|
| PCB, handling rails, Standard assembly and conventional parts | $375.48 | $376.11 | $370.41 |
| Including the six custom magnetics and independent testing | $657.69 | $658.31 | $652.61 |
| Including the sourcing reserve and $12 auxiliary kits | $707.70 | $708.32 | $702.63 |
| Change per complete card from S4 | — | +$0.62 | −$5.07 |

The S4 single-board-format calculator charged $28.48 for via size across five units. S5 has no drill smaller than 0.30 mm. The full-credit column removes just this line from the lot price. The break-even credit is about $3.12 per lot. This may change with panel size and stack. No discount is assumed for Kelvin testing, filled and capped vias, finish, solder mask, copper weight, edge plating, layer count or laminate. Totals use unrounded changes to the S4 lot figures.

| S5 base allowance | Five boards | Calculation basis |
|---|---:|---|
| PCB plus two handling rails | $682.48 | Same S4 400 × 370 mm dimensional proxy |
| Standard assembly | $259.31 | 79 feeder loads, 791 top paste lands, 116 through-hole joints per board |
| Parts with price leads | $760.90 | 263 placements, 80 candidate codes, minimums and attrition |
| Other component allowances | $177.84 | 48 remaining placements |
| Conventional PCBA subtotal | **$1,880.53** | Before custom fitting or qualification |
| T1, T2 and L1 | $1,130.90 | Prior custom assembly allowance |
| T321, T341 and T361 | $160.13 | Prior core and fitting allowance |
| Independent QA and test | $120.00 | Project allowance |
| Complete lot | **$3,291.55** | Based on $3,288.43 plus the S5 change |

Independent rounding can shift subtotals by a cent. The [80-line model](review/cost-lines.csv) holds S4 unit prices constant. A zero price tier means a preorder estimate. Thirteen codes have less stock than nominal five-board demand in that snapshot. A candidate part number does not imply immediate stock or an approved supplier substitution.

### Changes to the five-board price

| Change | USD per lot |
|---|---:|
| 20 more APT1608LSECK/J3-PRV at $0.3276, 10 each of the existing 1 kΩ and 10 kΩ parts at $0.0028 / $0.0031, with 3% allowance | +6.81 |
| 15 capacitors at $0.0087 in place of $0.04 plus $0.12 sourcing allowance each, with 3% applied to the part price | −2.28 |
| One fewer estimated feeder at $1.53 | −1.53 |
| 80 additional SMT joints at $0.0016 | +0.13 |
| Net change before drill credit, rounded after summation | **+3.12** |

The 79 feeder estimate uses 66 unique coded SMT types plus 13 uncoded SMT groups. D401–D404 reuse the D9/D102 part. The new series resistors reuse C17513 and C17414. C323/C343/C363 now carry [Samsung CL21B104KBCNNNC](https://media.digikey.com/pdf/Data%20Sheets/Samsung%20PDFs/CL21B104KBCNNN_Spec.pdf) like C9/C10/C37. Verify effective capacitance under DC bias and temperature. The 15 capacitor positions across the lot use the already budgeted code C1711. The nine S4 exact-MPN sourcing leads are now indexed in the catalog, with no assumed price savings from reclassifying them.

## Follow-up on assembly

Read the [S5 manufacturing audit](ASSEMBLY.md) before using these numbers. The JST thickness conflict, QFN process exception and split assembly plan may change both labor and material pricing. The estimates above still assume all 311 conventional parts are fitted. The [surface-mount-only proposal](review/assembly/SMT-BOM-HOLD.csv) has 265 placements, with 46 through-hole components and six custom magnetic assemblies handled separately. There is no quote for this division of labor.

## JLCPCB review checklist

| Item | Saved design and required disposition |
|---|---|
| Process | Standard, single-side parts, white legend over black mask, 2 mm TG155 FR-4, ENIG, four 2 oz layers. Retain the 390 × 370 finished profile. Request final stack, copper tolerance and coil review. |
| U4 QFN | All 60 perimeter pads are 0.20 × 0.875 mm on 0.40 mm pitch. The [general JLCPCB minimum](https://jlcpcb.com/capabilities/Capabilities) is 0.25 × 0.25 mm. Increasing width to 0.25 leaves 0.15 mm, below the project 0.16 mm copper floor and the published 0.20 mm spacing for 2 oz mask bridges. Obtain specific written process acceptance or redesign the controller package before release. |
| Exposed pad | Nine 0.30 mm plated holes remain under U4. Check capped planarity, four stencil apertures, solder coverage, voiding, registration and X-ray. Do not substitute ordinary tenting for via-in-pad treatment. |
| Handling | Confirm support, panel and [rail and fiducial placement](https://jlcpcb.com/help/article/how-to-add-edge-rails-fiducials-for-pcb-assembly-order) around the [six edge spans](edge-map.csv), USB-C overhang and core windows. The rail cost proxy is not a panel drawing. |
| Magnetics | Obtain separate core, gap, retention, insulation and fitting review. All six custom magnetic assemblies are excluded from regular machine placement. Verify core loss, leakage, inductance, temperature and dielectric performance. |
| Population | Review [311 placements](review/CPL-HOLD.csv) against the [BOM](review/BOM-HOLD.csv) and [unresolved parts](review/sourcing-open.csv). Check rotations, LED cathodes, diode polarity, through-hole lead spans, fixture access and component height. The 46 through-hole locations use lead-centre estimates. Confirm manual or wave coverage. |
| Verification | Review native plots, final stencil, fill locations, every drill, blind spots in the optical inspection and actual fixture clearances. Keep J7, R31–34, R201 and R211 open. Do not use this checkpoint for manufacturing. |

Recalculate from this directory with `node tools/budget.mjs` or `node tools/budget.mjs 28.48` for the full-credit case. The argument is the drill credit in dollars for all five units.
