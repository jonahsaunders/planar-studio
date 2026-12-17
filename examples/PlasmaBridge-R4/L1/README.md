# L1 · Finished Renco choke

[R4M](../R4M/README.md) retains this finished choke. Review the inherited [impedance](../R4P/review/L1-impedance.csv) and [stress](../R4P/review/L1-stress.csv) calculations together with the [retention questions](../R4M/review/factory-review.csv). Physical qualification and a current quotation remain open. The price below belongs to the original R4 estimate.

**Selected part** — [Renco RL-1256-6-2200 at DigiKey](https://www.digikey.com/en/products/detail/renco-electronics-inc/RL-1256-6-2200/22599392), 5594-RL-1256-6-2200-ND. One part per board. The [priced BOM](../BOM/priced-Renco-HOLD.csv) uses $25.25 each at quantity five. Supplier availability and pricing are snapshots. No additional winding materials are required for L1.

[![Nominal Renco body in the R4 3D model](../review/Renco.png)](../review/Renco.png)

| [Renco catalog, pages 1 and 10](https://standexedge.com/wp-content/uploads/sites/3/2025/10/RL-1256_0.pdf) | Specification |
| --- | --- |
| Inductance | 2.2 mH ±10% measured at 10 kHz, 0.1 V RMS |
| DC current at 5% inductance drop | 5.7 A |
| Current for approximately 40 °C rise at 25 °C ambient | 7.2 A |
| DCR | 0.270 Ω maximum |
| Envelope and weight | Ø50.8 mm × 38.1 mm maximum, 220 g |
| Leads | Ø1.22 mm, approximately 35.56 mm apart |

The PCB uses pin 1 on RECT_P and pin 2 on OUT_P. The [local model](../models/L1_Renco.wrl) represents the body, bore and terminals. A mounting hole alone does not qualify the 220 g assembly. Confirm the sample dimensions, tolerances, board reinforcement, insulated retention, mechanical clearance, winding insulation, thermal rise and hot DC bias behavior.

The 10 kHz characterization cannot establish loss or useful impedance at the actual ripple spectrum. Check self-resonance, AC loss, nearby coupling and transient stress. The 500 V DC winding-to-core production test does not establish continuous working voltage. [Track qualification](https://github.com/jonahsaunders/planar-studio/issues/42).

[Main review](../README.md) · [Readiness](../READINESS.md)
