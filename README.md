<h1 align="center">Planar Studio</h1>

<p align="center">
  Design PCB magnetics, motors, sensors and RF structures in KiCad.<br>
  Compare designs on your layer stack, then place the copper in one undoable edit.
</p>

<p align="center">
  <a href="https://github.com/jonahsaunders/planar-studio/actions/workflows/release.yml"><img src="https://github.com/jonahsaunders/planar-studio/actions/workflows/release.yml/badge.svg?branch=main" alt="KiCad installer build"></a>
  <a href="https://www.kicad.org/"><img src="https://img.shields.io/badge/KiCad-9.0.1%2B-314CB0" alt="KiCad 9.0.1 or newer"></a>
  <a href="LICENSE"><img alt="MIT license" src="https://img.shields.io/badge/license-MIT-blue"></a>
</p>

<p align="center">
  <a href="https://github.com/jonahsaunders/planar-studio/releases/download/v2.0.0/planar-studio-2.0.0.zip"><strong>Download v2.0.0 preview</strong></a> ·
  <a href="#install">Install</a> · <a href="#offline-demo">Offline demo</a> ·
  <a href="#latest-features">What’s new</a> · <a href="docs/gallery.md">Gallery</a> ·
  <a href="#hardware-examples">Hardware</a> · <a href="#guides">Guides</a>
</p>

[![KiCad rendering of the PA300 with the planar transformer in the centre of the four-layer board](examples/pa300-c3-dfm3/images/pa300-assembly.jpg)](examples/pa300-c3-dfm3/README.md)

<p align="center">
  <strong><a href="examples/pa300-c3-dfm3/README.md">PA300 · Planar plasma power supply</a></strong><br>
  KiCad render of an unbuilt 300 W design. <strong>Engineering hold. Do not fabricate or energize.</strong><br>
  <a href="examples/pa300-c3-dfm3/README.md#board-tour">Board tour</a> ·
  <a href="examples/pa300-c3-dfm3/README.md#inside-the-planar-transformer">Winding layers</a> ·
  <a href="examples/pa300-c3-dfm3/VALIDATION.md">Test results</a>
</p>

## Latest features

