# PA300 B3 · empty J7, sensing error and cable loss

**Engineering hold · 12 December 2026. Do not order, assemble or energize.** The board, assembly files and BOM have not changed. This review corrects the interpretation of the original feedback results and tests possible remedies before a hardware revision.

## What failed with the specified assembly

The [original feedback sweep](regulation.csv) included a hypothetical 150 pF, 150 Ω, 50 nH series damping path. The B3 BOM leaves J7 empty. The [matched test](as_drawn.csv) removes that branch from the simulated circuit, keeps the same resistor loads, initial states and feedback law, and includes six additional time-step refinements.

| 1 ns grid | With proposed damping | J7 empty |
| --- | ---: | ---: |
| Cases above 340 V at the head | 0 / 162 | 18 / 162 |
| Final cycles above 300 W | 0 / 162 | 76 / 162 |
| Maximum head voltage | 336.70 V | 346.85 V |
| Maximum final-cycle power | 299.53 W | 309.04 W |

Including the time-step refinements, the head reached 346.87 V without the branch. The highest individual diode voltage was 1,262.04 V. The [C6D10170H data sheet](https://assets.wolfspeed.com/uploads/2024/02/Wolfspeed_C6D10170H_data_sheet.pdf) specifies 1,700 V repetitive peak reverse voltage. The separate [B2 imposed-current study](../planar-plasma-300w/analysis/driven-ringing.csv) reached 2,053 V. The different initial currents and capacitance models remain unresolved. Keep J7 empty pending design review. An unspecified jumper or damper would change the circuit.

## Current sensing and command margin

The earlier simulator divided the voltage across a separate ideal winding resistor by 0.35 Ω. The choke specification sets a maximum resistance. The internal resistor node is inaccessible on the board. [Analog Devices explains how tolerance and temperature affect winding-resistance sensing](https://www.analog.com/en/resources/analog-dialogue/articles/current-sensing-with-pmbus-digital-power-system-managers-part-1.html). Actual hot and cold L1 measurements are missing. The 0.21, 0.28 and 0.35 Ω values below are sensitivity inputs.

The [comparison](sense_compare.csv) holds J7 empty and tests the old proxy against a separate simulated choke current observation with a 0.1 µs sensor pole on both current and voltage. The 27 paired points use three resistances, three drive conditions and three loads. The new analysis measures L1 peak separately from electrode current. It integrates load power over **every complete switching cycle** with interpolated endpoints.

| 300 W command | Old proxy | Independent observation |
| --- | ---: | ---: |
| Electrode current above 3 A | 6 / 27 | 0 / 27 |
| L1 above the proposed 4 A specification | 3 / 27 | 0 / 27 |
| Head voltage above 340 V | 8 / 27 | 6 / 27 |
| Any complete cycle above 300 W | 22 / 27 | 12 / 27 |
| Highest cycle power | 504.84 W | 314.45 W |

The [worst proxy deck](sense_compare.cir) exceeded the choke specification. Its linear-inductor results beyond that point indicate a failed assumption. The model omits saturation and a functioning trip. It does not establish the power a real board would deliver.

### Candidate with margin

The [revised model](sensing.py) directly observes L1 current through a lossless SPICE measurement source. It uses a 280 W target in the reference solution and warm starting state. The 300 W design goal remains unverified. All cases below omit the J7 branch. The 375 Ω cases exercise voltage stress above the provisional 300 V load planning range.

| Configuration | Six-cycle cases | 60-cycle repeats | 0.25 ns repeats | Peak inlet | Peak electrode current | Highest cycle power |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [47 nF at head](sense_reserve.csv) and [repeats](sense_extended.csv) | 144 | 5 | 5 | 336.91 V | 2.902 A | 298.02 W |
| [Extra local capacitance](sense_buffer.csv) and [repeats](sense_buffer_extended.csv) | 72 | 6 | 6 | 332.99 V | 2.900 A | 293.47 W |

Peaks include the repeats and are rounded up. The first sweep pairs ±2% current gain with same-sign ±10 mA offset and varies voltage gain ±0.5%, sensor lag 0.1/0.5 µs and resistance 0.21/0.35 Ω. The second uses selected joint signs with an extra 90 or 110 nF across the board output. In both, the resistor and input voltage are known, sensing channels share a time constant and the idealized secondary source remains. The six-cycle final power ranged from 259.88 to 292.49 W and from 256.12 to 292.41 W respectively. These are screening results, with significant tracking error. No claim of continuous regulation, startup stability, primary switching margin, independent protection or real plasma behavior follows. The 60-cycle repeats cover 0.462 ms.

[Three longer runs](sense_endurance.csv) repeated the highest cycle-power case per buffered load for 180 cycles (1.385 ms). The original simulation stopped at coincident source breakpoints near cycle 67. For runs longer than 60 cycles the deck sets a 10 fs minimum breakpoint separation. Replaying the six-cycle references with that setting reproduced their saved metrics within rounding. The 180-cycle final load powers were 284.76, 289.83 and 291.35 W at 34, 300 and 375 Ω. The highest cycle reached 293.44 W. These are additional checks on the same warm simulation. Hardware endurance remains untested.

## Cable unplugged at the board

A cable break removes the external head capacitor, electrode path and head-side protection. [The separate model](disconnect.py) starts with energy in L1 and local capacitance. D8 remains across J5–J6. The [Littelfuse 30KPA data sheet](https://www.littelfuse.com/assetdocs/littelfuse_tvs_diode_30kpa_datasheet.pdf?assetguid=79942834-59ae-4f4e-978d-abfaf38dffcf) gives 350 V standoff, 391–428.1 V breakdown and 567 V at 53.4 A for 30KPA350A. A straight-line approximation from either breakdown endpoint to the clamp rating is only a sensitivity model. D8 alone cannot be credited with holding 340 V.

- [Initial cable-open sweep](disconnect.csv) spans 103 V / 3.12 A and 336 V / 0.9 A, three L1 values, four assumed remaining capacitances from 0.5 to 100 nF, two breakdown endpoints and zero or 2 µs continued drive. All 96 D8-only cases exceeded 340 V, up to 436.35 V. An ideal 325 V, 2 Ω dump added after 0.25 µs still missed 48 of 96 and demanded up to 55.62 A. This is a different fault from electrode arc extinction.
- [Coupled test](coupled.csv) uses the highest simulated voltage and L1 current for each load across the buffered runs, combined even if they occurred at different times. Only 90 or 110 nF remains locally. The hypothetical fault path limits current to 5 A and ramps to full response over 0.25 µs after the stated delay. The calculation spans 320/330 V knees, 1.9/2.1 Ω slopes and 1.76/2.64 mH. It assumes 0.21 Ω winding resistance, 428.1 V D8 knee and 437.5 V continuous secondary drive for the first 2 µs.

| Onset of modeled response | Above 340 V | Highest board output |
| --- | ---: | ---: |
| 0.25 µs | 0 / 48 | 336.35 V |
| 0.5 µs | 0 / 48 | 339.10 V |
| 1 µs | 16 / 48 | 344.97 V |
| 2 µs | 16 / 48 | 357.25 V |
| Failed or missing | 48 / 48 | 433.49 V |

The 340 V operating limit is a comparison threshold here. A fault limit and component derating policy require engineering approval. The narrowest passing delay group has less than 1 V margin. The model assumes fault detection and a linear current response. It excludes cable arcing, propagation, parasitic inductance, clamp overshoot, common-mode stress, repeated events and downstream capacitor fault current. A larger capacitor also increases stored energy in a short. Neither the delay nor the component values qualify a physical implementation.

Both fault sweeps stop at the first zero of **L1** current. They account for initial energy and drive input against D8, dump, winding loss and remaining capacitor energy. The relative energy residual must stay below 0.0005%. Tighter Radau replays of selected extremes agreed with BDF to within 0.003 V on peak voltage in the [first](disconnect_check.csv) and [coupled](coupled_check.csv) checks. Agreement tests numerical consistency only.

## Remaining charge and release decision

There is no dedicated guaranteed discharge path on the detached PCB across C4/C8 or the output. The [passive discharge comparison](decay.csv) assumes one or two independent strings, each four nominal 249 kΩ elements, and complete removal of every source. For a single surviving high-resistance string, 2.1 µF takes 9.73 s to reach 1% of initial voltage and 100 nF takes 0.464 s. No string is fitted. These ratios do not define a safe access time. External bulk energy, backfeed, working voltage, transient sharing, open faults and independent voltage indication remain unresolved.

Before a board revision, resolve the sensor transfer functions and fault response, qualify the external damping and energy paths, measure cable and device parasitics, evaluate exposure and insulation, and close the [mechanical, thermal and supplier review](manufacturing/README.md). Repeat the earlier bias, timing, steady-state and fault studies on any resulting circuit. Keep the order hold.

## Reproduction

Follow the [B3 instructions](README.md#reproduce). The new scripts are [as_drawn.py](as_drawn.py), [sensing.py](sensing.py) and [disconnect.py](disconnect.py), in that order. The [empty-J7](as_drawn.cir), [proxy](sense_compare.cir) and [buffered](sense_buffer.cir) decks are included in the replay check. Passing the evidence tests confirms the reported failures as well as the passing cases.
