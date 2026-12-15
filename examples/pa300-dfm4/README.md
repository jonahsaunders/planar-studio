# PA300 · C3 DFM4

> [!CAUTION]
> **ENGINEERING HOLD** · Do not order, assemble, program or energize. Keep J7 and R31–R34 open. The 300 W target remains unproven. The output bank can still deliver energy after shutdown.

[**Circuit explorer**](https://github.com/jonahsaunders/planar-studio/raw/refs/heads/experimental/examples/pa300-dfm4/PA300-DFM4.html) · [Schematic](evidence/PA300-DFM4.pdf) · [Fabrication drawing](evidence/PA300-DFM4-FAB.pdf) · [KiCad project](hardware/PA300.kicad_pro) · [PCB](hardware/PA300.kicad_pcb)

| USB input · J3 | Local enable receiver · U8 |
| --- | --- |
| ![Top mask openings for the five USB pins and six shell lands](evidence/j3.png) | ![Enable tail J4, receiver U8, R49, R50 and C37](evidence/u8.png) |
| The new surface-mount connector eliminates four retention slots. | J4 pin 3 feeds U8 through EXT_EN. Its output drives PERMIT locally. |

Download the explorer and open it offline. Select **J4 → EXT_EN → U8 → PERMIT** to trace the request through sections 06 and 05. Select **Locate** to find each part. The two images show mask openings and top legend.

## What changed on the PCB

- **J3** uses a Molex 47346-0001 footprint with six grounded shell lands, two added ground vias and revised USB routing. Its closest shell land is 0.50 mm from the unplated end.
- **D1 and D2** specify Taiwan Semiconductor ES2J. The previous supplier code was removed. Each SMB pair has 2.50 × 2.30 mm lands on 4.30 mm centres.
- **U8** buffers the guard request on the primary side. R49 and R50 pull the input low. C37 bypasses the local supply. The worst modeled high margin improved from −88 mV to +293 mV at the input and +113 mV at the local loads.

[Electrical and fabrication evidence](REVIEW.md) · [Candidate BOM](evidence/bom.csv) · [Placement review](evidence/population.csv) · [U4 fill locations](evidence/u4-fill-review.csv) · [ERC](evidence/erc.rpt) · [DRC](evidence/drc.rpt)

## What still blocks a build

| Blocker | Evidence |
| --- | --- |
| Stored energy and load changes | The routed board still has no load-side interrupter. A simulated disconnect passed the reduced-power grid. With the higher request, 1,280 of 3,264 cases failed. |
| Cable loss or stuck drive | The separate [G1](../pa300-guard/REVIEW.md) can request shutdown. Ignored requests reached 350.72 V in simulation. There is no independent, rated power cutoff. |
| Assembly and safety | The fabricator must confirm U4, selective via fill, the stack and plated edges. Mechanical fit, thermal limits, isolation, control firmware and the real head need qualification. |

Use the full repository with KiCad 10 and its 3D models. DFM4 reuses local libraries in [DFM3B](../pa300-c3-dfm3/hardware). Its earlier order files, positions, stencil and drill data are incompatible. [Reproduce the checks](REVIEW.md#reproduction).
