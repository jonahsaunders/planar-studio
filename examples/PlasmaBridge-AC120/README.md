# PlasmaBridge AC120, revision B

One board that turns a 120 V ac wall outlet into the isolated, current-limited 120 V dc that [PlasmaBridge R5](../PlasmaBridge-R5/README.md) needs. The transformer windings are copper in a standard four-layer board, drawn by Planar Studio. JLCPCB builds the board and assembles the surface-mount parts. You solder 25 large parts by hand and fit the ferrite core.

![Assembled board](review/board-3d.png)

**Not built or powered yet.** Every number is simulation, calculation or a check of the files unless a line says otherwise.

> [!WARNING]
> The left half of this board is connected directly to the mains and stores 24 J at up to 187 V. It can kill you, also for several seconds after unplugging. The insulation follows the spacing targets listed below, but no one has tested or certified it. Have someone qualified in mains supplies review it before the first power-up, and run it only inside an earthed or fully insulating enclosure.

| | AC120 rev B |
|---|---|
| Input | 108 to 132 V ac, 60 Hz, on a dedicated 15 A circuit |
| Output | 22 to 120 V dc, adjustable, isolated from the mains and from earth |
| Current limit | 0 to 5.2 A, adjustable |
| Rating | 3 A continuous with a fan and the heatsink behind D4 to D7, 5 A in short peaks; design targets until a board is measured |
| Efficiency at 120 V | 90.5 % at 3 A and 87.6 % at 5 A in simulation; expect 2 to 3 points less with core, rectifier and bias losses |
| Line current | 5.6 A rms at 3 A out, 8.9 A rms at 5 A out; no power factor correction |
| Protection | peak current limit on every pulse, output current limit, separate overvoltage trip at 123 V that stays off until the mains is removed, fuse, E-stop input |
| Board | 180 x 128 mm, 4 layers, 1.6 mm, 1 oz on all layers, HASL |
| Assembled by JLCPCB | 124 parts, 41 BOM lines, all on the top side |

## How it works

Rectified mains gives 122 to 184 V dc. A 106 kHz full bridge drives a 6:8 planar transformer, four SiC diodes rectify it, and one choke and two capacitors smooth it. A UC3846 on the mains side sets the current pulse by pulse. On the output side one LM358 holds the voltage and the current. An optocoupler carries its demand across the barrier. More light means more power, so a dead output side means no power.

**Transformer.** `magnetics/design-t1.mjs` runs Planar Studio's engine. Open `magnetics/T1.planar.json` in Planar Studio to change it. At 3 A out:

| Turns | Duty at 108 V ac | Copper | Core | Peak flux |
|---|---|---|---|---|
| 4:6 | 0.68 | 2.3 W | outside the loss data | 212 mT |
| **6:8** | **0.76** | **4.7 W** | **3.0 W** | **159 mT** |
| 6:10 | 0.61 | 6.0 W | 2.0 W | 127 mT |
| 8:10 | 0.81 | 8.2 W | 2.0 W | 127 mT |

The primary is on the top two layers and the secondary on the bottom two. The 1.07 mm core of the standard board separates them, so no special stackup is needed.

One change is made after Planar Studio, in `tools/fps.py`. The `Secondary via to core slot` setting keeps only the secondary's layer change away from the core, because it assumes the core sits near the primary. This core touches neither side, so the primary's layer change is moved out to the same 2.5 mm.

**Mains insulation.** `tools/barrier.py` measures the filled copper, windings included. Results are in [`review/barrier.txt`](review/barrier.txt).

| Between | Measured | Target |
|---|---|---|
| Mains side to output side, on every layer | 5.08 mm inside T1, 6.4 mm or more elsewhere | 5.0 mm |
| Mains side to output side, through the board | 1.06 mm | 0.4 mm |
| Mains side to earth | 3.15 mm | 2.5 mm |
| Either side to the core slots | 2.50 mm | 2.5 mm |
| Either side to the screw heads | 2.57 mm | 2.5 mm |

T1, PS2, U4, U5 and C11 are the only parts that cross the barrier.

## Layout

