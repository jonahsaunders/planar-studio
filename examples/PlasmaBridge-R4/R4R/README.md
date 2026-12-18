# R4R  ·  Stored energy and transfer

**[Issue 39](https://github.com/jonahsaunders/planar-studio/issues/39) remains open.** A cold transfer at full preload still exceeds the limit. The new model prevents that start and trips earlier during operation. The independent sensors, series contacts and their control circuits exist in the model only. No independent reviewer or hardware results are recorded.

**Engineering hold.** No procurement, fabrication, assembly, connection, programming or power. Leave all six R4R lands open. Keep R4Q J123 and J124 unterminated. Preserve the existing R4Q inhibits. This review does not qualify a reactor or a home test.

[KiCad project](PlasmaBridge_R4R.kicad_pro) · [Circuit PDF](review/limiter.pdf) · [Board](PlasmaBridge_R4R.kicad_pcb) · [Backplane](.backplane.json) · [Reproduce](../source/README.md#r4r-transfer-checks)

## What changed

The 180 × 98 mm companion board contains two series resistor sections, each with two parallel strings of two 100 Ω parts. Q301 and Q302 shunt the sections. Each gate has two local pull-downs and its own series resistor. The return references differ. There is no gate drive. The R4Q converter and output gap are unchanged. This layout alone cannot deliver the simulated operating result.

[![R4R front copper and silkscreen, with separate gate loops and six open lands](review/layout.png)](review/layout.png)

KiCad 10.0.8 reported zero [ERC](review/erc.json), [DRC](review/drc.json), [refill and parity](review/drc-refill.json) findings and zero ignored checks. The [netlist comparison](../source/r4r_check.py) checks all 22 references and maps the eight power resistors, two bypass switches and shunt capacitances to the transient deck. The gate networks, package parasitics, body diodes and drive dynamics are outside that model. The offline KiStack converter preserved [16 component positions](review/placement-review.csv). No live hub or production files are needed for these checks.

The board uses a custom staggered center pin for the [Infineon switch](https://www.infineon.com/assets/row/public/documents/24/49/infineon-ipw65r019c7-ds-en.pdf) and a review footprint for the [Ohmite resistor](https://www.ohmite.com/catalog/power-resistors/OX101KE). Lead forming, dimensional limits, tab potential, physical clearance, insulation and pulse ratings need engineering review. The 5.5 mm board spacing rule has a 0.45 mm exception within each local gate loop. Neither number establishes an insulation rating.

## Why the previous result changed

The [R4Q model](../R4Q/transfer/README.md) assumed the resistor drop was immediately available. A real switch has drain-to-source capacitance. When its initial voltage is zero, the drop takes time to build. At an imposed 300 W for the preceding cycle, even a small positive energy increment can breach the moving average. The [refined replay](review/refinement.csv) of case 192 reaches 300.193735 W with a 1 ns step limit. The violation persists at all three capacitance sensitivities.

| Condition at the start of the record | 1 µs path delay | 4 µs path delay |
| --- | ---: | ---: |
| Original R4Q with 300 W history | 234 / 648 | 234 / 648 |
| 300 W, established drop, either single bypass stuck | 0 / 648 | 0 / 648 |
| 300 W, cold switches, both sections available | 216 / 648 | 216 / 648 |
| 300 W, cold switches, either single bypass stuck | 216 / 648 | 216 / 648 |
| 300 W, cold switches, both bypasses stuck | — | 234 / 648 |
| 300 W, permission already denied and contacts open | 0 / 648 | 0 / 648 |
| 260 W trip challenge, either single bypass stuck | 0 / 648 | 0 / 648 |
| 260 W trip challenge, both bypasses conducting | — | 0 / 648 |

Each count is a moving-window violation count. A dash means the profile was omitted from this SPICE sweep. Both delay cases appear in the independent [4 ms replay](review/operating.csv). The blocked condition preserves the initial load current and stored bank energy. It assumes isolation before time zero and supplies no evidence for an instant opening after detection. The 260 W case is a separate boundary challenge. It does not replace any 300 W row.

[Summary](review/summary.csv) · [648 identities](review/identities.csv) · [5,616 transient results](review/transient.csv) · [Cold waveform](review/cold.csv) · [Established](review/established.csv) · [Inhibited](review/blocked.csv) · [Earlier trip](review/guarded.csv) · [Both bypasses conducting](review/forced.csv)

Each profile solves 216 distinct electrical states. Join on point to recover the three commanded delays per state. Stuck drive overrides those commands. The 60 µs record covers seven complete 130 kHz cycles. The moving average uses 512 intervals per cycle plus an adaptive integral of excess energy during the first cycle. The waveforms are decimated 1 ns replays of the worst history window in each selected 4 µs profile. The highest instantaneous peak can be in a different row.

The fixed capacitances of 160, 338 and 3,320 pF come from different definitions in the Infineon datasheet. The matrix uses the time-related value and selected extremes use all three. These sensitivities cannot bound nonlinear charge across voltage and temperature. The established start solves the initial resistive drop using the imposed current, downstream bleed, contact resistance and return clamp. It requires separate evidence that this state is attainable. The [DC check](review/dc-faults.csv) covers 256 tolerance combinations per scenario, including each single resistor open or short and either bypass short. Its 90 Ω minimum with one bypass short only bounds steady resistive feed.

## Independent protection budget

The load ceiling stays at 300 W, or 2.307692 mJ per sliding 7.692308 µs window. The storage cutoff stays at 325 V. The [calculation](review/budget.json) additionally assumes the absolute voltage at the load land stays within 325 V, a fixed positive load resistance R, at least 6.108144 mH series inductance, passive losses and no other energy source at the load. A bank voltage check alone cannot prove the land condition.

For instantaneous dissipation P = R I² and land voltage U, the series equation gives dP/dt ≤ 2 R I (U − R I) / L ≤ U² / (2 L). The maximum rise is 8.64624 W/µs. If a separate observer trips by **260 W true power** and all positive feed ends within **4.5 µs** of that crossing, peak dissipation is bounded by **298.908 W**. The subsequent freewheel current must decay. A 5 µs latency gives 303.231 W and loses the guarantee. This argument requires a valid prior history and cannot admit a load that is already above the true trip threshold.

The proposed 256–260 W trip range includes all measurement error. The SPICE fixture uses 259.5 W. The lower endpoint leaves only 1.018 W above the worst simulated single-bypass nominal peak. The constraint covers total sensing, propagation and interruption delay. The [admission tests](review/admission.csv) exercise two latches and separate series permissions in a signal-level fixture. A continuous high preload fails qualification. A single stale reading or a simulated welded contact leaves one stop path. Both stale readings, both welded contacts and late action are adverse controls. Invalid history, failed reset and missing drop evidence share one validity input per channel. The fixture assumes that this evidence is available and truthful. The [denied-start deck](review/deny.cir) and [single-contact deck](review/single-contact.cir) are separate from the power network.

The [independent integration](review/operating.csv) retains all 648 rows per operating scenario. Normal delivery settled at 220.35–232.38 W. Zero command, prior current, lost feedback, auxiliary loss, stuck drive, faults at cycles 10 and 240, and both delay settings passed their modeled checks. The [3,456 corners](review/stress.csv) vary the bank, filter, damping and sink values at the upper trip challenge. The solver uses resistive bypasses. It checks the energy and delay assumptions separately from the capacitance sweep.

The [ledger](review/ledger.csv) records the 260 W, 4 µs, both-bypasses-conducting challenge. Initial energy reaches 99.832 mJ across the capacitors, filter and load inductance. Source energy reaches 6.901 mJ. Energy dissipated by the load after the break reaches 35.425 mJ and is already part of total load dissipation. The 300 W full-preload reference has its own [earlier ledger](../R4Q/transfer/energy.csv). A cycle energy limit cannot substitute for checking total stored energy, decay and thermal stress.

The six original resolution changes occur at high-bank source rows 75, 78, 81, 237, 240 and 243. These represent one passive electrical state across two inputs and three command delays. The [eight-sample result](../review/bank-comparison.csv) was 296.3385 W. The finer grid gives 300.008462 W and [analytical integration](../review/passive-check.csv) gives 300.25699 W. All six count as failures in that original comparison. They are separate from the six short-circuit cases in issue 41.

## What still blocks issue 39

1. Implement and review the independent monitors, validity checks, series interruption, freewheel path and storage sinks together. Demonstrate fail-off behavior with loss of auxiliary energy and common-mode faults. The external breaker, bypass drive, contact feedback and sensor validity are still assumptions.
2. Verify the real load law, minimum inductance, land voltage, switch charge, stray paths, pulse repetition, thermal limits and timing uncertainty. Reconcile them with the narrow trip range and prove that unqualified cold entry is physically impossible.
3. Rerun the retained failures, fault cases and exclusions against that complete circuit and obtain independent review of the energy budget. Hardware qualification remains a separate gate. No approval for powered work follows from these files.
