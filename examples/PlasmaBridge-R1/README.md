# PlasmaBridge R1

PlasmaBridge is the new name for the PA300ONE planar plasma power supply. R1 reroutes 12 nets on the [S7J board](https://github.com/jonahsaunders/planar-studio/tree/3df25b5cad3fc60b9fdb804018fe421d8b82ab5d/examples/PA300ONE-S7J) and removes 15 vias. The 390 × 370 mm outline, four copper layers, winding geometry, connectors and assembly positions are unchanged.

> [!CAUTION]
> **Engineering hold. Do not order, fabricate, assemble, program or energize.** This is an unbuilt study. [Electrical and fabrication issues remain open](#engineering-hold).

[Review PDF](PlasmaBridge-R1-review.pdf) · [KiCad project](PlasmaBridge_R1.kicad_pro) · [PCB](PlasmaBridge_R1.kicad_pcb) · [Schematic](PlasmaBridge_R1.kicad_sch) · [Schematic PDF](review/schematic.pdf) · [Backplane configuration](.backplane.json)

[![Component side of PlasmaBridge R1 showing the main planar transformer and three auxiliary flyback sections](review/assembly/top.png)](review/assembly/top.png)

[Perspective](review/assembly/perspective.png) · [Underside](review/assembly/bottom.png) · [Front copper](review/layers/PlasmaBridge_R1-F_Cu.svg) · [Inner 1](review/layers/PlasmaBridge_R1-In1_Cu.svg) · [Inner 2](review/layers/PlasmaBridge_R1-In2_Cu.svg) · [Back copper](review/layers/PlasmaBridge_R1-B_Cu.svg)

## Open the board

[Download the complete R1 review package](https://github.com/jonahsaunders/planar-studio/raw/refs/heads/main/examples/PlasmaBridge-R1-HOLD.zip). Extract it and open the folder in Backplane or open **PlasmaBridge_R1.kicad_pro** with KiCad 10. The project includes local libraries. The Aux library uses the filenames AuxPower.kicad_sym and AuxPower.pretty for Windows compatibility. Keep the folder together. Some renders use simplified component bodies.

## Routing changes

| Measure | S7J | R1 |
| --- | ---: | ---: |
| Total vias | 705 | 690 |
| Vias on the 12 edited nets | 34 | 19 |
| Routed length on those nets | 532.60 mm | 514.51 mm |
| Total centerline length of tracks | 14,892.76 mm | 14,874.66 mm |
| Length without reference copper on either inner layer, 76 nets | 70.78 mm | 55.10 mm |
| Length with only the farther reference layer, 76 nets | 203.20 mm | 176.41 mm |
| Uncovered length on SOURCE_OK, EXT_EN and PERMIT combined | 7.89 mm | 7.89 mm |

[![Matched S7J and R1 trace views for the ADC inputs, U7, a flyback current-sense branch and the monitor inputs](review/routes.svg)](review/routes.svg)

- **ADC inputs** stay on the front above DGND. Moving the C27 supply via shortened its connection and made room for both traces. The minimum gap between the two front tracks is 0.24 mm.
- **U7** has a straight B_AH fanout. TEST_N grows by 3.58 mm to avoid two vias. B_AH shortens by 4.34 mm and loses two vias.
- **Flyback shunts** retain the 0.90 mm source segments. Each sense branch now passes between the gate resistor lands on the front. Check noise coupling across that gap on all three channels.
- **Monitor inputs** use a shorter H_HIGH connection under U116. H_SENSE reaches U117 on the front, with one rear crossover remaining near H_K.
- **SHOT_REQ** shortens by 5.28 mm. Its lower transition moves from 5.15 mm to 2.24 mm from the nearest DGND via. Much of the line still relies on the farther ground layer.

The candidate search used a local obstacle grid informed by the [KiStack grid router](https://github.com/BackplaneWorks/kistack/blob/91834a1b11c71c28939be9d23f670f174557a523/skills/layout-placement/scripts/grid_router.py) and [front-first route check](https://github.com/BackplaneWorks/kistack/blob/91834a1b11c71c28939be9d23f670f174557a523/skills/layout-placement/scripts/route_check.py). The [final routing edits](tools/reroute.py) use KiCad's saved-board API. KiStack pin inspection and placement conversion use the included adapters. No live Backplane IPC session was used.

The [net comparison](review/route-delta.csv) counts track centerlines and vias separately. It excludes barrels, pads, pours and winding graphics from the track lengths. The [coverage audit](review/coverage.csv) samples trace centers at up to 0.1 mm intervals against the assigned filled inner copper. It shows a 22.2% reduction in uncovered length. Electrical performance, return current, thermal behavior and EMI remain unmeasured.

[Geometry comparison](review/comparison.json) · [Coverage changes](review/reference-change.csv) · [Remaining gaps](review/exceptions.csv) · [Transitions](review/transitions.csv) · [Inner copper audit](review/planecheck.json)

## Engineering hold

- Earlier [electrical simulations](https://github.com/jonahsaunders/planar-studio/blob/6fe4a4bf061bf68bdb2dced7cd38892cdd4d4ad0/examples/PA300ONE-S6/VERIFICATION.md) show power overshoots, pulse shortfalls and sense excursions. The study assumes an independent 115–125 V DC source. No mains connection is approved. Keep J7, R31–R34, R201 and R211 unpopulated.
- The [review drawings](PlasmaBridge-R1-review.pdf) on pages 4 and 5 show the six plated edge sections and nine intentional U4 thermal holes. JLCPCB needs to confirm the 2.0 mm stack, 70 µm copper layers, narrow U4 pads, mask webs, edge plating, selective fill and cap, and panel support. The CAM archive is for inspection only.
- The proposed Standard assembly has 290 front SMT placements, 21 through-hole parts and six custom magnetics. Nineteen SMT and two through-hole positions still need sourcing decisions. Check connector retention and mating, particularly the PH changes at J8, J118 and J122 and the 3.96 mm J121 header.
- No vendor quote or build is implied. The [cost scenarios](review/cost-scenarios.csv) compare the inherited parts selection to S6. R1 has the same parts and feeders as S7J. The 15 fewer holes have no assigned price saving.

[Top BOM](review/assembly/SMT-BOM-HOLD.csv) · [Placements](review/assembly/SMT-CPL-HOLD.csv) · [Other assembly](review/assembly/secondary-assembly-HOLD.csv) · [Do not fit](review/assembly/do-not-fit.csv) · [Harness pins](review/assembly/harness-pins.csv) · [Open SMT parts](review/assembly/quotes-SMT.csv)

## Verification

KiCad 10.0.6 recorded [zero DRC violations and unconnected pads](review/drc.rpt) and [zero ERC messages](review/erc.rpt). The [assembly checks](review/validation.json) found no ordinary via hole intersecting an SMT land. All 1,004 pin assignments, 381 footprint placements and 182 other routed nets match S7J. All [630 auxiliary winding strokes](review/winding-cam.json) match the copper export.

To regenerate the evidence, use a disposable copy with KiCad 10.0.6, its Python interpreter, the standard KiCad libraries and models, and the matching kicad-cli on PATH. The following command overwrites review outputs and renders. The review PDF is a snapshot. SHA256SUMS.txt describes the distributed files before regeneration.

```sh
python tools/verify.py --views
```

To regenerate the PCB itself in a scratch copy, run `python tools/reroute.py /path/to/PA300ONE-S7J` first. It reads the original S7J PCB and overwrites the R1 PCB. The routing comparison uses saved geometry, so random object identifiers and export timestamps may change.

[Source notices](NOTICE.md) · [License](LICENSE) · [KiStack notice](tools/KiStack-MIT.txt)
