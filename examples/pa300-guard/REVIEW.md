# G1 engineering review

**Hold for design revision.** This is an unbuilt companion circuit for [PA300 C3 DFM3B](../pa300-c3-dfm3/README.md). No external protection assembly, head measurements or transient power allowance were supplied. No results below come from live hardware.

## Design boundary

The [schematic](hardware/PA300_Guard.kicad_sch) and [layout](hardware/PA300_Guard.kicad_pcb) define 67 candidate parts, 17 wire lands and four mechanical holes. The [inventory](evidence/inventory.csv) records review coordinates in millimetres from the top left, Y increasing downward, and KiCad orientation in degrees. The lands are placeholders for interface review. G1 and the main board have separate reference numbering.

| G1 lands | Interface under study | Failure limitations |
| --- | --- | --- |
| J1–J3 | Separate HV_A and HV_B positive sense paths and common S_RET | An open top leg reads low and can look healthy. A lost common return can defeat both. |
| J4–J5 | Secondary 5 V and return | External isolated supply absent. Rail collapse and divider backfeed need physical qualification. |
| J6–J7 | Insulated cable pilot send and return | Needs a mechanically sequenced contact. A bypass short or a broken power conductor with the pilot closed can mask cable loss. |
| J8–J9 | PERMIT and primary return | Logic interface study for the main board's J4 enable. The receiving circuit, harness and fault current remain unqualified. |
| J10–J11 | SOURCE_OK and primary return | An independent source interrupter would have to act on this request. None is fitted. |
| J12–J13 | Primary 5 V and primary return | Both supply domains are potentially hazardous. Neither is a USB ground. |
| J14–J17 | STOP_OK, EXT_OK, ARM_IN, primary return | External stop and protection inputs default low through 10 kΩ. Missing external equipment prevents a valid arm in the normal logic model. |

U7 transfers both voltage checks, secondary supply status and pilot status. U8 requires all four plus the primary supervisor and both external permissions. The two halves of U9 clear asynchronously, then wait for a new positive clock edge from U13. U10 and U11 also gate the outputs directly with READY. Both paths share U7, U8, U9 and primary power. A common failure can defeat both.

The [logic test](scripts/verify.py) reads the exported KiCad netlist, checks each pin and evaluates the two previous latch bits, present and previous arm levels and seven health signals. For each health input it checks a trip while armed, recovery with arm held high and a fresh arm sequence. It assumes valid rails, settled logic and valid clock timing. Contact bounce, simultaneous reset release, noise, out-of-range supply operation and metastability remain untested.

## Component and layout checks

- Each divider uses six 43 kΩ resistors and one 2 kΩ resistor. A 2.5 V reference gives 325 V nominal. At 340 V each high-side resistor dissipates about 74 mW. The two strings together add about 0.89 W. Power, board temperature, contamination and pulse ratings require review.
- The 32-corner calculation gives 321.45–328.58 V. It combines opposite resistor errors of 0.1% plus 25 ppm/K over 60 K, reference error of 0.2% plus 20 ppm/K over 60 K, ±7 mV allocated for comparator offset and hysteresis, and ±10 nA input current. These are screening assumptions. They exclude aging, surface leakage, coupled transients and differential return voltage. The lower corner clears the earlier 317.93 V simulation by only 3.52 V.
- A short on the pilot send line produces up to 0.2785 W in R18 at 5.25 V and 99 Ω. The selected 0.5 W part still needs thermal derating and a qualified supply. The 680 Ω return and 1 nF lumped capacitance take up to 0.861 µs to fall from 5.25 to the assumed 1.50 V threshold with a 1% high resistor. This RC calculation excludes contact and logic delay.
- For J8 the model assumes 3.8 V at the buffer, 4.7 Ω +1%, three 990 Ω pulls, one 9.9 kΩ pull, a 30 µA sink and a 3.675 V receiver threshold. The margin is only **69 mV**. Another 5 Ω and 100 mV of return offset give **−88 mV**. Receiver power sequencing, drive short protection and a measured harness budget are open items.
- The [custom rules](hardware/PA300_Guard.kicad_dru) set a 10 mm domain target and a 5 mm target between upper divider nodes and selected secondary logic. Bounding boxes of pads, tracks, vias and plane outlines give 12.50 mm between domains along X. A disposable 16 mm rule must fail. This geometry check cannot qualify creepage, solid insulation, fasteners, cable routing or the enclosure.
- U7 uses the [DWW option 1 footprint](hardware/Guard.pretty/ISO7840_DWW16.kicad_mod) with 1.27 mm pitch and 1.875 × 0.60 mm pads. The verifier checks all 16 pad locations and sizes. The [ERC](evidence/erc.rpt) and [DRC](evidence/drc.rpt) reports list KiCad's ignored categories. There is no approved fabrication stack or assembled mechanical model.

### Component references

