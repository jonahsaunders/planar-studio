# C2 USB-only assembly · Fabricator review

**Build status is on hold pending process and first-article review.** This is one complete PA300 main PCB with only the controller populated. No separate board is needed. No fabrication, purchase or assembly has been authorized. Never apply a power-stage supply, a bias supply or a plasma load to this configuration.

![Intended population with empty power section](board.jpg)

## Files to review together

- [BOM](BOM.csv) contains 52 physical components across 26 lines. The suggested manufacturer numbers require part and stock review. [CPL](CPL.csv) uses millimetres from the lower left, positive Y up, top side, KiCad counterclockwise angles. Confirm feeder orientation and placement origins from the actual reels.
- [Omissions](omit.csv) accounts for the other 71 references, including fiducials, probe pads and unpopulated hardware. U3, R31–R34, C9, all power components and the wire tails remain absent. R9–R12 and C31–C34 stay on the logic side for inspection of the open-link nodes. Do not import the full design review placements as an assembly file.
- [CAM layers](layers/) contain four copper layers, two mask layers, two legends, a closed profile with three cutouts, a **selective top stencil** and one metric plated drill file with G85 slots. There are no unplated drills. Keep these outputs together. A generic full-board paste plot would print solder on excluded parts.
- Check the [LED, boot and debug layout](../checks/control.jpg) against the component labels. That close-up depicts the design with U3 and C9 present. For prototype population use the image above, BOM and omission list.

## Fabrication questions to close

1. Confirm one 484 × 160 mm, nominal 2.0 mm, four-layer FR-4 PCB, black mask, white legend and ENIG. The design uses 70 µm finished copper on each layer with nominal 0.24 / 1.24 / 0.24 mm dielectric sections. Confirm the actual material, copper distribution, impedance, thickness tolerance and warpage. The digital minimum trace and gap are both 0.15 mm. Fabricator acceptance of the combined construction is outstanding.
2. Preserve selective edge plating on both long edges at X 10–105, 121–355 and 371–474 mm only. Keep the short ends, breaks, diagonal corners and slots unplated. The two chassis rails must remain separate. Confirm support tabs and the 0.30 mm minimum copper reserve at J3 on the unplated end. Do not move J3 inward to clear a panel rail.
3. Treat the nine 0.25 mm thermal drills in U4 pad 61 as **filled, planarized and copper capped**, including those identified as component drills in Excellon. The 3 × 3 array is centered at (24, 116) mm in the drill coordinate system, with 1.30 mm pitch, 0.77 mm circular lands and a common exposed pad. The four paste windows total about 43% of the exposed-pad area. Obtain confirmation that this treatment and the 0.4 mm QFN pitch are supported, and arrange X-ray inspection for bridging, voids and solder loss.
4. J3 retains the four original slot centers and widths. The two 0.65 mm plated slots are 1.30 mm long and the two 0.70 mm slots are 1.40 mm long. Verify the longer slots and final plated dimensions against real tabs, the [Amphenol drawing](https://cdn.amphenol-cs.com/media/wysiwyg/files/drawing/10103594.pdf) and a mating plug. The stencil keeps the five signal and two central shell openings. Inspect and solder the four retention tabs separately under the assembler's approved procedure.
5. Review a nominal 100 µm stencil with the assembler. The computed minimum area ratio is 0.837. The smallest nominal mask web between differently numbered populated pads is 0.20 mm. Confirm actual mask registration, stencil reductions, paste selection and process capability. The 72 perimeter vias are DGND only. The board retains two intentional printed transformer links. Include them in the electrical test plan.
6. Confirm U4 orientation and silicon revision, U6 wide SOIC and flash compatibility, L2 dot at pad 1, actual decoupling under DC bias, and D9 cathode at pad 1 toward the top long edge. The model for J3 is a simplified envelope. None of these checks substitutes for physical inspection.

The [JLCPCB capability table](https://jlcpcb.com/capabilities/Capabilities) guided screening for multilayer 2 oz trace and space, plated slots and annular rings. Published process limits do not guarantee this stack or assembly. No order has been placed.

## First article record

After fabricator and engineering approval of the USB-only prototype, record the board serial number, actual parts and substitutions, orientation photos, X-ray results and independent continuity and isolation checks. Confirm the omission list before electrical work. Keep every non-USB supply physically absent. A qualified bench review must cover current consumption, USB inrush, rail startup, crystal, USB enumeration, flash programming and readback, reset and debugger attachment. On a compatible MicroPython image, check the single startup flash and manual D9 commands in the [firmware notes](../README.md). Verify TP5–TP8 behavior with SW3 released and held on the isolated logic setup. Save actual waveforms and compare against the simulated reference. D9 indicates firmware activity only. It cannot indicate absence of hazardous voltage.
