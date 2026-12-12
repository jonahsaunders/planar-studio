# PA300 C1 · Onboard RP2350A

**Engineering hold, 12 December 2026. Do not order, build or energize this prototype.** The logic is programmable and the four output links are intentionally open. The power stage has unresolved fault and voltage limits. No flight, radiation, EMC or electrical safety qualification has been performed.

[KiCad 10 project](hardware/PA300.kicad_pro) · [Schematic PDF](checks/PA300-C1.pdf) · [Detailed controller view](checks/control.jpg) · [Firmware](firmware/pa300.py) · [Electrical checks](checks/erc.rpt) · [PCB checks](checks/drc.rpt) · [Power-stage faults](../pa300-b3/RECHECK.md)

![Full PA300 C1 main board, with the logic section at the left end](checks/PA300-C1.jpg)

## Single-board design

The 484 × 160 mm main board carries a bare RP2350A, its regulator network, a 12 MHz crystal, 4 MB of QSPI flash and an output buffer. The old six-wire J3 has become a USB Micro-B port. **Do not use the B3 control harness or the A1 Pico carrier.** J4 remains a separate, primary-referenced connector. Firmware has no path to its PERMIT input.

The black mask, ENIG finish, white section markings, pin-one indicators, probe labels and outlined empty links are visual and assembly choices. The four-layer, 2.0 mm board retains the B3 transformer and chassis rails.

<img src="checks/control.jpg" width="490" alt="Onboard USB, MCU, BOOT, RESET, TEST, debug pads and four empty series links within a ground via fence">

### Signal routing

| RP2350A | U4 pin | U7 input → output | Logic probe | Open link | Isolator input |
| --- | ---: | --- | --- | --- | --- |
| GP2 | 4 | 2 → 3 | TP5 AH | R31 | U3.3 |
| GP3 | 5 | 5 → 6 | TP6 AL | R32 | U3.4 |
| GP4 | 7 | 9 → 8 | TP7 BH | R33 | U3.5 |
| GP5 | 8 | 12 → 11 | TP8 BL | R34 | U3.6 |
| GP6 | 9 | Enables 1, 4, 10 and 13 | SW3 TEST | None | None |

R39 holds TEST_N high. Pressing SW3 pulls it low at GP6 and all four buffer enables. Releasing SW3 disables U7, leaving its outputs high impedance. R35–R38 pull the inputs down. R9–R12 hold the isolator input nodes low with 10 kΩ each. R31–R34 are **do not populate** (DNP). Keep them open. The test button and firmware cannot enforce safety if the board is modified or an output fails.

The ground fence contains 72 through vias with 0.75 mm lands and 0.35 mm drills. Each connects to DGND on F.Cu, In1.Cu and B.Cu. Normal spacing is about 2.5 mm with deliberate openings at J3 and U3. The local In2.Cu supply is 3.3 V. No stitching connects to the chassis, primary or secondary. This layout needs emissions, susceptibility and common-mode testing on hardware.

### Programming interface

J3 supplies USB data and 5 V to the AP2112K-3.3 supply. SW1 selects the ROM USB boot path at reset, and SW2 resets the chip. The four SWD pads are TP1 clock, TP2 data, TP3 DGND and TP4 reference voltage. Neither USB nor SWD is a live power-stage service port.

The [MicroPython sources](firmware/) target an RP2350A with 4 MB of flash, a 12 MHz reference and a 150 MHz system clock. The Pico 2 MicroPython build is a candidate for a future standalone logic evaluation. Boot, QSPI compatibility, USB enumeration and debug access remain untested on C1. A blank chip does not contain MicroPython. The two Python files run from the MicroPython filesystem after installation of a compatible image. They are not UF2 files.

[main.py](firmware/main.py) selects low outputs at boot. The console function `pa300.timing(250, 8)` calculates timing without driving a packet. The finite PIO test requires SW3 held, starts only on request, and has no continuous mode. For the [example packet](checks/packet.vcd), the two 577-tick halves give approximately 129.98 kHz, with 144 active ticks and 433 blank ticks per half. These are logic targets before buffer delay. They do not establish gate dead time, current limiting, flux balance or regulated power.

## Verification

| Check | Result |
| --- | --- |
| KiCad 10.0.6 | Zero reported ERC and DRC violations, unconnected items or schematic parity differences after zone refill |
| Independent net and placement comparison | 121 footprints, 348 numbered terminals, all 90 [exported poses](checks/placement-review.csv) matched, DNP links excluded |
| Physical continuity | All 72 fence locations intersect three filled DGND layers. Inner DGND has a single connected polygon. |
| [Pad and track geometry](checks/copper-gaps.csv) | Minimum logic to primary 7.25 mm, logic to chassis 8.525 mm. KiCad checks zones separately. These are nominal layout distances. |
| [Transformer](checks/turns.csv) | Signed section crossings +2, −2, −7, +7. All 573 non-controller tracks and vias, retained component pad locations and board cuts match B3. |
| Deliberate rule violations | KiCad rejected three disposable changes involving USB_DP, QSPI_SS and BOOT_A. Both bootstrap nets are now included in the domain rules. |
| Firmware | Seven host tests passed. All 28 PIO words matched the MicroPython v1.28.0 host assembler. Tests include 751 requested pulse widths, six packet counts, 2,320 release instants, idle and cleanup paths. |
| USB | Routed lengths excluding resistors are 15.782 mm D− and 16.119 mm D+. Both stay on the front layer. Impedance, ESD tolerance and the USB eye remain unverified. |

