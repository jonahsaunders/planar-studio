# Revision B2 verification

| Check | Result and evidence |
|---|---|
| KiCad 10.0.8 | No reported violations in [stator ERC](review/Stator-erc.json), [stator DRC and schematic parity](review/Stator-drc.json), [encoder ERC](review/Encoder-erc.json) or [encoder DRC and schematic parity](review/Encoder-drc.json) |
| Winding | [Copper check](review/winding.json) found 16.036, 16.081 and 16.205 Ω to the star at 20 °C excluding barrels and link leads. Minimum nonlocal winding gap was 0.286 mm. |
| Manufacturing files | [Gerber audit](review/gerbers.json) matched 7,798 winding segments and seven additional segments to the isolation links. It checks the winding drill locations, mask openings, and placement files for both boards. |
| Mechanics | [Fit check](review/fit.json) found no nominal volume intersections across 361 solids including package bodies and leads, the grip sweep and a USB-C overmould envelope. |
| Firmware | The C++ host tests run the controller and sketch with simulated pins, bridge and sensor. They cover alignment, six modes, timeouts, driver fault pulses and angle errors. |
| Pending | ARM compilation, flashing, USB enumeration and inrush, assembly service review, rotor balance, encoder field, actual current, temperature and torque. |

## Layout review

[View the PCB and outer copper layers](review/Routing.png) · [Compare all 16 pad gaps and routed lengths](review/placement.json) · [Original board](https://github.com/jonahsaunders/planar-studio/blob/c8484751a69051b94d255087b75eb565ab9ed8ae/examples/haptic-dial/stator/Stator.kicad_pcb)

I ran the [KiStack placement scripts from Backplane](https://github.com/BackplaneWorks/backplane/tree/e8d62106fea4af11985047aa198400ab05f26967/deploy/kistack/skills/layout-placement) before and after rerouting. The live editor was unavailable. A file adapter read the manifest's board via KiCad 10 pcbnew and supplied axis-aligned pad bounds to pin_sides.py and placement_audit.py. GEOS measured the specified pad-to-pin gaps. These are estimates of edge separation. They exclude pad corner radii, fixed copper and routed loop inductance. The controller was placed and routed manually in the board generator.

| Measurement | B | B2 |
|---|---:|---:|
| Median of 16 capacitor-to-pin gaps | 1.025 mm | 0.600 mm |
| Largest gap for C1, C2, C3 and C18 | 1.075 mm | 0.525 mm |
| Bridge VM to C9 | 0.975 mm | 0.625 mm |
| Total controller track length | 554.424 mm | 536.117 mm |
| Controller track segments | 239 | 217 |
| Controller vias, including ground | 78 | 77 |
| Ground vias | 33 | 40 |

The totals exclude the WINDING net, planes and via barrels. More regular phase exits cost 1.61 mm of combined bridge-to-link length. Routing the serial and programming lines together on the back takes six additional signal vias. Ground stitches near the layer changes connect the local reference planes. The placement heuristic flags a blocked outward route from SWCLK, which exits inward to a via, and a resistor facing the driver on RUN, where R11 needs to hold the driver low during reset. Unused MCU pads also trigger the escape heuristic. KiCad verifies connectivity and clearance. USB impedance, return currents and switching noise still need bench checks.

## Planar encoder study

[Overlay drawing](review/pickup.svg) · [Measurements](review/pickup.json) · [Reproduce the study](tools/pickup.mjs)

The study uses Planar Studio’s rotary position workspace with 6 mm loop radius, 0.35 mm traces, a 7 mm radius circular target and a 2 mm lift. It tests all 384 pickup segments against the front WINDING tracks, plated transitions and phase test pads on B2. It also checks the Ø24 mm bore. The third trial rotates the whole pattern relative to the stator. Receive traces, terminals for a readout circuit, excitation coil, mounting hardware and the other five copper layers still need a layout review.

| Loop centre radius and orientation | Loops touching motor copper | Response halfway between loops |
|---|---:|---:|
| 18 mm at 0° | 4 of 4 | 16.76% of peak |
| 36 mm at 0° | 4 of 4 | 0.028% of peak |
| 37 mm at 60° | 0 of 4 | 0.017% of peak |

The first pattern runs 0.175 mm into the bore. The last has 0.822 mm minimum front winding clearance. Its target extends 15 mm beyond the rotor. The last column is the magnitude of the two differential channels 45° from a loop centre divided by its peak, from the workspace's Gaussian approximation. These values cannot predict real voltage, signal-to-noise ratio or angle accuracy.

For a single-board prototype, reserve a continuous annulus outside the active coils, reroute the winding transitions and phase exits, and extend one carrier with a balanced conductive target. Use a driven transmit coil and sine/cosine receive windings with one electrical cycle per mechanical revolution. A front end such as the [TI LDC5072-Q1](https://www.ti.com/lit/ds/symlink/ldc5072-q1.pdf) supplies excitation and demodulation. Verify ADC range and pin assignments first. Independent excitation allows a reading at rest. Keep the AS5600 as a reference for a full sweep in both directions. Check startup at arbitrary angles, drift, runout, lift, latency and error with the bridge disabled and across its PWM range. The eight pole pairs multiply mechanical angle error by eight in commutation. Retire the separate sensor only after the comparison passes the controller's error budget.

## Controller design

The spindle remains at KiCad (100, 100) mm. The board spans 96 × 115 mm. The 19 mm front overhang carries the USB-C receptacle and sensor connection. Control circuitry uses front and back signals and local GND, 3.3 V, VM, GND planes in the front strip. There is no solid plane under the active coil annulus. Preserve the 1.6 mm thickness when confirming the final stack.

| Function | STM32G431CBT6 | Destination |
|---|---|---|
| Phase A | PA10, TIM1 CH3 | INW → OUTW → R1 → TP1 |
| Phase B | PA8, TIM1 CH1 | INU → OUTU → R2 → TP2 |
| Phase C | PA9, TIM1 CH2 | INV → OUTV → R3 → TP3 |
| Enable and status | PB12, PB11 | STBY/RESET low at startup and EN/FAULT with 18 kΩ and 10 nF |
| Encoder | PA15, PB7 | I²C1 clock and data with separate 4.7 kΩ pull-ups |
| Serial | PA2 TX, PA3 RX | CH340N RXD and TXD at 3.3 V |
| Programming | PA13, PA14, PG10 | J3 SWDIO, SWCLK and NRST |

Cross-check the [MCU datasheet](https://www.st.com/resource/en/datasheet/stm32g431cb.pdf), [STM32duino peripheral map](https://github.com/stm32duino/Arduino_Core_STM32/blob/main/variants/STM32G4xx/G431C%286-8-B%29T_G441CBT/PeripheralPins.c) and [STSPIN233 pinout and truth table](https://www.st.com/resource/en/datasheet/stspin233.pdf) before changing assignments. U2 pin 5 is VM. Pin 6, the exposed pad and all three SENSE pins go to ground. The three ENx inputs stay high. PB12 controls standby through a default-low node. PB11 latches a falling fault edge in firmware. The bridge can retry automatically before the firmware reacts.

Two independent 5.1 kΩ CC resistors request a 5 V connection. F1 precedes a [TPS22918 load switch](https://www.ti.com/lit/ds/symlink/tps22918.pdf) with a 1 nF rise-time capacitor. U5 regulates logic power. There is no PD controller. USB current negotiation, suspend current, reverse energy and EMC compliance remain unverified. Use a protected, powered data port for bench trials.

The 1.45 V command ceiling corresponds to roughly 90 mA peak in the low-speed resistive approximation. The estimated 2.62 μs winding time constant is much shorter than the 40 μs PWM period. Pulsed currents and RMS heating can exceed the sinusoidal study values. Measure with a current probe. Neither the software voltage limit nor the USB fuse is a current loop.

## Mechanical scope

The STEP file contains both populated PCBs, rotors, bearings, hardware and sensor wiring. Each of the 37 main-board placements has an individual local model. MECH1 loads the seven surrounding mechanical groups. The separate Controller.step subassembly groups the soldered parts for CAD use and contains no daughterboard. It is omitted from MECH1 to prevent duplication.

The models are nominal envelopes generated from package geometry, with simplified leads and connector internals. Copper and markings are visual layers in the GLB. The clearance check covers rigid shapes at the modeled positions and a 13 × 7 × 31 mm plug body. Tolerances, solder thickness, printed-part shrinkage, thread engagement, adhesive and cable movement still require a physical fit check.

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
python3 tools/export.py
python3 tools/mechanics.py --print
python3 tools/section.py
python3 tools/audit.py
node tools/placement.mjs
node tools/pickup.mjs
blender -b --factory-startup --python-exit-code 1 --python tools/render.py -- Hero Mount Motor Controller Sensor GLB Section
sh firmware/check.sh
python3 tools/package.py
```

The placement image requires ImageMagick and Inkscape. The B to B2 comparison records measurements on those specific PCB versions and is kept as a historical report. The controller traces are stored in [routing.json](tools/routing.json). Update these routes when pin assignments or placements change. The Blender script uses DejaVu Sans Bold from the standard Linux font directory. It builds the renders from the STEP generator’s mesh output, the checked winding study and the exported front legends. The section and exploded views omit selected parts for clarity.

For the standalone project ZIP, open the checked KiCad files directly. The winding generator requires the surrounding Planar Studio repository. Run the export script to generate fresh ERC and DRC reports before plotting. It stops if KiCad reports a violation. Do not use earlier order files after a failed rebuild. Plot timestamps, generated IDs and renderer output can vary between rebuilds.