Revision A passed every design rule but cut up its ground copper. Revision B moves the parts first and then routes.

- The two gate drivers now face each other across one channel, so both PWM signals and the +12 V feed run there as one bundle on the bottom layer. Revision A sent them diagonally across the top ground.
- The voltage and current setting parts sit beside the amplifier that uses them.
- Both ground sides stay whole on In2, directly above the bottom tracks.
- In1 on the mains side carries +170 V, so ground covers only part of that layer by design.

| | Rev A | Rev B |
|---|---|---|
| Signal track on the top | 1111 mm | 824 mm |
| Signal track on the bottom | 264 mm | 290 mm |
| Separate slots in the bottom copper | 28 | 12 |
| Vias on signal nets | 71 | 30 |
| Output-side ground on top, largest single piece | 40 % of its area | 67 % |
| Pieces of mains-side ground on top | 19 | 9 |
| In2 ground, mains side and output side | 92 %, 94 % | 93 %, 94 % |

Bottom track length did not fall. It is now one bundle and 11 short links instead of 28 scattered cuts. [Before and after](review/copper-before-after.png): revision A above, revision B below.

## Temperature

`tools/thermal.py` spreads the calculated losses through the actual copper on all four layers. It assumes 30 C air and an even airflow, taken as 25 W/m2K on both faces. A real fan will not be that even. Copper temperature at 3 A:

| | Q1 to Q4 | D4 to D7 | T1 windings |
|---|---|---|---|
| Rev A, 2 oz outside | 96 to 107 C | **140 to 193 C** | 86 C |
| Rev B, 2 oz outside | 94 to 101 C | 126 to 141 C | 79 C |
| Rev B, 1 oz outside | 104 to 113 C | 135 to 154 C | 82 C |
| **Rev B, 1 oz outside, 30 x 40 mm heatsink behind D4 to D7** | **104 to 113 C** | **90 to 101 C** | **81 C** |

**Do not build revision A.** Its diodes would probably overheat at 3 A even with a fan.

The fan is not optional. In nearly still air (10 W/m2K) the MOSFET copper reaches about 170 C at 3 A. At 3.3 A, which R5 needs for 300 W, it reaches 115 to 125 C. The thermostat on the core is there to stop the supply if the fan fails; test that it does.

## Simulation

`sim/acsim.c` switches the bridge cycle by cycle with the leakage, the saturating choke, the optocoupler and both loops. `sim/run_all.sh` runs every case; [`sim/results.txt`](sim/results.txt) is its output.

| Case | Result |
|---|---|
| 5 A at 108 V ac, weakest UC3846 within its limits | holds 119.6 V |
| 60 mA to 5 A step | dips to 113.4 V |
| 5 A to 60 mA | peaks at 119.8 V |
| Short circuit from 5 A | settles at 5.2 A; 21 A primary peak for one pulse |
| Voltage feedback opens | trips at 123.3 V within 0.25 ms and stays off |
| R5 at 300 W | holds 119.6 V at 3.3 A |
| R5 striking at 490 W, R5's input thermistor warm | holds 119.6 V at 4.3 A |
| **R5 striking at 490 W, R5's input thermistor cold** | **stuck at 66 V in current limit** |

The last case matters. R5's RT1 is 5 ohm when cold. At full strike power it drops so much voltage that R5 pulls more current than this supply allows. Start R5 at reduced power until RT1 is warm, or fit a lower-value thermistor there, before asking for a full-power strike.

The model leaves out core loss, the bridge rectifier's switching and the bias modules.

## Cost

US dollars, December 2026. Bare-board prices are from JLCPCB's quote page, parts from the JLCPCB and LCSC catalogs, and the core from DigiKey's list price. Items marked *estimate* were not looked up. Shipping, tax and duty are extra. [`review/cost.txt`](review/cost.txt) lists every part; `tools/cost.py` recalculates it.

| | One finished | Five finished |
|---|---|---|
| Five bare boards | 56.79 | 56.79 |
| Assembly fees | 44.92 | 47.08 |
| Surface-mount parts | 48.49 (two boards, the minimum) | 100.59 |
| Hand-soldered parts | 17.76 | 78.02 |
| TDK core, both halves | 13.46 | 67.30 |
| Fan, heatsinks, mains inlet, pads, fuse, thermostat (*estimate*) | 20.75 | 103.75 |
| **Total** | **202** | **454, or 91 each** |

