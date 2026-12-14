# PA300 C3 DFM2 validation record

**Engineering hold. Do not order, assemble or energize.** The PCB implements neither a closed-loop power regulator nor the independent protection modeled here. J7 and R31–R34 stay open. The design has no qualified high-voltage build variant.

## Decision

| Area | Result | What blocks release |
| --- | --- | --- |
| Board and stencil | KiCad 10.0.6 passed ERC, DRC and parity. All 294 paste flashes, 340 plated hits and 6,555 component model pairs checked. | Obtain JLCPCB acceptance of the [combined construction](manufacturing/README.md), QFN lands, selective edge plating and nine filled holes. Qualify the actual parts, fixtures and assembly process. |
| Regulation | The existing full request exceeds 300 W. A proposed reduced-power model holds 192 fixed-load starts within limits. | Of 384 abrupt load changes, 320 exceed 300 W and 128 exceed 3 A at the head. A planned pause cannot cover an unexpected change in arc impedance. |
| Disconnect | Unprotected peaks exceed 340 V at every tested integration step. The separate pilot improves the proposed trip. | Implement and verify independent sensing, cable presence, default-off behavior, latched interruption, startup proof and controlled reset. A pilot can fail independently of the conductors. |
| Fault energy | All 18 stuck-source cases exceed the 4 A choke model limit. All 18 local shorts discharge stored energy. | Demonstrate isolation even with a failed switch. Bound source, capacitor and detached-head energy, discharge, backfeed and fault-loop stresses. Inhibiting the gates alone cannot do this. |
| System | No powered hardware or supplier approval. | Confirm intended load, harness, ignition transients, maximum load slew, power averaging interval, insulation environment, magnetics, enclosure, protective bonding, airflow and thermal limits. Require independent power-electronics review before prototype authorization. |

### What changed in hardware

The revised layout resolves the 0.16 mm routing floor and increases controller assembly spacing. C4/C8 use a different pulse capacitor candidate and body model. All 573 inherited power tracks and vias and all four winding sections still match their references. The power topology is unchanged. The USB test firmware now attempts all four GPIO resets and attempts to stop PIO even if a pin operation fails. No hardware trip is inferred from the firmware tests.

## Reproduction of prior results

The [repeat comparison](checks/replay.csv) covers 3,064 rows in 17 studies, including the first and revised feedback grids, long runs, fixed-load comparisons, interruption, discharge and cable faults. These include reused operating points, analytic bounds and negative controls. The original files remain the regression references. The four reference decks were also replayed independently.

| ngspice 46 test | Board peak | Interpretation |
| --- | ---: | --- |
| [Loaded](checks/loaded.cir) | 316.06 V | Warm, fixed resistor |
| [Cable absent](checks/no-trip.cir) | 350.76 V | Above 340 V at about 286 µs |
| [Precomputed latch](checks/latched.cir) | 322.69 V | Inhibit time supplied by the model |
| [Precomputed dropout](checks/dropout.cir) | 317.32 V | Assumed cable-current decay |
| [Pilot and stuck-high sensor](checks/supervisor.cir) | 317.97 V | Event time prescribed, inhibition follows modeled measurements |

The unprotected sweep differed by up to 0.55 V per case from the stored grid. The [step-size check](checks/open-steps.csv) repeats each of six cases at maximum time steps of 0.5, 1 and 2 ns. Peak voltages were 350.71, 351.42 and 351.08 V respectively. The same two 375 Ω cases failed at every step. The peak is numerically sensitive. Neither decimal precision nor a qualified upper bound is implied.

## Cold starts and load changes

The [averaged controller](scripts/averaged.py) uses sampled board voltage and choke current without a resistance input. It limits requested power to 286 W, ramps the current request, tapers near the voltage ceiling and quantizes the command. It is a reduced-power experiment. The requested 300 W continuous rating is unproven.

The [960 cases](checks/averaged.csv) start discharged, change input between 115 and 125 V at 12 ms, and use 34, 300 and 375 Ω loads. They vary inductances, capacitance, paired sensing errors and command delay. The planned-pause group assumes advance knowledge of a change. The demand is removed at 14 ms, load changes at 23 ms and a ramp starts at 24 ms. These timings only describe a numerical experiment.

| Cases | Limit failures | Peak cycle power | Peak head current |
| --- | ---: | ---: | ---: |
| Fixed loads, 192 | 0 | 295.68 W | 2.95 A |
| Sudden changes, 384 | 320 | about 1.73 kW | about 7.14 A |
| Planned changes, 384 | 0 | 295.68 W | 2.95 A |

