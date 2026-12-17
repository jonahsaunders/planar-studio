# PlasmaBridge R4M

This independent revision adds local manufacturing targets, a full-size fit witness and offline tools. NASA reports are cited as public technical references. The four historical pressure observations are attributed in the [research note](R4M/oscar/README.md). The included synthetic record is generated locally. NASA has not reviewed, endorsed or qualified this project as far as these records establish.

# PlasmaBridge R4P

The offline regression fixture [legacy_s6.py](source/legacy_s6.py) is an unchanged copy of [PA300ONE-S6/control/supervisor.py](https://github.com/jonahsaunders/planar-studio/blob/9b56f29c237bc3ab34e32ba0e7f73fa96349aa3e/examples/PA300ONE-S6/control/supervisor.py), Git blob 9cd68cc04c5838c2eeed2f02a4265ce85208fc62. Copyright 2026 Jonah Saunders. The [MIT license](LICENSE) is included. Its host simulation does not drive hardware. See the [review](R4P/README.md) for R4P changes.

# PlasmaBridge R4

Adapted from [R3](https://github.com/jonahsaunders/planar-studio/tree/4cce19ad37810c618f7f68962d906bebc2989b4a/examples/PlasmaBridge-R3). R4 specifies the finished Renco L1 and changes the footprint, its mechanical models, the local copper, bill of materials and engineering review. Earlier notices follow.

# PlasmaBridge R3

Derived from [R2](https://github.com/jonahsaunders/planar-studio/tree/061f9702609be0f560750dc9caf98eb1c8011e76/examples/PlasmaBridge-R2). This study changes the magnetic assemblies, adds a planar L1 subassembly, and uses original visual envelopes derived from nominal dimensions. Prior revision notices follow. The engineering hold is unchanged.

# PlasmaBridge R2

Derived from [PlasmaBridge R1](https://github.com/jonahsaunders/planar-studio/tree/9460f7648805bee6705e087fb3cfadecd57d6518/examples/PlasmaBridge-R1). R2 replaces plated sidewalls with inset copper and changes the mask color, drawings, edge rules and verification scripts. Keep the original notices and engineering hold.

# PlasmaBridge R1
Derived from [PA300ONE S7J](https://github.com/jonahsaunders/planar-studio/tree/3df25b5cad3fc60b9fdb804018fe421d8b82ab5d/examples/PA300ONE-S7J). This revision changes the board identity and selected copper traces. It retains the electrical design, footprint libraries, KiStack adapters and engineering hold. The notices below apply to the inherited material.

# PA300ONE S7J source and changes

Derived from [Jonah Saunders’ S6 project](https://github.com/jonahsaunders/planar-studio/tree/6fe4a4bf061bf68bdb2dced7cd38892cdd4d4ad0/examples/PA300ONE-S6). Repository license and inherited notes are included. The earlier design lineage is accessible at the pinned source link. The distributed copy changes routing, component selection, field data, sourcing and review scripts. The PH footprints adapt the KiCad 10 library for silk width and non-electrical clips. The custom three-position landing follows the DEALON drawing. All new housing models are nominal envelopes. Preserve the KiCad library terms and electronic design exception. These changes do not imply manufacturer endorsement.

# PA300ONE S6 source notices

This revision derives from [S5](https://github.com/jonahsaunders/planar-studio/tree/6fe4a4bf061bf68bdb2dced7cd38892cdd4d4ad0/examples/PA300ONE-S5). Its original design and software licenses and third-party notices continue to apply. Keep the S5 and parent source distributions with this directory.

Local copies of [KiCad libraries](https://www.kicad.org/libraries/) are copyright their contributors under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) with the [KiCad electronic design exception](https://www.kicad.org/libraries/license/). This includes the standard KiCad footprints copied from KiCad 10 and adapted for legibility and adjusted by tools/build.py for front silkscreen line width. The S6 library also omits nonfunctional signal lands on selected internal layers, retains the two mechanical hold downs of J120 without electrical pin numbers and includes surface-mount capacitor, resistor and connector models. Those library modifications retain the same license. The local RP2350A footprint also changes exposed pad land and drill sizes and locations. Vendor names, mechanical models and supplier data retain their owners' rights.

[KiStack](https://github.com/BackplaneWorks/kistack/tree/91834a1b11c71c28939be9d23f670f174557a523) placement-side inspection and position conversion are covered by [the included MIT notice](source/KiStack-MIT.txt). The local pin_sides.py adapter operates on a saved KiCad board, skips unnumbered pads and does not assign an arbitrary largest signal pad to the centre.


# PA300ONE S5 source notices

This revision derives from [S4](https://github.com/jonahsaunders/planar-studio/tree/6fe4a4bf061bf68bdb2dced7cd38892cdd4d4ad0/examples/PA300ONE-S4). Its original design and software licenses and third-party notices continue to apply. Keep the S4 and parent source distributions with this directory.

Local copies of [KiCad libraries](https://www.kicad.org/libraries/) are copyright their contributors under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) with the [KiCad electronic design exception](https://www.kicad.org/libraries/license/). This includes the standard KiCad footprints copied from KiCad 10 and adjusted by tools/dfm.py for front silkscreen line width. Those library modifications retain the same license. The local RP2350A footprint also changes exposed pad land and drill sizes and locations. Vendor names, mechanical models and supplier data retain their owners' rights.

[KiStack](https://github.com/BackplaneWorks/kistack/tree/91834a1b11c71c28939be9d23f670f174557a523) placement-side inspection and position conversion are covered by [the included MIT notice](source/KiStack-MIT.txt). The local pin_sides.py adapter operates on a saved KiCad board, skips unnumbered pads and does not assign an arbitrary largest signal pad to the centre.
