# Planar Studio

[![KiCad installer](https://github.com/jonahsaunders/planar-studio/actions/workflows/release.yml/badge.svg?branch=main)](https://github.com/jonahsaunders/planar-studio/actions/workflows/release.yml)
[![KiCad 9.0.1+](https://img.shields.io/badge/KiCad-9.0.1%2B-314CB0)](https://www.kicad.org/)
[![MIT license](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

Design PCB coils, motors, sensors and RF circuits inside KiCad. Compare layouts
using your board’s layer stack, then place the copper in one undoable edit.

**[Download v2.0.0 preview](https://github.com/jonahsaunders/planar-studio/releases/download/v2.0.0/planar-studio-2.0.0.zip)** · [Install](#install) · [Offline demo](#offline-demo) · [Screenshots](docs/gallery.md) · [Examples](#hardware-examples)

<!-- Refresh the overview and all ten previews with `node scripts/render-workspace-gallery.mjs`. -->
[![One hexagonal inductor in four views. Copper layout, separated layers, magnetic field and temperature rise.](docs/workspaces/overview.svg)](docs/studio.md#interpreting-views)

## Explore the workspaces

Select a layout for its guide. Values are model estimates.

<table>
<tr>
<td width="50%" valign="top">
<h3><a href="docs/winding-obstacles.md#design-around-obstacles">Inductors</a></h3>
<a href="docs/winding-obstacles.md#design-around-obstacles"><img src="docs/workspaces/inductor.svg" alt="Circular spiral with 3.227 µH estimated inductance" width="100%"></a>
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

The **2.0.0 development preview** targets KiCad **9.0.1+** on Windows, macOS and Linux.
Back up your projects and settings before upgrading.

1. [Download the installer ZIP](https://github.com/jonahsaunders/planar-studio/releases/download/v2.0.0/planar-studio-2.0.0.zip) and leave it zipped.
2. In KiCad’s Project Manager, choose **Plugin and Content Manager → Install from File**.
3. Select the ZIP, apply changes and restart KiCad. Open **Planar Studio** in PCB Editor.
4. Choose a workspace from the tabs or open **More designs** for wireless power, sensors, transmission lines and heaters.

<details>
<summary>Upgrading or seeing a metadata error?</summary>

Close Planar Studio and PCB Editor. Remove the older version in **Plugin and Content Manager → Installed**, apply changes and keep your settings. Install the packaged ZIP from [Releases](https://github.com/jonahsaunders/planar-studio/releases). The ZIP under **Code** contains source files.

</details>

### Offline demo

Sign in to GitHub, open a [successful test run](https://github.com/jonahsaunders/planar-studio/actions/workflows/tests.yml?query=branch%3Aexperimental+is%3Asuccess)
and download **planar-studio-demo**. Unzip it and open `planar-studio-demo.html`.
Live board edits and local solver jobs require the plugin.

## Hardware examples

<table>
<tr>
<td width="25%" align="center"><a href="examples/planar-flyback-5w/README.md"><img src="examples/planar-flyback-5w/evidence/audit/board-3d-assembled.png" alt="Six-layer flyback converter with ferrite core" width="100%"></a></td>
<td width="25%" align="center"><a href="examples/planar-gan-60w/README.md"><img src="examples/planar-gan-60w/Board-perspective.png" alt="GaN converter with a planar transformer" width="100%"></a></td>
<td width="25%" align="center"><a href="examples/coil-tile/README.md"><img src="examples/coil-tile/evidence/assembled-board-perspective.png" alt="Four-coil USB sensor board" width="100%"></a></td>
<td width="25%" align="center"><a href="examples/pa300-c3-dfm3/README.md"><img src="examples/pa300-c3-dfm3/images/pa300-assembly.jpg" alt="PA300 plasma power supply board" width="100%"></a></td>
</tr>
<tr>
<td align="center"><a href="examples/planar-flyback-5w/README.md">5 W flyback</a></td>
<td align="center"><a href="examples/planar-gan-60w/README.md">60 W GaN LLC</a></td>
<td align="center"><a href="examples/coil-tile/README.md">CoilTile</a></td>
<td align="center"><a href="examples/pa300-c3-dfm3/README.md">PA300</a></td>
</tr>
</table>

[All examples and review files](examples/README.md) · [Measured results](examples/validation/README.md)

These boards are unbuilt prototypes. **PA300 is [on hold](examples/pa300-c3-dfm3/README.md#what-still-blocks-fabrication). Do not order, assemble, program or energize it.**

## Guides

[Desktop guide](docs/studio.md) · [Design tools](docs/design-tools.md) · [Model limits](docs/engineering-models.md) · [Verification](docs/verification.md) · [Development](docs/development.md) · [Changelog](CHANGELOG.md)

Built on [planar-coil-studio](https://github.com/jonahsaunders/planar-coil-studio). Released under the [MIT license](LICENSE).
