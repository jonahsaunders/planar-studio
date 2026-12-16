# PA300ONE S6 verification

**Decision held for engineering review.** The [saved PCB](PA300ONE_S6.kicad_pcb) and [native schematic](PA300ONE_S6.kicad_sch) define this checkpoint. The [Backplane project](.backplane.json) selects the S6 files. KiCad 10.0.6 and its Python interface generated and checked the board. The saved-board [KiStack pin inspection](tools/pin_sides.py) and [position conversion](tools/convert_position.py) ran locally. Backplane Desktop was unavailable, so live IPC was not used.

## Geometry and connectivity

| Check | Recorded result | Evidence |
|---|---|---|
| Schematic | 0 errors or warnings, no ignored checks | [ERC](review/erc.rpt) |
| PCB, connectivity and schematic parity | 0 violations, 0 unconnected pads, 0 footprint errors, no ignored checks | [DRC](review/drc.rpt) |
| Board and population | 381 footprints, all 1,004 pin-to-net assignments match S5, 7 DNP positions preserved | [Pin comparison](review/pin-change.csv), [saved board](review/saved-board.json), [population](review/population.csv) |
| Pour boundaries | 1,802 track segments and 668 winding strokes screened against 63 pours. Zero cross-net cuts or local clearance incursions | [Pour screen](review/planecheck.json) |
| CAM geometry | 16 closed contours, 854 plated holes, 2 nonplated holes, 837 front paste flashes, no rear paste | [CAM audit](cam.json), [summary](review/summary.json) |
| Planar windings | 630 auxiliary strokes matched in exported copper across four layers | [CAM comparison](review/winding-cam.json), [geometry](magnetics/planars.json), [drawing](review/layers/planars.svg) |
| Regression controls | 15 injected pin or population faults rejected | [Regression](review/regression.json) |

The Windows CLI reported a preferences registry warning. ERC and DRC completed and the reports were checked. The CAM comparison covers holes, stencil positions, selected copper and contours. It does not qualify a fabricator's processes.

## Return paths

The [trace screen](tools/routing_audit.py) samples the saved filled polygons at intervals no greater than 0.1 mm. Front traces use In1 as the nearest plane and rear traces use In2. Each sample checks the assigned return net. A same-layer cut through a pour and missing reference copper on another layer are separate conditions.

| Signal | Neither plane in S5, mm | Neither plane in S6, mm | Farther plane only in S5, mm | Farther plane only in S6, mm |
|---|---:|---:|---:|---:|
| EXT_EN | 6.7732 | 4.7130 | 36.1307 | 25.7854 |
| SOURCE_OK | 4.3598 | 3.1795 | 0 | 0 |
| PERMIT | 5.4370 | 0 | 11.7447 | 0 |
| STOP_OK | 6.8640 | 4.5679 | 25.3526 | 6.3590 |
| EXT_OK | 8.2166 | 7.0040 | 37.2704 | 23.8311 |
| ARM_IN | 4.0434 | 1.7778 | 0 | 0 |

Only the first three rows count toward the [10 mm review target](review/routing.json). Their sum fell 52.4%. Residual gaps on those nets are close to apertures. The longest joined gaps on EXT_EN and SOURCE_OK are 0.90 mm each. The [full table](review/coverage.csv) and [exceptions](review/exceptions.csv) retain the S5 areas requiring review on FX1_GATE, FX2_GATE, FX3_GATE, H_FLOW and H_TEMP.

- [PERMIT](review/permit.png) grows from 134.8153 to 162.1665 mm. Four vias are eliminated and the full centreline has adjacent PRI_GND. Its covered-length times plane separation drops from 55.49 to 50.27 mm². This metric omits uncovered segments and cannot establish inductance or timing.
- EXT_EN shortens from 317.6197 to 315.7971 mm. J4.3, J108.1, J110.1, J114.1, J115.1 and J116.1 retain both outer lands and plated holes. The [Gerber flash check](review/signal-annuli.csv) confirms removal of the unused inner annuli at all six locations. Confirm the fabricator will preserve this treatment. Recheck the return map if those pads are restored.
- Each auxiliary VDD path is 2 mm shorter and adds one transition. Additional local returns and power transitions raise total vias by 30. Removing 44 through-hole contacts reduces total plated bores by 14. See [net lengths](review/route-nets.csv), [transitions](review/transitions.csv) and [area estimates](review/area-proxy.csv).
- P_REQ, P_DIFF, FIRE_LINE and FIRE_CMD retain zero vias and zero sampled gaps. The [request model](simulation/request.json) records 48 cases per revision with no missed or repeated crossings and a 22.96–58.20 ns range. This separate test does not validate the new PERMIT timing.

