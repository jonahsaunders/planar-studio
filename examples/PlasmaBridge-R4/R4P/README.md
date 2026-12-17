# PlasmaBridge R4P · Open output review

**Earlier revision · open positive output and conditional interruption model.** Use [R4M](../R4M/README.md) for the current project, manufacturing review and sourcing quantities. Keep the records below with R4P. All revisions remain on hold.

**Engineering hold. Do not order, fabricate, populate, program or energize.** Leave J7, R31–R34, R201 and R211 empty. Keep J123 and J124 unterminated. No mains connection. The board has no approved source, external interrupting equipment, reactor interface, protection timing, laboratory procedure or release decision.

[Offline review](review/index.html) · [KiCad project](PlasmaBridge_R4P.kicad_pro) · [Schematic](PlasmaBridge_R4P.kicad_sch) · [PCB](PlasmaBridge_R4P.kicad_pcb) · [Local STEP review](review/R4P-port-HOLD.step) · [Evidence register](review/evidence.csv) · [Reproduction](../source/README.md#r4p-reproduction)

Select **R4P** as the project directory in KiStack Backplane. Its [configuration](.backplane.json) points to this revision's KiCad files and reports. Keep the parent libraries and the earlier projects in the extracted folder. R4P is a separate derivative of [R4D](../R4D/README.md). The nominal board profile remains 390 × 370 mm with four copper layers and 2 mm thickness.

![KiCad view of the R4P return diodes, positive load land and separated upstream land](review/port.png)

## Board changes

| Element | Change | Remaining exposure |
| --- | --- | --- |
| J123 | The former J5 position remains on OUT_P with C36, L1 and both divider inputs. | The bank can remain charged after an opening. There is no independent downstream voltage monitor. |
| J124 and J5 | New LOAD_P node. J5 moved to the new load position. No copper joins J123 to J124. | No interrupting device, harness or source cutoff has been approved. J6 still shares SEC_GND. The break provides no galvanic isolation. |
| D207, D208 | Parallel [UF5408](https://www.vishay.com/docs/88756/uf5400.pdf) return paths from SEC_GND to LOAD_P. Both have pin 1 at the cathode. | Each must take full current in the single-open case. No sharing credit. A short presents a load fault. Open paths, reverse current, recovery, loop inductance and pulse heating need review. |
| C211, C212 | [1.5 nF C0G, 0603](https://www.lcsc.com/product-detail/Others_Murata-Electronics-GRM1885C1H152JA01D_C162204.html). C38 and C39 remain 1 nF. | Less input excursion and more delay. Shared supply and upstream sensing remain common causes. |
| R366 | Uses the same [0.1% 68 kΩ](https://www.digikey.com/en/products/detail/yageo/RT0805BRD0768KL/1076014) part as R326. R346 remains 1%. | The auxiliary response, thermal drift and startup remain unmeasured. |

The [netlist checks](../source/protect_check.py) require J5, J124 and the two cathodes to be the entire LOAD_P node. [Seven new segments](review/route-delta.csv) preserve all previous traces and zone boundaries. LOAD_P inherits the OUT_P clearance comparisons. Project rules do not establish insulation compliance. The render includes wire envelopes for orientation. These are unpopulated lands in the review.

## Shutdown and protection · issues 39 and 41

**The 4 µs comparison is a conditional model.** The open board alone cannot deliver the simulated loads. The review assumes an external source cutoff, an independent positive-path break and external dissipation at OUT_P. No such module is supplied. Two independent interruption channels with fault feedback, separate sensing of OUT_P, BANK_D and the downstream circuit, manual reset and removal of every feed still require detailed engineering and physical evidence. A command or a coil indication cannot demonstrate interruption.

The R4D bank still stores 54.9 mJ at 300 V. None of the [35 passive alternatives](review/passive-options.csv) eliminated all preloaded power excursions. In the [108-state comparison](review/shutdown-cases.csv), L1 initially carries 3 A and the load current initially corresponds to 230 W. The source is off at time zero. Each row covers 4 ms. Peak power is the highest aligned 130 kHz cycle average.

| Case | Peak cycle | Over 300 W | Bus maximum | Below 0 V |
| --- | ---: | ---: | ---: | ---: |
| R4D | 402.32 W | 16 | 315.40 V | 42 |
| Open load after 4 µs | 246.56 W | 0 | 324.54 V | 0 |
| Open load and dissipate after 4 µs | 246.56 W | 0 | 307.61 V | 0 |

The open-only model can retain more than 300 V at 4 ms. The third case uses an illustrative switched 82 Ω sink, reaching **1.15 kW peak** and up to 44.35 mJ, and one aggregate 1.5 V return path. These assumptions establish no component rating or discharge time. The assumed sink is external. The prior bank resistor, rectifier and capacitor [pulse concerns](../R4D/review/part-stress.csv) remain open.

- The [57 comparisons](review/shutdown.csv) separate initial energy, source input, load delivery, dissipation, inductor return and residual energy. Each summary column has its own extreme. Do not add unrelated maxima. Delays are measured from the assumed fault and rounded up to an integration step. “Absent” indicates no event over the simulation interval. Trip flags record a model threshold, independent of the assumed switch times.
- The 108-state persistent-source stress uses a fixed **140 V** input as an extra challenge beyond the project's 115–125 V comparison. With a 4 µs cutoff and failed output break, six cases exceed 300 W. Loss of the sink with the break functioning leaves 18 cases above 325 V. A 300 W preload fails in 144 of 648 original-input cases even with the assumed 4 µs actions. A source stuck indefinitely remains outside the useful model domain.
- The [full matrix](review/redundancy.csv) retains all 648 historical rows including repeated states where original command delay is immaterial. The 3 A, 230 W persistent-command comparison assumes simultaneous effective actions. Two sinks give 41 Ω effective, one gives 82 Ω. Either remaining channel is assumed able to remove all drive and open the path. At 6 µs no modeled power, bus or L1 current limit is crossed. At 8 µs 18 rows exceed 4 A. At 12 µs 12 rows exceed 300 W. No independent hardware or common-cause performance has been demonstrated.
- [3,456 endpoint cases](review/shutdown-corners.csv) cover both capacitors at ±5%, L1 ±10%, the combined bank resistance ±1% and the assumed sink ±10% at 4 µs. The worst moving average was 247.76 W. [Numerical refinement](review/shutdown-convergence.csv) and [216 separate ngspice comparisons](review/port-spice.csv) cover the 4 µs case. The largest aligned power difference was 0.274 W or less, and the bus difference was below 0.116 V. The two models share assumptions about the load and external actions.
- [Closed-path controls](review/closed-path-control.csv) reproduce the R4D nominal and zero-command results under an ideal zero-drop forward-path assumption. Real contact losses, parasitics, arcing, reverse transfer, the reactor and actuator dynamics are absent. The unchanged upstream [normal endpoint study](../R4D/review/corners.csv) is reference data only.

## Sensing and controls · issues 41 and 43

[Injection results](review/injection-summary.csv) · [Individual cases](review/injection.csv) · [Fine mesh](review/injection-fine.csv) · [Threshold corners](review/thresholds.csv) · [Delay](review/sense-delay.json)

At 0.2 pF direct injection, modeled excursions beyond the supply rails fell from 2/18 to 0/18. The new range was 0.379–4.172 V. **Eleven of the 12 challenges below 310 V still crossed the nominal 2.5 V threshold.** There were 17 crossings overall. A 0.30 pF direct path restored two rail excursions. Open filtering and a shorted series resistor also fail. Actual coupling and clamp behavior have not been measured.

The DC range remains 310.855–320.996 V. The 300 to 340 V step takes up to 4.800 µs before comparator propagation, logic and switching delays. In 74 of 512 resistor, reference, rail and bias corners the slow capacitor endpoint alone exceeds 4 µs. This step and the interruption study have different stimuli. Do not claim an end-to-end deadline from either. Independent current and stored-energy protection remain necessary.

The [host replay](review/host.json) reproduces the earlier 108 S6 fault cases. The new [144 fault cases](review/fault-replay.csv) include lost feedback, stale clocks, frozen channel counters, invalid values, active commands, held reset and interlocks. Following a fault, a valid low interval and a new reset edge are required before returning to observation. The earlier R4G observer is retained for comparison. Its reset behavior is superseded for R4P. The [U4 map](review/controller-io.csv) is bound to the exported netlist. [External pin review](review/external-pins.csv) includes the two interlock loops, coil, source, shot supply and output lands. Fixture flags such as independent contact feedback describe missing requirements. There is no target code or controller release.

## Magnetic and mechanical review · issue 42

[Winding review](review/windings.csv) · [Rail sweep](review/rails.csv) · [Corner detail](review/rails-corners.csv) · [L1 impedance](review/L1-impedance.csv) · [L1 stress](review/L1-stress.csv)

The 256 T361 comparison cases now span 11.465–12.249 V. R366 reduces the count outside a provisional ±5% band from 16 to zero. T341 remains inside this comparison band. T321 has 128 misses against 5.2 V ±5% while remaining within the inherited 4.71–5.5 V window. These are static proxies. The power estimate assumes discontinuous cycles and 80% efficiency. All three planar sensitivity ranges extend outside 270–330 µH. Resolve actual rail requirements and measure clamped samples before crediting margins.

The nominal 2.2 mH ideal parallel resonance calculation yields 681 pF at 130 kHz. Actual self-capacitance is unknown. The [Renco catalog](https://standexedge.com/wp-content/uploads/sites/3/2025/10/RL-1256_0.pdf) current ratings do not establish AC performance. The 220 g support, impedance, insulation and temperature remain open. T2 lacks a qualified external insulated secondary. The [core and spacer study](../magnetics/README.md) gives provisional comparison values only.

[Lead fit](review/lead-fit.csv) and [120 pair gaps](review/body-gaps.csv) check a cropped STEP model with 16 modeled items. The smallest modeled gap remains 1.0 mm between adjacent damping resistors. D206 uses 15.24 mm pitch. D207 and D208 use 20.32 mm pitch. Connector and neighboring diode volumes are simplified keep-outs. There is no complete harness, enclosure, thermal or insulation check.

## Purchase and first article · issues 44 and 45

[KiCad and CAM audit](review/summary.json) · [Paste selection](review/paste-selection.csv) · [Inspection](review/inspection.csv) · [Inhibits](review/inhibit-inspection.csv) · [PartFinder input](review/R4P-partfinder-HOLD.csv) · [Archive comparison](review/coverage.json) · [Shortages](review/shortages.csv) · [Supplier leads](review/supplier-leads.csv)

- Default and RFQ-HOLD preserve the seven empty positions. FIT-HOLD is a separate, unapproved ten-position mechanical study plus fiducials. The [inspection form](review/inspection.csv) separates RFQ comparisons from actual FIT-HOLD exclusions. **Reject the native 913-opening paste output for FIT-HOLD.** Temporary filtering selects 126 and drops 787. No production stencil or manufacturing package is released.
- ERC and both DRC passes include all severities. The PCB checks include schematic parity, one with zone refill. The independent comparison covers 404 footprints, 1,066 schematic pins, 203 named test nets and 1,824 IPC records. Seek written review of the stack, profile, U4 filled vias, J3 mask, mounting and process limits.
- For five boards the inquiry contains 102 component groups totaling 1,715 pieces and 11 service lines. Nine groups lack an assembly code. The archived comparison has 83 covered, three short and 16 unknown. Indexed distributor counts are historical leads, including an MDD marketplace offer. Confirm identity, pack, allocation, lot, price and traceability. No quotes were received or sent. The [board inquiry](review/vendor-response.csv) excludes the [eight equipment scopes](review/equipment-inquiry.csv). Their pricing and possible overlap require a separate review.

## Reactor and evidence · issues 40 and 45

No reactor, chamber, load envelope or signed demonstration criteria were supplied. The [20 evidence records](review/evidence.csv) identify the decisions and responsible disciplines. The [record template](review/record-template.json) identifies the reference design via its hashes. The [signal template](review/signal-template.csv) defines the offline import columns. The [checker](../source/protect_records.py) verifies declared limits and sampled coincidence after the marked flash. It cannot authenticate a reviewer, validate bandwidth, infer sustained plasma from a flash or authorize testing. See the [source guide](../source/README.md#r4p-reproduction) for the exact sampling assumptions.

Physical sample approval, manufacturing signoff, qualified protection design, independent laboratory review and evidence of actual performance remain outstanding. All seven [tracked issues](https://github.com/jonahsaunders/planar-studio/issues/38) remain open for engineering review.
