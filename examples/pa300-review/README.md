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

## Rebuild

Run `python3 examples/pa300-review/build.py` from the repository root with KiCad 10, matching pcbnew bindings, kicad-cli and the standard footprint libraries installed. The script verifies each schematic and PCB, checks pad and net coverage, and embeds their KiCad SVG plots. It supports the current single-sheet projects. Rebuild after changing either design.

Use `node examples/pa300-review/test.mjs` with the repository's Playwright and Chromium installation to check the saved HTML. The test exercises desktop and phone layouts and saves screenshots in the working directory.
