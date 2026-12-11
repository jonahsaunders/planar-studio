# Validation records

[records.json](records.json) keeps geometry, measurement provenance, model
predictions and signed errors together. Positive error means the prediction
was high. A null measurement means a board still needs bench data.

| Coil | Source | Measured resonance | Predicted | Error |
| --- | --- | ---: | ---: | ---: |
| TxA | Published, development | 112.2 MHz | 191.38 MHz | +70.57% |
| TxB | Published, development | 70.4 MHz | 85.48 MHz | +21.43% |
| TxC | Published, held out | 32.6 MHz | 33.31 MHz | +2.17% |

All three coils come from [one study](../measured-inductor/README.md).
The generated TxA fits 4.5 of five turns. For TxB, the paper tabulates
impedance at 1 MHz. The remaining points come from plots. Phase is derived
from R and X. These errors include both geometry and modeling differences.
Keep the full set when comparing revisions. Run `node tests/validation.mjs`
from the repository root to check the stored predictions and residuals.

## Collect new observations

Follow the [coupon procedure](../inductor-coupons/README.md) to measure A
and freeze any model changes before comparing B. Preserve each raw sweep,
its manifest and the board hash. Record a separate observation for each board
copy along with instrument, calibration plane, fixture, temperature, model
commit and uncertainty. Keep the original predictions for comparison.

For [CoilTile A3](../coil-tile/README.md), follow the
[logger setup](../coil-tile/software/README.md) first. Capture a stationary
baseline and then a stationary target over channel 2. Use fresh file names
because the logger overwrites its output. Keep the same board, drive codes,
temperature, mounting, sample interval and power supply for both runs.

```sh
python examples/coil-tile/software/coiltile.py --headless --samples 100 --csv baseline.csv
# Position the target before starting the second capture.
python examples/coil-tile/software/coiltile.py --headless --samples 100 --csv target.csv
node examples/validation/coiltile.mjs baseline.csv target.csv 2 > response.json
```

The analyzer checks frame order, hardware mode, counts, nominal frequency,
sensor status and drive settings. It requires 20 or more complete frames per
capture. It reports file hashes, channel means, sample standard deviations,
percent shifts and each channel's shift divided by the selected channel's
shift. A zero denominator yields null. Check shifts against drift and noise
before interpreting a ratio. The reference is nominally 43 MHz. Absolute
inductance needs a calibrated reference and known tank capacitance.

Repeat across channels and distances. Include an empty repeat to estimate
drift. Archive target material, size, position, distance, board ID and the
two raw files with each result. The software demo and parser fixtures are
synthetic and must stay outside the bench data.

## Independent inductance comparisons

Run `node examples/validation/matrix.mjs` or open **Simulation → Published
comparisons and model limits** in the Inductor workspace. The CI validation
artifact includes the inputs, outputs and signed residuals. Positive errors are
overestimates. These measurements are external references. Planar Studio has
no original artwork, fixture de-embedding data or repeated measurements for them.

- Claudia Pacurar et al., [Mathematics 13 (2025), 348](https://doi.org/10.3390/math13030348),
  Table 12. The 20 oval examples use the measured inductance column at 10 kHz.
  We convert major and minor outside diameters to trace centerlines and approximate
  the artwork with stadium spirals. The FR4 is 1.51 mm thick and copper is 35 µm.
  The median and maximum absolute percentage errors cover only full-turn
  reconstructions. Different end leads, spacing and bend treatment can change L.
- Sinda Kaziz et al., [Sensors 23 (2023), 290](https://doi.org/10.3390/s23010290),
  Tables 1 and 2. The square sensor is a separate check on L and series R at
  1 MHz, capacitance and resonance. Table 1's inner span cannot be matched
  with the stated turn count, width, gap and external span in this generator.
  The reconstruction uses the external span, 17 µm copper and an assumed 1.6 mm
  board. The reported L, C and resonance are independent entries, with no
  attempt to force them to satisfy the ideal lumped resonance equation.

The numerical inputs in [published.js](../../web/js/engine/published.js) were
adapted from these papers under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
No comparison here is used to fit a correction factor. No confidence interval
for a new design follows from these examples.

## Interpreting the residuals

All 18 complete oval reconstructions underestimate the measured inductance.
Their mean signed error is −13.59%. The median absolute difference is 14.21%
against the measurements and 5.67% against the Q3D simulations reported in
the same paper. Two incomplete windings stay in the report but do not enter
these statistics. The comparison cannot separate artwork, fixture and solver
effects. The engine applies no global correction.

The [four-layer reconstruction](holdout.mjs) uses Tables 1–3 in
[Sensors 22 (2022), 3815](https://doi.org/10.3390/s22103815). The study
reports a 54.2 µH average inferred from resonance across 15 coils. The model
predicts 52.47 µH (−3.19%) assuming 35 µm foil, series windings and the
reported layer distances as center spacings. This is one geometry. It stays
separate from training data and oval statistics. The regression check allows
5% absolute error for this particular reconstruction.

## Planned process matrix

The same command writes 16 screening cases to `dist/validation.json`. Two
shapes, four layer counts and two copper weights form a full factorial design.
All measured values start as null. An electrical prediction alone does not
qualify a board for fabrication. Resolve routing findings, inspect the stack
and run DRC before ordering, then record the fixture, lot and raw traces.
