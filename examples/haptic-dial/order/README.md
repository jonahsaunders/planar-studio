# JLCPCB fabrication and assembly

Submit two separate projects. The STM32 and motor driver are part of the stator assembly. The second PCB carries the angle sensor underneath the shaft. These are prototype files. Obtain a CAM review and check parts allocation before paying for a run.

| Selection | Main stator B2 | Encoder A |
|---|---|---|
| Fabrication | [Stator-Gerbers.zip](Stator-Gerbers.zip) | [Encoder-Gerbers.zip](Encoder-Gerbers.zip) |
| Assembly | [Stator-BOM.csv](Stator-BOM.csv) and [Stator-CPL.csv](Stator-CPL.csv) | [Encoder-BOM.csv](Encoder-BOM.csv) and [Encoder-CPL.csv](Encoder-CPL.csv) |
| Board | 96 × 115 mm, 1.6 mm FR-4, six copper layers | 40 × 40 mm, 1.6 mm FR-4, two copper layers |
| Copper | 1 oz outer, 0.5 oz inner, JLC06161H-7628E study stack | 1 oz |
| Finish | ENIG, resin-plugged and copper-capped vias | ENIG or lead-free HASL, tented vias |
| Mask and marking | Green both sides, white top legend | Green both sides, white top legend |
| Top assembly | 37 placements, including three 0 Ω isolating links | 5 placements |
| Hand connections | J2 sensor wires and temporary J3 programming probe | J1 sensor wires |

## Review before checkout

1. Upload each Gerber ZIP intact. Check the stator's layer order GTL, G1, G2, G3, G4, GBL. Verify the Ø24 mm central routed opening, four Ø3.2 mm mounting holes, two Ø0.65 mm USB locating holes and four plated shell slots. Keep both motor faces free of labels, balancing copper and extra solder openings under the rotors. The encoder has four Ø3.2 mm mounting holes.
2. **Specify filled and plated-over vias on the stator.** A Ø0.25 mm finished drill connects the exposed pad of U2 to ground. Ordinary open or tented via-in-pad construction can wick solder. Confirm the process with the fabricator using the [JLCPCB via-in-pad guide](https://jlcpcb.com/help/article/via-in-pad-pofv-guide). Confirm both Ø0.25/0.55 mm control vias and Ø0.30/0.70 mm motor vias. Review the stencil windows over U2's exposed pad.
3. Select top-side assembly. Ask for tooling rails or panelization as needed for edge clearance. Preserve the USB-C overhang when depanelizing. Verify whether the assembler will solder J1's through-hole shield tabs. Inspect or hand-finish them before using the socket. The BOM includes R1–R3. For an isolated first article, mark all three DNP together and fit after the [unloaded checks](../ASSEMBLY.md#first-power), or remove the installed links before those checks.
4. Use the [top view](../review/Stator.png) to check the placement preview. Units are millimetres from the lower-left corner of each board. The CPL angles use KiCad conventions. Verify actual pin 1 and correct any supplier library rotation offset. U1 is at (34, 12.5), pin 1 upper left. U2 is at (48, 15.5), pin 1 lower right. U3 and D1 face pin 1 toward the lower left. U4 and U5 have pin 1 upper left. J1 opens toward the bottom edge. The encoder U1 is at (20, 20), pin 1 upper left.
5. Confirm all codes in the [parts list](../Parts.csv) against the live assembly catalogue. Extended parts, consignment or preordering may be needed. Check the exact STM32 LQFP package, 3 × 3 mm STSPIN233, CH340N SOP-8, receptacle land pattern, capacitor ratings and AS5600-ASOM. Reject automatic pin-incompatible substitutions.
6. Request electrical test and check all three phase resistances independently. Flying-probe continuity alone cannot catch shorted turns within the shared winding net. The [Gerber audit](../review/gerbers.json) checks the supplied artwork. Re-run it after any change to the design.
