# PlasmaBridge R4N · Output protection study

**Engineering hold.** This is an unpowered design review. Do not order, fabricate, assemble, program, connect or energize the converter. Keep J7, R31–R34, R201 and R211 empty and J123 and J124 unterminated. J6 is a shared return. The positive gap provides no galvanic isolation. No real reactor or complete independent shutdown assembly has been qualified.

[Offline simulation replay](review/index.html?raw=true) · [Backplane selection](.backplane.json) · [Board](PlasmaBridge_R4N.kicad_pcb) · [Schematic](PlasmaBridge_R4N.kicad_sch) · [Reproduce](../source/README.md#r4n-checks)

Extract the whole project and select **R4N** in KiStack Backplane. The parent folder selects the original R4. Use KiCad 10 with the standard libraries available. The [saved ERC](review/erc.json), [DRC](review/drc.json) and [refilled check](review/drc-refill.json) include all severities. The two DRC runs include schematic parity. These offline checks and the bundled KiStack placement conversion do not exercise the live hub.

## Implemented on the board

![KiCad view of D209 left of the three damping resistors, with D206 on their right](review/bank.png)

D209 adds a second charging path from OUT_P to BANK_D. Its cathode routes to C35. R42–R46 move to clear the added footprint and traces. The original R4M rules, protection gaps, zone outlines and all 1,066 existing schematic pin assignments are unchanged. Two new pins bring the count to 1,068. KiCad 10.0.8 reported zero violations and zero unconnected entries. The [export audit](review/summary.json) matched 1,828 IPC-D-356 records. KiStack converted [305 SMT placements](review/R4N-placement-review.csv). The [inhibited parts list](review/R4N-partfinder-HOLD.csv) includes four UF5408s, with two different lead pitches. The R4M purchasing and fit reports cannot be used as R4N manufacturing files.

Each charging diode must be evaluated for the full pulse. The model gives no current-sharing credit. The [manufacturer data](https://www.vishay.com/docs/88756/uf5400.pdf) do not qualify this layout, pulse train, thermal coupling or lead forming. A shorted diode bypasses the intended damping. Common copper, common heating, reverse recovery and parasitic inductance need separate evaluation. No protective action depends on the diode being a disconnect.

## #39 · Stored energy and interruption

The [timing sweep](review/timing.csv) retains the inherited 648 rows for each main comparison. The switched study assumes independent sensing, load interruption, source cutoff, freewheeling and dissipation on **both** storage nodes. Those active functions remain hypothetical. The no-protection control is an unbounded source stress model with a connected load. The held board has no such connection. Predictions beyond component limits indicate invalid operation.

| Simulation | Cases | Violations | Worst result |
| --- | ---: | ---: | ---: |
| R4M with D206 open, 4 µs actions | 108 | 12 above 325 V | 344.80 V |
| R4N with either one diode open, 4 µs actions | 108 per diode | 0 above 325 V | 310.56 V |
| R4N with both open, 4 µs actions | 108 | 12 above 325 V | 344.80 V |
| Full preload, 4 µs actions | 648 | 144 above 300 W | 317.35 W |
| Full preload, load break at 1 µs and other actions at 4 µs | 648 | 0 above 300 W averaged over a cycle | 297.47 W |
| Same split timing at 32 parameter combinations | 3,456 | 0 above 300 W averaged over a cycle | 297.47 W |

The voltage rows use [independent ngspice simulations](review/fault-spice.csv) of a stuck command, 230 W preload, 3 A filter state and a 140 V stress input. The last three rows use the C++ integrator with a 300 W initial load state. The [corners](review/timing-corners.csv) use the stress input. In the [split timing deck](review/split-delay.cir) the fast line controls the external load break. The recorded slow signal commands the source and shunts. Both delays start **after detection**. The assumptions are numerical tests, with no verified hardware response time. On the full-preload split sweep 234 of 648 instantaneous peaks still exceeded 300 W, reaching 307.50 W. The rolling windows begin at the first simulated sample. Pre-fault history and a permissible instantaneous limit still require review.

The 864 ngspice rows include both-open and short controls. For the 756 comparable cases, peak OUT_P differed by less than 0.48 V and rolling power by less than 0.54 W from the 500-step solver. The resistive diode short is a separate scenario. Nominal and zero drive, lost feedback with a separate witness and auxiliary loss with an assumed independent trip are in the timing sweep. The [earlier energy ledger](../R4M/protection/README.md) accounts for preload and source contributions and the six historical resolution changes.

## #40 · Software-only load fixture

Open [the offline replay](review/index.html?raw=true) locally without connecting any hardware. Select an event and toggle the traces. It uses recorded ngspice results. It has no device, network or controller interface.

[216 simulated transitions](review/fixture.csv) combine six imposed load histories, three initial voltages, two terminal capacitances, two source states and three protection configurations. The load is an artificial, switched current law with a threshold and slope, leakage and a capacitance beyond the series inductance. For the six event types the model forces an open channel, a flash, conduction, extinction, restrike or a low-resistance fault. It neither predicts breakdown nor simulates gas, electrodes or light. In some preloaded cases the independent detector acts before the commanded event. The illustrated 230 V, 500 pF traces start with zero filter current.

The provisional terminal screen is 0–325 V, independent of the bank cutoff. The [extinction model](review/extinction.cir) exposes load-side overshoot despite acceptable bank voltage. Fifteen of 72 baseline cases went outside the screen. A terminal trip signal alone also missed the screen in 15 of 72 cases. A [hypothetical local absorber](review/absorber.cir) prevented excursions in the 72 corresponding comparisons, but left up to 314.83 V at 120 µs. Very large calculated excursions indicate the model has gone beyond its valid range. Absolute peaks depend on unknown parasitics and breakdown. No absorber or fixture rating follows from the results.

The [record template](review/protocol-template.json) binds the current schematic, board and BOM hashes. It rejects R4M evidence. Fill only with actual facility records under the [review protocol](../R4M/protection/interface.md). Missing reactor drawings, process and load envelopes, insulated T2 secondary, protected facility, instrument records and independent sign-off prevent a real strike or sustain claim. The synthetic traces cannot satisfy this protocol.

## #41 · Discharge and fault response

A separate [108-case stop comparison](review/tail.csv) tests the same 36 load states three ways. An imposed stop at 80 µs backs up the detector. The last 100 µs of a 4 ms simulation are screened against 0.1 V and 0.01 A numerical residual criteria. These criteria do not establish a touch-safe condition.

| External model | Terminal above 0.1 V | Series current above 0.01 A |
| --- | ---: | ---: |
| Absorber and bank discharge | 34/36 | 6/36 |
| Add [terminal discharge](review/tail.cir) | 4/36 | 6/36 |
| Also add [switched series damping](review/short.cir) | 0/36 | 0/36 |

The simultaneous short and stop exposes persistent current through the freewheel circuit even after the bank drains. The final comparison retains that freewheel path. It models extra dissipation in the external fixture. The extra damping branch absorbs up to 21.95 mJ in this small sweep. These idealized switches share assumed commands. The sweep does not prove independent fault tolerance, energy ratings, repeat duty, pulse survival or restart safety.

**Release remains blocked.** R4N has no implemented fast series break, independent sensing of every energy domain, active shunts, terminal clamp or additional series damping. The [R4M interlock study](../R4M/protection/README.md) and [wiring cases](../R4M/protection/wiring.csv) remain relevant. A measured safe state needs independent voltage and current indication, a latched stop and verified reset. The inherited filtered sensing path can take 4.80 µs before downstream delays. No bench data establish the model's 1 µs load interruption. See [readiness](../READINESS.md) for the outstanding magnetic, control, manufacturing and independent lab work.
