# PA300R · source interface R0

For the later [OSCAR ground reference and offline data review](../PlasmaBridge-R4/R4M/oscar/README.md), see PlasmaBridge R4M. PA300R is a separate plasma study. Neither project establishes a direct interface to NASA equipment.

A ground-up study of a 120 V AC laboratory power system for plasma research. R0 implements a **low-voltage command and measurement card** and models the source with resistive loads. It is a separate design from [PA300FULL](../PA300FULL/). Neither its hardware nor its harness is interchangeable with that project.

> [!CAUTION]
> **Engineering hold. This is not a working plasma generator.** Do not order, assemble or energize. Use the simulation files for evaluation. The card has no mains, high-voltage, ignition, electrode, protection or live enable interface. Its connectors share a common return. Never connect them to a wall outlet, power output or live programming port.

[KiCad project](01-Interface/PA300R.kicad_pro) · [Circuit PDF](01-Interface/review/schematic.pdf) · [System study](system.png) · [Assembly review](01-Interface/review/) · [Check results](checks.json)

[![Native KiCad perspective rendering of the black and gold PA300R source interface](01-Interface/review/angle.jpg)](01-Interface/review/top.jpg)

[Top view](01-Interface/review/top.jpg) · [Reverse](01-Interface/review/back.jpg) · [Layout](01-Interface/PA300R.kicad_pcb) · [Schematic](01-Interface/PA300R.kicad_sch)

## Which NASA project is the reference?

