# R4Q transfer limiter · simulation only

**234 of 234 former violations cleared in simulation.** The [unmodified R4Q case](../review/power-summary.csv) is retained. This experiment adds two independent series limiting sections to a hypothetical external interruption unit. The KiCad power board has no such unit. The production hold remains. Do not populate inhibits, bridge the output lands, fabricate, program or energize the design.

[Results by case](matrix.csv) · [ngspice summary](summary.csv) · [Independent solver](dynamic.csv) · [Energy by case](energy.csv) · [Reproduction](../../source/README.md#transfer-limiter)

## Why it works

The original stress case imposes constant 300 W load power for the cycle before a stuck drive command. Any net increase in load energy during the first part of the next cycle can violate the moving average before a switch opens. [216 of the failed cases](onset.csv) start with positive current slope. The other 18 start with negative slope, then turn upward as the output rises. A 1 ns replay of those cases confirms the small violations.

The proposed external path has two normally inserted resistive sections. Each has a separate normally open bypass. The load breaker, the existing model of a return diode, the downstream bleed and both storage-node sinks remain. At a new transfer at least one section must already be effective, including when there is no valid measurement history. This is a hardware precondition. A command sent only after an over-limit sample cannot establish it retroactively.

The [fault deck](survivor.cir) models one bypass stuck conducting with the remaining resistance at 90% of its 100 Ω model value. The [qualification deck](qualification.cir) models a healthy transition to low loss. The bypass paths wait eight 130 kHz cycles, about 61.54 µs, after a cleared start. Either a latched trip or loss of validity inhibits normal bypass. The model also advances the falling-bus trigger from 3.5 to 16 V to avoid reversal during zero-command decay. That change does not explain the full-preload result. The both-bypasses-stuck control uses the same supervision and still fails all 234 cases. The primary power detector remains at 283 W and the evaluation ceiling stays at 300 W.

## Independent bound

For positive current I and a conducting series path of at least Rs, the power available at the load-side land is bounded by V × I − Rs × I², with V the upstream output. Its maximum is V²/(4 Rs). The bleed draws additional current. A forward-conducting freewheel path gives a negative land voltage and reduces positive series current.

For V ≤ 325 V, the [minimum resistance boundary](bound.json) is 88.0208 Ω. At the studied 90 Ω lower endpoint the maximum feed is 293.403 W. Whenever the resistive load itself dissipates 300 W, its series inductance must then lose energy. Current cannot rise through that boundary in the idealized model. This is a bound on the upstream contribution while the limiter is inserted. The full pre-fault window is already at **300 W**, giving zero margin for measurement uncertainty. The bound does not apply to a different load law, hidden terminal storage or both bypasses conducting.

## What ran

The fault matrix retains all 648 identities, 300 W initial load power, initial magnetic and capacitor energy, 325 V storage screen, and full-cycle history. A stuck command makes three command-delay entries electrically identical. Each of the eight comparisons solves all 216 distinct states, then reattaches the original command-delay labels. The 80 µs ngspice run checks seven complete periods and every intervening window at 512 intervals per cycle. A separate implicit solver covers 520 cycles, or 4 ms. The [5 ns refinement](refinement.csv) reruns selected extremes.

| Transfer condition | 1 µs break | 4 µs break |
| --- | ---: | ---: |
| Archived R4Q | 234/648 over | 234/648 over |
| Both sections inserted | 0/648 over | 0/648 over |
| A bypass stuck on | 0/648 over | 0/648 over |
| B bypass stuck on | 0/648 over | 0/648 over |
| Both bypasses stuck on | 234/648 over | 234/648 over |

The highest complete post-fault cycle average was 293.56 W with one surviving section. The [cross-check](energy.csv) agrees within 0.5 W on all 648 slow-break survivor rows. For energy accounting, after-break energy is a subset of delivered energy. The path column includes the model's series opening resistance and the adapter. The [3,456 additional corners](corners.csv) vary both capacitors, filter inductance, damping and sink resistance at a 140 V source stress. There were no cycle, storage-voltage, current or incomplete-stop flags.

The 4 ms nominal comparison reached the existing 230 W ±5% settling criterion in 648/648 cases, with 220.50–232.40 W across the grid. With bypass permanently forbidden, zero cases meet that delivery criterion. The independent [DC fixture](qualification.csv) tests successful bypass and rejected invalidity across all 18 load pairs. The controller experiment also includes zero command, a lost-feedback witness, auxiliary loss and stuck drive after cycles 10 and 240.

After normal bypass the transfer proof no longer applies. The independent solver conservatively leaves a previously closed bypass conducting until isolation. With the original 283 W detector and a fault after cycle 10, 17 instantaneous peaks exceeded 300 W while all moving averages passed. The [separate 275 W sensitivity](warm.csv) removed these peaks in the two sampled fault timings and retained nominal delivery. This alternative is unqualified. Neither a simulated threshold nor a clean waveform establishes a hardware rating.

## Release limits

The [recorded waveform](survivor.csv) is a decimated simulation. The one-survivor comparison reached approximately 794 W pulse power and 3.15 mJ in one section. These are sampled results, not hardware selection limits. Check the complete pulse envelope, repetition, switch voltage and safe operating area, stray capacitance, resistance under pulse and temperature, independence of the two sections, separate reset verification, missing bypass feedback, and a fail-open response to a damaged path. See [Vishay's pulse-load discussion](https://www.vishay.com/docs/28810/pulseloadhandling.pdf) for pulse qualification context.

The two simulated sense paths share ideal signals. A common failure, unverified start with both bypasses already closed, or a real reactor outside the resistive model invalidates the result. If a hardware design cannot prove at least one effective section at transfer, it must withhold permission. The existing R4Q short-circuit, rail, magnetics and laboratory holds are unchanged. No issue closure or production authorization follows from this simulation.
