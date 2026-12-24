# Haptic Dial · Revision A

Turn a 60 mm knob to feel virtual clicks, scrub video, wind down a timer, or try a spring return. A six-layer PCB forms the motor winding. A separate encoder PCB measures shaft angle. An external ST development board runs the haptic loop and connects to the computer.

**Prototype status** — KiCad and geometry checks passed. No board has been fabricated, no firmware has run on the STM32 and no JLCPCB order has been submitted. The model estimates about **8.8 mN·m at 0.15 A peak**. Treat the earlier 10–30 mN·m goal as unproven. Measure torque, temperature, encoder accuracy and rotor runout on one unit before committing to more.

![Section through the bearings, two magnet carriers and sensor](review/section.svg)

## Open the project

- **Planar Studio** — Choose **Projects → Example projects → Haptic Dial → Open motor winding** on the branch containing this example. Import [Dial.planar.json](Dial.planar.json) directly in a compatible version. Changes in the motor workspace affect the winding study only.
- **Backplane** — Open this folder with hidden files intact. The [manifest](.backplane.json) selects the stator and [STEP assembly](mechanical/HapticDial.step). Open the [encoder subfolder](encoder/) separately for the other board.
- **KiCad 10** — Open [Stator.kicad_pro](stator/Stator.kicad_pro) and [Encoder.kicad_pro](encoder/Encoder.kicad_pro) as separate projects. The stator already contains the generated copper. Placing a second winding over it would bypass turns.
- **Build** — Start with [Parts.csv](Parts.csv), [ordering instructions](order/README.md), the [mechanical and wiring guide](ASSEMBLY.md) and [firmware instructions](firmware/README.md).

| Stator · 96 × 96 mm | Encoder · 40 × 40 mm |
|---|---|
| ![Stator with twelve masked copper spirals](review/Stator.png) | ![Bare sensor PCB showing the top pads](review/Encoder.png) |
| [Schematic](review/Stator.pdf) · [Gerbers and drill files](order/Stator-Gerbers.zip) | [Schematic](review/Encoder.pdf) · [Gerbers and drill files](order/Encoder-Gerbers.zip) · [BOM](order/Encoder-BOM.csv) · [Placement](order/Encoder-CPL.csv) |

## Design choices

The 60 mm dimension is the active winding diameter and the grip diameter. Larger routing rings and four M3 holes bring the stationary PCB to 96 mm square. Twelve sectors surround a 24 mm routed opening. Each of three phases has four series coils with five turns on each of six layers. A pair of rotors carries 32 magnets. The assembled winding has three accessible terminals and an internal star point.

Standard JLCPCB copper replaces the preliminary 2 oz stack. The [ST B-G431B-ESC1](https://www.st.com/en/evaluation-tools/b-g431b-esc1.html) includes an STM32G431, power stage and programmer. It replaces a separate MCU and DRV8316 layout. The 12-bit AS5600 uses two signal wires in place of the proposed SPI encoder. USB-C PD provides motor power through a trigger cable. The separate ST-LINK Micro-B port handles programming and data. No integrated USB HID or single-cable operation is assumed.

The planar model uses two idealized magnet centre fields. Neighbour fields, mechanical friction, PCB flex and actual magnet coverage can materially change the result. At 16.71 Ω per phase, the model gives about 0.56 W of total copper loss for balanced 0.15 A peak currents. Voltage-mode control limits demand to 2.4 V peak per phase. It does not measure winding current or temperature. The available torque may be substantially lower than predicted.

## Evidence and reproduction

[Verification and rebuild guide](VERIFY.md) covers physical connectivity, board checks, Gerber comparison, fit and firmware tests. [Motor family assumptions](https://github.com/jonahsaunders/planar-studio/blob/main/docs/motor-families.md#dual-rotor) describe the model boundaries.
