# PlasmaBridge in KiStack Backplane

**R4Q and R4R · engineering hold.** No order, fabrication, assembly, USB or mains connection, programming or power. See the [open evidence](READINESS.md) before reviewing the board.

## R4R project selection

Select [R4R](R4R/) to review the issue 39 limiter separately. The [project configuration](R4R/.backplane.json) points to the local schematic, PCB and native reports. The [offline converter review](R4R/review/placement-review.csv) preserves the 16 component positions in native coordinates. Six bare lands are excluded. [Pin order](R4R/review/pinmap.csv) is checked against the KiCad export. There is no live hub result or assembly release.

## R4Q project selection

Open [R4Q](R4Q/) with its parent libraries available. Verify the [selected files](R4Q/.backplane.json) and [board hashes](R4Q/review/summary.json). Check J123 and J124 remain separate. R159–R161 run from LOAD_P to the shared SEC_GND. Compare the [three new placements](R4Q/review/R4Q-placement-review.csv) and the [isolated fit study](R4Q/fit/summary.json). Offline conversion and native checks do not verify live hub operation.

## R4N project selection

Select [R4N](R4N/) for the prior charge-path revision. Keep its parent libraries available. The [Backplane configuration](R4N/.backplane.json) selects the board, schematic, project and saved reports. Compare [native checks](R4N/review/summary.json), [placement conversion](R4N/review/R4N-placement-review.csv) and [load transitions](R4N/README.md). The offline review uses KiStack's position converter and native KiCad 10 checks. Live hub behavior is unverified.

## R4M project selection

