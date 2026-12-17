# R4M full-size fit witness

**Engineering hold.** This separate mechanical study has no routing, zones or functional converter. Do not order, fabricate, populate, attach cables, program or energize it.

[KiCad 10 project](R4M-Fit-Only-HOLD.kicad_pro) · [PCB](R4M-Fit-Only-HOLD.kicad_pcb) · [DRC](drc.json) · [Check summary](summary.json) · [Return to R4M](../README.md)

![Full-size mechanical witness with selected footprints at their converter coordinates](full-size.png)

## Verify the selection

Open `R4M-Fit-Only-HOLD.kicad_pro` with the parent libraries intact. Confirm the project name before comparing exports. Use this witness to inspect position, footprint, access and aperture geometry.

| Check | Expected evidence |
| --- | --- |
| Outline | [390 × 370 mm profile](profile.csv), 15 cutouts and eight mounts |
| Optical targets | Three global and two local fiducials near U4, matching the [converter coordinates](../review/registration.csv) |
| Ten component locations | J3, J8, J118, J120–J122, SW1–SW3 and U4. Match [part, origin and angle](../review/fit-only.csv). |
| Native paste | 126 front apertures and none on the rear. Inspect the [mask limits](mask-limit.csv) separately. |

**Check the Y origin before comparing files.** The fit list measures from the top edge. The [converter placement list](../review/R4M-placement-review.csv) measures from the bottom edge. For example, J118 is at x = 177.75 mm, y = 218.50 mm from the top and 151.50 mm from the bottom. Both Y values describe the same point on a 370 mm board. The [registration table](../review/registration.csv) supplies both coordinates for each target.

**Reject the main converter's FIT-HOLD paste plot for this study.** The 913 front flashes include 787 outside the selection. The earlier 80 × 55 mm witness has different coordinates. See the [revision comparison](../../PROTOTYPE.md).

## Inspection records

The [blank trace form](../review/fit-trace.csv) covers ten positions on each of five proposed witnesses. Keep the original intact. A copy would need actual serial and lot identities, exact part and reel, reviewer and evidence for each position. The [offline checks](../../source/README.md#r4m-reproduction) test record completeness and KiCad flash geometry. They cannot establish print quality, board strain, copper balance, thermal behavior, electrical insulation or assembly yield. See the [open factory questions](../review/factory-review.csv).
