# L1 · Wind or buy

R4 restores the original two-lead 2.2 mH output choke interface and adds a second hole pattern for one specific finished part. The main board still has five PCB transformers. **Choose one L1 assembly per board.** The hand-wound assembly uses the outer holes. The Renco uses the inner holes. Both connect pin 1 to RECT_P and pin 2 to OUT_P.

> [!CAUTION]
> This is a winding and fit study for an unpowered prototype. No 4 A operating rating, insulation system or mounting design has been qualified for this board. Do not energize the converter.

![Two mutually exclusive L1 options with dimensioned pad locations](interface.svg)

## Buy a finished winding

[![Simplified Renco envelope in the L1 area](../review/Renco.png)](../review/Renco.png)

[Renco RL-1256-6-2200 at DigiKey](https://www.digikey.com/en/products/detail/renco-electronics-inc/RL-1256-6-2200/22599392) is the most practical first candidate. DigiKey listed 55 at review, with $25.25 each below ten. Its $126.25 five-piece material cost is $6.50 above the hand-wound parts list. No ferrite, bobbin or loose wire is needed for this version.

| [Manufacturer specification](https://standexedge.com/wp-content/uploads/sites/3/2025/10/RL-1256_0.pdf) | Value |
| --- | --- |
| Inductance at 10 kHz and 0.1 V RMS | 2.2 mH ±10% |
| Current at 5% inductance reduction | 5.7 A at 25 °C |
| Current for approximately 40 °C temperature rise | 7.2 A at 25 °C ambient |
| Maximum DCR | 0.270 Ω |
| Envelope and weight | Ø50.8 × 38.1 mm maximum, 220 g |
| Leads | Approx. 35.56 mm apart, Ø1.22 mm |
| R4 allowances | Two Ø2.20 mm plated holes and one Ø4.80 mm center nonplated hole |

The new footprint matches the catalog's approximate E dimension. Confirm the actual pin spacing and center bore with a sample. The original 46 mm board alone does not accept this lead spacing. The body requires separate insulated retention. A board hole alone does not establish support, clearances or safe hardware. The model omits the spacer, retainer and fastening system.

The catalog test frequency is well below the converter's 130 kHz control rate. Obtain complex impedance, self-resonance and loss versus DC bias, frequency, ripple and temperature. Confirm the actual rectified ripple spectrum. The specified 500 V DC winding-to-core production test for one minute does **not** establish a continuous working-voltage rating. Supplier confirmation and an insulation review remain open. This is an unshielded power-line choke.

## Hand-wound alternative

[![Horizontal E55 pair enclosing the wire winding, with the two original lead positions](../review/hand.png)](../review/hand.png)

The original R2 project specified L1 by its target and hole spacing. It had no released winding drawing. This is a new prototype winding plan for that interface.

| Part for one winding | Quantity | Five-unit purchasing basis | Five-unit cost |
| --- | ---: | --- | ---: |
| [TDK B66335Q0250K187](https://www.mouser.com/c/?q=B66335Q0250K187) | 2 E halves | 10 × $4.89 | $48.90 |
| [TDK B66252B0000M001](https://www.digikey.com/en/products/detail/epcos-tdk-electronics/B66252B0000M001/3914575) | 1 bobbin | 5 × $4.34 | $21.70 |
| [Remington 18H200P](https://www.zoro.com/remington-industries-magnet-wire-mw-35-c-18-awg-natural-18h200p/i/G701907933/) | About 10.92 m | 1 × 199 ft spool | $49.15 |
| **Materials priced** | | **$23.95 each** | **$119.75** |

The [TDK E55/28/21DG datasheet](https://www.tdk-electronics.tdk.com/inf/80/db/fer/e_55_28_21_dg.pdf) identifies this bobbin and a factory distributed-gap N87 pair rated at 250 nH/turn² ±10%. No ferrite grinding or external gap shim is intended. The [wire](https://www.remingtonindustries.com/magnet-wire/magnet-wire-200c-18-awg-polyamideimide-8-spool-sizes/) is heavy-build MW 35-C magnet wire with a nominal 1.087 mm finished diameter.

### Winding record for a loose sample

1. Check the core markings, former and actual wire diameter. Mark one flange as the start end. Leave about 150 mm free for the start lead. Feed continuously from the spool so the winding has no internal splice.
2. Lay the turns side by side on the bobbin with light, even tension. Count one full revolution around the center post as one turn. Keep rotating the bobbin in the same direction. Reverse only the direction in which the wire traverses across the bobbin at each layer boundary.
3. Use the layer counts below. Keep crossovers clear of sharp edges and off the active turns where possible. Allow space for compatible insulating film between layers, margins and sleeving. The insulation material and thickness must be qualified separately.
4. Leave about 150 mm for the finish lead. Mark the two tails and protect them from abrasion. Both return to the start end. Keep the E mating surfaces clean and unobstructed. Check the loose pair with a nonconductive restraint. Avoid stressing the brittle ferrite.
5. On the isolated winding, record continuity, four-wire cold DCR, measurement temperature and small-signal inductance with frequency and excitation level. Record the actual clamping method. Investigate a substantial deviation before committing material to the other four windings. Do not alter the ferrite.

| Layer | Travel along bobbin | Turns on layer | Cumulative turns |
| ---: | --- | ---: | ---: |
| 1 | Start flange to far flange | 24 | 24 |
| 2 | Far flange to start flange | 24 | 48 |
| 3 | Start flange to far flange | 23 | 71 |
| 4 | Far flange to start flange | 23 | **94** |

At 1.12 mm pitch, 24 turns take approximately 26.9 mm across the nominal 33.4 mm winding width. Four layers of bare finished wire take about 4.35 mm radially before insulation and crossovers. These are fit estimates. The TDK 113 mm mean turn length gives 94 × 113 mm plus two 150 mm tails, or 10.922 m per unit. Five take about 54.61 m of the spool's 60.66 m. Check actual consumption on the first sample.

### What the estimate means

- 94² × 250 nH gives **2.209 mH**. The ±10% core factor alone implies 1.988–2.430 mH without bias. The estimate is a starting point for measurement.
- [Nominal 18 AWG copper resistance](https://www.cicoil.com/images/pdf/technical-support/Current_Rating_Guide_for_Wire_v11.pdf) of about 20.95 mΩ/m gives **0.229 Ω at 20 °C** before terminations. At a hypothetical 4 A RMS this alone dissipates 3.66 W. AC, proximity, fringing and core losses add to that figure.
- A linear flux estimate at 4 A and the high inductance limit reaches 0.295 T using the minimum core area. This does not establish hot saturation margin. A 4 A model trip point does not establish the instantaneous switching peak either.
- The 14-pin former is used as a winding support. Its pin pattern does not plug into the original footprint. The drawn concept uses insulated flying tails at the original 46 mm pitch with the bobbin above the PCB. A separate insulating carrier must clear the unused pins, hold the core and protect the leads. This carrier has no released drawing or price. The model shows only approximate supports and winding layers. Confirm the yoke location, capacitor clearance and enclosure height on a mechanical sample.

[Compare BOM options](../BOM/L1-choices.csv) · [Board review](../README.md) · [Layout and electrical estimates](../review/checks.json)
