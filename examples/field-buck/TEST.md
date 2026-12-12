# Field Buck · First article and measurement protocol

**Operate one buck at a time.** The four positive inputs and outputs are separate. The powered circuits share ground. The four passive structures float. There is no rated isolation barrier. All external connections use the exposed 3 mm pads. [Fixture.csv](review/Fixture.csv) lists pad centers in mm from the top-left bounding corner, positive right and down as seen from the component side.

Use a current-limited bench supply, electronic load, calibrated DMMs or power analyzer, short-loop oscilloscope probes, a four-wire impedance analyzer, thermal camera and a repeatable small-loop probe fixture. The ADC test needs a 1.8 V SPI host. The instruments and fixture are external. Mount the board with nonmagnetic hardware and keep conductive supports away from both faces.

## Contacts

| Row | 5 V input / GND | 1.8 V output / GND | Passive F+ / F− / S+ / S− | Coil center Y |
|---|---|---|---|---:|
| A | TP1 / TP2 | TP3 / TP4 | TP17 / TP18 / TP19 / TP20 | 27.5 mm |
| B | TP5 / TP6 | TP7 / TP8 | TP21 / TP22 / TP23 / TP24 | 68 mm |
| C | TP9 / TP10 | TP11 / TP12 | TP25 / TP26 / TP27 / TP28 | 108.5 mm |
| D | TP13 / TP14 | TP15 / TP16 | TP29 / TP30 / TP31 / TP32 | 149 mm |

The left windings are centered at X = 35 mm. Their right-column counterparts are centered at X = 109 mm and rotated 180°. Positive force and sense contacts connect to the same coil end. The fixture must keep their leads separate to the pads.

## First article

1. Inspect the seven IC orientations, soldering, winding vias, continuous B/C guards and open D gaps. With power disconnected, check input and output resistance to ground, ground continuity, separate positive rails and the floating passive pairs. Winding terminals should show low DC resistance. Leave TP41 disconnected throughout initial buck tests.
2. Open/short compensate the four-terminal fixture at the contacts. Measure each passive pair's DC resistance, then real and imaginary impedance with small-signal excitation from 100 kHz through 5 MHz, explicitly including 2.4 MHz. Never attach a DC supply to a coupon. Save the complex data and fixture correction. Extract series L as Im(Z)/(2πf) below resonance. The passive fanout contributes residual impedance. Compare the differences among rows before comparing absolute L or DCR with the model.
3. Select A. Start unloaded at 5 V with a conservative current limit, for example 100 mA. Observe startup and check for a regulated 1.8 V output. If the limit engages, investigate before increasing it. Stop on incorrect voltage, oscillation, excess input current or unexpected heating. As a screening gate, investigate any steady-state output outside 1.71–1.89 V.
4. After startup passes, allow adequate input current for the load, for example a 0.4 A input limit. Step through 50, 100, 250 and 500 mA output. Measure both powers at the board pads, ripple at the output capacitor with a short return, actual switching frequency, load-step recovery and stabilized temperature. Keep 500 mA as the upper test target. Do not extrapolate from the IC's standalone current rating. Repeat for B, C and D with power off while moving contacts.
5. Report efficiency as measured output power divided by measured input power. Keep the ADC disconnected during efficiency runs. Record ambient temperature and allow a consistent warm-up or cool-down interval. Compare winding, regulator and guard heating, including at light load.

## Magnetic comparison

At 5 V and 0.5 A after successful bring-up, mount a shielded 4 mm diameter loop parallel to the PCB. Use the marked grid at local X = −26, −25, −24 mm and Y = −3, 0, +3 mm relative to each active center. Target loop-center heights of 0.25, 0.75 and 1.50 mm above the top copper center plane. Measure the true stand-off including solder mask, silk and probe insulation. Skip inaccessible heights and recompute those model positions. Never force the probe against the board. Reverse both local axes on passive copies.

- Measure pickup at each converter's actual fundamental with fixed bandwidth, detector, probe orientation, cable routing and termination. Record the floor with the DUT off. Flag values near the floor as upper bounds. Calibrate the loop transfer function for absolute comparisons. Also record harmonics and scan off-axis for displaced field maxima.
- Use [Measurement-log.csv](review/Measurement-log.csv) for the 108 positions per pass. Repeat on at least three independently assembled boards with three independent fixture reseats. Randomize row order, preserve board identity and use paired comparisons within each board. Reseats are technical repeats.
- At each matched point compute 20 log10(Vrow / VA) from RMS amplitudes. Take the largest value over the 27 points for each row. Report that value, its location, the full maps and uncertainty. An initial research target is C at or below −10 dB and at least 3 dB better than B on the worst-point metric. Treat these as proposed thresholds. Report all efficiency and thermal penalties alongside the field result.
- Test the shared-board assumption. With all power off, drive one passive winding with a calibrated small AC current. Measure transfer into adjacent open passive pairs using a high-impedance receiver, then repeat the local probe reading with a known resistive termination on a neighboring passive pair. During powered runs compare with unused fixture leads removed and attached but undriven. Keep unused converters off. Any change beyond reseat uncertainty calls for a fuller coupling model. These checks cannot fully separate row position from geometry. For publication, replicate with a permuted row order or isolated witness samples.
- Compare C to D to test the circulating-current explanation. If the split control gives a comparable result, investigate capacitive coupling, probe balance and return paths. If B performs as well as C throughout the region, the directional shaping hypothesis lacks support.

## Conducted-noise comparison

The lower section tests how the supply affects ADC readings. It does not measure the local magnetic field. Use the [ADS7042 DCU timing specification](https://www.ti.com/lit/ds/symlink/ads7042.pdf) and a 1.8 V host, keeping host outputs high impedance until the board is powered.

1. With all supplies off, connect **exactly one** 1.8 V source to TP41 using a removable lead. Use TP35 for the linear baseline, then one of TP3, TP7, TP11 or TP15 per converter run. Never parallel outputs or apply 5 V to TP41. Use a short paired return to TP40. Match lead length and routing across tests.
2. For the baseline only, supply 5 V to TP33 with TP34 return. TP35/TP36 serve the ADC only. Do not load the linear regulator with 500 mA. For buck runs disconnect the linear supply and power only the selected row. Keep total converter load including the ADC at or below 0.5 A.
3. Check the actual ADC supply at TP41 and reference at TP42 relative to TP43 using a high-impedance meter. Expect about 1.8 and 1.25 V respectively. The reference requires at least 1.7 V supply. TP42 is monitor-only. U7 drives the ADC input through R9 with C13 at the ADC. The ADC uses its analog supply as conversion reference.
4. Connect SCLK to TP37, read SDO at TP38, drive active-low CS at TP39 and use TP40 ground. For example use 4 MHz SCLK. Provide 16 falling clock edges with CS low on the first frame after power-up for calibration, discard that frame and allow acquisition time. Verify framing with a logic analyzer. A steady code near 2844 is plausible at nominal voltages.
5. Acquire at least 65,536 readings per condition. Repeat at two sample rates, such as 97 and 113 kS/s, and track aliases using the measured switching frequency. Report mean, standard deviation, histogram and spectral spurs with identical processing. Measure rail ripple simultaneously. This DC test includes supply, reference, fixture and ground effects. It cannot establish AC SINAD or ENOB.
