# PA300ONE S7J

S7J puts the main planar transformer and three auxiliary flyback converters on one 390 × 370 mm, four-layer board. All 290 surface-mount parts sit on the top face. The 2.0 mm board still needs plated edges and a separate assembly step for through-hole parts and custom magnetics.

> [!CAUTION]
> **Engineering hold. Do not order, fabricate, assemble, program or energize this board.** The design is unbuilt. See the [open issues](#engineering-hold) before reviewing the files.

[KiCad project](PA300ONE_S7J.kicad_pro) · [PCB](PA300ONE_S7J.kicad_pcb) · [Schematic](PA300ONE_S7J.kicad_sch) · [Schematic PDF](review/schematic.pdf) · [Assembly and cost review](PA300ONE-Review.pdf)

[![S7J component side with the planar transformers, connector locations and plated edges](review/assembly/top.png)](review/assembly/top.png)

[Perspective](review/assembly/perspective.png) · [Underside](review/assembly/bottom.png) · [Front copper](review/layers/PA300ONE_S7J-F_Cu.svg) · [Inner 1](review/layers/PA300ONE_S7J-In1_Cu.svg) · [Inner 2](review/layers/PA300ONE_S7J-In2_Cu.svg) · [Back copper](review/layers/PA300ONE_S7J-B_Cu.svg)

## Project files

**[Download the complete S7J review package](../PA300ONE-S7J-HOLD.zip?raw=true)** and extract the folder with its local libraries. Open the folder in Backplane or open [PA300ONE_S7J.kicad_pro](PA300ONE_S7J.kicad_pro) in KiCad 10. The [Backplane configuration](.backplane.json) selects the matching board and schematic. The ZIP and this directory each include a checksum list for their own contents.

S7J builds on [S6](https://github.com/jonahsaunders/planar-studio/tree/6fe4a4bf061bf68bdb2dced7cd38892cdd4d4ad0/examples/PA300ONE-S6). The [six-page comparison](PA300ONE-Review.pdf) covers two variants. Use the S7J drawings and files together. The KiStack pin and placement checks ran against the saved board using the S6 adapters. There was no live Backplane IPC session or supplier upload.

## Engineering hold

- **Electrical review** — Earlier simulations still show power-limit overshoots, pulse shortfalls and sense-rail excursions. See the [inherited results](https://github.com/jonahsaunders/planar-studio/tree/6fe4a4bf061bf68bdb2dced7cd38892cdd4d4ad0/examples/PA300ONE-S6/VERIFICATION.md). The study assumes an independent 115–125 V DC source. No mains connection is approved. Keep J7, R31–R34, R201 and R211 unpopulated.
- **Fabrication** — JLCPCB has yet to confirm the six plated edge sections, U4’s narrow lands and selective fill and cap for its nine thermal holes. The [fabrication checks](review/assembly/dfm.json) cover geometry only.
- **Assembly** — The [parts review](review/summary.json) leaves 21 positions unresolved. Confirm the harness changes and obtain sourcing and assembly approval. Neither variant has undergone hardware tests.

## Assembly and cost changes

The proposed process uses JLCPCB Standard assembly on the top face. A second operation covers 21 through-hole parts and six custom magnetics. J8, J118 and J122 need matching PH housings and contacts. J121 keeps 3.96 mm pitch but uses a different manufacturer. Establish the exact mating pair and polarity with physical samples. Check the JST PH laminate applicability, including J120, load, peel, retention, pin 1 and clearances with the harness installed. The pilot coil header has a new land pattern based on the [DEALON drawing](https://atta.szlcsc.com/upload/public/pdf/source/20220818/CF69F5412AF149D49FADEADEBCD31B1B.pdf). The two clips are mechanical lands. D101 moves into line with the coil terminals.

The model projects a saving of $2.89 for five boards before harness changes, with one net SMT feeder removed. A $0.58 increase per board in cable costs erases that result. For 50 boards the same scenario adds $2.38. The four header changes eliminate 20 drilled holes. No economy from a thinner substrate or fewer copper layers is assumed.

The purchasing model uses public reference prices, pack multiples and published Standard fees. There is no JLCPCB quote. Change the assumptions in [prices.csv](tools/prices.csv) and rerun `cost.py` for the lot sizes shown. Use `--harness` for extra harness cost per board and `--old-labor` for the original four headers’ assembly cost per board. The estimates exclude source qualification and the actual prices of unresolved items. The price inputs cover changed purchases only. Common screening, setup, large size, mask, panel, stencil, shipping and other unchanged expenses receive no savings credit.

## Review files

| File | Purpose |
| --- | --- |
| [Top](review/assembly/top.png) · [Perspective](review/assembly/perspective.png) · [Reverse](review/assembly/bottom.png) | KiCad renders, including simplified envelopes |
| [Schematic](review/schematic.pdf) · [Layer views](review/layers) | Electrical and copper review |
| [Pairs and codes](review/assembly/SMT-BOM-HOLD.csv) · [Top placements](review/assembly/SMT-CPL-HOLD.csv) | Exactly 290 matching references. The files are incomplete for ordering. |
| [Other processes](review/assembly/secondary-assembly-HOLD.csv) · [DNP](review/assembly/do-not-fit.csv) · [Harness](review/assembly/harness-pins.csv) | Through-hole and magnetic parts, inhibits and pin order |
| [Candidate feeders](review/assembly/feeders-HOLD.csv) · [Open items](review/assembly/quotes-SMT.csv) | Part IDs are leads for sourcing. Confirm exact stock, substitutions, orientation and ratings. |
| [Selected changes](review/assembly/selection-changes.csv) · [Candidate sources](tools/choices.csv) | Procurement and placement changes relative to S6 |
| [Cost inputs](tools/prices.csv) · [Detail](review/cost-detail.csv) · [Scenarios](review/cost-scenarios.csv) | USD savings against S6 by batch size |
| [Selective fill](review/U4-selective-fill.csv) · [Plating](edge-map.csv) · [Oversize vias](review/assembly/no-blanket-fill.csv) | Include the drawings on pages 5 and 6 of the comparison during any DFM review |
| [Checks](review/validation.json) · [DRC](review/drc.rpt) · [ERC](review/erc.rpt) · [Geometry](review/assembly/dfm.json) | Geometry and connectivity evidence |
| [Route changes](review/reference-change.csv) · [Gaps](review/exceptions.csv) · [All nets](review/route-nets.csv) | Coverage and trace length screens. See also the measured changes in the comparison. |

Only the files under review/assembly starting with SMT- form the top-side review pair. The broader files directly in review include through-hole estimates and are for internal checks. Use the front view and lower-left datum for the CPL, edge and thermal-hole tables. The file lists CAD anchors and angles. Nozzle centers still need calibration. Compare package centers and orientation against the JLCPCB parts preview, especially USB, LEDs, polarized parts, pin 1 and holds. The layer views and the clearance, routing and body-envelope audits use top-left board coordinates. Their Y axis is inverted relative to the CPL.

The internal CAM-HOLD archive contains Gerbers and drills for inspection only. These do not request selective fill and cap, declare plated sidewalls or resolve the U4 pad limit on their own. Do not use it for production. The reference documents and bill of materials retain all engineering holds.

## Design limits and validation

S7J and S7C reuse a 50 V X7R part at 24 locations, share the existing 10 kΩ and 1 kΩ 0805 choices at 28 positions, and use the 100 Ω high-power candidate at R208. Verify the actual capacitor curves under bias, resistor TCR, dissipation and pulse ratings. C30 uses a larger footprint with a closer supply transition and a shorter U7 bypass connection. The auxiliary shunt candidate remains 0.43 Ω, 1% and 1 W. Confirm pulse margin, current sense routing, thermal derating, VS divider tolerances, clamp loss, controller suffix and all remaining sourcing decisions. R367 retains 21.9 kΩ with no qualified MPN. The catalog and comparison include provisional items. Neither proves availability.

All 1,004 unique pin-to-net records and nominal values are unchanged. The nine S6 solder risks were at D322/D342/D362, R321/R341/R361, R43, R140 and C364. None remain. U4 retains nine intentional plated thermal holes. The report distinguishes a drill edge intersecting a land from ordinary annular copper or a short covered trace. A local via check does not qualify the entire fabrication process.

The 76-net screen uses filled reference copper sampled at intervals no greater than 0.1 mm. H_K is longer. The uncovered H_SENSE length decreases from 6.2408 to 5.6033 mm. Check the new signal geometry and switching coupling. No electromagnetic simulation, thermal qualification or bench measurement is implied. Earlier [requirements](https://github.com/jonahsaunders/planar-studio/tree/6fe4a4bf061bf68bdb2dced7cd38892cdd4d4ad0/examples/PA300ONE-S3/REQUIREMENTS.md), [performance study](https://github.com/jonahsaunders/planar-studio/tree/6fe4a4bf061bf68bdb2dced7cd38892cdd4d4ad0/examples/PA300ONE-S4/DESIGN.md) and [open failures](https://github.com/jonahsaunders/planar-studio/tree/6fe4a4bf061bf68bdb2dced7cd38892cdd4d4ad0/examples/PA300ONE-S6/VERIFICATION.md) still apply. Neither project includes firmware for operating the hardware.

## Reproduction

Use the KiCad 10.0.6 Python interpreter with pcbnew and the matching kicad-cli on PATH. Standard KiCad libraries and 3D models are needed for library parity and complete views. Run from a disposable extracted copy because these commands replace review files. The PDF comparison is a snapshot of this build.

```sh
python tools/verify.py --views
```

This sequence checks the saved native files, refreshes the evidence and never orders or controls equipment. KiCad may print a registry preferences warning under the Windows sandbox. Inspect the exit status and output reports. The original build also showed that warning. The separate `tools/rebuild.py` script overwrites this variant if explicitly run with an absolute path to the matching S6 source directory. Do this only in a new scratch copy. UUIDs, timestamps and checksums can change. SHA256SUMS.txt refers only to the distributed files.

[Source notices](NOTICE.md) · [Repository license](LICENSE) · [KiStack notice](tools/KiStack-MIT.txt)
