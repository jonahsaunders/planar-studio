# PA300 · Planar plasma power supply

**C3 DFM3B** · 300 W design target · 115–125 V DC input · 130 kHz · 484 × 160 mm

> [!CAUTION]
> **Engineering hold. Do not order, assemble, program or energize this board.** Leave J7 and R31–R34 open. The board has no independent hardware shutdown. [Review the failed simulations](#what-still-blocks-fabrication).

[![KiCad rendering of the PA300 with the USB controller at left, planar transformer in the middle and output filter at right](images/pa300-assembly.jpg)](images/pa300-assembly.jpg)

*DFM3A rendering. DFM3B keeps the same component locations.* [Full-size top view](images/pa300-top.jpg) · [KiCad project](hardware/PA300.kicad_pro) · [Schematic PDF](images/PA300-DFM3B.pdf) · [KiCad schematic](hardware/PA300.kicad_sch) · [PCB](hardware/PA300.kicad_pcb)

## Follow the circuit

[![T1, the SiC rectifier, L1, the film bank and the discharge paths in the KiCad schematic](images/pa300-output-circuit.png)](images/PA300-DFM3B.pdf)

**Power** · Sections 01–03 follow both bridge legs through T1 to J5 and J6.

**Control** · Sections 08–10 feed the test buffer in 04. The four crossed links stay open before U3 in 05.

[Open the full schematic](images/PA300-DFM3B.pdf) · [Separate G1 interlock](../pa300-guard/README.md)

## Board tour

The PA300 uses the PCB itself as the transformer winding. Follow the board from the USB connector on the left, across the bridge and transformer, to the rectifier and output filter on the right.

<table>
<tr>
<td width="50%" valign="top">
<a href="images/pa300-control.jpg"><img width="100%" src="images/pa300-control.jpg" alt="RP2350A controller, digital isolator U3, gate drivers and bridge transistors Q1 through Q4"></a>
<p><strong>Control and bridge</strong><br>
The dashed line marks the boundary between the RP2350A logic and the primary side. R47 and R48 sit beside the two gate drivers. The firmware exercises logic only.</p>
</td>
<td width="50%" valign="top">
<a href="images/pa300-output.jpg"><img width="100%" src="images/pa300-output.jpg" alt="SiC rectifiers, large output choke L1, two red film capacitors and six bleed resistors"></a>
<p><strong>Rectifier and output filter</strong><br>
The SiC rectifier feeds the large choke L1. The two red film capacitors, C35 and C36, store energy. The six resistors beside them form two discharge paths.</p>
</td>
</tr>
</table>

## Inside the planar transformer

Three openings let the ferrite core pass through the board. T1 has a **4-turn primary** split across the top two layers and a **14-turn secondary** split across the bottom two.

[![Exploded T1 winding stack with two wide orange primary traces and two finer teal secondary spirals](images/pa300-windings.svg)](images/pa300-windings.svg)

*The drawing uses the [winding coordinates](../planar-plasma-300w/analysis/winding.json) checked against this board. It shows only the winding sections, with the layers spread apart for clarity.* [Geometry check](scripts/geometry.py)

## Layout revisions through DFM3B

| Feature | Change | Review still needed |
| --- | --- | --- |
| Bridge returns | Both parallel gaps increased from 0.021 to 0.375 mm. | Confirm etched spacing and switching behaviour. |
| Chassis | H1–H8 now have 3.40 mm plated holes at the original centres. | Confirm mechanical fit and protective bonding. |
| Gate enable | R17, R47 and R48 now share one 1 kΩ part. Worst modeled passive decay fell from 8.69 to 1.55 µs. | Verify J4 drive strength, sequencing and actual shutdown time. |
| Controller stencil | Four U4 windows cover 57.39% of the exposed pad, up from 43.37%. | Confirm fill, cap, mask web, paste transfer and X-ray limits. |
| Silkscreen | The warning triangle clears its border, D8 has one cathode mark, and L1 and SWD labels have more space. | Inspect the final print with actual parts fitted. |

<details>
<summary><strong>Inspect the four silkscreen details</strong></summary>

[![Warning border, D8 cathode mark, SWD pad labels and choke markings](checks/silkscreen.svg)](checks/silkscreen.svg)

This illustration shows selected KiCad strokes at the edited coordinates. It omits surrounding graphics. Use the regenerated top Gerber to check the full artwork.

</details>

## What still blocks fabrication

DFM3B passed the KiCad checks and 49 source and evidence tests. Those tests verify the records, including the failures below.

| Simulation | Result |
| --- | --- |
| Abrupt load changes | 320 of 384 exceeded a limit. Worst cycle power reached 1,733 W against the 300 W target. |
| Ideal source isolation | With the output capacitors still connected, 320 of 384 cases exceeded 300 W. Peak cycle power reached 1,625 W. |
| Cable loss | Two of six cases exceeded 340 V at each of three simulation time steps. The highest reached 351.42 V. |
| Current sensor stuck high | The simulated supervisor missed eight of twelve cases. The independent interruption circuit exists only in simulation. |

Independent shutdown, stored energy, insulation and cooling still need hardware review. The assembler must also confirm J3 retention on the 2.00 mm board and the U4 land and stencil geometry.

**[Validation record](VALIDATION.md)** · [Fabricator review sheet](manufacturing/CAM-REVIEW.md) · [JLCPCB review](manufacturing/README.md) · [Sourcing exceptions](manufacturing/CAM-REVIEW.md#separately-sourced-parts)

## Reproduction

DFM3B supersedes the earlier artwork. Regenerate the board, drawing and drill files together from the same revision. The [review workflow](../../.github/workflows/pa300-dfm3.yml) produces a temporary archive with the refilled project, schematic PDF, assembly model, top legend, simulation tables and SHA-256 checksums. It excludes the complete production artwork and stencil.

Run these commands from `examples/pa300-c3-dfm3` in a disposable checkout of the full repository. Run the first two commands with Python 3.10 or later. The order check returns 2 for a hold or 1 on invalid evidence.

```sh
python3 scripts/recheck.py source
python3 scripts/verify.py --check-order
```

Install KiCad 10 with matching Python bindings, kicad-cli and 3D libraries, NumPy 2, SciPy, ReportLab and shared ngspice. Set KICAD10_3DMODEL_DIR and NGSPICE_LIB for the installation. These commands overwrite generated files and refill the board.

```sh
python3 scripts/recheck.py cad
python3 scripts/recheck.py simulation
python3 scripts/recheck.py results
```

The CAD stage compares the saved tables to fresh exports and checks ERC, DRC, parity, copper, windings, paste, drills, bodies and legend. It injects seven spacing and four legend faults. Inspect the generated assembly.glb, legend.csv and PA300-F_Silkscreen.gto together.

The simulation stage uses [six prior open-load cases](checks/no-trip.csv) as inputs. It repeats the passive, averaged, head-step, supervisor, backup, outlet, return-path, stored-energy and cable-loss studies. The results check includes [reference data](../pa300-c3/VALIDATION.md) for unchanged power-stage studies. Expected failures are retained as regression controls.

[All hardware examples](../README.md) · [Planar Studio](../../README.md)
