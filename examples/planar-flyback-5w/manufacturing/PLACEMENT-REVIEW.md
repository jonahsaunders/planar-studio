# A11 assembly review

The [electronic BOM](BOM-JLCPCB.csv) and [placement file](CPL-JLCPCB.csv) contain 28 matching references, including two through-hole connectors. T1 and mounting hardware are excluded. Use the [master parts list](BOM-MASTER.csv) for MPNs and catalog links. Keep the purchased ferrite separate from PCBA procurement.

| Ref | Component | LCSC | X, Y from lower left (mm) | Top-side orientation to verify |
|---|---|---|---|---|
| D5 | Everlight 19-217/Y5C-AP1Q2/6T, yellow | C2986063 | 12.8500, 82.4500 | Cathode left, PGND |
| D6 | Bright LED BL-HGK36G-AV-TRB, green | C5123500 | 31.0000, 11.9500 | Cathode left, GND_ISO |
| R9 | UNI-ROYAL 0603WAF3302T5E, 33 kΩ | C4216 | 12.8125, 80.0500 | Nonpolar |
| R10 | UNI-ROYAL 0603WAF2201T5E, 2.2 kΩ | C4190 | 30.9625, 14.6500 | Nonpolar |
| R1 | UNI-ROYAL 0603WAF6203T5E, 620 kΩ | C23219 | 12.5000, 76.0000 | Nonpolar |

**Release hold.** The above zero-degree placements use centered footprints. With J1 above J2, both LED cathodes must land on left pad 1. Verify LED polarity from the part drawing and tape marking, body centering, actual lands and angle in the supplier preview. Do not infer diode orientation from color. Confirm part availability and assembly eligibility, especially R1, identified from LCSC. Existing stock records refer to earlier revisions.

The [placement checks](../evidence/audit/placement-checks.json) cover 50 saved catalog pad centers, eight manufacturer land references, two R7 same-series references and four provisional LED pad centers. These tests detect changes to the proposed frames, but cannot prove the factory library matches them. Check connector entry faces outward. Inspect every polarized part, U1 pin 1, C3/C7/C8, R6 package and R7 rating.

[Top assembly](../evidence/audit/board-3d-top.png) · [Footprint drawing](assembly-top.svg) · [Core installation](CORE-ASSEMBLY.md) · [Test plan](PROTOTYPE-TEST-PLAN.md)
