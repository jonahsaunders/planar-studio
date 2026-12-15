# PA300 C3 DFM3A · Planar plasma power supply

**Engineering hold. Do not order, assemble or energize. Leave J7 and R31–R34 open.** This 115–125 V DC, 130 kHz design targets 300 W. Independent shutdown, load limits, insulation and thermal performance remain unverified. Firmware exercises logic only.

[KiCad project](hardware/PA300.kicad_pro) · [Schematic](hardware/PA300.kicad_sch) · [PCB](hardware/PA300.kicad_pcb) · [JLCPCB review](manufacturing/README.md) · [Validation](VALIDATION.md)

[**Fabricator review sheet**](manufacturing/CAM-REVIEW.md) · [Sourcing exceptions](manufacturing/CAM-REVIEW.md#separately-sourced-parts)

DFM3A supersedes the DFM3 artwork. Both bridge return channels now measure 0.375 mm along their parallel runs. H1–H8 use 3.40 mm plated holes at the original centres. The board, drawing and drill file must travel together. Discard earlier plots when reviewing this version.

![DFM3A warning, SWD, L1 and D8 details](checks/silkscreen.svg)

The detail drawing uses selected KiCad stroke paths moved to the edited coordinates. It omits surrounding graphics. Use the regenerated Gerber for artwork inspection.

| Area | Design change | Remaining check |
| --- | --- | --- |
| Silkscreen | The frame clears the warning triangle. D8 has one visible cathode mark. L1 and its ratings clear the body. SWD labels have more space. | Confirm the final print with actual parts fitted. |
| Enable | Two local 4.7 kΩ pull-downs supplement R17. | Verify drive current and turn-off timing. Passive decay took up to 8.69 µs in the model. |
| Fault studies | Simulations test interruption and load transfer outside the board. | Local storage, failed switches and abrupt load changes remain unresolved. |

The [review workflow](../../.github/workflows/pa300-dfm3.yml) refills the board and rebuilds the evidence. A successful run provides a temporary engineering archive with the refilled project, schematic PDF, assembly model, top legend, simulation tables and SHA-256 checksums. It excludes the complete production artwork and stencil. Regenerate all files together from the same revision.

## Reproduction

Use a disposable full checkout from this folder. Run the first two commands with Python 3.10 or later. The order check returns 2 for a hold or 1 on invalid evidence.

```sh
python3 scripts/recheck.py source
python3 scripts/verify.py --check-order
```

Install KiCad 10 with matching Python bindings, kicad-cli and 3D libraries, NumPy 2, SciPy, ReportLab and shared ngspice. Set KICAD10_3DMODEL_DIR and NGSPICE_LIB for the installation. These commands overwrite generated files and refill the board.

```sh
python3 scripts/recheck.py cad
python3 scripts/recheck.py simulation
python3 scripts/recheck.py results
python3 scripts/returns.py
```

The CAD stage compares the saved tables to fresh exports and checks ERC, DRC, parity, copper, windings, paste, drills, bodies and legend. It injects seven spacing and four legend faults. Inspect the generated assembly.glb, legend.csv and PA300-F_Silkscreen.gto together.

The simulation stage uses [six prior open-load cases](checks/no-trip.csv) as inputs. It repeats the passive, averaged, head-step, supervisor, backup and outlet sweeps. The results check includes [reference data](../pa300-c3/VALIDATION.md) for unchanged power-stage studies. The last return-path experiment is separate. Expected failures are retained as regression controls.
