# Field Buck · One-board magnetic coupling experiment

**Rev 01 is an unbuilt engineering prototype.** The electrical target per active row is 5 V in, 1.8 V out at up to 0.5 A, with forced PWM around 2.4 MHz. Power one row at a time. JLCPCB has yet to approve the design or reserve parts.

[Download the complete review package](FieldBuck-review.zip?raw=true) · [KiCad 10 project](kicad/) · [Schematic](review/Schematic.pdf) · [Copper layers](review/Copper.pdf) · [Assembly notes](ASSEMBLY.md) · [Bench procedure](TEST.md)

| Top · four converters and four passive test structures | Bottom · floating guards and common ground return |
|:--:|:--:|
| <img src="review/top.png" width="350" alt="Four horizontal rows of buck stages and passive coils with the linear baseline and converter monitor beneath"> | <img src="review/bottom.png" width="350" alt="Rear view of the paired windings, three guard shapes and the narrow vertical ground plane"> |

The entire experiment fits on a **144 × 196 mm two-layer PCB**. All 32 fitted parts go on the top. The eight air-core windings and six guard patterns are etched in the PCB copper. The same assembly includes a linear supply, a 12-bit ADC and a DC reference. A removable test fixture selects the source for each run. No depaneling, ferrite fitting, winding, firmware loading or soldered links are required.

## Research question

Can a passive copper loop be shaped to protect a specific nearby sensing location while retaining useful converter inductance? The proposed contribution is a design rule for a defined probe volume. Novelty and measured performance are open questions.

A closed guard acts as a shorted turn. Current induced by the converter winding produces a second magnetic field. Moving one side of the guard changes the field at the probe and changes the impedance seen by the converter. The split loop tests whether the effect depends on circulating current. Each powered stage has a corresponding passive structure to separate changes in coil impedance from changes in switching behavior.

| Row | Back copper | Modeled L | Modeled ripple, peak to peak | Highest relative pickup in target volume |
|---|---|---:|---:|---:|
| A | No guard | 1.120 µH | 0.428 A | 0 dB reference |
| B | Closed circle | 0.985 µH | 0.487 A | −7.64 dB |
| C | Closed offset ellipse | 1.009 µH | 0.476 A | −17.09 dB |
| D | Same ellipse with a gap | Measure | Measure | Open-loop control |

These are **single-station model predictions** at the nominal operating point. The last column is the highest of 27 pointwise voltage ratios relative to A in dB. At other azimuths B can outperform C. Local cancellation cannot establish global emissions compliance. The [neighbor calculation](model/neighbors.csv) adds all four closed guards on the assembled PCB. It predicts −17.06 dB for C and a maximum pointwise change of 0.135 dB across all rows. This calculation assumes open inactive windings and negligible current across the two split guards. Ground return currents, fixture coupling, inactive converter terminations and capacitive pickup still require measurement.

## Geometry and model

The [Planar Studio input](model/Planar-Studio-L1.json) describes the unguarded winding. The [model](model/model.mjs) uses this repository's coil engine. Four turns per layer are connected in series. The nominal outside centerline diameter is 20 mm, trace width 0.85 mm, gap 0.25 mm, copper weight 1 oz and board thickness 1.6 mm. The winding model predicts about 236 mΩ DC resistance at 25 °C. The PCB adds the terminal connections and test leads.

The 2 mm wide guards are floating back copper. B has a 13.5 mm centerline radius. C has semiaxes of 15.125 and 13.5 mm, shifted 1.625 mm toward the probe. D has a roughly 1.70 mm copper gap near the local positive Y extremity. The passive copies are rotated 180°.

The solver divides each closed guard into seven coupled strips and solves for complex induced currents at the switching fundamental. It uses the resulting reflected impedance in the current and pickup estimates. A [geometry sweep](model/sweep.csv) includes different strip counts and an equal-copper-area circular comparison. A [stress sweep](model/robust.csv) picks a 16.75 mm reach toward the probe by minimizing the worst sample over 23 geometry choices. The [27 combinations](model/corners.csv) use 2.0, 2.4 and 2.8 MHz, guard resistance factors 1, 1.12 and 1.7, and winding-to-guard mutual factors 0.9, 1 and 1.1. These are sensitivity cases. The worst C sample is −12.52 dB. A [simplified return path](model/return-path.csv) gives −16.00 dB at nominal conditions. Absolute pickup, losses and thermal limits need bench validation.

## Reproduce the results

Use a checkout of the experimental branch so the scripts can import the Planar Studio engine. From this example directory, use Node.js and Python with NumPy. Tested with Node 24, Python 3.11 and NumPy 2.4. The scripts write results to the current working directory.

```sh
mkdir results
cd results
node ../model/model.mjs
python ../model/evaluate.py
node ../model/neighbors.mjs
python ../model/neighbors.py
python ../model/check_cam.py
```

The [probe sweep](model/probe.csv) includes the target volume, a line scan and a wider azimuth scan. The CAM script compares the exported windings and guards with the computed geometry and checks the fabrication and placement files. See the [recorded CAM checks](review/CAM.txt), [schematic checks](review/ERC.txt) and [PCB checks](review/DRC.txt). The [export instructions](ASSEMBLY.md) cover KiStack and KiCad.

The decisive experiment is a paired measurement of pickup, inductance, efficiency and temperature across independently assembled boards. Use the [test procedure](TEST.md) and [blank log](review/Measurement-log.csv) before making performance claims.
