# JLCPCB order guide

Use two separate orders. Order the A2 stator and the original A encoder. The updated stator has a 19 mm front extension for the controller. Buy the B-G431B-ESC1 separately and fit it after fabrication. Re-exporting only the Planar Studio preset would lose those details.

| Selection | [Stator-Gerbers.zip](Stator-Gerbers.zip) | [Encoder-Gerbers.zip](Encoder-Gerbers.zip) |
|---|---|---|
| Service | Bare PCB, no assembly | PCB plus single-sided top SMT assembly, or hand assembly |
| Expected dimensions | 96 × 115 mm | 40 × 40 mm |
| Material | FR-4, 1.6 mm, six layers | FR-4, 1.6 mm, two layers |
| Copper | 1 oz outer, 0.5 oz inner, JLC06161H-7628E | 1 oz |
| Mask and marking | Green both sides, white top legend | Green both sides, white top legend |
| Finish | Lead-free HASL or ENIG | Lead-free HASL or ENIG |
| Vias | Standard plated through vias, tent both sides | Standard plated through vias, tent both sides |
| Order number | Remove or place outside rotor sweep | Remove or place away from J1 |
| Test | Electrical test plus manual resistance check | Electrical test and PCBA placement review |

1. Upload each ZIP intact. Each contains copper, mask, top legend, outline and separate PTH/NPTH Excellon files. Confirm eight 3.2 mm NPTH mounting holes and one 6.4 mm NPTH cable opening on the stator. The encoder retains four 3.2 mm NPTH mounting holes. The stator has one **24 mm internal routed circle**. Verify layer order GTL, G1, G2, G3, G4, GBL. Keep the windings covered with solder mask. Decline copper balancing or other added metal inside the winding area.
2. For encoder assembly only, supply [Encoder-BOM.csv](Encoder-BOM.csv) and [Encoder-CPL.csv](Encoder-CPL.csv). J1 remains unpopulated for hand-soldered wires. The order needs five top parts. No stencil or placement file is required for the stator.
3. In the top-side assembly preview, put U1 at the centre (20, 20 mm) with pin 1 at upper left. U2 has two pads on the left with pin 1 upper left and a single input pad on the right. Confirm polarity in the preview, correcting any library angle offset. Encoder Gerbers, drills and placement use the same lower-left board origin. Check C1 and C2 are 1 µF and C3 is 100 nF.
4. Check available quantity before checkout. U1 and U2 can incur extended-part fees. If the assembler has no stock, order the bare encoder and solder the same SOIC-8, SOT-23 and 0603 parts from [Parts.csv](../Parts.csv). Avoid AS5600L substitutions. That variant has a different interface configuration.
5. Confirm the CAM review preserves all 12 winding sectors on all six layers and leaves only the three phase pads exposed on the stator. A flying-probe continuity test alone cannot detect shorted turns on this one DC net.

JLCPCB's [capabilities](https://jlcpcb.com/capabilities/pcb-capabilities) list 0.15 mm width and clearance for masked coils and 0.25 mm same-net spacing. The artwork has 0.30 mm tracks, 0.286 mm minimum checked nonlocal gap, 0.70/0.30 mm vias and 2.0/1.0 mm phase pads. The [six-layer stack](https://jlcpcb.com/impedance) uses nominal 35 µm outer copper and 15.2 µm inner copper. Refer to [PCBA limits](https://jlcpcb.com/capabilities/pcb-assembly-capabilities) for the current service. The fabricator has yet to accept these files.
