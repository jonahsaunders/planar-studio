# PA300ONE S4 cost breakdown

**Five-card prototype lot · USD · 16 December 2026 · Engineering hold**

The project budget is **$742.90 per card**, or **$3,714.51 for five**. A partial check against US distributor listings raises that to **$782.86 per card**, or **$3,914.28 for five**. The second figure still leaves custom core work and several procurement charges unpriced. Neither figure is a supplier quote or a complete system price.

## What the card costs

| Included cost | Each | Five |
|---|---:|---:|
| Bare four-layer PCB | $134.03 | $670.13 |
| Parts and magnetic assemblies, materials only | $488.88 | $2,444.38 |
| Attrition and sourcing | $24.15 | $120.73 |
| Placement and hand assembly | $48.86 | $244.28 |
| Auxiliary channel testing | $6.00 | $30.00 |
| Common quality checks | $18.00 | $90.00 |
| Setup, once per lot | $23.00 | $115.00 |
| **Project budget** | **$742.90** | **$3,714.51** |

Totals use unrounded inputs, then round to cents. The tables below break out costs already in the total.

- The [population](review/population.csv) has 363 references. The [assembly BOM](review/BOM-HOLD.csv) covers 303 placements. The ledger separately prices six custom magnetics. The other 54 entries comprise 28 interface lands, 19 tooling, chassis or test features and seven deliberately unpopulated parts.
- The [ledger](review/cost-ledger.csv) adds 3% of S4 material cost for attrition and $0.12 for each priced reference with no candidate catalog code. Those 79 references account for $344.91 of fitted cost, including the six magnetics. A code alone does not confirm availability.
- The [fabrication model](tools/cost.py) interpolates by area between the handoff's $644.09 for five 390 × 350 mm boards and $682.48 for five 400 × 370 mm boards. S4 is 390 × 370 mm. Copper for the printed windings is already in this estimate. The nine new milled openings, selective fill at U4 and edge process need an actual fabrication quote.

| Assembly process | Count | Materials | Sourcing | Assembly | Fitted per card |
|---|---:|---:|---:|---:|---:|
| Surface mount | 257 | $78.63 | $7.64 | $14.14 | $100.40 |
| Through hole | 46 | $170.75 | $8.60 | $23.92 | $203.27 |
| Custom magnetics | 6 | $239.50 | $7.91 | $10.80 | $258.21 |
| **Total** | **309** | **$488.88** | **$24.15** | **$48.86** | **$561.88** |

## Where the money goes

The six custom magnetics account for **34.8%** of the card. T2, T1 and L1 alone account for $226.18. A 10% change in their combined $214 material allowance moves the board total by $22.04 after attrition.

| Magnetic | Material allowance | Fitted per card | Five cards |
|---|---:|---:|---:|
| T2 pulse transformer, external secondary scope unconfirmed | $105.00 | $110.07 | $550.35 |
| T1 main transformer | $60.00 | $63.72 | $318.60 |
| L1 output inductor | $49.00 | $52.39 | $261.95 |
| T321, T341 and T361 together | $25.50 | $32.03 | $160.13 |
| **Total** | **$239.50** | **$258.21** | **$1,291.03** |

Each magnetic has $1.80 of assembly labor in the model. Confirm what the winder includes in T2's external secondary, insulation, terminations and test. Count work already in a supplier's price only once.

### Three isolated auxiliaries

| Item | Parts per card | Material | Fitted or tested |
|---|---:|---:|---:|
| Planar core kits | 3 | $25.50 | $32.03 |
| Capacitors | 15 | $8.37 | $16.83 |
| Rectifiers and clamp diodes | 12 | $7.05 | $9.36 |
| MOSFETs | 3 | $4.20 | $6.25 |
| Controllers | 3 | $4.65 | $5.31 |
| Resistors | 21 | $1.14 | $4.85 |
| Channel test | — | — | $6.00 |
| **All three** | **57** | **$50.91** | **$80.62** |

The three repeated circuits each carry **$26.87** including $2 test. The $75 combined target requires a complete kit averaging **$6.68 or less** before sourcing and assembly. T321 and T341 use one target inductance factor and T361 another. Request separate prices for ten and five kits, including gapping, insulation and retention.

## Price check for five boards

These public USD listings use the relevant quantity break. They are a sensitivity test, with no design substitutions made. The 3% attrition charge applies to each price difference. Sourcing and placement counts stay fixed. Links and price tiers may change.

