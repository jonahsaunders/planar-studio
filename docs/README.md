# Planar Studio documentation

[Install the 2.0.1 preview](../README.md#install) · [Try the offline demo](../README.md#offline-demo) · [Feature gallery](gallery.md) · [Hardware examples](../examples/README.md) · [Changelog](../CHANGELOG.md)

For a first design, open **Starter projects → Square impedance coupon**. Follow the [desktop walkthrough](studio.md) to save a revision, then [check the model against a prototype](verification.md#compare-with-a-prototype). The KiCad plugin targets 9.0.1 and later. The board examples below use KiCad 10 and are distributed in the repository separately from the installer.

## Choose a task

| Task | Guide |
| --- | --- |
| Choose a workspace or generate candidates | [Workspace tour](workspace-tour.md) · [Guided workflow](experimental.md) |
| Design a winding around keepouts | [Winding assignments and obstacles](winding-obstacles.md) · [Design tools](design-tools.md) |
| Compare motors and wire a stator | [Motor families](motor-families.md) · [Coils and star connections](motor-coils.md) |
| Size and review a transformer | [Transformer workflow](transformer-design.md) · [Layer setup and loads](stack-load-antennas.md) |
| Select antenna geometry | [Basic creators](creators.md) · [Antenna and transformer families](creator-families.md) · [Directional antennas](directional-antennas.md) |
| Tune a filter or examine layout spacing | [Filter tuning](design-tools.md#filter-tuning) · [Lumped layout checks](layout-fix.md) |
| Explore wireless power, current and position sensing, transmission lines or heaters | [Additional workspaces](studio.md#additional-workspaces) |
| Interpret results and review exported copper | [Model assumptions](engineering-models.md) · [Validation data](../examples/validation/README.md) · [PCB integration issues](common-pcb-issues.md) |

## Review hardware

| Project | Where to start | Scope |
| --- | --- | --- |
| [PlasmaBridge R5 revision F](../examples/PlasmaBridge-R5/README.md) | [Board views](../README.md#plasmabridge-r5-revision-f) · [Winding layout](../examples/PlasmaBridge-R5/magnetics/T1-windings.svg) · [Simulation](../examples/PlasmaBridge-R5/sim/README.md) | Single-board plasma supply with a 6:32 planar transformer and RP2040 control. Simulated only. |
| [PlasmaBridge 600 W research](../examples/PlasmaBridge-600W/README.md) | [Perreault papers and applications](../examples/PlasmaBridge-600W/README.md#what-david-j-perreault-and-colleagues-established) · [Calculation checks](../examples/PlasmaBridge-600W/screen.py) | Proposed DC sustain architecture, winding losses and the cost of one prototype. No hardware release. |
| [PlasmaBridge R4M](../examples/PlasmaBridge-R4/R4M/README.md) | [KiStack Backplane](../examples/PlasmaBridge-R4/BACKPLANE.md) · [Open work](../examples/PlasmaBridge-R4/READINESS.md) | Inhibited converter. Select the R4M subdirectory. The parent project is the earlier R4. |
| [R4M mechanical witness](../examples/PlasmaBridge-R4/R4M/fit/README.md) | [Fit comparison](../examples/PlasmaBridge-R4/PROTOTYPE.md) · [Factory review](../examples/PlasmaBridge-R4/R4M/review/factory-review.csv) | Separate unconnected board. Its 126 front paste openings differ from the converter's FIT-HOLD export. |
| [OSCAR ground reference](../examples/PlasmaBridge-R4/R4M/oscar/README.md) | [Synthetic input](../examples/PlasmaBridge-R4/R4M/oscar/synthetic.csv) · [Open interfaces](../examples/PlasmaBridge-R4/R4M/oscar/interface-review.csv) | Offline comparison of recorded signals. No heater control, direct NASA interface or flight qualification. |
| [R4M pricing](../examples/PlasmaBridge-R4/PURCHASE.md) | [Supplier brief](../examples/PlasmaBridge-R4/RFQ.md) · [Volume inquiry](../examples/PlasmaBridge-R4/R4M/review/tier-inquiry.csv) | Four alternative lot sizes, all unpriced. The archived 95-group estimate covers the original R4. |
| [5 W planar flyback A11](../examples/planar-flyback-5w/README.md) | [Validation](../examples/planar-flyback-5w/VALIDATION.md) · [Review notes](../examples/planar-flyback-5w/manufacturing/START-HERE.md) | Unbuilt low-voltage prototype. Factory and electrical qualification remain open. |

**PlasmaBridge is on engineering hold.** No purchasing, fabrication, assembly, USB or mains connection, programming or energization is authorized. This includes the witness.

## Build and verify

- [Development](development.md) covers the packaged installer, local demo, test matrix and source layout.
- [Motor gallery maintenance](publishing-motor-update.md) covers refreshing captures. The [transformer interface audit](transformer-gui-audit.md) records the earlier design review.
- [PlasmaBridge R4 reproduction](../examples/PlasmaBridge-R4/source/README.md) covers separate KiCad, simulation and data checks. The plugin workflow does not run this hardware review.
- [Published installers](https://github.com/jonahsaunders/planar-studio/releases) identify downloadable versions. [Versioned notes](releases/) describe each development snapshot at the time it was written. For the current preview, use the [installation guide](../README.md#install).
