# PA300 C3 DFM3B validation · December 15, 2026

**Engineering hold.** Do not order, assemble, program or energize this board. No prototype, production stack, physical shutdown or thermal result has been qualified.

## DFM3B findings

The 300 W limit applies to a complete 130 kHz cycle in these studies. We retained the 340 V output, 3 A head and 4 A choke screens. The real load profile, power averaging interval and external protection interface still need controlled specifications. No threshold was relaxed to obtain a pass.

| Check | Result |
| --- | --- |
| KiCad 10.0.6 | Zero ERC and DRC violations, unconnected pads or parity errors. All seven spacing and four silkscreen faults injected for testing were detected. |
| Assembly | 133 footprints, 102 parts on 41 candidate BOM lines, 82 top placements, 298 paste flashes and 340 plated hits. All 6,786 modeled box pairs separated. |
| Regression tests | 21 source tests and 28 rebuilt-evidence tests passed. The order check returns 2 for HOLD. Failure cases must remain detectable. |
| Warm switching | 40 of 162 full-power requests exceeded 300 W in a cycle. The 318 limited-request cases peaked at 294.90 W and 317.93 V. This warm, known-load calculation cannot qualify the regulator. |
| Startup and load changes | At both 16 and 32 substeps per cycle, 192 fixed and 384 planned changes stayed inside the model limits. 320 of 384 sudden changes failed. Peak cycle power was 1,732.89 W and peak head current was 7.144 A. |
| Loss of cable | [18 new ngspice replays](checks/open-steps.csv) used the six reference inputs at three maximum time steps. Both 375 Ω runs exceeded 340 V at each resolution. Peaks were 350.71, 351.42 and 351.08 V at 0.5, 1 and 2 ns. The [30KPA350A](https://www.littelfuse.com/assetdocs/tvs-diodes-30kpa-datasheet?assetguid=79942834-59ae-4f4e-978d-abfaf38dffcf) has a 350 V standoff and 391 V minimum breakdown. It cannot enforce 340 V. |
| Protection | 420 supervisor, 156 backup, 78 outlet and 78 return-path cases rerun. Eight of twelve stuck-high current readings defeated inhibition. In the return-path study six local faults bypassed the outlet switch and six failed-closed cases kept feeding current. Modeled reverse diode stress reached 744.56 V. These additions are absent from the PCB. |

The local run used ngspice 46 and NumPy. The [staging script](scripts/stage_numpy.py) supplied the bundled numerical routines for the supervisor, backup, outlet, return-path and cable runs. The loaded and stored-energy runs used SciPy. Historical results below identify the previous revisions. Comparisons that use those records remain separate from the new replays.

### What survives an ideal source cut

The [new discharge model](scripts/stored_energy.py) starts from each of the 384 pre-change states, removes the converter **and** its choke at the event, and leaves the capacitors connected to the head. It retains the series resistance, head inductance and shunt losses of the averaged model for 16 periods (123 µs). This assumes perfect isolation without delay. It does not model a real switch or the energy needed to interrupt the choke.

| Change | Cases | Over 300 W in first cycle | Over 300 W in any cycle | Maximum cycle power | Maximum head current |
| --- | ---: | ---: | ---: | ---: | ---: |
| 34 → 300 Ω | 64 | 64 | 64 | 1,093.7 W | 2.95 A |
| 34 → 375 Ω | 64 | 64 | 64 | 1,133.8 W | 2.95 A |
| 300 → 34 Ω | 64 | 0 | 64 | 1,432.1 W | 6.49 A |
| 300 → 375 Ω | 64 | 0 | 0 | 293.6 W | 0.98 A |
| 375 → 34 Ω | 64 | 0 | 64 | 1,624.9 W | 6.92 A |
| 375 → 300 Ω | 64 | 0 | 64 | 319.9 W | 1.03 A |

[All 384 cases](checks/stored-energy.csv) kept their classifications at 32 and 64 RK4 steps per period. A separate matrix exponential integrated voltage squared, current squared, their product and load energy. Peak cycle power differed by less than 0.00003 W. Maximum energy imbalance was below 0.23 nJ. Agreement checks the numerical implementation only.

**An upstream trip alone leaves the stored energy connected.** The first cycle missed 192 later overloads. A revised power architecture must address stored energy at the load, local capacitor faults and failure of the primary interrupt path. Confirm the real load, transient limits, line and head energy, protection independence and failure behaviour before deciding on a circuit. Do not infer a safe operating power from the lower warm request.

### Gate enable and the J4 interface

R47 and R48 changed from 4.7 kΩ to [1 kΩ, 1%, 0805](https://jlcpcb.com/partdetail/C17513), matching R17. The three returns still share PERMIT. In the [40 undriven cases](checks/permit.csv), the highest final voltage dropped from 0.4984 to 0.1061 V. At 1 nF the 5.25 V to 1.2 V crossing took up to 0.513 µs intact and 1.553 µs including branch separation, down from 8.692 µs. The ngspice crossing times agreed within 0.002 ns. These are node voltages. They exclude detection, active fault drive, driver delay, gate charge, common-mode transients and switch failure.

The [UCC27714](https://www.ti.com/lit/ds/symlink/ucc27714.pdf) has an internal enable pull-up. The model assumes up to 90 µA per driver and 30 µA from the [ISO6740F](https://www.ti.com/lit/ds/symlink/iso6740.pdf), held constant during discharge. These are bias assumptions based on DC specifications. They do not bound transient currents or actual wiring capacitance.

The change increases maximum resistor current at 5.25 V from 7.56 to 15.91 mA. The [63-case source sweep](checks/permit-drive.csv) budgets another 30 µA of sink current and credits no help from driver pull-ups. Source and isolator rails vary independently from 4.75 to 5.25 V. The high threshold is the larger of 2.7 V and 70% of the isolator rail. **16 cases have negative margin.** At 4.75 V source, 5.25 V rail and 100 Ω source impedance, the node is only 3.643 V against 3.675 V required. No external source is specified or approved. Require a verified J4 source/sink budget, high and low levels, timing, sequencing, cable capacitance and fault tests.

### Stencil and assembly

A fresh comparison to [DFM3A](https://github.com/jonahsaunders/planar-studio/tree/d9c2f724147bd8978d04643c800ce66b0c20e4c1/examples/pa300-c3-dfm3) found the same four copper layers, two masks, outline and drills after excluding revision and date headers. The paste changes are one aperture definition and four flash positions. The [CAM review](manufacturing/CAM-REVIEW.md) covers 57.39% proposed U4 exposed-pad coverage, up from 43.37%. This follows general QFN comparison guidance. The assembler must accept the actual land, stencil, filled-hole and inspection process.

The [J3 listing](https://www.amphenol-cs.com/product/101035940001lf.html) specifies 0.60 mm PCB thickness against the 2.00 mm design. The [fabricator](https://jlcpcb.com/capabilities/Capabilities) lists a 0.25 mm minimum SMD land and a 0.20 mm spacing for a 2 oz mask dam. U4 has 0.20 mm lands on 0.40 mm pitch. Widening them to 0.25 mm would leave 0.15 mm. Obtain part-specific process acceptance or revise the assembly. T1 insulation, L1, auxiliary supplies, cooling, protective bonding, harnesses, the head and the independent shutdown remain unqualified.

## DFM3A manufacturing pass

[Fabricator review and open decisions](manufacturing/CAM-REVIEW.md)

- KiCad 10.0.6 refilled and checked the revised board. ERC, DRC, unconnected items and schematic parity all returned zero. The negative fixtures still reject seven spacing and four legend faults. The updated revision text clears Q4 by 9.09595 mm in the projected model.
- A pair of 0.60 mm returns and their adjacent 3.60 mm runs share a net on each bridge leg. The straight parallel portions had 0.02132 mm edge clearance. Moving both bends of each return 0.50 mm toward the drivers gives 0.374873 mm in KiCad. Each route retains its endpoints, widths and total centreline length. This does not establish dynamic behaviour. The audit locks the revised segments and 567 unchanged power tracks and vias against the reference.
- Eight mounting holes increased from 3.20 to 3.40 mm. The [nominal fit table](checks/fit.csv) uses a 2.90 mm model. The [tolerance screen](manufacturing/CAM-REVIEW.md#mechanical-fit) uses a 3.00 mm stud. Neither establishes a chassis fit or a protective bond.
- The CAM check reads the exported stack, verifies all nine U4 component holes independently of 66 same-size vias, and checks the eight mount coordinates. The source check now reconciles all 102 part candidates, including the 20 through-hole positions. A swapped tool type and a thinner inner foil can fail these checks even if hole counts and overall thickness stay fixed.
- Repeating the averaged calculation at 16 and 32 steps reproduced the failure classification in all 960 cases. At 32 steps unannounced changes peaked at 1,732.89 W per cycle and 7.1443 A head current. The cable-loss input table still peaks at 350.76 V. The models omit the physical return geometry. No hardware or supplier qualification follows.

## DFM3 baseline and retained limitations

The [first independent CAD run](https://github.com/jonahsaunders/planar-studio/actions/runs/49283706550) passed the zone refill, schematic and layout audit, plot checks, mechanical model and legend tests. [Reproduction instructions](README.md#reproduction) cover the current checkout. The earlier power-stage data remain [reference results](../pa300-c3/VALIDATION.md).

KiCad 10.0.6 reported zero ERC and DRC violations, zero unconnected pads and zero schematic parity errors on the working design. Its audit counted 133 footprints and 372 numbered terminals. All seven deliberately introduced spacing violations were detected. The assembly export had 298 paste flashes and 340 plated hits. The 117 model boxes separated in all 6,786 pair checks. These tests cannot establish insulation, thermal performance or finished assembly clearance.

### Historical DFM3 and DFM3A enable network

The former single 1 kΩ R17 pull-down was the only passive return on PERMIT. The [UCC27714 data sheet](https://www.ti.com/lit/ds/symlink/ucc27714.pdf#page=21) describes an internally pulled-up enable. R47 at U1 and R48 at U2 each add 4.7 kΩ to the primary return, leaving R17 in place. Each local part connects through its own pair of short top-side branches. Both drivers still share PERMIT. A pin lifted off its land, an open downstream of a pull, a driven-high fault, a failed switch and common-mode interference remain outside this correction.

The [DFM3A passive bias sweep](https://github.com/jonahsaunders/planar-studio/blob/d9c2f724147bd8978d04643c800ce66b0c20e4c1/examples/pa300-c3-dfm3/checks/permit.csv) covers 40 intact, single-open and separated-branch cases. It uses 1% high resistors, a constant 90 µA per driver and 30 µA for the [isolator enable](https://www.ti.com/lit/ds/symlink/iso6740.pdf). These low-input bias values are screening assumptions across the transient. With an undriven input the highest calculated final voltage is 0.499 V or less, below the 1.2 V screen. The worst return from 5.25 V to 1.2 V takes **8.69 µs** at the assumed 1 nF. The [DFM3A ngspice cross-check](https://github.com/jonahsaunders/planar-studio/blob/d9c2f724147bd8978d04643c800ce66b0c20e4c1/examples/pa300-c3-dfm3/checks/permit.cir) agrees within 0.003 ns on the same linear equations. This checks the arithmetic. Actual capacitance, dynamic bias, gate turn-off, J4 source capability and sequencing require measurement. The three resistors alone draw up to 7.56 mA at 5.25 V. No fast-trip credit is taken.

The legend analysis includes all 136 visible top labels. The border now stops either side of the warning triangle. The D8 footprint owns one cathode mark. L1 and its ratings are above the part. SWD labels are separated and the frame corners meet at shared endpoints. The [checker](scripts/legend.py) compares text bounds against other text and all 117 projected model boxes, checks stroke collisions, and allows intentional footprint outline joins. Minimum modeled text-to-body and text-to-text distances are 0.21 and 0.3535 mm. Three in-memory regressions restore the border crossing, an obscured L1 and the original D8 position. All were rejected. A fourth test now changes the SWD data label to a second clock label. The checker compares the four legend marks with the actual pad nets and locates the D8 mark relative to its cathode. Three inherited schematic pin IDs at C1 and R1 were also reassigned to avoid duplicate symbol IDs without disturbing board links.

### Independent interruption experiment

The [156 extra switching cases](scripts/backup.py) use an idealized second actuator capable of taking away the source even when the first drive path fails. This is a design requirement under test. **The PCB has no such actuator.** The [model](scripts/backup.py) estimates outgoing current from choke current minus film current. It includes a low-pass response, opposite measurement gain errors and an offset. The simulated opening can defeat both the cable pilot and the original current reading. The monitor assumes established current and independent power.

| Mode | Cases | Result |
| --- | ---: | --- |
| 0 connected | 12 | No unwanted trips in the short warm traces |
| 1 opening with original sensor stuck high and pilot intact | 54 fast, 6 slow | At 1 µs nominal actuator delay, all 54 stopped within 1.44 µs of opening. The slow cases missed the 2 µs budget. |
| 2 sustained drive with a separate source cut | 54 fast, 6 slow | At 1 µs actuator delay, peaks were 325.41 V and 3.63 A or less. Total event-to-stop time reached 42.55 µs. At 5 µs actuator delay, two slow cases exceeded 4 A. |
| 3 both paths fail | 12 | All crossed the modeled choke limit and six exceeded 340 V. |
| 4 short at the capacitor bank | 12 | Source removal still leaves the capacitor discharge path. |

The delay setting begins after detection. It cannot bound detection time. The [example deck](scripts/backup.py) represents a forced source with a second actuator. Its ideal controlled voltage source omits input storage, switching arcs, semiconductor limits and galvanic isolation. A gate command cannot physically open a shorted power switch.

### Can a faster regulator solve the abrupt load failures?

The [head-current calculation](scripts/head_step.py) uses the same 384 unannounced changes as the earlier averaged grid. It records the state immediately before each change and repeats the calculation with two integration resolutions. For a connected head with nonnegative input voltage, immediately dropping that voltage to zero gives the fastest possible passive current decay in this series RL model. Integrating that decay gives a lower bound on the next cycle's load dissipation.

**128 of 384 cases still exceed 300 W at that lower bound.** All start at 34 Ω and jump to 300 or 375 Ω. The worst lower bound is about 1,007 W. Altering control gain alone cannot meet this particular limit under those assumptions.

The [separate transfer sensitivity](scripts/head_step.py) holds the terminal voltage fixed briefly and then diverts all current to an unspecified energy sink. The 1,536 rows use four response times per starting state. Even the 0.25 µs assumption leaves 128 windows over 300 W when the window ends at transfer and includes the prior operating point. A cycle starting at the disturbance misses those violations. Confirm the actual power averaging requirement, load and interruption path before selecting a controller. No energy sink, load transfer circuit or arc model is implied.

### Fault location matters

The [outgoing branch study](scripts/outlet.py) adds an external series switch, inductor, return path and independent source-cut request. The proposed assembly is absent from CAD. In the 60 downstream shorts, current supplied through the series branch fell below 1 mA by the late observation interval. The greatest forward energy supplied by the board after the fault was 0.724 mJ or less in the simulated interval. The modeled terminal fault still reached **108.09 A**, including reverse current from the distal network. The six local shorts bypassed the added branch. They reached about 1.19 kA and the unclamped switch model reached about 3.91 kV. These extreme values flag an invalid physical operating region. No actual short current or voltage rating follows. With a failed-closed outlet switch, disabling drive did not remove the capacitor feed.

A [separate return-path experiment](scripts/returns.py) adds idealized diode paths and smooths contact closure after a convergence failure. The [completed DFM3 replay](https://github.com/jonahsaunders/planar-studio/pull/37) covered 78 cases. Simulated reverse diode stress reached 744.55 V, six local faults bypassed the branch and six failed-closed cases continued to draw current. The added devices exist only in the model. No protection credit is taken.

### Prior power-stage reference

The 960-case averaged sweep at 16 and 32 steps per cycle reproduced the earlier table byte for byte in the working session. Of the 384 unannounced changes, 320 crossed at least one limit. The 128 first-cycle violations above are a separate lower-bound calculation. The unchanged power-stage model omits the physical gate drivers. The 420 supervisor cases and the previous multi-study comparison are reference results. Only the passive bias model includes the new parts.