[NASA's trash-to-gas comparison, slide 12 and the following technology table](https://ntrs.nasa.gov/api/citations/20220013937/downloads/IAC_2022_State_of_TtG_IAC-22-B3.7_V1.0_STRIVES.pdf) identifies **OSCAR** as an oxygen-enriched combustion system. **Plas-Gas** is a separate plasma gasification program. No published evidence reviewed here establishes an electrical interface called “OSCAR plasma.” This study follows the plasma research goal. It assumes no compatibility with an OSCAR chamber.

- [Nathaniel Cain and Christopher Bond's FY23 project](https://ntrs.nasa.gov/citations/20240000528) studied a general research supply for several uses, including waste gasification.
- [Cain, Tomovic and Bond's FY25 follow-up, KSC-14624](https://ntrs.nasa.gov/citations/20260008348), [report PDF](https://ntrs.nasa.gov/api/citations/20260008348/downloads/25-1%20Plasma%20Gen%20Supply_Cain_1.pdf), describes a **120 V DC** full-bridge converter. The output magnetic component served both smoothing and ignition functions. Figure 1 limits its reported 300 W operation to ten seconds. Figure 6 reports efficiency on resistors. Page 7 describes brief sparks and leaves spark-to-arc transition for future verification. Those results establish neither a continuous arc rating nor a reactor specification.
- [KSC's plasma waste work](https://ntrs.nasa.gov/citations/20210020379) and [KSC-14375](https://ntrs.nasa.gov/citations/20210024444) establish the research context. The second describes a reduced-pressure process with combustible and toxic products. The chamber, process controls, containment and exhaust require their own engineering and safety assessment.

## Architecture and boundaries

![Source candidate, missing reactor functions and signal simulation](system.png)

This is a laboratory alternative to replicating the space prototype. Compare the **two mutually exclusive paths** below.

| Path | Conversion | Status |
|---|---|---|
| [Earlier PA300FULL](../PA300FULL/A2/) | Enclosed AC/DC source proposed for the 115–125 V DC input of a custom full bridge | Drive links remain open. It has no ignition path. |
| PA300R | Evaluate an enclosed, current-regulated AC/DC instrument as the entire DC source, dispensing with the intermediate full bridge for the load study | Its user interface is modeled. No source has been purchased, connected or qualified. |

The R0 source candidate is the [TDK-Lambda GENH300-2.5](https://product.tdk.com/en/search/power/switching-power/prg-power/info?part_no=GENH300-2.5), with the **optional IS510** interface subject to supplier confirmation. Its published 85–265 V AC input includes a US 120 V outlet. The 0–300 V, 0–2.5 A nameplate covers the two resistive reference points on paper. Its full capability is 750 W. **Do not feed this instrument's output into PA300FULL.** It can exceed the earlier board's input rating.

The [Genesys manual](https://www.us.lambda.tdk.com/products/programmable-power/pdf/genh_user_manual.pdf) distinguishes the isolated analog option from hazardous terminals on the standard interface. Its isolation and grounding provisions require review in the complete installation. Sections 3.9.5–6 address load transients and hazardous connections. A programmable source may be unsuitable for negative differential resistance, extinction, re-strike or reverse energy. No pulse may be applied to this source. Procurement requires written compatibility with the controlled dynamic load or selection of a matched plasma source and head instead.

| Function | R0 disposition | Evidence needed |
|---|---|---|
| 120 V AC input | Enclosed source only. No custom PCB carries mains. | Facility and equipment ratings, auxiliary power, protective earth, fault clearing, inrush, heat removal and enclosure review. |
| Source commands and readback | PA300R, low-voltage signals only. Simulated with the 0–5 V option's nominal impedances. | Interface revision, fail behavior, input protection, calibration, cable integrity, reference error, off-state behavior and loss of power tests. |
| Independent protection | No part of PA300R implements it. | Separately monitored interruption, energy management, verified discharge, welded contact detection, deliberate reset and restart prevention. |
| Reactor and ignition | **Interface open.** No substitute head or assumed gap. | A controlled reactor specification and measured operating envelope. See the [reactor data request](reactor-interface.md). |
| Instrumentation | Slow command and source readback only. | Independent load-side voltage and current data, sensor isolation, pulse withstand and fault detection with defined response time. |

## The board

The board uses a 2.5 V [REF3125](https://www.ti.com/lit/ds/symlink/ref31.pdf) and two [TLV9002](https://www.ti.com/lit/ds/symlink/tlv9002.pdf) dual op amps. U2 conditions independent requests. U3 buffers attenuated monitor signals. The interface has no digital control, isolation barrier or self-test. The 5 V LED indicates rail presence only. The following are **simulation ports**, with no approved equipment harness.

| Port | Function | Electrical model |
|---|---|---|
| J1 | Local supply | Nominal regulated 5 V, common return. No reverse or surge protection. |
| J2 | Request reference and inputs | Bounded, low-impedance signals from 0 to 2.5 V. Open input pull-downs request nominal zero. Offset or a failed component can still issue a positive request. |
| J3 | Source simulator | Two command outputs modeled against 1 MΩ each and two readbacks with 100 Ω source resistance. No safety or enable pins. |
| J4 | Acquisition | Two filtered half-scale outputs for a high-impedance recorder. The modeled pole is about 3.18 kHz. It cannot capture an ignition pulse. |

See [pin map](01-Interface/review/pins.csv) and [parts ledger](01-Interface/review/population.csv). The shunt at each command output is 100 kΩ. Each readback divider presents 200 kΩ nominal at DC, above the manual's 100 kΩ recommendation in section 8.2.1. The modeled instrument is absent from the assembly BOM.

## What the models show

The **300 W** column is a calculation using resistance values from the literature or earlier studies. It is not an operating instruction. The R0 command span was deliberately reduced to study headroom. No resistive model establishes plasma behavior.

| Load | Voltage and current required for 300 W | Source nameplate covers point | Ideal R0 at maximum modeled requests |
|---|---|---|---|
| 68 Ω · KSC Figure 6 | 142.83 V, 2.100 A | Yes | 69.51 W, current-limited |
| 270 Ω · KSC Figure 6 | 284.60 V, 1.054 A | Yes | 248.89 W, voltage-limited |
| 34 Ω · earlier model | 101.00 V, 2.970 A | No | 34.75 W |
| 375 Ω · earlier model | 335.41 V, 0.894 A | No | 179.20 W |

- The [DC study](load-study.csv) predicts **262.09 W** peak near 256.4 Ω, using ideal constant-current and constant-voltage limiting. Across 512 combinations per channel the combined upper product is **285.04 W**. Assumptions include ±1% resistors, ±0.5% reference, ±3 mV offset and an additional ±1% full-scale programming error. These illustrative bounds omit startup, faults, thermal drift and dynamics. They provide no safety guarantee.
- **Failed single-fault test.** A full-scale voltage request at the nominal maximum current request permits 303.31 W in this static model at the corresponding crossover. The supply can deliver far more if both channels fail. Analog scaling cannot enforce a 300 W safety limit.
- The [ngspice circuit](simulation/signal.cir) comes from the pin map and component values. It tests low-voltage steps, timing, attenuation and channel independence. [Trace samples](simulation/response.csv) use an ideal reference and a generic linear amplifier with one pole. The model omits supply sequencing, saturation, cable parasitics, device limits and the indicator load. No AC, arc or plasma simulation is implied.

## PCB assembly review

The 100 × 72 mm four-layer board has 4 mm corner cuts, M3 mounting holes, three fiducials, black mask, white legend and six exposed grounded gold strips on each face. These are ENIG face features inside the outline. **No sidewall plating is requested.** The style carries no environmental or spaceflight qualification.

- [JLCPCB standard assembly capabilities](https://jlcpcb.com/capabilities/pcb-assembly-capabilities) include the nominal board size. Confirm the 1.6 mm stack, planes, annular rings, edge clearances, exposed copper, solder process and support rails with the factory.
- [BOM](01-Interface/review/BOM-HOLD.csv) and [CPL](01-Interface/review/CPL-HOLD.csv) cover 32 SMT and four through-hole placements across 16 [candidate part numbers](tools/catalog.csv). Confirm exact MPN, package, stock, lifecycle, substitutions, rotations and actual pickup points. The headers use lead centers. No live stock reservation, quote or turnkey acceptance exists.
- [Review-only CAM](01-Interface/review/CAM-HOLD.zip), [ERC](01-Interface/review/erc.rpt) and [DRC](01-Interface/review/drc.rpt) accompany the design. All 92 signal and power pins matched the expected schematic connections. The checker rejected 95 connector swaps between unlike nets and reconciled 77 paste flashes, 54 plated holes and four unplated holes. Check the project reports for ignored categories. A PCB order would exclude the supply, cabling, protection, reactor and facility equipment.

## Reproduce

Open [01-Interface](01-Interface/) as the Backplane project folder. Its [.backplane.json](01-Interface/.backplane.json) selects the native KiCad project. The design was created and checked with KiCad 10.0.6, using the [KiStack export workflow](https://github.com/BackplaneWorks/kistack/tree/91834a1b11c71c28939be9d23f670f174557a523/skills/export) and the repository's [position converter](../PA300FULL/tools/convert_position.py) under its [MIT license](../PA300FULL/tools/KiStack-MIT.txt). A live Backplane session was unavailable.

Run in a full repository checkout from this directory with KiCad's pcbnew Python and matching kicad-cli on PATH. The export option regenerates review artifacts. Use a working copy.

```sh
python tools/verify.py --export --views
python tools/signal_model.py
python tools/figure.py
```

The second command uses the shared ngspice library next to KiCad on Windows or accepts a library path. The figure needs matplotlib and may run in a separate Python environment. The static calculation also works with plain Python via `python tools/verify.py --model-only`. No script opens a hardware or serial interface.
