# PlasmaBridge R5

One board that strikes and runs a plasma arc from 120 V dc. The transformer windings are printed in the board. JLCPCB can build and assemble it; you fit a bought ferrite core.

**Not built or powered yet.** The numbers below are simulation or calculation unless a line says otherwise.

| | R5 |
|---|---|
| Input | 110 to 125 V dc, isolated and current-limited source |
| Arc output | 0.3 to 3 A regulated, 500 W ceiling, 285 V nominal |
| Strike | 6 kV at 2.8 ms from a cold start, 7.6 kV with no spark |
| Efficiency at 300 W, 285 V | 91.9 % in the switching simulation; about 89 to 90 % with core, switching and bias losses added |
| Efficiency at 300 W, 100 V, 3 A | about 82 %; needs the fan |
| Board | 250 x 156 mm, 6 layers, 2 oz on every layer, 1.6 mm, ENIG |
| Assembled parts | 286, 58 BOM lines, all on the top side |

## How it works

A 110 kHz full bridge drives an 8:44 planar transformer. SiC diodes rectify it into a split choke. A UC3846 sets the current pulse by pulse. During the strike a relay connects a six-stage diode ladder to the same secondary, so there is no separate high-voltage converter. Four GBJ2516 bridges block the strike voltage from the arc supply, then carry the arc current. The relay opens once the arc holds. A Raspberry Pi Pico runs the sequence and an isolated RS-422 link.

## Ordering at JLCPCB

1. Upload `production/PlasmaBridge_R5-gerbers.zip`. Choose 6 layers, 1.6 mm, 2 oz outer, 2 oz inner, ENIG, epoxy-filled and capped vias. The 0.3 mm vias in the MOSFET and diode tabs need the filling.
2. Ask for the stackup report. The transformer needs at least 0.10 mm of prepreg between layers 1-2 and 5-6.
3. Turn on Standard assembly, top side, with "Confirm parts placement". Upload the BOM and CPL.
4. Check every part in `production/pin1-check.csv` against the preview. The CPL carries KiCad's rotations, and JLCPCB's library angle differs for some packages.
5. Check stock first. `URB1D12LD-20WR3` had 35 pieces and the `XR068125TS221MVL8` choke 196 (six per board) when last checked.

Buy separately, per board: one TDK `B66291G0000X187` (ELP 43/10/28, N87) and one `B66291K0000X187` (I 43/4/28, N87). The `X197` versions (N97) also fit. Older stock is listed as `B66291P`.

## Fitting the core

Put one 0.05 mm polyimide film on each mating face, push the E half through the three slots, close it with the I plate and tape or clamp it. The film sets the magnetizing inductance to about 125 uH. Measure it across the primary: 100 to 160 uH at 100 kHz is correct.

After the first checks, coat the board from the rectifier to the right edge, both sides. The spacing limits assume a coating. Use a nylon standoff at the bottom right hole. Put a 12 V fan on J6 blowing across the diodes and bridges.

## First power

Load `firmware/main.py` and `firmware/supervisor.py` onto the Pico. J4 closes the E-stop loop, J5 starts and stops locally.

1. Isolation: 1000 V dc, primary to secondary, before anything else. PS2 sets that limit.
2. Bias: feed J1 from a 120 V, 100 mA limited source with J4 open. Expect 12 V, 5 V and 3.3 V on TP1 to TP3.
3. Bridge: raise the input from 30 V with a resistive load and watch the primary current. The simulation shows one 96 A, 300 ns pulse as the clamp capacitors first charge at 120 V. The bridge MOSFETs must see that pulse at low voltage first.
4. Resistive load: 270 R, then 95 R, then a short at 1 A.
5. Strike into an open gap with K1 only after steps 1 to 4 pass.

Host commands, 115200 8N1: `SET 1.2`, `START`, `STOP`, `STAT`, `CLR`.

## What was checked

| Check | Result |
|---|---|
| Schematic against the parts table | 720 pins, 0 differences |
| ERC | 0 errors, 0 warnings |
| DRC with schematic parity | 0 errors, 0 unconnected, 61 silkscreen and thermal warnings |
| Nets rebuilt from the Gerbers and drills | match the schematic |
| Transformer turns measured from the Gerber copper | 8.00 and 44.00; 110 mR and 1.99 R at 25 C |
| Voltage spacing, `review/hv-spacing.txt` | see below |
| Regulation, 0.3 to 3 A | holds at 285 V and 100 V |
| Short from 1 A | 2.8 A choke peak, back to 1.05 A |
| Arc handoff at 1.5 A, 120 V in | 315 of 324 modeled arcs held; 294 of 324 at 110 V in; 169 of 324 at 0.5 A, so the firmware always strikes at 1.5 A or more |
| Firmware | 13 tests against a plant model, not run on a Pico |

**Spacing.** The limit used is IPC-2221B for coated outer copper. The output, blocking string and divider meet it to within 0.6 mm. Around the rectifier, clamp and ladder the parts' own pads are closer than that rule: 1.5 to 2.9 mm at up to 1.5 kV. Coat this area.

**Still unknown.** Real arc behavior, leakage inductance, thermal rise, conducted noise and life of the relay contacts. The arc model is a guess that was swept, not measured.

## Rebuilding

`tools/` draws everything. `build_sch.sh` draws and checks the schematic. `pcb.py` places parts and draws the power copper, `route.py` routes the small signals, `fill.py` fills the zones and `export.sh` writes `production/`. Files are in KiCad 10.0 format.