### Open-link simulation

[360 ngspice cases](checks/feedthrough.csv) compare capacitive feedthrough into one representative isolator input with and without C31–C34. The model assumes 0.05–2 pF across an empty link, 2–10 pF input capacitance, 9.9–10.1 kΩ bias, a 3.3 V step with 1–20 ns edges and a 960 ns pulse. The rising-edge peaks agree with the analytic RC solution. The largest peak dropped from **1.630 V to 0.031 V** with the added 220 pF ±5% capacitors. Use C0G parts. The values are assumed, with no extracted parasitics, clamp currents, package inductance or simultaneous switching. The shunts materially change input timing if a link is ever populated. Leave all four open.

### Why the order is on hold

All five B3 ngspice decks replayed. The [empty-J7 sweep](../pa300-b3/as_drawn.csv) reproduced byte for byte, including 162 base cases and six timestep refinements. In the base set, 18 cases exceeded the 340 V inlet ceiling and 76 exceeded 300 W in the final cycle. The maximum inlet result was 346.87 V. The simulated controller assumes applied drive. C1 has no closed-loop drive and its links are open. These are inherited power-stage stress results, not predictions of the idle board.

- Keep J7 empty. D8 cannot enforce the 340 V ceiling. Cable disconnect, stored energy, overvoltage, inrush, independent trips, sensing, driver supplies and cooling remain unresolved. Review the [fault study](../pa300-b3/RECHECK.md).
- Have the fabricator review 0.15 mm digital trace and space rules on four 70 µm copper layers, the QFN's 0.4 mm pitch, its nine 0.25 mm exposed-pad holes, solder wicking, stencil, annular rings and registration. The DNP pads must stay free of assembly paste. No fabrication pack or approved BOM is included.
- The USB shell alone uses a 0.30 mm copper-to-edge rule at the unplated end to seat the connector at its reference board edge. The remaining non-chassis edge reserve is 1 mm. Validate connector overhang, cable entry, mechanical support and shell clearance with the actual part. The three switches, MCU, USB and inductor use simplified review solids. The renders are illustrative.
- Verify the marked winding direction of L2, Abracon AOTA-B201610S3R3-101-T, dot at pad 1 (CORE). Check effective X5R/X7R values on C16, C17 and C19 at operating bias. Confirm flash timing, oscillator startup, USB current and inrush, regulator temperature, reset behavior, SW3 bounce, leakage, isolation and fault response independently. The placement file is for review only.

## Repeat the checks

From this directory with the full repository present, use the KiCad 10 Python environment for the three PCB checks. Put `kicad-cli` on PATH. Use a regular Python 3.10+ interpreter for host tests and the RC sweep. Set `NGSPICE_LIB` to the shared ngspice library. The inherited power model also requires NumPy and SciPy.

```sh
python scripts/audit.py
python scripts/geometry.py
python scripts/negative.py
python -m unittest discover -s tests
python tests/capture.py
python scripts/feedthrough.py
python ../pa300-b3/verify.py --replay
```

The schematic, layout and local libraries under [hardware](hardware/) are the editable source. The [Backplane](https://github.com/BackplaneWorks/Backplane/tree/fd85c48c535491118057d4593d9269216dc8be0c) project entry points to PA300.kicad_pro. The [KiStack](https://github.com/BackplaneWorks/kistack/tree/c42eda61158cc935b06098b94a542763be0ef804) placement and export guidance informed the review. The [position converter](https://github.com/BackplaneWorks/kistack/blob/c42eda61158cc935b06098b94a542763be0ef804/skills/export/scripts/convert_position.py) ran on the KiCad CSV in millimetres relative to the drill origin with DNP parts excluded. No vendor rotation overrides are implied.

## Design references

The RP2350A circuit, selected land patterns and portions of the rotated local regulator, oscillator and QSPI routing adapt Raspberry Pi Ltd's [RP2350A minimal example](https://www.raspberrypi.com/documentation/microcontrollers/microcontroller-chips.html) for use with its RP2350A. The [reference archive mirror](https://github.com/arturo182/rp2350_minimal_kicad) PCB blob is `9c174c901d174d524b628b63deb06957d4cc0545`. This board changes the stack, supply, USB routing, debug interface, GPIO and surrounding copper. Treat the example as a layout reference. Review the [hardware design guide](https://datasheets.raspberrypi.com/rp2350/hardware-design-with-rp2350.pdf), [Amphenol drawing](https://cdn.amphenol-cs.com/media/wysiwyg/files/drawing/10103594.pdf), [Winbond flash](https://www.winbond.com/hq/product/code-storage-flash/qspi-nor/w25q-jv/?partNo=W25Q32JVSSIQ) and [KiCad library terms](https://www.kicad.org/libraries/license/) before reuse. Third-party materials retain their respective terms.
