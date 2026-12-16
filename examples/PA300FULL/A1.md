# PA300FULL · A1

**Three KiCad 10 projects for one proposed 120 V AC laboratory system**  
16 December 2026 · [Board views](#board-views) · [Scale drawing](PA300FULL-A1.pdf) · [Power and interfaces](SYSTEM.md) · [Assembly review](ASSEMBLY.md) · [Parts still to source](sourcing-gaps.csv)

> [!CAUTION]
> **Engineering hold. Do not order, assemble, program or energize.** The main board takes protected DC only. Never connect it to the outlet. The two shutdown requests cannot disconnect the charged output. The head is a provisional status interface. No ignition circuit or qualified electrode path exists. Leave main J7 and R31–R34 unpopulated.

[![PA300FULL A1 common-scale overview of all three boards](PA300FULL-A1.jpg)](PA300FULL-A1.pdf)

A1 carries the main board’s black mask, gold finish and white instrument markings across the set. Each assembly has an orbital emblem, a board number, a revision and an underside identifier. The visual treatment carries no spaceflight qualification. [A0 is preserved here](https://github.com/jonahsaunders/planar-studio/tree/ac92f98cc8ce87a38da88aecde469860dc09c1e0/examples/PA300FULL).

| Assembly | Open in KiCad | Schematic | CAD changes | Board size |
|---|---|---|---|---|
| **M** · Main enclosure | [PA300FULL.kicad_pro](01-Main/PA300FULL.kicad_pro) | [Main PDF](01-Main/review/schematic.pdf) | USB-C DFM4C with filtered RP2350 current and voltage inputs | 484 × 160 mm · 4 layers |
| **G** · Main enclosure | [PA300FULL_Guard.kicad_pro](02-Guard/PA300FULL_Guard.kicad_pro) | [Guard PDF](02-Guard/review/schematic.pdf) | G1 with external health chain, stop and arm, isolated head return and a pilot relay driver | 226 × 90 mm · 4 layers |
| **H** · Remote head | [PA300FULL_Head.kicad_pro](03-Head/PA300FULL_Head.kicad_pro) | [Head PDF](03-Head/review/schematic.pdf) | Local supply supervision, thermal, flow and module contacts, optical status and separate cable pilot | 100 × 80 mm · 2 layers |

## Board views

Open any view for the full-resolution KiCad render. The models illustrate placement. The guard’s U7 and J21 use simplified local models.

### 01 · Main converter

[Top](01-Main/review/top.jpg) · [Perspective](01-Main/review/angle.jpg) · [Underside](01-Main/review/back.jpg)

[![Main converter showing the retained gold edge pattern, four-layer planar transformer and new identification panel](01-Main/review/angle.jpg)](01-Main/review/top.jpg)

### 02 · Guard

[Top](02-Guard/review/top.jpg) · [Perspective](02-Guard/review/angle.jpg) · [Underside](02-Guard/review/back.jpg)

[![Guard showing both sense channels, isolated signal boundary and primary connectors](02-Guard/review/angle.jpg)](02-Guard/review/top.jpg)

### 03 · Head interface

[Top](03-Head/review/top.jpg) · [Perspective](03-Head/review/angle.jpg) · [Underside](03-Head/review/back.jpg)

[![Head interface showing the local health contacts, isolated return and separate cable pilot](03-Head/review/angle.jpg)](03-Head/review/top.jpg)

## System layout

The main converter and guard share a proposed enclosure. H belongs at the chamber, in a partition isolated from the electrode compartment. The diagrams show **functions**, not a wiring plan. Dashed connections require external engineering.

```mermaid
flowchart TD
  AC["120 V AC · 60 Hz"] -.-> PS["Enclosed DC source"]
  PS -.-> K["Independent source cutoff"]
  K -.-> M["M · converter"]
  M -.-> L["Load interrupter and discharge"]
  L -.-> E["Provisional chamber assembly"]
  M -->|bank sensing| G["G · guard"]
  G -->|enable request| M
  G -.->|pilot relay| K
  H["H · head status"] -->|optical return and pilot| G
  E -.->|healthy contacts| H
  E -.->|isolated metering| M
```

## What the evidence covers

- A1 changes printed markings, appearance settings, local visualization models and review material. A comparison to A0 found identical copper, mask aperture, paste, board outline and drill data across 31 files after ignoring export dates and revision metadata. The per-board pin lists, BOMs, population tables and placement lists are byte-identical.

- The [inheritance check](inheritance.json) accounts for 140 original main and 88 original guard footprints, including unchanged positions and pad geometry. All 1,493 original track and via records remain. Two previously unused main ADC pads gained connections. Existing projects stay in [pa300-dfm4](../pa300-dfm4/) and [pa300-guard](../pa300-guard/).
- All three KiCad checks reported zero ERC or DRC violations, zero unconnected pads and zero schematic mismatches under their project settings. [CAM checks](cam.json) compared 559 paste flashes and 517 drilled holes against the layouts.
- The [integration test](screen.json) covered 72 connector pins, seven deliberate swaps, 131,072 settled logic combinations and 13 held-arm recovery sequences. [Interface assignments](interfaces.csv) use board-qualified references. The test cannot prove electrical timing, isolation, sensor coverage or interruption.
- **The 300 W target still fails a legacy load change.** A single modeled transition can dissipate more than 1 kW over the first switching period even with the applied voltage held at zero. The output capacitor bank also holds about 0.254 J at 340 V nominal. See [the calculation and release conditions](SYSTEM.md#energy-and-interruption).

## Working with this revision

Open an individual board folder in Backplane. Each has its own `.backplane.json`, native project, schematic, PCB, rule file, symbol and footprint tables. Install the standard KiCad 10 libraries and models. The main project includes the local DFM3 and DFM4 libraries it needs. The three projects share a system contract, with **no fourth PCB**. They do not share reference numbering.

For the engineering evidence, use [the reproduction instructions](ASSEMBLY.md#reproducing-the-review). All order-like exports are for inspection. The [source and peripheral list](equipment.csv) includes equipment that a PCB assembly order does not provide.
