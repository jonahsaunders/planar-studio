# Review request for JLCPCB: PS-FLYBACK-5W A11

Draft order note. It has not been sent. Complete the [order checklist](ORDER-CHECKLIST.md) first.

Please review the attached PS-FLYBACK-5W **A11** files for five fully assembled engineering prototypes. This is an 18–36 V DC input, isolated 5 V / 1 A converter. Its transformer windings are part of the six-layer PCB. **Please do not start fabrication until we approve the points below.**

## Board

- 44 × 94 mm, six layers, 1.6 mm, 1 oz outer and 1 oz inner copper, OSP, green mask, white legend
- Specify Stackup: No. No impedance control. Please tell us the actual layer thicknesses
- Fill with nonconductive epoxy and cap the 66 holes in `via-fill.csv`. Leave the four connector holes and four mounting holes open
- Three routed, unplated core slots. Please confirm ±0.20 mm per wall
- Do not change the winding copper or merge nearby copper on the same net. The narrow gaps between turns are intentional

## Assembly

- Assemble all 28 parts in `BOM-JLCPCB.csv`, including both through-hole connectors
- Please do not substitute parts without approval. U1 must not be an LT8302-3. R1 is 620 kΩ, C23219
- Please confirm one reflow profile that suits F1, R8, C3 and C8. The fuse maker recommends a 245–250 °C peak for 5 seconds and at least 230 °C for 30 ±10 seconds. The Panasonic SVPF capacitors allow 250 °C at most
- Do not source or fit the ferrite cores. We install them after assembly

## Panel

Please prepare the panel from the single-board files, with suitable rails, tooling holes and fiducials. Keep tabs away from the core slots. Apply the same transform to the part positions and the via fill list. Five means finished boards, not panels. [Panel notes](PANEL.md)

## Please send back

1. The assembly preview. Both LED cathodes (D5, D6) must be on the left pad with J1 at the top. We will also check U1 pin 1, the diodes, C3, C7, C8 and the connector openings
2. The panel drawing
3. Any sourcing problems, especially for U1
4. Quotation, tooling charges and lead time
