# FieldBuck Crossover bench procedure

**Question.** At the same 5.00 V input and 0.75 A load, does the crossed winding B reduce the largest fundamental voltage coupled into a 4 mm pickup loop in the specified 1 mm cube? Start with the unpowered samples, then check regulation and heating before scanning. No hardware measurements accompany this release.

[Printable 1:1 map](review/Fixture.pdf) · [Contact coordinates](review/Fixture.csv) · [Schematic](review/Schematic.pdf) · [Board image](review/top.png) · [Blank scan worksheet](review/Scan.csv)

## 1. Set up

Use an adjustable current-limited DC bench supply, a load rated for at least 3 W at 3.3 V, two-channel power measurement or calibrated meters, a scope with short-ground or differential probes, a temperature instrument, a four-terminal impedance analyzer and a nonmetallic jig. For pickup, use a calibrated shielded single-turn magnetic loop, a suitable receiver and a positioning stage. A grounded oscilloscope and a grounded electronic load can form a second return. Check instrument grounds with power off.

Mount on insulating supports at the four 3.2 mm holes. Use short, paired leads and current-rated spring pins on the flat gold pads. Keep lead paths the same **relative to each active converter**. Move the fixture when changing rows. Disconnect unused rows and passive probes. The rows have separate local returns on a common substrate, with no safety isolation rating.

| Row | Supply + / − | Load + / − | Passive F+ / S+ / S− / F− | Row center Y |
| --- | --- | --- | --- | ---: |
| A, parallel | TP1 / TP2 | TP4 / TP3 | TP17 / TP18 / TP19 / TP20 | 26 mm |
| B, crossed | TP5 / TP6 | TP8 / TP7 | TP21 / TP22 / TP23 / TP24 | 62 mm |
| S, spiral | TP9 / TP10 | TP12 / TP11 | TP25 / TP26 / TP27 / TP28 | 98 mm |
| C, chip | TP13 / TP14 | TP16 / TP15 | TP29 / TP30 / TP31 / TP32 | 134 mm |

Top view, origin at the virtual upper-left corner. X goes right, Y goes down. The four pads in each column are at Y offsets −9, −4, +4, +9 mm. X is 9.35 for power and 57.35 for passive samples. The placement CSV uses Y up from the bottom, so its Y equals 160 minus the fixture Y.

## 2. Inspect and measure cold

1. Keep the supply disconnected. Check IC dots against the white bars, joint quality and the six continuous winding paths. After capacitors settle, check for unexpected rail-to-ground shorts, bridged rows or an open ground return. Expect **low resistance from SW to output** through each winding. There must be no continuity between the powered and passive sections.
2. Use the right-hand samples only for impedance measurement. Force test current through F+ and F− and sense voltage on S+ and S−. **Never put 5 V across the passive winding.** Zero the four-wire fixture, use a low test current such as 10 mA, reverse it to remove thermal offsets and record DC resistance and temperature. The A and B winding-only estimates at 20 °C are about 227 and 230 mΩ. Account for exit copper, pad contacts and plating.
3. Perform open/short compensation at the probe plane. Measure series L, R and Q at 100 kHz, 1 MHz, 2.2 MHz and 5 MHz, then sweep farther as instrument bandwidth permits to locate the first self-resonance. Use a small signal, record the test level and report the covered range if resonance is beyond it. Check the result again at the actual switching frequency. For the chip, check bias dependence using an appropriate analyzer bias fixture or the specific manufacturer's data.
4. Hold the corresponding converter if effective L is outside **329–564 nH**, if losses are unexplained, or if resonance interferes with the switching band or important harmonics. Confirm the [capacitance checks](ASSEMBLY.md) before startup. The passive duplicates remove the regulator from the measurement but have different lead geometry. For paper-quality correlation also measure bare active windings at the SW and output lands on unpopulated witness boards. Report any loading difference.

## 3. Power one converter

1. Start with row C as a check of the common circuit, then S, A and B. With the supply off, connect only the selected input and return. Leave the load off. Enable is tied to VIN. Set 5.00 V and an initial 0.10 A current limit for an unloaded start. Observe input and output as power is applied. Brief capacitor charging is expected. If current limiting persists, the rail cycles or there is rapid heating, turn off and diagnose before proceeding.
2. Confirm 3.201–3.399 V at the output after settling. Check for overshoot, ripple, instability and abnormal ringing. Probe across the first output capacitor (C2, C5, C8 or C11). For SW use the small exposed window at X 18.575, Y equal to row center minus 0.68 mm. Use a fine probe with a nearby ground on the left end of the adjacent capacitor. Never attach an earth-referenced ground lead to SW. Remove the SW probe for the field scan.
3. Once stable, raise the input current limit in stages as needed, up to about 0.8 A for this test. Step the load through 0.10, 0.25, 0.50 and 0.75 A. Check a 0.25 to 0.75 A load step and the reverse for recovery. Stop for persistent current limiting, lost regulation, repeated restarts, unstable oscillation, rapid local heating or a winding rise of 30 °C. Disconnect power before moving contacts. The regulator current limit does not protect the winding thermally.
4. For each step record input and output voltages **at the pads**, currents, ripple and bandwidth, switching frequency and mode, ambient, winding hotspot and IC temperature. Use separate voltage-sense contacts at the same pads if available. Measure both board faces in still air with calibrated emissivity, or use a fine insulated thermocouple for a separate thermal run. Wait for temperature to settle, e.g. less than 1 °C change in five minutes. Record the time and any failed row. Efficiency in percent is 100 × average output power / average input power. Include contact uncertainty.
5. After the nominal tests repeat at 4.75 and 5.25 V and across load. The nominal B calculation at 2.2 MHz gives about 1.08 A peak-to-peak ripple and 1.29 A peak current. Actual frequency and mode can change. Separate power-save and burst results from steady PWM. Never extrapolate this prototype to a 2 A load.

