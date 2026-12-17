# PlasmaBridge R4D · Damped output bank

**Earlier revision · damped bank.** Use [R4M](../R4M/README.md) for the current project, manufacturing review and sourcing quantities. Keep the records below with R4D. All revisions remain on hold.

**Engineering hold. Do not order, fabricate, assemble, program or energize.** Keep J7, R31–R34, R201 and R211 empty. No mains connection. There is no approved reactor, validated controller, qualified interruption system, physical sample or manufacturer acceptance.

[Interactive review](review/index.html) · [KiCad project](PlasmaBridge_R4D.kicad_pro) · [Schematic](PlasmaBridge_R4D.kicad_sch) · [Board](PlasmaBridge_R4D.kicad_pcb) · [Local STEP check](review/R4D-bank-HOLD.step) · [Inspection form](review/bank-inspection.csv) · [Inquiry](review/vendor-response.csv)

Open **R4D** as the working directory for [Backplane](.backplane.json). Keep its sibling projects and parent libraries together. R4D is a separate comparison against [R4S](../R4S/README.md) on the existing 390 × 370 mm, four-layer, 2 mm board. R4S remains available. The R4D price, capacitor bank, CAM and quote scope differ from all earlier versions.

![KiCad model of the split bank and its new through-hole parts](review/bank.png)

## Change for [#39](https://github.com/jonahsaunders/planar-studio/issues/39)

The earlier output held 198 mJ at 300 V in two parallel 2.2 µF capacitors. R4D holds **54.9 mJ** when both nodes are at 300 V, a 72.3% reduction. The [Renco L1](../L1/README.md) and T2 geometry remain unchanged. No extra off-board inductance is assumed. C35 charges through D206. As OUT_P falls below BANK_D, the diode blocks and three parallel resistors dissipate part of the returning energy. The DC equivalent of R156–R158 is 73.33 Ω. With no current in the damping branch, the two nodes can still sit at the same hazardous voltage.

