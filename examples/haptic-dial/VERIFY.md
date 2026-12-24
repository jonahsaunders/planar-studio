# Revision A checks

The design uses the [KiStack workflow distributed with Backplane](https://github.com/BackplaneWorks/Backplane/tree/c9aa198272be05a911fd107133e557bd2b91ede2/deploy/kistack/skills). The placement converter and its [license](tools/KiStack-LICENSE) are included. Verification ran with KiCad CLI 10.0.8, CadQuery 2.7 and Node 24. The Backplane desktop application and the STM32 toolchain were unavailable in the build environment.

| Check | Evidence and result |
|---|---|
| Stator | [ERC](review/Stator-erc.json) and [DRC with schematic parity](review/Stator-drc.json) show zero violations and no unrouted connections |
| Encoder | [ERC](review/Encoder-erc.json) and [DRC with schematic parity](review/Encoder-drc.json) show zero violations and no unrouted connections |
| Motor path | [Winding report](review/winding.json) records 72 winding paths and three branches meeting at one star. At 20 °C the track estimates exclude barrel resistance |
| Fabrication | [Gerber audit](review/gerbers.json) matched all 7,798 stator segments, pad flashes and plated drill locations. Both boards have four NPTH fixing holes |
| Placement | The five encoder CPL designators match the schematic BOM. U1 is at (20,20) mm. The final assembly preview needs manufacturer rotation confirmation |
| Mechanical | [Fit report](review/fit.json) covers 57 solids in the nominal STEP assembly. No positive-volume interference was found. Wire routing, bearing preload, bolt clearance in the finished print and magnet attraction require bench checks |
| Firmware | Host C++ tests exercise six modes, wrap, calibration and fault cutoffs. The sketch simulation uses an ideal rotor. No target build, electrical test or measured torque is asserted |
| Planar Studio | Motor regression tests and the portable-file test pass. The menu callbacks were exercised with a simulated DOM. A full desktop session has yet to be tested |

## Why a separate winding test matters

All terminals are connected through copper. Ordinary board rules see one electrical net. The checker follows each point on its own layer, joins layers at plated transitions, checks the three expected four-coil paths and tests nonlocal clearance along and between paths. It excludes locally joined segments within 1.5 mm of an intentional connection. The generator approximates centre lines with a 7 µm chord tolerance, snaps the middle star tap onto the return path and omits twelve redundant front-to-front drill locations. The remaining internal junctions use 0.30 mm drills with 0.70 mm lands. A separate parser compares the actual manufacturing output against the checked paths.

The stator study keeps the nominal JLC06161H-7628E layer depths in the Planar Studio configuration. The KiCad order uses the fabricator's standard stack. The winding study's circular outline is replaced by the mechanical board profile. The checks apply to this revision alone. Re-run them after geometry changes.

## Reproduce

Run from the repository root with the full checkout. Use Python 3 with NumPy, SciPy and CadQuery. The layout generator expects the Linux KiCad 10 libraries under /usr/share/kicad and a Python interpreter with pcbnew. Work in a fresh checkout because the generators replace the named boards and reports.

```sh
npm run test:motor
cd examples/haptic-dial
mkdir -p build
node tools/winding.mjs
python3 tools/check_copper.py
python3 tools/schematic.py
/usr/bin/python3 tools/layout.py
python3 tools/mechanics.py
python3 tools/section.py
python3 tools/export.py
python3 tools/audit.py
sh firmware/check.sh
```

For the standalone project ZIP, open the checked KiCad files directly. The winding generator requires the surrounding Planar Studio repository. Run the export script to generate fresh ERC and DRC reports before plotting. It stops if KiCad reports a violation. Do not use earlier order files after a failed rebuild. Plot timestamps, generated IDs and renderer output can vary between rebuilds.
