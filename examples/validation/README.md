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