## Assembly and release risks

The [3D scene](review/assembly/scene.json) contains 330 instances including all 311 regular components and six magnetics. Axis-aligned component boxes have no overlaps. The smallest reported [neighbor gap](review/assembly/near-neighbors.csv) is 0.45 mm at C16/C17. The [model inventory](review/assembly/model-inventory.csv) distinguishes simplified envelopes. Bare harness lands, mating plugs, cable paths and cooling hardware are outside the fit claim. The three auxiliary TO-220 models omit lead detail. C201's model is about 26 mm tall versus a 30 mm candidate envelope. The board sections indicate possible lead interference on J8, J118 and J122. See [component decisions](COMPONENTS.md) and [virtual placements](review/assembly/virtual-overlays.csv).

| Item | Required review |
|---|---|
| J8, J118, J121, J122 | Obtain approval for laminate thickness, finished hole limits, lead fit and retention. See [connector fit](review/assembly/connector-fit.csv). |
| U4 | Review 60 narrow 0.20 mm pads against the [general capability table](https://jlcpcb.com/capabilities/Capabilities). Specify selective fill and cap for the [nine exposed-pad holes](review/U4-selective-fill.csv). The drill file alone does not request this treatment. |
| Mask and edges | Review [67 mask webs at 0.20 mm](review/assembly/dfm.json) and specify the [six plated edge spans](review/assembly/plating-map.png) separately. Confirm rail and fixture access. |
| Sourcing and orientation | Verify 53 unmapped positions, supplier codes, polarity, rotations and feeder orientation. The [SMT BOM](review/assembly/SMT-BOM-HOLD.csv) and [SMT CPL](review/assembly/SMT-CPL-HOLD.csv) cover the front side. The [secondary list](review/assembly/secondary-assembly-HOLD.csv) includes 25 through-hole components and six custom magnetics. Placement coordinates use the lower-left datum. |
| Power and environment | Qualify capacitor ripple and loop response, resistor stress, LED loading, thermal rise, magnetic behavior, mechanical restraint, insulation, sensing and fault response. No hardware performance has been measured. |

The [384 auxiliary cases](simulation/aux-summary.json) use idealized screening assumptions. The [108 controller fault cases](control/controller.json) run on the host. The [NASA matrix](../PA300ONE-S3/REQUIREMENTS.md) and [S4 performance study](../PA300ONE-S4/DESIGN.md) still apply. Prior model results include 5 of 972 pulse cases below 6 kV, 112 of 324 high-bank cases over 300 W and 12 sense-rail excursions. Those results are inherited. They have not been closed by the layout changes.

## Reproducing the checks

Use a separate working copy with the adjacent S5 and earlier projects, KiCad 10.0.6 plus its standard libraries and models, Node 20 or later, and Python with NumPy, SciPy, Matplotlib, PyMuPDF and ngspice as described in [S4](../PA300ONE-S4/VERIFY.md). Run from this folder with kicad-cli on PATH. Below, python-kicad denotes KiCad's interpreter. Set KICAD10_FOOTPRINT_DIR for a nondefault installation. The optional first command regenerates the S6 design from S5 and overwrites S6 files. Skip it when checking the committed design. UUIDs and time-stamped CAM hashes can change on regeneration.

```sh
python-kicad tools/build.py
python-kicad tools/pin_sides.py
python-kicad tools/review.py
python-kicad tools/cam_check.py
python-kicad tools/check.py
python-kicad tools/planecheck.py
python-kicad tools/routing_audit.py
python-kicad tools/coilcheck.py
python-kicad magnetics/audit.py
python simulation/request.py
python simulation/planar_screen.py
python control/supervisor.py
python control/test_hold.py
python tools/winding_cam.py
python tools/regression.py
node tools/verify.mjs
python-kicad tools/returns.py --sample
python tools/returns.py
python-kicad tools/planar_views.py
python tools/copper_views.py
python-kicad tools/dfm_screen.py
python tools/assembly_review.py
kicad-cli pcb export vrml --units mm --no-dnp -o board.wrl PA300ONE_S6.kicad_pcb
python tools/assembly_scene.py board.wrl
python-kicad tools/fit_options.py
python tools/render_assembly.py
```

The local CAM archive is generated by tools/review.py and excluded from publication. The published ZIP contains the 3D scene and notices only.
