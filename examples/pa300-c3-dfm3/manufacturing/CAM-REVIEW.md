# PA300 C3 DFM3B fabrication review

**Engineering hold. No fabrication, assembly, programming or power test.** This sheet requests a feasibility decision. The power design still fails its own limits. [Electrical evidence](../VALIDATION.md) · [Process details](README.md) · [Parts](bom-review.csv) · [Placement](smt-cpl-review.csv)

Review files rebuilt together with **C3 DFM3B** in the PCB title and top legend. Refer to the generated FAB-01 drawing for the plated spans and U4 detail. The C3 ZIP, DFM3 and DFM3A review files are superseded. Keep the revised BOM and stencil together. Keep J7 and R31–R34 empty and free of paste.

## CAM questions

For each item record acceptance or a proposed deviation, the supplier drawing number and the tolerances. Return any change to engineering for review. All items remain open.

| Feature | Requested construction | Evidence needed |
| --- | --- | --- |
| Profile and tooling | 484 × 160 mm finished profile measured along the centre of the 0.10 mm outline. Three routed T1 openings. The KiCad job envelope includes stroke width. | Show corner radii, board support, bow and twist, routing tolerances and J3 overhang on the panel drawing. Review as one board with the 484 mm side along the 500 mm machine axis. Confirm Standard PCBA and breakaway rails. |
| Copper and insulation | ENIG, black mask, white top print. Four 70 µm copper layers. FR-4 dielectric targets 0.24 / 1.24 / 0.24 mm. Nominal 2.00 mm board. | Return the actual stack, dielectric data, pressed thicknesses and finished copper ranges. Recheck USB, winding loss and solid insulation before accepting any deviation. |
| Edges | Plate only X 10–105, 121–355 and 371–474 on both Y 0 and 160. Leave cuts, short ends and gaps bare. | Mark the six spans and support tabs on the returned drawing. Keep CASE_N and CASE_S separate on the bare PCB. |
| Etch and stencil | Confirm 0.16 mm routing and the U4 perimeter of 60 lands, 0.20 × 0.875 mm at 0.40 mm pitch. Nominal mask web 0.20 mm. | The narrow dimension is below the general 0.25 mm SMD pad minimum. Obtain an explicit exception or revise the process. Confirm finished web, registration, QFN stencil design, inspection and void criteria. |
| Drill purpose | 259 via hits and 81 component hits, including four J3 slots. Nine U4 component drills need a separate fill and cap callout. | Return the CAM drill map by position. Confirm the special holes below and show all other component bores open. |
| Electrical test | T1 has two printed winding connections. | Confirm continuity for 1–2 and 3–4 individually and separation between pairs. Review the actual test netlist against the CAD ties. |
| Assembly | 81 SMT, one mixed J3, 20 through-hole candidates. 298 top paste flashes. No bottom paste. | Verify pickup centres, feeder rotations, D1/D2 SMBG on SMB lands, QFN orientation, J3 retention and seven J3 stencil openings. Review tooling rails and the three existing fiducials. |

## Special drill map

All dimensions are in mm. View from the component side with the lower-left datum at (0, 0), X right and Y up. Use every combination of X and Y in each row. Slot sizes are finished length along X × width along Y.

| Position | X | Y | Feature | Treatment to confirm |
| --- | --- | --- | --- | --- |
| U4.61 | 22.70, 24.00, 25.30 | 114.70, 116.00, 117.30 | 9 × Ø0.25 | Epoxy fill, planarize and copper cap at these positions. The 66 other Ø0.25 via hits are separate. |
| J3 shield | 1.72 | 113.27, 118.73 | 2 × 1.40 × 0.70 | Plated slots, open |
| J3 shield | 4.72 | 113.58, 118.42 | 2 × 1.30 × 0.65 | Plated slots, open |
| H1–H8 | 9, 155, 294, 475 | 8, 152 | 8 × Ø3.40 | Plated, open, Ø6.40 lands |

## Assembly exceptions

