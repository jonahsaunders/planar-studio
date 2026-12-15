# PA300 circuit explorer

[Download PA300-explorer.html](https://github.com/jonahsaunders/planar-studio/raw/refs/heads/experimental/examples/pa300-review/PA300-explorer.html) and open it locally in a current browser. The file includes both KiCad drawings and both PCB views. It works offline.

**Engineering hold. Do not order, assemble, program or energize either design.** The G1 circuit can request a stop. It has no independent power interrupt path.

## Trace a connection

1. Choose **Power board** or **Guard G1**. Reference numbers are local to each board.
2. Pick a section, click a part or press **/** to find a reference, value or net.
3. Click a pin to highlight the wires and matching pads. Select a connected pin to follow the signal to another section.
4. Use **Locate** to zoom in on the selected footprint. Drag or use the zoom buttons to inspect the drawing.

The amber ring marks the footprint origin. The board view shows top legend, mask openings and board edges. Cyan marks identify pads on the selected net. These views do not show the routed copper or mechanical envelopes. The crossed J7 and R31–R34 positions on the power board stay empty.

| Project | Schematic | Study |
| --- | --- | --- |
| Power board · C3 DFM3B | [10 sections · A2](../pa300-c3-dfm3/images/PA300-DFM3B.pdf) | [Power, cable and load results](../pa300-c3-dfm3/VALIDATION.md) |
| Interlock · G1 | [6 sections · A3](../pa300-guard/evidence/Guard.pdf) | [Shutdown assumptions and failure cases](../pa300-guard/REVIEW.md) |

## What the drawings predict

[Passive-network checks](check_networks.py) export fresh KiCad netlists. They take the resistor and capacitor values, terminal names and population flags from the drawings and compare ngspice waveforms with independent RC calculations.

| Section | Result with nominal parts |
| --- | --- |
| Power board 03 · Output bank | With only the two discharge strings connected, the time constant is 2.178 s. Each of the six individual resistor opens increases it to 4.356 s. The test uses a normalized 1 V initial condition. This is not a safe handling time. |
| Power board 04–05 · Open links | With R31–R34 absent, each of the four precharged receiver inputs decays with a 2.200 µs time constant despite a pulse upstream. This model omits coupling and IC leakage. |
| G1 01 · Voltage sensing | Both dividers settle at 2.6154 V for a synthetic 340 V input. With a 1 ns input edge and the fitted 22 pF only, both cross 2.5 V after 136.8 ns. This excludes the comparator, isolation and actuator. |
| G1 01 · Open sense path | Each of 12 single opens in the high-side resistors leaves one channel reading low. The other channel still crosses threshold. A common return failure is outside this test. |

These checks confirm idealized passive behaviour only. The [full load study](../pa300-guard/REVIEW.md#stored-energy-and-rapid-load-changes) still shows 320 of 384 unexpected transitions outside the aligned cycle limits. A successful check does not authorize a build.

## Rebuild

Run `python3 examples/pa300-review/build.py` from the repository root with KiCad 10, matching pcbnew bindings, kicad-cli and the standard footprint libraries installed. The script verifies each schematic and PCB, checks pad and net coverage, and embeds their KiCad SVG plots. It supports the current single-sheet projects. Rebuild after changing either design.

Run `python3 examples/pa300-review/check_networks.py` with NumPy and shared ngspice. Set `NGSPICE_LIB` to the library path where needed.

Use `node examples/pa300-review/test.mjs` with the repository's Playwright and Chromium installation to check the saved HTML. The test exercises desktop and phone layouts and saves screenshots in the working directory.
