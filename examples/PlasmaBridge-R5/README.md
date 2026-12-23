# PlasmaBridge R5, revision G

One board that strikes and runs a plasma arc from 120 V dc. The transformer windings are copper in the board, drawn by Planar Studio. JLCPCB builds and assembles everything except the ferrite core, which you slide in and tape.

![Assembled board](review/board-3d.png)

**Not built or powered yet.** Every number is simulation, calculation or a check of the files unless a line says otherwise.

| | R5 rev G |
|---|---|
| Input | 110 to 125 V dc, isolated and current-limited source |
| Arc output | 0.3 to 3 A regulated, 500 W ceiling, 285 V nominal |
| Strike | 6 kV about 1 ms after soft start; 7.4 kV with no spark at 120 V in, 6.8 kV at 110 V, 7.8 kV at 125 V |
| Efficiency at 300 W, 285 V | 91.7 % in the switching simulation; expect 88 to 89 % with core, choke, switching and bias losses |
| Efficiency at 300 W, 100 V, 3 A | about 80 %; needs the fan |
| Board | 254 x 152 mm, 6 layers, 2 oz on every layer, 2.0 mm in JLCPCB stackup `JLC062022-7628`, ENIG |
| Assembled parts | 322 parts, 68 BOM lines, all on the top side |
| Processor | RP2040 on the board, programmed over USB-C |

## Parts JLCPCB does not supply

| Part | Quantity | Notes |
|---|---|---|
| TDK `B66291G0000X187`, ELP 43/10/28 half, N87 | 1 | `X197` (N97) also fits. Older stock is marked `B66291P`. |
| TDK `B66291K0000X187`, I 43/4/28 plate, N87 | 1 | Same material as the E half. |
| Polyimide film or tape, 0.05 mm | 1 strip | One layer on each mating face sets the inductance. |
| Core tape or clamp | 1 | Any 130 C tape, 19 mm wide. |

Off the board you also need two M4 ring lugs with bolts and nuts, M3 standoffs (nylon at the corner marked NYLON SCREW), a 12 V fan, JST XH plugs for J4 to J7, and the 120 V source.

## How it works

A 110 kHz full bridge drives a 6:32 planar transformer. SiC diodes rectify it into a split choke. A UC3846 sets the current pulse by pulse. During the strike a relay connects a six-stage diode ladder to the same secondary, so there is no separate high-voltage converter. Eight ultrafast diodes in series block the strike voltage from the arc supply, then carry the arc current. The relay opens once the arc holds. The RP2040 runs the sequence and an isolated RS-422 link.

**Transformer.** `magnetics/design-t1.mjs` runs Planar Studio's engine and writes the copper that goes on the board. Open `magnetics/T1.planar.json` in Planar Studio to change it. At 300 W, 285 V:

| Turns | Copper | Core | Total | Peak flux |
|---|---|---|---|---|
| 4:24 | 0.9 W | 1.9 W | 2.9 W | 126 mT |
| **6:32** | **1.9 W** | **1.1 W** | **2.9 W** | **94 mT** |
| 8:44 | 3.5 W | 0.6 W | 4.0 W | 69 mT |

6:32 matches the lowest loss and leaves more flux margin for the strike.

**Transformer insulation.** `tools/t1_check.py` puts a voltage on every point of every winding track and compares neighbours. Peaks are from an unloaded strike at 125 V in.

| Between | Voltage | Insulation | Stress |
|---|---|---|---|
| Neighbouring turns, same layer | 47 V | 0.30 mm; IPC-2221B asks 0.10 mm | |
| Secondary layers, In1 to In4 | 766 V | 0.30 mm core or 0.325 mm of three-ply prepreg | 2.5 kV/mm |
| Primary to secondary, layers 1-2 and 5-6 | 1490 V | 0.355 mm of three-ply prepreg | 4.2 kV/mm |
| Secondary vias to the ferrite | 1344 V | 3.40 mm; the coated limit is 3.37 mm | |

This depends on the stackup. JLCPCB's default 2 oz build has only 0.1375 mm between layers 1-2 and 5-6, which would raise the stress to 10.8 kV/mm. **Order `JLC062022-7628`.**

**Layer by layer.** Every view is seen from the top. Full-size images are in [`review/layers`](review/layers).

![The six copper layers of the board](review/layers/all-layers.png)

