# PA300 B2 order review

**HOLD • 12 December 2026 • Do not order, assemble or energize B2.** The PCB files reproduce the intended layout. Several fault models exceed design limits and key protection, magnetics, cooling and insulation decisions are still open. The board has no measured 300 W continuous rating.

[Reviewed design](../planar-plasma-300w/README.md) · [Original validation](../planar-plasma-300w/VALIDATION.md) · [Supplier review](../planar-plasma-300w/manufacturing/README.md) · [Reproduction](#reproduce-the-review)

## What changes the order decision

| Finding | Evidence | Decision before any fabrication release |
| --- | --- | --- |
| The voltage envelope is inconsistent | At a requested 340 V RMS across the resistor and 300 W, the model exceeded the 340 V peak limit at the head input in 384 of 384 cases. At 339 V, 288 exceeded it. | Define separate load and head limits with margin for ripple, regulation error, startup and faults. Requalify the upper operating range. |
| Rectifier stress depends on the model | The [source-fed stress calculation](../planar-plasma-300w/analysis/driven-ringing.csv) exceeded 1,700 V in 5 of 72 cases and reached 2,053 V. An explicit five-diode [ngspice model](bridge.csv) peaked at 1,262 V across a single diode. | Resolve commutation currents, diode charge, layout and cable parasitics. Qualify damping, loss and per-device margin. J7 stays empty. D8 is downstream of L1. |
| Bias and command integrity | [Six of 162](../planar-plasma-300w/analysis/bootstrap.csv) steady minima were at or below 8.05 V. A single recharge from zero was below 9 V in 136 rows. The latter repeats each starting condition for two gate charges. | Validate startup sequencing, minimum bias, hardware interlock, flux balance, peak trip and latched shutdown. The driver permits simultaneous high and low commands. |
| Loss of arc and short circuit | With drive removed, 6 of 24 [gap cases](../planar-plasma-300w/analysis/gap-opening.csv) reached the 6 kV model stop. In the added output-short screen L1 reached its 4 A specification point in as little as 16.23 µs. | Require a qualified head, diversion path and independent protection. Verify interruption, broken return and failed protection. A simulation stop gives no upper voltage bound. |
| Control and heat | [Sensor lag](../planar-plasma-300w/analysis/sensors.csv) left 45 of 405 cases unstable at 1 and 10 µs sensor lags and 2.5 cycles of latency. [Thermal sensitivity](thermal.csv) exceeded 175 °C in 25 of 432 combinations. | Require measured plant, controller, loss, cooling and shutdown evidence. The PCB omits the external controller, independently protected source and safety system. |
| Build definition | Neither L1 nor the T1 restraint has an approved manufacturing drawing. Header fit on the 2 mm stack and the edge process remain open. | Resolve the [off-board and post-assembly list](../planar-plasma-300w/manufacturing/post-assembly.csv), component identities, isolation and supplier tolerances on a revised design. |

These are deterministic scenarios. Counts quantify test coverage and cannot predict field failure rates. No hardware testing, vendor acceptance or safety certification took place.

## Independent electrical checks

### Steady load and fault boundary

[limits.py](limits.py) solves the B2 switched linear plant with a new duty root search and trapezoidal power integration. It reproduces the original 192 resistor cases within 0.0000036 effective duty and 0.0016 V peak. The original sweep stopped at 375 Ω, equivalent to about 335.4 V RMS at 300 W. Its 192 passing cases never exercised a requested 340 V across the resistor.

[The extended sweep](limits.csv) covers 18 target points, each with three input voltages and independent endpoints for L1, bypass capacitance, head inductance, hot resistance, leakage, dead time and magnetizing inductance. The last three terms change the command and current estimates. There are 48 waveform solves and 384 combinations per target.

| Load target at 300 W | Highest head input peak | Cases over 340 V |
| --- | ---: | ---: |
| 300 V | 301.79 V | 0 / 384 |
| 335 V | 336.55 V | 0 / 384 |
| 338 V | 339.53 V | 0 / 384 |
| 339 V | 340.52 V | 288 / 384 |
| 340 V | 341.51 V | 384 / 384 |

No row establishes a safe setting. The head inductor has series resistance and the bypass voltage has ripple. The original 336.96 V peak leaves about 3 V before the operating target. A separate [50 pF coupling scenario](../planar-plasma-300w/analysis/injection.csv) can add 7.08 V before conduction.

The short model forces J5–J6 to zero at the start of a drive interval, then propagates the choke current with unchanged effective duty and B2 resistance and diode drops until 4 A. The shortest interval occurs at the 100 V, 3 A target. It estimates L1 current only. Cable impedance, capacitor discharge current, saturation, source current limiting and actual trip timing are unknown. The 4 A figure is a proposed choke specification, not a safe trip threshold.

### Switching transients

[bridge.py](bridge.py) applies a finite-slope bipolar source through secondary-referred leakage and resistance to D3–D7, L1, the B2 approximation of D8 and the head network. Diode reverse voltages are measured separately. The fitted charge model uses the [Wolfspeed data sheet](https://assets.wolfspeed.com/uploads/2024/02/Wolfspeed_C6D10170H_data_sheet.pdf), pages 1–2. It matches typical capacitances of 1,227, 53 and 52 pF at 0, 800 and 1,700 V and 126 nC at 1,700 V. Calculated energy is 77.94 µJ against 79 µJ typical. The forward curve approximates 1.45 V at 10 A near room temperature.

The grid spans 115 and 125 V, 34 and 375 Ω, 1–3 times leakage, 20/80/200 ns transition times and 0.75/1/1.25 times nominal charge. Those multipliers are sensitivity assumptions. Each run starts from the ideal periodic load state with zero leakage current, applies six cycles at fixed B2 effective duty and uses a 1 ns maximum step. There is no regulating loop, primary device model, avalanche, common-mode network or plasma model.

- 24 of 108 cases crossed 340 V at the head input in the first cycle. Over six cycles, 51 crossed it, all at 375 Ω. The highest refined peak was **367.28 V**. This is open-loop transient behavior under assumed initial conditions. It does not establish a steady output voltage.
- No modeled diode exceeded 1,700 V in this grid. The [highest reverse-stress deck](worst.cir) gave 1,261.70 V. Refining the step to 0.5 and 0.25 ns gave 1,261.85 and 1,261.90 V. Four refinement rows are separate from the 108 cases.
- The original stress proxy starts with imposed leakage energy and an effective lumped differential capacitance. The bridge model develops current from its drive waveform and nonlinear junction charges. Neither bounds every switching history. Do not replace the 2,053 V warning with the lower estimate.

### Bias, heat and insulation

The [TI UCC27714 data sheet](https://www.ti.com/lit/ds/symlink/ucc27714.pdf) gives maximum high-side on and off thresholds of 9.0 and 8.05 V. One incomplete charge does not predict a failed startup after multiple refresh intervals. The minimum steady result was 7.03 V. The winding-bias calculation adds 50 mT in 84 cycles given a persistent uncompensated 10 ns error at 125 V.

The [thermal overlay](thermal.csv) combines the 36 B2 cooling cases with 12 primary body-diode recovery scenarios. It assigns all extra loss equally to the four MOSFETs through the shared plate. In the hottest original case, four assumed hard events per cycle at 1,000 nC add 65 W and raise estimated junction temperature from 137.31 to 183.62 °C. The [IRFP4868 data sheet](https://www.infineon.com/assets/row/public/documents/24/49/infineon-irfp4868-datasheet-en.pdf) gives a 175 °C maximum. Actual charge depends on operating conditions. The overlay holds thermal resistances fixed and excludes additional damping loss. Values beyond the device limit indicate failed assumptions, not sustainable temperatures.

The reproduced 2D field study reached 5.87 kV/mm in the central sampled laminate for an assumed +6 kV common-mode event. The layout checks found 8.775 mm between selected same-layer primary and secondary features and 3.20 mm from secondary copper to the core cutout. Opposing windings overlap through the laminate. These distances and the field study cannot establish creepage, withstand, partial discharge or repetitive impulse performance.

## CAD and supplier audit

- [Archived B2](../PA300-B2-engineering.zip) SHA-256 is `bc2532014c3477e99346d1f180374ed99b25507ade2fd320cc4ef577c5ff698f`. The 170 entries passed the manifest. All 171 extracted files including the manifest matched their Git blobs at [97ec247](https://github.com/jonahsaunders/planar-studio/commit/97ec24713d1fff653bb0fb8ac66783e01b7444fd).
- KiCad 10.0.6 regenerated the 10.0.8 package with zero configured ERC/DRC warnings, errors, unconnected pads or parity issues. The pin schedule and netlist agree on 156 pins. Enabling extra checks on a disposable copy flagged T1's missing courtyard and the same 21 footprint-filter mismatches in the schematic and PCB for D3–D7, H1–H8, J1–J7 and L1. Review the custom footprints against drawings. The filter findings alone do not show incorrect connectivity.
- Regenerated BOM and CPL tables matched all 44 placements across 15 part numbers. All 11 CAM members match after omitting timestamps and generator version headers. Artwork checks covered 179 plated holes, 156 winding strokes, two intentional ties, 98 paste apertures and six plated edge segments. The [edge drawing](../planar-plasma-300w/manufacturing/EP-01.pdf) remains separate.
- The fresh STEP export was checked directly with Open Cascade. All 255 component solids matched 58 poses across 17 local models. Of 1,653 pairs, 81 required close inspection. No nominal collision was found. All 54 through-board solids cleared the laminate and the 52 fitted holes reproduced the [lead margin table](../planar-plasma-300w/checks/fit.csv). Real parts, cabling, retention, tab isolation and cooling can change clearances.
- [JST XH](https://www.jst-mfg.com/product/pdf/eng/eXH.pdf) specifies a 1.6 mm PCB and a 0.90–1.00 mm hole. B2 uses 2.00 mm and a nominal 1.00 mm hole. With the [published through-hole tolerance](https://jlcpcb.com/capabilities/Capabilities) of −0.08/+0.13 mm, the bore could be 0.92–1.13 mm. At the low end the 0.64 mm square post has only 0.0075 mm nominal radial clearance before positional errors. The high end exceeds the drawing. Obtain fit and solder-fill approval or change the interface.
- The 484 × 160 mm board fits the published [Standard single-board size](https://jlcpcb.com/capabilities/pcb-assembly-capabilities) when rotated. Confirm rails, handling, all-layer 2 oz copper, pressed dielectrics, routed windows and [selective edge plating](https://jlcpcb.com/help/article/pcb-design-instructions-for-edge-plating) together.
- Fourteen LCSC product page titles matched the [15 BOM lines](../planar-plasma-300w/manufacturing/PA300-BOM.csv). For D1/D2 the indexed Yangjie ES2J entry conflicted with a missing [C698728 product page](https://www.lcsc.com/product-detail/C698728.html). Confirm identity, availability, package, orientation and dynamic behavior. No substitute is approved. Catalog matches do not confirm stock or PCBA availability.

## Reproduce the review

Run from this directory beside the original example. The review adds no order files. Use the exact archived bytes for integrity checks. If a checkout changed line endings, extract the B2 archive and pass `--source PATH_TO_EXTRACTED_PA300_B2` to the verifier.

```sh
python verify.py
python limits.py
python bridge.py
python verify.py --check-order
```

- [verify.py](verify.py) uses the Python standard library. The normal command exits 0 when the **known hold** is reproduced. The order check exits 2 for the hold. Invalid evidence reports an error. It cannot release hardware.
- For the full comparison, regenerate a **separate** B2 copy using the [original instructions](../planar-plasma-300w/README.md#inspect-and-reproduce), then run `python verify.py --rerun PATH_TO_REGENERATED_COPY`. All 14,793 rows across 24 analysis tables matched the snapshot within relative tolerance 1e-6 or absolute tolerance 1e-8. Binary archives and renderings need not be byte-identical.
- The new solvers overwrite their local results. This review used Python 3.13, NumPy 2.4.4, SciPy 1.18.1 and ngspice 46. Set `NGSPICE_LIB` to a shared ngspice library, such as KiCad's ngspice.dll on Windows. The original studies also used Node 24 and Matplotlib. The included [B2 regression](../planar-plasma-300w/scripts/regress.py) passed with its expected faults.

A revised design needs independent engineering review of the protection and supplier drawings before a prototype decision. Production release also requires instrumented first-article, isolation, fault and endurance evidence as listed in the [B2 qualification plan](../planar-plasma-300w/documents/PA300-B2-review.pdf).
