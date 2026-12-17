# PlasmaBridge R4 · Five-board purchasing review

**Historical comparison.** This study predates [PlasmaBridge R4M](../PlasmaBridge-R4/R4M/README.md). For current quantities, see the [102-group parts list](../PlasmaBridge-R4/R4M/review/R4M-partfinder-HOLD.csv) and [four-volume review](../PlasmaBridge-R4/PURCHASE.md). No R4M price or availability is confirmed.

[All 95 decisions and unit prices](stock-review.csv) · [Original JLCPCB catalog](PlasmaBridge-R4-JLCPCB.csv) · [Board and BOM](../PlasmaBridge-R4/) · [Purchasing issue #44](https://github.com/jonahsaunders/planar-studio/issues/44)

**December 17, 2026 · USD · Engineering hold.** Of 26 flagged groups, 14 have stock for the specified part, one has the same device on a different reel, and eight have stocked candidates requiring engineering review. Three remain blocked by lead time, value or layout. No stock is reserved. The design BOM, parts fitted, safety limits and fabrication files are unchanged.

## Five-board cost

| Scope | Groups added | Parts cost added | Running parts subtotal |
| --- | ---: | ---: | ---: |
| Original JLCPCB lines with enough regular stock | 69 | $457.99 | $457.99 |
| Same parts including the confirmed Infineon ordering code and JST catalog correction | 14 | $651.97 | $1,109.96 |
| Same TI supervisor in the smaller reel | 1 | $12.27 | **$1,122.23 for 84 groups** |
| If all eight substitutions below qualify | 8 | $75.34 | **$1,197.57 for 92 groups** |
| D8, R367 and eight 4020 bleeders | 3 | Open | Excluded |

The 84-group subtotal already exceeds the $1,000 target with eleven groups outstanding. It includes bare ferrite **halves** and the finished Renco choke. It excludes PCB fabrication, placement, through-hole labor, transformer assembly, hardware, feeder losses, shipping, tariffs, taxes, handling and qualification. Use the board budget separately. Its allowances overlap this comparison.

**Why the price rose from the $944.28 catalog comparison.** Eleven exact-source lines cost $73.21 less in total than their displayed JLCPCB comparisons. T1/T2 add $132.77 because $96.63 was a zero-stock estimate. L1 and the auxiliary cores add $215.95 for two previously unpriced lines. The smaller TI reel adds $2.63. The 84-group subtotal omits $100.19 of estimates for still unresolved groups. All amounts are calculated before rounding. The comparison is useful for budgeting only.

## Same parts and ordering variants

The first 14 entries keep the specified part. The last changes reel size. Each quantity is for five boards. Click the supplier for the exact listing or search by the linked code. Stock is what the public page showed during the check. Pricing uses the indicated quantity break.

| R4 references | Source and part | Stock | Qty priced | Unit USD | Lot USD | Original lot USD |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Q201 | Infineon IPW65R019C7FKSA1 · [DigiKey](https://www.digikey.com/en/products/detail/infineon-technologies/IPW65R019C7FKSA1/5413714) | 712 | 5 | 23.05 | 115.25 | 139.49 |
| T1 T2 | TDK B66297G0000X187 · [Mouser](https://www.mouser.com/en/c/passive-components/ferrites/ferrite-cores-accessories/?accessory+type=EILP+102+Core+Set) | 86 | 20 | 11.47 | 229.40 | 96.63 |
| C324 C325 C344 C345 C364 C365 | Panasonic EEH-ZU1E471P · [DigiKey](https://www.digikey.com/en/products/detail/panasonic-industry/EEH-ZU1E471P/14114075) | 316 | 30 | 1.996 | 59.88 | 61.48 |
| C4 C8 | TDK B32652A3105J000 · [Mouser](https://www.mouser.com/en/ProductDetail/TDK/B32652A3105J000?qs=W0yvOO0ixfHRSdI3hqAklg%3D%3D) | 884 | 10 | 0.871 | 8.71 | 9.04 |
| U108 | Texas Instruments SN74HC21DR · [DigiKey](https://www.digikey.com/en/products/detail/texas-instruments/SN74HC21DR/562929) | 4,687 | 5 | 0.54 | 2.70 | 8.92 |
| J122 | JST B8B-PH-SM4-TB(LF)(SN) · [C495548](https://jlcpcb.com/parts/componentSearch?searchTxt=C495548) | 3,190 | 5 | 0.5855 | 2.93 | 8.88 |
| U5 | Diodes Inc. AP2112K-3.3TRG1 · [DigiKey](https://www.digikey.com/en/products/detail/diodes-incorporated/AP2112K-3-3TRG1/4470746) | 390,117 | 5 | 0.29 | 1.45 | 8.75 |
| C321 C341 C361 | Nichicon UUX2D100MNL1GS · [DigiKey](https://www.digikey.com/en/products/detail/nichicon/UUX2D100MNL1GS/3973983) | 823 | 15 | 0.57 | 8.55 | 8.72 |
| U8 U106 U113 U202 | Texas Instruments SN74LVC1G17DBVR · [Mouser](https://www.mouser.com/en/c/?q=SN74LVC1G17DBVR) | 680 | 20 | 0.14 | 2.80 | 8.70 |
| U115 | Vishay VO617A-3X016 · [DigiKey](https://www.digikey.com/en/products/detail/vishay-semiconductor-opto-division/VO617A-3X016/3340193) | 3,768 | 5 | 0.44 | 2.20 | 8.70 |
| C31 C32 C33 C34 C211 C212 | Murata GRM1885C1H221JA01D · [Mouser](https://www.mouser.com/en/ProductDetail/Murata-Electronics/GRM1885C1H221JA01D?qs=wkTplMQEP5E5DEUKvrPh1w%3D%3D) | 11,364 | 30 | 0.068 | 2.04 | 8.65 |
| R27 R28 | Yageo RC0402FR-0727RL · [Mouser](https://www.mouser.com/en/ProductDetail/YAGEO/RC0402FR-0727RL?qs=UOUeRUa%252B8Wlb37UyFHw9Bw%3D%3D) | 338,910 | 10 | 0.011 | 0.11 | 8.49 |
| L1 | Renco RL-1256-6-2200 · [DigiKey](https://www.digikey.com/en/products/detail/renco-electronics-inc/RL-1256-6-2200/22599392) | 21 | 5 | 25.25 | 126.25 | — |
| T321 T341 T361 | TDK B66291G0000X187 · [Mouser](https://www.mouser.com/en/c/passive-components/emi-filters-emi-suppression/ferrites/ferrite-cores-accessories/?series=ELP43%2F10%2F28) | 1,710 | 30 | 2.99 | 89.70 | — |
| U105 U112 U114 | Texas Instruments TPS3809I50DBVT · [DigiKey](https://www.digikey.com/en/products/detail/texas-instruments/TPS3809I50DBVT/306502) | 206 | 15 | 0.818 | 12.27 | 9.64 |

- **Q201** uses [Infineon’s ordering code](https://www.infineon.com/part/IPW65R019C7) for the same 650 V TO-247-3. Price the entire line at DigiKey. The original four JLCPCB units cannot fill five boards.
- **J122** keeps the same eight-position vertical header, JST suffix and harness. [The unavailable C495642 listing](https://jlcpcb.com/partdetail/JST-B8B_PH_SM4_TB_LF_SN/C495642) points to C495548. Verify the keyed end against the placement preview.
- **U105, U112 and U114** keep the I50 device and three-pin DBV package. [TI’s packing data](https://www.ti.com/lit/ds/symlink/tps3809.pdf) gives 250 per DBVT reel and 3,000 per DBVR reel. The price uses 15 pieces of cut tape. Confirm carrier orientation.
- **T1 and T2** need 20 E halves. The [DigiKey backup](https://www.digikey.com/en/products/detail/tdk/B66297G0000X187/4944738) showed 309 at $20.86 each for 20, or $275.15 for 24. Mouser’s $229.40 for 20 is lower. T321, T341 and T361 need 30 smaller halves. Retain X187 N87, the existing transformer work and [L1 fit checks](../PlasmaBridge-R4/READINESS.md).
- **U115** requires the wide 10.16 mm DIP and CTR bin 3. **C324/C325 and equivalents** need 12.8 mm maximum height clearance.

## Eight stocked alternatives needing review

| R4 references | Source and part | Stock | Qty priced | Unit USD | Lot USD | Original lot USD |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Q321 Q341 Q361 | ST STP9N60M2 · [C3280392](https://jlcpcb.com/parts/componentSearch?searchTxt=C3280392) | 96 | 15 | 0.9547 | 14.32 | 24.30 |
| D202 | Jingdao SMDJ150A · [C438180](https://jlcpcb.com/parts/componentSearch?searchTxt=C438180) | 1,560 | 5 | 0.2015 | 1.01 | 13.68 |
| R101 R102 R103 R104 R105 R106 R108 R109 R110 R111 R112 R113 | Yageo RT1206BRD0743KL · [C870739](https://jlcpcb.com/parts/componentSearch?searchTxt=C870739) | 13,469 | 60 | 0.0745 | 4.47 | 10.64 |
| C201 | KEMET R75MR433050H3J · [Mouser](https://www.mouser.com/en/ProductDetail/KEMET/R75MR433050H3J?qs=vmHwEFxEFR%252BY4TthEqff1A%3D%3D) | 139 | 5 | 5.86 | 29.30 | 9.75 |
| C210 | TDK C4532C0G2J103JT000N · [C342642](https://jlcpcb.com/parts/componentSearch?searchTxt=C342642) | 7,925 | 5 | 0.4798 | 2.40 | 8.72 |
| R324 R344 R364 | KOA Speer SR73W3ATTER430F · [C186687](https://jlcpcb.com/parts/componentSearch?searchTxt=C186687) | 2,847 | 15 | 0.4017 | 6.03 | 8.72 |
| D321 D323 D341 D343 D361 D363 | MCC ES1J-LTP · [C86560](https://jlcpcb.com/parts/componentSearch?searchTxt=C86560) | 10,219 | 30 | 0.0267 | 0.80 | 0.36 |
| C35 C36 | Panasonic ECW-FG2J225J · [DigiKey](https://www.digikey.com/en/products/detail/panasonic-electronic-components/ECW-FG2J225J/9858126) | 41 | 10 | 1.702 | 17.02 | — |

| Circuit | Evidence and next check |
| --- | --- |
| Q321, Q341, Q361 | [DigiKey](https://www.digikey.com/en/products/detail/stmicroelectronics/STP6N60M2/4357580) marks STP6N60M2 obsolete and recommends STP9N60M2. [ST](https://www.st.com/en/power-transistors/stp6n60m2.html) lists the old part as unsuitable for new designs and the [successor](https://www.st.com/en/power-transistors/stp9n60m2.html) as active. Both are 600 V TO-220. Typical gate charge rises from [8 nC at 4.5 A](https://www.st.com/resource/en/datasheet/stp6n60m2.pdf#page=3) to [10 nC at 5.5 A](https://www.st.com/resource/en/datasheet/stu9n60m2.pdf#page=3). Validate G-D-S lead form and tab, driver load, switching loss, clamp stress and temperature. |
| D202 | The BOM specifies SMDJ150A without a maker. C438180 is unidirectional, 150 V standoff, 3 kW, SMC, 243 V clamp at 12.3 A. Confirm breakdown range, pulse shape, repetition, polarity and protected device limits. Original price is a Littelfuse example. |
| R101–106 and R108–113 | 43 kΩ, 0.1%, 25 ppm/°C, 1206. The proposed 0.25 W part has less power margin than the [Vishay series](https://www.vishay.com/docs/28758/tnpw_e3.pdf#page=7). Each intact divider is six 43 kΩ parts plus 2 kΩ. For scale, 350 V across 260 kΩ gives 77.9 mW in each 43 kΩ part. This illustrative DC case does not cover temperature, transient or fault stress. Verify both sense chains. |
| C201 | 3.3 µF, ±5%, 400 V film, 27.5 mm pitch. The 0.8 mm lead fits the nominal 1.2 mm drill. [The 32 × 18 mm body](https://www.digikey.com/en/products/detail/kemet/R75MR433050H3J/12144289) is 0.5 mm longer than the footprint nominal. Check clearance, 33.1 mm height, pulse current and dv/dt. Mouser showed 139. DigiKey showed zero. Avoid silently relaxing the tolerance to ±10%. |
| C210 | 10 nF, 630 V C0G, 1812, ±5% in place of ±10%. Confirm manufacturer suffix, thickness, termination and snubber pulse capability. |
| R324, R344, R364 | 430 mΩ, 1%, 1 W, 2512, 100 ppm/°C. Confirm hot resistance, pulse overload, sense-trace error and current limit. |
| D321/D323, D341/D343, D361/D363 | [MCC ES1J-LTP](https://jlcpcb.com/partdetail/87737-ES1JLTP/C86560) keeps SMA DO-214AC, 600 V, 1 A and 35 ns. Verify test conditions, peak current, leakage, polarity and flyback clamp behavior. The added cost is $0.44 for the lot. |
| C35/C36 | Polypropylene, 2.2 µF, ±5%, 630 V DC, 27.5 mm pitch and 31.5 × 12 mm body. Verify ripple, fault energy, service life, leads and temperature. The $17.02 lot saves $38.98 against the earlier $56 component allowance. The original JLCPCB table had no price. |

## Three open purchasing decisions

| R4 references | Source and part | Stock | Qty priced | Unit USD | Lot USD | Original lot USD |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| D8 | MDE 30KP350A · [DigiKey Marketplace](https://www.digikey.com/en/products/detail/mde-semiconductor-inc/30KP350A/15196820) | 1,000 | 10 | 18.50 | 185.00 | 24.01 |
| R367 | Yageo RT0805BRD0722KL · [C865312](https://jlcpcb.com/parts/componentSearch?searchTxt=C865312) | 23,659 | 5 | 0.0410 | 0.21 | — |
| R41 R42 R43 R44 R45 R46 R203 R204 | Vishay CRMV2512AF330KFKEF · [DigiKey](https://www.digikey.com/en/products/detail/vishay-techno/CRMV2512AF330KFKEF/24881623) | 3,809 | 40 | 2.17680 | 87.07 | — |

1. **D8 has no confirmed quick small-lot source.** [Mouser](https://www.mouser.com/en/c/?q=30KPA350A) showed the specified Littelfuse part in an 800-piece minimum at $15.91 each. Seek a five-piece quote through JLCPCB first. DigiKey Marketplace showed 1,000 of the MDE part but about 56 days to ship, noncancelable, with the first price at ten. Both are unidirectional 350 V, 30 kW, axial P600. [MDE](https://www.mdesemiconductor.com/wp-content/uploads/2015/10/30KP-Series-RoHS-12-9-13.pdf#page=3) specifies 389 V minimum breakdown and 564 V at 53 A versus [Littelfuse](https://www.digikey.com/en/products/detail/littelfuse-inc/30KPA350A/11504403) at 391 V and 567 V at 53.4 A. Verify pulse waveform, protected-device margin and fit at 20 mm pitch with 1.8 mm drills. Exclude CA bidirectional versions.
2. **R367 has no selected 21.9 kΩ MPN.** The 22.0 kΩ candidate is 0.1%, 0805. With the installed 68 kΩ R366, the nominal factor 1 + R366/R367 changes from 4.1050 to 4.0909 (−0.344%). This is a divider calculation only. Check FX3 startup, regulation and protection corners before changing the value.
3. **R41–46 and R203–204 need a 4020 source or a layout change.** No confirmed stock of HVC4020V3303FET. Request an exact [Ohmite HVC4020](https://www.ohmite.com/assets/images/res-hvc.pdf) quote for 40 plus placement loss. Existing 4020 pad centers are 9.625 mm apart with 8.15 mm between inner edges. The stocked 6.35 mm class Vishay 2512 body cannot bridge that gap and its 1 W rating is lower than the 1.5 W family rating. Its price is for a redesign only. Review both three-resistor OUT_P chains and the two-resistor P_CAP chain for working and surge voltage, creepage, derating, discharge time and single faults. Regenerate CAD, DRC and assembly files if changed.

## Where to look for further savings

| R4 references | Source and part | Stock | Qty priced | Unit USD | Lot USD | Original lot USD |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| D3 D4 D5 D6 D7 D201 | AnBon ASYD010170C · [C50132425](https://jlcpcb.com/parts/componentSearch?searchTxt=C50132425) | 160 | 30 | 1.5775 | 47.33 | 197.99 |
| U107 | Chipanalog CA-IS3840LWW · [C20598893](https://jlcpcb.com/parts/componentSearch?searchTxt=C20598893) | 638 | 5 | 2.0394 | 10.20 | 44.09 |
| R321 R341 R361 | Stackpole RMCF2512FT330K · [DigiKey](https://www.digikey.com/en/products/detail/stackpole-electronics-inc/RMCF2512FT330K/6265442) | 2,966 | 15 | 0.133 | 2.00 | 0.42 |

- **Keep the Wolfspeed diodes for now.** The largest opportunity is $150.66 across 30 parts. Both are 1,700 V, 10 A class TO-247-2 SiC diodes. At 1,700 V and 25 °C the maximum leakage rises from [18 µA for Wolfspeed](https://assets.wolfspeed.com/uploads/2024/02/Wolfspeed_C6D10170H_data_sheet.pdf#page=2) to [100 µA for AnBon](https://atta.szlcsc.com/upload/public/pdf/source/20250806/ABC4E6CADAB77B606F547AF5E29C3A01.pdf#page=2). At 800 V and 1 MHz the typical capacitance rises from 53 to 60 pF. Check pin order, tab, surge waveform, mounting, hot leakage, commutation and measured losses in both the rectifier and D201 roles. Even applying this entire saving to the 92-group scenario leaves $1,046.91 before the three open groups and manufacturing.
- **Keep U107.** The $33.89 potential discount for [CA-IS3840LWW](https://e.chipanalog.com/products/interface/digital/rdi/945) requires an isolation design review. Compare the [TI DWW device](https://www.ti.com/lit/ds/symlink/iso7840.pdf) for pin map, 16.375 mm pad-row spacing, insulation certification, working voltage, surge, creepage, transient immunity, rail limits, low fail state and timing. The low price alone does not establish equivalence.
- **Watch R321/R341/R361.** C620879 showed 21 for 15. It is the only otherwise covered group below twice nominal demand. The Stackpole backup is a 330 kΩ, 1%, 1 W 2512 for the startup paths only. Verify its voltage and pulse limits. It cannot be used on the 4020 bleeder pads.
- The other regularly stocked groups costing at least $9 per lot are marked for retention in the CSV. This includes the bridge transistors, gate drivers, wide-body isolators, comparators, switches, flyback controllers and indicators.

### Avoiding distributor handling on small lines

These JLCPCB options **replace** corresponding exact-source rows above if approved. They cannot be added to their savings again. Unit prices use standard stock, excluding idle offers.

| R4 | JLCPCB candidate | Shown | Unit USD | Lot USD | Review |
| --- | --- | ---: | ---: | ---: | --- |
| U108 | [Nexperia 74HC21D,653 · C5617](https://jlcpcb.com/parts/componentSearch?searchTxt=C5617) | 116,317 | 0.2136 | 1.07 | [Dual four-input AND](https://www.nexperia.com/products/analog-logic-ics/logic/gates/and-gates/serie/74hc21/), SO14. Verify timing, input thresholds and pin map. |
| U8, U106, U113, U202 | [Nexperia 74LVC1G17GV,125 · C6076](https://jlcpcb.com/parts/componentSearch?searchTxt=C6076) | 2,416 | 0.1259 | 2.52 | [GV, SOT753](https://assets.nexperia.com/documents/data-sheet/74LVC1G17.pdf#page=3). Check both pad patterns, partial power-down, thresholds and propagation in the permit path. |
| C31–34, C211, C212 | [TDK CGA3E2NP01H221JT0Y0N · C694226](https://jlcpcb.com/parts/componentSearch?searchTxt=C694226) | 961 | 0.0371 | 1.11 | 220 pF, 50 V, NP0, ±5%, 0603. Verify timing and termination. |
| R27/R28 | [Uni-Royal 0402WGF270JTCE · C25100](https://jlcpcb.com/parts/componentSearch?searchTxt=C25100) | 351,088 | 0.0012 | 0.01 | 27 Ω, 1%, 0402. Check USB signal integrity and power rating. |

The original JLCPCB minimums or estimates for these four lines total $34.77. Exact distributor parts cost $7.65. The four alternative JLCPCB lines cost $4.71 before extra placements, feeder fees and qualification. Keep the original parts if the extra procurement cost is small. The [Panasonic alternative for C4/C8](https://www.digikey.com/en/products/detail/panasonic-electronic-components/ECW-FD2W105J/3844563) showed 77,244 at $0.669 for ten. Its 1 µF ±5%, 450 V DC rating, 15 mm pitch and 17.5 × 7.8 mm body merit review only if the original goes short.

## How to use the numbers

1. Start with the [R4 population](../PlasmaBridge-R4/BOM/Renco-population.csv). The [review CSV](stock-review.csv) joins every original group to the actual reference designators, land patterns, original catalog status, supplier, reviewed MPN, price tier, stock and check needed. A positive difference means a lower comparison cost. A blank means the original price is unknown. The comparison lot uses the quantity shown, including ten for D8. Only the subtotal column can be summed for the 84 covered groups. It keeps the original part for the two cost studies and the watch line.
2. Request a fresh five-board quote including placement overage, package orientation and assembly acceptance. Confirm particularly whether the assembly house will handle through-hole parts, core hardware and magnetic work. Distributor counts are public listings, with no reservation or guarantee of transfer into JLCPCB inventory.
3. Ask JLCPCB to price the exact sources through [Global Sourcing](https://jlcpcb.com/features/global-sourcing-parts) or confirm an acceptable [consignment plan](https://jlcpcb.com/help/article/consignment-part-terms-conditions). JLCPCB restricts combining preordered parts with globally sourced or consigned stock. Get an order-specific sourcing plan before buying. Shipping and handling can consume small price differences.
4. Leave the [engineering hold](../PlasmaBridge-R4/READINESS.md) in place. Purchasing evidence does not demonstrate equivalent performance, establish electrical safety or authorize fabrication or energization.
