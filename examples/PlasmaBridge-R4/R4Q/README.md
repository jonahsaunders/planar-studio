# PlasmaBridge R4Q · Engineering hold

**Do not fabricate, assemble, connect, program or power this revision.** The board now has a passive discharge path downstream of the interruption gap. It still lacks an independent hardware interrupter and a qualified reactor system. Leave J123 and J124 unterminated. Keep J7, R31–R34, R201 and R211 empty.

[Project](PlasmaBridge_R4Q.kicad_pro) · [Schematic](PlasmaBridge_R4Q.kicad_sch) · [PCB](PlasmaBridge_R4Q.kicad_pcb) · [Backplane](.backplane.json) · [Native checks](review/summary.json) · [Reproduction](../source/README.md#r4q-checks)

Open this **R4Q** folder in KiStack Backplane after extracting the whole archive. The parent selects an older design. KiCad 10 also opens the project directly. The offline review uses KiStack's position converter. It does not validate the live Backplane hub.

![Native KiCad render showing R159 through R161 between D207 and D208. Grey pads show the resistor lands.](review/output.png)

## Circuit changes and results

R159–R161 each connect LOAD_P to SEC_GND. Each has a separate copper route to both shared nets. Their parallel resistance is 110 kΩ, or 165 kΩ with one open. D207 and D208 moved to clear the added lands. The original rules, storage bank, five planar locations, all earlier pin assignments and seven assembly inhibits remain. J6 shares the secondary return. The open positive path supplies no galvanic isolation.

The [Ohmite HVC series](https://www.ohmite.com/hvc-series/) is the same family as R41–R46. Under the modeled resistor tolerance and temperature shift the largest DC estimate at 325 V is 0.325 W per new resistor. The catalog rating alone cannot establish mounted temperature, repetitive pulse capability, insulation, working voltage or failure mode. All three branches share a load connection and return. A shorted resistor creates a load fault. A broken conductor can isolate stored charge on the other side.

### #39 · Power and interruption

**[Transfer limiter experiment](transfer/README.md).** With an external limiter already inserted, all 234 prior power violations clear at both break delays in simulation, including with one bypass stuck conducting. If both conduct, all 234 return. The hardware is absent. The table below preserves the original comparison.

The [ngspice comparison](review/power-summary.csv) retains [every original row](review/power-window.csv). A stuck command from the first sample removes dependence on the requested command delay. The solver evaluates 216 unique electrical states per condition and maps them back to the 648 source identities. It samples the first seven cycles of a 60 µs transient. Both time assumptions for the break are measured from the model detector. The source cutoff and bank shunts have a 4 µs modeled delay.

| Preload | Load break | Over 300 W in complete post-fault windows | Over 300 W including prehistory | Worst including prehistory |
| ---: | ---: | ---: | ---: | ---: |
| 300 W | 1 µs | 0/648 | 234/648 | 301.21 W |
| 300 W | 4 µs | 144/648 | 234/648 | 317.18 W |
| 290 W | 1 µs | 0/648 | 0/648 | 291.23 W |
| 280 W | 4 µs | 6/648 | 6/648 | 300.30 W |
| 230 W | 4 µs | 0/648 | 0/648 | 263.28 W |

**Why the verdict changed.** The earlier 1 µs comparison began its averaging windows at the fault. A cycle that begins before the fault can include a rise in power without enough subsequent decay to compensate. The new sensitivity assumes one cycle of constant pre-fault dissipation. It does not show that a working protection system would permit that history. The 300 W limit remains unchanged. No tested row has been excluded and none of the lower preloads is an authorized operating envelope.

### #40 and #41 · Discharge, load behavior and shutdown

[Isolated RC cases](review/isolated.csv) cross-check the passive circuit against exponential decay. With one branch open and 2.5 nF at the board land, the worst calculated residual at 4 ms is 0.023 V. At 10 nF even all three branches can leave 9 V. These are sensitivity values for an isolated, initially charged capacitor.

The [252 stop cases](review/stop.csv) put the resistors at the actual board land, before the modeled external series inductance. The six imposed histories are open, flash, conduction, extinction, restrike and short. An 80 µs forced stop backs up the detector. All comparisons assume external load interruption, bank discharge and a remote absorber. The table counts violations of 0.1 V or 0.01 A in the last 100 µs of a 4 ms record. The numerical screens have no touch-safety meaning.

| Comparison | Failed stops | Largest remaining series current |
| --- | ---: | ---: |
| R4N control without a remote discharge | 36/36 | 0.411 A |
| R4Q board bleed | 6/36 | 0.411 A |
| R4Q with one resistor open | 6/36 | 0.411 A |
| R4Q with only one resistor left | 21/36 | 0.411 A |
| R4Q with additional simulated series damping | 0/36 | Below numerical resolution |

All six remaining current failures involve a short. The [open example](review/open.cir) and [short example](review/short.cir) illustrate hypothetical equipment. The latter includes the external terminal drain and series damping. This PCB cannot interrupt the current on its own. The [previous load study](../R4N/README.md) explains the assumed load law. A capacitor and imposed current law cannot establish a real strike, sustain, pressure boundary or safe home experiment. There is no approved chamber, completed external T2 assembly, calibrated load envelope or facility review.

### #42 · Magnetics and rails

[3,072 auxiliary cases](review/aux-corners.csv) independently vary the resistor and current-sense endpoints and VS input bias. The [UCC28704 data](https://www.ti.com/lit/ds/symlink/ucc28704.pdf) give the 4.02–4.10 V reference range. With the inherited 0.35–0.85 V rectifier assumption, 512 of 1,024 T321 cases miss the 5.2 V ±5% comparison. Even an ideal divider needs a top-to-bottom ratio at least 4.7612 at one extreme and at most 4.6683 at the other. A divider change alone cannot cover both. T341 and T361 meet the static screen. Startup, load steps, temperature and common-return failure need measurements. The ±5% screen is a study target.

The [inverse gap calculation](review/gap-bounds.csv) uses the [TDK ELP 43 data](https://www.tdk-electronics.tdk.com/inf/80/db/fer/elp_43_10_28.pdf) and the [inherited geometry](../magnetics/README.md). Reducing the modeled compressed spacer spread from ±10% to ±5% brings all three auxiliary calculations within 270–330 µH. This is a supplier capability question. Fringing, aging and clamping are unqualified. L1 AC loss and restraint, T1 isolation and T2 secondary construction remain open.

### #43 · Controls

The [freestanding C monitor](../source/r4q_inhibit.c) has no output driver. Both host builds match on [577 vectors](review/controller-vectors.csv), including all pairs of missing diagnostics, invalid command combinations, supervisor silence, residual voltage on either side of a cable, disagreement and reset sequencing. The history encodes latched, acknowledged and inhibited as 0, 1 and 2. Timebase or source identity failures invalidate the acquisition session. Other faults need two clean frames, a separate reset edge and release. Reset never arms anything.

[Diagnostic bit order](review/diagnostic-bits.csv) · [44 external pins](review/interfaces.csv) · [U4 contract](review/controller-io.csv) · [Harness cases](review/wiring.csv) · [Host replay](review/host.json)

Two compiler optimization levels provide regression coverage only. There is no approved RP2350A firmware, target timing, boot verification or independent review. No target image is supplied. Keep the prior inhibited configuration as the rollback baseline.

### #44 · Manufacturing

KiCad 10.0.8 found zero reported violations in [ERC](review/erc.json), [DRC](review/drc.json) and [refill with parity](review/drc-refill.json). The checks matched 1,074 schematic pins, 1,834 IPC-D-356 records and [308 SMT placements](review/R4Q-placement-review.csv). Temporary CAM checks cover the five windings, outline, drills and mask. Independent manufacturer acceptance is outstanding.

The full-board FIT-HOLD paste export still has **919 apertures**. Reject it for fit work. The [separate isolated project](fit/R4Q-Fit-Only-HOLD.kicad_pro) contains no routed tracks or zones and matched only the intended 126 front apertures. It also remains on hold. The [factory questions](review/factory-review.csv) include the 60 fine U4 perimeter lands and nine selective fill-and-cap holes.

[Exact part groups](review/R4Q-partfinder-HOLD.csv) · [Archived supply comparison](review/volume.csv) · [Quote form](review/tier-inquiry.csv) · [Quote status](review/quote-status.csv)

For five boards the 1,735 component units include individual core halves. The historical observations cover 83 groups, show shortages for three and leave 16 unknown. None of the 113 quote lines per tier has an accepted current price. A zero priced subtotal means no submitted quotes.

### #45 · Independent evidence

The [blank record](review/protocol-template.json) binds the CAD and BOM hashes. Each attempt needs a corresponding shutdown capture, including failed attempts and controls. The [checker](../source/r4q_shutdown.py) compares timebases, a full pre-trip period, forward power, independently recorded voltages, the two current paths, opening confirmations, latching and residuals. It rejects missing or repeated traces. It cannot authenticate instruments or grant release. See [evidence usage](../source/README.md#r4q-checks). No as-built inspection, laboratory record, independent sign-off or sustained plasma demonstration was available.
