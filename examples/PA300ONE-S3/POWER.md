# Auxiliary power and cost

**Allocation only.** Three single-output flybacks keep separate upstream protection. S3 studies 115–125 V DC on three distinct inputs. The old 36–160 V module range and reinforced rating do not carry over. The shared input return is AUX_RET at J12. The outputs use PRI_GND. Neither connects to DGND, SEC_GND or H_RET.

| Input | New parts | Output and 20 W allocation | Loads and open evidence |
|---|---|---|---|
| J9 AUX1 | U321, Q321, T321, D324 | VHOT 5.1 V, 3.92 A | U3, U8, hot-side guard, U201–204, J4, J112, J118, J120. Verify brownout, reset, logic limits and external loads. |
| J10 AUX2 | U341, Q341, T341, D344 | BIAS 15 V, 1.33 A | U1/U2, bootstrap networks and J4. The [IRFP4868](https://www.infineon.com/part/IRFP4868) typical 180 nC at 10 V gives a charge scale of 94 mA for four gates at 130 kHz. Actual 15 V charge, peak current, quiescent draw and UVLO margin are open. |
| J11 AUX3 | U361, Q361, T361, D364 | P_12V 12 V, 1.67 A | J121 pilot, D101, U205 and bypass. Pull-in, release, cable drop and simultaneous driver loads are unknown. |
| J12 | Input grounds and T321/341/361 pin 3 | Common return | A lost branch must not backfeed another. A broken common return is a shared fault. |

The old pin 1 maps to each transformer pin 1, pin 2 to the input return, pin 4 to the output rectifier cathode and pin 5 to the transformer secondary return. Remote and trim pins 3 and 6 were unused. J4 retains VHOT, PRI_GND, EXT_EN and BIAS for observation. [Pin ledger](review/pin-change.csv).

### Load margins

At an assumed 80% conversion efficiency the branches require 75 W at full allocation, 0.652 A combined at 115 V excluding startup. The 940 µF output reservoirs store about 12, 106 and 68 mJ respectively at nominal voltage. A 1 A step lasting 100 µs loses about 106 mV before ESR and loop response. These scales do not establish continuous or transient compliance.

The 330 kΩ startup resistor and 22 µF bias reservoir give an ideal unloaded rise to 21 V in about 1.40 s at 120 V. Verify cold startup, takeover by the bias winding, open and short loads, repeated start, restore sequence, undervoltage, reverse powering and release of the external pilot. Preserve independent interruption and monitoring during shutdown. Rail-valid detection and physical failure response remain unqualified.

BIAS centerlines increased from 197.25 to 514.30 mm including branches. A single 0.5 m path at 1.15 mm by 70 µm would be about 0.107 Ω at 20 °C before vias and return. This is a scale estimate. VHOT and P_12V centerlines fell from 758.22 and 458.24 mm to 557.58 and 380.75 mm. Grouping protected inputs at the lower edge avoids taking an extra isolated branch through the controller region at the expense of longer gate supply distribution.

### Design screen

[TI TIDA-01503](https://www.ti.com/tool/TIDA-01503) demonstrates 20 W total at different output references. S3 uses three [UCC28704DBVR-1](https://www.ti.com/lit/ds/symlink/ucc28704.pdf) cells, [STP6N60M2](https://www.st.com/resource/en/datasheet/stp6n60m2.pdf) switch candidates, ES1J bias and clamp diodes, SMCJ110A suppressors and [SK1010C](https://www.digikey.com/en/products/detail/nextgen-components/SK1010C/15929893) rectifiers. All lands and the staggered TO-220 lead form are provisional. NTC is unused. No thermal shutdown credit is taken.

The [384-corner screen](simulation/aux-corners.csv) assumes 300 µH ±10%, 0.43 Ω current sense, CS and VS limits, two switching-frequency ceilings, opposing divider errors of 1%, two diode drops, two inputs and 80% conversion. The same error sign sets the shunt and upper divider corner. Allowing 1 µs after ideal conduction and demagnetization gives an energy-rate bound of 23.15–34.20 W. This calculation omits closed-loop limits, valley timing, loss, startup and dynamics. It cannot certify 20 W delivery.

| Rail | Illustrative regulation range | Ideal secondary current peaks | Critical issue |
|---|---:|---:|---|
| VHOT | 4.64–5.43 V | 24.9–27.6 A | Extends beyond the request model's 4.85–5.35 V range. Reconcile logic limits and post-regulation. |
| BIAS | 14.26–15.54 V | 9.0–10.0 A | Verify far-end driver and bootstrap at temperature. |
| P_12V | 11.34–12.47 V | 11.1–12.3 A | Pilot inrush, clamp and release remain unknown. |

A 10 A diode designation alone cannot establish repetitive peak current, junction temperature or surge margin. Verify reverse recovery, capacitor ripple, switch SOA, repetitive clamp energy and hot winding resistance. Generic passives need exact orderable parts and dimensional checks.

### Magnetics and alternatives

T20 is an interface envelope. Ratios in primary, secondary, bias order are 60:4:12, 60:11:12 and 60:9:12. Pins 1, 3 and 5 are dotted. The 300 µH hypothesis implies 83.3 nH per turn squared. A hypothetical 40 mm² effective area reaches 0.253 T in the peak-current screen. No gap, bobbin, core, winding or insulation system is approved.

| Alternative | Planning input | Decision |
|---|---|---|
| Repeated custom wound | $8.50 each before installation | CAD selection. Measure leakage, capacitance, bias, window fill, gap scatter, AC copper loss, core loss, temperature, insulation, retention, inspection and yield. |
| Catalog magnetics | $6–12 sensitivity only | Prefer if the same tests pass. No exact three-ratio set verified. |
| Printed auxiliary | Unknown, stack and tooling dependent | Sixty primary turns plus two other windings compete with isolation and returns. Requote the full panel for extra layers or area. No demonstrated saving. |
| Supervisor plus shared 40 W converter and two local bucks | Illustrative $26.87 + $34 + 2 × $7 = $74.87 installed | Reject. One failure could remove both rails and change the J9–J12 contract. The [LMR33630](https://www.ti.com/product/LMR33630) is a downstream 36 V maximum candidate only. Each buck includes a $1.50 shielded-inductor allowance. Printed options have no proven cost or loss advantage. |

Keep T1 printed and L1 custom. L1 stores 17.6 mJ at 4 A. [T2 audit](magnetics/screen.json) found an 836.51 mm four-turn primary, about 76.3 mΩ at 20 °C. The hypothetical insulated 196-turn secondary remains outside the copper stack. The 420 mm² window estimate, 0.219 T DC bias and conservative 0.386 T additive stress flag preclude release. See the [S2 assumptions](../PA300ONE-S2/REVIEW.md).

### Five-card decision

The [paired cost ledger](review/cost-ledger.csv) accounts for each reference including exclusions. The [model](tools/cost.py) uses the handoff's $190.16 module snapshot, $856.46 and $644.09 five-board pricing, and editable planning allowances. Sufficient same-quantity stock, outsourced winding bids and an [assembly quote](https://jlcpcb.com/help/article/pcb-assembly-price) were unavailable. The handoff's $157.63 savings assumed $75 installed with no other changes.

| USD per card at five | S2 | S3 |
|---|---:|---:|
| Board | 171.292 | 128.818 |
| Shared fitted parts and custom magnetics | 487.254 | 487.254 |
| Auxiliary parts and fitting | 191.720 | 74.622 |
| Auxiliary test | 2.00 | 6.00 |
| Setup and common QA | 41.00 | 41.00 |
| Card | 893.27 | 737.69 |

S3 auxiliary materials total $50.91, including $25.50 for wound units. Allowances add $0.055 per SMT, $0.52 per THT, $1.80 per custom magnetic install, 3% on estimated material and $0.12 per missing catalog ID. S2 module pricing is used as given with fitting and test added separately. The $115 lot setup, $18 common QA and other rates are assumptions. The [79 sourcing gaps](review/sourcing-gaps.csv) cover 73 unmatched placements and six custom magnetics. Custom magnetics are costed separately from the placement CPL.

[Five, ten and fifty-card sensitivities](review/cost-by-lot.csv) hold unit rates constant and amortize setup only. Projected savings of $155.57 per card leave $777.86 for incremental engineering, qualification or tooling across the first five. At $20 per auxiliary winding the saving drops to about $600 per lot. At $60 it reverses. [Sensitivity](review/cost-risk.csv). Under these assumptions the $75 target requires about $6.68 or less per auxiliary winding.

Complete installation cost equals the card plus [equipment](equipment.csv), integration, cooling, chamber, test, freight and tax. Those amounts, certification and flight development remain unknown.
