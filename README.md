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

Explore two unbuilt KiCad 10 prototypes. Each ZIP includes the board, schematic, local libraries and review files.

> [!CAUTION]
> **[PlasmaBridge R2 is on engineering hold](examples/PlasmaBridge-R2/README.md#engineering-hold).** Do not order, fabricate, assemble, program or energize it.

<table>
<tr>
<td width="50%" align="center" valign="top">
<h3><a href="examples/PlasmaBridge-R2/README.md">PlasmaBridge R2</a></h3>
<a href="examples/PlasmaBridge-R2/README.md"><img src="examples/PlasmaBridge-R2/review/assembly/perspective.png" alt="Green PlasmaBridge R2 with unplated edges, the main planar transformer and three auxiliary flybacks" width="100%"></a>
<p><strong>Planar plasma power supply</strong><br>390 × 370 mm · 4 layers</p>
<p><a href="examples/PlasmaBridge-R2/PlasmaBridge_R2.kicad_pcb">PCB</a> · <a href="examples/PlasmaBridge-R2/PlasmaBridge_R2.kicad_sch">Schematic</a> · <a href="examples/PlasmaBridge-R2/PlasmaBridge-R2-review.pdf">Review PDF</a></p>
<p><strong><a href="examples/PlasmaBridge-R2-HOLD.zip?raw=true">R2 review package (ZIP)</a></strong></p>
</td>
<td width="50%" align="center" valign="top">
<h3><a href="examples/planar-flyback-5w/README.md">5 W planar flyback · A11</a></h3>
<a href="examples/planar-flyback-5w/README.md"><img src="examples/planar-flyback-5w/evidence/audit/board-3d-assembled.png" alt="A11 flyback with an ELP22 ferrite core between the input and output terminals" width="85%"></a>
<p><strong>18–36 V DC to 5 V at 1 A</strong><br>44 × 94 mm · 6 layers</p>
<p><a href="examples/planar-flyback-5w/kicad/PS-FLYBACK-5W.kicad_pcb">PCB</a> · <a href="examples/planar-flyback-5w/kicad/PS-FLYBACK-5W.kicad_sch">Schematic</a> · <a href="examples/planar-flyback-5w/PS-FLYBACK-5W-A11-review.pdf">Review PDF</a></p>
<p><strong><a href="examples/PS-FLYBACK-5W-A11-review-package.zip?raw=true">A11 review package (ZIP)</a></strong></p>
</td>
</tr>
</table>

### PlasmaBridge cost for five complete boards

**Keep 2 oz copper on all four layers.** Five R2 boards come to **$3,163.38** in the low estimate, saving **$118.91** over R1. Budget **$3,396.70** with a parts reserve and higher core prices. JLCPCB priced the panels only. A firm turnkey minimum is still unknown.

| Design · outer / inner copper | Five panels (USD) | Five complete (USD) | Each (USD) | Change for five vs. R2 (USD) |
| --- | ---: | ---: | ---: | ---: |
| R1 · black, plated edges · 2 / 2 oz | 621.18 | 3,282.29 | 656.46 | +118.91 |
| **R2 · green, unplated edges · 2 / 2 oz** | **502.27** | **3,163.38** | **632.68** | **0.00** |
| R2 · 2 / 1 oz · comparison only | 436.70 | 3,097.81 | 619.56 | −65.57 |
| R2 · 1 / 1 oz · comparison only | 354.50 | 3,015.61 | 603.12 | −147.77 |

Estimates as of 16 December 2026 include assembly rails, SMT and through-hole parts and labor, six magnetic assemblies per board and a test allowance. Freight, taxes and qualification are extra. The [earlier $752.73 subtotal](examples/PlasmaBridge-R2/README.md#assembly) covered panels and top-side processing alone.

R2 specifies 70 µm on every layer. At fixed current, changing just the inner layers to 35 µm raises auxiliary primary DC loss by **50%**. Using 35 µm throughout **doubles** it. Some circuit simulations use fixed resistances or ideal lines. Neither thinner option has been qualified.

[Five-board pricing, supplier stackups and copper calculations](examples/plasmabridge-study/README.md)

[All examples and review files](examples/README.md) · [Measured results](examples/validation/README.md)

## Guides

[Desktop guide](docs/studio.md) · [Design tools](docs/design-tools.md) · [Model limits](docs/engineering-models.md) · [Verification](docs/verification.md) · [Development](docs/development.md) · [Changelog](CHANGELOG.md)

Built on [planar-coil-studio](https://github.com/jonahsaunders/planar-coil-studio). Released under the [MIT license](LICENSE).
