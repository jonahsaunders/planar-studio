# PlasmaBridge R4G · Guard revision

**Earlier revision · two guard decisions.** Use [R4M](../R4M/README.md) for the current project, manufacturing review and sourcing quantities. Keep the records below with R4G. All revisions remain on hold.

**Engineering hold.** No order, fabrication, assembly, programming or power. Never connect mains to this board. No physical sample, protection validation or supplier approval is represented. Keep J7, R31–R34, R201 and R211 empty.

[KiCad project](PlasmaBridge_R4G.kicad_pro) · [Schematic](PlasmaBridge_R4G.kicad_sch) · [Board](PlasmaBridge_R4G.kicad_pcb) · [Offline review](review/index.html) · [Change list](review/change-list.csv) · [Open release criteria](../READINESS.md)

Open this folder in Backplane using its own [.backplane.json](.backplane.json). Keep the parent R4 directory and its libraries and models together. The parent project remains the previous electrical design. This folder is the full R4G candidate. Its silkscreen and title blocks identify the revision. The [R4 fit witness](../witness/R4-Witness-HOLD.kicad_pcb) is a separate geometry study.

![KiCad rendering of the revised guard on the full board](review/guard.png)

## Electrical changes

### Two decisions for both outputs

U108 retains the original seven-input decision. U118 repeats that logic on a separate package with its own intermediate and final nets. The two sections of U109 now clear separately. U119 and U120 each qualify their local latch output against their own decision. U110 and U111 each require both qualified results. Existing R124 and R125 feed the same external command paths. R147 biases READY_B low. R148–R151 add two local pull-downs at each final gate. C125–C127 bypass the three new ICs.

| Function | First path | Second path |
| --- | --- | --- |
| Four observed inputs | U108 → SENSE_OK | U118 → SENSE_B_OK |
| Rail, external and stop inputs | U108 → READY | U118 → READY_B |
| Asynchronous clear | U109 pin 1 | U109 pin 13 |
| Local qualification | U119 → QUAL_A | U120 → QUAL_B |
| Final output | U110 → BUF0 from both qualifiers | U111 → BUF1 from both qualifiers |

The [Boolean replay](review/guard-faults.csv) checks settled logic with valid supplies. All 2,048 ideal transitions passed. There are seven controls and 238 individual forced-low or forced-high challenges. The local subset covers eight internal nodes, seven demands and both forced levels. No output stayed high during those 112 demands or on restoration with no new edge. A forced-high READY formerly left both outputs high on seven of seven demands. It does so on zero of seven in R4G.

**Residual failures are material.** Among the same 77 stuck-high comparisons, simultaneous high outputs fell from 18 to 7. The seven remaining cases correspond to a shared observation stuck high when that observation is the demanded trip. The 14 single-buffer residuals remain. A single high output can still command a hazardous function. U107, U109, ARM, power, returns and upstream observations remain common. Package faults, shorts between signals, transients, partial power, propagation delay, asynchronous clear recovery and real contact release need separate analysis. U8 permission, U203 logic and the pilot command do not prove that a physical disconnect opened. No independent protection claim follows.