## 4. Measure pickup

Use a **4 mm mean-diameter** shielded loop with its plane parallel to the board. Place its center over each powered white cross at X 32.40 mm and the row Y above. The cross is deliberately 0.40 mm right of the coil-array center. Reference Z to the center plane of the front copper. Account for mask thickness, loop recess, tilt, local board bow and stage error.

1. Fix cable paths. Measure the receiver floor with the converter off, use consistent resolution bandwidth and record the receiver transfer function. Verify sensitivity with a known field. Flip the loop while preserving the cable path to check magnetic phase reversal. Check electric-field leakage and common-mode pickup with a dummy or shielded control. Target a floor at least 10 dB below the smaller peak. Record calibration uncertainty and position repeatability.
2. At 5 V and 0.75 A in stable PWM, scan local dx and dy from −0.500 through +0.500 mm in 0.125 mm steps. Use Z = 4.50, 4.75, 5.00, 5.25 and 5.50 mm. Positive dy points toward the top edge. **X = 32.40 + dx, Y = row center − dy.** Acquire 9 × 9 × 5 = 405 positions per row. Never recenter on a minimum.
3. Record spectra and the measured switching fundamental at each point. Recover the open-circuit RMS voltage from the calibrated probe, cable, amplifier and termination. Use the same calibration for the noise floor. Save the harmonics and broadband spectra separately. A raw receiver reading into 50 Ω cannot be compared directly to the modeled open-circuit voltage.
4. Retain the C crosshair as the primary sensor location. Also scan over L4 at X 20.35, Y 134 and over both sets of lobes. Extend A and B to ±12 mm in X and ±13 mm in Y at Z = 5 mm and 0.5 mm steps to check whether pickup simply moved. Check for a lower-cost sensor relocation. Repeat with the actual sensor and record its output error or noise without the loop in place.
5. To separate winding geometry from the operating converter, optionally drive one right-hand sample at a time with a small known sinusoidal current through the force pair. Keep all converters off. Control the lead return and use X 80.40. Estimate |M| = Vloop,rms / (2π f Irms) after fixture correction. A passive scan will include fixture coupling. Do not convert powered pickup to mutual inductance without measuring the winding current spectrum.

## 5. Analyze a paired run

Use a fresh copy of [Scan.csv](review/Scan.csv) for each board, input voltage, load and repeat. One file covers four powered scans. For only the primary A/B comparison, use Python 3.10+ from this directory.

```sh
python measure.py template board01.csv --rows AB
# Fill fundamental_Hz, pickup_uVrms, floor_uVrms and mode at each position.
python measure.py score board01.csv
```

Enter positive RMS magnitudes in microvolts and use `PWM` for a steady scan. The script checks completeness, coordinate consistency, finite readings, mode and floor. It refuses an unresolved A/B maximum. Keep raw data for other modes or censored observations. Do not replace them with a zero.

For each board compute **20 log10(max |V_A| / max |V_B|)** from the two independent maxima. Their locations may differ. A result of 10 dB requires a ratio of at least 3.162. Check all four proposed criteria at the nominal operating point.

| Criterion | Target |
| --- | --- |
| Fundamental pickup reduction | At least 10 dB |
| Regulated output on A and B | 3.3 V ±3% |
| Efficiency penalty, ηA − ηB | Less than 1 percentage point |
| Winding hotspot rise in still air | Less than 30 °C |

Use at least five separate boards, randomize measurement order after bring-up and repeat after reseating the probe. Report each paired result, a paired confidence interval, floor, calibration and alignment uncertainty. Treat boards as independent units. The 405 positions on one board are correlated. If uncertainty spans a threshold, report the result as inconclusive. Report S and C efficiency, occupied area and sensor error alongside A and B. The fixed row positions and nearby inactive circuits are possible confounders. Check them by rotating the fixture, repeating against the controls and, before claiming generality, repeating on separate specimens.