Version 2.0 includes **ten design workspaces**. Open **More designs** for these five additions or [explore the original five](#explore-the-workspaces).

| Workspace | What you can design and check |
| --- | --- |
| **Wireless power** | Size both coils, calculate series compensation and view both boards in 3D. Check coupling and load power, then sweep receiver offset to estimate efficiency. Place the transmitter and export the receiver separately. |
| **Current sensing** | Lay out a full Rogowski winding or a differential pair. Check the available bore, sensitivity and open-circuit signal. Add the aperture to the destination PCB. |
| **Position sensing** | Arrange four pickups for a linear or rotary encoder. Compare two differential signals as the target moves or its clearance changes. |
| **Transmission lines** | Match trace width to a target impedance for microstrip, differential microstrip, stripline or coplanar waveguide. Check delay and phase against the selected stack. |
| **PCB heater** | Solve for the meander length that gives a target resistance. Inspect current, power density and the effect of copper temperature at a fixed voltage. |

## Install

The **2.0.0 development preview** targets KiCad **9.0.1 or newer** on
Windows, macOS and Linux. Back up your projects and settings before upgrading.

1. Download [planar-studio-2.0.0.zip](https://github.com/jonahsaunders/planar-studio/releases/download/v2.0.0/planar-studio-2.0.0.zip) and leave it zipped.
2. In KiCad’s Project Manager, open **Plugin and Content Manager → Install from File**.
3. Select the installer ZIP, apply pending changes and restart KiCad.
4. Open PCB Editor and launch **Planar Studio** once its Python environment is ready.

[All releases](https://github.com/jonahsaunders/planar-studio/releases) · [Previous v1.6.0 prerelease](https://github.com/jonahsaunders/planar-studio/releases/tag/v1.6.0) · [Build from source](docs/development.md#build-an-installer)

<details>
<summary>Upgrading or getting a metadata error?</summary>

Close Planar Studio and PCB Editor. Uninstall the old version in **Plugin and
Content Manager → Installed** and apply the changes before installing the new
ZIP. Keep the settings folder for saved designs. Choose the packaged installer
from the release assets. **Code → Download ZIP** contains source files.

</details>

### Offline demo

Open a [successful test run](https://github.com/jonahsaunders/planar-studio/actions/workflows/tests.yml?query=branch%3Aexperimental+is%3Asuccess)
while signed in to GitHub. Download the **planar-studio-demo** artifact,
extract it and open `planar-studio-demo.html` locally. You can design, run
internal studies and export files offline. Live board edits and local solver
jobs require the plugin.

The [2.0 preview checks](https://github.com/jonahsaunders/planar-studio/actions/runs/48897243135)
also cover the KiCad 9 and 10 installers, desktop and compact layouts, validation
data and an openEMS patch benchmark. To build the demo yourself, see the [offline build instructions](docs/development.md#build-the-offline-demo)
and [optional Rust/WebAssembly acceleration](docs/studio.md#reproduce-and-extend).

## Try a design

1. Open **Projects → Starter projects → Square impedance coupon**. Under
   **Revisions**, name the starting design and choose **Keep revision**.
2. Choose **Guided**, set **0.88 µH** and a **40 mm** maximum span, then
   **Generate candidates**. Pick a point on the plot and choose **Overlay**
   to compare the copper and electrical estimates.
3. Choose **Apply candidate** to refine it in **Expert**. Press **D** for
   live dimensions. Drag a handle or enter a value, then use **Revisions →
   Compare with current** to see what changed.
4. In **Verify → Requirements**, save your actual limits. Set process ranges
   in **Design tools → Tolerances** and choose **Run yield study** in **Verify**.
   Select a failed check to inspect its setting or use **Find alternative**.
5. Save the project to keep named revisions. Export a board or review the
   placement in KiCad. Refill zones and run KiCad DRC on the destination board.

[Follow the verification walkthrough](docs/verification.md) · [Explore the desktop controls](docs/studio.md#desktop-controls)

<a name="search-compare-and-recover-designs"></a>
<details>
<summary><strong>Search, compare and recover designs</strong></summary>

- **Guided search** covers regular inductors, spiral rotary and dual-rotor
  motors, LC and distributed filters, air-core transformers, rectangular
  patches and NFC loops. Use **Expert** for the full range of constructions.
  Lock dimensions in **Search settings**. **Quick** tries up to five variants.
  **Adaptive** splits 24 or 80 trials between two workers.
- **Candidate ranking** compares target error, footprint, electrical performance,
  copper volume and estimated cost per board. Enter batch size and fabrication
  rates to compare costs. A star means no other tested option improves one
  metric without sacrificing another. Expand **Excluded options** to see
  why candidates failed.
- **Revisions** let you pin a design for this session or save named snapshots.
  Compare copper at a common origin, frequency responses and, where available,
  temperature maps on the same scale. Undo or redo edits, reapply a single
  value from **Parameter history**, or open an autosave through
  **Projects → Recover drafts**.
- **Canvas controls** let you select a track, pad, via or layer and jump to its
  parameters. Resize or collapse panels, press **Shift+F** to focus the canvas
  and use **Ctrl+K** or **⌘K** to find a command or workspace.

</details>

<a name="inspect-and-simulate-the-copper"></a>
<details>
<summary><strong>Inspect and simulate the copper</strong></summary>

- Switch from **Layout** to an exploded **3D** view or slide a **Section**
  through the board to inspect the layer stack. For inductors, wireless
  transmitters and heaters, **Fields** shows the magnetic field above the
  copper and **Thermal** estimates steady temperature rise from copper loss
  and the cooling assumptions you supply.
- In **Simulation**, compare lumped and distributed impedance for regular
  single-layer and series spirals. Inspect current across the trace, mesh
  refinement, via and contact losses, dielectric effects, plane capacitance
  and coupling to a nearby shorted loop.
- [Export solver inputs](docs/experimental.md#export-a-solver-project) or run
  installed copies of **FastHenry** for winding impedance, **FEMM** for
  whole-turn, single-layer circular coils and **openEMS** for edge-fed
  rectangular patches. Monitor or cancel jobs, import results and attach
  studies to a design. Changed inputs flag older results as stale.

</details>

<a name="verify-against-process-limits-and-measurements"></a>
<details>
<summary><strong>Verify against process limits and measurements</strong></summary>

- Set limits for inductance, Q, self-resonance margin, span,
  temperature rise, winding loss and yield. Rank inductors by estimated
  yield using a 12-sample screen. Reuse the same process settings and saved
  requirements in a larger study to identify failing limits and see which
  inputs matter most.
- [Tolerance studies](docs/design-tools.md#manufacturing-tolerances) use
  repeatable samples of etch width, foil thickness, dielectric thickness and
  permittivity. Set the correlation between etch and copper thickness,
  inspect response percentiles and check distributed filters against an S21
  mask. The 95% Wilson interval measures sampling uncertainty under the
  chosen assumptions.
- Import CSV or Touchstone sweeps, or read a paused **NanoVNA-H** over Web Serial.
  Record the fixture and calibration plane, compensate with open and short
  standards and compare measured resistance, reactance and phase with the model.
  **Prototype calibration** scores the correction on withheld frequencies
  without changing the design or pass criteria.
- Check [published measurements and model errors](examples/validation/README.md).
  The 21 oval and square comparisons are separate from the 16 unmeasured process
  cases. For a worked example, the [TxB coil](examples/measured-inductor/README.md)
  clears a 3× resonance requirement at 25 MHz in the model (3.42×) but misses it
  on the bench (2.82×).

</details>

<a name="review-placement-and-prepare-manufacturing-files"></a>
<details>
<summary><strong>Review placement and prepare manufacturing files</strong></summary>

- **Fabrication profiles** capture a KiCad stack or start from editable two-,
  four- and six-layer examples. Search the material and core library, check
  JLCPCB or PCBWay process limits and confirm the actual stack with your supplier.
  Design JSON (schema 2) preserves effective RF spacing and foil dimensions.
- **Manufacturing → Board copper and placement** reads an open or imported board.
  Inspect routed length and estimated resistance by net and layer, compare
  locations and orientations, and select conflicts in KiCad. Route inductors
  around existing tracks, pads, vias, drills, cutouts and supported keepouts.
- **Review placement** shows old and proposed copper. Check layer availability,
  net mappings, clearances, winding bypasses and changes to the board.
  **Check KiCad rules** compares DRC findings before and after the proposed edit.
- **Edit KiCad selection** reopens a placement from selected copper or a label.
  **Select on board** locates it in PCB Editor. Use **Import track settings**
  to recover a position shift or uniform inductor width change when the traces
  match. Review missing or modified items before replacement, or open a
  separate copy to preserve manual routing.
- **Build package** bundles the standalone KiCad board, design and geometry
  JSON, SVG drawing, vector PDF and review results. Export a separate four-wire
  measurement coupon, inspect a standard Gerber layer, link a schematic symbol
  by sheet and UUID, or move a linked project with its unchanged KiCad board.
  Run DRC on a temporary copy and repeat it on the final board.

</details>

## Hardware examples

These boards are **unbuilt prototypes**. The stated ratings are design targets. Read the validation records and manufacturing holds before considering a build.

### PA300 C3 DFM3A · Planar plasma power supply

The board’s four copper layers form a transformer with four primary turns and fourteen secondary turns. [See the windings layer by layer](examples/pa300-c3-dfm3/README.md#inside-the-planar-transformer) or [inspect the silkscreen](examples/pa300-c3-dfm3/checks/silkscreen.svg).

[![PA300 component layout from the controller at left to the output filter at right](examples/pa300-c3-dfm3/images/pa300-top.jpg)](examples/pa300-c3-dfm3/README.md)

> [!CAUTION]
> **Engineering hold. Do not order, assemble or energize.** The PA300 exceeds its limits in load and fault simulations. Independent hardware shutdown, thermal and insulation checks, and supplier approval remain open.

[Design review](examples/pa300-c3-dfm3/README.md) · [KiCad PCB](examples/pa300-c3-dfm3/hardware/PA300.kicad_pcb) · [Schematic](examples/pa300-c3-dfm3/hardware/PA300.kicad_sch) · [Fabricator review sheet](examples/pa300-c3-dfm3/manufacturing/CAM-REVIEW.md) · [JLCPCB review](examples/pa300-c3-dfm3/manufacturing/README.md) · [Validation](examples/pa300-c3-dfm3/VALIDATION.md)

| 5 W flyback | 60 W GaN converter | CoilTile sensor |
| --- | --- | --- |
| [![Flyback board assembly](examples/planar-flyback-5w/evidence/audit/board-3d-assembled.png)](examples/planar-flyback-5w/README.md) | [![GaN converter board](examples/planar-gan-60w/Board-perspective.png)](examples/planar-gan-60w/README.md) | [![CoilTile sensor array](examples/coil-tile/evidence/assembled-board-top.png)](examples/coil-tile/README.md) |

### 5 W planar flyback example

[Explore the six-layer 18–36 V to 5 V flyback](examples/planar-flyback-5w/README.md)
· [A10 review package](examples/PS-FLYBACK-5W-A10-review-package.zip)
· [Validation record](examples/planar-flyback-5w/VALIDATION.md)

### 60 W GaN planar LLC example

[Explore the eight-layer 48 V to 12 V converter](examples/planar-gan-60w/README.md)
· [A14 KiCad package](examples/PS-GAN-60W-A14-KiCad.zip)
· [Manufacturing hold](examples/planar-gan-60w/Manufacturing-audit.html)
· [Validation record](examples/planar-gan-60w/VALIDATION.md)

### CoilTile USB inductive sensing example

[Explore the four-coil sensor and USB logger](examples/coil-tile/README.md)
· [Schematic](examples/coil-tile/docs/CoilTile-schematic.pdf)
· [Compare four-channel captures](examples/validation/README.md#collect-new-observations)
· [Assembly notes](examples/coil-tile/manufacturing/ORDER-NOTES.md)

[Browse all hardware examples](examples/README.md)

## Explore the workspaces

The five original workspaces share the same editor, revision history and review tools. Select the illustration to open the gallery.

[![Inductor, transformer, motor, filter and antenna layouts](docs/feature-overview.svg)](docs/gallery.md)

| Workspace | Design options |
| --- | --- |
| [Inductors](docs/winding-obstacles.md) | Shape single-layer and multilayer spirals, route series transitions, model coupled coils and compare impedance sweeps. |
| [Transformers](docs/transformer-design.md) | Edit air-core pairs or ferrite winding stacks, compare loaded designs, check operating envelopes and export build packages. |
| [PCB motors](docs/motor-families.md) | Design rotary, stepper, linear, dual-rotor and planar motors. Compare six planar constructions, route radial wave windings and study sizing, field maps, loaded moves and microstep calibration. |
| [Filters](docs/design-tools.md#filter-tuning) | Synthesize LC, EMI and distributed networks. Select signal and reference layers, tune hairpin taps and resonators, and compare loss and mask compliance. |
| [Antennas](docs/gallery.md#antenna-types) | Explore 29 layouts including patches, arrays, slots, dipoles, directional antennas and NFC loops. Review surface or drilled feeds and reference-plane clearance. |

[Workspace screenshots](docs/workspace-tour.md) · [Motor studies](docs/design-tools.md#motor-sizing) · [Antenna families](docs/creator-families.md#antenna-families)

## Guides

Use model results to compare designs. Check the actual stack, return paths,
cooling and resonance margin with your fabricator, simulation and bench
measurements before committing to production.

- [Desktop guide](docs/studio.md) and [guided search by workspace](docs/experimental.md)
- [Design tools](docs/design-tools.md), [engineering models and limits](docs/engineering-models.md) and [common PCB issues](docs/common-pcb-issues.md)
- [Two-coil impedance test board](examples/inductor-coupons/README.md) and [prototype calibration](docs/verification.md#compare-with-a-prototype)
- [FieldBuck Crossover](examples/field-buck-crossover/README.md) · 5 V to 3.3 V PCB inductor experiment, [bench guide](examples/field-buck-crossover/TEST.md) and [KiCad 10 package](examples/field-buck-crossover/Crossover-review.zip?raw=true)
- [KiCad board, footprint, SVG, DXF, JSON and specification exports](docs/development.md#export-formats)
- [Development and tests](docs/development.md) and [changelog](CHANGELOG.md)

Built on [planar-coil-studio](https://github.com/jonahsaunders/planar-coil-studio).
Released under the [MIT license](LICENSE).
