# L1 · 96-turn planar output inductor

**Engineering hold.** L1 is a custom winding assembly around two off-the-shelf [TDK B66335Q0250K187](https://www.tdk-electronics.tdk.com/inf/80/db/fer/e_55_28_21_dg.pdf) E55/28/21DG N87 halves. TDK supplies the distributed gap. The stack uses the existing 46 mm terminal pitch on the host PCB. Its attachment and weight support still need a mechanical design.

[![R3 output inductor above the board, with two ferrite halves enclosing 24 printed winding boards](../review/L1-stack.png)](../review/L1-stack.png)

[KiCad winding PCB](PB3_L1.kicad_pcb) · [Project](PB3_L1.kicad_pro) · [Planar Studio inputs](L1.planar.json) · [Adapted paths](paths.json) · [Engine results](engine-report.json)

## One repeated winding board

[![Single four-turn winding board with the top contact and center opening](../review/L1-face.png)](../review/L1-face.png)

The [generator](../source/coil.mjs) uses Planar Studio's inductor engine to create a two-sided racetrack. It preserves the spirals and replaces the default terminal fans with aligned face contacts. The JSON input is the original winding before that change. The KiCad PCB contains the final contact geometry.

| Feature | Nominal design |
| --- | --- |
| Profile | 36.6 × 50.0 × 1.0 mm FR-4, 18.6 × 22.6 mm center opening |
| Conductors | Two turns per face, 2.64 mm wide, 0.39 mm nominal separation, 4.5 oz per side |
| Series path | P1 on front → two turns → 0.9 mm drilled via → two turns → P2 on back |
| Face lands | 3.2 × 2.8 mm, no through-hole at the contact location |
| Stack | 24 identical four-turn PCBs, all TOP markings oriented alike |
| Connections | 23 P2-to-next-P1 face joints, 23 dielectric interleaves, two formed tabs |
| Height | 24 × 1.0 + 23 × 0.20 = 28.6 mm in a nominal 37 mm core window |
| Envelope | 55 × 50 mm nominal plan, highest point 59.1 mm above the main PCB |

The [interleaf](../magnetics/IL150.dxf) is 0.15 mm thick within a 0.20 mm interface allowance. Its open edge exposes the contact area. The actual bond line, mask relief, planarity and dielectric system are unspecified. The two pins cannot be assumed to carry the weight of the assembly. The 3D model exaggerates outer copper visibility and approximates the tabs. It omits the factory gap details, fasteners and restraints.

A single winding net lets inadvertent copper bridges escape normal connectivity checks. The [independent geometry screen](../review/checks.json) compares the PCB centerlines with the generated paths, follows both turn directions, verifies the via and both contact layers, and measures 0.323 mm minimum separation between nonlocal trace segments and 0.580 mm trace clearance to the profile. The clearance over the 0.30 mm design rule is small. The [KiCad report](../review/L1-drc.txt) lists the default ignored checks. Fabricator review of etching tolerance, the window and heavy copper is still required.

## Electrical screening

The nominal paired factor of 250 nH/turn² gives 96² × 250 nH = **2.304 mH**. The ±10% factor alone gives 2.074–2.534 mH before DC bias. The previous model used 2.2 mH. Planar Studio's air-core estimate refers to one bare PCB. The loaded stack uses the ferrite calculation separately.

The estimated path length is 483.81 mm per board and 11.61 m total. The 20 °C DC estimate including winding vias is **0.489 Ω before joints and tabs**, 22% higher than the earlier 0.400 Ω assumption. At a hypothetical 4 A RMS that is 7.83 W of cold resistive loss alone. At 4 A instantaneous, the linear estimate using the 351 mm² minimum area is 0.274 T nominal or 0.301 T at the high inductance factor. Neither calculation establishes a 4 A rating. Core heating, fringing, proximity effect, layer capacitance, flux swing, DC bias, interconnect resistance and temperature rise need characterization.

## Five-unit price basis

The [JLCPCB calculator](https://cart.jlcpcb.com/quote) estimate used 125 individual boards, enough for 120 installed pieces and five spares. The input was 36.6 × 50 mm, two layers, 1.0 mm FR-4, 4.5 oz, green mask, white legend, 1 µin ENIG, tented via and standard lead time. This was a dimensional estimate without file approval. The [breakdown](../BOM/winding-fab.csv) totals $142.18. Ten E halves add $48.90. A narrower 16-board-per-stack alternative screened at roughly 0.69 Ω in copper alone and saved just $9.52 on bare PCBs. The chosen option trades eight additional joints per unit for lower resistance.

The [open costs](../BOM/unquoted-HOLD.csv) include insulating sheets, assembly fixtures, bond material, joint inspection, tabs, mounting and qualification. A supplier should quote an assembled and tested subassembly. The cost of a good finished unit cannot yet be inferred from the $38.22 per unit in priced materials.

[Main design](../README.md) · [Other magnetics](../magnetics/README.md) · [Model comparison](../review/transfer-screen.csv)
