# Planar Haptic Dial · Revision C

[Download the complete project](https://github.com/jonahsaunders/planar-studio/raw/refs/heads/main/examples/Haptic-Dial-Planar-C.zip) · [3D model](mechanical/HapticDial.glb?raw=true) · [STEP assembly](mechanical/HapticDial.step?raw=true) · [Schematic](review/Stator.pdf) · [Bare stator with components](review/Stator.png)

![The finger grip turns the enlarged upper carrier above the single six-layer stator](review/Hero.jpg)

**One PCB carries the motor windings, angle encoder, STM32G431, STSPIN233 bridge and USB-C interface.** The dial uses the 32 original motor magnets. A thin aluminium sector on the upper rotor replaces the separate sensor magnet. The underside sensor board and its four wires are gone.

This is a prototype design. The digital checks passed. A physical build must establish oscillator tuning, angle quality under PWM, thermal limits and actual torque. Keep the phase links open for the [first measurements](ASSEMBLY.md#first-power).

## How the encoder works

![Six-turn exciter surrounding a pair of one-cycle receive windings and the projected signed area of the moving target](review/Encoder.png)

The outer spiral produces an alternating field. As the aluminium sector rotates, eddy currents change the coupling to the two receive windings. Their patterns differ by a quarter turn. The TI LDC5072-Q1 or LDC5071-Q1 measures both channels and the STM32 calculates the shaft angle. Excitation is independent of motor speed, so this approach can sense a stationary dial.

| Upper rotor viewed from below | Inside the motor |
|---|---|
| ![Aluminium target in silver opposite an insulating PET balance sector in blue](review/Target.jpg) | ![Exploded mechanical model of the grip, rotors and populated stator](review/Motor.jpg) |
| Silver is 0.15 mm aluminium. Blue identifies the insulating PET balance sector. | The winding sits between 16 magnets per rotor. Only the upper carrier has the encoder flange. |

The stator grew to **116 × 143 mm** to clear the existing winding transitions. The nominal target gap is **1.05 mm**. The lower magnet carrier remains 58 mm in diameter. The upper carrier is now 108.4 mm across.

## Inspect and build

![LDC5072 above the STM32 with motor driver, serial bridge, USB and power protection on the same PCB](review/Mount.jpg)

1. In Planar Studio, open **Projects → Example projects → Planar Haptic Dial**. Use **Open planar encoder** for the sensor or **Open motor winding** for the motor. The two studies are also available as [Encoder.planar.json](Encoder.planar.json) and [Dial.planar.json](Dial.planar.json). Each study isolates one subsystem.
2. Extract the project ZIP with hidden files. Open this folder in KiStack Backplane. The [manifest](.backplane.json) selects the complete stator and mechanical assembly. In [KiCad 10](stator/Stator.kicad_pro), hide MECH1 to inspect the board under the rotors.
3. Use the [order guide](order/README.md), [materials list](Parts.csv), [assembly guide](ASSEMBLY.md), [firmware](firmware/) and [verification notes](VERIFY.md). Both JLCPCB options cover all 51 placements. For the **LDC5071** use [JLC-LDC5071-BOM.csv](order/JLC-LDC5071-BOM.csv) with [JLC-CPL.csv](order/JLC-CPL.csv). The original LDC5072 uses [JLC-BOM.csv](order/JLC-BOM.csv) with the same placement file.
4. Compare with the [earlier magnetic version](https://github.com/jonahsaunders/planar-studio/tree/main/examples/haptic-dial) if needed. The boards, upper rotor and firmware are different.

![Detail of the LDC5072 and controller](review/Controller.jpg)
