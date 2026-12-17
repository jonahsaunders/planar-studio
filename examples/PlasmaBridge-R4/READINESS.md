# R4 readiness for a controlled plasma demonstration

**Decision on December 17, 2026 — engineering hold.** [GitHub issue #38](https://github.com/jonahsaunders/planar-studio/issues/38) tracks status. This file records the review baseline. Close each issue with traceable evidence against the actual board, BOM, controls and fixture revisions. Hardware approvals are separate from issue closure.

## R4M decision

**HOLD.** [R4M](R4M/README.md) preserves the R4P protection and all its unresolved physical requirements. The [OSCAR reference](R4M/oscar/README.md) is limited to ground study and offline record review. Flight and ground configurations differ. Direct power integration is unsupported. Review the [11 interface decisions](R4M/oscar/interface-review.csv), [12 factory questions](R4M/review/factory-review.csv) and [tier-specific inquiry](R4M/review/tier-inquiry.csv). Neither the isolated fit witness nor the power board has fabrication approval.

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

## Work remaining

P0 items affect the system boundary or energy containment. P1 work can proceed offline while those decisions are open. P2 is the independent review of evidence for each physical stage.

| Work item | Priority | Inputs for closure | Evidence required |
| --- | --- | --- | --- |
| [#39 Resolve the stored-energy overshoot](https://github.com/jonahsaunders/planar-studio/issues/39) | P0 | Start now | Reviewed energy budget and enforceable hardware limits. All admitted transfer and fault cases within bounds, with exclusions independently enforced. |
| [#40 Define the reactor, external equipment and demonstration criteria](https://github.com/jonahsaunders/planar-studio/issues/40) | P0 | Start now | Chamber, gas, pressure, load history, electrodes, cabling, hazards and measurement uncertainty documented. Pass criteria signed before testing. |
| [#41 Prove independent shutdown, sensing and safe reset](https://github.com/jonahsaunders/planar-studio/issues/41) | P0 | #39, #40 | Independent interruption, discharge and lockout proven against a fault matrix. Resolve rail excursions and document response latency. |
| [#42 Qualify the Renco choke, five transformers and auxiliary rails](https://github.com/jonahsaunders/planar-studio/issues/42) | P0 | #40 | Renco fit and AC behavior, T1 and T2 parameters, external secondary insulation and auxiliary corners characterized. Link remaining sample checks. |
| [#43 Verify the controller, inhibit paths and fault handling offline](https://github.com/jonahsaunders/planar-studio/issues/43) | P1 | #39, #41 | Verified input mapping, inert startup, timeout and latched faults. Target controller design review and host or isolated simulator logs. |
| [#44 Complete JLCPCB fabrication, purchasing and mechanical review](https://github.com/jonahsaunders/planar-studio/issues/44) | P1 | #40, #42 | Approved stack, U4 selective fill, connector fit, mechanical retention, purchasing and revision-matched CAM evidence. |
| [#45 Review the inhibited prototype and evidence for sustained plasma](https://github.com/jonahsaunders/planar-studio/issues/45) | P2 | #39, #40, #41, #42, #43, #44 | Separate lab authorization, inhibited and non-plasma checks, synchronized measurements, negative control and safe shutdown records. |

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

The [RFQ-HOLD review](PURCHASE.md) adds a separate native variant, resolves a supplier-code conflict for quoting, and checks the stencil, mask, drill, outline and winding plots offline. The 17 changed references need engineering disposition. Written fabrication acceptance, complete pricing, safety evidence and release remain open.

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

## Equipment outside the PCB

The card expects protected DC equipment. No mains connection is approved. Confirm independent source and branch isolation including the pulser feed, the three auxiliary inputs and common J12 return, the controller supply and separate monitoring domains. Treat chassis bonding, protective earth, cooling and conditioned sensor signals as external design work. J121 commands a pilot coil. Neither that command nor guard permission removes stored energy. Review the stop, arm, cable and reactor contact interfaces for both open and short faults.

J5/J6 mark the stored-energy boundary. J101–J105 are monitor interfaces. T2's secondary and the reactor are off board. The [schematic](PlasmaBridge_R4.kicad_sch) leaves J7, R31–R34, R201 and R211 unpopulated. Preserve this inhibited configuration. No automatic retry, bypass or instruction to apply power is part of this package.

## What counts as a demonstration

Before testing, agree with the laboratory on the observation window beyond ignition, allowed load envelope, explicit abort criteria, repetition count and uncertainty. A demonstration needs optical evidence coincident with measured load voltage and current after the ignition transient, repeatable behavior relative to a negative control and evidence of safe shutdown. Report failures and missed strikes. Keep efficiency, 300 W capability and thermal duration as independent claims requiring their own evidence.

Record the board and BOM revision, fixture identity, controls build, external protection, instrument calibration, timestamps, raw traces, interlock history, integrated energy, temperature, termination reason, residual energy disposition and independent review. A qualified laboratory must approve each change in test exposure. See the [project requirements history](https://github.com/jonahsaunders/planar-studio/blob/73142e02435cbe461a962adea496930fbf728479/examples/PA300ONE-S3/REQUIREMENTS.md) and [OSHA electrical work practices](https://www.osha.gov/laws-regs/regulations/standardnumber/1910/1910.333) for context. Applicability and site procedures require local review.
