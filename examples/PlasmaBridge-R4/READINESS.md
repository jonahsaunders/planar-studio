# PlasmaBridge R4Q and R4R readiness

**17 December 2026 · engineering hold.** [Tracker #38](https://github.com/jonahsaunders/planar-studio/issues/38) and all seven work items below remain open. No purchasing, fabrication, assembly, programming, USB or mains connection, powered work or flight use is approved. This includes the separate mechanical project.

## R4R decision on issue 39

[The external limiter](R4R/README.md) now has a review schematic and routed layout. A forced 300 W cold entry still fails in 216 of 648 cases with switch capacitance. A separate earlier trip and startup lockout pass the stated model checks. [The budget](R4R/review/budget.json) requires independent evidence of the true power threshold, input validity, voltage and inductance bounds and total interruption time. No sensor, contact, permit or load has been qualified. The converter is unchanged.

## R4Q decision

The [external transfer limiter experiment](R4Q/transfer/README.md) clears all 234 power violations in both modeled timing cases when at least one section is inserted. Both bypasses conducting restores the failures. The following baseline and production hold still apply to the unmodified board.

[R4Q](R4Q/README.md) preserves all inhibits and adds downstream bleed paths. Six short cases still fail [shutdown](R4Q/review/stop-summary.csv). A [power window](R4Q/review/power-summary.csv) that includes constant 300 W prehistory exceeds the limit in 234 of 648 modeled cases even with an assumed 1 µs break. The static [5.2 V rail study](R4Q/review/aux-summary.csv) also misses the comparison band in half the T321 corners. There is no physical test evidence or independent release.

## R4N decision

[R4N](R4N/README.md) adds D209 and moves five resistors. Either diode surviving clears the modeled single-open overvoltage. A 4 µs load break still exceeds 300 W in 144 of 648 full-preload cases. The faster break, load-side absorber and switched dissipation exist only in simulation. [Terminal tests](R4N/review/tail.csv) show why bank discharge alone cannot establish a safe state. Issues 39–41 remain open.

## R4M decision

**[Second storage node and home optical exercise](R4M/protection/dual/README.md).** The proposed local discharge cleared 108 trapped-charge simulations. The 4 µs full-preload challenge still fails 24 of 108 cases. The physical circuit is absent. An intact self-powered plasma globe can exercise optical software only. Leave the converter disconnected and unpowered.

**Follow-up for [#39–41](R4M/protection/README.md).** A separate detector and external interruption model kept moving cycle power below 300 W in the selected 0.75 µs comparisons. At a 1.5 µs delay, three of 108 full-preload stress cases exceeded 300 W. The fast detector and cutoffs are absent. The [reactor interface and protocol](R4M/protection/interface.md) still need owner data and qualified review. Keep all holds and the evidence register open.

[The R4M review](R4M/README.md) found no reported violations in the saved and refilled checks. It matched 1,066 exported pin assignments to R4P. The manufacturing changes improve identification and inspection. They leave the electrical limits and open hazards in place.

- **Energy.** The [108-state comparison](R4P/review/shutdown-cases.csv) found 16 cases above 300 W with the R4D bank and preloaded inductors. The highest cycle average was 402.32 W. With source removal and an assumed external opening after 4 µs, the model peaked at 246.56 W. The board lacks that equipment. Opening alone can leave more than 300 V at 4 ms.
- **Detection.** The [input study](R4P/review/sense-delay.json) reached 4.80 µs before comparator, logic or switch delays. At the slow capacitor endpoint, 74 of 512 cases exceeded 4 µs. These studies use different stimuli and establish no end-to-end response time.
- **OSCAR.** The [reference](R4M/oscar/README.md) covers review of recorded ground data. The flight reference uses thermal ignition. A ground interface needs an identified configuration, approved equipment, instrumentation and independent protection. A plasma demonstration and a flight qualification would each require separate evidence.

## Work remaining

Review the [20 engineering records](R4P/review/evidence.csv), [11 interface items](R4M/oscar/interface-review.csv) and [12 factory questions](R4M/review/factory-review.csv) together. They overlap. Record evidence against the same board, BOM, controls, equipment and fixture revisions. Issue closure alone grants no hardware approval.

| Work item | Current evidence | Still required |
| --- | --- | --- |
| [#39 Stored energy](https://github.com/jonahsaunders/planar-studio/issues/39) · P0 | [Interruption cases](R4P/review/shutdown-cases.csv) and [component stress](R4D/review/part-stress.csv) | Reviewed limits, measured interruption and discharge, bounds on reversal, component faults and retained charge. |
| [#40 Load and facility](https://github.com/jonahsaunders/planar-studio/issues/40) · P0 | [Equipment inquiry](R4P/review/equipment-inquiry.csv) and [OSCAR interfaces](R4M/oscar/interface-review.csv) | Owner-approved configuration, load history, pressure and atmosphere, hazard review, independent instrumentation, uncertainties and acceptance criteria. |
| [#41 Shutdown](https://github.com/jonahsaunders/planar-studio/issues/41) · P0 | [Sensing](R4P/review/injection-summary.csv) and [redundancy](R4P/review/redundancy.csv) | Resolve shared inputs and rail excursions. Validate independent cutoff, discharge, response time, fault indication and safe manual reset. |
| [#42 Magnetics and rails](https://github.com/jonahsaunders/planar-studio/issues/42) · P0 | [L1](L1/README.md), [windings](R4P/review/windings.csv) and [rail corners](R4P/review/rails.csv) | Measured AC behavior, mechanical retention, transformer gaps and insulation, T2 secondary and rail margins on representative samples. |
| [#43 Controls](https://github.com/jonahsaunders/planar-studio/issues/43) · P1 | [Controller mapping](R4P/review/controller-io.csv) and [host replay](R4P/review/host.json) | Target review and isolated evidence of inert startup, timeout, latching, fault handling and inhibit behavior. |
| [#44 Manufacturing](https://github.com/jonahsaunders/planar-studio/issues/44) · P1 | [Fit comparison](PROTOTYPE.md), [factory review](R4M/review/factory-review.csv) and [inquiry](PURCHASE.md) | Resolve U4 process limits, mask and selective fill, support and retention, supplier capability, traceability, current prices and revision-matched CAM review. |
| [#45 Independent review](https://github.com/jonahsaunders/planar-studio/issues/45) · P2 | [Inhibit inspection form](R4M/review/inhibit-inspection.csv) | Close #39–44, obtain independent stage approvals and document actual inspection, negative controls, synchronized observations and shutdown. |

## Equipment outside the PCB

The card expects protected DC equipment. No mains connection is approved. Confirm independent source and branch isolation including the pulser feed, the three auxiliary inputs and common J12 return, the controller supply and separate monitoring domains. Treat chassis bonding, protective earth, cooling and conditioned sensor signals as external design work. J121 commands a pilot coil. Neither that command nor guard permission removes stored energy. Review the stop, arm, cable and reactor contact interfaces for both open and short faults.

In the [R4M schematic](R4M/PlasmaBridge_R4M.kicad_sch), J123 is upstream on `OUT_P`. J124 and J5 are downstream on `LOAD_P`. J6 shares `SEC_GND`. No galvanic isolation exists across this break. Leave J123 and J124 unterminated. J101–J105 are monitor interfaces. T2's secondary and the reactor are external. Keep J7, R31–R34, R201 and R211 empty.

## What counts as a demonstration

Before testing, agree with the laboratory on the observation window beyond ignition, allowed load envelope, explicit abort criteria, repetition count and uncertainty. A demonstration needs optical evidence coincident with measured load voltage and current after the ignition transient, repeatable behavior relative to a negative control and evidence of safe shutdown. Report failures and missed strikes. Keep efficiency, 300 W capability and thermal duration as independent claims requiring their own evidence.

Record the board and BOM revision, fixture identity, controls build, external protection, instrument calibration, timestamps, raw traces, interlock history, integrated energy, temperature, termination reason, residual energy disposition and independent review. A qualified laboratory must approve each change in test exposure. See the [project requirements history](https://github.com/jonahsaunders/planar-studio/blob/73142e02435cbe461a962adea496930fbf728479/examples/PA300ONE-S3/REQUIREMENTS.md) and [OSHA electrical work practices](https://www.osha.gov/laws-regs/regulations/standardnumber/1910/1910.333) for context. Applicability and site procedures require local review.

## Revision history

The following records explain how the requirements arose. Use the R4M work list above for the current decision.

<details>
<summary>R4P, R4D, R4S, R4G and original R4 comparisons</summary>

## R4P decision

**HOLD.** The [R4P project](R4P/README.md) opens the positive load path, revises the two input filters and tightens R366. Do not bridge the interruption boundary. The independent equipment in the simulation is absent. In the separate analog study, 74 of 512 slow corners took longer than the assumed 4 µs response before any comparator or switch propagation. No approved operating envelope or energized test exists.

Use the [evidence register](R4P/review/evidence.csv) for the 20 outstanding records across issues 39–45. The [inspection form](R4P/review/inspection.csv), [board inquiry](R4P/review/vendor-response.csv) and [equipment scope](R4P/review/equipment-inquiry.csv) remain unapproved. The R4D and earlier results below describe their own revisions.

## R4D decision

[R4D](R4D/README.md) remains on engineering hold. Use the revision-specific [schematic](R4D/PlasmaBridge_R4D.kicad_sch), [placement checks](R4D/review/bank-inspection.csv) and [inquiry](R4D/review/vendor-response.csv). The two capacitor nodes now have separate bleed paths. At 300 V initial charge the capacitors contain 54.9 mJ compared with 198 mJ in R4S. The nominal matrix and 41,472 modeled endpoint cases settled within the limits. A [preloaded interruption](R4D/review/interruption.csv) still produces 402.32 W. [Independent ngspice checks](R4D/review/passive-spice.csv) agree on 16 over-limit states out of 108 with both inductors preloaded.

Keep #39 open for preloaded energy, reversal and actual interruption. Confirm the load and fixture in #40. Retain the #41 monitoring and restart work, #42 magnetic qualification and #43 controller verification. In #44 require new through-hole component and pulse review, lead fit, capacitor misload controls, stack and CAM approval. No build is authorized. The remaining sections describe earlier candidates.

## R4S decision

Keep [R4S](R4S/README.md) on engineering hold. Use its own Backplane folder and [quote scope](R4S/review/vendor-response.csv). R4S adds a local filter on each overvoltage input. The [replay](R4S/review/sense-summary.csv) has no nominal pin excursions, but direct coupling and component failures can still exceed a rail. The [contact study](R4S/review/contact-demands.csv) records 13 residual command conditions and five unobserved pilot outcomes.

The 300 W and 325 V limits remain in force. [Ideal separation](R4S/review/isolation-summary.csv) still exceeds 300 W in five of 648 persistent-drive states at a 12 µs delay. Independent interruption and discharge are missing. No assumed delay or reactor envelope is approved. Keep all open issues. Before considering release, require actual equipment limits, validated interruption and monitoring, qualified magnetic and isolation assemblies, controller evidence, manufacturer acceptance and current quotes against the same files. The remaining sections record earlier revisions.

## R4G evidence update

The [R4G candidate](R4G/README.md) physically separates the two guard decisions and requires both qualified outputs. Compare the [238 logic fault cases](R4G/review/guard-faults.csv), [host monitor](R4G/review/host-faults.csv), [rail corners](R4G/review/VHOT-corners.csv), [interruption results](R4G/review/interruption-summary.csv) and [priority sourcing reviews](R4G/review/priority-queries.csv). All seven issues remain open. Counts, stencils, supplier forms, and controller values below refer to the original R4 unless explicitly marked R4G.

## Follow-up evidence

The [unpowered prototype review](PROTOTYPE.md) adds the isolated footprint witness, native FIT-HOLD variant, paste comparison and mechanical gauge for #42 and #44. The [new energy study](BANK-STUDY.md) reduces modeled nominal overshoot but retains failures under interruption and component faults. All work items below remain open. The witness board has no functional electrical circuit and provides no evidence of powered operation.

## Why the first blocker is stored energy

The [nominal replay](review/transfer-screen.csv) uses 648 inherited resistive-load cases and the R3 estimate of T2 series inductance. A second run forces the bridge command to zero from the first sample but retains the initial bank charge. This isolates a hazard that survives command removal. It does not simulate a physical disconnect or actual plasma.

| High-bank diagnostic, 324 rows | Cases with a cycle average above 300 W | Largest cycle average |
| --- | ---: | ---: |
| Renco, inherited 8 samples per cycle | 112 | 698.01 W |
| Zero bridge command, 8 samples | 102 | 691.89 W |
| Renco, 128 samples | 112 | 701.02 W |
| Zero bridge command, 128 samples | 108 | 699.86 W |
| Independent passive solution, exact cycle integral | 108 | 700.40 W |

At 128 samples per cycle, 108 of the 112 nominal failures remain when drive is suppressed. Four exceed the limit only in the driven model. The independent check solves the linear bank, bleeder and series R–L discharge without the filter or controller. It agrees on the classification of every row with the finer zero-command replay. The earlier eight-sample method misses six threshold crossings. The model does not establish a permissible initial charge, a safe operating setting or an independent hardware trip time. Zero over-limit cases in the other 324 rows do not qualify that operating range.

[Paired rows](review/bank-comparison.csv) · [Passive check summary](review/passive-check.json) · [Per-case passive results](review/passive-check.csv) · [Replay source](source/envelope.py) · [Independent calculation](source/bank_check.py)

### Follow-up on #39, #41 and #44

The [Backplane review](BACKPLANE.md) reconciles the six classification changes, closes the passive energy ledger numerically and preserves all 648 rows in each sensitivity case. It also records the shared READY dependency, enumerates connector faults and verifies the U4 placement against the full KiCad export. [View the report](review/backplane/index.html?raw=true). The converter, approved operating envelope and physical evidence are unchanged. No issue is closed by these checks.

### Five-board quote preparation

The [original RFQ-HOLD review](PURCHASE.md#decision) adds a separate native variant, resolves a supplier-code conflict for quoting, and checks the stencil, mask, drill, outline and winding plots offline. The 17 changed references need engineering disposition. Written fabrication acceptance, complete pricing, safety evidence and release remain open.

## What the evidence covers

| Area | Evidence | Missing proof |
| --- | --- | --- |
| Existing board | [ERC](review/erc.txt), [DRC including refill and parity](review/drc.txt) and [population checks](review/checks.json) pass. | Electrical timing, thermal margins, isolation, equipment safety and manufacturing approval. |
| Ignition | The inherited [selected analysis](https://github.com/jonahsaunders/planar-studio/blob/73142e02435cbe461a962adea496930fbf728479/examples/PA300ONE-S4/simulation/selected.json) misses the 6 kV comparison in 5/972 cases. 165/225 proxy loads cross the modeled threshold. | No validated HV secondary, fixture capacitance, measured discharge or reactor model. Do not substitute the separate 324-case sweep. |
| Handoff | The [coupled study](https://github.com/jonahsaunders/planar-studio/blob/73142e02435cbe461a962adea496930fbf728479/examples/PA300ONE-S4/simulation/coupled.json) misses transfer in 4/48 nominal fixtures. | Sustained plasma, loss of discharge and shutdown behavior with a real load. |
| Sensing | The [prior sense screen](https://github.com/jonahsaunders/planar-studio/blob/73142e02435cbe461a962adea496930fbf728479/examples/PA300ONE-S4/simulation/sense.json) still reports 12 excursions beyond the rails. | Isolated transducers, J8 calibration, timing, tolerance and fault response. |
| Controls | The [host supervisor](https://github.com/jonahsaunders/planar-studio/blob/73142e02435cbe461a962adea496930fbf728479/examples/PA300ONE-S6/control/supervisor.py) replayed 108 fault cases. The [mock](https://github.com/jonahsaunders/planar-studio/blob/73142e02435cbe461a962adea496930fbf728479/examples/PA300ONE-S6/control/test_hold.py) verified five inactive inputs. | No target drive firmware, startup qualification or hardware shutdown proof. |
| Magnetics | Renco replaces L1. Five [transformer assemblies](magnetics/README.md) remain. The T2 PCB includes only the primary. | External secondary, spacer tolerance, insulation, retention, leakage, bias, winding heating and ripple. |
| Assembly | [21 conventional placements](BOM/supplier-review.csv) lack candidate codes. [Six RFQs](BOM/unquoted-HOLD.csv) have blank costs. | Supplier quotes, physical fit and review of revised drill, copper and paste outputs. |

</details>
