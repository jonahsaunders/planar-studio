# PA300 C3 · Output protection review

**Do not order, assemble or energize C3.** The PCB now retains energy storage and discharge paths if the cable opens. At full power the revised circuit still exceeds the power target. A disconnect can still exceed 340 V. Independent sensing, a latched shutdown and a way to stop energy delivery after a bridge failure are missing from the hardware.

[KiCad 10 project](hardware/PA300.kicad_pro) · [Schematic PDF](checks/PA300-C3.pdf) · [C2 comparison](../pa300-c2/README.md) · [Original fault investigation](../pa300-b3/RECHECK.md)

![C3 output area showing two three-resistor strings, C35, C36 and D8](checks/output.jpg)

## What changed on the main PCB

| References | Proposed change | Purpose |
| --- | --- | --- |
| C35 and C36 | Two [TDK B32774P6225J000](https://www.tdk-electronics.tdk.com/inf/20/20/db/fc_2009/b3277xp.pdf) 2.2 µF ±5%, 630 V film capacitors across OUT_P and RECT_N | Store energy from L1 locally when the head and its 47 nF leave the circuit |
| R41–R43 and R44–R46 | Two parallel paths, each three [Vishay MRS25000C3303FCT00](https://www.digikey.com/en/products/detail/vishay-beyschlag-draloric-bc-components/MRS25000C3303FCT00/7351559) 330 kΩ ±1% resistors in series | Provide passive discharge even if one string opens |
| D8 | Existing [30KPA350A](https://www.littelfuse.com/assetdocs/littelfuse_tvs_diode_30kpa_datasheet.pdf?assetguid=79942834-59ae-4f4e-978d-abfaf38dffcf) retained | Breakdown begins at 391 V minimum under data sheet conditions. It cannot enforce a 340 V ceiling. |

All eight additions are on the output side of L1. The primary DC link and any detached head retain their own discharge requirements. J7 and R31–R34 remain open. U4, the 72-via perimeter, D9 on GP25 and the USB logic test remain in place. The [firmware](firmware/) does **not** implement any power controller, safety monitor or feedback law described here. The previous [USB-only review](../pa300-c2/prototype/README.md) belongs to the C2 PCB. C3 includes no manufacturing release or assembly list.

**Tradeoff.** At 340 V and maximum initial capacitance, C35 and C36 hold 267 mJ. This is a new source of downstream short-circuit and contact energy. At the slow resistor corner the [ideal source-free decay](checks/decay.csv) to 1% takes 10.64 s with both paths and 21.27 s with one path. Neither figure establishes a safe waiting time. Backfeed, the harness and external storage require independent isolation and voltage verification.

## Loaded comparison

| Simulation | Runs | Peak voltage | Power result |
| --- | ---: | ---: | --- |
| [C2, J7 empty](../pa300-b3/as_drawn.csv) | 162 | 346.85 V | 76 final cycles over 300 W |
| [C3, passive changes alone](checks/matched.csv) | 162 | 336.68 V | 71 final cycles over 300 W |
| [C3, independent sensor model and 300 W request](checks/request.csv) | 162 | 336.60 V | 40 runs over 300 W, peak 300.87 W |
| [First reduced setting, extended checks](checks/first-extended.csv) | 12 | 320.46 V | 301.06 W in a longer run |
| [Revised feedback](checks/limited.csv), [tolerances](checks/spread.csv) and [repeats](checks/extended.csv) | 318 | 317.93 V | Highest complete cycle 294.90 W |

The first two rows compare the same 162 drive corners and original resistance-based current estimate with the head and board on a common node. The [matched model](scripts/matched.py) updates the periodic initialization for the extra capacitance. The older 346.87 V figure includes additional step refinements.

The remaining rows use a [switching model](scripts/loaded.py) with distinct board and head nodes. It adds 0.5 µH and 0.12 Ω for the cable and 25 nH and 15 mΩ for the combined film branch. The model observes choke current independently and samples board voltage. It assumes the load and input are known. The first reduced command was the lesser of 290 W and the power corresponding to 315 V across the resistor. That gives 290 W at 34 and 300 Ω and 264.6 W at 375 Ω. The 375 Ω point is a stress case beyond the provisional 300 V load range. The [first short grid](checks/first-limited.csv) and [first tolerance grid](checks/first-spread.csv) missed a longer-run overshoot. The revised model multiplies the voltage error term by six at those same reduced commands. The final-cycle ranges are 281.11–294.30 W, 285.32–294.90 W and 260.80–268.64 W respectively. No continuous power rating follows.

The base grid varies input, load, leakage, edge time and junction charge. The 144 selected tolerance cases vary sensing gain, offset, lag, DCR and capacitance, with some signs paired. Six repeat points use a finer 0.25 ns maximum step and six run 360 cycles at 2 ns maximum step, about 2.77 ms. The gain was adjusted using this family of cases. Warm resistor tests cannot verify startup, plasma stability, transients with a different cable, sensor noise, primary switching or fault shutdown. The characteristic [ngspice deck](checks/loaded.cir) uses an idealized secondary source.

## Loss of the cable

1. **Stored energy.** In the [original 96 cases](checks/bulk.csv) the old output reached 436.35 V. With minimum initial capacitance the largest simulated peaks were 337.34 V with two capacitors and 338.68 V with one open. This calculation allows 0 or 2 µs of continued drive and neglects connection inductance. A separate energy bound checks the work supplied before turnoff.
2. **Fast leading edge.** A [second calculation](checks/edge.csv) includes 15–100 nH series inductance and 0.5–100 nF remaining at the terminal. At the old starting states, 32 of 192 cases with 0 or 2 µs drive show samples above 340 V, up to 348.73 V. The legacy 336 V starting point leaves very little margin. With extrema from the reduced runs, all 288 comparable bounds stay below 336.48 V and 3.42 A. With 10 µs drive the estimated current bound exceeds 4 A in 48 of 144 reduced cases. There is no measured shutdown time.
3. **Controller keeps switching.** The [open-cable ngspice replay](checks/no-trip.csv) starts without the head and with the warm controller still requesting power. Two of six cases exceeded 340 V, reaching **350.76 V**. The [voltage and current latch replay](checks/latched.csv) stopped the drive in eight of twelve tests using 320 or 322 V and 3.6 A thresholds. With 1 µs assumed latency, the highest voltage was 322.69 V. Four cases stayed below the thresholds and continued driving. An overvoltage trip alone cannot detect every disconnection.
4. **Cable presence.** A separate [current-loss experiment](scripts/presence.py) observes the cable downstream of C35 and C36. On the [306 connected cases](checks/connected.csv) the simulated cable current stayed between 0.837 and 2.930 A after the initial 250 ns. Assuming an established load, an instant drop to zero at the board connector, a filtered 4 A initial reading, +2% gain, +20 mA offset and a 0.20 A crossing, the [18 replays](checks/dropout.csv) removed drive after 1.31–2.56 µs including 1 µs further latency. Each stayed below 317.32 V for 20 cycles. These cases use a single opening phase. Other phases, open sensors, low-current operation, startup and arcing are unverified. The proposed downstream measurement is absent. L1 current alone includes bank charging and cannot indicate cable presence.
5. **Loss of modulation.** With a continuous 437.5 V secondary source, the first [bulk limit](checks/stuck.csv) arrives in as little as 5.08 µs. A [separate trip sensitivity](checks/interlock.csv) uses 320–328 V, 3.4–3.6 A and 0.5–5 µs response. At 320 or 322 V and 1 µs the 72 calculated turnoff states remained below 3.79 A and their lossless voltage ceilings below 335.72 V. At 5 µs, 28 of those 72 cases fail at least one screen. This assumes source removal succeeds. A failed power switch can defeat a gate inhibit.

The [edge calculation](scripts/cable.py) combines the largest observed voltage and L1 current and the most adverse film current per load, even if they occur at different instants. It models one or two film parts, with a 495 kΩ bleed, no reliance on D8 and a further 25 µs after the first choke current zero. A damped mode envelope bounds intersample peaks. A matrix exponential cross-checks the state transitions. The [trip replay](scripts/interlock.py) derives the first detection from the unprotected trace, replays a latched source inhibit at that time plus latency and checks the detected time and residual drive. The standalone [latched deck](checks/latched.cir) contains the resulting event time for that case only. Fault studies use different simplifications and their margins cannot be combined. All points beyond the provisional 4 A L1 specification indicate a failed assumption.

## Physical review and unresolved work

KiCad 10.0.6 [ERC](checks/erc.rpt) and [DRC](checks/drc.rpt) reported zero violations, unconnected pads and parity errors, with tuning profile geometry still ignored. The audit matched 131 footprints and 368 numbered terminals. Four deliberately bad routes failed. All 573 inherited power tracks and vias remain, with nine new connections on the output side. [Copper checks](checks/copper-gaps.csv) include the four new bleed nets. [Mechanical checks](checks/assembly-gaps.csv) covered 115 modeled placements, 6,555 pairs and [62 conventional leads](checks/fit.csv) without nominal collisions. C35 and C36 use modified generic KiCad film envelopes with 27.5 mm pitch and 1.6 mm holes. The generic lead model is 0.9 mm. Confirm the actual TDK drawing, tolerance, seating, retention, temperatures and finished holes with the supplier. The model and resistor colors are illustrative.

Before any release, independently review the increased short-circuit energy, capacitor discharge, loss of either string, actual cable and loop parasitics, component tolerances, stored energy and contact arcing. Design and validate independent shutdown, sensing, monitored disconnect and fault isolation. Resolve [earlier thermal, insulation, arc and rectifier issues](../pa300-b3/README.md), including the different ringing predictions. No board was built, energized, programmed or measured.

## Reproduction

Use a disposable full repository checkout. Run the integrity and firmware tests first. The ZIP supports these checks and opening the KiCad project. The source comparisons need the B2, B3 and original winding example directories. The integrity check returns 0 for intact evidence, 1 for invalid data and 2 for an order request on hold.

```sh
python scripts/verify.py
python -m unittest discover -s tests
python scripts/verify.py --check-order
```

Use Python 3.13, NumPy 2.4.4, SciPy 1.18.1 and ngspice 46 with NGSPICE_LIB set to the shared library. Limit numerical library threads to one per worker. These commands rewrite the evidence.

```sh
python scripts/matched.py
python scripts/loaded.py --first limited spread extended
python scripts/loaded.py
python scripts/cable.py
python scripts/loss.py
python scripts/interlock.py
python scripts/presence.py
```

Use KiCad 10 Python, kicad-cli on PATH and KICAD10_3DMODEL_DIR for the CAD scripts. The last command requires cadquery-ocp.

```sh
python scripts/parts.py
python scripts/audit.py
python scripts/geometry.py
python scripts/negative.py
kicad-cli pcb export step --force --drill-origin --cut-vias-in-body -o PA300-C3.step hardware/PA300.kicad_pcb
python scripts/fit.py
```
