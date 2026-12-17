# PlasmaBridge R4S · Overvoltage monitor revision

**Earlier revision · monitor filters.** Use [R4M](../R4M/README.md) for the current project, manufacturing review and sourcing quantities. Keep the records below with R4S. All revisions remain on hold.

**Engineering hold. Do not order, fabricate, assemble, program or energize.** Keep J7, R31–R34, R201 and R211 unpopulated. Never connect mains to the card. There is no approved reactor, interruption assembly, validated firmware or physical test evidence. The protections below are design hypotheses. The 300 W and 325 V review limits remain unchanged.

[Offline report](review/index.html) · [KiCad project](PlasmaBridge_R4S.kicad_pro) · [Schematic](PlasmaBridge_R4S.kicad_sch) · [Board](PlasmaBridge_R4S.kicad_pcb) · [Five-board inquiry](review/vendor-response.csv) · [Release tracker](../READINESS.md)

Open this folder in Backplane using its own [.backplane.json](.backplane.json). Keep the parent folder and both generations of CAD with their libraries. R4S retains the [R4G guard revision](../R4G/README.md). All studies describe an inhibited prototype. The hypothetical isolation device and alternative energy bank are absent from the board and quote.

![KiCad view of the two input filters, with U102 above U101](review/monitor.png)

The render shows lands and copper. Some models are absent. Use the component drawings for body clearance and assembly review.

## What changed on the board

