# FieldBuck Crossover

Can changing only the connections between four printed coils reduce what a nearby sensor picks up? This KiCad 10 board puts the proposed winding, its straight-link control, a conventional spiral and a shielded chip inductor on one 100 × 160 mm board. Each row has a **5 V to 3.3 V buck** and a separate **four-terminal impedance sample**. The test load is 0.75 A per active converter. Operate one row at a time.

**Revision 01 · Unbuilt engineering prototype.** This is a local magnetic pickup experiment. The dimensions and export files have been checked digitally. Supplier acceptance, component availability and hardware performance are open.

[Download the review package](Crossover-review.zip?raw=true) · [JLCPCB handoff](ASSEMBLY.md) · [Test procedure](TEST.md) · [1:1 fixture drawing](review/Fixture.pdf) · [Schematic](review/Schematic.pdf)

![KiCad render of the row B converter showing the pickup crosshair between four etched lobes](review/detail.png)

The small white cross marks the prescribed pickup position. The two plated vias at either end of B's middle link move that link to the front. Its return takes the opposite path on the back. This reverses the contribution of the middle links near the probe while keeping the four lobe polarities and the placement of the regulator and capacitors fixed.

## What the board tests

| Row | Powered / passive | Winding | Estimated L | DCR at 20 °C | Maximum modeled pickup coupling |
| --- | --- | --- | ---: | ---: | ---: |
| A | L1 / L5 | Four lobes with parallel links | 470.5 nH | 227 mΩ | 199.3 pH |
| B | L2 / L6 | Four lobes with crossed links | 473.2 nH | 230 mΩ | 22.9 pH |
| S | L3 / L7 | Four turns on each layer in series | 470.3 nH | 131 mΩ | 3,548 pH |
| C | L4 / L8 | Shielded Murata chip | 470 nH nominal | Measure | Measure |

**Prediction to challenge.** A 4 mm receiver loop scanned over a 1 mm cube gives an **18.8 dB** reduction in the ratio of the A and B maxima for equal excitation. The model closes the winding terminals with a short straight line. It omits other board currents, the switch electric field, the probe cable and nearby copper. At a fixed height of 5 mm the [wider scan](model/spatial.csv) peaks around 1.33 nH for A and 1.34 nH for B near the lobes. A sensor at the crosshair could benefit even if the largest field elsewhere barely changes.

**Hardware criterion.** At 5 V input and 0.75 A load, ask whether B reduces the worst measured fundamental pickup by at least 10 dB versus A while maintaining 3.3 V ±3%, losing less than one percentage point of efficiency and staying below a 30 °C winding rise in still air. Use [TEST.md](TEST.md) for the paired experiment and uncertainty checks. S measures the copper loss tradeoff. C is a practical alternative with the inductor close to the regulator. The C crosshair preserves the sensor location relative to the regulator.

## Open the design

Open [Crossover.kicad_pro](kicad/Crossover.kicad_pro) in KiCad 10. Keep the entire [kicad](kicad/) directory together. The symbol, footprint and STEP libraries use project-relative paths. All 18 fitted parts have local [3D models](kicad/models/). These are custom nominal package envelopes and terminals. The printed windings, fixture pads, holes and probe windows are board features. Use the KiCad 3D viewer for copper and silk. The [STEP](review/Crossover.step) and [GLB](review/Crossover.glb) exports are mechanical assemblies.

**Preserve the locked conductors.** L1–L3 and L5–L7 are physical tracks and vias on the SW or P net. The small net tie at the far end of each winding represents its electrical exit to OUT or N. A shortcut between those endpoints would bypass the inductor and could pass ordinary connectivity checks. Recheck the winding paths after edits.

| Component side | Back |
| --- | --- |
| ![Power on left, passive samples on right](review/top.png) | ![Ground islands and rear winding layers](review/bottom.png) |

## Evidence and reproduction

- [Schematic ERC](review/ERC.txt), [board DRC and schematic parity](review/DRC.txt), [both copper layers](review/Copper.pdf) and [export audit](review/Verification.txt) accompany the design. The reports list the checks KiCad ignores. The separate audit matches every 0.95 mm winding segment and transition to the model, checks the board outline, via and hole counts, mask windows, stencil centers, fixture pad positions, assembly coordinates, part numbers and exported 3D references.
- Run `python verify.py` from this directory with Python 3.10 or newer. To re-export, put KiCad 10's `kicad-cli` on PATH and run `python export.py /path/to/kistack new-build`. Use a fresh output path. This runs ERC, DRC with schematic parity, KiStack position conversion, fabrication and assembly exports, rendering and verification. The fixture drawing and scan coordinates describe Rev 01. Regenerate them if the physical layout changes.
- Reproduce the magnetic study in a working copy. In [model](model/), run `node study.mjs`, `node corners.mjs`, `node spatial.mjs`, `python spacing.py` and `python flux_check.py` in order. Use Node 22+ and Python with NumPy. Outputs are rewritten in place. Return to this directory and run `python verify.py` again. The scripts calculate paths and predictions. The KiCad project is the editable design source.
- [Lobe.json](model/Lobe.json) opens one building block in Planar Studio. [model.mjs](model/model.mjs) replaces automatic leads, connects four lobes and specifies the crossover. A.json, B.json and S.json hold the complete paths in millimeters. H is a numerical polarity study only. [results.json](model/results.json) and [pickup.csv](model/pickup.csv) give the nominal predictions. [tuning.csv](model/tuning.csv) records the geometry sweep.
- [Sensitivity](model/sensitivity.csv) uses a reduced grid and selected perturbations. [Flux check](model/flux_check.csv) integrates the field over the loop disk independently on 27 points for each of A and B. The gap check omits neighbors separated by less than 1.7 mm along the path. [Operating cases](model/operating.csv) use a continuous periodic RL approximation with constant switch resistance. Negative valleys invalidate it for unidirectional operation. The file includes hypothetical stress cases above the board test current. It does not model control-loop stability, startup or thermal limits.

The [Planar Studio engine](https://github.com/jonahsaunders/planar-studio/tree/8eba16e03e5060c6492d6468f5b3dbf7eb5377a7/web/js/engine) supplies geometry, filament integrals and via resistance. The design used [KiStack](https://github.com/BackplaneWorks/kistack/tree/c42eda61158cc935b06098b94a542763be0ef804) for board review and the manufacturing export workflow, including its placement converter. KiCad 10.0.6 generated the PCB outputs. The [other Field Buck experiment](https://github.com/jonahsaunders/planar-studio/tree/experimental/examples/field-buck) studies copper guards and 1.8 V stages.

