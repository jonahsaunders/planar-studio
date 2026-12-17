# R4M independent shutdown review

**New review for #39–41** · [Two-node discharge, failure cases and the isolated home optical exercise](dual/README.md). The follow-up retains the original results below and adds a separate model. No powered test is authorized.

**Engineering hold · 17 December 2026** · [R4M](../README.md) · [Test procedure](../../source/README.md#r4m-protection-regression) · [Requirements and hazards](interface.md)

The simulation now waits for an independent detector to see a fault. A proposed external circuit clears the modeled power limit at one fast timing assumption. The converter still lacks that circuit, its separate supply and the required measurement channels. The model has no hardware output. The [project hold](../../READINESS.md) remains in force. Leave J123 and J124 unterminated and J7, R31–R34, R201 and R211 empty. No build, programming, USB, mains, test power or reactor connection.

| Tracking item | Evidence added | What still prevents closure |
| --- | --- | --- |
| [#39](https://github.com/jonahsaunders/planar-studio/issues/39) · energy | [648 matched rows](paired.csv), [ledger](full.csv), [corners](corners.csv), [latency and failures](study.csv), [independent ngspice model](external-guard.cir) | Reviewed energy and transient limits, independent enforcement, actual switching and dissipation design, verified timing and discharge. |
| [#40](https://github.com/jonahsaunders/planar-studio/issues/40) · reactor | [Interface drawing and proposed protocol](interface.md), [submission template](protocol-template.json) and [validator](../../source/r4m_protocol.py) | Owner specifications and measured load history, agreed test criteria and qualified hazard review. |
| [#41](https://github.com/jonahsaunders/planar-studio/issues/41) · protection | [Sensing](injection-summary.csv), [44 pin checks](interfaces.csv), [73 harness cases](wiring.csv), [139 lockout replays](lockout.csv) | Component and wiring implementation, independent fault detection, signed review and physical fixture evidence of protection, retained charge and manual reset. |

## What changed in the model

The [old comparison](../../R4P/review/shutdown.csv) imposed a trip at time zero. The [new solver](../../source/damped_solver.cpp) samples the two bank nodes, filter current, load current and instantaneous power at the resistive element beyond the series inductance. First demand latches for the rest of each run. Stored voltage alone misses 15 of the 16 over-power preloaded control cases when compared with the 310.85 V minimum DC threshold. Terminal voltage cannot be inferred from the upstream bus.

The model assumes two independent series interruption channels, each capable of removing all source drive and breaking the positive path. Either can dissipate energy. The numerical circuit represents the **aggregate surviving path**, using one 82 Ω sink or two in parallel, a 1.5 V freewheel proxy, and separate opening, source-off and diversion times. It assumes closed paths before a trip. The physical R4M path remains open. Neither channel, contact feedback nor reset circuitry is implemented by this deck. The [ngspice circuit](external-guard.cir) uses an independent behavioral latch, finite conduction resistance and propagation delay. Its worst-case input is selected from the 230 W persistent-drive stress rows.

The investigation uses 285 W instantaneous detection, 311 V at either stored node, 3.45 A at L1, 3.04 A at the load and a 3.5 V falling-bus proxy during discharge. A separate simulated bus witness checks a 5 V discrepancy against stuck-zero feedback. A lost permissive is a separate input. These are **exploratory model assumptions**. They are unrelated to the existing comparator threshold network. No component or end-to-end timing guarantee follows from them.

![Simulated delay sweep at 140 V input with 230 W and 300 W preloads](latency.svg)

## What passed and failed

The inherited 648 rows cover 115 and 125 V DC, six resistances (34–375 Ω), three inductances, three command delays and six initial voltages. Command delay and input voltage can be immaterial for some fault states. All duplicates remain. Each run is 520 periods at 130 kHz, or 4 ms. The baseline preload is 3 A in L1 and 230 W in the load. A 300 W preload is a separate challenge. No case models a live reactor.

| 648-row comparison | Highest moving cycle average | Outcome |
| --- | ---: | --- |
| Normal surrogate drive | 269.22 W | 648 settled within the inherited 230 W ±5% screen, no independent trips |
| Initially unpowered inductors, drive off | 237.67 W | 648 trips, including falling-bus detection |
| Preloaded, drive off | 283.10 W | 648 trips |
| Preloaded, drive stuck | 283.04 W | 648 trips |
| 300 W preload, drive stuck | 296.09 W | 648 trips. 234 instantaneous peaks above 300 W, maximum 305.73 W |

The model assumes **0.75 µs from detection to each effective action**, rounded upward to the next integration step (0.78125 µs on the 128-step grid). Detection time itself varies. For stuck drive at 230 W it takes up to 13.04 µs before the additional delay. Detection uses ideal observations. An actual sensor chain would consume part of the response budget. Qualification must use the same initiator, reference time and waveform throughout.

- The [full stress sweep](study.csv) uses 140 V outside the comparison range. With 300 W preload, the moving average exceeds 300 W in 0/108 cases at 1 µs, 3/108 at 1.5 µs, 6/108 at 2 µs and 24/108 at 4 µs. No safe deadline is inferred between samples.
- The [6,912 endpoint rows](corners.csv) use 32 combinations of C35 and C36 ±5%, L1 ±10%, damping ±1% and sink ±10%, with 108 states at each of two preloads and a 96-step mesh. The assumed thresholds shift to 287.85 W, 312 V, 3.49 A, 3.08 A and 3.4 V. Zero screen failures. The highest moving average was 296.20 W. This is a selected sensitivity grid, with no validated bounds on delay, parasitics or joint variation.
- The [324 ngspice cases](spice.csv) cover both preloads at 0.75 µs and a failing 300 W control at 4 µs. All classifications match the 256-step solver. The maximum moving power difference is 0.687 W or less and the bus difference is below 0.189 V. The two models share the assumed detector behavior and load. The 256- and 512-step full-preload runs agree within 0.001 W.
- **Missing feedback matters.** Without independent disagreement detection, 432/648 lost-feedback rows fail to shut down. The separate bus witness detects all injected stuck-zero faults. This assumes an independent valid reference. A plausible frozen reading, correlated error or common power failure needs additional diagnostic coverage.
- **Retained energy matters.** Losing both dumps leaves 18/108 over 325 V. Losing every damping resistor can leave BANK_D at 309.93 V after 4 ms even when OUT_P is near zero. Losing both breaks gives nine moving-power violations and 25 reversals. Late source removal produces 108 filter-current violations. Failures remain in [study.csv](study.csv).
- Each [ledger](stuck.csv) separates both capacitors' combined energy, L1, load inductance, source contribution, delivered energy, losses, dissipation and remaining energy. Energy after detection and after opening are overlapping subsets of delivered energy. Load inductance still delivers up to 38.86 mJ after opening in the [300 W challenge](full.csv). The two-sink aggregate can briefly exceed 2.37 kW. Verify pulse stress and safe operating area separately. Each summary column has its own extreme.
- The [six changed legacy rows](resolution.csv) are one passive state repeated across input and delay settings. The coarse split clamp allowed negative filter current inside a step. At eight samples it returned 296.3385 W. At 128 samples it returned 300.0085 W and the independent passive integral gives 300.2570 W. [Convergence](../../review/backplane/convergence.csv) supports retaining all six as failures.

The screen flags aligned or moving averages above 300 W, either storage node above 325 V or below zero, L1 above 4 A or load current above 3.2 A. These are comparison bounds. Normal rows must settle without a latch. Fault rows also require detection, all three actions and final absolute node voltages ≤0.1 V and load current ≤0.01 A. Those terminal values test numerical decay only. They do not define a touch-safe state. Instantaneous peaks are counted separately. Signed energy, residual, reversal and thermal limits still need approval. See the worst-cycle records for [passive](preloaded-worst.csv), [persistent](stuck-worst.csv) and [full-preload](full-worst.csv) conditions. A time of −1 indicates an absent event.

## Input protection and restart

The [matched replay](injection.csv) covers the historical 42 filtered cases. R4M removes the 12 inherited pin excursions for that stimulus. Adding 0.30 pF direct coupling produces two excursions and 23 sub-310 V crossings. A split RC sensitivity model with two parallel 2.2 nF elements and two series 1.1 kΩ elements removes the rail excursions in the studied cases. It still crosses the threshold in 16 sub-310 V cases and increases the slowest [input delay](input-delay.csv) from 4.80 to 14.00 µs. **Do not adopt that change as a fast protection path.** The independent detector in the power model cannot rely on either filter.

The injection data include peak clamp current, integrated loss and the largest deviation in the final 2 µs. Recovery remains unresolved. The generic clamp model omits measured coupling, nonlinear comparator recovery, tolerances beyond the explicit cases and common-mode behavior of installed wiring. Neither model establishes a safe input rating.

[Lockout tests](lockout.csv) start latched. Invalid measurements, lost supplies, a welded contact report, bad telemetry or interlock failures keep the observer latched. Two clean reset-low records, a new reset edge and release return to an inhibited state only. An arm request cannot acknowledge a fault. Tick numbers are ordinal. An independent physical watchdog must detect missing frames. Latched software cannot remove stored energy.

**Next decision** — independently review timing feasibility and the [reactor and facility data](interface.md) before changing the hardware. The load and bank share a return, BANK_D lacks a separate external measurement interface, and a guarded fixture with independent interruption and discharge has yet to be demonstrated.