| Function | Channel A | Channel B | R4S configuration |
| --- | --- | --- | --- |
| Raw voltage | SENSE_A | SENSE_B | Original six 43 kΩ resistors over 2 kΩ, 22 pF and BAS70-04 clamps |
| Input series impedance | R152 | R153 | [2.2 kΩ](https://www.lcsc.com/product-detail/C114662.html) |
| Comparator input | U101.4 on OV_A | U102.4 on OV_B | Separate filtered nodes on the secondary |
| Local shunt | C211 | C212 | 1 nF C0G at the input, same part as C38 and C39. Previously 220 pF at the raw tap |
| Bias from S_5V | R154 | R155 | [150 kΩ](https://www.lcsc.com/product-detail/C114660.html) |

The [routing comparison](review/routing.csv) covers 12 removals, 20 new front segments and four new vias. Four earlier pins changed nets. Two capacitors moved. The other 390 existing footprint locations, zone boundaries and the seven inhibits remain. OV_A and OV_B inherit the respective raw-node clearance comparisons. The [change list](review/change-list.csv) includes inherited guard and part changes from R4.

## Sensing evidence for [#41](https://github.com/jonahsaunders/planar-studio/issues/41)

The [reference replay](review/legacy-replay.csv) reproduced all 84 S4 cases with an extrema difference below 0.008 mV in ngspice 44.2. The 42 cases with 220 pF added are the comparable R4G set. Twelve cross a supply rail. The same 42 stimuli applied to R4S give **zero rail crossings at the pin**, from 1.095 to 3.520 V. Raw clamps still conduct. Review [all 250 challenges](review/sense-grid.csv), [group totals](review/sense-summary.csv) and the [sampled trace](review/clamp-trace.csv). The numerical stimuli use both signs of an assumed coupling from the existing S4 pulser model.

| Challenge | Pin outside rails | Pin outside common-mode screen |
| --- | ---: | ---: |
| Matched R4S set | 0 / 42 | 0 / 42 |
| Alternative diode sensitivity | 0 / 42 | 0 / 42 |
| Earlier 4.7 kΩ, 470 pF, 330 kΩ draft with 0.1 pF direct coupling | 3 / 18 | 2 / 18 |
| R4S with 0.1 pF direct coupling | 0 / 18 | 0 / 18 |
| R4S with 0.2 pF direct coupling | 2 / 18 | 1 / 18 |
| Shunt open, assumed 2 pF residual | 15 / 18 | 12 / 18 |
| Series short, modeled as 1 Ω | 11 / 18 | 11 / 18 |

Reaching 2.5 V at any time counts as a threshold event. Of 25 events in 42 nominal cases, all 14 at 320 V begin above the revised nominal threshold. Four at 230 V and seven at 300 V can cause nuisance shutdown. No immunity or recovery time is established. The last two microseconds column measures maximum departure from the initial pin voltage under continuing excitation. Polarity, coupling values and direct feedthrough are assumed, with no extraction or measurements. The 0.1 pF result is not a guaranteed limit.

The [TLV3201](https://www.ti.com/lit/ds/symlink/tlv3201.pdf) comparison uses −0.2 V to supply plus 0.2 V. In the nominal set the modeled external diodes reach 10.80 mA peak and up to 5.69 nJ integrated positive dissipation per 21 µs run. These refer to the raw node. A generic diode and a second sensitivity curve cannot qualify the [BAS70-04](https://assets.nexperia.com/documents/data-sheet/BAS70-04.pdf), the input protection structures or rail absorption. The 1 and 0.5 ns refinements cover only both polarities of the 320 V, 1 pF case. Actual diode charge, leakage at temperature, trace impedance, high-frequency field coupling, references, brownout and comparator propagation remain open.

### Static threshold and response

The 5 V bias shifts the nominal comparison from 325 V to **315.93 V**. This reduces the usable voltage window and requires system review. The upper bound stays at 325 V. The [endpoint sweep](review/thresholds.csv) solves the two node equations and the passive linear response to a 300 to 340 V step. The corner letters, in order, specify the low or high endpoints for the top, bottom, series, bias, rail, reference, input offset, raw leakage and input bias. Each voltage row includes both capacitor extremes. The legacy calculation retains duplicate cases for disconnected parameters.

| Model | Static comparison range | Above 325 V | Passive step delay |
| --- | ---: | ---: | ---: |
| R4G | 321.11–328.93 V | 256 / 512 | 0.34–0.65 µs |
| R4S | 310.85–321.00 V | 0 / 512 | 1.26–3.21 µs |

Allowances are engineering assumptions. Divider endpoints use 0.1% plus 25 ppm/K over 75 K, series and bias 1% plus 100 ppm/K over 75 K, and both capacitors ±5% together. The rail spans 4.75–5.25 V. The [REF3125](https://www.ti.com/lit/ds/symlink/ref31.pdf) allowance is 0.2% plus 15 ppm/K over 75 K. The comparisons include ±6 mV, raw leakage ±1 µA and pin bias ±5 nA. Check grades, full temperatures, drift, independent capacitor variation, rail dynamics and layout parasitics before relying on these ranges. The extra passive delay consumes shutdown time. The static comparison cannot establish that the bank remains below 325 V.

The [single-channel faults](review/monitor-faults.csv) show an open series resistor moves the pin toward a trip with a healthy rail. Starting at 230 V this takes 34.34 µs nominal. An upper string open, lower short or local capacitor short can hide an overvoltage on that channel. The bias depends on S_5V. No independent detection of every sensor fault is claimed.

### Contact and pilot faults

The four [connector paths](review/contact-demands.csv) are checked against the exported netlist. J118 feeds the current, cooling and protection chain. J122 covers temperature, flow and module health through the H window and U115. J120 carries stop and arm. J121 is a command for a pilot coil. The [window comparison](review/contact-window.csv) covers five resistance counts at 128 endpoints each, including 1% plus 75 K drift assumptions on the 1 kΩ elements and 10 kΩ endpoints, precision 2 kΩ parts and ±6 mV comparison allowance. The three-element model stays inside. Loss of one complete series element moves it outside. A welded contact with its resistor intact can still look healthy.

Of 41 settled challenges, 23 give low outputs, 13 leave high outputs and five J121 cases have no direct observation of the physical result. The latter use a stop demand to illustrate that both requests can go low while actual interruption is unknown. The test assumes valid primary logic, successful H supervision and optocoupler operation except for explicit challenges. Opens in external supply wiring, pin shorts, startup, contact bounce, aging, delayed release and misleading contact feedback require further work. See also the [original pin-pair inventory](../review/backplane/contact-faults.csv). Require independent feedback and restart lockout. No automatic rearm.

## Energy interruption for [#39](https://github.com/jonahsaunders/planar-studio/issues/39)

Removing drive with the bank still connected reached [826.22 W in the earlier stress model](../R4G/review/interruption-summary.csv). The [new numerical experiment](review/isolation-summary.csv) compares simultaneous ideal separation of source and load, with an ideal path allowing the load inductor to coast through the modeled resistance. It assumes L1 can return energy to the bank. **There is no hardware implementation or certified interruption time.**

The [full grid](review/isolation-grid.csv) retains 108 unique bank, resistance and inductance combinations, three L1 preloads and two load preloads. These 648 initial states per group differ from the earlier [648 controller rows](../review/bank-comparison.csv). The two banks, two source assumptions and 12 delays give 31,104 nominal cases. An additional [124,416 endpoint cases](review/isolation-corners.csv) vary the 4.4 µF bank by ±5%, both inductance scales independently by ±10% and remove the bias source in the off cases. Assumed initial states do not establish a realizable plasma load.

| R4S model before ideal separation | Complete-cycle peak | Above 300 W | Peak L1 current |
| --- | ---: | ---: | ---: |
| Immediate separation | 223.41 W | 0 / 648 | 3.00 A |
| Zero drive for 12 µs | 303.01 W | 4 / 648 | 3.00 A |
| Persistent drive for 12 µs | 303.40 W | 5 / 648 | 4.52 A |
| Persistent drive for 32 µs | 439.99 W | 56 / 648 | 6.97 A |

The persistent case uses the prior averaged source ceiling at the upper input endpoint until both ideal devices open. The integration counts complete 130 kHz cycles aligned to the initial instant, including the mixed interval and the following decaying cycle. Peak phase, earlier history, arcing and contact voltage are unresolved. Fourth-order integration at 26 and 104 steps per microsecond agreed within 0.00002 W and 0.00004 V on the nominal classifications. An independent closed form checks zero-latency load dissipation. The [extreme cases](review/isolation-extremes.csv) separate initial energy, incoming work, load dissipation and retained energy.

Even immediate ideal separation leaves up to **207.9 mJ** in the R4S bank and L1. The reported voltage bound compares pre-opening maxima to the lossless conversion of L1 energy into the capacitor. A bound above 325 V means that the model cannot guarantee the limit. In the smaller paired study that happens in 36 immediate cases. Do not infer a permissible delay from the table. A missing demand or welded path invalidates the assumed opening. Review interruption, independent energy removal, verified safe-state indication, loss of auxiliary power and single faults against approved equipment. The [original transfer failures](../BANK-STUDY.md), load definition and [#40](https://github.com/jonahsaunders/planar-studio/issues/40) remain open.

## Manufacturing and purchasing

- [ERC](review/erc.json), [saved DRC](review/drc.json) and [refilled DRC](review/drc-refill.json) have no findings, ignored checks, unconnected pads or parity failures. The [summary](review/summary.json) records file hashes and temporary plots. Relative to R4G, the audit checks winding counts, 15 cutouts, zone boundaries, job extents and mask review locations. This does not qualify insulation or prove manufacturability.
- [IPC comparison](review/bare-board-access.csv) matched 1,810 records by position, type, pin and net. All 201 named nets have multiple land centers. Test fixture access and resistance limits remain open. Inspect all [14 inhibit pads](review/inhibit-inspection.csv).
- Review [860 plated holes, including 724 vias, and three nonplated holes](review/drills.csv). Separate the [nine U4 fill locations](review/selective-fill.csv) from the 174 ordinary 0.30 mm vias. Confirm [67 mask webs](review/mask-limit.csv), J3 shared openings, terminations, retention and magnetic clearances. **Reject the native FIT-HOLD stencil.** It retains 913 openings. The selective comparison keeps 126 and removes 787. No release plots are supplied.
- [KiStack placement review](review/R4S-placement-review.csv) reconciles 305 SMT positions. The [GitHubPartFinder basket](review/R4S-partfinder-HOLD.csv) covers 332 active references and 1,685 pieces for five boards including separate core halves. The [historical check](review/coverage.json) found 83 groups covered by count, three short and 12 without exact stock evidence. The [16 priorities](review/priority-queries.csv) add the U4 lot check. Eight groups lack an LCSC code. No stock claim is current or reserved.
- [Infineon](https://www.infineon.com/part/IPW65R019C7) lists IPW65R019C7FKSA1 as the orderable designation for Q201. Keep its tube quantity separate from the C537484 archive. The [TI packaging table](https://www.ti.com/ods/sysadd/oa/symlink/tps3809_oa.pdf) identifies the DBVR carrier for U105, U112 and U114. For the six ES1J locations, require the [MDD listing](https://jlcpcb.com/partdetail/MDD_Microdiode_Electronics-ES1J/C19184). No alternate maker, suffix or reel has been accepted.
- The [supplier form](review/vendor-response.csv) has 98 component groups and 11 services. Demand excludes attrition and supplier minima. All 109 rows await pricing, delivery, validity and supplier evidence. No purchase request has been sent.

[Reproduce the checks](../source/README.md#r4s-monitor-revision) · [Earlier guard study](../R4G/README.md) · [Open work](../READINESS.md)
