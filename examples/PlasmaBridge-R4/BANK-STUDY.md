# Stored-energy design experiment

**Original R4 comparison.** This experiment preceded the [R4D damped bank](R4D/README.md). The later [R4P interruption study](R4P/README.md) assumed external equipment that remains absent from [R4M](R4M/README.md). See the [current decision](READINESS.md#r4m-decision).

**Simulation only. Issue [#39](https://github.com/jonahsaunders/planar-studio/issues/39) remains open.** The existing electrical circuit, controller, purchasing list and inhibits are unchanged. No part substitution, external connection or operating condition is approved. The experiment asks whether a smaller bank and more load-side inductance could limit the energy pulse while keeping the inherited response.

## Finding

The combination moves the nominal modeled maximum from 701.02 W to 250.98 W. Either change alone still exceeds the 300 W cycle-average criterion. With both changes, the normal sensitivity matrix stays below the criterion, but some cases miss the settling target. Faults still violate power or rail limits. Do not transfer this candidate to a build.

| Averaged model, 648 cases per row | Largest cycle average | Above 300 W | Above 325 V | Negative voltage | Settled |
| --- | ---: | ---: | ---: | ---: | ---: |
| R4 as drawn | 701.02 W | 112 | 0 | 76 | 536 |
| Smaller bank alone or extra winding shorted | 332.65 W | 14 | 0 | 14 | 634 |
| Additional winding alone | 523.97 W | 72 | 0 | 66 | 534 |
| Both changes | 250.98 W | 0 | 0 | 0 | 618 |
| Both with DC sense loads | 250.69 W | 0 | 0 | 0 | 616 |
| One of the two proposed capacitors open | 241.11 W | 0 | 84 | 14 | 532 |
| Command off with 3 A initially in L1 | 302.02 W | 6 | 108 | 324 | 0 |
| Persistent source, removal delayed four cycles after detection | 687.93 W | 636 | 636 | 324 | 0 |

The [full fault sheet](review/bank-study/faults.csv) includes zero command, persistent command, additional delay, half the extra inductance and lost voltage feedback. Negative voltage is a model failure flag. The absolute values beyond reversal do not include actual clamp behavior. Detection uses the original trip comparisons at cycle boundaries, while the voltage extrema include substeps. Loss of feedback affects the numerical regulator, with ideal trip observations retained. The persistent and late-removal rows override the regulator with the averaged source ceiling from the start. They expose sensitivity to interruption delay and cannot establish actual shutdown timing.

## Interpretation

- The original bank is 4.4 µF. Two hypothetical 470 nF devices give 0.94 µF. At 300 V, one half C times voltage squared falls from 198.0 to 42.3 mJ. The [WIMA catalog example](https://www.digikey.com/en/products/detail/wima/MKP1J034706B00JSSD/9370375) illustrates the value and tolerance. Pulse rating, ripple current, lifetime and fit are unverified.
- The study adds 4.7 mH in the mathematical load path. L1 remains the existing 2.2 mH part. The [Renco catalog](https://standexedge.com/wp-content/uploads/sites/3/2025/10/RL-1256_0.pdf) provides an inductance and 0.608 Ω DCR example in the RL-1256-6-4700 row. The extra part has no board footprint, placement, purchasing approval or validated impedance. Inductance under bias, AC losses, coupling, resonance, insulation and interruption energy are unresolved.
- [32 endpoint combinations](review/bank-study/corners.csv) vary bank C from 0.893 to 0.987 µF, extra L from 4.23 to 5.17 mH, L1 from 1.98 to 2.42 mH, T2 from 2.876 to 3.543 µH and extra series loss between 0 and 0.608 Ω. These are a sensitivity grid, without a claim of continuous worst-case coverage. The original lead resistance, regulator gains and 495 kΩ bleeder model remain. A separate nominal row adds both static 260 kΩ sense chains, giving 102,960 Ω total.
- Across 20,736 driven cases, the separate maximum cycle average and rail voltage were 272.67 W and 320.03 V. At 128 samples per cycle the [two limiting corners](review/bank-study/refined.csv) gave 272.65 W and 320.02 V for those metrics. **504 cases failed to settle**, all at 34 Ω. The [48 affected input combinations](review/bank-study/settling.csv) include every one of the 30 nominal misses. Settling uses the inherited last-65-cycle mean within 5% of 230 W without a trip. It cannot establish sustained stability.
- A separate analytic bank-only solution gives a maximum of 267.98 W across the corner grid. It balances the stored energy against remaining magnetic and electric energy and resistive losses, excluding the hypothetical winding loss from useful load power. This isolated solution omits L1 and source interaction after reversal. The averaged zero-command run still predicts 324 negative-voltage cases. Removing drive alone does not establish containment.

## Evidence and limits

The [replay](source/bank_candidate.py) covers all [648 baseline rows](review/bank-comparison.csv), 520 cycles at 130 kHz per row. It reproduces the archived driven peaks to within 0.000001 W. The baseline and paired runs use 128 samples per cycle, fault and individual-change comparisons use 64, and the endpoint grid uses 32 before refinement. [Paired rows](review/bank-study/paired.csv) retain the source bank and row number. The [cycle trace](review/bank-study/cycles.csv) compares both models at the original worst row. See the [summary](review/bank-study/summary.json).

No candidate was tested against measured reactor dynamics, source interruption, external secondary parasitics, nonlinear magnetic behavior or independent hardware protection. The [shared READY fault](BACKPLANE.md) remains. A future revision needs an explicit energy destination for both capacitive and inductive energy, protection independent of that common signal, and a measured load boundary. The [release tracker](READINESS.md) retains these decisions.