**J3 shell retention.** [Amphenol's 10103594-0001LF listing](https://www.amphenol-cs.com/product/101035940001lf.html) specifies a 0.60 mm PCB. This design uses 2.00 mm. The [mechanical drawing](https://cdn.amphenol-cs.com/media/wysiwyg/files/drawing/10103594.pdf) shows short shell tabs. Matching XY centres alone cannot qualify the joint. Obtain written acceptance of the thickness, finished slot tolerances and soldering method. Verify insertion, retention and connector access on a representative mechanical sample. If rejected, review a different connector and footprint before committing the board. Changing the full stack affects T1.

**U4 exposed pad.** In the F.Paste Gerber, four 1.30 mm rounded squares (0.20 mm corner radius) sit at X 23.225 and 24.775, Y 115.225 and 116.775. This leaves a 0.25 mm stencil web and 0.275 mm nominal outer margin. The 3.40 mm square mask opening has 0.153 mm radii. Using area = side² − (4 − π) × radius² gives 6.623 / 11.540 mm² or **57.39%**. The apertures require filled, planarized and capped holes. [TI's general QFN guidance, §4.4](https://www.ti.com/lit/an/slua271c/slua271c.pdf#page=11) gives a typical 50–70% range. Use this as a comparison only. Obtain RP2350A-specific process approval, stencil thickness and actual paste inspection and X-ray criteria. The area calculation cannot predict solder transfer or voiding.

**J4 interface.** R17, R47 and R48 are now C17513. The [source sweep](../checks/permit-drive.csv) includes high-level failures with finite source resistance. Require a controlled external interface drawing and measured timing and margins. Never treat passive gate disable as independent source isolation.

## Mechanical fit

The [hole limits](https://jlcpcb.com/capabilities/Capabilities) allow 0.08 mm undersize and 0.075 mm positional variation. For a 3.00 mm stud envelope the one-axis radial allowance is (3.40 − 0.08 − 3.00) / 2 − 0.075 = **0.085 mm**, up from −0.015 mm. The nominal copper ring is 1.50 mm. Confirm the chassis pattern, tolerances over the full length, thermal expansion, washers, torque and bonding separately. [M3 clearance reference](https://www.olympusmachining.com/tools/clearance-hole/m3)

## Separately sourced parts

These ten placements have no matched JLCPCB or LCSC code in the [catalog](catalog.csv). The links identify candidates only. Obtain stock, lifecycle, exact packaging, sample dimensions and electrical suitability before procurement.

| References | Quantity | Manufacturer part and reference | Open review |
| --- | ---: | --- | --- |
| C4, C8 | 2 | [TDK B32652A3105J000](https://www.digikey.com/en/products/detail/epcos-tdk-electronics/B32652A3105J000/11488042) | Pulse and ripple derating, 15 mm lead pitch |
| C35, C36 | 2 | [TDK B32774P6225J000](https://www.tdk-electronics.tdk.com/en/3191480/products/product-catalog/film-capacitors/capacitors-for-dc-link/search-results-deltacap-capacitors?so=%7B%22orderingCode%22%3A%22B32774P6225J000%22%7D) | 27.5 mm lead pitch, height and retention |
| R41–R46 | 6 | [Vishay MRS25000C3303FCT00](https://www.digikey.com/en/products/detail/vishay-beyschlag-draloric-bc-components/MRS25000C3303FCT00/7351559) | Forming, voltage rating and discharge performance |

L1, the T1 core and clamp, insulated cooling, chassis, cables, protected input, bias supply and plasma head still need controlled drawings or specifications. The PCB parts list cannot purchase a complete system.

[Board limits](https://jlcpcb.com/capabilities/Capabilities) · [Assembly limits](https://jlcpcb.com/capabilities/pcb-assembly-capabilities) · [Plating](https://jlcpcb.com/help/article/pcb-design-instructions-for-edge-plating) · [Rails and fiducials](https://jlcpcb.com/help/article/how-to-add-edge-rails-fiducials-for-pcb-assembly-order)
