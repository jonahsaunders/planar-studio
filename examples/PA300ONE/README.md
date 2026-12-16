# PA300ONE · S0

**Engineering hold · 16 December 2026**  
One custom PCB for evaluating a PA300-derived converter, supervision and reactor status. **Do not fabricate, energize or connect a chamber.** This revision cannot generate plasma. Four drive links are absent by design. It has no ignition winding, pulser, validated arc controller or independent power interrupter.

[KiCad project](PA300ONE.kicad_pro) · [Schematic](review/schematic.pdf) · [PCB](PA300ONE.kicad_pcb) · [Sidewall drawing](review/edge-map.svg) · [Test results](review/checks.json) · [Manufacturing review](MANUFACTURING.md)

![PA300ONE angled view from the KiCad layout](review/angle.jpg)

## What changed on the card

The [PA300-derived main stage](../PA300FULL/01-Main/) and [combined guard and monitor](../PA300FULL/02-GuardMonitor/) now share one schematic, one PCB outline and one parts list. The separate projects remain intact. The guard references start at 101. Its three status contacts now use a monitored resistance loop. The earlier harness is incompatible.

| Area | Implemented on S0 | Open issue |
| --- | --- | --- |
| Upper left | USB-C, RP2350, isolated logic transfer, two bridge legs | R31–R34 stay open. No live drive firmware or verified closed-loop regulation. |
| Upper center and right | Planar T1 windings, rectification, L1 footprint and output capacitor bank | Insulation system, magnetic builds, thermal limits and stored-energy interruption remain open. |
| Lower left | PS1–PS3 supply 5.1 V logic, 15 V drive and 12 V pilot power | DC input branch protection, rail margins at load, shutdown order and inrush remain external review items. |
| Lower center | J122, U114–U117, Q102–Q104 and a supervised contact loop | The contact model makes assumptions about resistors, harnesses and faults. No safety rating. |
| Lower right | Two divider channels, cable pilot, guard request latches and isolated signal transfer | A request alone cannot interrupt hazardous power. Shared return faults, trip latency and welded contacts remain open. |

![Top view](review/top.jpg)

## The wall outlet is the equipment input

The proposed ground installation takes **120 V AC, 60 Hz**. An enclosed [TDK-Lambda GENH150-5](https://product.tdk.com/en/search/power/switching-power/prg-power/info?part_no=GENH150-5) is the candidate front end. Its published 85–265 V AC input covers the outlet. Its adjustable 0–150 V, 0–5 A output exceeds this board's limits. The card requires **regulated 115–125 V DC**. **Never apply AC or raw rectified mains to the card.**

At 120 V DC, the source's 5 A ceiling gives 600 W. At 115 V DC, a 300 W load and three 20 W auxiliary loads, each at an assumed 80% conversion efficiency, imply 3.91 A. This first estimate excludes startup, faults, peak switching demand, the separate isolated rails, cooling and peripherals. It cannot size the inlet, validate isolation or establish operating power. Review the [supply manual](https://www.us.lambda.tdk.com/products/programmable-power/pdf/genh_user_manual.pdf) and [equipment register](equipment.csv). Independent limiting, source interruption, discharge, branch protection, protective bonding and external services remain essential.

The [schematic](review/schematic.pdf) includes the equipment boundary in section 15. Only the custom board is laid out. The enclosed line supply, separate isolated supplies, protection equipment and physical reactor are outside the board order.

## Why this cannot replace Cain’s supply yet

Nathaniel Cain, Stefan Tomovic and Chris Bond describe [NASA KSC-14624](https://ntrs.nasa.gov/citations/20260008348) in their [FY25 report](https://ntrs.nasa.gov/api/citations/20260008348/downloads/25-1%20Plasma%20Gen%20Supply_Cain_1.pdf). Page 2 describes a DC-fed converter with a dual-purpose smoothing choke and pulse transformer. Page 7 reports brief sparks in laboratory experiments and leaves sustained-arc transfer for further testing. S0 has a two-terminal choke. The pulser, pulse containment, ignition-to-run transfer and reactor acceptance tests are absent.

NASA's [trash-to-gas comparison](https://ntrs.nasa.gov/api/citations/20220013937/downloads/IAC_2022_State_of_TtG_IAC-22-B3.7_V1.0_STRIVES.pdf) describes OSCAR combustion and Plas-Gas separately. The application name does not establish a chamber load. A replacement specification needs the actual process, gas and pressure envelope, electrode geometry, dielectric limits, ignition and sustain waveforms, load transients and thermal duty. No chamber operating point was assumed.

At 300 W, a 375 Ω resistor would require 335.4 V, above the nominal 325 V comparison level. The output bank alone stores 0.254 J at 340 V. The [ideal DC table](review/ideal-dc.csv) and the [earlier inductor-only counterexample](../PA300FULL/SYSTEM.md#energy-and-interruption) explain why the design cannot guarantee a hard 300 W ceiling. The simplified 34 Ω to 375 Ω step gives about 1,025 W in one switching period under those assumptions. This is a screening calculation, not a measured waveform or a prediction of this board's plasma performance.

## Physical and electrical review

![Plate and fence coordinates derived from the PCB](review/edge-map.svg)

- The eight rows contain 86 plated through vias. Digital, primary and secondary returns remain distinct. The drawing enlarges via symbols. Their actual diameters and coordinates are in [fences.csv](fences.csv). These rows do not establish EMC performance or insulation compliance.
- The two enclosure rails carry six selective ENIG sidewall requests. The tab gaps, ends and slots stay out of the plating request. The two rails are separate in the PCB netlist.
- The black mask, white legends, alignment marks and metallic accents are a visual treatment. Radiation, vacuum, vibration, outgassing, materials, thermal cycling, workmanship and flight qualification are unverified. The 3D views use simplified mechanical envelopes.

[Interface and fault analysis](INTERFACES.md) · [Bottom view](review/bottom.jpg) · [KiCad sources and exports](MANUFACTURING.md#reproduce-the-review)
