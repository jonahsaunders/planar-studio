# Workspace tour

[Back to Planar Studio](../README.md) · [Guided workflow](experimental.md)

## Explore the workspaces

Click a workspace capture to open the full-size image.

<table>
<tr>
<td width="50%" valign="top">
<h3>Inductors</h3>
<a href="screenshot-inductor.png"><img src="screenshot-inductor.png" alt="Two parallel inductor layers with inductance, resistance and frequency-response readouts" width="100%"></a>
<p>Shape windings, connect layers and route around obstacles.<br><a href="winding-obstacles.md">Winding guide →</a></p>
</td>
<td width="50%" valign="top">
<h3>Transformers</h3>
<a href="screenshot-transformer.png"><img src="screenshot-transformer.png" alt="Ferrite transformer copper, winding connections and core cross-section" width="100%"></a>
<p>Build ferrite stacks, compare candidates and verify operating limits.<br><a href="transformer-design.md">Transformer guide →</a></p>
</td>
</tr>
<tr>
<td width="50%" valign="top">
<h3>PCB motors</h3>
<a href="screenshots/experimental/planar-double-sided.png"><img src="screenshots/experimental/planar-double-sided.png" alt="Double-sided planar motor with a fixed coil board, two magnet plates and independent air-gap controls" width="100%"></a>
<p>Design rotary, stepper, linear, dual-rotor and planar machines. Size a stator to a target or compare planar construction options.<br><a href="gallery.md#planar-construction-options">Planar motor screenshots →</a></p>
</td>
<td width="50%" valign="top">
<h3>Filters</h3>
<a href="screenshot-filter.png"><img src="screenshot-filter.png" alt="Hairpin filter geometry with calculated transmission and reflection" width="100%"></a>
<p>Turn LC and microstrip networks into copper and response plots.<br><a href="engineering-models.md#filter-families">Filter models →</a></p>
</td>
</tr>
<tr>
<td width="50%" valign="top">
<h3>Antennas</h3>
<a href="screenshots/experimental/antenna-cpw-ellipse.png"><img src="screenshots/experimental/antenna-cpw-ellipse.png" alt="CPW-fed elliptical monopole with a center feed and coplanar ground rails" width="100%"></a>
<p>Choose from 29 parametric layouts, including patches, arrays, slots, directional radiators and NFC loops.<br><a href="gallery.md#antenna-types">Screenshots of all 29 types →</a></p>
</td>
<td width="50%" valign="top">
<h3>Design tools</h3>
<a href="screenshot-tools.png"><img src="screenshot-tools.png" alt="Calculated magnetic-field map in the Design tools workspace" width="100%"></a>
<p>Inspect fields, optimize geometry and compare measurements.<br><a href="design-tools.md">Design tools guide →</a></p>
</td>
</tr>
</table>

**[Open the full feature gallery →](gallery.md)**

Save editable designs, compare calculated responses, and export KiCad boards or
footprints, SVG, DXF, JSON and specification sheets. The **Design tools** panel
adds constrained searches, measurement overlays, tolerance studies and board
checks. See the [tools guide](design-tools.md).

Open **Starter projects** for an editable coil, transformer, rotary stator,
hairpin filter, or NFC loop. Each opens in its workspace with a target,
parameters to try, and the model's expected starting result.

The [inductor test board](../examples/inductor-coupons/README.md) includes two
generated square coils, exact geometry, predictions and a procedure for
comparing measured impedance at the probe pads.


## Design options in the preview

### PCB motors

Choose a **three-phase rotary motor**, **two-phase PCB stepper**, **linear PCB
motor**, **dual-rotor axial-flux motor**, or **two-axis planar motor**. Use
automatic or custom phase, polarity and branch assignments for rotary windings.
Automatic routing supports two-, four- and six-layer rotary spiral, dual-rotor
and stepper stators. Three-phase spiral windings offer wye, delta and isolated
six-terminal connections. The **Radial wave** option routes a six-layer
three-phase stator with independently accessible phase terminals. Rotary and
stepper copper-loss estimates include the generated routing tracks and via barrels.
[Motor families](motor-families.md) · [Winding connections](motor-coils.md)

