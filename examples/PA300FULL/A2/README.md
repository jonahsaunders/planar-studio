# PA300FULL A2 engineering review

**Disposition on 16 December 2026 — hold for redesign.** Two board projects and one equipment-level drawing describe the electronics. The load interface stays open. No prototype has been built, tested, ordered or qualified. The 300 W target is conditional.

[Board set and plating drawing](PA300FULL-A2.pdf) · [System schematic](PA300FULL_System.pdf) · [Pin assignments](interfaces.csv) · [Equipment outside the PCB order](equipment.csv) · [Check results](checks.json)

## What the NASA reference establishes

The [original PA300 references](../../planar-plasma-300w/documents/sources.md) identify [KSC-14624](https://ntrs.nasa.gov/citations/20260008348), the FY25 follow-up by Cain, Tomovic and Bond. [The report](https://ntrs.nasa.gov/api/citations/20260008348/downloads/25-1%20Plasma%20Gen%20Supply_Cain_1.pdf) describes a laboratory research supply. Waste gasification is one intended use. The report does not identify an OSCAR reactor, provide its electrical acceptance limits or establish that this converter is a drop-in replacement.

| Evidence in KSC-14624 | Consequence for PA300FULL |
|---|---|
| Page 2, Figure 1 and architecture | The NASA source used 120 V **DC** and a secondary choke that also acted as a pulse transformer. This main board has only L1.1 and L1.2. There is no ignition winding, pulser, handover or independent pulse containment. |
| Page 2, Figure 1 and pages 5–6 | NASA reports 300 W for at most ten seconds given its thermal limits. The efficiency point used a 270 Ω resistor. Its temperature and efficiency results cannot transfer to M or to a plasma load. |
| Page 7, Figure 9 | The reported 6 kV sparks started some experiments. A sustained arc after the spark remained a proposed test. No ignition voltage or duration can be inferred for the proposed chamber. |
| Pages 3–5 and 8 | Insulation failures, rectifier stress, hot components, pulse repeatability and controller behavior all warrant separate review. The PA300 PCB has its own magnetic, insulation, protection and firmware requirements. |

The intended application is **OSCAR-related waste-to-gas research**. [NASA’s OSCAR overview](https://ntrs.nasa.gov/citations/20210018485) describes a thermochemical process with igniters. NASA also describes [plasma-assisted trash conversion](https://ntrs.nasa.gov/citations/20210024444) as a research effort. An igniter in a process flow drawing does not specify a plasma arc load. The NTRS paper and the application name do not establish the actual gas, pressure, electrode geometry, waveform, chamber insulation or discharge stability. Keep both electrical and process approval open.

## Physical integration

| Area | Actual A2 connection | Limitation |
|---|---|---|
| Main electronics bay | Retain the [A1 main converter](../01-Main/) and mount the [A2 combined board](../02-GuardMonitor/) separately. | No enclosure layout, harness rating, thermal path or installation is approved. |
| Protected supply | [TDK-Lambda GENH150-5](https://www.us.lambda.tdk.com/products/programmable-power/pdf/genesys_1u-half-rack.pdf) is the candidate source between 120 V AC equipment power and the protected 115–125 V DC bus. | Its adjustable range can exceed the board limit. Review isolation, external limiting, line faults, precharge, grounding, interrupt ratings and the [manual](https://www.us.lambda.tdk.com/products/programmable-power/pdf/genh_user_manual.pdf). AC must stay off both boards. |
| Primary domain P | G.J8 requests enable at M.J4.3. M.U8 receives it. G.J21 switches a pilot coil. The M driver bias is 15 V and the pilot coil rail is 12 V. | Separate the two voltages and keep the small-signal and power returns distinct in the harness. The 5 V logic path needs a measured voltage and timing budget. The coil driver cannot break bus or load current. |
| Output domain S | M.J5 and M.J6 feed the existing voltage-sense network at G.J1–J3. G.J4 and J5 supply isolated logic. G.J6 and J7 terminate a separate remote pilot contact. | A shared sense return is vulnerable. The pilot is at output potential. A remote pilot cable requires fault protection, rated insulation and mechanical sequencing. |
| Controller domain D | M.J3 USB-C powers the controller. M.J8 terminates current and voltage feedback. | Neither the isolated transducers nor a validated control loop is present. Keep the original five DNP positions open, including M.R31–R34. |
| Reactor status H | G.J22 accepts local isolated supply and remote temperature, flow and module contacts. U14 supervises that supply at G. U15 returns combined health to the P side. | Local supervision cannot prove cable integrity, chamber conditions or an arc. H requires separate insulation from the S pilot and all hazardous paths. |
| Reactor power | No qualified load output beyond the bank. The status circuit carries no electrode current. | A purpose-designed protected power interface must isolate the conversion, sensing and storage circuits from ignition transients. Do not attach a pulser to M.J5/J6, M.J7, G or its sensor cabling. |

At 300 W and assumed 80% efficiency, the DC source would need about 3.26 A at 115 V before auxiliary loads. This comparison only tests steady-state source range. The [equipment list](equipment.csv) carries distinct entries for primary, output, digital and status supplies, interruption, containment, controllers and process equipment. No AC distribution design or safety claim follows from selecting a bench supply.

### How the old boards map onto G

| A1 reference | A2 disposition |
|---|---|
| Guard J19 and head J1 | Removed. The U15 collector joins MON_OK on the board and the emitter returns EXT_OK. |
| Head J2 | G.J22. Pins 1–2 are the local H rail. The remaining pairs correspond to temperature, flow and module status. |
| Head J3 | Removed along with its pass-through tracks. The separately sequenced chamber pilot now terminates at G.J6 and G.J7. |
| Head U1, U2, Q1, R1–R3, C1, D1 | G.U14, U15, Q2, R36–R38, C22 and D2 respectively. |
| Guard J14–J17 | Observation lands. Their signals are already connected on G. |

The status optocoupler, supply supervisor and indicator moved into the cabinet. The physical sensors and pilot remain at the reactor. This removes three connectors and one PCBA. It trades the old remote supervisor for more external contact wiring and a longer exposed loop. Cable faults, noise immunity and remote failures require a fresh review. The former guard and head boards are retained for comparison only.

## What failed

**Power target.** [Ideal DC loads](loads.csv) use the resistance values in Figure 6 and prior project models. They calculate the voltage and current required to deliver 300 W by treating each value as fixed resistance. They do not predict output capability or reproduce NASA measurements. The reference voltage of 2.5 V and two 6 × 43 kΩ plus 2 kΩ chains put the nominal comparison at 325 V. That is a request to inhibit, with delay and tolerance. It imposes no hard clamp.

| Assumed resistance | Required voltage | Required current | Margin to nominal trip |
|---|---:|---:|---:|
| 68 Ω | 142.83 V | 2.100 A | 182.17 V |
| 270 Ω | 284.60 V | 1.054 A | 40.40 V |
| 375 Ω | 335.41 V | 0.894 A | **−10.41 V** |

The 300 W curve intersects the nominal trip at 352.08 Ω. Do not raise the threshold to force a fit. The earlier 34 Ω to 375 Ω transition also predicts 1,024.63 W average in the first switching period under its [stated assumptions](../SYSTEM.md#energy-and-interruption). That model gives the applied source zero volts during decay. Stored energy is enough to cause the violation. The nominal 4.4 µF bank alone holds 0.254 J at 340 V. Independent energy isolation and verified discharge are required even after a stop request.

**Fault coverage.** [Contact continuity analysis](contact-faults.csv) evaluates all 15 unordered pairs among the six J22 status conductors, with one ideal short and one contact opening at a time. Thirteen pairs can mask at least one opening. This is a coverage gap, not a probability. A bypassed pilot, failed optical return, false healthy report or welded actuator can also remain undetected. G cannot serve as the sole protection layer. A separate monitored system must sense faults and interrupt energy independently of these contacts, the RP2350 and the pilot driver. The [guard study](../../pa300-guard/REVIEW.md) also records weak logic margin under assumed lead and ground errors. Re-evaluate actual M and G together.

## Fabrication review

[![Selective plating intent for the combined board](edge-map.png)](edge-map.csv)

The new G board is 194 × 86 mm with 4 mm corner chamfers, four 3.2 mm mounting holes, three fiducials and a nominal 1.60 mm four-layer stack. It uses black mask, white silk and ENIG. Its 16,684 mm² bounding rectangle is 41.13% smaller than the two former rectangles combined. The two-board set including M shrinks by about 11.0% on the same basis.

- **G only.** [JLCPCB requests](https://jlcpcb.com/help/article/pcb-design-instructions-for-edge-plating) an annotated map or layer, an edge-plating option and a fabrication remark. Proposed remark for review only — “G A2 only. Selective ENIG on eight long-edge segments per edge-map.png and User.1. Keep gaps, ends and chamfers unplated. Confirm tab locations and isolation before processing.”
- **Geometry.** Both outer copper and mask layers carry the eight isolated wrap rectangles. Gerber positions use the lower left datum. The 260 mm total is a drawing request. A renderer shows the face strips but cannot certify wall metal. All segments are floating. No grounding, shielding or safety credit is assigned. The factory must confirm whether its process accepts the geometry, finish and isolation constraints.
- **Spacing.** The project retains the 10 mm primary to output and 5 mm upper-divider design targets, adds an 8 mm H-to-other-net rule and a 12 mm H-to-pilot rule, and requests 8 mm between named nets and the floating strips. Only netless copper graphics may extend over the edge. Evaluate creepage, flashover, accessible floating metal, pollution, impulse, altitude, actual etched widths and the mounting hardware independently. Remove the wrap if those constraints cannot be met.
- **M only.** The original 484 × 160 mm converter retains its distinct stack, transformer openings and edge pattern. Review [main-specific manufacturing issues](../ASSEMBLY.md) including U4 fill and stencil, magnetics, plating, USB fit and cooling. Never apply G's map to M.
- **Assembly.** [Parts ledger](parts.csv) includes all 254 features. The 199 candidate placements comprise 173 SMT and 26 THT. [13 lack a confirmed candidate code](gaps.csv). U15 needs the [specific 10.16 mm lead form](https://www.vishay.com/docs/83430/vo617a.pdf). Confirm placement rotation, polarity, forming, solder process, pilot relay behavior and actual stock. Components U7 and J21 use simplified local 3D envelopes. BOM and CPL pairs are board-specific and on hold.

## Required evidence to consider release

1. A controlled reactor interface specification with process medium, pressure and flow ranges, electrode geometry, insulation, strike envelope, current limits, measured voltage and current waveforms through transition, arc loss, faults and recovery. Define continuous and intermittent duty separately.
2. Independent process review including pressure containment, gas supply, ventilation, hazardous reaction products, shutdown, cooling, cable handling and interlocked access. A healthy contact alone does not implement these functions.
3. A new ignition and handover design reviewed together with the DC stage, output energy management, transducers and separation barriers. The new design must resolve both documented power failures with measured limits. The NASA spark result cannot serve as a chamber specification.
4. Qualified interrupt hardware with monitored feedback, safe startup and restart behavior, calibrated controls, measured timing and thermal limits, verified discharge and fault containment under single failures.
5. Controlled mechanical and harness drawings, traceable components, prototype inspection, safety assessment, supplier acceptance and measured validation. The project contains no production release or flight qualification.

## Reproduction

Use a working copy with KiCad 10, its matching pcbnew Python and kicad-cli on PATH. Review used KiCad 10.0.6. From the PA300FULL directory run the following.

```sh
python tools/interconnect.py
python tools/combined.py --export
```

The first command regenerates the schematic-only project from the pin contract and functional groups. The second refreshes G's review exports and checks both boards and the system. Without the export flag it uses the saved CAM sets and refreshes the A2 evidence. Run after saving zone fills. The source comparison checks each board against its exported netlist. The assembly check compares footprints, DNP state and reference sets. CAM checks compare outline loops, paste flashes and drill hits, and test the outer copper and mask regions against the eight spans. They do not qualify the manufactured edges. The settled latch model checks 131,072 states and 13 recovery sequences. It assumes valid logic levels, ideal components and instantaneous settled inputs. It cannot establish timing or physical protection.

Each project includes a Backplane entry. The review uses [KiStack's position conversion](../tools/convert_position.py) with the [MIT notice](../tools/KiStack-MIT.txt). Layout, ERC, DRC and visualization used native KiCad tooling. No live Backplane IPC session was available. The [A1 documentation](../A1.md) applies to the older three-board variant.
