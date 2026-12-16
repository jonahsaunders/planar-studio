# S1 layout and manufacturing review

**No fabrication or power release.** Use the sources and exports to inspect the design. Never connect the card to mains. R31–R34, J7, R201 and R211 are intentionally omitted. The controller, guard and kill inputs do not establish physical disconnection. Stored energy, fault interruption and insulation require specialist engineering and laboratory verification.

## Magnetic construction

![Front registration map showing T2 printed winding and sidewall requests](review/edge-map.svg)

The [geometry audit](magnetics/audit.py) traverses the actual T2 front-copper net tie from pad to pad. It verifies four continuous turns around the center, 836.5 mm of centerline and 2.7 mm nominal width. At 70 µm copper this gives a first-order 20 °C DC estimate of 76 mΩ. It excludes plating, pad transitions, AC losses, skin and proximity effects. The [measured path](magnetics/primary.csv) uses the same lower-left datum as the CAM output.

The [TDK EELP 102 reference](https://www.tdk-electronics.tdk.com/inf/80/db/fer/elp_102_20_38.pdf) supplies an effective area of 538 mm² for the first-order flux study. The [screen](magnetics/screen.json) gives 0.112 T for ideal symmetric full-duty T1 excitation at the high line corner. T2 requires a different magnetic design. Its simulation assumes 3.2 µH and 200 nH per turn squared. The catalog ungapped N87 value of 8,200 nH per turn squared is incompatible. The T2 rendering reuses a mechanical envelope only.

T2 models a **196-turn insulated secondary**, external to PCB copper. Its series path carries DC, so the simple estimate at 3 A already gives 0.219 T of bias. Adding the worst open-pulse excursion in the same direction gives a conservative 0.386 T stress screen. These operating states are distinct. This calculation identifies a risk if a pulse occurs with load current present. It cannot determine saturation or authorize retriggering.

At a hypothetical 4 A/mm² copper loading and 35% fill, the secondary alone needs about 420 mm² of winding window before checking the actual bobbin, isolation system, partial discharge, terminals and temperature rise. No gap drawing or winding recipe is approved. A planar secondary would place many high-voltage turns next to the low-voltage copper and change the capacitance. The hybrid choice limits printed copper to the T2 primary. No kilovolt, case-return or winding insulation credit is implied.

## CAD and supplier checks

| Check | Saved evidence |
| --- | --- |
| Schematic | [ERC](review/erc.rpt) has zero warnings and errors. [847 pin assignments](review/pins.csv) checked. |
| Layout | [DRC and schematic parity](review/drc.rpt) have zero violations, unconnected items or footprint errors. No check categories were disabled. |
| Geometry | [182 stitching vias](fences.csv) in separate return domains. [Six plated sections](edge-map.csv) with User.1 markers and 24 matching copper and mask strokes. |
| Fabrication | [CAM audit](cam.json) found seven closed profile loops, 685 front paste flashes, no rear paste, 793 plated and two unplated drill hits. |
| Population | [309 footprints](review/population.csv), 218 SMT and 34 through-hole candidates, three custom magnetics, 28 interface lands, 19 tooling or test positions and seven DNPs. |

The 484 × 410 mm outline fits the nominal [JLCPCB Standard single-board envelope](https://jlcpcb.com/capabilities/pcb-assembly-capabilities) in one orientation. Handling space, the panel plan, mass, fixture support and flatness need supplier approval. The proposed 2 mm stack has four nominal 70 µm copper layers, black mask, white legend and ENIG. Confirm stack construction, actual laminate and spacing, creepage, contamination, altitude, impulse withstand, U4 via cap and stencil process, USB fit, component heights, thermal path and live heatsink isolation.

**Sidewall review request** — plate only the indicated spans of the two straight long sides. Preserve the tab gaps and separate north and south rails. Leave the six internal openings, short sides and chamfers unplated. Confirm copper extension before CAM approval. Supply the separate [annotated map](review/edge-map.svg) alongside any review archive per [JLCPCB guidance](https://jlcpcb.com/help/article/pcb-design-instructions-for-edge-plating).

[CAM-HOLD.zip](review/CAM-HOLD.zip) is for inspection only. The sidewall instructions are separate. [BOM-HOLD.csv](review/BOM-HOLD.csv) and [CPL-HOLD.csv](review/CPL-HOLD.csv) agree on 252 references. [28 placements lack candidate codes](review/regression.json). Match remaining catalog leads to actual stock, suffix, polarity, lead or tape orientation, surge rating and assembly method. Through-hole positions are lead-centroid estimates. T1, L1 and T2 require custom builds outside this placement set. No quote or order has been submitted.

## Tools and reference components

The project includes [.backplane.json](.backplane.json). KiStack layout and export guidance informed review. The [KiStack position converter](https://github.com/BackplaneWorks/kistack/tree/91834a1b11c71c28939be9d23f670f174557a523/skills/export) matches the upstream Git blob 3235d602195bc23c24aab51f85f6a84d5b40d8c3 and runs in the export script. [License](tools/KiStack-MIT.txt). KiCad 10.0.6 produced the CAD, plots and renders. Backplane desktop was unavailable for an application-level test.

Component references include the [ISO6740](https://www.ti.com/lit/ds/symlink/iso6740.pdf), [UCC27517](https://www.ti.com/lit/ds/symlink/ucc27517.pdf), [IPW65R019C7](https://www.infineon.com/part/IPW65R019C7), [B32654A4335J000](https://product.tdk.com/en/search/capacitor/film/snubbering_pfc/info?part_no=B32654A4335J000) and [BAS70-04](https://assets.nexperia.com/documents/data-sheet/BAS70-04.pdf). Package and voltage screening do not validate repetitive surge, switching SOA, recovery, lifetime, insulation or fault containment. The design uses no flight-qualified parts list.