| Group | Quantity for five | Budget per part | Listing per part | Added per card |
|---|---:|---:|---:|---:|
| D3–D7 and D201, [C6D10170H](https://www.mouser.com/en/c/semiconductors/discrete-semiconductors/diodes-rectifiers/sic-schottky-diodes/?if%20-%20forward%20current=40%20A) | 30 | $9.25 | $13.48 at 10+ | $26.14 |
| Q201, [IPW65R019C7](https://www.mouser.com/en/c/semiconductors/discrete-semiconductors/transistors/?rds%20on%20-%20drain-source%20resistance=19%20mOhms&transistor%20polarity=N-Channel&vds%20-%20drain-source%20breakdown%20voltage=650%20V) | 5 | $18.00 | $24.86 at 1+ | $7.07 |
| Q1–Q4, [IRFP4868PBFAKMA1 candidate](https://www.mouser.com/en/ProductDetail/Infineon-Technologies/IRFP4868PBFAKMA1?qs=CoAU%2FpHVZXx7632wXP0Jgg%3D%3D) | 20 | $6.10 | $6.68 at 10+ | $2.39 |
| T321, T341, T361, [N87 raw ferrite pairs](https://www.newark.com/c/transformers/transformer-cores?product-range=b66461-series) | 15 pairs | $8.50 complete | $9.91 raw at 10+ | $4.36 |
| **Net increase** | | | | **$39.95** |

The first three price changes apply to all three revisions. The planar change applies to S4 only. Totals and differences are rounded independently. Tariffs, freight, taxes and order minimums are outside this calculation.

- [DigiKey](https://www.digikey.com/en/products/detail/infineon-technologies/IRFP4868PBF/3758421) marks the original IRFP4868PBF obsolete and lists the AKMA1 code as a direct substitute. Verify the ordering code with the assembler. The estimate uses the candidate price only.
- [TDK](https://www.tdk-electronics.tdk.com/inf/80/db/fer/elp_43_10_28.pdf) pairs the B66461G0000X187 ELP with the B66461K0000X187 I plate. Newark lists $5.82 plus $4.09 at the 10-piece tiers. These are ungapped parts. The $9.91 example replaces the full $8.50 allowance and still omits the required custom gap and retention. It puts the three auxiliary channels at $84.98 installed before those extras.
- D8 remains at $27 material. [Mouser lists 30KPA350A](https://www.mouser.com/en/ProductDetail/Littelfuse/30KPA350A?qs=F5EMLAvA7IAGT8DaUrsFgg%3D%3D) in multiples of 800 at $15.91, or $12,728 for a reel. Only five are needed. Obtain a small-lot or consigned price before budgeting a purchase. The reel price is excluded.
- The other material allowances remain as recorded. Check [uncoded references](review/sourcing-gaps.csv), in particular the custom magnetic assemblies, before committing funds.

## Comparison with the previous cards

| Five-card basis | S2 with TRACO | S3 with wound auxiliaries | S4 with planar auxiliaries |
|---|---:|---:|---:|
| Bare board each | $171.29 | $128.82 | $134.03 |
| Auxiliary channels installed | $193.72 | $80.62 | $80.62 |
| Budget each | $893.27 | $737.69 | $742.90 |
| Budget for five | $4,466.33 | $3,688.47 | $3,714.51 |
| Each with the listed price checks | $928.86 | $773.29 | $782.86 |
| Five with the listed price checks | $4,644.31 | $3,866.46 | $3,914.28 |

On the original assumptions, S4 saves $150.36 per card versus S2, or $751.82 for five. The auxiliary change contributes $113.10 and the smaller board contributes $37.27, before rounding. S4 costs $5.21 more than S3 because both have the same magnetic material allowance and S4 is larger. The [kit price sensitivity](review/cost-risk.csv) places S3 break-even at $6.81 per finished kit with no added lot charges. A $1 change for each kit changes the card by $3.09. An additional $25 per five cards adds $5 to each.

[Ten and fifty cards](review/cost-by-lot.csv) give $731.40 and $722.20 per S4 card respectively if only the setup cost is spread further. There are no volume quotes at those quantities.

## Recalculate with supplier quotes

The [read-only calculator](tools/cost_breakdown.py) checks reference, process and price totals against the assembly files before applying scenarios. Run from this directory with standard Python 3. Prices in the examples are illustrative. A reference override takes precedence over the kit and price-check options.

```sh
python tools/cost_breakdown.py
python tools/cost_breakdown.py --spot
python tools/cost_breakdown.py --kit 6 --extra-lot 25
python tools/cost_breakdown.py --spot --kit 10 --part T361=12 --part T2=120 --bare 140
```

For full system cost, add a documented per-card amount with `--external`. Enclosure, cooling, source, harness, external protection, reactor, test equipment, shipping, taxes, additional engineering and qualification remain unquoted. No installed system total is available. This analysis changes no component, assembly inhibit or release decision.
