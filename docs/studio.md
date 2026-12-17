# Planar Studio 2.0 desktop guide

[Documentation](README.md) · [Install a preview](../README.md#install) · [Guided design](experimental.md) · [Verification walkthrough](verification.md) · [Validation data](../examples/validation/README.md)

## Compare two designs in a few minutes

1. Open **Starter projects** and choose **Square impedance coupon**.
2. Open **Revisions**, name the starting point and choose **Keep revision**.
3. In **Guided**, set a target and span. In **Search settings**, choose 24 adaptive trials and lock any parameters the board fixes. Generate candidates. Select a point on the plot to find its card, then compare the copper and apply one candidate.
4. Press **D** to display live dimensions. Drag the outside handle or enter an exact dimension. Use **Revisions → Compare with current** to inspect both the copper and the changed electrical values. Save the design to persist its revisions.
5. Open **Simulation → Run impedance sweep**. Inspect mesh refinement, AC current distribution, and the two impedance models. Choose **Keep with design** to retain a record and save the project.
6. Open **Manufacturing**. Review fabrication constraints, run DRC on a temporary copy and choose **Build package**. Review placement against the actual destination separately.

## Desktop controls

The interface adapts Apple's [macOS design guidance](https://developer.apple.com/design/human-interface-guidelines/designing-for-macos),
[sidebar guidance](https://developer.apple.com/design/human-interface-guidelines/sidebars)
and [accessibility guidance](https://developer.apple.com/design/human-interface-guidelines/accessibility)
to the existing browser-based KiCad plugin. The command row groups workspace,
view and review actions. System fonts, semantic colors, keyboard focus and
appearance preferences apply across the desktop. Use **Projects** to browse
thumbnails and **More designs** for the additional workspaces.

| Action | Control |
| --- | --- |
| Find actions or workspaces | ⌘K or Ctrl K, arrow keys, Return, Escape |
| Change primary workspace | Left or right arrow, Home or End on the tabs |
| Resize a wide desktop sidebar | Drag the divider or focus it and use the arrow keys |
| Collapse or reopen a panel | Chevron in Layout or the command palette |
| Fit, grid, handles, labels, copper dimensions | F, G, H, L, D |
| Focus the canvas / restore the panels | Shift F |
| Recover an autosaved copy | Projects → Recover drafts |
| Navigate 3D | Drag or use arrow keys, wheel or + and −, Reset |
| Undo, redo, save | ⌘Z, ⇧⌘Z, ⌘S or the corresponding Ctrl shortcuts |

Sidebar widths are stored locally. Narrow windows reflow the work area.
Animation starts only on request. **Pin revision** is a quick comparison
for this session. Named revisions keep settings and the comparison stack.
Measurements and simulation records stay with the project to avoid recursive
copies. Restoring is undoable and re-evaluates the active stack. A changed
simulation fingerprint suppresses current-model overlays for that result.
A matching fingerprint establishes the stored input context only.

## Additional workspaces

| Workspace | Inputs and output | Important boundary |
| --- | --- | --- |
| Wireless power | Set TX and RX sizes, offset, spacing, load and drive. Inspect coupling, series compensation, efficiency versus offset and both boards in 3D. | Ideal sinusoidal drive and capacitors. The alignment map radially interpolates the X sweep. Placement, fields and heat refer to TX. Export RX separately. |
| Current sensing | Set inner via circle, turns and primary current. Review sensitivity, free bore and full or split Rogowski windings. | Centered primary and open circuit. Orient the two channels for differential readout. Create the aperture on the destination PCB. |
| Position sensing | Set linear pitch or rotary radius, target radius, lift and offset. Compare two differential signals from four pickups. | Normalized Gaussian response. Calibrate against the actual target, excitation and electronics before interpreting position. |
| Transmission lines | Choose microstrip, pair, stripline or unbacked coplanar. Match width to target impedance and inspect phase and delay. | Quasi-static sizing. Pair impedance is twice odd-mode impedance. Confirm reference spacing. Center the stripline on In1.Cu with a suitable stack and route launches separately. |
| PCB heater | Set rows, width, voltage and copper temperature. Solve for length, inspect resistance, power density and the temperature sweep. | Fixed-temperature resistance and prescribed voltage. The thermal view needs effective cooling and conductivity. Terminal resistance and corner crowding are excluded. |

## Interpreting views

- **Layout** uses the shared artwork for editing and export. **Size** measures the copper envelope. Dimension handles change model parameters.
- **3D** extrudes tracks, pads and barrels. The layer order uses available board data with nominal spacing where necessary. Substrate rectangles, mechanical parts, core gaps, targets, rotor magnets and motion are illustrative. The explode control magnifies the Z axis. The model cannot check mechanical fit.
- **Section** moves a Y cut through the board. Foil and drill projections are approximate. Vertical magnification is independent of horizontal scale.
- **Fields** samples Biot–Savart above an inductor, wireless transmitter or heater. Orange and blue indicate opposite signs of the normal field. Curves follow its in-plane projection. They are not three-dimensional flux paths.
- **Thermal** maps resistive losses into a steady uniform plate with insulated edges. Supply in-plane conductivity in W/(m·K) and combined face cooling in W/(m²·K). Values are rise above ambient. Verify boundary conditions and local temperatures on hardware.

## Search and manufacturing variation

The [guided workflow](experimental.md) covers selected constructions in the five
original workspaces. Quick search samples at most five variants. Adaptive
search splits 24 or 80 trials between two deterministic workers. It recombines
and perturbs feasible candidates, honors locks and merges the resulting
Pareto sets. Stars describe tradeoffs among the trials actually evaluated.
An excluded option reports its reason. Cancellation stops both workers.

Rank by target deviation, area, a workspace metric, copper volume or estimated
fabrication cost. Enter batch, setup, area, layer and via rates in one currency.
Inductors can also rank by the fraction passing a 12-sample tolerance screen.
Use **Design tools → Tolerances** for larger seeded trials. The
95% Wilson interval quantifies sampling uncertainty conditional on the model
and process inputs. See [correlated tolerances](design-tools.md#manufacturing-tolerances).

## Simulation and evidence

The experimental **Distributed impedance** study accepts regular single-layer
and series spirals. A local strip matrix redistributes current across the
trace and adjacent turns. Two depth cells limit skin-effect resolution.
The network distributes the model's estimated capacitance, adds optional
plane coupling, models one passive shorted loop, and accepts barrel plating,
contact resistance, a dielectric relaxation pole and a loss tangent. Enter
zero plane gap or zero loop coupling to omit the respective branch.

The mesh study halves target segment length and raises the segment cap. Two
successive inductance changes below 0.2% pass this numerical check. The
fine/coarse impedance difference also varies strip and network resolution.
Neither establishes physical accuracy. **Check measured margin** compares
model and bench self-resonance against the 3× screening threshold. At 25 MHz
the [TxB example](../examples/measured-inductor/README.md) moves from 3.42×
modeled to 2.82× measured. **Published comparisons** recomputes the separate
oval and square inductance checks without fitting to them. See the
[measurement ledger](../examples/validation/README.md) for geometry caveats.

### Local tools

Install the relevant solver separately. The plugin checks its own PATH and
Python environment. It runs fixed templates in temporary directories, shows
elapsed time and recent log output, and supports stopping an active job.
Closing the panel cancels it. Jobs time out after 15 minutes. Import files
under 1 MB. Confirm their geometry, units and settings before attaching
results. A design retains the ten most recent attached studies. Export any
others individually. The offline demo supports file exchange and the internal
worker. Native solver execution and KiCad operations require the plugin.

| Solver | Model | Detection and result |
| --- | --- | --- |
| [FastHenry](https://www.fastfieldsolvers.com/Download/FastHenry_User_Guide.pdf) | Single-layer or series path, adjustable filament count | fasthenry on PATH, one-port Zc.mat |
| [FEMM](https://femm.info/doku/doku.php?id=faq) | Whole-turn single-layer circular spiral approximated by axisymmetric rings at DC | femm on PATH or common Windows FEMM 4.2 directories, flux linkage per ampere in H |
| [openEMS](https://docs.openems.de/en/latest/python/openEMS/Tutorials/Simple_Patch_Antenna.html) | Edge-fed rectangular patch with ideal conductors and dielectric | openEMS, CSXCAD and NumPy importable by the plugin interpreter, S11 CSV or Touchstone |

Detection only indicates local availability. Review ports, mesh, materials and
boundary convergence independently. CI runs an actual [openEMS patch benchmark](verification.md#reproduce-the-checks).
FastHenry and FEMM integration tests use fixtures. Check your local installation
and settings independently.

## Board review and handoff

**Manufacturing → Board copper and placement** reads an open board or imports
a PCB file. Routed lengths and estimated series resistance are summed by net
and layer. Branches, planes and vias need separate network analysis. Placement
ranking samples up to 18 origins and orientations, showing the six with the
fewest findings. Select an origin to stage it. Live selection checks the
snapshot revision. The result is advisory until you review and place.

Automatic inductor contours can reserve up to 300 constraints on a single
island. They include conservative all-layer pad, via and trace bounds, cutouts,
drilled pads and supported keepouts. Complex boards can use selected keepouts
in the obstacle editor. Check filled zones, component bodies and courtyards
separately. Rerun the destination DRC after placement.

The process library uses [JLCPCB coil and same-net rules](https://jlcpcb.com/capabilities/Capabilities?type=1)
and [PCBWay prototype limits](https://www.pcbway.com/capabilities.html).
The physical stack and unspecified tolerances are editable examples. Confirm
your order's mask, finish, foil, drill, spacing and stack. Applying an exposed
coil profile does not create mask openings.

**Build package** exports design JSON, a standalone PCB, SVG, a vector PDF,
versioned geometry and review JSON. The drawing shows the copper envelope
and approximate pad outlines. The mass estimate sums areas including overlaps
and omits barrel plating. **Measurement coupon** exports a separate board
and four-wire measurement instructions. Inspect a single supported RS-274X
Gerber layer with standard apertures. Use a CAM viewer for macros, unsupported
regions, drill alignment and final fabrication verification.

Link a placed symbol by sheet and UUID. Schematic wiring remains untouched.
Export a linked project alongside the unchanged KiCad board to move a
placement between machines. Recovery checks the current item IDs, digest
and existing associations before recording the link. It does not edit copper.

## Reproduce and extend

- Run `npm test`, `npm run test:types`, `npm run test:studio` and `node tests/instrument-drc.mjs` with Node 24 and the [development dependencies](development.md). The DRC suite uses kicad-cli. CI exercises KiCad 9 and 10.
- Run `node examples/validation/matrix.mjs` to write the comparisons and 16 unmeasured designs to `dist/validation.json`. CI publishes the JSON separately from the demo.
- Use `npm run demo` for a JavaScript-only offline file. For the optional kernel, add the Rust target with `rustup target add wasm32-unknown-unknown`, run `npm run benchmark`, then `npm run demo -- --wasm`. The runtime checks self and mutual sums against JavaScript and uses the module only if its local median time improves by more than 5%. The benchmark includes input packing. Installer builds retain JavaScript and the existing content security policy.
- Edit generated engine modules in [types](../types), then run `npm run emit:types`. CI verifies the emitted JavaScript, checks the TypeScript sources in strict mode and checks the remaining app JavaScript with TypeScript. [Engineering types](../types/engineering.ts) describe the workspace and geometry boundaries.
- Register an internal workspace with `registerWorkspace(instruments, adapter)` in [instruments.js](../web/js/ws/instruments.js) during module initialization. Use a unique lowercase ID. Implement the workspace interface with a pure compute function returning artwork, panel declarations, handles, metrics, charts, notes and status. The registry supplies navigation and the command palette. Provide quick and full computations, export checks and meaningful validation messages. There is no runtime loader for third-party scripts.