**Digital section.** The RP2040, flash, crystal and USB port sit inside a fence of ground vias every 2 mm, under a gold-plated rail. Each layer in the control and digital areas has one job:

| Layer | Job |
|---|---|
| F.Cu | parts and short tracks, with ground between them |
| In1, In4, B.Cu | solid ground, each one piece, no tracks |
| In2 | routing only, no pour |
| In3 | one 3.3 V plane |

![The six copper layers of the digital section](review/digital-layers.png)

![Top and routing layers of the control section](review/control-layers.png)

Flash, USB, crystal and reset stay on the top layer without a via. Control signals leave to the left as one bus, link and sensor signals to the right, passing under the rail between the fence vias. The processor pins were assigned to match, so use matching firmware. Revisions E, F and G share one firmware. On the output side, In3 carries three sense lines and their 3.3 V feed, and In2 carries the output return. In the control area the UC3846 has its analog pins toward the processor and its outputs toward the gate drivers, with each filter, timing and feedback part beside its pin. 12 V, 5 V and the E-stop supply run as straight trunks on In2. Each connector has its own parts directly above it.

**Gate drive.** Both legs use the same layout. The bootstrap capacitors sit across driver pins 16 and 14, the supply capacitors across pins 11 and 9, and each gate resistor is at its gate. The low-side gate runs straight up the top layer. The high-side gate runs on In2 under its return, a wide track from the switch node to the driver on the top layer. The bottom layer carries no gate signal; it still carries the LX2 connection to the transformer and the heat spreaders under Q2 and Q4.

![Top, routing and bottom layers of the gate drive](review/gate-layers.png)

**Power copper on In2.** The 120 V area fills the primary side, about 1.75 mm inside the ground planes above and below it. It stays 1 mm from the pins ahead of the fuse and thermistor. The output return is 4 mm wide from the ARC RETURN terminal to the strike ladder. The SGND track under it on In3 is also 4 mm. Where they pass between the RECT_P vias and L1 pin 1 (1.7 kV), the gap is 3.2 mm on each side, which is the inner-layer limit. Do not widen them there.

**The large module at the lower left** is PS1, a 20 W isolated converter (`URB1D12LD-20WR3`, 51 x 25 x 12 mm). It makes the 12 V control supply from the 120 V input.

## Diodes

| Where | Part | Type | Recovery |
|---|---|---|---|
| Main rectifier, D4 to D11 | HC3D05120E, 1200 V | SiC Schottky | none |
| Blocking string, D46 to D53 | STTH512B, 1200 V | ultrafast | 48 ns typical |
| Clamp and ladder, D12 to D37 | STTH112A, 1200 V | ultrafast | 75 ns |
| Gate-drive bootstrap, D2, D3 | ES1J, 600 V | superfast | 35 ns |
| Current sense, relay, fan | BAV99, 1N4148W | switching | 4 to 6 ns |
| Supply selection, D40, D54 | SS14 | Schottky | none |
| Reversed-input clamp, D1 | S5MC | standard | does not matter: it never switches, it only blows the fuse if the input is reversed |

Revision A used GBJ2516 bridges in the blocking string. Those are slow, and they are gone.

## Ordering at JLCPCB

1. Upload `production/PlasmaBridge_R5-gerbers.zip`. Choose 6 layers, **2.0 mm**, 2 oz outer, 2 oz inner, ENIG, epoxy-filled and capped vias, and stackup **`JLC062022-7628`**. The vias in the MOSFET, diode and RP2040 pads need the filling.
2. Check the stackup on the engineering confirmation before approving it: 0.218 + 0.084 + 0.0535 mm of prepreg between layers 1-2 and 5-6. Reject any substitute with less than 0.35 mm there.
3. Turn on Standard assembly, top side, with "Confirm parts placement". Upload the BOM and CPL.
4. Add conformal coating, both sides. Mask J1 to J8, the test points and buttons, the two lug pads and the core slots.
5. Check every part in `production/pin1-check.csv` against the preview. The CPL carries KiCad's rotations, and JLCPCB's library angle differs for some packages.
6. Check stock first. The tight ones were `URB1D12LD-20WR3` (35 pieces), the `XR068125TS221MVL8` choke (196, six per board), `BSC320N20NS3G` (470) and `HC3D05120E` (648, eight per board).

## Fitting the core

