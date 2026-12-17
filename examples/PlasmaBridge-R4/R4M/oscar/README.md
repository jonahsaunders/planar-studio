# OSCAR reference study · Ground records only

**Decision for PlasmaBridge R4M, 17 December 2026.** Use OSCAR as a reference for thermal process observations. There is no established electrical, software, mechanical or safety interface between PlasmaBridge and NASA equipment. Do not connect the board to a heater, reactor, sensor harness, flight system or power source. This project is independent of NASA.

[Offline data viewer](../review/index.html) · [Interfaces requiring review](interface-review.csv) · [Reference index](sources.csv) · [Synthetic record](synthetic.csv) · [CSV header](headers.csv)

## Which system is being compared?

| Public reference | Evidence | Design consequence |
| --- | --- | --- |
| [NASA OSCAR overview](https://www.nasa.gov/oscar-orbital-syngas-commodity-augmentation-reactor/) | OSCAR is a thermal waste conversion experiment. NASA describes distinct first and second flight processes. | Identify the particular rig and revision. A shared acronym cannot establish electrical compatibility. |
| [Cauvel, *Powering OSCAR*](https://ntrs.nasa.gov/citations/20190027619), Figure 1 and heater controls | The earlier ground setup describes six heaters, including three cartridge heaters, and NI cDAQ with LabVIEW. | Heater roles are distinct. Instrument supply rails in a wiring figure do not establish heater ratings. The six-channel count applies to this report. |
| [Pitts et al., ICES 2022-005](https://ntrs.nasa.gov/citations/20220009118), data acquisition and Figure 4 | Reactor cartridges supplied ignition. The NI system logged commands, timestamps, pressures and temperatures at four axial locations. The report distinguishes commands and observed events. | Accept independently recorded, synchronized data. A command flag cannot establish delivered energy, ignition, material conversion or safe shutdown. |
| [NASA technology comparison](https://ntrs.nasa.gov/citations/20220013937), slide 23 | The comparison gives 1.18 kW for the OSCAR system and separate entries for plasma gasification and plasma pyrolysis. The reported 0.30 kW entry belongs to plasma pyrolysis. | The system figure gives no individual heater voltage, current, power tolerance or load characteristic. PlasmaBridge's 300 W analytical screen is unrelated to the rating of an OSCAR cartridge. Combining several cards to match the number has no engineering basis. |
| [KSC induction research](https://ntrs.nasa.gov/citations/20210024446) | This activity studied another heating approach. | It establishes no interchangeable high-voltage interface. |
| [ICES 2024 logistics overview](https://ntrs.nasa.gov/citations/20240004481), section E, page 12 | As of the design stage described in that paper, OSCAR-FS was a ground concept aimed at a demonstration longer than 30 days. | An endurance campaign requires separate evidence for clock continuity, storage, calibration, failure recovery and thermal life. The published goal is not evidence of a completed run. |

The [pressure observations](pressure-observations.csv) are four published summary values from Table 4 of the 2022 report. Each campaign had one flight observation and three corresponding laboratory observations. Flight loads and operating conditions differed. The table cannot supply design pressures, permissible pressure excursions, alarm levels or a control model. No NASA raw traces or approved interface-control drawings were available here.

## Ground integration boundary

| Function | Responsibility |
| --- | --- |
| Reactor and thermal equipment | The owner identifies the revision, pressure boundary, heater construction, approved power system and independent limits. Heater switching, gas handling and interlocks stay outside R4M. |
| Instrumentation | The responsible laboratory supplies calibrated measurements and timing provenance. The interchange reads a normalized record after acquisition. There is no control path or live NI connection. |
| PlasmaBridge | The physical controller, plasma converter and shot path remain inhibited. The PCB has no dedicated four-channel thermocouple front end, cold-junction compensation, qualified pressure measurement or approved heater branch. Neither the upstream voltage dividers nor the generic head contacts replace those instruments. |
| Evidence | Retain the original dataset, export mapping, units, sensor order, uncertainty, calibration identifiers, tap location, pressure basis, equipment IDs and a clock-alignment record. A separately reviewed mass balance and gas analysis are necessary to assess conversion. |

For an actual installation, the key missing document is a revision-controlled interface package. It must identify each heater's part number, channel grouping, cold and hot load characteristics, electrical supply and isolation, limits and independent shutdown requirements. It must also identify the sensor interfaces, harness, mechanical boundaries and safety authority. The [11 open items](interface-review.csv) cover the required disciplines. Keep sensitive drawings and logs in an appropriately controlled workspace.

An oxygen-enriched system needs a qualified oxygen compatibility and hazard review covering material choices, cleaning, credible ignition mechanisms, containment, off-gas and protection. See NASA's [oxygen compatibility assessment guide](https://ntrs.nasa.gov/citations/20070022345). Applicability of [NASA-STD-6001](https://standards.nasa.gov/standard/nasa/nasa-std-6001), [NASA-STD-8739.6](https://standards.nasa.gov/standard/NASA/NASA-STD-87396) and any project-specific requirements must come from the responsible authority. The project makes no standards-compliance, NASA approval or flight-readiness claim.

## Using an existing data export

Open the downloaded [R4M viewer](../review/index.html?raw=true) locally. Its **Open local CSV** control reads an existing record without uploading it. **Save example CSV** exports the synthetic parser fixture. The viewer is independent of the PCB. It has no NI driver, TDMS decoder, live control, relay output, actuator or network data path.

Use the header order in the [synthetic example](synthetic.csv). Keep the export mapping with the original acquisition record.

| CSV columns | Meaning |
| --- | --- |
| `time_s` | Elapsed seconds on a uniform grid |
| `event`, `heater_cmd` | Separate 0 or 1 flags for the reference event and command |
| `pressure_kPa` | Pressure in kPa. Document the reference and tap location separately. |
| `tc1_C` through `tc4_C` | Four temperatures in °C in documented axial order |
| `valid` | Quality flag, 1 for every retained sample |
| `heater_V`, `heater_A` | Optional paired voltage and current. Record polarity for the signed integral. |

1. Use a copy of an existing calibrated export. Map one event, one heater command and one pressure channel to the supplied headers. Identify the actual channel names separately. Preserve originals. Multiple heater channels can be reviewed as separate windows or exports. Do not combine asynchronous records by row index.
2. Use elapsed seconds, pressure in kPa and four temperatures in °C in documented axial order. The pressure reference must be declared separately. Event and command are separate binary flags. The quality bit must be 1 on every row. The electrical pair is optional. Remove **both columns** if voltage and current have not been measured together.
3. The input contract requires a uniform time grid, strictly increasing nonnegative timestamps and exactly one complete interval for each flag with both flags low at each endpoint. The first step defines the period. Subsequent intervals must match to 10 parts per million. These are parser assumptions for this comparison. They are not NASA acquisition requirements or a detector for missing data at a uniformly reduced sample rate.
4. Review time offset, command duration, maximum temperature spread across the four locations, pressure extrema and optional electrical energy. Positive and negative power contribute to the signed integral. Energy uses trapezoids over the entire sampled window and needs aligned instantaneous V and A, or suitable DC measurements. Averaged or RMS readings are insufficient for switched signals. The result does not estimate thermal efficiency, fault latency or system input power.

The browser accepts at most 100,000 samples and 16 MiB. The Node reader streams one window without keeping a plot buffer and records the file's SHA-256. It does not verify operator identity, certification, instrumentation accuracy or input provenance. A record can pass these checks and still be unfit for engineering use.

```sh
node source/oscar_review.mjs R4M/oscar/synthetic.csv
```

From the PlasmaBridge-R4 directory, this fixture yields 241 samples over 60 seconds at 0.25-second spacing, a two-second event-to-command offset, a 23-second command and a 28.75 J signed integral. These are invented low-energy software test values with no operational significance. All outcomes retain **HOLD**.
