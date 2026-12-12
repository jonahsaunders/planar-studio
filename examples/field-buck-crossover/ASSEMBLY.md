# JLCPCB turnkey assembly handoff

**FieldBuck Crossover 01** is one functional test instrument with four independent comparisons. Build and ship the board intact. The proposed pilot is five identical assembled boards for five paired observations. No assembly order, stock reservation or supplier DFM approval has been made.

## Files to upload

| JLCPCB input | File | Check the preview |
| --- | --- | --- |
| PCB fabrication | [Crossover-Gerbers.zip](manufacturing/Crossover-Gerbers.zip?raw=true) | One 100 × 160 mm outline with chamfered corners, two copper layers, two mask layers, top silk, top paste, PTH and NPTH |
| Assembly BOM | [BOM.csv](manufacturing/BOM.csv) | Three exact order codes and 18 parts per board |
| Component placement | [CPL.csv](manufacturing/CPL.csv) | 18 top-side placements in mm. No mirrored or bottom placements |

The larger review ZIP includes design documents and models. Extract the three files above before using the quote page. Use the supplied Gerbers for this revision. The contact drawing uses a different origin from placement.

## Proposed quote

1. Choose one design, two-layer FR-4, **1.60 mm, 1 oz on both sides**, green solder mask, white top legend, ENIG, tented vias. Use the standard layer order without copper balancing inside the board. Confirm the finished copper thickness and layer separation before interpreting the measurements.
2. Request full sourcing and **top-only SMT**. Use the service tier that accepts the parts and stencil. The delivery is an assembled board with flat ENIG contacts. There is no firmware, loose core, hand-wound wire, header, cable, or jumper to install. Spring fixture and test instruments are external.
3. The 3.2 mm corner holes are nonplated fixture holes. Ask JLCPCB to add any necessary tooling, rails and fiducials outside the active copper and probe regions. Review any added features on the supplier image. Do not split the four rows, put a board ID over the windings, add copper fill under them or resize the artwork. Confirm JLCPCB's design-count classification and price before ordering.

## Exact parts and assembly checks

| Refs | Quantity per board / five | Part | JLCPCB |
| --- | ---: | --- | --- |
| U1–U4 | 4 / 20 | TI TPS6282533DMQR, fixed 3.3 V DMQ | [C3189971](https://jlcpcb.com/partdetail/TexasInstruments-TPS6282533DMQR/C3189971) |
| C1–C12 | 12 / 60 | Samsung CL21A106KAYNNNE, 10 µF 25 V X5R 0805 | [C15850](https://jlcpcb.com/partdetail/CL21A106KAYNNNE/C15850) |
| L4, L8 | 2 / 10 | Murata DFE201612E-R47M=P2, shielded 470 nH | [C668312](https://jlcpcb.com/partdetail/MurataElectronics-DFE201612E_R47MP2/C668312) |

Quantities exclude production attrition. A catalog listing does not guarantee that the factory has that many pieces. Check the live BOM, lead time and minimum purchase after import. If a line is short, request pre-order or global sourcing for the same MPN. An adjustable or 1.8 V device will not work in this design.

- **Rotation.** Coordinates use the bottom-left corner of the bounding box, X right and Y up in mm. All ICs are at X 16.45, Y 134.68 / 98.68 / 62.68 / 26.68. Looking down on the component side, the white bar identifies the upper-left pin 1 (EN). Left pins from top are EN, PG, FB. Right pins are VIN, SW, GND. Confirm this on the supplier preview for all four placements. The CPL expresses KiCad rotations. A supplier library may require an offset. L4 and L8 lie with their long axes vertical at (20.35, 26) and (68.35, 26). Capacitor long axes are horizontal.
- **Solderability.** Request a DMQ0006A footprint and stencil review. Pitch is 0.50 mm. Left and right pad centers are 0.65 mm left and 0.45 mm right of the body center. The short copper lands are 0.60 × 0.25 mm. The long copper lands are widened to 1.00 × 0.25 mm from TI's example width of 0.20 mm. The long paste openings retain 1.00 × 0.20 mm. Check mask registration, stencil web and paste release. The Murata footprint uses two 0.55 × 1.60 mm pads with a 0.90 mm gap. Inspect the first article for bridges and opens, including hidden joints.
- **Copper and stencil.** There are 52 paste openings. The 32 large contact pads and four SW windows have no paste. L1–L3 and L5–L7 are etched into the PCB. Never fit links at those positions. The 64 plated holes are 0.35 mm vias. [Verification.txt](review/Verification.txt) describes checks on the shipped files.
- **Electrical release.** Check actual effective capacitance with temperature, DC bias, tolerance and aging included. Each input capacitor must retain at least 3 µF at the tested input voltage. Each output pair must retain at least 10 µF at 3.3 V. Check the inductance range and loss in [TEST.md](TEST.md). Verify the chip control under DC bias. The component models are nominal mechanical approximations and provide no solder or tolerance qualification.

## References

[TI device and package data](https://www.ti.com/lit/ds/symlink/tps62825.pdf) · [Samsung MLCC data](https://product.samsungsem.com/mlcc/CL21A106KAYNNN.do) · [Murata DFE201612E dimensions](https://downloads.codico.com/misc/Newsletter_Passive/2016/Inductors/Murata_DFE_Serie/dfe201612e.pdf)

[JLCPCB fabrication](https://jlcpcb.com/capabilities/Capabilities) · [assembly](https://jlcpcb.com/capabilities/pcb-assembly-capabilities) · [tooling](https://jlcpcb.com/help/article/how-to-add-tooling-holes-for-pcb-assembly-order) · [parts sourcing](https://jlcpcb.com/help/article/pcba-parts-sourcing-instruction) · [KiCad BOM and placement](https://jlcpcb.com/help/article/how-to-generate-the-bom-and-centroid-file-from-kicad)