[TLV3201 comparator](https://www.ti.com/lit/ds/symlink/tlv3201.pdf) · [REF3125](https://www.ti.com/lit/ds/symlink/ref31.pdf) · [TPS3809](https://www.ti.com/lit/ds/symlink/tps3809.pdf) · [Pilot and clock Schmitt buffer](https://www.ti.com/lit/ds/symlink/sn74lvc1g17.pdf) · [ISO7840F pinout and land pattern](https://www.ti.com/lit/ds/symlink/iso7840.pdf) · [SN74HC21](https://www.ti.com/lit/ds/symlink/sn74hc21.pdf) · [5 V compatible AHC latch](https://www.ti.com/lit/ds/symlink/sn74ahc74.pdf) · [Output gate](https://www.ti.com/lit/ds/symlink/sn74lvc1g08.pdf) · [R18](https://www.digikey.com/en/products/detail/vishay-dale/CRCW0805100RFKEAHP/2222330)

## Cable response

The [ngspice script](scripts/cable_guard.py) uses the [six disconnected-load cases](../pa300-c3-dfm3/checks/no-trip.csv) from the C3 model. It credits no current-sensor trip. In the [118 results](evidence/cable.csv), stop_us measures the modeled inhibit crossing, late_drive_V measures residual drive, and −1 means the event or measurement did not occur. The model uses a first-order delay with the listed nominal 50% time. It does not simulate the ICs, power interrupter or contact assembly at transistor level.

| Path | Cases | Interpretation |
| --- | --- | --- |
| Pilot alone | 102 | Eight phases × two total capacitances (0.22 and 1 nF) × six starting cases, plus six finer steps. The simulated pilot opens with the power contact. Peak 318.1341 V. The 1 µs delay is assumed. |
| Voltage alone | 8 | One divider, 45 pF total, 329 V threshold, nominal 2 µs delay, 180 cycles and two finer repeats included. The 34 Ω starts stayed below 264 V without a trip. Voltage sensing cannot reliably identify an unplugged head. |
| Pilot request ignored | 6 | At 90° with 1 nF, drive persisted in all six short records. |
| Voltage request ignored | 2 | Longer 375 Ω records exceeded 340 V despite the stop request. Peak 350.44 V. |

Pilot runs use the inherited 14-cycle switching deck, including pre-event time. Voltage-only runs start disconnected and use a different observation window. Comparing the two peaks as a matched timing experiment would be misleading.

## Stored energy and rapid load changes

The [load model](scripts/energy.py) repeats the C3 averaged regulator with both divider loads. It uses no load oracle and gives no credit for G1 intervention. A 130 kHz cycle is the power window. The other limits are 340 V, 3 A at the head and strictly below 4 A in the choke. The result includes startup, a bus step at 12 ms, a resistance step at 23 ms and 5 ms of follow-up. A supplementary sliding window checks every substep.

Each mode covers 192 fixed cases, 384 single changes and 2,688 return events. The return events reverse the first change after 1, 2, 4, 8, 16, 32 or 64 periods. The 64 corners use 115/125 V, 1.76/2.64 mH choke, 4,227/4,667 nF combined bank and head capacitance, 1.125/1.875 mH head, signed feedback error and zero/one sample delay. The three resistances are 34, 300 and 375 Ω. They are synthetic loads.

| Model setting | Aligned single failures | Including sliding windows | Return failures including sliding windows | Highest rolling power |
| --- | ---: | ---: | ---: | ---: |
| 0 · C3 reference | 320 | 336 | 2,416 | 5,472.83 W |
| 1 · intermediate sensitivity | 0 | 0 | 338 | 598.09 W |
| 2 · low-energy sensitivity | 0 | 0 | 0 | 197.03 W |

All fixed cases passed. The [grouped results](evidence/energy.csv) retain a failure if either 32 or 64 substeps failed. Two intermediate 375 → 34 → 375 Ω cases at four periods changed classification with time resolution. The maximum difference in rolling power across all cases was 15.67 W. These large overloads take the model beyond component limits and indicate failure, with uncertain magnitude. Initial powers use the finer integration over the last millisecond before the change.

The low-energy case gave **8.06–45.33 W** before the step. It is an offline sensitivity experiment. It changes no hardware, firmware or 300 W requirement. [Earlier ideal-isolation results](../pa300-c3-dfm3/VALIDATION.md) show that disconnecting only the converter leaves too much energy at the head.

## Release blockers

1. Define the real load envelope with controlled head data. Redesign the output energy path and independently limit fault current. Demonstrate the 300 W window through load transitions, bank faults, shorts and cable faults.
2. Provide and qualify independent power interruption, its power supplies and feedback, a fail-safe harness, and protection against a shorted drive. Demonstrate actual shutdown and held-arm behaviour with single faults and brownouts.
3. Resolve the main board's [J3 retention, U4 process, stack and assembly exceptions](../pa300-c3-dfm3/manufacturing/CAM-REVIEW.md). Confirm creepage, insulation, bonding, thermal margins, enclosure and cable routing with the system safety reviewer and fabricator.
4. Qualify regulation, magnetics, device stresses, cooling and protection on real hardware under a controlled engineering test plan. No fabrication release, programmed controller, tested interlock or production files are included here.

## Reproduction

Use the full repository. From this directory, use KiCad 10 with its matching Python bindings, footprint libraries, NumPy, SciPy and shared ngspice. Set KICAD10_FOOTPRINT_DIR and NGSPICE_LIB for the installation. The [workflow](../../.github/workflows/pa300-guard.yml) runs the following checks. The two simulations overwrite their evidence CSVs.

```sh
python3 scripts/verify.py
python3 scripts/energy.py
python3 scripts/cable_guard.py
python3 scripts/verify.py --results
```

Use `python3 scripts/verify.py --inventory` to rebuild the candidate inventory after an intentional design change. A green run requires the documented failures to remain detectable. It cannot authorize a build.
