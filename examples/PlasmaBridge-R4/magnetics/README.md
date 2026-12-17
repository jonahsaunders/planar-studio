# Transformer cores and spacers

**Engineering hold.** These are candidate combinations for a supplier review. Ferrite availability and pricing require fresh confirmation. All spacers are separate nonmagnetic parts and the stated thicknesses are provisional.

For [R4M](../R4M/README.md), compare the inherited [winding calculations](../R4P/review/windings.csv) with the [auxiliary rail sweep](../R4P/review/rails.csv). Five transformer locations use ten core halves per board. Spacers, T2’s external secondary, retention and qualification appear separately in the [inquiry](../R4M/review/tier-inquiry.csv). The original R4 estimates below are historical.

## Core selection

The main PCB retains its original planar copper. Each transformer uses two matching TDK N87 E halves. T1 closes directly. T2 and the three auxiliary transformers use one continuous factory-cut sheet between the opposing E faces. It separates the center and both outer poles by the same amount. This avoids grinding any ferrite.

| Ref | Winding turns | Core MPN, two each | Separator | Nominal primary | Sensitivity range |
| --- | --- | --- | --- | ---: | ---: |
| T1 | 4 to 14 | B66297G0000X187 | None | 131.20 µH | 98.40–164.00 µH |
| T2 | 4 primary, external secondary | B66297G0000X187 | S175 | 3.180 µH | 2.876–3.543 µH |
| T321 | 16 to 1 to 4 | B66291G0000X187 | S100 | 298.95 µH | 262.85–338.18 µH |
| T341 | 16 to 3 to 4 | B66291G0000X187 | S100 | 298.95 µH | 262.85–338.18 µH |
| T361 | 18 to 3 to 4 | B66291G0000X187 | S130 | 302.20 µH | 267.48–340.61 µH |

T2 needs **both S175 and a separately specified insulated high-voltage secondary**. The unspaced pair would give about 131 µH for four turns, far from the 3.2 µH target. Only the four-turn primary is present on the board. The external winding, terminations, insulation and clearances remain unresolved. The 3D view omits that winding. Do not interpret the space around T2 as available.

The catalog 1.0 mm center-gap B66291G1000X187 with its specified mating half gives roughly 355 nH/turn². That would yield just 90.9 µH at 16 turns and 115.0 µH at 18. The design uses the same ungapped core for all three auxiliaries to keep the original windings and reduce the number of ferrite SKUs.

## Quote drawings

The DXF profiles use millimetres, local origins and closed polylines. They match the simplified models and indicate nominal material usage. A supplier still needs to propose material, thickness tolerance under clamping, corner relief, flatness, retention and positioning. These are pricing drawings only.

| Profile | Use | Width × length | Thickness | Pieces for five |
| --- | --- | --- | ---: | ---: |
| [S100.dxf](S100.dxf) | T321 and T341 | 27.9 × 43.2 mm | 0.100 mm | 10 |
| [S130.dxf](S130.dxf) | T361 | 27.9 × 43.2 mm | 0.130 mm | 5 |
| [S175.dxf](S175.dxf) | T2 | 37.5 × 102 mm | 1.750 mm | 5 |

S100, S130 and S175 occupy the full mating plane above the main PCB in the models. The lower mating face sits 0.35 mm above the board surface. The sheets have no qualified safety insulation rating.

[Quantities](separators.csv) · [Open costs](../BOM/unquoted-HOLD.csv) · [Mouser prices and datasheets](../BOM/transformer-core-prices.csv)

## Basis and uncertainty

The [R3 calculation](https://github.com/jonahsaunders/planar-studio/blob/4cce19ad37810c618f7f68962d906bebc2989b4a/examples/PlasmaBridge-R3/source/verify.py) uses the TDK E+E data for [ELP 102/20/38](https://www.tdk-electronics.tdk.com/inf/80/db/fer/elp_102_20_38.pdf) and [ELP 43/10/28](https://www.tdk-electronics.tdk.com/inf/80/db/fer/elp_43_10_28.pdf). The closed-pair inductance factors are 8,200 and 7,300 nH/turn². For spacer thickness g, the first-order added reluctance is g/μ₀ × (1/Ae + 1/Ar), with center and combined outer areas of 538/600 and 225/217.62 mm² respectively. Add it to the inverse of the closed-pair inductance factor in SI units. Divide the primary turns squared by the resulting reluctance.

The sensitivity extremes combine ±25% on the closed pair with ±10% on the spacer thickness. They exclude fringing, residual gaps, permeability changes with load, PCB loss, secondary loading and temperature. They extend outside a ±10% band around 300 µH. The 1.750 mm gap on T2 is especially sensitive to fringing and copper heating. Qualification needs measured inductance, leakage, losses, temperature, insulation and saturation margins at the actual operating conditions. No estimate here guarantees those results.

The [fit check](../review/checks.json) compares centered core envelopes to the PCB slots and nearby footprint boxes. The minimum screened profile margins are 0.25 mm on the larger two transformers and 0.60 mm on the smaller three. Machining tolerance, adhesive, clamping, added windings and assembly misalignment may consume those margins. The local VRML files represent nominal bodies with simplified leg shapes and amber spacers.

[Main design](../README.md) · [Recorded auxiliary winding coordinates](planars.csv) · [L1](../L1/README.md)
