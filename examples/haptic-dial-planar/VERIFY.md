# Revision C verification

## Digital checks

| Item | Evidence |
|---|---|
| Circuit and PCB | KiCad 10.0.8 [ERC](review/Stator-erc.json) and [DRC with zone refill and schematic parity](review/Stator-drc.json). Zero reported violations, unconnected items or parity issues. |
| Motor copper | [Winding report](review/winding.json). Twelve coils, six layers, five turns per coil per layer. The shortest checked nonlocal winding gap is 0.286 mm. Calculated phase resistances to the star are 16.036, 16.081 and 16.205 Ω at 20 °C before via barrels and phase exits. |
| Encoder copper | [Continuity and spacing](review/encoder.json). Each coil has two intended ends and no branches. The smallest nonlocal track and via gaps are 0.238 mm on EXC, 0.450 mm on RX0 and 0.450 mm on RX1. |
| Manufacturing exports | [Gerber comparison](review/gerbers.json). Verifies the track endpoints and widths for the six motor layers, phase exits, three inductors and four analog signals. Checks round drills, board extents, pad centres, placement rotations and all 51 references. The two assembly BOMs differ only in the U6 part number and ordering code. |
| Mechanical model | [Fit report](review/fit.json). 366 solids checked with no nominal intersections. A swept envelope clears the controller and screw heads. Printed tolerances, end play, material density, adhesive, creep and flex still need measurements. |
| Firmware | Host C++ tests exercise the six modes, raw channel rejection, a manual sweep, 720 synthetic angle samples, alignment, driver faults, heartbeat expiry and sensor loss. ARM compilation and physical testing are pending. |

The [Backplane placement utilities](https://github.com/BackplaneWorks/backplane/tree/e8d62106fea4af11985047aa198400ab05f26967/deploy/kistack/skills/layout-placement) ran through a KiCad file adapter using pcbnew pad bounds and GEOS distances. The live editor was unavailable. Approximate U6 pad gaps to C19 and C20 were 1.00 and 1.80 mm. C21 and C22 were 1.30 and 2.60 mm from their supply pins. The four MCU supply ties C1, C2, C3 and C18 measured 0.525 mm each. These are geometric checks only.

## Signal path

TI lists both U6 parts on its [evaluation board](https://www.ti.com/lit/ug/snou162a/snou162a.pdf) in Table 1-1. The PW package pin assignments match. The [LDC5071-Q1 datasheet](https://www.ti.com/lit/ds/symlink/ldc5071-q1.pdf) in Figure 7-3 and the [LDC5072-Q1 datasheet](https://www.ti.com/lit/ds/symlink/ldc5072-q1.pdf) in Figure 9-3 show the shared 3.3 V supply arrangement. Use the [BOM for the fitted part](order/README.md) and repeat the oscillator, calibration and PWM checks on the actual hardware. Neither option has been bench tested on this PCB.

Both VCC and VREG are on V33. R8 and R12 pull TM0 and TOUT low. R9 selects automatic gain. C19 and C20 are matched 330 pF NP0 starting values. C23–C26 provide 10 nF shunts. R13–R16 pull all four outputs toward ground for loss-of-drive detection. See the [STM32G431 datasheet](https://www.st.com/resource/en/datasheet/stm32g431cb.pdf) for the ADC functions.

| Function | U6 pins | Stator connection |
|---|---|---|
| EXC | 1 and 2 | Six turns on F.Cu, inner lead on B.Cu |
| RX0 | 4 and 6 | In1 with two In3 crossings |
| RX1 | 5 and 7 | In2 with two In4 crossings |
| OUT0P, OUT0N | 13, 12 | U1 PA0 and PA1 |
| OUT1P, OUT1N | 11, 10 | U1 PA4 and PA5 |

Each printed coil is one continuous DC net. The same net label on both pins is intentional. Do not add a shortcut or run a redundant-track cleanup. The [coil checker](tools/coil_check.py) traces each path between the intended U6 pins and rejects nonlocal proximity, excluding the first 1.5 mm of path distance around a connection. Pads and clearances to other nets are checked separately in KiCad. The three motor feeds cross under the ring on B.Cu and return to F.Cu before R1–R3. U1 drives U2 through PA10, PA8 and PA9 in winding order. PB12 controls standby and PB11 monitors faults.

## Model limits

The isolated current-sheet estimate is 10.4 µH for the exciter. Two 330 pF capacitors in series give an ideal 3.84 MHz resonance. These values exclude parasitics, bearings, motor copper, target loading and the input network. Confirm an oscillator frequency in the TI range of 2.4 to 5 MHz and check the allowable equivalent parallel resistance of 167 to 5,000 Ω. A real measurement takes precedence.

The [position workspace](Encoder.planar.json) plots ideal normalized sine and cosine functions. The [separate projection](review/Encoder.png) integrates the signed area of the actual receiver paths beneath the target at 360 angles. The normalized magnitude spans about 0.998 to 1.007 and the unwrapped angle is monotone in this geometry model. Both channels are normalized independently. The results say nothing about absolute signal voltage, induced eddy current, PWM pickup, harmonics, speed or achievable resolution. Confirm the output trajectory with an external angle reference. One degree of mechanical error becomes eight electrical degrees.

The motor model still describes the original winding and magnet geometry. It excludes the new carrier inertia and target losses. The firmware uses voltage commands. A 1.45 V amplitude across a 16 Ω phase suggests about 90 mA in a low-speed resistive approximation. Peak current, commutation, USB inrush, regenerative energy and temperature are unverified. The source fuse cannot regulate phase current.

## Rebuild

Use a fresh full checkout for generation. The ZIP can be inspected and manufactured from its native files without regenerating them. Build dependencies include Node, Python with NumPy, SciPy and CadQuery, KiCad 10 with Linux symbol and footprint libraries, pcbnew, Inkscape and Blender 4.3. The commands replace the generated files.

```sh
npm run test:motor
cd examples/haptic-dial-planar
mkdir -p build
node tools/winding.mjs
node tools/encoder.mjs
python3 tools/check_copper.py
python3 tools/schematic.py
/usr/bin/python3 tools/layout.py
python3 tools/coil_check.py
python3 tools/export.py
python3 tools/audit.py
python3 tools/mechanics.py --print
python3 tools/views.py
blender -b --factory-startup --python-exit-code 1 --python tools/render.py -- Hero Mount Target Controller Motor GLB
sh firmware/check.sh
node ../../tests/haptic-dial.mjs
python3 tools/package.py
```

The board generator needs the local package models for rendering. They are included in the checkout. Regenerate after changing footprints or geometry. KiCad IDs, plot timestamps and render samples can vary. Review the result after each rebuild.
