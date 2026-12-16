# S5 verification record

The saved [KiCad 10 board](PA300ONE_S5.kicad_pcb) and [schematic](PA300ONE_S5.kicad_sch) are the design of record. [Backplane project selection](.backplane.json) resolves the S5 files. KiStack's placement-side script was adapted to read a saved board and run locally. The [KiStack position converter](tools/convert_position.py) is in the KiCad review pipeline. Backplane Desktop was unavailable and no live IPC session ran. KiCad 10 and its Python interface generated the design.

## Evidence available

| Check | Recorded result | Source |
|---|---|---|
| Electrical rules | 0 messages, 0 ignored checks | [ERC](review/erc.rpt) |
| Board, connectivity and schematic parity | 0 violations, 0 unconnected pads, 0 footprint errors, 0 ignored checks | [DRC](review/drc.rpt) |
| Saved-board audit | 381 footprints, 1,004 distinct connected pin keys, 978 retained and 26 new | [Audit](review/saved-board.json), [changes](review/pin-change.csv) |
| Population | 265 SMT, 46 THT, 7 DNP, 6 custom magnetics, 28 interface lands, 29 tooling / chassis / test | [All references](review/population.csv) |
| Drill model | 668 vias, 868 total plated bores, 2 nonplated, minimum 0.30 mm | [Board audit](review/saved-board.json) |
| Paste layers in CAD | 791 front lands, 0 rear, no paste on the seven DNP or test pads | [Board audit](review/saved-board.json) |
| Winding clearance | Minimum modeled separation from other pours 8.135 mm, other copper 8.59 mm, barrier 8.435 mm | [Planars](magnetics/planars.json) |
| Track and winding stroke test | 1,768 routed and 668 winding segments against 63 pours. Zero cuts into another net's drawn pour and zero within the local clearance test | [Pour screen](review/planecheck.json) |
| Filled-copper reference check | 16.57 mm with neither reference plane on the three priority nets. Target below 10 mm remains open | [Coverage](review/coverage.csv), [exception locations](review/exceptions.csv) |
| Digital request path | 48 cases on each revision, no missed or repeated crossings, modeled 22.96–58.20 ns | [Request test](simulation/request.json) |
| Supervisor | 108 host-side fault cases, no hardware actuation | [Controller](control/controller.json) |

The [probe coordinates](review/service-pads.csv) and [pin locations](review/pin-locations.csv) are measured from the upper left. The [CPL](review/CPL-HOLD.csv) uses a lower-left origin, top side T and the saved KiCad rotation. A machine library can have a different zero angle. Verify the actual assembly preview before any release.

The physical PCB has no observed cross-net cuts through drawn pours. A signal can still pass over a clearance, via opening, split boundary or another gap in its reference. The [filled-copper screen](review/routing.json) shows 6.7732 mm for EXT_EN, 5.4370 mm for PERMIT and 4.3598 mm for SOURCE_OK without coverage. Those lengths match S4. They are totals over all gaps. Longest joined runs are 1.658, 0.6955 and 1.658 mm respectively. There is no measured return impedance or EMI result.

The [NASA requirements matrix](../PA300ONE-S3/REQUIREMENTS.md) and [S4 qualification gaps](../PA300ONE-S4/DESIGN.md) still apply. The earlier selected pulse model missed 6 kV in 5 of 972 cases. The high-bank transfer model exceeded 300 W in 112 of 324 trials and the filtered sense model still had 12 excursions. These are inherited simulations. They were not repeated as S5 performance tests. Check LED loading during startup, worst-case rail regulation, thermal rise, magnetic behavior, sensing, control, insulation and fault response before claiming equivalent performance.

## Scope of this checkpoint

The Windows KiCad CLI could not write its preferences registry key. Commands returned successfully and the reports were inspected. The complete [all-track DRC](review/assembly/full-drc.rpt) and prior ERC are clean. The board and schematic Git blob IDs match the S5 design of record. The KiCad-generated BOM, CPL and population tables have been recovered. The saved-board checker compared pad nets, pin keys, values, footprints, MPNs, DNP membership, placement coordinates and angles. Test copies with a TP14 return change, D401 cathode change, D402 position error, R211 substitution and D9 code error were all rejected.

The recovered KiCad export passed the [drill, paste and profile checks](cam.json), [auxiliary winding comparison](review/winding-cam.json) and [regression](review/regression.json), including all 15 injected faults. The manufacture decision remains HOLD. These comparisons do not certify every Gerber feature or the final stencil. See the [mechanical and manufacturing review](ASSEMBLY.md) for the 2.0 mm header conflict, QFN constraints, selective edge finish and audit limits. No manufacturing data was sent to the vendor. The binary CAM archive is retained locally only.

## Reproduction

Keep the neighboring S4, S3, S2 and PA300FULL projects in the checkout and preserve committed line endings for hash comparisons. Use a separate working copy when regenerating. The generator overwrites the S5 design files and KiCad can issue new UUIDs. The printed SHA values are specific to the recorded snapshot.

The quick audit uses Node 20 or later. Its parsing targets the saved KiCad 10 syntax. This audit complements KiCad, with no interpretation of fill geometry.

```sh
node tools/verify.mjs
node tools/budget.mjs
```

The complete review procedure below includes the CAM and regression checks. Use KiCad 10.0.6 with kicad-cli on PATH, the matching pcbnew interpreter under the name python-kicad, and Python with NumPy, SciPy, Matplotlib, PyMuPDF and the ngspice library as in [S4](../PA300ONE-S4/VERIFY.md). Point KICAD10_FOOTPRINT_DIR at the KiCad 10 footprint library when rebuilding. Run from this folder. Omit the first line to validate the saved design in a working copy.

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
```

The CAM checks compare generated artwork and drills against the board, including the nine U4 fill positions and the auxiliary winding strokes. The regression uses existing S4 large-sweep fixtures. Its expected outcome remains HOLD even after successful checks. No script authorizes building or powering the design.