Put one 0.05 mm polyimide film on each mating face and a strip between the core and the board on both sides. Push the E half through the three slots, close it with the I plate, then tape or clamp it. Measure across the primary: 60 to 95 uH at 100 kHz is correct.

## Loading the firmware

1. Leave J1 off. Plug in USB-C; it powers the processor.
2. Hold BOOT, tap RESET, release BOOT. A USB drive appears.
3. Drop MicroPython's `RPI_PICO` build on it. This board uses the same chip, crystal and flash size as a Pico.
4. Copy `firmware/main.py` and `firmware/supervisor.py` with Thonny or `mpremote`.
5. Unplug USB. The port ties the arc return to the computer's ground, so the firmware refuses to strike while a cable is in and trips if one is plugged in.

## First power

J4 closes the E-stop loop. J5 starts and stops locally.

1. Transformer before the core goes in: 1500 V dc, primary to secondary, with PS2, C9 and the drivers in mind. PS2 limits a whole-board test to 1000 V dc.
2. Bias: feed J1 from a 120 V, 100 mA limited source with J4 open. Expect 12 V, 5 V and 3.3 V on TP1 to TP3.
3. Bridge: raise the input from 30 V with a resistive load and watch the primary current. The simulation shows about 60 A for a few hundred nanoseconds as the clamp and ladder first charge at 120 V.
4. Resistive load: 270 R, then 95 R, then a short at 1 A.
5. Strike into an open gap only after steps 1 to 4 pass.

Host commands, 115200 8N1: `SET 1.2`, `START`, `STOP`, `STAT`, `CLR`.

## What was checked

| Check | Result |
|---|---|
| Schematic against the parts table | 831 pins, 0 differences |
| ERC | 0 errors, 0 warnings |
| DRC with schematic parity | 0 errors, 0 unconnected; 49 warnings, all silkscreen |
| Nets rebuilt from the Gerbers and drills | match the schematic |
| Transformer turns measured from the Gerber copper | 6.00 and 32.00; 64 mR and 1.09 R at 25 C |
| 3D models | every footprint has one |
| Voltage spacing, all six layers | see below |
| Simulator against ngspice, fixed duty | output, input and choke current within 1.2 %, peak voltages within 2.1 % |
| Regulation, 0.3 to 3 A | holds at 285 V and 100 V |
| Short from 1 A, from 3 A | 2.7 A and 6.2 A choke peak, then back to the setpoint |
| Arc handoff | at 120 V in, 318 of 324 modeled arcs held at 1.0 A and at 1.5 A; at 110 V in, 298 of 324. The losses are all at the highest cathode voltage. Revision A held only 169 of 324 at 0.5 A, so the firmware always strikes at 1.5 A or more |
| Firmware | 14 tests against a plant model, not run on hardware |

**Spacing.** `tools/hv_check.py` measures every copper gap on every layer against the peak voltage between the two nets, using node ranges read from the simulator (up to 1.9 kV at the clamp, 7.7 kV at the output). The limits are IPC-2221B for coated outer layers and for inner layers. Every gap drawn on the board passes. The one exception is the relay: its open contacts are 5 mm apart, which leaves 3.4 mm between pads against a 4.2 mm limit at 1.6 kV. A milled slot runs between those pins. The limits assume the conformal coating, so do not skip it.

Through the board, the worst stress outside the transformer is 2.9 kV/mm.

Revision B had two faults here that this revision fixes. It assumed 0.20 mm of prepreg that JLCPCB's default stackup does not provide, and its secondary vias sat 0.8 mm from the ferrite, which the spacing check did not cover.

**Simulator limits.** Primary rms current reads 6 to 18 % low because the time step damps the leading-edge ringing. It moves toward ngspice as the step shrinks.

**Still unknown.** Real arc behavior, leakage inductance, partial discharge in the transformer, thermal rise at 3 A (about 4 W in each blocking diode), conducted noise, and relay contact life. The arc model is a guess that was swept, not measured.

## Rebuilding

`tools/` draws everything. `fps.py` makes the land patterns and 3D models, `build_sch.sh` draws and checks the schematic, `pcb.py` places parts and draws the power copper, `digital.py`, `control.py` and `gate.py` hold the tracks laid by hand around the processor, the controller and the gate drivers, `kiroute.py` routes the remaining small signals with KiStack Backplane's `SketchRoute`, `fill.py` fills the zones and `export.sh` writes `production/`. Files are in KiCad 10.0 format.
