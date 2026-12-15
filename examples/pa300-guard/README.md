# PA300 Guard G1

**Engineering hold** · 180 × 90 mm · Four layers · Companion circuit for [PA300 DFM3B](../pa300-c3-dfm3/README.md)

> [!CAUTION]
> **Do not order, assemble, program or power either board.** G1 can request shutdown. It has no power switch and cannot isolate the charged output. The PA300 board remains unchanged. Leave its J7 and R31–R34 open.

[![G1 top legend and mask openings. Two voltage dividers and cable pilot on the left, isolation in the centre and latches on the right.](evidence/legend.png)](evidence/legend.png)

[KiCad project](hardware/PA300_Guard.kicad_pro) · [Schematic PDF](evidence/Guard.pdf) · [KiCad schematic](hardware/PA300_Guard.kicad_sch) · [PCB](hardware/PA300_Guard.kicad_pcb) · [Parts and lands](evidence/inventory.csv) · [Engineering review](REVIEW.md)

## Follow the circuit

[![The two divider chains, filters, voltage references and comparators wired in parallel channels](evidence/sense-circuit.png)](evidence/Guard.pdf)

Sections 01–03 feed the isolator in 04. Section 05 shows the two latched requests. Section 06 identifies the external inputs. References on G1 belong to this board only.

## What changed

- **Cable loss** — A separate continuity loop can request a stop even with a stuck-high current reading.
- **Overvoltage** — Two resistor strings, references and comparators monitor the output. Either comparator can drop permission.
- **Restart** — A fault clears both requests. The settled logic requires a new arm edge after recovery.

## What the tests found

| Offline test | Result |
| --- | --- |
| [KiCad](evidence/drc.rpt) and [schematic](evidence/erc.rpt) | Zero reported violations, unconnected pads or parity errors. All 211 pins checked. |
| [Latch logic](scripts/verify.py) | 2,048 states and seven trip and recovery sequences passed. |
| [Cable opens with the pilot](evidence/cable.csv) | All 102 cases inhibited modeled drive within 1.76 µs. Peak 318.14 V or less, assuming a 1 µs actuator. |
| [One voltage path left](evidence/cable.csv) | Six trips and two below-threshold cases. Peak 329.33 V or less, assuming a 2 µs actuator. |
| Failed interruption | Eight stop requests left drive active. Two extended cases exceeded 340 V, peaking at 350.44 V. |
| [Abrupt load changes](evidence/energy.csv) | 320 of 384 exceeded an aligned limit at the original setting. Short excursions followed by a return were worse. |

The 300 W requirement still fails. A low-energy simulation stayed inside the limits but supplied only 8–45 W before the step. It cannot qualify a 300 W supply.

[Limits and missing hardware](REVIEW.md#release-blockers) · [How to repeat the checks](REVIEW.md#reproduction) · [Original power-stage failures](../pa300-c3-dfm3/VALIDATION.md)
