# JLCPCB prototype order · Revision C

Use [Stator-Gerbers.zip](Stator-Gerbers.zip) for fabrication. For top-side assembly upload **one** of the two bills of materials below with **[JLC-CPL.csv](JLC-CPL.csv)**. Each BOM covers all 51 placements, including the encoder readout. Both use the same six-layer PCB, coils, rotor and firmware.

| U6 option | JLCPCB part | Upload with the common placement file |
|---|---|---|
| TI LDC5071EPWRQ1 · alternate | [C35825739](https://jlcpcb.com/partdetail/TexasInstruments-LDC5071EPWRQ1/C35825739) | [JLC-LDC5071-BOM.csv](JLC-LDC5071-BOM.csv) |
| TI LDC5072EPWRQ1 · original | [C32577368](https://jlcpcb.com/partdetail/TexasInstruments-LDC5072EPWRQ1/C32577368) | [JLC-BOM.csv](JLC-BOM.csv) |

Check the **available order quantity** against your build size before selecting a BOM. If the original shows preorder, choose the alternate when available. The silkscreen and 3D view identify the original LDC5072. Both parts use the PW 16-pin TSSOP with 0.65 mm pitch. Confirm the selected U6 part code in the assembly preview. Never combine the BOMs. [Stator-BOM.csv](Stator-BOM.csv) and [Stator-CPL.csv](Stator-CPL.csv) mirror the original design.

| Item | Selection |
|---|---|
| Board | 116 × 143 mm, 1.6 mm FR-4, six layers, 1 oz outer and 0.5 oz inner copper |
| Finish | ENIG, green mask on both sides, white top legend, resin-filled copper-capped vias |
| Layer order | GTL, G1, G2, G3, G4, GBL. Both drill files use the same lower-left datum as the CPL. |

**Before paying**, request CAM and assembly review. The motor study uses the JLC06161H-7628E nominal stack. Confirm dielectric heights and copper thickness before fabrication. The sensor is sensitive to the distances between layers. Check the Ø24 mm centre cutout, four Ø3.2 mm mounts, the USB locating holes and shield slots. Require [filled and plated-over vias](https://jlcpcb.com/help/article/via-in-pad-pofv-guide) throughout, including Ø0.25/0.55 mm control vias and Ø0.30/0.70 mm winding vias. Review the exposed pad stencil for U2 and the vias in component pads.

Preserve the copper and mask under the full rotor. Do not add copper balancing, order numbers, metal labels or test features within the swept region. Ask about panel rails and shell soldering for J1. Check the [top render](../review/Stator.png) and all pin-1 orientations. CPL positions in millimetres include U1 at (44, 12.5), U2 at (58, 15.5) and U6 at (33, 27) with pin 1 at upper right. Finish J1 shield joints if needed.

Check availability, minimum quantities and library rotations for every part before ordering. Use matched [330 pF NP0 capacitors](https://jlcpcb.com/partdetail/YAGEO-AC0603JRNPO9BN331/C605209) at C19 and C20.

For the first article, mark R1–R3 DNP together in the assembly preview or remove all three before first power. Fit them only after the [isolated checks](../ASSEMBLY.md#first-power). Request electrical testing. An ordinary continuity test cannot verify turn spacing on a single winding net.