For issues 39–41, use the same R4M selection and the [independent protection review](R4M/protection/README.md). The [offline checks](source/README.md#r4m-protection-regression) verify the project hashes, KiStack placement conversion, netlist and open load boundary. The additional SPICE model represents missing external equipment and makes no change to the PCB.

1. [Get the project](README.md#get-the-project) and keep all local libraries with it. Select `examples/PlasmaBridge-R4/R4M` as the project directory in [Backplane](https://github.com/BackplaneWorks/Backplane).
2. Verify [the configuration](R4M/.backplane.json) selects the R4M [project](R4M/PlasmaBridge_R4M.kicad_pro), [schematic](R4M/PlasmaBridge_R4M.kicad_sch) and [board](R4M/PlasmaBridge_R4M.kicad_pcb). The parent directory selects the original R4.
3. Compare [ERC](R4M/review/erc.json), [saved DRC](R4M/review/drc.json) and the separate [refill and schematic parity result](R4M/review/drc-refill.json). Check the [summary](R4M/review/summary.json) against the selected board. The saved reports do not update when you edit the design.
4. Inspect J123 and J124 as separate, unterminated nodes. Compare the [seven empty positions](R4M/review/inhibit-inspection.csv), [five fiducials](R4M/review/registration.csv) and [U4 land pattern](R4M/review/fine-pitch.csv) with the layout.

Open the [R4M report](R4M/review/index.html?raw=true) locally for offline data review. Use the [fit-only project](R4M/fit/README.md) in KiCad to inspect the unconnected witness. The R4M [PartFinder list](R4M/review/R4M-partfinder-HOLD.csv) and [four-tier inquiry](PURCHASE.md) apply to the converter.

## R4P project selection

Select the [R4P directory](R4P/) for the preceding electrical study. Its [project settings](R4P/.backplane.json), [native reports](R4P/review/summary.json), [PartFinder basket](R4P/review/R4P-partfinder-HOLD.csv) and [standalone review](R4P/review/index.html) are separate from the root R4 baseline below. Keep parent libraries available.

## Inspect in Backplane

**Original R4 only.** The remaining sections document the [baseline](https://github.com/jonahsaunders/planar-studio/tree/d00c94cb01d44d85cca80a300d0a72400fec5f08/examples/PlasmaBridge-R4), its [offline report](review/backplane/index.html?raw=true) and [five-board quote](PURCHASE.md#decision).

Open the directory containing [.backplane.json](.backplane.json) as the project root. It selects the R4 project, schematic, PCB and the two saved check reports. In the project home, compare the board and schematic alongside [ERC](review/backplane/erc.json) and [saved-board DRC with schematic parity](review/backplane/drc.json). The [refilled DRC](review/backplane/drc-refill.json) is separate. No zones are saved back. All three reports include errors, warnings and exclusions. Check the source hashes in the summary when comparing revisions.

The report runs offline in a browser with JavaScript enabled. It has four views. Scrub the cycle chart, inspect guard demands, select a board reference or filter the parts. The PCB view is a map of placement origins and selected interface lands. The board editor is the source of truth for copper and dimensions.

## Stored energy · [#39](https://github.com/jonahsaunders/planar-studio/issues/39)

All 648 inherited rows are retained. The analytical check treats the charged C35/C36 bank and bleeder as a parallel network feeding the inherited series R–L load. Integration uses 520 fixed periods at 130 kHz, a zero initial series current and the 0.8 Ω series loss from the inherited study. The [energy ledger](review/backplane/energy.csv) reports each row at the end of its peak passive cycle. Load, series loss and shunt entries are cumulative. Capacitor and series inductance entries are the remaining stored energies. Their sum must agree with initial energy within 0.1 nJ at **every** cycle boundary before rounding.

For example, high-bank source row 4 starts with 198.000 mJ. At the end of bin 27, the model accounts for 82.879 mJ in the load, 1.950 mJ in series loss, 0.026 mJ in the bleeder, 50.303 mJ in the capacitor and 62.843 mJ in the series inductance. The bin average peaks at 700.397 W. The [two cycle traces](review/backplane/cycles.csv) include all 520 bins.

| High-bank source rows | Result |
| --- | --- |
| 75, 78, 81, 237, 240, 243 | One marginal passive case repeated at two input values and three delays. Neither variable acts in the passive solution. |
| 2, 5, 164, 167 | Above the ceiling only in the refined driven replay. |
| 108 of 324 | Above the ceiling with the stored bank alone. All agree with the refined zero-command classifications. |

**Why the coarse method missed six.** On the marginal row the original solver advances the coupled filter, then clips the negative filter current to zero. Charge has already moved during that substep. At eight substeps, sampling an isolated passive path at the same right endpoints gives 300.241 W. Keeping the split clamp gives 296.338 W. At 128 substeps those values become 300.256 W and 300.008 W. The [convergence sweep](review/backplane/convergence.csv) covers the first 40 bins through 512 substeps and reproduces both archived split-clamp peaks. The independent full-window integral gives 300.257 W. The dominant numerical error here comes from the treatment of the filter during each step.

**Circuit cross-check.** R41–R43 and R44–R46 form two 990 kΩ branches. The inherited 495 kΩ shunt represents these alone. Two sense dividers add 260 kΩ each at DC. Including both gives a nominal 102.96 kΩ equivalent, with 108 high-bank failures still present. This sensitivity ignores sense capacitance, clamps, fault-dependent loading, switching, magnetic history and plasma. No credit is assigned to the measurement channels for independent discharge. The [40 resistor perturbations](review/backplane/resistor-faults.csv) give linear DC equivalents only. Open dividers can also invalidate sensing.

The [12 screens](review/backplane/corners.csv) use nine combinations of the existing T2 estimates and an exploratory ±5% bank capacitance variation, plus the loaded DC case and loss of one or both bleed strings. The 96–108 failures per high-bank screen are counts across the same 324 rows. The low-bank zeros do not validate an operating window. The 300 W ceiling and inherited 325 V cutoff are unchanged. The driven results come from the [original comparison](review/bank-comparison.csv). Subtracting two peak values cannot determine bridge energy. The exact passive model omits L1, the bridge and a physical disconnect. Stored magnetic energy before transfer, driven energy accounting and interruption latency still need independent evidence.

## Guard and interface review · [#41](https://github.com/jonahsaunders/planar-studio/issues/41)

The [contact map](review/backplane/contacts.csv) joins numbered PCB pads to the KiCad XML netlist. Coordinates use the top-left drawing origin in millimetres. Same-net peers are direct electrical connections only. J8, J106–J108, J110, J118, J120–J122 and J201/J202 contribute 30 contacts. J7, R31–R34, R201 and R211 are separately verified as DNP in the board, schematic and population records.

The [contact matrix](review/backplane/contact-faults.csv) enumerates 30 single opens and 55 possible pairs within each connector. Five pairs are already common on the board, including J118 pins 2–3 and 4–5, J120 pins 1–3 and J122 pins 4–5 and 6–7. Treat the remaining 50 distinct-net shorts as unverified. A net name alone cannot demonstrate detection of a failed sensor or an external cable fault. J121 is a pilot-coil interface. J110 shares SOURCE_OK with the R125 output path, so the label alone is insufficient evidence of independent contact feedback.

The [logic screen](review/backplane/guard.csv) uses the saved pin assignments and the ideal functions of [U108](https://www.ti.com/lit/ds/symlink/sn74hc21.pdf), [U109](https://www.ti.com/lit/ds/symlink/sn74ahc74.pdf) and [U110/U111](https://www.ti.com/lit/ds/symlink/sn74lvc1g08.pdf). It checks all 2,048 combinations of seven observed inputs, two prior latch states and previous/current ARM levels. Both clear inputs and both output gates share READY. The ideal latches clear on a recognized demand and stay clear on recovery with ARM held.

Across seven low demands and eleven single stuck-high net faults, both buffers remain high in 18 pairs and one remains high in 14. A stuck-high READY alone leaves both high on all seven demands. Seven fault-free controls are recorded separately. These counts have no probability weighting. BUF0 and BUF1 are logic observations. The test does not simulate supply sequencing, analog thresholds, sensor independence, propagation, switch release, welded contacts, external equipment, safe restart or discharge. No separate reset or physical trip capability is established.

## Placement and parts · [#44](https://github.com/jonahsaunders/planar-studio/issues/44)

The KiStack position converter processes a temporary full position export with DNP excluded and the drill origin selected. The review then selects by intended SMT references and checks all 290 coordinates, sides and rotations modulo 360° against the CPL, population and SMT BOM. The SMT-only KiCad filter omitted U4 in KiCad 10.0.8. The [U4 pad review](review/backplane/U4-pins.csv) preserves all 60 perimeter pins and the exposed pad. Nine 0.30 mm plated bores on pad 61 form a 1.25 mm grid on DGND. Fill, cap, paste, polarity and assembly acceptance remain open. No placement file is released.

[GitHubPartFinder input](review/backplane/partfinder-HOLD.csv) · [Unresolved identifiers](review/backplane/unresolved.csv) · [Inventory results](review/backplane/stock.json) · [Six RFQs](BOM/unquoted-HOLD.csv)

For five boards with zero extras, 92 groups represent 1,590 units. The 318 per board include 307 conventional parts, one finished L1 and ten ferrite halves. D202 needs a manufacturer decision. R367 still has a specification in place of an MPN. The D1/D2 listing has a maker conflict. None of the three groups enters a lookup. DNPs, interface lands, tooling, RFQs and services are excluded. The original design still contains 311 conventional placements.

The replay uses a [dated extract](source/stock-2026-12-17.csv) of the [project's December 17 JLCPCB observations](https://github.com/jonahsaunders/planar-studio/blob/d00c94cb01d44d85cca80a300d0a72400fec5f08/examples/plasmabridge-sourcing/PlasmaBridge-R4-JLCPCB.csv). It checks exact R4 code/MPN pairs with observed quantities and minimums. 68 groups had coverage and three were short. The other 21 submitted groups remain unknown, including preorders and unavailable listings. The old 69-group count included a TDD listing for D1/D2 where the drawing specifies Taiwan Semiconductor. Both the replay and the live lookup exclude that group. No candidates from the separate cost review are substituted. Stock, approval, commercial terms and the historical budget are separate decisions.

## Reproduce

Use KiCad CLI 10 and a Python interpreter with matching pcbnew and NumPy, plus Node.js 22 or newer. The review was run with KiCad 10.0.8, Python 3.13, NumPy 2.2.4 and Node.js 24. From this folder on Debian with the KiCad Python bindings, run the following commands.

~~~sh
/usr/bin/python3 -B source/review_r4.py
/usr/bin/python3 -B source/test_review.py
node --test source/test_stock.mjs
~~~

The first command generates evidence in a temporary directory and compares it with the saved files. It ignores KiCad report dates, schema URLs and version strings. Use the same command with `--write` to refresh the reports after review. A changed topology or baseline requires reviewing the assertions. See [source reproduction](source/README.md) for the full R3-to-R4 rebuild and the inherited driven replay. The new checks run from this folder alone, including when the sibling sourcing directory is absent.

The offline commands never call suppliers. For an optional live stock comparison, `node source/availability.mjs --live` sends identifiers to the public JLCPCB, DigiKey and Mouser indexes through tscircuit. It writes a separate ignored `partfinder-live/` folder and leaves the snapshot untouched. Shortage and unknown results return nonzero. No credentials are read and no procurement is performed.

## Source credits

[KiStack at 91834a1](https://github.com/BackplaneWorks/kistack/tree/91834a1b11c71c28939be9d23f670f174557a523) supplies the unchanged placement converter. The saved-board side grouping in [inspect_r4.py](source/inspect_r4.py) adapts pin_sides.py to ignore unnumbered pads and separate drill pads. [KiStack MIT notice](source/KiStack-MIT.txt). [Backplane project home](https://github.com/BackplaneWorks/Backplane/blob/main/docs/project-home.md) describes saved-file selection.

The BOM parser, checker, providers and report renderer in [source/partfinder](source/partfinder) come from [GitHubPartFinder at f6f8440](https://github.com/jonahsaunders/GitHubPartFinder/tree/f6f8440136183b15d4784a92286459ea5a42c605/src) under its [MIT license](source/partfinder/LICENSE). The R4 adapter, offline source and tests are local. [Existing project notices](NOTICE.md) remain in effect.
