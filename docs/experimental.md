# Working with the development preview

[Documentation](README.md) · [Install or open the offline demo](../README.md#install) ·
[2.0 desktop guide](studio.md) · [Workspace tour](workspace-tour.md) · [Model references](engineering-models.md)

## Start with a target

Open **Starter projects**. Each example carries a starting geometry. Select
**Guided**, edit the requirements and choose **Generate candidates**. The
search runs in the background and can be canceled. **Quick** uses up to five
variations. **Adaptive** splits 24 or 80 trials across two workers, uses
feasible designs to propose new candidates, and ranks the combined results.
Choose the objective, locked parameters and bounds in **Search settings**.
A star means no other evaluated candidate matches or beats the option on
every metric while improving at least one. These searches sample a small
neighborhood. A failed search leaves the original geometry intact.

| Workspace | Guided search | What to compare alongside footprint area |
| --- | --- | --- |
| Inductor | Vary width and solve for turns and diameter without obstacles | Inductance error and copper loss. Defaults to ±5% and resonance at least 3× operating frequency. |
| Motor | Vary turns and width on spiral rotary and dual-rotor stators | Torque error and copper loss at the specified peak current. Check driver and speed limits in Motor sizing. |
| Filter | Vary order for LC and distributed filters | Actual −3 dB edge error, insertion loss and worst return loss. Two-edge error uses the largest deviation divided by target bandwidth. |
| Transformer | Vary primary and secondary turns on an air-core pair | Ratio error and DC winding loss. Verify loading in the transformer workspace. |
| Antenna | Vary rectangular patch length or size an NFC loop | Resonance and feed impedance errors for edge or inset patches. Inductance error and DC resistance for loops. |

Use **Expert** for the other constructions and finer parameter control.
For distributed filters, applying a synthesized candidate resets previous
tuning and extracted data. Save a copy to preserve your original work.

## Compare and verify

**Overlay** draws the original and candidate copper at the same origin. Toggle
either layer and inspect the changed rows. **Apply candidate** pins the
original and opens Expert. Use **Pin revision** and **Compare** for manual
edits as well. Each workspace keeps one pin in memory. Use **Revisions** to
name a snapshot, then save or export the design to keep it across sessions. Undo and Redo apply to the current design. Switching workspaces
preserves history. Opening a different design resets that workspace's history.

Under **Designs → Fabrication profiles…**, choose an editable two-, four-
or six-layer example, or capture the open board's physical copper stack.
Confirm all values with the fabricator. Changing layer count, board thickness
or copper weight releases the fixed layer positions. Check the RF reference
selection after applying a profile.

**Verify** collects model and fabrication findings. During live placement,
map conductor groups to destination nets and review the old and new copper.
Clearance checks include the design spacing, fabrication minimum and board
review setting. Surface RF feeds avoid a barrel through the reference plane.
For drilled feeds provide local clearance openings, refill zones and recheck
coverage. Run KiCad DRC on the resulting board.

## Return from KiCad

In PCB Editor, select generated copper or a label from one placement. In the
plugin open **Designs → Edit KiCad selection**. **Select on board** locates
the active placement. The plugin uses the stored parameters associated with
the placed items. Keep the local settings directory with your saved work.

If the library has a different revision, review the prompt before opening.
Check warnings about missing or edited board items before replacing them.
An older placement may lack an edit fingerprint or parameters. A saved
design can provide a fallback. **Import track settings** can recover an origin shift
and a consistent inductor trace width when regenerated paths match. Choose
**Open separate copy** to preserve manual reroutes, net edits and other
changes that cannot be described by those parameters. See the
[verification walkthrough](verification.md).
KiCad Undo and Redo control board transactions independently of editor history.

**Design JSON** uses schema 2. It freezes effective RF dielectric height and
foil dimensions for reuse away from the source board. To follow a different
board, reselect its physical stack in the filter workspace. Legacy files
without a schema use the previous drilled-pad behavior when a drill was
specified. Files from unknown schema versions are rejected before import.

## Read the evidence

The sidebar distinguishes model estimates, external extractions, fitted
parameters and measurement revisions. A matching configuration describes
the stored inputs. It cannot establish measurement accuracy. Use the
[TxB example](../examples/measured-inductor/README.md) to inspect model error
and [validation catalog](../examples/validation/README.md) for provenance.

In **Design tools → Measurements**, load a complex inductor sweep with at
least two R/X points. Inspect R, X and phase at the sample frequencies.
Study JSON contains signed residuals. Record the calibration plane, fixture
and sample ID. The coupon importer reserves B for held-out evaluation.

**Design tools → Copper loss** projects winding power onto a square grid
covering the copper. For an illustrative temperature-rise map, enter
effective in-plane conductivity in W/(m·K) and combined top and bottom
surface cooling in W/(m²·K). Choose **Estimate rise**. The separate
[thermal model](design-tools.md#copper-loss-and-temperature-rise) assumes a
uniform plate. The study export includes the inputs and per-cell values.

## Export a solver project

Use the simulation ZIP button in the **Export** dialog. Read the included
assumptions and inspect the geometry before running any solver locally.

| File | Supported geometry | Main approximations |
| --- | --- | --- |
| `winding.inp` for FastHenry | Continuous single-layer or series inductor | Segmented centerlines and equal-area via barrels. Pads, planes and capacitance are omitted. |
| `rings.lua` for [FEMM](https://www.femm.info/wiki/Documentation/) | Unobstructed circular single layer with whole turns | Axisymmetric rings at 1 A DC omit the leads. |
| `patch.py` for [openEMS](https://docs.openems.de/python/openEMS/Tutorials/Simple_Patch_Antenna.html) | Edge-fed rectangular patch | Ideal conductors, lossless uniform substrate and lumped feed. Writes XML and an S11 CSV in a temporary directory. |

Review port definitions, dimensions and boundary conditions. Refine the
discretization and check convergence. The automated export checks cover
connectivity, ring count and Python parsing. The external solvers and
physical boards require separate validation.
