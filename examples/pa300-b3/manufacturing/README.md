# PA300 B3 · manufacturing review only

**Engineering hold. Do not order, assemble or energize.** This is a different revision from the B2 archive. Keep the B3 BOM, placement table and drawings together. No supplier has accepted this design. See the [order decision](../README.md) and [external items](post-assembly.csv).

The [empty-J7 and disconnect study](../RECHECK.md) identified overvoltage and excess load power with this configuration. The new sensor, board-side protection and discharge concepts have no approved hardware implementation or placement data. Keep these files on hold.

## Changes to review

- The 44 placement rows include two new series resistors. R18 and R19 must have a verified single-pulse and repetitive pulse rating. Verify startup surge and charge recovery on D1 and D2. A catalog identifier does not qualify these parts.
- J3 and J4 are fixed solder terminations in B3. Keep both out of automated placements. Drawing limits for review are 0.65 mm maximum tinned conductor diameter and 1.70 mm maximum insulated envelope on a 2.50 mm pitch. The STEP files represent only the first 15 mm of each tail. Specify keyed remote ends, independent strain relief, harness insulation, misconnection protection and assembly inspection. The 15 V rail is on the live primary side. **Do not reuse a B2 harness.**
- J7 is empty and excluded from the BOM. Never bridge its two pads. The external damping study requires a separate qualified assembly, insulation, cooling, pulse life and extracted parasitics. Neither RC hardware nor a head clamp has been released.
- The separate B2 [edge definition](../../planar-plasma-300w/manufacturing/EP-01.pdf) is an unchanged geometry reference. A supplier-approved B3 drawing is outstanding. Six plated sections extend along both long edges at x = 10–105, 121–355 and 371–474 mm. End faces, support breaks, corner cuts and internal slots stay unplated. Preserve the two independent chassis rails and the two intentional printed T1 connections.
- Confirm the combined 484 × 160 mm, four-layer, 2.0 mm construction, four 70 µm finished copper layers, dielectric thicknesses, edge finish, bore registration, lead shoulders, mixed assembly access, carrier and support with the supplier. The PCB electrical test needs a winding-specific continuity plan. Check the physical orientation against every actual part.
- New safety assessment and first-article authorization are required before fabrication. This directory contains review outputs only.
