# Planar Studio

[![KiCad installer](https://github.com/jonahsaunders/planar-studio/actions/workflows/release.yml/badge.svg?branch=main)](https://github.com/jonahsaunders/planar-studio/actions/workflows/release.yml)
[![KiCad 9.0.1+](https://img.shields.io/badge/KiCad-9.0.1%2B-314CB0)](https://www.kicad.org/)
[![MIT license](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

Design PCB coils, motors, sensors and RF circuits inside KiCad. Compare layouts
using your board’s layer stack, then place the copper in one undoable edit.

**[Download v2.0.2 preview](https://github.com/jonahsaunders/planar-studio/releases/download/v2.0.2/planar-studio-2.0.2.zip)** · [Install](#install) · [Offline demo](#offline-demo) · [Documentation](docs/README.md) · [Screenshots](docs/gallery.md) · [Examples and 3D models](#hardware-examples)

<!-- Refresh the overview and all ten previews with `node scripts/render-workspace-gallery.mjs`. -->
[![One hexagonal inductor in four views. Copper layout, separated layers, magnetic field and temperature rise.](docs/workspaces/overview.svg)](docs/studio.md#interpreting-views)

## Explore the workspaces

Select a layout for its guide. Values are model estimates.

<table>
<tr>
<td width="50%" valign="top">
<h3><a href="docs/winding-obstacles.md#design-around-obstacles">Inductors</a></h3>
<a href="docs/winding-obstacles.md#design-around-obstacles"><img src="docs/workspaces/inductor.svg" alt="Circular spiral with 3.224 µH estimated inductance" width="100%"></a>
<p>Route spirals around keepouts and check impedance.</p>
</td>
<td width="50%" valign="top">
<h3><a href="docs/transformer-design.md">Transformers</a></h3>
<a href="docs/transformer-design.md"><img src="docs/workspaces/transformer.svg" alt="Four winding layers with 365.9 µH estimated primary inductance" width="100%"></a>
<p>Stack windings on a ferrite core and compare losses.</p>
</td>
</tr>
<tr>
<td width="50%" valign="top">
<h3><a href="docs/motor-families.md">PCB motors</a></h3>
<a href="docs/motor-families.md"><img src="docs/workspaces/motor.svg" alt="Three-phase rotary stator with 40.2 mN·m estimated torque at 1.5 A" width="100%"></a>
<p>Size a rotary stator or design a linear motor.</p>
</td>
<td width="50%" valign="top">
<h3><a href="docs/studio.md#additional-workspaces">Wireless power</a></h3>
<a href="docs/studio.md#additional-workspaces"><img src="docs/workspaces/wireless.svg" alt="Offset transmitter and receiver coils with a coupling factor of 0.3691" width="100%"></a>
<p>See how coil alignment affects power transfer.</p>
</td>
</tr>
<tr>
<td width="50%" valign="top">
<h3><a href="docs/design-tools.md#filter-tuning">Filters</a></h3>
<a href="docs/design-tools.md#filter-tuning"><img src="docs/workspaces/filter.svg" alt="Hairpin filter with a 2.398 GHz centre frequency" width="100%"></a>
<p>Tune hairpin filters and check passband loss.</p>
</td>
<td width="50%" valign="top">
<h3><a href="docs/gallery.md#antenna-types">Antennas</a></h3>
<a href="docs/gallery.md#antenna-types"><img src="docs/workspaces/antenna.svg" alt="Four patch antennas with estimated resonance at 2.450 GHz" width="100%"></a>
<p>Explore patches, arrays, dipoles and NFC loops.</p>
</td>
</tr>
<tr>
<td width="50%" valign="top">
<h3><a href="docs/studio.md#additional-workspaces">Current sensing</a></h3>
<a href="docs/studio.md#additional-workspaces"><img src="docs/workspaces/current.svg" alt="Rogowski winding with 5.5493 mV/A estimated sensitivity" width="100%"></a>
<p>Adjust turns and bore size to change sensitivity.</p>
</td>
<td width="50%" valign="top">
<h3><a href="docs/studio.md#additional-workspaces">Position sensing</a></h3>
<a href="docs/studio.md#additional-workspaces"><img src="docs/workspaces/position.svg" alt="Four pickup loops and a rotating target" width="100%"></a>
<p>Track a moving target with four pickup coils.</p>
</td>
</tr>
<tr>
<td width="50%" valign="top">
<h3><a href="docs/studio.md#additional-workspaces">Transmission lines</a></h3>
<a href="docs/studio.md#additional-workspaces"><img src="docs/workspaces/transmission.svg" alt="Coplanar waveguide sized for 50 Ω" width="100%"></a>
<p>Match trace width to a target impedance.</p>
</td>
<td width="50%" valign="top">
<h3><a href="docs/studio.md#additional-workspaces">PCB heaters</a></h3>
<a href="docs/studio.md#additional-workspaces"><img src="docs/workspaces/heater.svg" alt="Serpentine heater trace with 1.1317 Ω estimated resistance" width="100%"></a>
<p>Set a target resistance and map temperature rise.</p>
</td>
</tr>
</table>

## Try a design

Choose **Projects → Starter projects → Square impedance coupon**. Press **D** and
drag the outer handle to see how size changes inductance.

- [Search by target inductance](docs/experimental.md#start-with-a-target) and compare winding layouts.
- [Run an impedance sweep](docs/studio.md#simulation-and-evidence) or [check manufacturing tolerances](docs/verification.md#check-variation-and-compare-changes).
- [Export](docs/development.md#export-formats) a KiCad board, footprint, SVG or DXF.

## Install

The **2.0.2 development preview** targets KiCad **9.0.1+** on Windows, macOS and Linux.
Back up your projects and settings before upgrading.

1. [Download the installer ZIP](https://github.com/jonahsaunders/planar-studio/releases/download/v2.0.2/planar-studio-2.0.2.zip) and leave it zipped.
2. In KiCad’s Project Manager, choose **Plugin and Content Manager → Install from File**.
3. Select the ZIP, apply changes and restart KiCad. Open **Planar Studio** in PCB Editor.
4. Choose a workspace from the tabs or open **More designs** for wireless power, sensors, transmission lines and heaters.

<details>
<summary>Upgrading or seeing a metadata error?</summary>

Close Planar Studio and PCB Editor. Remove the older version in **Plugin and Content Manager → Installed**, apply changes and keep your settings. Install the packaged ZIP from [Releases](https://github.com/jonahsaunders/planar-studio/releases). The ZIP under **Code** contains source files.

</details>

### Offline demo

Sign in to GitHub and open a [successful test run](https://github.com/jonahsaunders/planar-studio/actions/workflows/tests.yml?query=branch%3Amain+is%3Asuccess).
Under **Artifacts**, download `planar-studio-demo-<commit SHA>`. Extract it and open `planar-studio-demo.html` in a browser. Live board edits and local solver jobs require the plugin.

## Hardware examples

These KiCad 10 projects come with the repository and are separate from the plugin installer.

### [Planar Haptic Dial](examples/haptic-dial-planar/README.md)

[![Six-layer motor, inductive encoder and controller on one PCB](examples/haptic-dial-planar/review/Hero.jpg)](examples/haptic-dial-planar/README.md)

Choose **Projects → Example projects → Planar Haptic Dial** to open the winding or the planar encoder. Revision C uses a conductive rotor target and two differential receive windings. The [project ZIP](examples/Haptic-Dial-Planar-C.zip?raw=true) includes the KiCad project, detailed 3D assembly, cut profiles and prototype order files. Physical validation is pending.

### [Haptic Dial](examples/haptic-dial/README.md)

[![Haptic Dial with the STM32G431 soldered to the winding PCB](examples/haptic-dial/review/Hero.jpg)](examples/haptic-dial/README.md)

Try a dual-rotor, six-layer PCB motor with programmable detents. Choose **Projects → Example projects → Haptic Dial → Open motor winding**. The [Backplane folder](examples/haptic-dial/) and [project ZIP](examples/Haptic-Dial-B.zip?raw=true) include the KiCad boards, [STEP assembly](examples/haptic-dial/mechanical/HapticDial.step?raw=true), [3D model with windings](examples/haptic-dial/mechanical/HapticDial.glb?raw=true), firmware and JLCPCB files. [Revision B2](examples/haptic-dial/review/Routing.png) puts the STM32G431, three-phase driver and 5 V USB-C interface directly on the stator. The design awaits a physical build.

### Power supplies

None of these power supplies has been built or powered, so their ratings are design targets.

> [!CAUTION]
> **Both PlasmaBridge boards can kill.** AC120 connects directly to the mains and holds a dangerous charge after unplugging. R5 strikes at 6 kV. Read each project's safety notes before building or powering one.

<table>
<tr>
<td width="50%" align="center" valign="top">
<h3><a href="examples/PlasmaBridge-AC120/README.md">120 V power supply · AC120</a></h3>
<a href="examples/PlasmaBridge-AC120/README.md"><img src="examples/PlasmaBridge-AC120/review/board-3d.png" alt="3D render of the AC120 board with the planar transformer at the top, mains input at the left and DC output at the right" width="100%"></a>
<p>Turns a 120 V AC outlet into the isolated 120 V DC that R5 needs.</p>
<p><strong>22–120 V DC, 3 A with a fan and heatsink</strong><br>180 × 128 mm · 4 layers</p>
<p><a href="examples/PlasmaBridge-AC120/PlasmaBridge_AC120.kicad_pcb">PCB</a> · <a href="examples/PlasmaBridge-AC120/review/schematic.pdf">Schematic</a> · <a href="examples/PlasmaBridge-AC120/magnetics/T1.planar.json">Transformer</a> · <a href="examples/PlasmaBridge-AC120/sim/results.txt">Simulation</a></p>
</td>
<td width="50%" align="center" valign="top">
<h3><a href="examples/PlasmaBridge-R5/README.md">Plasma power supply · R5</a></h3>
<a href="examples/PlasmaBridge-R5/README.md"><img src="examples/PlasmaBridge-R5/review/board-3d.png" alt="3D render of the R5 board with the planar transformer in the center and six output chokes at the right" width="100%"></a>
<p>Strikes and sustains a plasma arc with one planar transformer.</p>
<p><strong>285 V nominal, 0.3–3 A, up to 500 W</strong><br>254 × 152 mm · 6 layers</p>
<p><a href="examples/PlasmaBridge-R5/PlasmaBridge_R5.kicad_pcb">PCB</a> · <a href="examples/PlasmaBridge-R5/review/schematic.pdf">Schematic</a> · <a href="examples/PlasmaBridge-R5/magnetics/T1.planar.json">Transformer</a> · <a href="examples/PlasmaBridge-R5/sim/results.txt">Simulation</a></p>
</td>
</tr>
</table>

To run them together, start R5 at reduced power. In simulation, a [full-power strike with R5 cold](examples/PlasmaBridge-AC120/README.md#simulation) stalls AC120 at its current limit.

<table>
<tr>
<td width="50%" align="center">
<a href="examples/planar-flyback-5w/README.md"><img src="examples/planar-flyback-5w/evidence/audit/board-3d-assembled.png" alt="3D render of the 5 W flyback with its ferrite core between the blue input and output terminals" width="85%"></a>
</td>
<td width="50%" align="center">
<h3><a href="examples/planar-flyback-5w/README.md">5 W planar flyback · A11</a></h3>
<p>A small converter with an isolated 5 V output for low-voltage DC.</p>
<p><strong>18–36 V DC to 5 V at 1 A</strong><br>44 × 94 mm · 6 layers</p>
<p><a href="examples/planar-flyback-5w/kicad/PS-FLYBACK-5W.kicad_pcb">PCB</a> · <a href="examples/planar-flyback-5w/kicad/PS-FLYBACK-5W.kicad_sch">Schematic</a> · <a href="examples/planar-flyback-5w/mech/PS-FLYBACK-5W.glb?raw=true">3D model</a> · <a href="examples/PS-FLYBACK-5W-A11-review-package.zip?raw=true">Review package</a></p>
</td>
</tr>
</table>

**[All examples](examples/README.md)** · Coils, sensors, converters and earlier PlasmaBridge revisions. R1 to R4M are [on engineering hold](examples/README.md#power-converters) and must not be built. · [Measured results](examples/validation/README.md)

## Guides

[Documentation index](docs/README.md) · [Desktop guide](docs/studio.md) · [Design tools](docs/design-tools.md) · [Model limits](docs/engineering-models.md) · [Verification](docs/verification.md) · [Development](docs/development.md) · [Changelog](CHANGELOG.md)

Built on [planar-coil-studio](https://github.com/jonahsaunders/planar-coil-studio). Released under the [MIT license](LICENSE).
