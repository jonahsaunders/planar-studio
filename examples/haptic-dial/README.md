# Haptic Dial · Revision B2

[Download the complete project](https://github.com/jonahsaunders/planar-studio/raw/refs/heads/main/examples/Haptic-Dial-B.zip) · [3D model with copper](mechanical/HapticDial.glb?raw=true) · [STEP assembly](mechanical/HapticDial.step?raw=true) · [KiCad schematic](review/Stator.pdf) · [JLCPCB files](order/)

![Assembled haptic dial with a 60 mm grip, an STM32G431 on the stator and a front USB-C port](review/Hero.jpg)

The **STM32G431CBT6 is soldered directly to the same six-layer PCB that forms the motor windings**. A three-phase STSPIN233 bridge drives twelve printed coils. Two rings of magnets turn with the grip. The firmware lets you try volume detents, an editing wheel, spring return, variable damping, a timer or a combination dial.

**Prototype status** — Both boards passed KiCad electrical, layout and schematic-parity checks. The design still needs an STM32 target build, JLCPCB review and a physical prototype. The images are CAD renders.

## On the main PCB

[Full board from above](review/Stator.png) · [Placement and copper](review/Routing.png) · [Layout measurements](VERIFY.md#layout-review) · [Planar encoder study](#could-the-stator-sense-its-own-position)

![The same stator strip shown populated, with front copper and with rear copper. All three views face the component side.](review/Routing.png)

The three views show the **same board** at the same scale. Start at the centre. The three phase links feed straight into the motor area. The STM32 sits just left of the driver, with its bypass capacitors aligned to the power pins. USB-C, protection and the serial bridge line up at the right. The blue tracks carry the programming, serial and sensor signals on the back.

![Close view of the STM32G431 at left, STSPIN233 at right and three phase links above it](review/Controller.jpg)

The STM32 at left sends three PWM signals to the driver at right. R1–R3 connect its outputs to the copper winding ends. You can open those links to test the coils in isolation. There are no phase wires or controller mounting screws.

![Front strip with SWD, regulator, microcontroller, bridge, USB-C, fuse and sensor connection](review/Mount.jpg)

| Area | Function |
|---|---|
| Left | J3 programming pads, 3.3 V regulator and U1 microcontroller |
| Centre | U2 bridge with integrated switches and three removable links |
| Right | USB-C 5 V and serial data, CH340N, ESD array, resettable fuse and controlled power-up |
| Under the shaft | A four-wire connection to the AS5600 board places the angle sensor directly below the shaft magnet |

## Inside the motor

![Cutaway through both rotors, stator, brass shaft, bearings and sensor](review/Section.jpg)

The shaft and two indexing pins join the upper and lower carriers through the stator opening. Each carrier holds 16 alternating axial magnets. The fixed PCB sits between them. The small diametric magnet at the bottom of the shaft lets the AS5600 measure rotation.

| Motor stack | Populated stator | Underside encoder |
|---|---|---|
| ![Exploded assembly](review/Motor.jpg) | ![Stator with coils and controller](review/Stator.png) | ![Angle sensor and regulator](review/Sensor.jpg) |
| [Printed parts and models](mechanical/) | [KiCad main board](stator/) | [Encoder schematic](review/Encoder.pdf) |

The 5 V design trades peak torque for single-cable operation. At a modeled 90 mA peak phase current the study estimates **5.25 mN·m** and **203 mW** of copper loss. Real current ripple, magnetic flux and bearing drag need measurement. The firmware commands voltage and has no current feedback.

## Could the stator sense its own position?

Yes, with a new rotor target and readout circuit. **B2 still uses the AS5600 board.** The following three alternatives are clearance studies only. No pickup traces are in the order files.

![Four rotary pickups at 18 mm, 36 mm, and 37 mm with a 60 degree rotation. Only the last configuration clears the front winding.](review/pickup.svg)

The standard four loops cross the winding and extend into the centre opening. The rotated set clears the front motor copper by 0.82 mm, but its conductive target would reach a radius of 44 mm on a 29 mm rotor. Planar Studio also predicts very low response between loops. See the [geometry and signal study](VERIFY.md#planar-encoder-study) for the assumptions and a prototype plan.

## Open and build

1. In Planar Studio, choose **Projects → Example projects → Haptic Dial → Open motor winding**, or import [Dial.planar.json](Dial.planar.json). The study covers the winding. Use the KiCad files for the populated board.
2. Extract the ZIP with hidden files intact. Open the `haptic-dial` folder in KiStack Backplane. Its [manifest](.backplane.json) selects the stator and STEP assembly. The [encoder folder](encoder/) has its own manifest.
3. In KiCad 10, open [Stator.kicad_pro](stator/Stator.kicad_pro) and the PCB 3D viewer. Each fitted component has a local STEP model. Hide MECH1 to inspect the populated board without the rotor and frame. [Encoder.kicad_pro](encoder/Encoder.kicad_pro) opens the sensor board.
4. Review [components and sources](Parts.csv), the [order guide](order/README.md), [assembly and first power](ASSEMBLY.md), [firmware](firmware/) and [verification notes](VERIFY.md). Use a separate SWD programmer to flash the chip. USB-C supplies 5 V and serial communications. **Keep 12 V away from this revision.**
