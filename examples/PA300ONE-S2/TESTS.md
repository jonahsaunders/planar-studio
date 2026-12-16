# S2 test record

**Disposition · engineering hold.** These are numerical experiments and CAD checks. No hardware test has taken place. A pulse in these studies requires a hypothetical active circuit. The inhibited assembly remains the negative control.

## Routing-specific timing

The [request comparison](simulation/request.py) reads the actual P_REQ and P_DIFF lengths measured in [route-nets.csv](review/route-nets.csv). It models the longer section as a lossless line and the short section as lumped capacitance. It retains R206, C204, R207, a simplified D203 and a 5 pF receiver input. The source has a linear output resistance and no rail clamps. The 3.1 V test threshold is a screening assumption.

| Revision | Trials | First 3.1 V crossing after start of step | Peak unclamped source node | Missed or repeated rising crossings |
| --- | --- | --- | --- | --- |
| S1 | 48 | 12.59–21.28 ns | 5.89 V | 0 |
| S2 | 48 | 29.38–79.88 ns | 5.34 V | 0 |

[Individual results](simulation/request.csv) vary the rail (4.85 or 5.35 V), source resistance (15 or 45 Ω), line impedance (40, 60 or 90 Ω), flight time (5.5 or 7 ps/mm) and rise time (2 or 8 ns). Maximum time step is 0.15 ns over the first 800 ns. Repeating each slowest case at 0.05 ns changed its crossing time by less than 0.02 ns. The comparison excludes return discontinuities, mutual coupling, packages, nonlinear driver limits, connector parasitics and device input slew limits. No field extraction or IBIS characterization was performed. Receiver delay and input slew need verification under the real load. The longer [edge-window study](simulation/edge.csv) below is a separate lumped model.

## Electrical studies

The [ngspice 46 adapter](simulation/engine.py) runs [parameterized transient circuits](simulation/shot.py). The [selected deck](simulation/selected.cir) and [waveform samples](simulation/selected.csv) assume 120 V supply and an initial 120 V bank. The bank is represented by a charged capacitor, bleed path and simplified suppressor. A linear coupled inductor represents T2. No 3D field extraction was performed. Coil parameters, switch, clamps, harness, gate waveform and capacitances are approximations. Package current includes drain capacitance.

| Test | Coverage and result | Interpretation |
| --- | --- | --- |
| [Design search](simulation/options.csv) | 40 alternatives × 32 endpoint cases. The 49 ratio and 3.3 µF option gave the best minimum voltage margin in that set. | Fixed 230 V bank for comparison. No thermal or insulation pass implied. |
| [Reference open gap](simulation/pulse.json) | 324 cases at 230 V bank. Peaks from 6.06 to 9.90 kV. Nominal peak differed by less than 0.01% at 2 ns and 0.5 ns maximum steps. | Repeatability cannot establish accuracy. |
| [Selected lower bank](simulation/selected.json) | 972 combinations, 5.93–9.81 kV. Five below target. Nominal terminal minimum −1.57 kV. | The revised host controller accepts a 100–140 V starting bank. Reverse stress remains. |
| [Threshold loads](simulation/threshold-loads.csv) | 165 of 225 crossed the threshold. Package current reached 189 A. | An ideal voltage switch and fixed resistor approximate breakdown. No gas kinetics or validated arc impedance. |
| [Wider uncertainty](simulation/sensitivity.csv) | 400 seeded draws over wider bank, load, coupling, inductance, resistance and timing ranges. 148 below 6 kV. | Uniform independent stress inputs cannot estimate reliability. |
| [Diagnostics](simulation/cases.csv) | 29 cases include the inhibited control, stuck command, early cutoff, missing reset diode, near short and 500 pF harness. | A separate low-capacitance case exceeded 10 kV. The 500 pF case produced 5.85 kV. |
| [Forced cutoff](simulation/stress.json) | 240 cases with the RC network. Maximum 407.2 V drain stress, 407.7 V on refinement. | A [matched comparison](simulation/clamp.csv) gave 662.1 V without the network and 407.6 V with it. Device and parasitic uncertainty remains. |
| [Sense coupling](simulation/sense.json) | 84 transients. With added capacitance 27 of 42 crossed the trip threshold and 12 left the modeled supply rails. | A 0.001–1 pF hypothetical coupling path probes sensitivity. The upper rail is ideal. The 0.47 µs step delay excludes comparator and shutdown latencies. |
| [Request edge](simulation/edge.csv) | 72 cases. Longer requests yielded about 8.7–17.4 µs under assumed thresholds. | Edge shaping cannot enforce retry limits or prove safe behavior on power restoration. |

The [lower-bank dataset](simulation/lowbank-corners.csv) combines three source voltages, three inductances, three coupling factors, six capacitances at the terminals, two film-capacitor tolerances and three bank starting conditions. The threshold study counts peaks within 0.5% of an assumed breakdown threshold as crossings. This is a diagnostic proxy. No ignition probability follows from it.

## Transfer and control

[Transfer simulation](simulation/transfer.py) starts a separate averaged model with zero winding currents and a precharged bank. It contains a controlled source, L1, bank, assumed T2 secondary inductance and a resistor. The controller assumes perfect knowledge of the load. The study does not carry the final state of the ngspice transient into the next phase. The [supervisor](control/supervisor.py) also runs separately with synthetic inputs.

| Starting bank | Cases | Over 300 W cycle average | Settled within 5% of 230 W without trip |
| --- | ---: | ---: | ---: |
| [180, 230, 300 V](simulation/transfer.csv) | 324 | 112 | 212 |
| [100, 120, 140 V](simulation/transfer-low.csv) | 324 | 0 | 324 |

The high-bank study reached 695.7 W per cycle and 698.1 W at a finer time step. Lowering initial energy brought the modeled maximum to 279.0 W. These calculations cannot guarantee a 300 W ceiling. The [previous inductor-only counterexample](../PA300FULL/SYSTEM.md#energy-and-interruption) uses different assumptions. A 300 W request into 375 Ω also exceeds the nominal 325 V comparison threshold.

The [controller tests](control/controller.json) exercise 108 injected faults plus held-arm, timeout, reset and current-loss checks. The model needs physical feedback for discharge, power-path state and pulse readiness. Watchdogs, retry lockout, independent interruption, weld detection, ADC validity, calibration and power-removal timing remain open.

## Reproduce the checks

Keep the sibling PA300ONE-S1 directory for route comparison and PA300FULL for the guard regression. Use KiCad 10.0.6 with kicad-cli on PATH. Run the first group with KiCad Python and pcbnew. Run the second with NumPy, SciPy, Matplotlib and a local ngspice shared library. NGSPICE_LIBRARY overrides the default location. These tests use local files only.

```sh
python tools/review.py
python tools/cam_check.py
python tools/check.py
python tools/drawing.py
python tools/routing_audit.py
python tools/route_views.py route-coordinates.json
```

```sh
python tools/plot_routes.py route-coordinates.json
python simulation/request.py
python simulation/options.py
python simulation/sweep.py
python simulation/stress.py
python simulation/sensing.py
python simulation/lowbank.py
python simulation/transfer.py
python control/supervisor.py
python simulation/plot.py
```

Finally run `python magnetics/audit.py` with KiCad Python, then `python tools/regression.py`. The regression checks pin contracts, population inhibits, 15 negative controls and case counts. It records file hashes and retains the HOLD decision. Generated archives may differ in timestamps.
