# PA300FULL · System review

**A0 is a design study under engineering hold.** Neither the mains assembly nor the plasma load has been built or qualified. Keep the five DNP positions open. There is no authorized operating point. [Board index](README.md) · [Interface data](interfaces.csv) · [Off-board equipment](equipment.csv)

## One outlet, separate power domains

The design target is one protected 120 V AC, 60 Hz equipment inlet in the main enclosure. AC distribution, isolation, fault protection and protective earth belong in a reviewed mains assembly. No AC is routed on M, G or H. **M.J1 and M.J2 are DC only.** A bridge on a 120 V RMS line could charge a capacitor to roughly 170 V at nominal line, outside the converter's 115–125 V DC range.

The [TDK-Lambda GENH150-5](https://www.us.lambda.tdk.com/products/programmable-power/pdf/genesys_1u-half-rack.pdf) is a candidate enclosed half-rack source. Its 85–265 V AC range includes the requested outlet. The published 0–150 V, 0–5 A envelope covers a nominal 120 V DC bus. At 120 V the 5 A ceiling means 600 W, even though the series is rated 750 W. At 300 W output with an assumed 80% converter efficiency, the bus would have to supply 375 W or 3.26 A at 115 V. This establishes steady-state range only.

The source can exceed both the board voltage range and the fault energy budget. A software setpoint, front-panel lock, internal protection or remote OFF alone earns no interruption credit. Verify input/output insulation, allowed floating voltage, startup, line loss and return, protective conductor continuity, inrush, accessible surfaces, overvoltage limiting, current foldback, reverse energy and residual DC with the [GENH manual](https://www.us.lambda.tdk.com/products/programmable-power/pdf/genh_user_manual.pdf) and a qualified system reviewer. A separate DC-rated disconnection and precharge design is outstanding. No cord, breaker or complete enclosure has been sized.

| Domain | Scope | Power and return boundary |
|---|---|---|
| P | Converter primary, guard logic and the transistor side of H.U2 | G.J12 and M.J4.1 share primary 5 V. M.J4.4 needs regulated **15 V ±3% at the drivers**, retained from [B3](../pa300-b3/README.md). **G.J21.2 is a separate 12 V coil rail.** Preserve separate high-current and signal returns to the primary reference. |
| S | Rectified output, G divider/comparator side and pilot | Future isolated sense supply at G.J4/J5. G.J3 measures the bank return. Losing a shared return can defeat both voltage channels. The pilot is a hazardous-domain circuit even at low differential voltage. |
| D | USB-C, RP2350, M.J8 | J3 remains the 5 V controller power input. Standalone operation requires an internal compliant USB-C source or a fully qualified equivalent. No concurrent host feed. No direct connection to P, S or H. |
| H | Remote low-voltage health circuit | Separate isolated local 5 V. H.J1 carries P signals and H.J3 carries S signals. Keep these isolated from the local return and the discharge assembly. |

Candidate primary auxiliary supplies are [MDR-20-5 and MDR-20-12](https://www.meanwell.com/Upload/PDF/MDR-20/MDR-20-SPEC.PDF) and [HDR-30-15](https://www.meanwell.com/Upload/PDF/HDR-30/HDR-30-SPEC.PDF). Their nameplates do not establish dynamic margin or suitability for a floating or impulse-exposed circuit. Keep the outlet and all AC conversion in the main equipment bay. The low-voltage remote supply still needs a qualified isolation and cabling design. Review [IEC 61010-1](https://webstore.iec.ch/en/publication/4279) applicability and all relevant product-specific requirements with the test lab.

## Board-to-board contract

References start over on each assembly. [interfaces.csv](interfaces.csv) accounts for every external CAD pin except M.J7 and two intentionally open USB SBU contacts. It defines intended signal relationships only. It omits wire ratings, connector mating, enclosure feedthroughs and routing. It cannot be used as a build drawing.

| Function | Main enclosure | Remote end or action |
|---|---|---|
| Enable | G.J8 → M.J4.3 with G.J9 as primary return | G.PERMIT ends at M.EXT_EN. Only M.U8 drives M.PERMIT. A stuck receiver remains a hazard. |
| Overvoltage | Two separate pickup paths from M.J5 to G.J1 and J2, return at G.J3 | These monitor the bank. They do not measure the electrode voltage or interrupt load current. |
| External healthy chain | G.J18 pairs 1–2, 3–4, 5–6 | Independent current, cooling and external protection contacts in series. A positive indication is required. Do not bridge missing equipment. |
| Head healthy | G.J19 pins 1 and 2 correspond to H.J1 pins 1 and 2 | H.U2 collector and emitter. G.R29 pulls EXT_OK low with an open return. The signal is unidirectional and cannot identify which contact opened. |
| Pilot | G.J6 and J7 correspond to H.J3 pins 1 and 4 | H.J3 pins 2 and 3 require a mechanically sequenced pilot contact. The contact, external connector and cable are unresolved. A bypass short can mask cable loss. |
| Stop and arm | G.J20 pins 1–2 require a monitored safety chain, pins 3–4 a new momentary arm edge | G.J14–J16 now observe the same nodes. External drive on those lands could bypass a contact. G.J17 is the primary observation return. |
| Power cutoff request | G.J10 exposes SOURCE_OK. G.R34, R35, Q1 and D1 implement a default-low pilot driver at J21. | G.J21 pin 1 is the switched coil return, pin 2 the 12 V clamp rail, pin 3 primary return. No power contact is present. D1 slows release. Do not attribute a microsecond response to a mechanical relay. |
| Head contacts | No USB in the remote head | H.J2 pins 1–2 receive isolated local 5 V and return. Pairs 3–4, 5–6 and 7–8 supervise thermal, flow and module health. H.U1 supervises the rail, Q1 gates the optocoupler and indication. A lit LED cannot prove shutdown. |
| Sustaining output | M.J5/J6 are connected directly to the converter bank | Terminate the design at an **unresolved load-interruption boundary**. No lead from the bank, electrodes or igniter belongs on H. |

## Feedback and control

M.J8 brings low-side signals from **external isolated transducers**. Pin 1 is current through R53 to GPIO29/ADC3. Pin 2 is DGND. Pin 3 is voltage through R54 to GPIO26/ADC0. R55/R56 pull down, C38/C39 filter the inputs. A nominal low-impedance source sees gain 100/101 and a 161 kHz single-pole response. This provides no galvanic barrier or guaranteed rejection at the 130 kHz switching rate. Validate ADC acquisition time, reference error, PWM-correlated noise, aliases, backfeed, cable faults and clamping. The [RP2350 datasheet](https://datasheets.raspberrypi.com/rp2350/rp2350-datasheet.pdf) governs input limits.

A nonzero live-zero sensor range is needed to distinguish disconnected leads from valid zero. No sensor transfer function, filter calibration, real-time control law or drive firmware is approved. The controller cannot override a guard trip. The previous finite logic-test firmware is incompatible with a release. Main R31–R34 remain physically open.

## Energy and interruption

At 340 V the nominal 4.4 µF bank alone stores 0.254 J. The original pair of 990 kΩ bleeder strings in parallel gives a nominal 2.18 s RC time constant. Component tolerances, an open resistor, recharge or another source change the decay. **Elapsed time is not proof of discharge.** Require independent voltage indication, controlled discharge, and verification against single faults.

The [DFM4C study](../pa300-dfm4/REVIEW.md) records 1,280 failed cases out of 3,264 at the higher request. The guard and head additions do not change that energy path. For the existing hypothetical 34 Ω to 375 Ω transition at 300 W, 1.875 mH and 0.5 Ω series loss, define z = 375.5 / (130000 × 0.001875). With zero applied terminal voltage, the first-period average in the new resistance is 300 × (375/34) × (1 − exp(−2z))/(2z) = **1,024.63 W**. With a nonnegative applied terminal voltage the initial inductive energy cannot decay faster in that model. This is a counterexample under specified assumptions, not a measured pulse or a new power rating.

| Open release condition | Required evidence |
|---|---|
| Head and chamber | Gas composition and pressure range, electrode geometry, gap, ignition impulse limits and measured strike, sustain, arc-loss and re-strike waveforms. Agree on instantaneous, rolling and average power windows. |
| Energy control | Redesign against the measured load envelope. Independently verify source and load interruption, discharge and reverse-energy handling with open, short, welded, failed-sensor and loss-of-control faults. |
| Independent protection | Independent trip power and feedback, contactor state monitoring, rail sequencing, inhibited restart, emergency stop, enclosure and cooling faults. Confirm timing at temperature and with real harness parasitics. |
| Isolation and construction | Rated cable assembly, fault-rated protective earth, live-tab cooling and guards, electrical spacings under actual environmental conditions, EMC, insulation testing, thermal and fire review. |
| Production | Approved fabrication stack, parts, controlled mechanical drawings, supplier DFM, inspected prototype and an independent safety review. |

## Component references

[Supply supervisor](https://www.ti.com/lit/ds/symlink/tps3809.pdf) · [VO617A option 6](https://www.vishay.com/docs/83430/vo617a.pdf) · [AO3400A](https://www.aosmd.com/res/datasheets/AO3400A.pdf) · [Gate driver](https://www.ti.com/lit/ds/symlink/ucc27714.pdf) · [Original guard assumptions](../pa300-guard/REVIEW.md)

These are candidate component references. The new head layout uses an 8 mm optical boundary target and 12 mm pilot separation rule. Those CAD rules do not establish creepage, working voltage, reinforced insulation, transient immunity or a safety rating.
