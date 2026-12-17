# PA300ONE S5 source notices

This revision derives from [S4](../PA300ONE-S4). Its original design and software licenses and third-party notices continue to apply. Keep the S4 and parent source distributions with this directory.

Local copies of [KiCad libraries](https://www.kicad.org/libraries/) are copyright their contributors under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) with the [KiCad electronic design exception](https://www.kicad.org/libraries/license/). This includes the standard KiCad footprints copied from KiCad 10 and adjusted by tools/dfm.py for front silkscreen line width. Those library modifications retain the same license. The local RP2350A footprint also changes exposed pad land and drill sizes and locations. Vendor names, mechanical models and supplier data retain their owners' rights.

[KiStack](https://github.com/BackplaneWorks/kistack/tree/91834a1b11c71c28939be9d23f670f174557a523) placement-side inspection and position conversion are covered by [the included MIT notice](tools/KiStack-MIT.txt). The local pin_sides.py adapter operates on a saved KiCad board, skips unnumbered pads and does not assign an arbitrary largest signal pad to the centre.
