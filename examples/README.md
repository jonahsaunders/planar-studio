# Planar Studio examples

[Back to the app](../README.md) · [Validation data](validation/README.md) · [Compare a prototype](../docs/verification.md#compare-with-a-prototype)

## PCB motors

[Planar Haptic Dial](haptic-dial-planar/README.md) · [Project ZIP](Haptic-Dial-Planar-C.zip?raw=true)

[![Projected motor and inductive encoder artwork](haptic-dial-planar/review/Encoder.png)](haptic-dial-planar/README.md)

Revision C integrates the magnetic motor and inductive position sensor on one PCB. Open **Projects → Example projects → Planar Haptic Dial** for both studies. The [order guide](haptic-dial-planar/order/README.md) includes two TI readout options for the same 51 JLCPCB placements.


[Haptic Dial](haptic-dial/README.md) · [Project ZIP](Haptic-Dial-B.zip?raw=true)

[![Haptic Dial with the STM32G431 soldered to the winding PCB](haptic-dial/review/Hero.jpg)](haptic-dial/README.md)

The dial pairs a six-layer dual-rotor stator with a two-layer angle sensor. In **Projects → Example projects → Haptic Dial**, open the motor winding. Open the example folder in Backplane for the [KiCad stator](haptic-dial/stator/), [encoder](haptic-dial/encoder/), [mechanics](haptic-dial/mechanical/) and [firmware](haptic-dial/firmware/). [Revision B2](haptic-dial/review/Routing.png) integrates the STM32G431, three-phase bridge and USB-C on the stator. The design has passed digital checks and awaits a physical build.

## Coils and sensors

| Project | What to explore | Files |
| --- | --- | --- |
| [Measured spiral](measured-inductor/README.md) | Compare a winding model with published measurements. | [Plot](measured-inductor/comparison.png) |
| [Impedance coupons](inductor-coupons/README.md) | Compare two square spirals on the same board. | [Board](inductor-coupons/inductor-coupons.kicad_pcb) |
| [CoilTile](coil-tile/README.md) | Map a metal target with four coils and a USB readout. | [Schematic](coil-tile/docs/CoilTile-schematic.pdf) · [Assembly notes](coil-tile/manufacturing/ORDER-NOTES.md) |

## Power converters

| Project | What to explore | Review files |
| --- | --- | --- |
| [PlasmaBridge R5 revision H](PlasmaBridge-R5/README.md) | Explore the [6:32 planar transformer](PlasmaBridge-R5/magnetics/T1.planar.json) shared by the strike circuit and the arc supply. | [3D view](PlasmaBridge-R5/review/board-3d.png) · [KiCad project](PlasmaBridge-R5/PlasmaBridge_R5.kicad_pro) · [Schematic PDF](PlasmaBridge-R5/review/schematic.pdf) · [Simulation](PlasmaBridge-R5/sim/README.md) |
| [PlasmaBridge AC120 revision B](PlasmaBridge-AC120/README.md) | Follow a 120 V ac supply for R5 with a [6:8 planar transformer](PlasmaBridge-AC120/magnetics/T1.planar.json) in a standard four-layer board. | [3D view](PlasmaBridge-AC120/review/board-3d.png) · [KiCad project](PlasmaBridge-AC120/PlasmaBridge_AC120.kicad_pro) · [Schematic PDF](PlasmaBridge-AC120/review/schematic.pdf) · [Simulation](PlasmaBridge-AC120/sim/results.txt) |
| [PlasmaBridge 600 W study](PlasmaBridge-600W/README.md) | Compare two planar inductor geometries and check the DC reactor assumptions against the research. | [Power budget](PlasmaBridge-600W/power.csv) · [Winding cases](PlasmaBridge-600W/magnetics.csv) |
| [Field Buck](field-buck/README.md) | Compare magnetic coupling across four buck stages. | [KiCad](field-buck/FieldBuck-review.zip?raw=true) · [Test](field-buck/TEST.md) |
| [FieldBuck Crossover](field-buck-crossover/README.md) | Compare crossed, parallel and spiral windings. | [KiCad](field-buck-crossover/Crossover-review.zip?raw=true) · [3D model](field-buck-crossover/review/Crossover.glb?raw=true) · [Assembly](field-buck-crossover/ASSEMBLY.md) · [Test](field-buck-crossover/TEST.md) |
| [PlasmaBridge R4M](PlasmaBridge-R4/R4M/README.md) | Review the inhibited converter, separate [fit witness](PlasmaBridge-R4/R4M/fit/README.md) and [offline OSCAR records](PlasmaBridge-R4/R4M/oscar/README.md). | [KiCad project](PlasmaBridge-R4/R4M/PlasmaBridge_R4M.kicad_pro) · [R4M 3D model](PlasmaBridge-R4/R4M/review/PlasmaBridge-R4M-3D-HOLD.zip?raw=true) · [Sourcing by volume](PlasmaBridge-R4/PURCHASE.md) · [Open work](PlasmaBridge-R4/READINESS.md) |
| [Original R4 archive](PlasmaBridge-R4/README.md#five-board-planning-budget) | Compare the original 95-group cost study with the later R4M inquiry. | [Original ZIP](PlasmaBridge-R4-HOLD.zip?raw=true) · [Catalog snapshot](plasmabridge-sourcing/README.md) |
| [PlasmaBridge R3](PlasmaBridge-R3/README.md) | Compare the earlier stack of planar winding boards and stock ferrite. | [R3 package](PlasmaBridge-R3-HOLD.zip?raw=true) · [Winding study](PlasmaBridge-R3/L1/README.md) |
| [PlasmaBridge R2](PlasmaBridge-R2/README.md) | Review the two inset chassis rails, green solder mask and updated fabrication prices. | [R2 package](PlasmaBridge-R2-HOLD.zip?raw=true) · [Cost review](PlasmaBridge-R2/PlasmaBridge-R2-review.pdf) · [Price comparison](PlasmaBridge-R2/review/jlcpcb-quote.csv) |
| [PlasmaBridge R1](PlasmaBridge-R1/README.md) | Compare 12 rerouted nets with S7J and inspect the 15 eliminated vias. | [R1 package](PlasmaBridge-R1-HOLD.zip?raw=true) · [Routing views](PlasmaBridge-R1/review/routes.svg) · [Review PDF](PlasmaBridge-R1/PlasmaBridge-R1-review.pdf) |
| [PA300ONE S7J](PA300ONE-S7J/README.md) | Inspect the planar windings, top-side SMT layout and connector changes. | [S7J package](PA300ONE-S7J-HOLD.zip?raw=true) · [Review PDF](PA300ONE-S7J/PA300ONE-Review.pdf) · [Engineering hold](PA300ONE-S7J/README.md#engineering-hold) |
| [5 W planar flyback · A11](planar-flyback-5w/README.md) | Review input and output LEDs, startup margin and winding clearances. | [A11 package](PS-FLYBACK-5W-A11-review-package.zip?raw=true) · [3D model](planar-flyback-5w/mech/PS-FLYBACK-5W.glb?raw=true) · [Validation](planar-flyback-5w/VALIDATION.md) |
| [60 W GaN LLC](planar-gan-60w/README.md) | Trace the transformer windings through eight layers. | [A14 package](PS-GAN-60W-A14-KiCad.zip?raw=true) · [Supplier review](planar-gan-60w/TURNKEY-READINESS.html) |
| [PA300 plasma supply · USB-C DFM4C](pa300-dfm4/README.md) | [Trace signals and locate parts](pa300-dfm4/PA300-DFM4.html?raw=true) · [Schematic](pa300-dfm4/evidence/PA300-DFM4.pdf) | [Fabrication hold](pa300-dfm4/REVIEW.md) · [Drawing](pa300-dfm4/evidence/PA300-DFM4-FAB.pdf) · [G1 guard](pa300-guard/README.md) |
| [PA300FULL · A2](PA300FULL/README.md) | Follow the converter and combined guard through 64 connector pins. | [System schematic](PA300FULL/A2/PA300FULL_System.pdf) · [Engineering hold](PA300FULL/A2/README.md) |
| [PA300R · R0](PA300R/README.md) | Review a low-voltage DC source interface and simulate the readback signals. | [System study](PA300R/system.png) · [Schematic](PA300R/01-Interface/review/schematic.pdf) · [Reactor requirements](PA300R/reactor-interface.md) |

CoilTile and the converters are unbuilt prototypes. Supplier approval and hardware testing remain open. Power ratings are design targets.

> [!CAUTION]
> **PlasmaBridge R4 and all derivatives through R4M, PlasmaBridge R3, PlasmaBridge R2, PlasmaBridge R1, PA300ONE S7J, PA300, PA300FULL and PA300R are on hold. Do not order, fabricate, assemble, connect USB or mains, program or energize these designs.** [R4 review](PlasmaBridge-R4/READINESS.md) · [Tracker](https://github.com/jonahsaunders/planar-studio/issues/38) · [R2 review](PlasmaBridge-R2/README.md#engineering-hold) · [R1 review](PlasmaBridge-R1/README.md#engineering-hold) · [S7J review](PA300ONE-S7J/README.md#engineering-hold) · [PA300 shutdown and load faults](pa300-dfm4/README.md#what-still-blocks-a-build).