The design uses the published pinouts and logic of the [SN74HC21](https://www.ti.com/lit/ds/symlink/sn74hc21.pdf), [SN74AHC74](https://www.ti.com/lit/ds/symlink/sn74ahc74.pdf) and [SN74LVC1G08](https://www.ti.com/lit/ds/symlink/sn74lvc1g08.pdf). The [trace changes](review/trace-changes.csv) are local. Five existing numbered pins changed nets. All 381 previous footprint locations remain unchanged. The revision adds 11 placements, removes 36 obsolete track or via items, and adds 128 segments and 34 vias. The four new signal names inherit the VHOT clearance comparisons.

### Supply, startup and identification

The old static T321 screen extends below the [TPS3809I50](https://www.ti.com/lit/ds/symlink/tps3809.pdf) maximum 4.65 V falling threshold. A 4.71 V comparison adds 60 mV **typical** hysteresis. This is a screening value. It cannot establish a guaranteed release level. The [AHC74](https://www.ti.com/lit/ds/symlink/sn74ahc74.pdf) recommended upper supply value is 5.5 V.

| T321 case | Minimum | Maximum |
| --- | ---: | ---: |
| R4, 68 kΩ and 15 kΩ, 1% | 4.621 V | 5.416 V |
| Same values at 0.1% | 4.702 V | 5.331 V |
| R4G, 68 kΩ and 14.7 kΩ, 0.1% | 4.795 V | 5.426 V |
| R4G with additional opposing 25 ppm/K shifts over 75 K | 4.777 V | 5.444 V |

The [128 cases](review/VHOT-corners.csv) use the inherited static equation with 16:1:4 turns, independent resistor endpoints, two input voltages, 0.35–0.85 V diode drops and the [UCC28704](https://www.ti.com/lit/ds/symlink/ucc28704.pdf) 4.02–4.10 V no-load regulation range. R326 and R327 now specify [RT0805BRD0768KL](https://www.digikey.com/en/products/detail/yageo/RT0805BRD0768KL/1076014) and [RT0805BRD0714K7L](https://www.digikey.com/en/products/detail/yageo/RT0805BRD0714K7L/1075606). The first-order minimum line-sense proxy including drift is 417 µA versus the published 265 µA maximum run threshold. Only 56 mV remains at the upper supply comparison including drift. Characterize startup, load changes, ripple, controller setpoint error under load, thermal behavior and all VHOT consumers before disposition. The 5V2 marking is nominal. R367 takes the previous [22 kΩ quote proposal](../PURCHASE.md) as a candidate default. The T361 dynamic checks remain open.

R205 changes from 10 kΩ to 1 kΩ on the existing GPIO16 request line. The [bias sensitivity](review/request-bias.csv) assumes a hypothetical injected current plus a 10 µA input allowance. At 100 µA injected, the 1% high resistor endpoint gives 0.111 V instead of 1.111 V. The [ISO6740](https://www.ti.com/lit/ds/symlink/iso6740.pdf) low-level comparison is 0.3 times its input supply, or 0.99 V at nominal 3.3 V. Input current is specified at the rail. This linear comparison cannot bound real pad behavior. High-state loading increases from 0.33 to 3.3 mA nominal. Verify output drive, power sequencing and the supplied lot. [Raspberry Pi reports that A4 fixes the A2 pad leakage erratum](https://www.raspberrypi.com/news/rp2350-a4-rp2354-and-a-new-hacking-challenge/). Request stepping evidence for U4.

The [controller map](review/controller-map.csv) identifies the five command observations, active-low test input and J8 ADC paths. The [host observer](../source/guard_host.py) checks 64 startup masks and [14 fault sequences](review/host-faults.csv). Missing, stale or nonconsecutive observations latch a diagnostic failure. A valid acknowledgement and release return only to observation. Rail, channel validity and configuration status are external test inputs. The host has no output driver or firmware interface. It provides no physical fault detection or timing guarantee.

## Why the converter remains on hold

The new [interruption ledger](review/interruption.csv) starts with no source. It integrates each linear segment until the filter current reaches zero, then excludes that branch while the bank stays positive. If the bank reaches zero first, the run ends there. Each run ends at the first reversal or 4 ms. Only complete 130 kHz cycles count toward the 300 W comparison. Losses include both sense chains as ideal DC paths, the two bleeders, lead resistance and winding resistance. The [independent analytic solution](../source/energy.py) agreed on 108 zero-current R4G controls. Numerical energy balance is checked to 0.1 nJ before rounding.

The [12 groups](review/interruption-summary.csv) cover 108 unique resistive input combinations each. Source voltage and delay have no effect once the source is absent. The preload assumption uses the initial current corresponding to 230 W in the modeled resistance. The initial states are stress assumptions. Reachability on actual equipment is unknown.

| Stored-energy case | Complete-cycle peak | Above 300 W |
| --- | ---: | ---: |
| R4G, both initial currents zero | 700.09 W | 18 / 108 |
| R4G, 3 A initial L1 current and preloaded load | 826.22 W | 28 / 108 |
| Paired model, both initial currents zero | 245.23 W | 0 / 108 |
| Paired model, 3 A initial L1 current and preloaded load | 408.71 W | 16 / 108 |

The [paired study](../BANK-STUDY.md) remains simulation-only. Reversal is an unresolved event even where the complete cycles remain below 300 W. This test does not predict clamp stress, arcing, physical interruption, actual plasma or stored-energy removal. The next electrical decision is an independently reviewed energy containment and shutdown design against a defined load. Keep [#39](https://github.com/jonahsaunders/planar-studio/issues/39), [#40](https://github.com/jonahsaunders/planar-studio/issues/40) and [#41](https://github.com/jonahsaunders/planar-studio/issues/41) open.

## Manufacturing and purchasing

- [ERC](review/erc.json), [saved DRC](review/drc.json) and [refilled DRC](review/drc-refill.json) have no findings, ignored checks or parity failures. The [summary](review/summary.json) includes revision hashes. These checks do not certify insulation or suitability for use.
- The CAD comparison matched 1,800 IPC-D-356 records by ref, pad, net, feature type and coordinate. [199 named nets](review/bare-board-access.csv) each have at least two different land centers. These are candidate bare-board test pairs. Tool access, probe fixture, limits and acceptance are unverified. The [inhibit inspection form](review/inhibit-inspection.csv) covers all 14 DNP pad locations.
- The temporary plot check counted [858 plated holes, including 722 vias, and three nonplated holes](review/drills.csv). Review the [nine U4 fill coordinates](review/selective-fill.csv) separately from **174 ordinary 0.30 mm vias**. The previous R4 had 176. Confirm the [67 mask webs](review/mask-limit.csv), J3 alignment and all 15 cutouts. The earlier mechanical gauge does not test the new component bodies, loads or retention.
- RFQ-HOLD and default front paste both have 905 openings. For the ten-position FIT-HOLD variant the native export wrongly retains all 905. The temporary selective comparison retains 126 and excludes **779**. Reject the unfiltered fit stencil. No CAM release is supplied.
- [301 SMT placements](review/R4G-placement-review.csv) were checked with the KiStack converter. Y is measured up from the lower left. Inhibit and fill tables measure Y down from the top. Confirm actual machine centroids, reel rotations and all polarities.
- The [GitHubPartFinder input](review/R4G-partfinder-HOLD.csv) has 96 RFQ groups and 1,665 items for five boards, counting core halves separately. The [14 priority queries](review/priority-queries.csv) cover 11 previously unresolved or short groups, two precision resistors and U4 lot identification. D1 and D2 retain the specified ES2J maker with the conflicting TDD listing removed. All codes and quantities need reconfirmation. No purchase or approved substitute is implied.
- The [five-board response form](review/vendor-response.csv) has 107 open lines including separate services. Use a copy with the R4G checker. The previous R4 budget is historical and excludes these changes. No supplier was contacted.

See [reproduction and tests](../source/README.md). The [overall evidence register](../READINESS.md) still applies.
