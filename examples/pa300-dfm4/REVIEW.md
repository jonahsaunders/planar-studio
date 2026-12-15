# PA300 DFM4 verification record

**ENGINEERING HOLD** · All results are from CAD, analysis or simulation. There is no inspected board, verified plasma load, qualified independent power interruption or supplier acceptance. Leave J7 and R31–R34 unpopulated. No ordering, assembly, programming or energization.

[Project](README.md) · [Fabrication drawing](evidence/PA300-DFM4-FAB.pdf) · [Circuit drawing](evidence/PA300-DFM4.pdf) · [Original power-stage failures](../pa300-c3-dfm3/VALIDATION.md)

## What the routing changes cover

The [CAD check](scripts/check.py) exports both netlists and compares all pin assignments. Of the previous 372 assignments, only J4.3 moves. The 11 additional pins belong to U8, R49, R50 and C37. The trace and via comparison limits changes to the two local routing areas. No bridge, transformer, rectifier or filter trace was rerouted. The converter therefore retains the earlier power-stage limitations. Refill copper before checking either layout.

| Check | DFM4 result |
| --- | --- |
| [ERC](evidence/erc.rpt) and [DRC with parity](evidence/drc.rpt) | Zero violations, warnings, ignored categories, unattached pads or parity errors |
| [Population](evidence/population.csv) | 137 footprints. 86 SMT and 20 through-hole candidates on [42 BOM lines](evidence/bom.csv). Five open positions, eight probe pads, three fiducials, eight mounts, two magnetics and five harness positions |
| Temporary CAM exports | Four copper layers, two masks, top silk and four closed profile loops. 265 vias and 77 component drills. 342 round plated hits in total, zero slots and zero NPTH hits |
| Paste | 313 top flashes compared by reference, position and multiplicity. J3 has 11. U4 has 60 perimeter and four central windows. No bottom paste or paste at the five open positions |
| Mechanical and legend | 121 modeled parts including DNP positions, 7,260 axis-aligned box pairs, 0.45 mm minimum gap at C16–C17. 140 top labels checked against each other, bodies and graphics. [J3 to C12](evidence/j3-gaps.csv) is 2.652 mm |
| Stack target | 484 × 160 mm, four 70 µm finished copper layers, 0.24 / 1.24 / 0.24 mm FR-4 dielectrics, nominal 2.00 mm, ENIG, black mask and white top legend |

### Assembly exceptions

