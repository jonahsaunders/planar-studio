# Planar Studio

[![Experimental checks](https://github.com/jonahsaunders/planar-studio/actions/workflows/tests.yml/badge.svg?branch=experimental)](https://github.com/jonahsaunders/planar-studio/actions/workflows/tests.yml?query=branch%3Aexperimental)
[![KiCad 9.0.1+](https://img.shields.io/badge/KiCad-9.0.1%2B-314CB0)](https://www.kicad.org/)
[![MIT license](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

Design inductors, transformers, PCB motors, filters, antennas, wireless power links,
current and position sensors, transmission lines and PCB heaters.
Compare electrical estimates and copper layouts, then place tracks, pads and
vias into an open KiCad board in one undoable step.

**[Try the 2.0.0 preview or offline demo](https://github.com/jonahsaunders/planar-studio/actions/workflows/tests.yml?query=branch%3Aexperimental+is%3Asuccess)**
· [Download the published 1.6.0 prerelease](https://github.com/jonahsaunders/planar-studio/releases/download/v1.6.0/planar-studio-1.6.0.zip)
· [Verification walkthrough](docs/verification.md) · [Workspace tour](docs/workspace-tour.md) · [Gallery](docs/gallery.md)

[![Inductors, transformers, PCB motors, filters and antennas](docs/feature-overview.svg)](docs/gallery.md)

## Install

Open a successful [experimental build](https://github.com/jonahsaunders/planar-studio/actions/workflows/tests.yml?query=branch%3Aexperimental+is%3Asuccess)
and download an artifact while signed in to GitHub. Extract the outer archive.

| Artifact | How to use it |
| --- | --- |
| `planar-studio-demo-…` | Open `planar-studio-demo.html` locally. Design and export offline. Live board actions require the plugin. |
| `patch-fdtd-…` | Inspect the generated patch, S11 sweep and openEMS benchmark result. |
| `validation-…` | Open the JSON for published inductance comparisons and the separate unmeasured process matrix. |
| `studio-views-…` | Inspect the desktop and compact layout screenshots from the Chromium checks. |
| `planar-studio-kicad-9-…` or `planar-studio-kicad-10-…` | Choose the tested KiCad major version and keep the inner `planar-studio-experimental.zip` zipped. |

In KiCad's **Plugin and Content Manager**, choose **Install from File**,
select the installer ZIP and apply changes. Restart KiCad, open PCB Editor
and launch **Planar Studio** once its Python environment is ready.
For the [published prerelease](https://github.com/jonahsaunders/planar-studio/releases/tag/v1.6.0),
use the release ZIP directly. For stable versions, check
[Releases](https://github.com/jonahsaunders/planar-studio/releases) for a build
marked **Latest**. You can also [build locally](docs/development.md).

<details>
<summary>Upgrading or getting a metadata error?</summary>

Back up boards and settings. Close Planar Studio and PCB Editor, uninstall the
old version in **Plugin and Content Manager → Installed**, apply changes and
install the new ZIP. Keep the settings folder for saved designs. The **Code**
menu ZIP contains source files. PCM needs the packaged installer.

</details>

## Features on experimental

Open the [2.0 desktop guide](docs/studio.md) for the five additional workspaces,
3D and section views, simulation, process limits and board review. Press
**⌘K** or **Ctrl K** to find a command. Use **Revisions** to keep named
snapshots in a saved design.

1. Open **Starter projects → Square impedance coupon**. Select **Guided** and
   generate candidates for **0.88 µH** within **40 mm**.
2. Choose **Overlay** to compare copper and electrical estimates. Apply a
   candidate, adjust it in **Expert** and compare with the pinned original.
3. In **Verify → Requirements**, set the limits and run a yield study.
   Choose a failed check to edit the relevant setting or compare an alternative.
   Review placement in KiCad and run DRC before fabrication.

[Preview guide](docs/experimental.md) · [Development notes](docs/releases/2.0.0.md)
· [Changes](CHANGELOG.md)

## Guides

- [Design tools](docs/design-tools.md) and [engineering models](docs/engineering-models.md)
- [Verification data and errors](examples/validation/README.md) and [two-coil measurement board](examples/inductor-coupons/README.md)
- [FieldBuck Crossover](examples/field-buck-crossover/README.md) · 5 V to 3.3 V PCB inductor experiment, [bench guide](examples/field-buck-crossover/TEST.md) and [KiCad 10 package](examples/field-buck-crossover/Crossover-review.zip?raw=true)
- [Winding layouts](docs/winding-obstacles.md), [transformers](docs/transformer-design.md), [motors](docs/motor-families.md), [antennas](docs/creator-families.md) and [filters](docs/design-tools.md#filter-tuning)
- [Common PCB issues](docs/common-pcb-issues.md) and [hardware project tour](docs/workspace-tour.md#hardware-projects)

The [5 W flyback](examples/planar-flyback-5w/README.md),
[60 W GaN converter](examples/planar-gan-60w/README.md) and
[CoilTile sensor](examples/coil-tile/README.md) are unbuilt prototypes.
Review their validation records and manufacturing holds before use.

Built on [planar-coil-studio](https://github.com/jonahsaunders/planar-coil-studio).
Released under the [MIT license](LICENSE).
