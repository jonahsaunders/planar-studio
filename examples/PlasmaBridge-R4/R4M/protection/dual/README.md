# R4M follow-up · Discharge of both storage nodes

**Engineering hold.** The models and the home optical exercise have no hardware outputs. R4M still lacks the modeled protection equipment. Its PCB and schematic are unchanged. Keep the seven inhibits empty, J123 and J124 unterminated and all power, USB and reactor connections off. The [release restrictions](../../../READINESS.md) and [laboratory evidence requirements](../interface.md) apply.

## At home · A sealed light source for #40

The least expensive check is the built-in synthetic trace. For a real optical signal, use a small, factory-sealed commercial plasma globe operated strictly as supplied. Keep its enclosure intact and use its own power and controls. The phone observes it from a distance. There is no electrical connection to the phone, to a measurement circuit or to PlasmaBridge. The globe has its own internal supply and discharge medium. It provides no measured load model for R4M.

1. Generate the [offline tool](../../../source/README.md#two-node-discharge-and-home-optical-exercise) and open the resulting HTML locally. It reads videos without uploading them. The example data and the fault replay also work without a camera.
2. Keep the room lighting constant. Frame the globe in the center of a fixed camera view, roughly half the shorter frame dimension. Lock exposure if possible. Record two seconds off, four seconds on, then two seconds off. Make a separate all-off control. Repeat three times to check consistency.
3. Analyze each short video separately. Record the longest above-threshold interval and whether the final second stays quiet. A steady four-second signal should give a long interval, a single flash should give a brief one, and the control should show no clear change. Reframe and repeat if the control changes, the baseline is noisy or the light never returns to baseline.
4. Save each optical CSV separately. The file uses a different schema from R4M trial evidence. It cannot satisfy the electrical or shutdown checks. The 10 Hz brightness samples and two-second demonstration criterion cannot resolve switching, stored charge or sub-frame events. No image alone establishes plasma persistence, terminal power or electrical safety.

The tool subtracts the outer background from the mean of the brightest 4% of the center area. It measures the change from the first second, with a floor of 12 intensity units or six baseline median absolute deviations. Exposure drift, reflections, flicker and occlusion can mislead it. The offline browser check used a synthetic eight-second clip with four seconds of light. No physical globe or reactor was tested.

## #39 · What the electrical comparison demonstrates

The [previous study](../README.md) found a trapped-charge failure. A break in all three damping paths can leave the second storage capacitor charged even after the upstream monitor reads near zero. This follow-up models an additional switched energy sink local to BANK_D. Its conductance enters the implicit capacitor equation only after its own action time. There is no forced voltage reset. Energy in each sink is accounted for separately. The old detector remains available for comparison.

In the [108 paired stress states](trapped.csv), the original single-node discharge model with the revised detector retained 124.03 to 302.08 V on BANK_D after 4 ms. The separate modeled path reduced all 108 below the numerical 0.1 V residual threshold. The extra path absorbed 9.48 to 46.04 mJ in these comparisons. The two paths share an idealized trip demand. Their physical independence, power availability and thermal capacity are unproven.

| [Scenario](study.csv) | Cases flagged | Interpretation |
| --- | ---: | --- |
| Nominal and zero drive | 0/648 each | Normal cases settle in the inherited band. Zero-drive cases reach the modeled decay criteria. |
| Preloaded stuck drive, 300 W, 1 µs assumed delay | 0/648 | Worst moving average 297.47 W. Instantaneous peaks exceeded 300 W in 234 cases. |
| Stuck drive injected at cycle 10 or 240 after normal startup | 0/648 per injection and delay | These modeled transitions passed at both 1 and 4 µs. They do not cover arbitrary reactor transitions. |
| 140 V stress, 230 W preload, 4 µs, previous guard | 22/108 | The flags include power and current limits. |
| Same stress, earlier current guard and second path | 0/108 | Conditional improvement, with ideal sensing. |
| 140 V stress, 300 W preload, 4 µs | 24/108 | Worst moving average 317.37 W. The full-preload failure remains. |
| D206 open, 140 V stress, 4 µs | 12/108 | Peak bus 345.75 V exceeds the unchanged 325 V cutoff. |
| One sink unavailable with damping intact | 0/108 per sink | The remaining branch cleared this particular screen. |
| Both sinks unavailable | 108/108 | Shutdown fails. |

The revised model uses an earlier 3.05 A filter-current comparison, 3 A load-current comparison and 283 W instantaneous demand. The 311 V stored-node and 3.5 V falling-bus comparisons are unchanged. A 1 µs response after detection rounds up to 1.022 µs on the 128-step integration grid. Both sink models use the earlier study's 82 Ω equivalent. These are simulation hypotheses. They confer no device ratings, component recommendations or safe operating envelope. The 140 V stress source is outside the 115–125 V comparison.

The [6,912 endpoint cases](corners.csv) varied both capacitors, filter inductance, damping and the paired sink resistance, using shifted thresholds. None crossed the selected limits. Maximum moving average was 297.59 W. Variation of the sinks is correlated in this screen. Separate failure cases cover an absent path. See the [model](../../../source/r4m_dual.py) for all inputs.

The [ngspice replay](spice.csv) tested all 108 trapped states with and without the additional path. The two solvers agreed on all 216 retained-charge classifications. The 256-step comparison missed the 1 W agreement criterion by 0.082 W. The 500-step comparison aligns the assumed 1 µs delay to 65 integration steps. This reduced the worst discrepancy to 0.623 W or less without relaxing the criterion. The coarse differences remain in the file. The [example circuit](local-discharge.cir) is an offline behavioral model. It assumes ideal access to the storage nodes.

## #41 · Reset evidence and limits

The [lockout observer](../../../source/r4m_interlocks.py) now requires two named, current records with independently advancing counters, checks agreement even near zero and rejects unknown or stale samples. Two quiet reset-low observations and a fresh reset edge remain mandatory. Releasing reset returns only to inhibition. The comparison tolerances are synthetic. Channel labels cannot prove physical independence or expose correlated errors. A missing heartbeat still requires independent hardware enforcement.

The [trial checker](../../../source/r4m_protocol.py) rejects numerically duplicated captures even after simple reformatting. Each attempt needs a declared quiet optical and current tail after the event. That evidence cannot prove bank discharge. Independent measurements, a reviewed load specification, and signed laboratory decisions are outstanding. All three issues remain open.
