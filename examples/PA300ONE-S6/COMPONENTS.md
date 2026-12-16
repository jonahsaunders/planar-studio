# Component selection for PA300ONE S6

**Engineering hold** · [21 changed positions](review/changes.json) · [Assembly population](review/population.csv) · [Candidate fit results](review/assembly/virtual-overlays.csv)

## Changes in the schematic and layout

| References | Qty | Proposed device | Decision and remaining check |
|---|---:|---|---|
| R41–R46, R203, R204 | 8 | [Ohmite HVC4020](https://www.ohmite.com/assets/images/res-hvc.pdf?r=false), 330 kΩ, 1% | All remaining populated axial resistors move to 4020. HVC4020V3303FET is a proposed ordering code derived from the series table. Confirm the exact code, price, terminations and availability with Ohmite. |
| C321, C341, C361 | 3 | [Nichicon UUX2D100MNL1GS](https://www.nichicon.co.jp/english/series_items/catalog_pdf/e-uux.pdf), 10 µF, 200 V | 10 × 10 mm SMT aluminum. The catalog ripple limit is 64 mA at 120 Hz and 105 °C. Verify the actual RMS current by frequency, temperature and worst input condition. |
| C322, C342, C362 | 3 | [Panasonic EEE-FK1V220R](https://na.industrial.panasonic.com/products/capacitors/aluminum-electrolytic-capacitors/lineup/aluminum-electrolytic-capacitors-surface-mount-type/series/88994/model/89568), 22 µF, 35 V | 5 × 5.8 mm bias supplies. Review startup, hold-up, ripple and polarity. Catalog mapping C336199. |
| C324/325, C344/345, C364/365 | 6 | [Panasonic EEH-ZU1E471P](https://na.industrial.panasonic.com/products/capacitors/polymer-capacitors/lineup/polymer-hybrid-aluminum-electrolytic-capacitor/series/142648/model/142845), 470 µF, 25 V | 10 × 12.5 mm hybrid cans. Two per output with local return vias. Lower ESR can change damping, loop response and inrush. Check current sharing and temperature individually. |
| J120 | 1 | [JST B4B-PH-SM4-TB(LF)(SN)](https://www.jst.com/wp-content/uploads/2025/06/ePH.pdf) | Four-position vertical PH, 2 mm pitch, C160354. Keeps the stop and arm contact order and insertion direction. Two soldered hold-downs have no electrical pin numbers. Verify peel strength, harness restraint, reflow and connector engagement. |

The 4020 geometry keeps the original resistor networks. Each land is 1.475 × 5.30 mm on 9.625 mm centres. The 8.15 mm nominal pad gap leaves margin to the 5.5 mm local rule that constrained smaller packages. The series rating of 1.5 W requires suitable thermal conditions. Check voltage sharing, overload, derating, surface contamination and actual creepage across the installed part. The board rule alone cannot qualify insulation.

### Five capacitors remain through-hole

| References | Value and candidate | Reason to retain |
|---|---|---|
| C4, C8 | 1 µF, 250 V · B32652A3105J000 | Link current, ESL and pulse capability |
| C35, C36 | 2.2 µF, 630 V · B32774P6225J000 | Bus voltage, ripple and clearance |
| C201 | 3.3 µF, 400 V · B32654A4335J000 | Repetitive discharge, peak current and dV/dt |

I could not verify an equivalent single SMT part for these five positions. The [WIMA SMD-PPS selection table](https://www.wima.de/wp-content/uploads/media/e_WIMA_SMD_PPS.pdf) stops at 0.47 µF in its 250 V column. Parallel banks change loop inductance and current sharing. A ceramic bank would also need a capacitance curve at operating bias. Retain the film parts until a candidate meets the energy, fault, ripple, life and physical requirements. The existing film candidates still need qualification.

## Connector fit

The remaining four headers use 20 holes in 2.0 mm laminate. Their [XH](https://www.jst.com/wp-content/uploads/2025/06/eXH.pdf) and [VH](https://www.jst-mfg.com/product/pdf/eng/eVH.pdf) drawings specify 1.6 mm or less. The nominal holes fit the drawing intervals, but applying the general [JLCPCB capability range](https://jlcpcb.com/capabilities/Capabilities) extends beyond them. See [hole limits](review/assembly/connector-fit.csv) and [rigid lead sections](review/assembly/board-fit.csv). The kinked XH lead models intersect the bore at depth in three positions. Mechanical compliance and production fit require confirmation.

| Port | Alternative reviewed | Disposition |
|---|---|---|
| J118 | S6B-XH-SM4-TB | Best next conversion. No component overlap at the projected contacts. Its side entry redirects the harness. Check plug access, cable bend, strain and retention in the enclosure before changing the interlock interface. |
| J8 | S3B-XH-SM4-TB | Side entry overlaps 11 controller components at this location. Moving it requires rerouting that area. |
| J122 | Eight-way XH | No exact SMT version verified in the cited XH selection. Keep the existing interface pending a compatible header or harness change. |
| J121 | Three-way VH, 3.96 mm | No verified equivalent SMT option with the required coil-path current and mechanical retention. Keep the interface on hold. |

## D²PAK review

All eight installed MOSFET footprints remain unchanged. The [placement test](tools/fit_options.py) aligns the midpoint of gate and source while preserving their order. It also checks four candidate body rotations. This is a generic TO-263-3 tab-pin-2 courtyard against modeled neighboring parts. An apparent fit cannot establish a land pattern, electrical clearance, thermal path or service access.

| Positions | Fitted part | D²PAK candidate | Result |
|---|---|---|---|
| Q321, Q341, Q361 | [STP6N60M2](https://www.st.com/resource/en/datasheet/stp6n60m2.pdf) | [STB6N60M2](https://www.st.com/resource/en/datasheet/std6n60m2.pdf) | Closest match. Same family, 600 V, 4.5 A and 1.2 Ω maximum. Gate-to-source span stays 5.08 mm. Each aligned courtyard intersects its local diode, D321, D341 or D361. |
| Q1–Q4 | [IRFP4868PBF](https://www.infineon.com/part/IRFP4868) | [IXFA72N30X3](https://www.littelfuse.com/assetdocs/littelfuse-discrete-mosfets-ixfa72n30x3-datasheet?assetguid=a7dc041c-d643-42db-b8fa-3c8eacfc3472) | 300 V candidate with 19 mΩ maximum versus 32 mΩ. Gate-to-source span changes from 10.90 to 5.08 mm. Q1 and Q3 clear the initial screen. Q2 and Q4 overlap R4 and R8. |
| Q201 | IPW65R019C7 | [IPB65R045C7](https://www.infineon.com/part/IPB65R045C7) | Reject for this revision. The [650 V C7 family table](https://www.infineon.com/assets/row/public/documents/24/45/infineon-productbrief-650v-coolmos-c7-pb-en.pdf) lists 45 mΩ versus 19 mΩ. That gives 2.37 times the conduction loss estimate at equal RMS current using rated maxima. The aligned courtyard also overlaps C201. |

The three ST parts merit the first thermal layout study. A surface-mounted drain tab moves heat rejection to the PCB and adds a switching surface. Compare junction temperature, copper spreading, insulation, gate charge, switching energy, common-source inductance, transient safe operating area and avalanche stress before choosing a replacement. A current rating at controlled case temperature does not establish board capability.

## Assembly cost

S6 moves 21 of 46 through-hole placements to the existing front stencil. Of the remaining 25, five are film capacitors, four are headers, eight are MOSFETs and eight are other parts. The separate six custom magnetics still require assembly. JLCPCB labor savings depend on the second process, sourcing and batch size. The hybrid capacitors and specialty resistors can offset those savings. [The catalog audit](review/summary.json) has 53 unmatched placements. A blank code means it needs sourcing review. No price reduction, inventory reservation or vendor approval is assumed.
