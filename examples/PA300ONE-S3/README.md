# PA300ONE · S3

**Engineering hold · 16 December 2026**  
Do not order, fabricate, energize, apply mains or connect a chamber. No prototype or plasma was tested. The largest unresolved risk is T2's unqualified insulated secondary and its behavior with a real load, including fault interruption.

[KiCad project](PA300ONE_S3.kicad_pro) · [Schematic](PA300ONE_S3.kicad_sch) · [PCB](PA300ONE_S3.kicad_pcb) · [PDF review](review/schematic.pdf) · [Test matrix](REQUIREMENTS.md) · [Build and checks](VERIFY.md)

![S3 with three independent auxiliary cells at lower right](review/angle.jpg)

| Decision | S2 | S3 | Assessment |
|---|---:|---:|---|
| Finished rectangle | 484 × 410 mm | 390 × 350 mm | 136,500 mm², down 31.21%. Under the 148,830 mm² cap. |
| TRACO modules | 3 | 0 | Three onboard flybacks, 20 W allocated to each. Regulation and insulation untested. |
| Five-card recurring estimate per card | $893.27 | $737.69 | $155.57 projected saving using unrounded values. Includes assumed custom magnetics. No quote. |
| Auxiliary installed estimate | $193.72 | $80.62 | $5.62 over the working budget. Winding and assembly quotes can change this materially. |
| Three priority routes without either inner reference | 49.94 mm | 20.49 mm | 59.0% lower. All remaining spans coincide with pad or via clearances. The target below 10 mm remains open. |
| U201 through R206 to C204 | 307.03 mm | 200.01 mm | No signal vias. All samples have inner ground fill. |
| Research comparison | Simulation only | Simulation only | 6 kV and sustained 300 W remain unverified. |

## What changed

The bridge, USB-C controller and planar T1 stay in place. The rectifier block turns 90° and the choke and bank move below it. The guard shifts toward the center. The T2 pulse cell rotates 180° into the lower left. The three new converters share the PRI_GND output reference. Their protected feeds remain distinct. J12 stays on AUX_RET.

[Auxiliary design and cost](POWER.md) · [Routing and assembly](LAYOUT.md) · [Equipment](equipment.csv) · [Engineering baseline](BASELINE.md) · [S2](../PA300ONE-S2/)

The [pin ledger](review/pin-change.csv) retains **829 of 829 non-module pin assignments**. Removing PS1–PS3 retired 18 pins. The 57 new parts add 141 assignments, giving 970 across 363 footprints. Functional equivalence under load and faults remains open.

![Four copper plots from the component side](review/layers/stack.png)

## Evidence

KiCad 10.0.6 reports zero [ERC messages](review/erc.rpt), [DRC violations, unconnected pads or parity errors](review/drc.rpt), with no ignored checks. The [CAM comparison](cam.json) reconciled seven profile loops, 849 plated holes, two unplated holes and 775 front paste flashes. The [guard audit](review/checks.json) covers 182 fence vias, six sidewall spans, 131,072 guard states and 45 open-contact plus short cases. The [regression](review/regression.json) rejected 15 deliberate faults. The [host supervisor](control/controller.json) exercised 108 injected faults.

**J7, R31–R34, R201 and R211 remain omitted.** The [inhibited control](simulation/as_drawn.cir) predicts 0 V at an initially discharged terminal. Active models assume absent parts and a hypothetical insulated winding. No validated closed-loop firmware or physical disconnect is present. The [requirements table](REQUIREMENTS.md) separates reported research results, simulations and missing measurements.

| Subject | Review files |
|---|---|
| Mechanical | [Top](review/top.jpg) · [Bottom](review/bottom.jpg) · [Angled](review/angle.jpg) · [Edge spans](edge-map.csv) |
| Copper | [Front](review/layers/L1-F_Cu.svg) · [Inner 1](review/layers/L2-In1_Cu.svg) · [Inner 2](review/layers/L3-In2_Cu.svg) · [Back](review/layers/L4-B_Cu.svg) |
| Assembly hold | [Population](review/population.csv) · [BOM](review/BOM-HOLD.csv) · [CPL](review/CPL-HOLD.csv) · [CAM for inspection only](review/CAM-HOLD.zip) |
| Sources | [Board generator](tools/build.py) · [Converters](tools/aux.py) · [Magnetics](magnetics/audit.py) · [Simulations](simulation/) · [Inhibited firmware and host tests](control/) |

The repository [MIT notice](../../LICENSE) and [KiStack notice](tools/KiStack-MIT.txt) apply to their respective sources. Inherited and vendor models and stock KiCad libraries retain their own terms. Redistribution review of those assets and any separate hardware license decision remain open. No NASA endorsement, flight qualification or inherited maturity is asserted.