JLCPCB estimated 30.60 for UPS shipping of the bare boards.

**Why it costs this much.** About half of a single unit, 102 of 202, is fixed cost that is spent before the first part. It is the same for one board or five.

Bare boards, five pieces, 180 x 128 mm:

| Line | Rev A | Rev B |
|---|---|---|
| Engineering fee, charged above 100 x 100 mm | 25.00 | 25.00 |
| Four-layer board | 14.30 | 14.30 |
| 2 oz outer copper | 40.80 | 0 |
| 1 oz inner copper instead of 0.5 oz | 17.49 | 17.49 |
| Lead-free finish | 5.60 | 0 (add 5.60 if you want it) |
| **Total** | **103.19** | **56.79** |

A smaller board would hardly help: 150 x 100 mm costs 5 less. Only 100 x 100 mm drops the engineering fee, and this circuit does not fit there.

Assembly fees for two boards:

| Line | Rev A | Rev B |
|---|---|---|
| Setup and stencil | 9.71 | 9.71 |
| 3.07 for each part type JLCPCB does not keep loaded | 55.26 (18 types) | 33.77 (11 types) |
| Solder joints | 1.44 | 1.44 |
| **Total** | **66.41** | **44.92** |

Where the part money goes, for one board:

| Part | Cost | Why it is needed |
|---|---|---|
| Transformer core | 13.46 | the windings are free copper, but the ferrite is a specialty part |
| D4 to D7, 1200 V SiC | 7.29 | the rectifier peaks at 632 V in simulation, so 650 V diodes have no margin |
| C4 to C6, 470 uF 250 V | 6.95 | they carry the output between mains peaks |
| PS1, PS2, 12 V modules | 5.86 | each side of the barrier needs its own 12 V |
| Q1 to Q4 | 5.54 | the full bridge |
| UC3846 | 2.12 | pulse-by-pulse current control |
| UCC21520, two | 1.98 | isolated gate drive |
| C28, C29 | 1.23 | output capacitors |
| L1 | 1.12 | output choke |
| 100 k 2 W resistors, seven | 0.99 | bleeders and clamp |
| The other 46 part lines together | 8.92 | |

**Ways to spend less:**

- 0.5 oz inner copper saves 17.49 per order. The model puts the MOSFETs at 112 to 122 C and T1 at 101 C, so I kept 1 oz.
- Soldering T2 and the 2512 resistors yourself removes four 3.07 fees, or 12.28.
- Building five brings each one to 91.
- For a single unit, three Mean Well supplies in series are still cheaper, at about 85.

## Ordering

1. Upload `production/PlasmaBridge_AC120-gerbers.zip`: 4 layers, 1.6 mm, **1 oz outer and 1 oz inner copper**, HASL. Inner copper defaults to 0.5 oz, so change it. Take the default 7628 stackup and confirm that its middle core is 1.065 mm.
2. Choose Economic assembly, top side. Upload the BOM and CPL files from `production`.
3. Compare every IC, diode and MOSFET in the placement preview with `production/pin1-check.csv`. JLCPCB's part rotations often differ from KiCad's.
4. Buy the parts in `production/PlasmaBridge_AC120-hand-solder.csv`, plus the ones below.

| Also needed | Notes |
|---|---|
| TDK `B66291G0000X187`, ELP 43/10/28 half, N87 | 1 |
| TDK `B66291K0000X187`, I 43/4/28 plate, N87 | 1 |
| Polyimide film, 0.05 mm | One layer on each mating face of the core |
| Silicone gap pad, rated 3 kV or more | Between the board and the core, top and bottom, about 1.8 mm each |
| Heatsink about 30 x 40 mm, 6 C/W or better in the fan's air | On the bottom behind D4 to D7, on a 1 mm insulating pad rated 3 kV or more. The copper under it is live and switching, so keep the metal off everything else, including H2's screw |
| Heatsink for BR1 | 30 x 60 mm aluminum or larger; BR1 sits flush with the board edge |
| 12 V fan, 60 mm or larger | Blow across Q1 to Q4, T1, D4 to D7 and the bottom heatsink |
| Normally closed 80 C thermostat | Tape it to the core and wire it in series with the E-stop on J3 |
| Fused and switched IEC inlet with a line filter | The board has no common-mode choke |

