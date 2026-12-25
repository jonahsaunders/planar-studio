# Haptic Dial · Revision A2

[Complete project ZIP](https://github.com/jonahsaunders/planar-studio/raw/refs/heads/main/examples/Haptic-Dial-A.zip) · [3D assembly with windings](mechanical/HapticDial.glb?raw=true) · [Editable STEP assembly](mechanical/HapticDial.step?raw=true) · [Build guide](ASSEMBLY.md) · [Parts](Parts.csv)

![Assembled haptic dial with a knurled grip, phase and encoder leads, and the STM32 board mounted above the front of the stator](review/Hero.jpg)

Turn the 60 mm knob to feel virtual detents, scrub video or try a spring return. **The PCB itself forms the stationary part of the motor.** Its twelve copper coils act on the magnets inside the two orange discs. The STM32G431 on the blue board reads the shaft angle and drives the three motor phases.

**Prototype status** — KiCad and geometry checks passed. No board has been fabricated, no firmware has run on the STM32 and no JLCPCB order has been submitted. The model estimates about **8.8 mN·m at 0.15 A peak**. Measure torque, temperature, encoder accuracy and rotor runout on one unit before committing to more.

## Controller on the main PCB

![Controller on the four-screw bracket at the front edge of the stator](review/Mount.jpg)

The B-G431B-ESC1 sits on an insulating bracket bolted to the green stator. The MCU faces up, the USB socket points right and three short phase wires run underneath the module. The encoder wires come up through the hole on the right. The STM32 board is a separately purchased module, fitted by hand after fabrication.

**Use the A2 stator with the A2 bracket.** The front edge extends 19 mm beyond the original square frame. The 96 × 115 mm PCB keeps the original winding geometry, spindle and frame hole positions. The 40 × 40 mm encoder is unchanged. The download keeps the Revision A family filename.

## Inside the motor

![Cut through the grip and bearings showing the brass shaft, two white indexing pins and the paired magnet rotors separated by the stator](review/Section.jpg)

The brass shaft passes through the middle of both hubs. The two white dowels keep the rotors aligned. Bond the hubs to the shaft and the grip to the upper retaining lid. The dark green stator stays fixed to the frame. This is a direct drive with no separate motor to buy.

<table>
<tr><td width="46%">
<img alt="Exploded view of the knob, lid, upper magnet carrier, printed motor winding, shaft, magnet ring and lower carrier" src="review/Motor.jpg">
</td><td valign="middle">

**Read the stack from the top down**

1. Knurled grip and retaining lid.
2. Upper carrier with 16 magnets seated in its pockets.
3. Six-layer stator, Ø6 mm shaft and two index pins.
4. Second set of 16 magnets lifted out of the lower carrier.
5. Lower carrier and retaining lid.

The two rings face each other across the stator. Red and blue identify alternating poles on the faces toward the PCB. Copper is highlighted through the solder mask for visibility.

[Dimensioned section](review/section.svg) · [Individual STEP modules](mechanical/modules/) · [Print files](mechanical/)

</td></tr>
</table>

## Controller and sensor

![Two sides of the same B-G431B-ESC1 reference model, with the STM32G431 and shunts at left and power MOSFETs, drivers and debugger at right](review/Controller.jpg)

**Left** shows the motor-control MCU marked STM32 G431CB near the lower centre. **Right** shows the reverse of the same board. The six power switches are at the top left. The F103 near the bottom is the ST-LINK programmer. Buy one [B-G431B-ESC1](https://www.st.com/en/evaluation-tools/b-g431b-esc1.html) with its programmer attached. The model represents the module for layout and clearance review. Confirm component positions and cradle fit on your board revision.

![Populated encoder with the central AS5600, regulator, three capacitors and four direct-solder connections](review/Sensor.jpg)

The AS5600 sits below the shaft magnet. Its board carries a regulator and three capacitors. All five package models follow the encoder placement file. [Wiring and assembly](ASSEMBLY.md) lists each lead and its destination.

## Open the project

- **Planar Studio** — Choose **Projects → Example projects → Haptic Dial → Open motor winding** in a build from this checkout. Use the Assembly, Mount, Cutaway and Controller buttons to inspect the hardware. Import [Dial.planar.json](Dial.planar.json) directly in a compatible version. Changes in the motor workspace affect the winding study only.
- **Backplane** — Open this folder with hidden files intact. The [manifest](.backplane.json) selects the stator and [STEP assembly](mechanical/HapticDial.step). Open the [encoder subfolder](encoder/) separately for the other board.
- **KiCad 10** — Open [Stator.kicad_pro](stator/Stator.kicad_pro) and [Encoder.kicad_pro](encoder/Encoder.kicad_pro) as separate projects. Open the 3D viewer with Alt+3. The stator’s board-only footprint MECH1 links the assembly modules. Hide those models to inspect the copper underneath. The stator already contains the generated copper. Placing a second winding over it would bypass turns.
- **Build** — Start with [Parts.csv](Parts.csv), [ordering instructions](order/README.md), the [mechanical and wiring guide](ASSEMBLY.md) and [firmware instructions](firmware/README.md).

| Stator · 96 × 115 mm | Encoder · 40 × 40 mm |
|---|---|
| ![Stator with twelve masked copper spirals](review/Stator.png) | ![Populated encoder with the four wire pads on the right](review/Encoder.png) |
| [Schematic](review/Stator.pdf) · [Gerbers and drill files](order/Stator-Gerbers.zip) | [Schematic](review/Encoder.pdf) · [Gerbers and drill files](order/Encoder-Gerbers.zip) · [BOM](order/Encoder-BOM.csv) · [Placement](order/Encoder-CPL.csv) |

## Design choices

The 60 mm dimension is the active winding diameter and the grip diameter. Four frame screws hold the stator. Four more screws secure the controller bracket. Twelve sectors surround a 24 mm routed opening. Each of three phases has four series coils with five turns on each of six layers. A pair of rotors carries 32 magnets. The assembled winding has three accessible terminals and an internal star point.

The stator uses the standard JLCPCB stack. The 12-bit AS5600 communicates over I²C. USB-C PD provides motor power through a trigger cable. The separate ST-LINK Micro-B port handles programming and data. No integrated USB HID or single-cable operation is assumed.

The planar model uses two idealized magnet centre fields. Neighbour fields, mechanical friction, PCB flex and actual magnet coverage can materially change the result. At 16.71 Ω per phase, the model gives about 0.56 W of total copper loss for balanced 0.15 A peak currents. Voltage-mode control limits demand to 2.4 V peak per phase. It does not measure winding current or temperature. The available torque may be substantially lower than predicted.

## Evidence and reproduction

[Verification and rebuild guide](VERIFY.md) covers physical connectivity, board checks, Gerber comparison, fit and firmware tests. [Motor family assumptions](https://github.com/jonahsaunders/planar-studio/blob/main/docs/motor-families.md#dual-rotor) describe the model boundaries.
