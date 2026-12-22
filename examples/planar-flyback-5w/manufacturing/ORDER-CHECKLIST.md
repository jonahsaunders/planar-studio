# A11 order checklist

Checked December 22, 2026. The A11 files are consistent and suitable for a **prototype order**. No board has been built or measured, so do not order a production quantity.

## Upload these files

- [Gerbers and drills](GERBERS-REVIEW-ONLY.zip), [BOM](BOM-JLCPCB.csv), [positions](CPL-JLCPCB.csv) and the [via fill list](via-fill.csv)
- [Review request](JLCPCB-REVIEW-REQUEST.md) as the order note
- Order the [cores and clips](CORE-BOM.csv) separately: two halves and two clips per board, plus spares

Board options: 6 layers, 1.6 mm, 1 oz outer and 1 oz inner copper, OSP, **Specify Stackup: No**, no impedance control, epoxy filled and capped vias, Standard assembly.

## Confirm before paying

1. **LED direction.** With J1 at the top, both D5 and D6 cathodes must be on the left pad in the assembly preview. Their angles have not been checked against the JLCPCB library.
2. **Other polarity.** Compare U1 pin 1, D1–D4, C3, C7, C8 and both connector openings with the [placement review](PLACEMENT-REVIEW.md).
3. **U1 stock.** The last LT8302IS8E#PBF (C673679) count seen was 26, in October. Reserve it before ordering boards. LT8302ES8E#PBF (C117331) is the same circuit and package with the E temperature grade. Do not accept LT8302-3.
4. **R1 is 620 kΩ, C23219.** Older notes list 649 kΩ, C25821.
5. **Factory acceptance.** Get written agreement on the reflow profile for F1, R8, C3 and C8, the via filling, the core slots and the panel.

## D2 at high input voltage

D2 (PDS835L-13) is rated for 35 V reverse. At 36 V input it sees about 23 V plus ringing. The estimated peak is 24–26 V for a 20–35 ns switch edge, and 33 V or more if the edge is 10 ns or faster. The real edge is unknown until measured. At 24 V input the estimated peak stays at or below about 24 V.

PDS760-13 (C96113, 60 V, 7 A) uses the same PowerDI-5 package. Its forward drop is higher, so expect slightly lower output voltage and efficiency. Consider it if the converter will run near 36 V, or if D2 measures above the 30 V target. The BOM still lists PDS835L-13.

## First power

- Raise the input from 0 V over at least 10 ms with a current limit. **Do not plug the board into a live 36 V supply.** A simulation of that step reached about 43 V on VIN, above the 42 V limit of U1, and came close to or above the melting energy of F1. A 24 V step peaked near 25 V.
- Measure primary inductance before power. Accept 11.0–14.6 µH.
- Follow the [prototype test plan](PROTOTYPE-TEST-PLAN.md).

## What was checked

These checks read the Gerber and drill files directly, without the KiCad board or the project scripts.

| Check | Result |
|---|---|
| Copper connections against the schematic netlist | Match. No opens, unintended shorts or floating copper |
| Winding turns, from current flow in the copper | Primary 4.000, secondary 2.000, correct flyback polarity |
| Smallest gap between different nets | 0.20 mm |
| Primary to secondary copper on one layer | 0.618 mm on F.Cu. Functional isolation only |
| Copper to core slots | 0.606 mm |
| Drill wall to other nets | 0.35 mm |
| Smallest annular ring | 0.15 mm |
| BOM and position references | The same 28 parts in both files |
| Catalog pins against board pads | Every compared pin lands on its own pad. LEDs excluded |
| Gerber ZIP against the loose Gerbers | Identical |

The circuit was also compared with the LT8302 datasheet: pins, input thresholds, feedback, clamp, snubber, minimum load, inductance and flux. No error was found. Heat, switching spikes, ripple and EMI need hardware.
