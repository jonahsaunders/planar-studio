# Revision A2 checks

The design uses the [KiStack workflow distributed with Backplane](https://github.com/BackplaneWorks/Backplane/tree/c9aa198272be05a911fd107133e557bd2b91ede2/deploy/kistack/skills). The placement converter and its [license](tools/KiStack-LICENSE) are included. Verification ran with KiCad CLI 10.0.8, CadQuery 2.7 Blender 4.3 and Node 24. The Backplane desktop application and the STM32 toolchain were unavailable in the build environment.

| Check | Evidence and result |
|---|---|
| Stator | [ERC](review/Stator-erc.json) and [DRC with schematic parity](review/Stator-drc.json) show zero violations and no unrouted connections |
| Encoder | [ERC](review/Encoder-erc.json) and [DRC with schematic parity](review/Encoder-drc.json) show zero violations and no unrouted connections |
| Motor path | [Winding report](review/winding.json) records 72 winding paths and three branches meeting at one star. At 20 °C the track estimates exclude barrel resistance |
| Fabrication | [Gerber audit](review/gerbers.json) matched all 7,798 stator segments, pad flashes and plated drill locations. The stator has eight NPTH fixing holes and a 6.4 mm cable opening. The encoder has four fixing holes |
| Placement | The five encoder CPL designators match the schematic BOM. U1 is at (20,20) mm. The final assembly preview needs manufacturer rotation confirmation |
| Mechanical | [Fit report](review/fit.json) covers 182 named items with 630 solids in the nominal STEP assembly. No positive-volume interference was found. Wire routing, bearing preload, bolt clearance in the finished print and magnet attraction require bench checks |
| Firmware | Host C++ tests exercise six modes, wrap, calibration and fault cutoffs. The sketch simulation uses an ideal rotor. No target build, electrical test or measured torque is asserted |
| Planar Studio | Motor regression tests and the portable-file test pass. The menu callbacks were exercised with a simulated DOM. A full desktop session has yet to be tested |

## Controller mounting checks

The spindle remains at the original KiCad (100, 100) mm datum. The A2 board extends from −48 to +48 mm in X and −67 to +48 mm in Y in the mechanical coordinate system. The controller centre is 49 mm forward of the spindle. Its top face sits 12.6 mm above the stator surface. H5–H8 use X = ±26 mm and Y = −47 or −60 mm. H9 is at (34.5, −53.5) mm.

The fit check tests a 60 mm rotating grip envelope against the controller and harness and reserves a 31 × 13 × 7 mm straight USB plug envelope. The STEP file was reopened and all 630 solids passed validity checks. The harness omits the USB plug and supply leads. Check the physical board, cable and printed bracket before bonding.

The updated Gerber export was compared with revision A. All six layers have identical copper segment and pad geometry. Plated holes are unchanged. Both mask layers add the five new mechanical openings. The stator profile, drill files and silkscreen must travel with the A2 design.

## Model scope

The [assembly](mechanical/HapticDial.step) has nine subassemblies in one coordinate system. The stator centre plane is Z = 0. KiCad places the top surface at zero, so its eight auxiliary models use a −0.8 mm offset. The native board supplies the actual routed copper in KiCad. The STEP board bodies are clearance envelopes without etched traces. The [GLB](mechanical/HapticDial.glb?raw=true) shows the six checked copper paths as thin surfaces. Outer traces are raised slightly for visibility. For fabrication, use only the KiCad files and [order package](order/).

The encoder's local SOIC-8, SOT-23 and 0603 STEP files need no global 3D library. J1 gets wires instead of a header. The ST board is a reference based on [UM2516, figures 6–10](https://www.st.com/resource/en/user_manual/dm00564746-electronic-speed-controller-discovery-kit-for-drones-with-stm32g431cb-stmicroelectronics.pdf). The CAD check uses nominal part volumes. The real module may differ in component positions and heights. Check the cradle before gluing. The cable paths illustrate connections and omit stripped-end detail and strain relief.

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
python3 tools/mechanics.py --print
python3 tools/section.py
python3 tools/export.py
python3 tools/audit.py
blender -b --factory-startup --python-exit-code 1 --python tools/render.py -- Hero Mount Motor Controller Sensor GLB Section
sh firmware/check.sh
python3 tools/package.py
```

The Blender script uses DejaVu Sans Bold from the standard Linux font directory. It builds the renders from the STEP generator’s mesh output, the checked winding study and the exported front legends. The section and exploded views omit selected parts for clarity.

For the standalone project ZIP, open the checked KiCad files directly. The winding generator requires the surrounding Planar Studio repository. Run the export script to generate fresh ERC and DRC reports before plotting. It stops if KiCad reports a violation. Do not use earlier order files after a failed rebuild. Plot timestamps, generated IDs and renderer output can vary between rebuilds.
