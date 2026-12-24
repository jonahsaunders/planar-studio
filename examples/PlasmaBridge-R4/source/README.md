# Reproduce the PlasmaBridge reviews

[Current R4Q project](../R4Q/README.md) · [Backplane project selection](../BACKPLANE.md) · [Release blockers](../READINESS.md) · [Revision guide](../README.md#revision-guide)

**Engineering hold.** Run these checks offline. They verify files and simulated cases. No check grants hardware approval.

## R4R transfer checks

For the independent manufacturing process coupon and budget inquiry, see [the C01 checks and separate quotation packages](../manufacturing/README.md#reproduce-and-compare).

Run from the PlasmaBridge-R4 directory with KiCad 10.0.8 and its Python bindings, NumPy, g++ and libngspice 44.2. Keep the R4Q evidence in place. No network, hardware or live Backplane session is used.

```sh
/usr/bin/python3 -B source/r4r_check.py
/usr/bin/python3 -B source/r4r_budget.py
/usr/bin/python3 -B source/r4r_lock.py
/usr/bin/python3 -B source/r4r_spice.py
/usr/bin/python3 -B source/test_r4r.py
```

The first four commands compare temporary outputs to the tracked evidence. Pass `--write` to one of them only to regenerate that evidence. The KiCad comparison ignores report dates. Floating-point byte comparisons assume the same solver and toolchain. The SPICE matrix solves 216 distinct stuck-drive states per profile in four processes. The final test samples live transients and checks exclusions, the energy ledger, the netlist and every recorded case. See [the hold decision](../R4R/README.md).

## Transfer limiter

From the PlasmaBridge-R4 directory, run the following comparisons with NumPy, g++ and libngspice 44.2. The [results and model limits](../R4Q/transfer/README.md) apply only to the external circuit experiment. The original archived rows remain the control.

```sh
/usr/bin/python3 -B source/r4q_window.py
/usr/bin/python3 -B source/r4q_transfer.py
/usr/bin/python3 -B source/r4q_transfer_check.py
/usr/bin/python3 -B source/r4q_transfer_validation.py
/usr/bin/python3 -B source/test_r4q_transfer.py
```

The generators compare against saved results by default. Use the listed order for a deliberate rebuild in a scratch copy, appending `--write` to the three transfer generators only. The matrix preserves every original case ID. The verification step also checks that bypass failure and loss of delivery remain visible.

## R4Q checks

Use KiCad 10.0.8 with its Python bindings and libraries, NumPy, gcc, g++, Node and libngspice 44.2. Run from PlasmaBridge-R4. The default commands compare saved outputs. The generator programs accept `--write` for a rebuild in a disposable copy. The release status remains HOLD.

```sh
/usr/bin/python3 -B source/r4q_board.py
/usr/bin/python3 -B source/r4q_check.py
node source/sense_stock.mjs --r4q
node source/mfg_volume.mjs --r4q
/usr/bin/python3 -B source/mfg_fit.py --r4q
/usr/bin/python3 -B source/mfg_gate.py --r4q
/usr/bin/python3 -B source/r4q_control.py
/usr/bin/python3 -B source/r4q_magnetics.py
/usr/bin/python3 -B source/r4q_load.py
/usr/bin/python3 -B source/r4q_window.py
/usr/bin/python3 -B source/r4m_protocol.py --revision R4Q
/usr/bin/python3 -B source/test_r4q.py
```

For a future authorized lab record, supply one `--shutdown file.csv` argument for each optical and electrical trace in the same order. Each attempt object includes id, outcome, raw_sha256, shutdown_id, shutdown_sha256, bank_peak_V and disposition. Fill the criteria only from a signed protocol. Use the original [signal schema](protect_records.py) and the additional [shutdown schema](r4q_shutdown.py). Both captures must cover the same sampling instants. Times are nanoseconds, voltages in volts and currents in amperes. The checker uses positive power for the rolling limit so reverse energy cannot cancel a forward overload.

```sh
/usr/bin/python3 -B source/r4m_protocol.py --revision R4Q protocol.json a.csv b.csv control.csv --shutdown stop-a.csv --shutdown stop-b.csv --shutdown stop-control.csv
```

The C monitor has no target peripheral access. The 23 signed 32-bit replay words are indexed in [the C source](r4q_inhibit.c). Clocks use microseconds. The two sources each supply four millivolt readings and one milliamp reading. [The replay](r4q_control.py) generates a known baseline and indexed fault patches. The 29 diagnostic inputs require external verification. This software cannot replace an independent trip path.

## R4N checks

Use the KiCad 10.0.8 Python environment with NumPy, C++17 and libngspice 44.2. Run from the PlasmaBridge-R4 directory. The default commands compare saved artifacts. For a deliberate rebuild in a disposable copy, append `--write` to each R4N generator. Keep the reviewed image in place for the HTML report. See the [study limits](../R4N/README.md).

```sh
/usr/bin/python3 -B source/r4n_board.py
/usr/bin/python3 -B source/r4n_check.py
/usr/bin/python3 -B source/r4n_study.py
/usr/bin/python3 -B source/r4n_spice.py
/usr/bin/python3 -B source/r4n_fixture.py
/usr/bin/python3 -B source/r4n_tail.py
/usr/bin/python3 -B source/r4n_report.py
/usr/bin/python3 -B source/r4m_protocol.py --revision R4N
/usr/bin/python3 -B source/test_r4n.py
```

## R4M reproduction

Use a writable copy and run the commands from `examples/PlasmaBridge-R4`, or the extracted `PlasmaBridge-R4` directory. Keep all revision folders and libraries together. The R4M reference environment used KiCad CLI 10.0.8 with matching `pcbnew` bindings, Python 3.13 with NumPy and Node.js 24. The examples below use Linux interpreter and FreeCAD paths. Adapt them to your installation. Earlier mechanical studies require FreeCAD and Part. Earlier circuit simulations also use g++ and libngspice.

The following checks compare the CAD and review files without replacing the saved results. They use the bundled KiStack converter, PartFinder code and archived observations. No online credentials are needed.

```sh
export PYTHONPATH=/usr/lib/freecad/lib
/usr/bin/python3 -B source/mfg_board.py
/usr/bin/python3 -B source/mfg_check.py
node source/sense_stock.mjs --r4m
node source/mfg_volume.mjs
/usr/bin/python3 -B source/mfg_fit.py
/usr/bin/python3 -B source/mfg_gate.py
/usr/bin/python3 -B source/oscar_report.py
node source/oscar_review.mjs R4M/oscar/synthetic.csv
/usr/bin/python3 -B source/test_mfg.py
node --test source/test_oscar.mjs
/usr/bin/python3 -B source/mfg_3d.py
```

### Regenerate in a disposable copy

For regeneration only, append `--write` to the seven programs from `mfg_board.py` through `oscar_report.py`, including the two Node scripts. Keep `--r4m` on the stock replay. Run the three renders below after the board and fit checks and before generating the HTML with `oscar_report.py`. Renders are illustrative and can differ by renderer and platform.

```sh
kicad-cli pcb render --rotate '-36,0,-21' --zoom .76 --width 1580 --height 1420 --quality high --use-board-stackup-colors -o R4M/review/assembly.png R4M/PlasmaBridge_R4M.kicad_pcb
kicad-cli pcb render --rotate '-18,0,5' --zoom 5.8 --pivot '-15.35,14.1,0' --width 1500 --height 1150 --quality high --use-board-stackup-colors -o R4M/review/registration.png R4M/PlasmaBridge_R4M.kicad_pcb
kicad-cli pcb render --rotate '-16,0,4' --zoom .89 --width 1400 --height 1280 --quality high --use-board-stackup-colors -o R4M/fit/full-size.png R4M/fit/R4M-Fit-Only-HOLD.kicad_pcb
```

For the full assembly render, set `KICAD10_3DMODEL_DIR` to the KiCad 10 3D library root. To rebuild the [portable 3D ZIP](../R4M/review/PlasmaBridge-R4M-3D-HOLD.zip?raw=true) from a repository checkout, run `/usr/bin/python3 -B source/mfg_3d.py --write /path/to/kicad-packages3D` with the [10.0.6 library](https://gitlab.com/kicad/libraries/kicad-packages3D/-/tree/10.0.6), including credits and license. The script changes model paths only in the viewer copy and drops unavailable wire models from bare solder lands. Run it without arguments to check the ZIP against the source board, local models, 338 active positions and seven inhibits.

### Check supplier and inspection records

Use copies of the [tier inquiry](../R4M/review/tier-inquiry.csv) and [witness form](../R4M/review/fit-trace.csv). Replace filenames and the YYYY-MM-DD review date with actual values. For a five-board-only quote use the [separate checker](../PURCHASE.md#validate-a-response).

```sh
/usr/bin/python3 -B source/mfg_gate.py prices response.csv YYYY-MM-DD
/usr/bin/python3 -B source/mfg_gate.py trace inspection.csv
/usr/bin/python3 -B source/mfg_gate.py paste fit front.gbr back.gbr
```

The price check expects all rows from tier-inquiry.csv and returns nonzero for any unpriced tier. It assesses quantity, validity and reported cost by tier. It does not combine order scenarios. The trace check expects the 50 rows of fit-trace.csv with exact part identity, consistent serial and assembly lot, reel reference, evidence, reviewer and REVIEWED disposition. It checks completeness only.

The paste check compares KiCad-style X2 flash records with the stored geometry signature for the isolated witness. The comparison mode instead checks the full 913-opening list. This limited parser cannot qualify a stencil or certify general CAM. Process images, material thickness, registration, stencil coating, actual printed paste and supplier process acceptance remain separate. No release state is available.

Use the R4M copies of the forms. The earlier R4P log checker covers a different research question and different exposures. The OSCAR import has no actuator code. See [data contracts and sources](../R4M/oscar/README.md).

## R4M protection regression

Run from the PlasmaBridge-R4 directory. Use the existing KiCad 10 Python environment, NumPy, g++ with C++17 and libngspice 44.2. No network or target is needed. The hub simulation interface is not required. The offline converter in Backplane 0.17.2 (KiStack revision c42eda61158cc935b06098b94a542763be0ef804) matches the vendored copy. Optionally set `KISTACK_CONVERTER` to that release's `kistack/skills/export/scripts/convert_position.py` for a byte-checked external replay.

```sh
set -e
export OPENBLAS_NUM_THREADS=1
/usr/bin/python3 -B source/mfg_check.py
/usr/bin/python3 -B source/r4m_interlocks.py
/usr/bin/python3 -B source/r4m_energy.py
/usr/bin/python3 -B source/r4m_sense.py
/usr/bin/python3 -B source/r4m_spice.py
/usr/bin/python3 -B source/test_r4m_protection.py
```

The first five scripts compare regenerated evidence. For intentional updates in a review copy, append `--write` separately to the affected generator. Run `/usr/bin/python3 -B source/r4m_plot.py` with Matplotlib to regenerate the delay plot. Read [the circuit assumptions](../R4M/protection/README.md) and [acceptance criteria](../R4M/protection/interface.md) before interpreting results. The negative controls deliberately fail their engineering screens.

Run `/usr/bin/python3 -B source/r4m_protocol.py` without arguments to print the blank HOLD template. For authorized archived records, pass a completed protocol JSON path followed by the ordered attempt CSV paths. The checker has no actuation or release state.

## Two-node discharge and home optical exercise

From the same R4 directory, use the [review notes](../R4M/protection/dual/README.md) to distinguish the independent optical demonstration from the simulation and laboratory checks. Generate the self-contained offline HTML with Python 3 and the standard library. Choose a new output path.

```sh
python3 -B source/glow_bench.py ../../../GlowBench.html
```

To reproduce the engineering comparisons, run the commands below in the full KiCad environment described above. The two simulation commands compare results by default. Use `--write` only for intentional regeneration in a review copy. The slow coarse comparisons are preserved. No check authorizes hardware work.

```sh
set -e
export OPENBLAS_NUM_THREADS=1
/usr/bin/python3 -B source/r4m_dual.py
/usr/bin/python3 -B source/r4m_dual_spice.py
/usr/bin/python3 -B source/r4m_interlocks.py
/usr/bin/python3 -B source/test_r4m_protection.py
```

## Offline regression suite

From the same directory and Python environment, run all nine Python suites and the two Node test files. The two-node review passed 113 Python tests and nine Node tests. These are separate from the Planar Studio plugin workflow.

```sh
set -e
export PYTHONPATH=/usr/lib/freecad/lib
for suite in review purchase fit guard sense damped protect mfg r4m_protection
do
  /usr/bin/python3 -B "source/test_$suite.py"
done
node --test source/test_stock.mjs source/test_oscar.mjs
```

## Verify or package the example

Check any unmodified copy with `sha256sum -c SHA256SUMS.txt` from the PlasmaBridge-R4 directory. The manifest covers all packaged files except itself.

To make a fresh review archive from a Git checkout, confirm the tracked files and stage any intended additions first. The script reads the working contents of tracked files, rewrites `SHA256SUMS.txt` and requires a new output path outside this example. The following command writes the ZIP one level above the repository root.

```sh
python3 -B source/package_review.py ../../../PlasmaBridge-R4M-HOLD.zip
sha256sum -c SHA256SUMS.txt
```

After extraction, repeat the checksum check from the extracted project folder. The ZIP contains the R4 family. Rebuilding the original R4 and verifying its two generated README budgets requires the full repository.

## Original R4 reproduction

Use a disposable full checkout for the following historical steps. `project.py` also rewrites `NOTICE.md` and `magnetics/README.md` using the earlier R3 text. Preserve the maintained copies of those two files before comparing results. For R4M verification alone, skip the older generators.

The review project includes the KiCad schematics, symbols, board and footprints with project-local models. Use KiCad 10 with its standard model libraries. The Renco model is the only output choke.

To regenerate the CAD and checks, use a disposable copy of this repository with examples/PlasmaBridge-R3 and examples/PA300ONE-S4 alongside this directory. The cost reports also read the adjacent PlasmaBridge-R2 and plasmabridge-study folders. The scripts overwrite R4 outputs. Run these commands from examples/PlasmaBridge-R4 using Python 3 and KiCad CLI 10.0.6.

```sh
python source/project.py
python source/models.py
kicad-cli sch export bom --fields "Reference,Value,MPN,Core qty,Magnetic assembly,Ordering status" -o review/schematic.csv PlasmaBridge_R4.kicad_sch
kicad-cli pcb drc PlasmaBridge_R4.kicad_pcb -o review/drc-saved.txt --severity-all --schematic-parity
kicad-cli pcb drc PlasmaBridge_R4.kicad_pcb -o review/drc.txt --severity-all --schematic-parity --refill-zones
kicad-cli sch erc PlasmaBridge_R4.kicad_sch -o review/erc.txt --severity-all
python source/verify.py
python source/cost.py
python source/budget.py
```

Use the KiCad Python interpreter with pcbnew for `verify.py`. The budget check compares the price ledger, BOM quantities, supplier minimums and fee subtotals with the [R4 README](../README.md#five-board-planning-budget). Use `python source/budget.py --write` in a full checkout to refresh the marked section, then run the check again. The ZIP contains the review outputs. Regeneration needs the full repository.

Run `python source/envelope.py` followed by `python source/bank_check.py` with NumPy installed. The transfer replay checks R2 against all 648 inherited reference cases before changing L1 and using the R3 nominal T2 factor. It does not operate hardware. Prices and availability are offline snapshots.

The nominal magnetic envelopes use millimetres with the KiCad VRML scale. The Renco model represents the maximum body dimensions and approximate leads. Its axial opening is illustrative.

```sh
kicad-cli pcb render --rotate '-36,0,-21' --zoom .76 --width 1580 --height 1420 --quality high --use-board-stackup-colors -o review/assembly.png PlasmaBridge_R4.kicad_pcb
kicad-cli pcb render --rotate '-50,0,-28' --pivot '14.3,1.8,2.4' --zoom 3.7 --width 950 --height 860 --quality high --use-board-stackup-colors -o review/Renco.png PlasmaBridge_R4.kicad_pcb
```

For the original R4, follow the [saved Backplane review](../BACKPLANE.md) after regenerating the baseline. The new checks run directly against the R4 folder. The distribution hashes in [SHA256SUMS.txt](../SHA256SUMS.txt) cover the review package except the manifest itself.

[Main review](../README.md) · [KiStack notice](KiStack-MIT.txt)

## Unpowered prototype review

The main CAD generator applies both RFQ-HOLD and FIT-HOLD after rebuilding the baseline. The scripts below were checked with KiCad 10.0.8, its Python pcbnew module, NumPy and FreeCAD 1.0.0. The archive includes the inputs for these checks. Set PYTHONPATH to the directory containing the local FreeCAD and Part modules if required.

```sh
python3 -B source/review_r4.py
python3 -B source/purchase.py
python3 -B source/fit_review.py
python3 -B source/witness.py
PYTHONPATH=/usr/lib/freecad/lib python3 -B source/fit_mechanics.py
python3 -B source/bank_candidate.py
python3 -B source/fit_report.py
PYTHONPATH=/usr/lib/freecad/lib python3 -B source/test_fit.py
```

These commands verify the saved evidence. KiCad and the witness generator require a writable checkout for temporary work. For deliberate regeneration use --write in the same order on a disposable copy, excluding the tests. The witness generator verifies its temporary PCB in a sibling folder so it can reference the main project libraries. The STEP check reimports the saved solids and compares volumes, surface areas and centroids. Geometry kernel versions can change the exported STEP text.

The auxiliary project is PCB-only. Its DRC checks physical geometry. The full R4 tests retain schematic parity, ERC, saved DRC and zone refill. Dedicated rejection tests cover omissions, wrong coordinates and source codes, paste tools, missing and extra apertures, drill changes, added tracks, diagonal clearances, solid intersections and remaining energy failures. Keep separate inspection records outside the tracked templates.

```sh
kicad-cli pcb render --variant FIT-HOLD --rotate '-30,0,-20' --zoom 0.82 --width 1550 --height 1290 --quality high --use-board-stackup-colors -o review/fit/assembly.png PlasmaBridge_R4.kicad_pcb
kicad-cli pcb render --rotate '-21,0,-12' --zoom 0.89 --width 1440 --height 1050 --quality high --use-board-stackup-colors -o witness/assembly.png witness/R4-Witness-HOLD.kicad_pcb
python3 -B source/fit_report.py --standalone ../PlasmaBridge-R4-Fit-Review.html
```

The review report uses local images. Standalone export embeds both KiCad renders. No order file or production CAM is generated.

## Full-board R4G review

Run these checks from the parent PlasmaBridge-R4 folder on a writable copy with KiCad 10.0.8, its Python pcbnew module, NumPy and the local libraries. The R4G layout is derived from R4 and [the reviewed route list](guard-routes.json). Keep R4 as the regeneration input.

```sh
python3 -B source/guard_board.py
python3 -B source/guard_check.py
python3 -B source/guard_energy.py
python3 -B source/guard_host.py
python3 -B source/test_guard.py
python3 -B source/production_report.py
```

The first command builds a temporary sibling project, refills and compares the native CAD files byte for byte. The second compares the netlist, pad assignments, rules, route delta, component data, RFQ and fit variants, IPC-D-356 records, plots, drills, DRC, ERC and schematic parity. The energy command checks the passive ledger with nonzero magnetic states. The host command runs an inert sample observer. Use --write only for deliberate regeneration in a disposable checkout. Do not pass --write to the tests. Validate all outputs again after any change.

```sh
kicad-cli pcb render --rotate '-16,0,-13' --zoom 5.4 --pivot '-0.5,-0.3,0' --width 1570 --height 1160 --quality high --use-board-stackup-colors -o R4G/review/guard.png R4G/PlasmaBridge_R4G.kicad_pcb
python3 -B source/production_report.py --standalone ../PlasmaBridge-R4G-Review.html
python3 -B source/quote_check.py --r4g R4G/review/vendor-response.csv
```

The last command returns a nonzero status for incomplete, stale or invalid quotations. Keep the template unchanged when checking a completed copy. R4 and R4G have distinct line identifiers. Neither the quote checker nor any successful test grants release.

## R4S monitor revision

From the PlasmaBridge-R4 directory, use KiCad 10.0.8 with its pcbnew Python module, NumPy, the ngspice 44.2 shared library and Node. The default ngspice path on Linux is libngspice.so.0. NGSPICE_LIBRARY may name a specific installation. These checks compare saved results, including revision-specific hashes, against a regenerated copy. Keep the R4G project, footprints and shared parent directory in place. The board generator creates a temporary sibling project. Use a writable checkout.

```sh
python3 -B source/sense_board.py
python3 -B source/sense_check.py
python3 -B source/sense_study.py
python3 -B source/sense_faults.py
python3 -B source/sense_energy.py
node source/sense_stock.mjs
python3 -B source/test_sense.py
python3 -B source/sense_report.py
```

Use --write on each generator only for deliberate changes, in the order above. The tests take no generation flag. For a changed layout regenerate the PNG before the report.

```sh
kicad-cli pcb render --rotate '-14,0,8' --zoom 6.4 --pivot '7.2,-0.6,0' --width 1540 --height 1190 --quality high --use-board-stackup-colors -o R4S/review/monitor.png R4S/PlasmaBridge_R4S.kicad_pcb
python3 -B source/quote_check.py --r4s R4S/review/vendor-response.csv
```

The last check should return 1 on the empty template. Check a supplier response against the untouched R4S template. The 109 inquiry rows and archived coverage carry no purchasing authorization. The HTML report is self-contained. Review the [limitations and next steps](../R4S/README.md).

The shared-library adapter and reference CSV in sense_bench are from [PA300ONE-S4 simulation at e54d764](https://github.com/jonahsaunders/planar-studio/tree/e54d764e3225f4bc330bc036e5938b7d9d2eed74/examples/PA300ONE-S4/simulation). The transient template parameterizes that project's shot model for the retained monitor comparisons. See the [repository license](../LICENSE). The stock replay uses the [vendored GitHubPartFinder modules](partfinder/LICENSE) and the archived quote observations only. KiStack's [position converter](kistack/convert_position.py) checks the quote positions.

## R4D output bank

Use a writable checkout, KiCad 10.0.8, its pcbnew Python environment, NumPy, a C++17 compiler named g++, the ngspice 44.2 shared library, FreeCAD Part and Node. Run from PlasmaBridge-R4. The scripts create only offline numerical or CAD evidence. They preserve all previous projects.

```sh
python3 -B source/damped_board.py
PYTHONPATH=/usr/lib/freecad/lib python3 -B source/damped_fit.py
python3 -B source/damped_check.py
node source/sense_stock.mjs --r4d
python3 -B source/damped_study.py
python3 -B source/damped_spice.py
python3 -B source/damped_stress.py
python3 -B source/test_damped.py
python3 -B source/damped_report.py
```

The fit command uses the Linux FreeCAD path. The board generator compares a complete KiCad rebuild. The fit script checks STEP solids after export and compares their geometry with the saved envelopes. The checker creates temporary Gerbers, IPC and drill files. The numerical driver compiles a transient shared library in its temporary directory. Save intentional revisions by adding --write to each generator and the stock command in the order shown. The unit tests take no generation option. Before updating the report, regenerate its image from the checked layout.

```sh
kicad-cli pcb render --rotate '-20,0,8' --zoom 6.7 --pivot '15.9,-2.6,0' --width 1590 --height 1170 --quality high --use-board-stackup-colors -o R4D/review/bank.png R4D/PlasmaBridge_R4D.kicad_pcb
python3 -B source/quote_check.py --r4d R4D/review/vendor-response.csv
```

The quote command returns 1 with all 112 lines open on the original form. Use a separate response file when supplier evidence is available. The self-contained R4D report includes a local selector for all 648 starting cases. See [model exclusions and inspection records](../R4D/README.md) before evaluating the results.

## R4P reproduction

Run from the PlasmaBridge-R4 directory with R4D and the earlier projects intact. The checks use KiCad CLI 10.0.8, matching pcbnew bindings, Python with NumPy, FreeCAD and Part, g++ with C++17, libngspice and Node.js. They use offline models and archived inventory. Use the KiCad Python interpreter and FreeCAD module directory for the local installation.

```sh
export PYTHONPATH=/usr/lib/freecad/lib
/usr/bin/python3 -B source/protect_board.py
/usr/bin/python3 -B source/damped_fit.py --r4p
/usr/bin/python3 -B source/protect_check.py
node source/sense_stock.mjs --r4p
/usr/bin/python3 -B source/protect_study.py
/usr/bin/python3 -B source/protect_spice.py
/usr/bin/python3 -B source/protect_sense.py
/usr/bin/python3 -B source/protect_host.py
/usr/bin/python3 -B source/protect_magnetics.py
/usr/bin/python3 -B source/protect_review.py
/usr/bin/python3 -B source/protect_report.py
/usr/bin/python3 -B source/test_protect.py
/usr/bin/python3 -B source/quote_check.py --r4p R4P/review/vendor-response.csv
```

The last command intentionally returns 1 with 113 unpriced rows on the blank inquiry. Use a separate response copy. Reconcile the external equipment scope separately to prevent double counting.

For regeneration in a disposable working copy add `--write` to the generation commands through protect_report. Render the local view after regenerating the geometry and before rebuilding the report.

```sh
kicad-cli pcb render --rotate '-17,0,4' --zoom 4.4 --pivot '16.1,5.2,0' --width 1450 --height 1150 --quality high --use-board-stackup-colors -o R4P/review/port.png R4P/PlasmaBridge_R4P.kicad_pcb
```

- The observer uses synthetic 50 µs frames. It rejects nonmonotonic counters, intervals above 100 µs, data older than 50 µs, nonfinite values or readings outside a synthetic quiet band of ±0.1 V and ±0.01 A. These are regression choices. No discharge, safe contact or timing limits are established. Two consecutive clean low-reset frames and a new edge lead to WAIT. Release returns to observation. Missing samples must be reported to the replay, which has no hardware watchdog.
- For an already approved dataset use copies of the R4P record and signal templates. Supply separately approved identity, traceability, uncertainty, bandwidth, time alignment, thresholds and units. Run `/usr/bin/python3 -B source/protect_records.py metadata.json signals.csv`. It rejects blank templates. The sample file must have a uniform integer nanosecond timebase, a single flash marker, valid and interlocks_ok fields equal to 1, and a common calibrated basis for the optical channel and its threshold.
- The record checker requires a quiet prehistory, then coincident positive voltage, current and optical data throughout the declared interval after the flash. The period field is a sample count. It checks the full record for sampled peaks, moving rectangular means, forward and reverse rectangular energy sums and temperature. The electronics, timebase, signed limits and identity of any sample must be independently reviewed. A complete record still yields HOLD. No lab records are bundled.
- The shared solver preserves R4D behavior when all external actions are absent. The new output-current decay assumes forward current and a fixed aggregate diode drop. It omits contact dynamics and a load driving power back into the card. The standalone ngspice check uses finite switch resistances and an independent integration method.