All pass/fail classifications agreed at 16 and 32 integration steps per cycle. The largest peak-power difference was 6.47 W across both runs. The limits use complete-cycle resistor dissipation, 340 V, 3 A at the load and 4 A at the choke. Abruptly changing a resistor while current flows can cause an immediate change in dissipated power. This is a stress screen. It cannot predict actual plasma behavior, RF ringing, start of an arc, thermal limits or response of a physical feedback loop. The averaged model combines the head capacitor and film bank. Do not combine its margins with the switching results.

## Shutdown and stored energy

The [420 switching cases](checks/supervisor.csv) add a switched contact, cable and terminal capacitances, separate filtered measurements, a set-and-hold element and delayed inhibition to the [ngspice model](scripts/supervisor.py). Each starts with an established load. The simulated source is a secondary-side equivalent. Faults occur after three full periods at selected phases. The independent pilot assumes a separate continuity circuit opening with the load. Its response to a power conductor breaking while the pilot remains intact is unproven. No output switch, independent supply, physical pilot, comparator, latch or controller is installed by this study.

| CSV mode | Cases | Observed result |
| --- | ---: | --- |
| 0 connected | 12 | No false inhibition in these short runs |
| 1 cable opens | 102 | All inhibited, 18 exceeded the 2 µs model budget |
| 2 sensor stuck high during opening | 12 | 8 missed the opening in the simulated interval |
| 3 sensor low, 4 bias-loss signal | 24 | All inhibited. Bias loss is a logic event, with the monitor assumed powered |
| 5 forced drive that can be stopped | 12 | All inhibited |
| 6 local short | 18 | All inhibited, yet the film bank still discharges into the fault |
| 7 stuck source | 18 | All retain drive and cross the choke limit, 9 cross 340 V |
| 8 disabled shutdown | 12 | The inhibit signal changes but drive remains present |
| 9 sensor stuck high with pilot | 102 | All inhibited within 1.38 µs, board peak 318.14 V or less |
| 10 opening with both channels, 11 pilot wire loss | 108 | All inhibited within 1.38 µs |

The short study uses an assumed 100 nH loop, 0.1 Ω series resistance and a conductance ramp. It predicts a peak of approximately 1.2 kA for this idealized network. Real parasitics, saturation, component failure, arcing and contact ratings are unknown. This is evidence of a missing energy limit. The actual fault current is unknown. The open contact also develops a modeled differential over 550 V. Neither the 340 V board limit nor a clean PCB check qualifies the harness.

### Additional component and system checks

These [inherited studies](https://github.com/jonahsaunders/planar-studio/blob/8e54b6c1404311a01708b25f7aa99e2478788c28/examples/pa300-b3/README.md) were separately rerun against their original assumptions. Their results do not qualify the C3 assembly.

- The 1,152 bias cases reached a 10.65 V minimum steady bootstrap level and 6.44 A maximum initial surge per branch. The 480 reservoir cases included 160 deficient bypass ratios. Verify effective capacitance, startup and pulse ratings.
- The 288 interruption cases produced a shortest continuous-source time of 3.67 µs to 4 A under that study's assumptions. The C3 bulk model has different initial conditions.
- The 576 damping cases assume an extra network. J7 is empty. Earlier source-fed rectifier stress remains unresolved. The 432 thermal cases reach 152.86 °C with modeled imbalance under an assumed cooling path. No cooling path was measured.
- The earlier small-signal compensation study reran across 60,750 plant and latency combinations. Its original 47 nF plant excludes the C3 film bank. It cannot establish C3 stability.

## Repeating the checks

See [the project instructions](README.md#reproduction) for CAD and numerical commands. Keep all regenerated files in a separate checkout. Run `python scripts/replay.py PATH_TO_RERUN_CHECKS` in a reference copy to compare the two sets. Review every discrepancy before changing a reference.

This run used Python 3.11.5, NumPy 2.4.2 and KiCad's shared ngspice 46. SciPy was unavailable locally. The [NumPy staging helper](scripts/stage_numpy.py) prepares a separate directory with the same electrical equations and alternative numerical routines. The solver uses scaled Taylor matrix exponentials, bisection and fixed-step RK4 integration for the bulk study. These are limited to these studies. To reproduce, run `python scripts/stage_numpy.py NEW_DIRECTORY` from a full checkout, then use its `pa300-c3` folder for the switching, loss and cable commands. Run the averaged and CAD checks from the project copy. The NumPy rerun and original SciPy evidence are compared separately.

A successful verification means the evidence and expected failure cases are intact. The order check must return 2. The next physical milestone requires a reviewed protection design, a supplier-confirmed process, qualified external assemblies and an approved test plan. Powered testing and first-article inspection have not occurred.