**Planar construction** offers six options. The PCB coil grid remains the
default for existing designs. [See the construction screenshots](gallery.md#planar-construction-options)

| Construction | What you can lay out |
| --- | --- |
| [PCB coil grid](screenshots/experimental/planar-pcb-grid.png) | Independent printed coils with two terminals per cell. |
| [Wire-wound stator tile](screenshots/experimental/planar-wire-tile.png) | Square wire coils, a carrier and a moving magnet plate. |
| [Moving-coil carriage](screenshots/experimental/planar-moving-coil.png) | A moving coil PCB over a fixed checkerboard magnet bed. |
| [Double-sided magnet carriage](screenshots/experimental/planar-double-sided.png) | A fixed coil PCB between two moving magnet plates with adjustable gaps and alignment. |
| [Crossed linear motors](screenshots/experimental/planar-crossed.png) | Separate X and Y PCB winding boards and magnet tracks, or a [voice-coil flexure layout](screenshots/experimental/planar-voice-coil.png). |
| [Sawyer planar stepper](screenshots/experimental/planar-sawyer.png) | A toothed steel platen and a phased forcer layout, with a nominal step increment. |

Each new construction has an assembly preview. **Export → Motor construction
package** bundles DXF drawings, an assembly manifest and KiCad files where
applicable. Sawyer and voice-coil force estimates use entered force-per-amp
measurements. [Planar construction guide](motor-families.md#construction-options)

#### Motor studies in Design tools

- **Motor sizing** ranks routable windings for a torque and speed target under board-size, fabrication, driver and temperature limits. Open a candidate to edit it.
- **Field map** imports axial-field CSVs and uses the generated winding paths to estimate back-EMF, torque ripple and sensitivity to air gap.
- **Motion maps** show stepper torque versus speed, linear thrust over the stroke and which XY positions can reach a requested force within the coil-current limits.
- **Loaded move** simulates stepper acceleration and settling under load. It plots requested and actual rotor position and phase currents with the chosen driver limits.
- **Microstep calibration** imports measured phase torque versus angle, calculates a corrected current table, and exports it as CSV. The loaded-move study can simulate the corrected currents.

| Radial wave winding | Loaded stepper move | Microstep calibration |
| --- | --- | --- |
| [![Six-layer radial wave stator in the PCB motor workspace](screenshots/experimental/motor-radial-wave.png)](screenshots/experimental/motor-radial-wave.png) | [![Commanded and actual rotor angle and phase currents during a loaded stepper move](screenshots/experimental/stepper-loaded-move.png)](screenshots/experimental/stepper-loaded-move.png) | [![Microstep angle error and corrected A/B currents using synthetic phase torque data](screenshots/experimental/stepper-microstep-calibration.png)](screenshots/experimental/stepper-microstep-calibration.png) |

[Motor sizing, field-map and motion guides](design-tools.md#motor-sizing)

### Antennas

Choose **Antenna type** to generate one of 29 layouts with adjustable dimensions,
a live copper preview and KiCad board and footprint exports.
[See all antenna screenshots](gallery.md#antenna-types)

- **Patches and arrays** include edge-fed, inset-fed, circular, corner-truncated circularly polarized, U-slot, annular-ring and aperture-coupled stacked patches, plus rectangular patch arrays.
- **Dipoles, monopoles and inverted-Fs** include printed and folded dipoles, bow-tie dipoles, the crossed-dipole turnstile, printed quarter-wave and CPW-fed elliptical monopoles, the dual-band forked monopole, and straight and meandered inverted-Fs.
- **Loops and spirals** include the NFC loop, full-wave printed loop, two-arm Archimedean spiral and four-arm planar sinuous.
- **Slot, directional and guided-wave layouts** include the microstrip-fed slot, cavity-backed slot, SIW slot array, Vivaldi tapered slot, printed Yagi, printed log-periodic, periodic microstrip leaky-wave antenna and printed Franklin collinear array.

The readouts provide dimensions and family-specific sizing estimates. Feed
and ground conventions, stack requirements and external matching or phasing
are covered in the [antenna family guide](creator-families.md#antenna-families),
[directional guide](directional-antennas.md) and [circular patch and slot guide](stack-load-antennas.md).

### PCB design and verification

- **Inductors** support multilayer series spirals with separate transition vias, obstacle-aware routing around board cutouts and keepouts, magnetic-field views, and comparison to measured impedance. [Winding layouts](winding-obstacles.md#design-around-obstacles)
- **Transformers** support editable winding stacks, loaded-secondary models, candidate comparison, operating envelopes, measurement records and coordinated build packages. [Transformer workflow](transformer-design.md)
- **Filters** cover lumped LC, stepped-impedance, edge-coupled, hairpin, interdigital and EMI networks. Inspect responses with the specified terminations, tune distributed copper against a mask, and export hairpin simulation fixtures. [Filter guide](engineering-models.md#filter-families) · [Filter tuning](design-tools.md#filter-tuning)
- **Board review** checks destination layers, conductor net mappings and clearances before placing copper. Use fabrication profiles to carry process limits across designs. On a live board, compare native KiCad rule findings before and after the proposed placement. [Fabrication profiles](design-tools.md#fabrication-profiles) · [Board checks](design-tools.md#board-checks)


## Hardware projects

The [examples index](../examples/README.md) lists the native files and review status of each project.

### PlasmaBridge R4M

Open the [R4M project](../examples/PlasmaBridge-R4/README.md#get-the-project) in KiCad 10 or KiStack Backplane to review the converter, local fiducials and inspection points. The [fit-only project](../examples/PlasmaBridge-R4/R4M/fit/README.md) is a separate unrouted board. The [OSCAR viewer](../examples/PlasmaBridge-R4/R4M/oscar/README.md) reads existing CSV files offline.

**[Engineering hold](../examples/PlasmaBridge-R4/READINESS.md).** No order, fabrication, assembly, USB or mains connection, programming or power. The [volume study](../examples/PlasmaBridge-R4/PURCHASE.md) contains no confirmed price.

### 5 W planar flyback example

A11 changes R1 to 620 kΩ for startup margin and adds input and output LEDs. The indicators show voltage presence without a qualified power-good threshold. See the [winding corrections](common-pcb-issues.md) and [A11 review notes](../examples/planar-flyback-5w/manufacturing/START-HERE.md).

[![KiCad render of the assembled planar flyback converter](../examples/planar-flyback-5w/evidence/audit/board-3d-assembled.png)](../examples/planar-flyback-5w/README.md)

An **18–36 V DC to isolated 5 V / 1 A** converter with an LT8302 controller and
transformer windings built into a six-layer PCB. The example includes a KiCad 10
project, schematic, BOM, calculations and single-board manufacturing files for
JLCPCB-managed panelization.

**Unbuilt engineering prototype.** Factory acceptance and electrical, thermal
and magnetic qualification remain open.

[Explore the board and schematic](../examples/planar-flyback-5w/README.md)
· [A11 review package](../examples/PS-FLYBACK-5W-A11-review-package.zip?raw=true)
· [Validation record](../examples/planar-flyback-5w/VALIDATION.md)

### 60 W GaN planar LLC example

[![KiCad render of PS-GAN-60W with planar magnetics, removable screw-terminal ports and M3 mounting holes](../examples/planar-gan-60w/Board-perspective.png)](../examples/planar-gan-60w/README.md)

A **48 V nominal to isolated 12 V / 5 A target** using an integrated GaN half
bridge, silicon synchronous rectifiers and an eight-layer PCB transformer.
The 64 × 56 mm chamfered board has all electronics on top, removable screw-terminal ports,
and the flyback example's exposed-substrate M3 hole geometry on a 55 × 47 mm
pattern. The A14 board uses the A12 schematic, with visible local wiring and no four-way
connections. The accompanying MIT PER and video studies explain the layout decisions. An 82-reference ratings audit records the corrected parts and outstanding electrical limits.

**Unbuilt engineering prototype.** ERC, DRC, connectivity, assembly-file agreement
and a portable rebuild pass. Factory DFM, ferrite installation and electrical,
magnetic and thermal qualification remain open. The 60 W target awaits measurement.

**Manufacturing release is on hold.** The A14
[manufacturing review](../examples/planar-gan-60w/Manufacturing-audit.html)
documents the routing and fabrication checks. Factory handling, ferrite
installation and turnkey assembly still need confirmation.

[Explore the native KiCad example](../examples/planar-gan-60w/README.md)
· [A14 KiCad package](../examples/PS-GAN-60W-A14-KiCad.zip)
· [Layout resource review](../examples/planar-gan-60w/DEEP-LAYOUT-REVIEW.md)
· [PER design study](../examples/planar-gan-60w/PER-DESIGN-STUDY.md)
· [Validation record](../examples/planar-gan-60w/VALIDATION.md)

### CoilTile USB inductive sensing example

[![CoilTile assembled PCB layout](../examples/coil-tile/evidence/assembled-board-top.png)](../examples/coil-tile/README.md)

A **2 × 2 near-field metal-sensing array** using four printed coils generated by
Planar Studio, an LDC1614 converter and an MCP2221A USB bridge. The A3 schematic
shows one continuous USB → I²C → sensor → LC-tank signal path. The 72 × 90 mm
four-layer PCB reuses the flyback/GaN examples' exposed-substrate M3 edge holes.

Includes editable KiCad 9 files, a Python heatmap and CSV logger, an exact-code
JLCPCB BOM/CPL, Gerbers, and bring-up instructions. No firmware flashing is needed.
**Unbuilt prototype.** Native ERC/DRC and connectivity checks pass. Physical
sensing range, crosstalk and supplier assembly acceptance remain unverified.

[Explore CoilTile](../examples/coil-tile/README.md)
· [Schematic PDF](../examples/coil-tile/docs/CoilTile-schematic.pdf)
· [A3 review](../examples/coil-tile/docs/A3-CHANGES.md)
· [Assembly handoff](../examples/coil-tile/manufacturing/ORDER-NOTES.md)