- **USB.** The [Molex drawing](https://www.molex.com/content/dam/molex/molex-dot-com/products/automated/en-us/salesdrawingpdf/473/47346/473460001_sd.pdf) is the source for candidate 47346-0001. The project uses the KiCad 10 flanged model, pin 6 for the shield, 0.15 mm legend strokes and a 0.015 mm Z correction to the 3D model only. The most inboard model vertex below the 1.98 mm seating datum is 0.759 mm outside the board. Confirm the current supplier drawing, stencil shape, connector retention, enclosure opening, cable access and differential impedance. A model vertex check cannot establish fit under tolerance or insertion load.
- **Diodes.** [Taiwan Semiconductor ES2 series, page 5](https://services.taiwansemi.com/storage/resources/datasheet/ES2A%20SERIES_L2102.pdf) gives the SMB land dimensions. The 1.80 mm gap and 6.80 mm span agree with D1/D2. Verify cathode orientation, tape suffix, reverse recovery, surge, temperature and the actual package. The model is generic.
- **U4.** The 0.20 × 0.875 mm perimeter lands at 0.40 mm pitch need a written exception or a qualified process against [published fabrication limits](https://jlcpcb.com/capabilities/Capabilities). Widening to 0.25 would reduce the adjacent 0.20 mm gap to 0.15 mm. Confirm 57.39% nominal centre aperture coverage, registration, solder void limits and X-ray. Identify the [nine pad 61 component drills](evidence/u4-fill-review.csv) by position for epoxy fill, planarization and copper caps. Keep the other 66 vias of the same diameter separate.
- **Panel and assembly.** Require a signed layer stack, finish and thickness tolerances, same-net etch review, panel support, flatness, three unplated T1 openings and six selective plated sections. Verify the two chassis rails separately. The placement table lists footprint origins in millimetres from the lower-left datum, positive Y up, with KiCad angles. Confirm actual pickup points, feeder rotation, solder profiles, lead forming, insulated mounts, heatsinks and external hardware. The [earlier sourcing exceptions](../pa300-c3-dfm3/manufacturing/CAM-REVIEW.md#separately-sourced-parts) still need disposition for unchanged parts. Reject prior artwork and supplier mappings for changed parts.

## Local enable and cable loss

[Receiver calculations](scripts/receiver.py) read both KiCad netlists. At U8, pin 1 is NC, 2 is EXT_EN, 3 is PRI_GND, 4 is PERMIT and 5 is VHOT. J4.3 requests enable. Only the local buffer drives U1.4, U2.4 and U3.10. The external G1 net called PERMIT ends on the request side of U8. There is no direct drive connection across the buffer.

| Screen | Model and results |
| --- | --- |
| [12 DC corners](evidence/receiver-dc.csv) | VHOT 4.75–5.25 V, 0/5 Ω extra series resistance, 0/100 mV reference error, 1% resistor corners. Previously −87.8 mV. Now +293.0 mV at U8 and +113.5 mV locally. Minimum low margins +860 and +650 mV respectively |
| [28 passive decays](evidence/receiver-release.csv) | With 50–1,000 pF and up to one pull-down open, the input fell below 1.51 V in at most 1.261 µs. The high-impedance local output fell below 1.20 V in at most 0.784 µs. Analytic and ngspice crossings agreed within 0.1 ns |
| [102 pilot cases](evidence/cable.csv) | Six starting points, eight contact phases, 1 nF pilot load, 3.5 and 6 µs assumed delays, plus six finer repeats. With current sensing stuck high and a responding stop path, peak 318.69 V, peak choke 3.04 A and worst elapsed time 6.83 µs |
| Fault controls | All six ignored pilot requests left residual drive. Voltage alone failed to detect two low-voltage disconnections. With the voltage trip ignored, the two longer 375 Ω runs reached 350.26 and 350.72 V |

[U8 data](https://www.ti.com/lit/ds/symlink/sn74lvc1g17.pdf), [G1 output](https://www.ti.com/lit/ds/symlink/sn74lvc1g08.pdf), [drivers](https://www.ti.com/lit/ds/symlink/ucc27714.pdf) and [isolator](https://www.ti.com/lit/ds/symlink/iso6740.pdf) inform the screen. It assumes 3.8 V high and 0.55 V low driver bounds, a 3.33 V rising and 1.51 V falling input bound, a 0.7 × VHOT local high requirement and 1 Ω local routing allowance. Qualify the small local margin over temperature, supply, return noise and switching transients. Passive cases assume an open cable or a high-impedance buffer with leakage. They exclude partial rail collapse, backfeeding, a break between an IC pin and both pulls, and a stuck-high output. A powered U8 can defeat a stop if it fails high.

The [cable test](scripts/cable_response.py) reuses the G1 switched deck. The pilot contact, trip latch and actuator delays are assumptions. Pilot runs cover 14 periods including prehistory. Voltage-only runs start disconnected and cover 180 periods. Their peaks are not matched timing comparisons. No pilot assembly, independent interrupter or verified timing chain exists on this board.

## Why the power stage remains blocked

The bank remains hard-wired to J5/J6. [Previous source-only isolation](../pa300-c3-dfm3/VALIDATION.md) left 320 of 384 steps above 300 W. A second constraint comes from magnetic energy in the head itself.

Consider a 34 Ω load at 300 W stepping to 375 Ω at a period boundary. In the assumed series model the initial current is 2.97 A. With 1.875 mH and 0.5 Ω winding resistance, even an instantaneous clamp to zero terminal volts gives a first-cycle average of **1,024.63 W** in the changed resistance. For a nonnegative terminal voltage the current cannot decay faster than this exponential. With T = 1/130,000 s and z = 375.5 T / 0.001875, the lower bound is 375 × (300 / 34) × (1 − exp(−2z)) / (2z). The corresponding necessary starting limit is 87.84 W for this one transition. It is not a safe operating rating. A real head trace and a defined power measurement window are needed to establish which transitions apply.

### Separate model of a possible load disconnect

**None of the following components is fitted on DFM4.** The [averaged study](scripts/limiter.py) separates the 4.18–4.62 µF bank from a 47 nF terminal capacitor, with idealized series interruption, feed inductance, freewheel paths and a switched load-side discharge. It starts in equilibrium. It omits startup, switching ripple, feedback stability, arcing, parasitic coupling, switch safe operating area and thermal limits.

There are 192 unchanged loads, 384 one-way steps and 2,688 reversals per scenario. Inputs span 115/125 V, 1.76/2.64 mH converter inductance, 1.125/1.875 mH head inductance and 34/300/375 Ω. Some tolerances share a sign. Each scenario uses 128 and 256 integration steps per period for 96 periods. Any violation at either resolution counts. Power is the modeled head resistance loss in each fixed period and every sliding period. Limits are 300 W, 340 V, 3 A head and strictly below 4 A choke.

The assumed starting current is the minimum of 1.03 A, sqrt(270 W / R) and 310 V / (R + 0.62 Ω), with ±1% error. This yields 35.35–36.80 W at 34 Ω, 264.63–275.43 W at 300 Ω and 250.34–260.56 W at 375 Ω. No regulator has demonstrated those operating points. Detection uses observed feed current, bank voltage and bank-to-terminal voltage difference. The trip logic cannot read the imposed load or event time.

| [Averaged case](evidence/limiter.csv) | Failed / 3,264 | Worst sliding W |
| --- | ---: | ---: |
| Both paths available | 0 | 290.03 |
| One path with extra delay | 0 | 290.03 |
| Additional 4 µs delay | 104 | 365.46 |
| Discharge absent | 96 | 394.33 |
| Both poles closed, upstream stopped, discharge inhibited | 1,514 | 4,826.32 |
| Higher initial request | 1,280 | 1,060.49 |
| No interruption | 1,520 | 11,378.14 |

The higher request uses a 2.90 A ceiling and a 286 W target. The 34 Ω starting current already exceeds the proposed detector limit. This is an incompatibility check. Large fault values extrapolate ideal components beyond their ratings.

The [independent ngspice test](scripts/spice.py) replaces the upstream converter with a stiff DC bus and includes two switching poles, parasitic capacitances, diodes and a latching detector. Four transitions, two head inductances and five dwell choices include quarter-period reversals. At 20 and 10 ns maximum time steps, [the two responding configurations](evidence/disconnect-spice.csv) passed 80 cases. With both switches welded and the shunt still active, 9 of 40 exceeded a head limit. Peak feed current reached 36.45 A. Even the responding pair drew a 30.83 A discharge pulse. No device, energy or repetitive thermal rating is established. The failure count excludes those unqualified component stresses.

## Release conditions

1. Resolve head impedance and dynamics with measured waveforms and a signed load and overload envelope. Retain the strict 300 W per-cycle constraint until then.
2. Design and independently qualify interruption, current sensing, discharge, overvoltage and short-circuit protection including common failures. Resolve terminal stored energy, wiring and supply sequencing.
3. Qualify the actual controller, startup, switching stress, T1 and L1, insulation system, accessible energy, protective bonding, cooling and enclosure. Obtain qualified safety review and controlled hardware test evidence.
4. Resolve all fabrication and sourcing exceptions. Regenerate and independently inspect the final release package only against the approved revision.

## Reproduction

Use a disposable full checkout with KiCad 10, matching Python bindings, footprints and 3D libraries, NumPy, SciPy and shared ngspice. Set KICAD10_FOOTPRINT_DIR, KICAD10_3DMODEL_DIR and NGSPICE_LIB for the installation. The simulation scripts refresh their own CSVs. The [workflow](../../.github/workflows/pa300-dfm4.yml) checks the viewer in a browser and collects the review files with checksums.

```sh
python3 scripts/check.py
python3 ../pa300-review/build.py --dfm4 --check
python3 scripts/receiver.py
python3 scripts/cable_response.py
python3 scripts/limiter.py
python3 scripts/spice.py
python3 scripts/results.py
```

Run from `examples/pa300-dfm4`. To refresh the CAD tables and reports after a reviewed change, use `python3 scripts/check.py --write`. The [drawing generator](scripts/drawing.py) uses PyMuPDF. The schematic PDF is a KiCad export with wire hops. The plots show the mask and legend from KiCad's SVG export. A passing regression requires known faults to remain detectable and grants no release.
