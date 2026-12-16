# PA300ONE S5

**Engineering hold. Do not fabricate, assemble, connect to mains or energize.** This research prototype retains the external 120 ± 5 V DC input boundary. Keep J7, R31–R34, R201 and R211 unpopulated. The primary-side returns can be hazardous relative to earth. An unlit LED cannot establish discharge or isolation.

[Open the KiCad project](PA300ONE_S5.kicad_pro) · [Schematic](PA300ONE_S5.kicad_sch) · [Board](PA300ONE_S5.kicad_pcb) · [JLCPCB review and cost](JLCPCB.md) · [Verification](VERIFICATION.md) · [Source notices](NOTICE.md)

S5 takes the [S4](../PA300ONE-S4) routing and three integrated planar flybacks forward. It keeps the 390 × 370 mm profile, four 2 oz copper layers, 2.0 mm laminate, 63 zones, six selectively plated edge spans, three global fiducials and 182 fence vias. Earlier revisions remain separate.

## Populated assembly

[Manufacturing audit](ASSEMBLY.md) · [Rotatable 3D model in ZIP](review/assembly/PA300ONE-S5.zip) · [Full top](review/assembly/S5-top.jpg) · [Opposite angle](review/assembly/S5-reverse.jpg) · [Underside](review/assembly/S5-bottom.jpg)

[![S5 populated board, engineering hold](review/assembly/S5-assembled.jpg)](review/assembly/S5-assembled.jpg)

All 311 fitted component sites and six custom magnetic models are shown. Seven DNP positions remain empty. Five JST headers require review for the 2.0 mm board. The assembly model contains simplified bodies and is unsuitable for enclosure tooling.

## Reading the board

[Front legend](review/legend-front.svg) · [Rear legend](review/legend-back.svg) · [Searchable component locator](review/locator.svg) · [Probe coordinates](review/service-pads.csv)

![Front service legend, schematic rendering](review/legend-front.svg)

Eight numbered functions, connector roles, twelve positive marks at the auxiliary electrolytics, no-fit warnings and outlined rail groups replace the sparse front labels. The back has separate USB and primary probe keys plus J4 and J122 pin maps. The front carries 245 visible reference fields plus standalone service labels. All 381 footprints appear in the locator, including crowded sites where printing a reference would cover another part.

The illustrations use the saved pad coordinates, legend anchors and linework. Text metrics and pad shapes are approximate. They omit copper, via details, three-dimensional bodies and some mechanical features. The back is displayed as viewed from behind. Use native KiCad for dimensions, stencil work and polarity.

## Rail indication

Each new pair consists of two exposed 1.6 mm circular lands with no paste or fitted component. Ten new lands bring the test-point count to 18. TP1–TP8 retain their existing signal assignments. All new branches run on F.Cu. No LED loads a GPIO, feedback divider, interlock or gate signal.

| Rail | Positive | Local return | Indicator | Resistor | Nominal current | Nominal load |
|---|---|---|---|---|---:|---:|
| USB VBUS | TP9 | TP10 · DGND | None | — | 0 | 0 |
| Logic 3.3 V | TP11 | TP12 · DGND | D401 | R401 · 1 kΩ | 1.50 mA | 4.95 mW |
| VHOT 5.1 V | TP13 | TP14 · PRI_GND | D402 | R402 · 1 kΩ | 3.30 mA | 16.83 mW |
| BIAS 15 V | TP15 | TP16 · PRI_GND | D403 | R403 · 10 kΩ | 1.32 mA | 19.80 mW |
| P_12V 12 V | TP17 | TP18 · PRI_GND | D404 | R404 · 10 kΩ | 1.02 mA | 12.24 mW |

Each [Kingbright low-current red LED](https://www.kingbrightusa.com/images/catalog/spec/apt1608lseck-j3-prv.pdf) has its cathode on pad 1 toward the local negative land. The simple calculation uses 1.8 V forward voltage and nominal rail and resistor values. Total estimated rail power is **53.82 mW**. Brightness, startup behavior, standby draw and thermal margin are unmeasured. A dim light may appear below regulation. Keep DGND, PRI_GND, AUX_RET, SEC_GND and H_RET distinct.

## What changed for fabrication

- Standardized 61 small logic vias and nine U4 thermal bores at 0.30 mm. The 0.60 mm logic lands give 0.15 mm radial rings. U4 uses 0.82 mm lands on a 1.25 mm grid, a 0.26 mm ring and four paste windows. The filled, capped process remains in scope.
- Set the project drill floor at 0.30 mm, moved two logic vias by 0.10 mm and adjusted the associated CORE segment. The supply branches add six return vias. The 978 existing pin assignments are unchanged.
- Extended the reference-domain clearance rules to the four indicator series nets. Front and back legend text is at least 1 mm tall with 0.16 mm minimum text stroke. Linework has a 0.15 mm minimum stroke.
- Specified the existing 100 nF, 50 V X7R 0805 type at C323, C343 and C363. Preserved the planar turns, copper, primary switch, protective parts, clearance rules and power connectors. Fitted performance remains unqualified.

## Open engineering work

There were no KiCad ERC or DRC findings and no drawn-pour cuts. **The return-path target is still open.** The three priority control nets have 16.57 mm total without a covered reference in the filled-copper screen against a target below 10 mm. U4's QFN land widths, assembly process, custom magnetics, protection, insulation and documented NASA performance requirements still need review and physical evidence. The [S4 performance assessment](../PA300ONE-S4/DESIGN.md) remains the baseline. No new NASA compliance claim is made.