Check these before ordering, because I could not confirm them:

- **J1 and J2.** I could not open the drawing of the KF7.62-3P. The board has 1.7 mm holes at 7.62 mm pitch. Measure the block first.
- **C1, C2, C3 and C11.** The listed parts are inexpensive LCSC brands. Check the X2 and Y1 approval marks on the parts you receive, or buy a known brand with 15 mm (X2) and 10 mm (Y1) pin spacing.
- **U7 and U10.** The CJ431 has its REF and cathode pins swapped compared with a TI TL431 in the same package. Do not substitute one for the other.

## Assembly

1. Solder the hand parts from lowest to highest. Stand RT1 about 10 mm off the board and lean it away from PS1, because it runs hot.
2. Lay a gap pad on each side of the windings. Put film on the three legs of the E half, slide it in from below and add the I plate from above. Tape the core tightly. Do not earth it or let it touch metal.
3. Fit the insulated heatsink behind D4 to D7.
4. Check with a meter: open circuit between J1 and J2, between J1 L and PE, and between the core and everything.

## First power

Use an isolation transformer and a differential probe. A normal scope clip on the mains side shorts the outlet to earth. Measure the D1 bus before touching anything, even when the LED is dark.

1. **No mains.** Bridge J3. Feed 12 V at 100 mA into TP1 and TP2, and a separate 12 V into TP6 and TP7. Check 5.1 V on TP3 and complementary 106 kHz drive on the MOSFET gates.
2. **Overvoltage trip, safely.** Short R50 with a wire, which lowers the trip from 123 V to 83 V. Turn RV2 and RV3 fully counterclockwise.
3. Put a 60 W incandescent lamp in series with the line and switch on. D1 lights and the output should settle near 22 V.
4. Raise RV2 slowly. The output must stop by itself at about 83 V and stay off until the mains is removed. If it does not, stop there.
5. Unplug, wait for D1 to go out, measure the bus, and remove the wire from R50.
6. Set 120 V with RV2. Set the limit with RV3 while reading TP9: 0.4 V per ampere.
7. Load it with resistors at 0.5, 1, 2 and 3 A for ten minutes each. Keep the MOSFETs, diodes and core under 100 C.
8. Do a withstand test and an earth-leakage test before connecting R5.

## What was checked

| Check | Result |
|---|---|
| Schematic against the parts list, pin by pin | 379 pins, 0 differences |
| KiCad electrical rules | 0 violations |
| KiCad design rules, with a 6.4 mm mains barrier rule | 0 violations, 0 unconnected, 0 schematic differences |
| Nets rebuilt from the Gerbers and drill files alone | all 82 match |
| Current driven through the Gerber copper of T1 | exactly 6 and 8 turns; 190 and 374 mOhm at 25 C |

## Still unknown

- Temperatures on real hardware. The table above is a model, and its losses and airflow are estimates.
- Loop stability on hardware, and the optocoupler's gain as it ages.
- Conducted and radiated emissions. The line filter is a guess until measured.
- Whether the insulation passes a withstand test.
- Stock. HC3D05120E and the L1 choke had only a few hundred pieces listed.

## Rebuild it

The board was drawn, routed and checked with KiStack Backplane KiCad 10.99.0-bp.17.3. `tools/build.sh` regenerates everything from source in under two minutes; set `KB` to the Backplane folder first. `tools/parts.py` holds the circuit, `tools/place.py` the placement and `tools/pcb.py` the power copper. Signal nets are routed by Backplane's SketchRoute.

[KiCad project](PlasmaBridge_AC120.kicad_pro) · [Schematic PDF](review/schematic.pdf) · [Top view](review/board-top.png) · [Copper layers](review/layers) · [Simulation](sim/results.txt)
