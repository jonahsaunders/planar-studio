# PA300 C2 · Onboard RP2350A and debug LED

**The high-voltage supply is on hold.** The LED, control layout and USB-only assembly data are ready for review. The design is unbuilt. Do not order or energize a complete converter using these files. The power stage still fails the voltage and power screens below.

[KiCad 10 project](hardware/PA300.kicad_pro) · [Schematic](checks/PA300-C2.pdf) · [Full design render](checks/PA300-C2.jpg) · [USB-only assembly](prototype/README.md) · [Firmware](firmware/) · [ERC](checks/erc.rpt) · [DRC](checks/drc.rpt)

<img src="checks/control.jpg" alt="C2 controller with D9 marked DBG beside RESET, USB at left and the open output links at bottom" width="485">

## Debug light

D9 is the red LED marked **DBG** next to RESET. U4 pin 37 (GP25) drives R40, a 1 kΩ series resistor, then D9 pad 2. D9 pad 1 is the cathode and returns to DGND. Both signal nets route on F.Cu. A 3.3 V output and 1.8 V LED drop give about 1.5 mA. The [Kingbright datasheet](https://www.kingbrightusa.com/images/catalog/SPEC/APT1608LSECK-J3-PRV.pdf) specifies voltage at 2 mA. Actual current and brightness must be measured.

After a compatible RP2350 MicroPython image and both source files are installed, [main.py](firmware/main.py) sets the bridge pins low, flashes D9 once for 100 ms and leaves the console available. The flash means Python reached startup. It gives no power, fault or safety indication. A blank chip has no startup flash.

```python
import pa300
pa300.led(True)
pa300.led(False)
pa300.blink(3, 100)
```

The blocking blink helper accepts 1–10 pulses and 10–1000 ms per phase. It turns the LED off if interrupted. Manual LED control is independent of the PIO state machine, SW3 and the four bridge pins.

## Which board to review

C2 retains the C1 outline, 4:14 transformer and 72-via digital ground perimeter. The full editable board includes the unresolved power circuit for design review. The only [prototype population](prototype/README.md) provided fits 52 USB-side components on that same board and leaves the converter and U3 absent. Use its [BOM](prototype/BOM.csv), [CPL](prototype/CPL.csv), [exclusions](prototype/omit.csv) and [selective stencil](prototype/layers/PA300-F_Paste.gtp) as one set. The mechanical render above shows the design with U3 and C9 included. The [assembly render](prototype/board.jpg) shows what the USB prototype omits.

The former control harness is incompatible. J3 is USB Micro-B. SW1 is BOOTSEL, SW2 is RESET, SW3 is TEST. TP1–TP4 are SWCLK, SWDIO, ground and voltage reference. The ROM loader and debugger are intended for isolated USB-side work. A non-wireless Pico 2 MicroPython build is a candidate for this 12 MHz, 4 MB custom board. USB enumeration, QSPI compatibility and physical boot behavior are unverified. Python files are not UF2 images.

| GPIO | U4 pin | Probe | Empty link | U3 input in the full design |
| --- | ---: | --- | --- | --- |
| GP2 | 4 | TP5 AH | R31 | 3 |
| GP3 | 5 | TP6 AL | R32 | 4 |
| GP4 | 7 | TP7 BH | R33 | 5 |
| GP5 | 8 | TP8 BL | R34 | 6 |
| GP6 | 9 | SW3 and U7 enables | — | — |
| GP25 | 37 | D9 via R40 | — | — |

The four links must stay open. SW3 pulls TEST_N low to enable U7 while held. Its release leaves the buffer outputs high impedance. R39 pulls the enable line high. The finite PIO packet is a logic test. It has no closed-loop regulation, independent shutdown, flux balancing or authority over J4 PERMIT.

## What was checked

| Review | Result |
| --- | --- |
| KiCad 10.0.6 | 123 footprints and 352 numbered terminals. Zero reported ERC or DRC violations, unrouted items or parity mismatches with a fresh zone fill. |
| Firmware and assembly tests | 11 controller tests and three population checks, including interrupted blinks, startup ordering, invalid calls, 751 pulse-width settings and 2,320 release times. All 28 PIO instructions matched the MicroPython v1.28.0 host assembler. [Waveform](checks/packet.vcd) |
| [Geometry](checks/copper-gaps.csv) | 7.25 mm minimum logic-to-primary and 8.525 mm logic-to-chassis for tracks, vias and pads. All fence vias touch F.Cu, In1.Cu and B.Cu ground pours. Three deliberately invalid routes were rejected. Layout clearances alone do not verify insulation or EMC. |
| [CAM](prototype/layers/) | All 199 stencil openings, 324 plated hole or slot centers, 156 winding segments, 52 selected placements and four closed profile loops matched. No paste for omitted parts. |
| [Mechanical review](checks/assembly-gaps.csv) | 107 modeled placements and 5,671 component pairs. Minimum modeled body spacing 0.45 mm. All 46 modeled conventional through-hole lead or hardware checks passed. Connector tabs and QFN vias require separate inspection. Simplified models cannot validate tolerances. |
| [Open-link sensitivity](checks/feedthrough.csv) | 360 ngspice cases. In the assumed feedthrough model, 220 pF ±5% capacitors C31–C34 lowered the largest rising-edge peak from 1.630 V to 0.031 V. This is not measured coupling. |

### Power-stage decision

The [B3 fault review](../pa300-b3/RECHECK.md) still applies. All 573 non-controller tracks and vias, inherited power pads and board cuts match. Five saved ngspice decks replayed. The recomputed [empty-J7 sweep](../pa300-b3/as_drawn.csv) and [cable-open sweep](../pa300-b3/disconnect.csv) matched the stored files byte for byte.

- With J7 empty, 18 of 162 base cases exceeded the 340 V head limit. The highest result including six timestep refinements was 346.87 V. Final-cycle load power exceeded 300 W in 76 cases and reached 309.04 W.
- With the cable removed and D8 alone, all 96 cases exceeded 340 V, up to 436.35 V. The [Littelfuse 30KPA350A](https://www.littelfuse.com/assetdocs/littelfuse_tvs_diode_30kpa_datasheet.pdf?assetguid=79942834-59ae-4f4e-978d-abfaf38dffcf) standoff is already above that ceiling. The simulations exercise hypothetical applied drive, not the USB-only population.
- The proposed energy diversion, discharge, sensing, interlock and thermal solutions remain unqualified. J7 must stay empty. No hardware, insulation, fault injection, EMC, radiation, environmental or flight qualification has been performed. A complete build needs an independently reviewed protection design and physical qualification.

## Repeat the checks

Use Python 3.10+ without optimization from this folder. Run the integrity check before regeneration, since CAD timestamps can change. The order check deliberately exits 2 on hold. Use the full repository for B3 and winding comparisons.

```sh
python scripts/verify.py
python scripts/verify.py --check-order
python -m unittest discover -s tests
python tests/capture.py
python scripts/feedthrough.py
python ../pa300-b3/verify.py --replay
```

Set NGSPICE_LIB to the shared library and install NumPy and SciPy for power replay. Use KiCad 10 Python for the following checks, with kicad-cli on PATH and KICAD10_3DMODEL_DIR set. Run on a copy because the prototype script rewrites CAM files and inspection reports. The CAM script reads the sibling winding definition.

```sh
python scripts/audit.py
python scripts/negative.py
python scripts/geometry.py
python scripts/prototype.py
python scripts/cam.py
python scripts/stencil.py
```

For the mechanical check, use `kicad-cli pcb export step --force --drill-origin --cut-vias-in-body -o PA300-C2.step hardware/PA300.kicad_pcb`, then `python scripts/fit.py` in a Python environment with cadquery-ocp. The [C1 notes](../pa300-c1/README.md) document the Raspberry Pi [reference design](https://www.raspberrypi.com/documentation/microcontrollers/microcontroller-chips.html), [hardware guidance](https://datasheets.raspberrypi.com/rp2350/hardware-design-with-rp2350.pdf), library terms and design lineage. C2 retains the [Backplane](https://github.com/BackplaneWorks/Backplane) project entry. The [KiStack converter](https://github.com/BackplaneWorks/kistack/blob/c42eda61158cc935b06098b94a542763be0ef804/skills/export/scripts/convert_position.py) provided the independent full-layout position comparison. The 92-row review file under checks is never the USB assembly list.
