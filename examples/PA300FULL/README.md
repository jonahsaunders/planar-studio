# PA300FULL · A2

**Two PCBs and one system schematic for an OSCAR-related waste-to-gas research concept**

[Board set and edge drawing](A2/PA300FULL-A2.pdf) · [System schematic](A2/PA300FULL_System.pdf) · [Engineering review](A2/README.md) · [Previous three-board version](A1.md)

> [!CAUTION]
> **Engineering hold. Do not order, populate, program or energize.** These boards cannot generate plasma on their own. The main converter lacks an ignition stage and its drive links remain open. The combined board monitors conditions and requests shutdown. It cannot interrupt hazardous power. No AC input belongs on either PCB.

[![Actual KiCad views of the main converter and combined guard with dimensions](A2/PA300FULL-A2.jpg)](A2/PA300FULL-A2.pdf)

## Open the design

Open each indicated directory separately in Backplane or use the linked KiCad 10 project. Start with the system drawing to follow the signals across boards. The system drawing adds no physical board or parts.

| Project | Native file | PDF | Contents |
|---|---|---|---|
| **System A2** | [PA300FULL_System.kicad_pro](A2/PA300FULL_System.kicad_pro) | [Interconnect](A2/PA300FULL_System.pdf) | 64 active or observation connector pins, four electrical domains and external functions |
| **M · Main A1** | [PA300FULL.kicad_pro](01-Main/PA300FULL.kicad_pro) | [Schematic](01-Main/review/schematic.pdf) | Existing 484 × 160 mm converter with RP2350, planar transformer, DC output and feedback inputs |
| **G · Guard and monitor A2** | [PA300FULL_GuardMonitor.kicad_pro](02-GuardMonitor/PA300FULL_GuardMonitor.kicad_pro) | [Schematic](02-GuardMonitor/review/schematic.pdf) | New 194 × 86 mm four-layer PCB combining voltage supervision, dual latches, pilot driver and isolated reactor status |

## Combined guard and reactor monitor

[![KiCad rendering of the combined board with split edge plating, chamfered corners and separate sense, primary and reactor areas](02-GuardMonitor/review/angle.jpg)](02-GuardMonitor/review/top.jpg)

[Top](02-GuardMonitor/review/top.jpg) · [Underside](02-GuardMonitor/review/back.jpg) · [Plating map](A2/edge-map.png) · [Eight segment coordinates](A2/edge-map.csv)

The combined board replaces the old guard and remote status PCBs with **41.1% less combined board area**. The optical return now runs on the PCB. The actual chamber sensors and pilot stay remote. J22 carries isolated status contacts only. The design requests selective ENIG along eight sections of the two long edges, separated at the isolation boundaries. The drawing shows plating intent. A fabricator still needs to approve the sidewalls and panel supports.

## Main converter

[![A1 converter retained in A2](01-Main/review/angle.jpg)](01-Main/review/top.jpg)

[Top](01-Main/review/top.jpg) · [Underside](01-Main/review/back.jpg) · [System interfaces](A2/interfaces.csv) · [Equipment list](A2/equipment.csv)

The proposed 120 V outlet supplies external equipment. The candidate [GENH150-5](https://www.us.lambda.tdk.com/products/programmable-power/pdf/genesys_1u-half-rack.pdf) supplies protected DC through a power path that still needs independent interruption and fault control. M.J1 and M.J2 accept DC only. Keep M.R31–R34 and M.J7 unpopulated.

## Can this produce plasma?

**No.** The [NASA supply report](https://ntrs.nasa.gov/citations/20260008348) describes a dual-purpose magnetic component for ignition and smoothing. M.L1 is a two-terminal choke. A2 also lacks an approved reactor, electrode assembly, energy-limited handover, measured feedback loop and independent shutdown hardware. NASA reported short sparks, a thermally limited 300 W bench result and a remaining need to demonstrate sustained arc transfer. Neither this PCB nor a specific OSCAR interface was validated by that work.

The [load comparison](A2/loads.csv) exposes a separate limit. Delivering 300 W into the assumed 375 Ω case would require 335.41 V, beyond the nominal 325 V guard threshold. Plausible wiring faults can also produce false healthy signals. Read the [engineering review](A2/README.md) before assessing any build.

## Review evidence

| Review item | Result |
|---|---|
| [System ERC](A2/system-erc.rpt), [main DRC](01-Main/review/drc.rpt), [combined DRC](02-GuardMonitor/review/drc.rpt) | Zero reported violations under the project settings. Both PCB schematics passed ERC and neither board had open pads or parity errors. |
| [Integration checks](A2/checks.json) | 680 schematic pins across both PCB designs, 64 external pins checked in the system drawing, 10 deliberate swaps rejected, 131,072 settled states and 13 arm recovery sequences |
| [Chamber wiring fault model](A2/contact-faults.csv) | 13 of 15 evaluated pairwise shorts could mask at least one open contact. Independent protection is essential. |
| [Combined ledger](A2/parts.csv) and [sourcing gaps](A2/gaps.csv) | 199 candidate placements across two assembly jobs. 13 placements lack a confirmed catalog mapping. No supplier quote or stock commitment. |
| [M exports](01-Main/review/) and [G exports](02-GuardMonitor/review/) | Review-only BOM, placement and CAM evidence. 559 paste flashes and 505 drill hits checked against CAD. No production authorization. |

[Regeneration instructions and limitations](A2/README.md#reproduction) · [A1 gallery](A1.md) · [A1 snapshot](https://github.com/jonahsaunders/planar-studio/tree/90a2398551661b9424b99f82163f13ca423d58b5/examples/PA300FULL) · [Original A0 snapshot](https://github.com/jonahsaunders/planar-studio/tree/ac92f98cc8ce87a38da88aecde469860dc09c1e0/examples/PA300FULL)

A2 uses only **01-Main**, **02-GuardMonitor** and the **A2** system folder. The legacy 02-Guard and 03-Head projects and the root-level A1 engineering records are preserved. Do not combine exports from different variants.