| Position | Candidate component | Review intent |
| --- | --- | --- |
| C36 | [TDK B32672P6224J000](https://product.tdk.com/en/search/capacitor/film/snubbering_pfc/info?part_no=B32672P6224J000), 220 nF | Directly across OUT_P and SEC_GND |
| C35 | [TDK B32672P6105J000](https://product.tdk.com/en/search/capacitor/film/snubbering_pfc/info?part_no=B32672P6105J000), 1 µF | Across BANK_D and SEC_GND |
| R156–R158 | [Vishay PR01000102200FA100](https://www.vishay.com/docs/28729/pr010203.pdf), 220 Ω each | Three parallel dissipation paths. Pulse and mounted thermal review required |
| D206 | [Vishay UF5408-E3/54](https://www.vishay.com/docs/88756/uf5400.pdf) | Anode on OUT_P, cathode on BANK_D. Pin 1 carries a K mark |
| R41–R43, R44–R46 | Existing 330 kΩ strings | One 990 kΩ chain on each node. R44.1 moved to BANK_D |
| D8 | Existing 30KPA350A | Moved 2 mm. The simulated forward clamp is illustrative |

All four new component positions are through-hole. R4D replaces the capacitor footprints and retains 393 other footprint positions. The [trace comparison](review/route-delta.csv) records seven removals and 22 new segments. The existing R4S clearance comparisons for OUT_P now also apply to BANK_D. Confirm the copper paths, insulation and actual waveforms independently.

**No physical isolation is provided by this network.** A short across the resistor group or D206 reconnects both capacitors directly. Loss of all three resistors cannot remove C35's dedicated bleeder, but loss of the corresponding bleeder as well can trap energy. Even with both bleeders intact, the simplified isolated resistor model gives about 62 V on both nodes one second after a 325 V initial condition. The [32 discharge cases](review/bleeder-faults.csv) omit sense loads, diode conduction, external sources and magnetic energy. They are a connectivity and decay comparison only. They establish no safe time or touch threshold.

## Model results

The [21 scenarios](review/transfer-summary.csv) retain the original 648 input combinations each. R4S and R4D use the same solver here. Both historical command and passive comparisons are preserved in the parent. Keep the 300 W and 325 V gates unchanged.

| Four-millisecond screen | Worst cycle average | Above 300 W | Above 325 V | Below zero | Settled |
| --- | ---: | ---: | ---: | ---: | ---: |
| R4S nominal | 700.92 W | 112 | 0 | 76 | 536 |
| R4D nominal | 269.21 W | 0 | 0 | 0 | 648 |
| R4S command off | 700.09 W | 108 | 0 | 216 | 0 |
| R4D command off | 237.57 W | 0 | 0 | 252 | 0 |
| R4D command off, L1 at 3 A | 284.14 W | 0 | 0 | 252 | 0 |
| R4D command off, both inductors preloaded | 402.32 W | 96 | 0 | 252 | 0 |
| R4D D206 or resistor short | 376.47 W | 40 | 0 | 40 | 608 |
| R4D C35 open | 281.81 W | 0 | 197 | 243 | 343 |
| R4D persistent command | Outside model validity | 648 | 648 | 0 | 0 |

Settling measures the last 65 cycles within ±5% of the inherited 230 W target with no modeled trip. It applies to driven cases. It is not an acceptance test for shutdown. **The new switch-off model increases the number of negative-voltage flags from 216 to 252.** Negative voltages indicate entry into the assumed forward-clamp region or reversal. Verify actual D8 current, commutation and ringing. In the delayed-removal scenario 630 rows exceeded 300 W. With lost voltage feedback no case settled, even though the model retained ideal trip detection. No failure is removed from its denominator.

### Reproducible limits

- The [normal](review/normal-cases.csv), [zero-command](review/off-cases.csv) and [preloaded](review/preloaded-cases.csv) tables include both moving and aligned cycle averages, integrated energies and peak stresses. [Normal](review/normal-trace.csv), [off](review/off-trace.csv) and [preloaded](review/preloaded-trace.csv) traces use the highest aligned peak in each group. Their worst cases can differ. The [extremes](review/transfer-extremes.csv) index each metric separately. Do not add column maxima from different cases.
- Without drive, the input voltage and controller delay have no effect. The [unique-state comparison](review/interruption.csv) reduces the 648 rows to 108 distinct inputs for each preload. The 3 A filter and initial load current corresponding to 230 W leave 16 of 108 R4D cases above 300 W, down from 28 in R4S. These stress states have no verified physical probability. The [ngspice cross-check](review/passive-spice.csv) agreed on classification for 108 zero-current and 108 preloaded cases. The largest peak difference was 0.014 W. This checks numerical consistency under similar assumptions.
- The [64 endpoint combinations](review/corners.csv) vary both capacitors independently ±5%, combined resistance ±3%, L1 from 1.98 to 2.42 mH, T2 primary from 2.876 to 3.543 µH and D206 drop from 0.8 to 1.7 V. At 24 substeps per cycle, all 41,472 normal cases settled. The highest rolling cycle average was 281.82 W. The highest voltage was 309.59 V, only about 1.26 V below the earliest R4S static comparison. The [selected extrema](review/refined.csv) were rerun at 128 steps. The [resolution check](review/resolution.csv) retains differences between 32 and 128 steps. These endpoints cannot bound all possible component and load behavior.
- The [numerical solver](../source/damped_solver.cpp) balances L1 current, both capacitor voltages, load current, source work and losses by implicit midpoint integration. Its piecewise constraints represent a reverse-blocking source, constant-drop D206 and a −1 V forward clamp on D8. The 130 kHz controller is the prior averaged host model. The [configuration file](review/scenarios.csv) lists all numerical overrides. The 10 nF C36-open residual and 1 TΩ open resistor are proxies. The C35-open model lumps the remaining bleed resistance onto the bus. The R4S control uses a single combined 4.4 µF bank. The independent passive comparison with the earlier RLC solution is in [endpoints.json](review/endpoints.json).
- The [ngspice circuit](../source/damped_spice.py) uses finite clamp slopes and a low-drop source diode. It also replays the inherited injection study with R4D capacitors. All 42 nominal pin values stay within rails, but 25 reach the comparison threshold. At 0.2 pF direct coupling, two of 18 cases still cross a rail. See [78 rows](review/sense-replay.csv) and the [R4S guard limitations](../R4S/README.md). This check does not establish successful ignition or sustained transfer.

There is no field extraction, calibrated load, high-frequency switching, diode recovery, thermal, saturation, plasma or physical contact model. The forced-source peaks beyond the modeled limits do not predict actual hardware stress. No positive D8 avalanche, component destruction or supply foldback is represented in the averaged solver. The two prior hardware limits are comparisons, not guaranteed thresholds or authorized operating settings. A source disconnect, residual energy management, independent confirmation and restart lockout still need design and qualification.

## Assembly and parts

1. **Inspect both capacitor identities.** The [TDK family drawing](https://product.tdk.com/system/files/dam/doc/product/capacitor/film/mkp_mfp/data_sheet/20/20/db/fc_2009/mkp_b3267_p.pdf) gives 15 mm nominal pitch, ±0.4 mm, with 0.8 ±0.05 mm leads. The 1.50 mm nominal holes leave 0.125 mm radial allowance on a centered part after the full pitch offset and maximum lead diameter, before plating and manufacturing tolerances. The board marks 1u and 220n. The [misload study](review/misloads.csv) finds 36 over-power cases with the parts exchanged and 81 overvoltage cases when both are 220 nF.
2. **Confirm pulse suitability.** Each 1 W PR01 dissipates up to 6.45 mJ in the highest-energy nominal 4 ms run under equal sharing, equivalent to 1.61 W averaged over that window. Peak modeled dissipation reaches 77.62 W per part. The [resistor waveform](review/damping-trace.csv) and [part stress matrix](review/part-stress.csv) require disposition against the manufacturer's pulse curves, actual repetition, forming, cooling, unequal current sharing and adjacent heating. A catalog DC wattage or single-event energy cannot approve a duty cycle. D206 lead length and mounting differ from the datasheet thermal test geometry. Validate its forward and recovery losses, both film parts' ripple and voltage rise, and D8's transient envelope.
3. **Check nominal fit before tooling.** The [local STEP assembly](review/R4D-bank-HOLD.step) contains a cropped 82 × 104 mm slab, component bores and eight component envelopes including the existing L1 and D8. The [28 body pairs](review/body-gaps.csv) have a minimum 1.0 mm separation. Two assumed opposing 0.25 mm shifts would leave 0.5 mm. Check [12 leads](review/lead-fit.csv) and tooling separately. Lead bends, wires, hardware, board supports, terminal access and other nearby packages are omitted or simplified. This geometry is not a board outline, drilling master or insulation check.
4. **Hold fabrication.** [ERC](review/erc.json), [saved DRC](review/drc.json) and [refilled DRC](review/drc-refill.json) have no findings, ignored checks or parity differences. The [audit](review/summary.json) matched 1,818 IPC-D-356 records and [202 named nets](review/bare-board-access.csv). Temporary exports check 868 plated holes including 724 vias, three nonplated holes, 15 cutouts, winding segments and all 305 top-side SMT positions. Confirm the nine [U4 fill locations](review/selective-fill.csv) separately, [67 mask webs](review/mask-limit.csv), stack and insulation with the fabricator. Native FIT-HOLD still includes 913 paste openings where the selective comparison needs 126. Reject that native stencil. No CAM release is included.
5. **Keep all seven inhibits.** The [bank inspection sheet](review/bank-inspection.csv) has eight checks for each of five hypothetical serial numbers. The [inhibit record](review/inhibit-inspection.csv) covers 14 pad locations. Both are blank pending physical evidence. Neither is an assembly instruction or authorization.

The [GitHubPartFinder input](review/R4D-partfinder-HOLD.csv) covers 336 active references, 101 manufacturer groups and 1,705 items for five boards, counting core halves separately. The [saved observations](review/coverage.json) cover 83 groups by count, with three short and fifteen unknown. [Nineteen priorities](review/priority-queries.csv) include the U4 lot review. The catalog references for [C36](https://www.lcsc.com/product-image/C3793636.html) and [D206](https://www.lcsc.com/product-image/C467001.html) identify candidates only. Nine groups still have no LCSC code. Require cut quantity, forming, lot traceability, minimums and separate setup allowances. The [112-line inquiry](review/vendor-response.csv) includes 11 services. All prices require fresh quotations. No parts were ordered or reserved.

[Reproduction](../source/README.md#r4d-output-bank) · [Release evidence still required](../READINESS.md) · [Earlier board](../R4S/README.md)
