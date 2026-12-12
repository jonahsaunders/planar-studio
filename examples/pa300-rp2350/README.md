# PA300 · programmable RP2350 logic controller

**A1 engineering prototype. USB and 3.3 V logic tests only.** This separate carrier accepts a non-wireless Raspberry Pi Pico 2 with headers. The RP2350 generates all four command lines in hardware. Use the Pico's own USB port to program it. The existing B3 power PCB is unchanged. Keep B3 disconnected during programming and testing.

[Controller schematic](hardware/PA300-Logic.pdf) · [KiCad 10 project](hardware/PA300-Logic.kicad_pro) · [MicroPython source](firmware/pa300.py) · [Example waveforms](checks/packet.vcd) · [B3 order hold](https://github.com/jonahsaunders/planar-studio/blob/main/examples/pa300-b3/RECHECK.md)

![Top view of the two-layer PA300 logic carrier with the USB end at the top](hardware/carrier.jpg)

The render uses KiCad's generic socketed Pico envelope. The intended part is the [RP2350 Pico 2](https://datasheets.raspberrypi.com/pico/pico-2-datasheet.pdf). Check actual connector overhang, socket heights, orientation and the USB cable before fabrication. The board is unbuilt.

## What you can program

The firmware emits one finite packet on request, idles low at boot and leaves the USB MicroPython console available. The user controls pulse width and packet length. There is no automatic start or continuous mode. One PIO state machine owns four adjacent GPIOs, so Python scheduling does not set individual edges.

This exercises the J3 logic interface only. It does not implement voltage or current feedback, precharge, bootstrap refresh, flux balancing, fault supervision or ignition. The interface buffer cannot protect against arbitrary user code, a stuck switch or shorted gates. There is no connection to J4, its live primary ground or PERMIT. The separate hardware interlock, sensing, energy diversion and thermal protections remain outstanding. Never use a USB cable or computer ground as a connection to the primary domain. Passing the tests does not release either board.

## Program a Pico 2 over USB

1. Use the **Pico 2** build of [MicroPython](https://micropython.org/download/RPI_PICO2/). The host assembly check used the v1.28.0 assembler. Start with a dedicated module, no power-stage connection, and the test switch open. Back up existing files before replacing firmware or boot scripts.
2. For a blank module, hold BOOTSEL while connecting a USB data cable, release it and copy the official Pico 2 UF2 onto the bootloader drive. Wait for the module to restart. The Python files below go on the MicroPython filesystem after the restart.
3. In the extracted controller folder, install [mpremote](https://docs.micropython.org/en/latest/reference/mpremote.html) and check the device list. Substitute the actual Pico serial port for `COM5`. Disconnect other serial tools before opening the port. The two copy commands replace files of the same names.

```sh
python -m pip install mpremote
mpremote connect list
mpremote connect COM5 fs ls
mpremote connect COM5 fs cp firmware/pa300.py :pa300.py
mpremote connect COM5 fs cp firmware/main.py :main.py
mpremote connect COM5 reset
```

After USB reconnects, use `mpremote connect COM5 repl`. You can also save the two files to the root of the Pico using Thonny. From the console, check the timing calculation without generating any outputs.

```python
import pa300
pa300.timing(250, 8)
```

On a **standalone logic fixture** with a 3.3 V logic analyzer and the J2 momentary contact held closed, request one packet.

```python
pa300.burst(250, 8)
pa300.idle()
```

Release the contact after the capture. The first argument is the active fraction of each half-cycle in thousandths. The second is the number of full bipolar periods. An open contact, invalid command or wrong clock rejects the request. Open the contact before resetting, editing software or removing USB. A bare Pico can run `timing()` without the carrier. It lacks the carrier's physical buffer inhibit.

## Electrical interface

J1 is a 2.54 mm logic test header. Its pin order follows [B3 J3](https://github.com/jonahsaunders/planar-studio/blob/main/examples/pa300-b3/checks/pads.csv), which uses fixed 2.50 mm wire tails. They require a harness and do not mate directly. J1 pin 1 sources 3.3 V. Never apply an external supply there. No pin carries a gate voltage.

| J1 | B3 net | Pico 2 physical pin | Function |
| ---: | --- | ---: | --- |
| 1 | VLOGIC | 36 | 3V3 output |
| 2 | DGND | 3 and other digital returns | Logic reference |
| 3 | IN_AH | 4 | GP2, bit 0 |
| 4 | IN_AL | 5 | GP3, bit 1 |
| 5 | IN_BH | 6 | GP4, bit 2 |
| 6 | IN_BL | 7 | GP5, bit 3 |

J2 is for a normally open, momentary dry contact. Pin 1 goes to GP6 (physical pin 9) and all four active-low buffer enables. Pin 2 is DGND. R13 pulls the line high by default. Opening the contact disables the [SN74LVC125A](https://www.ti.com/lit/ds/symlink/sn74lvc125a.pdf) independently of the interpreter. R5–R8 bias the buffer inputs low. R9–R12 bias the output header low when the buffer is disabled. R1–R4 are series resistors. Use two 1×20 mating socket strips for the header-equipped Pico and verify the [pin orientation](https://datasheets.raspberrypi.com/pico/Pico-2-Pinout.pdf). The [component list](hardware/parts.csv) excludes sockets, switch, wiring and enclosure.

## Timing and validation

The firmware reserves PIO0 SM0 and 28 of that block's 32 instructions on a dedicated Pico 2. It requires a 150 MHz CPU clock with an undivided PIO clock. A period is 1,154 clocks, approximately 129.983 kHz. Each half has 577 ticks. A single 32-bit record carries the pulse count, width and all-low interval. Two symmetric halves command AH+BL and AL+BH with a blank interval between them. The largest allowed width leaves 115 ticks (0.767 µs) of commanded all-low time. Actual gate dead time remains unknown. Use only the public API, never raw FIFO writes.

- `burst(permille, cycles=8)` accepts integers 50–800 and 1–256. The 250 / 8 example requests 144 high ticks (0.960 µs) followed by 433 low ticks (2.887 µs) in each half. No new record is queued. The next blocking pull occurs with all outputs low.
- PIO reads GP6 before each pulse. A detected release aborts the packet. The physical buffer can truncate a pulse on release. Contact bounce, signal integrity, propagation delays, clock tolerance, startup behavior and the real USB interface require measurement. An abort can leave unequal half-cycles.
- [The 28 words](checks/bridge.hex) were assembled on a host using the Python assembler from [MicroPython v1.28.0](https://github.com/micropython/micropython/blob/v1.28.0/ports/rp2/modules/rp2.py) with stand-ins for the hardware modules. This text file records the opcodes. Only the official MicroPython UF2 goes onto the bootloader drive. The tests independently encode the source subset and simulate the instructions, including post-decrement jumps, blocking pulls, completion and abort. No Pico was flashed or measured.

From this folder, run the host tests under ordinary CPython 3.10 or later.

```sh
python -m unittest discover -s tests -v
python tests/capture.py
```

The seven tests cover all 751 requested widths, minimum and maximum counts, a 2,320-tick contact-release sweep, boot, invalid arguments, clock errors, timeout and interruption cleanup. The [VCD file](checks/packet.vcd) is an ideal digital reference for the example. It excludes analog edge times, buffer delay and contact behavior.

For CAD checks, install KiCad 10 with its standard footprint libraries and use the matching pcbnew Python interpreter for the last command. Keep assertions enabled. Run from a full repository checkout to include the B3 pin comparison. KiCad 10.0.6 produced the [ERC](checks/erc.rpt) and [DRC](checks/drc.rpt) reports.

```sh
kicad-cli sch erc --severity-error --severity-warning --exit-code-violations -o checks/erc.rpt hardware/PA300-Logic.kicad_sch
kicad-cli pcb drc --refill-zones --schematic-parity --severity-error --severity-warning --exit-code-violations -o checks/drc.rpt hardware/PA300-Logic.kicad_pcb
python tests/verify_board.py
```

The carrier measures 72 × 54 mm on two copper layers, with a nominal 1.6 mm board thickness. The verification compares all 90 pins across 18 footprints with the schematic and an independent net schedule. The checks do not establish manufacturing readiness or electrical safety.
