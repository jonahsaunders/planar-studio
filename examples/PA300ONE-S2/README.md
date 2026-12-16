# PA300ONE · S2

**Engineering hold · 16 December 2026**

One custom board for studying a PA300-derived converter and series pulse ignition. **Do not order, energize, apply mains or attach a chamber.** No prototype or plasma was tested. The proposed assembly has open drive and charge paths. The pulse model assumes an active circuit and an insulated secondary that has yet to be built.

[Project](PA300ONE_S2.kicad_pro) · [Schematic PDF](review/schematic.pdf) · [PCB](PA300ONE_S2.kicad_pcb) · [Test record](TESTS.md) · [Manufacturing review](REVIEW.md) · [Prior S1](../PA300ONE-S1/)

![S2 rendered from KiCad. The second core is an envelope with no insulated secondary shown.](review/angle.jpg)

## Auxiliary converters

![Top view of PS1, PS2 and PS3 in the primary services section](review/auxiliary.jpg)

The three numbers are nominal DC output voltages. The simplified KiCad models show the package envelopes and voltage labels. The [TRACO Power TEN 20WIRH series](https://www.tracopower.com/int/series/ten-20wirh) accepts 36–160 V DC and provides input-to-output isolation. Each module is rated at 20 W. On S2 the outputs share `PRI_GND`, so the three rails have the same reference.

| Left to right | Candidate part | Output | Loads on S2 |
| --- | --- | --- | --- |
| PS1 | TEN 20-11011WIRH | 5.1 V · `VHOT` | Primary-side logic, supervision and isolator outputs |
| PS2 | TEN 20-11013WIRH | 15 V · `BIAS` | Main bridge gate drivers U1 and U2 |
| PS3 | TEN 20-11012WIRH | 12 V · `P_12V` | Pilot relay interface J121 and pulse gate driver U205 |

The [equipment register](equipment.csv) calls for separate protected DC feeds. None of these modules accepts 120 V AC. All three remain [unmatched for assembly](review/sourcing-gaps.csv). See the [net assignments](review/pins.csv) for the complete list of loads.

## Isolated copper views

![Four separate copper plots at the same scale](review/layers/stack.png)

All four views look down from the component side, including the back copper. The gray outline and six cutouts provide registration. Silkscreen, mask, components and other copper layers are hidden. Choose PNG for a 4032 × 3440 pixel image or SVG for a closer look at the traces.

| Layer | Copper visible in this view | Image | Vector |
| --- | --- | --- | --- |
| L1 · F.Cu | Component routing, T1 primary section SW_A and the lower-right T2 printed primary | [L1-F_Cu.png](review/layers/L1-F_Cu.png) | [L1-F_Cu.svg](review/layers/L1-F_Cu.svg) |
| L2 · In1.Cu | T1 primary section SW_B, return pours and signal routing | [L2-In1_Cu.png](review/layers/L2-In1_Cu.png) | [L2-In1_Cu.svg](review/layers/L2-In1_Cu.svg) |
| L3 · In2.Cu | T1 secondary section SEC_B, primary return and supply pours | [L3-In2_Cu.png](review/layers/L3-In2_Cu.png) | [L3-In2_Cu.svg](review/layers/L3-In2_Cu.svg) |
| L4 · B.Cu | T1 secondary section SEC_A, rear routing and pulse return | [L4-B_Cu.png](review/layers/L4-B_Cu.png) | [L4-B_Cu.svg](review/layers/L4-B_Cu.svg) |

The [plot script](tools/copper_views.py) uses KiCad 10 and PyMuPDF. It checks the copper geometry and the 798 plated hole symbols against the plot and CAM count. The two unplated USB locating holes are absent from these copper views. These images are for visual review only.

## Second routing pass

**484 × 410 × 2.0 mm** (19.06 × 16.14 × 0.079 in). The outline fits JLCPCB Standard single-board assembly in one orientation. **Full turnkey is blocked.** U4 has 60 narrow QFN lands, 22 placement references lack catalog matches and three magnetic assemblies require custom work. The [supplier review](REVIEW.md) lists the checks still needed.

![Side by side track geometry from both KiCad databases](review/routing.png)

I moved 27 components, retained the connector and mounting positions, and kept all 847 pin assignments. The request path lost four signal vias. New primary return copper extends under the receiver and driver. The pulse feed is 35% shorter. The [route audit](ROUTING.md) gives the length conventions, tradeoffs and remaining discontinuities. **The revised request edge is slower in the transmission-line screen.** No efficiency, EMI or hardware gain has been demonstrated.

## Circuit scope

| Area | S2 implementation | Open issue |
| --- | --- | --- |
| Main stage | Printed T1 windings, rectifier, L1, bank, RP2350 and guard carried over from S0 | No validated live-drive firmware or power rating. |
| Ignition | Charge path, film capacitor, MOSFET, driver, reset diode, suppressor and RC damping | Charge and gate paths are open. The switch model omits nonlinear device behavior. |
| Magnetics | A separate four-turn T2 primary etched on F.Cu | The proposed insulated secondary uses flying leads. Its winding, insulation and terminations are unqualified. |
| Output | Modeled series injection downstream of the bank | The 630 V capacitors and D8 stay on the bank side. J5/J6 cannot accept direct kilovolt pulses. No electrode connector is released. |
| Supervision | U201 transfers the GPIO16 request, U202 shapes the edge, U203 and U204 qualify the two guard inputs, U205 drives the switch. Added both sense clamps and filtering. | Transient testing still predicts sensor rail excursions. Independent physical interruption is missing. |
| Control | [Host model](control/supervisor.py) covers arming, a single request, timeout, transfer, current loss and manual reset. | No hardware output. Several simulator inputs still need actual instrument channels. |

The [schematic](PA300ONE_S2.kicad_sch) shows the additions in sections 16–19. T2 has two board terminals. Only the model has a secondary. Its high-voltage winding stays outside the PCB stack. Remaining conductors, barriers and components still require impulse qualification.

## Equipment boundary

The intended ground installation takes **120 V AC, 60 Hz** through a separate enclosed [TDK-Lambda GENH150-5](https://product.tdk.com/en/search/power/switching-power/prg-power/info?part_no=GENH150-5). Its adjustable output can exceed the 115–125 V DC card range. No AC enters the card. J201/J202 represent a separately protected and interruptible pulse branch. Source limiting, grounding, independent power interruption and discharge remain equipment-level work. The [equipment register](equipment.csv) includes the separate isolated rails, transducers, cooling and chamber.

## Simulation findings

![Calculated waveforms and transfer limits](review/results.png)

The [selected simulation](simulation/selected.json) uses a 120 V initial bank. The modeled open gap peaks at **8.28 kV** with **0.758 µs** above 6 kV. Across the revised bank window, 967 of 972 open-gap cases reached 6–10 kV. Only 165 of 225 threshold fixtures crossed their assumed thresholds. Neither result establishes plasma formation or a sustained arc. The initially discharged [inhibited control](simulation/as_drawn.cir) produces no pulse.

The [test record](TESTS.md) includes power overshoot, timing sensitivity, reverse voltage, sensor faults and the model assumptions. The 230 W benchmark and 300 W ceiling are study parameters. There is no measured output rating.

## Research basis

[Cain, Tomovic and Bond’s FY25 report](https://ntrs.nasa.gov/api/citations/20260008348/downloads/25-1%20Plasma%20Gen%20Supply_Cain_1.pdf) describes a dual-purpose magnetic component. Pages 7–8 discuss brief sparks, unverified transfer, timing variability and stored charge. S2 retains L1 and studies a separate series transformer. This is an independent design hypothesis.

NASA’s [waste-processing comparison](https://ntrs.nasa.gov/api/citations/20220013937/downloads/IAC_2022_State_of_TtG_IAC-22-B3.7_V1.0_STRIVES.pdf) distinguishes OSCAR combustion from plasma gasification. The chamber, process, electrode limits and electrical acceptance criteria remain unknown. NASA’s [pulse ignition study](https://ntrs.nasa.gov/citations/19870062920) explains why breakdown alone does not establish transfer. There is no claim of NASA compatibility or flight qualification.

[Top](review/top.jpg) · [Bottom](review/bottom.jpg) · [Plating and winding map](review/edge-map.svg) · [Pin ledger](review/pins.csv) · [Outstanding issues](review/regression.json)
