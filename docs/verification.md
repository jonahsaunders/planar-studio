# Verify an inductor before laying out the board

[Desktop guide](studio.md) · [Model references](engineering-models.md) · [Validation examples](../examples/validation/README.md) · [Software checks](development.md#checks)

Start with **Starter projects → Square impedance coupon**. In **Guided**,
enter 0.88 µH and a maximum span of 40 mm. Set the intended frequency and
RMS current. Keep a named revision before making changes.

## Set the stack and goals

1. In **Fabrication profiles**, choose a process or capture the board stack.
   Verify foil thickness, layer order and dielectric gaps. The profile takes
   priority over live board data and a portable design's saved stack. If only
   layer names are available the solver estimates evenly spaced centers.
2. Use **Search settings** to lock dimensions. To compare unit costs, enter
   rates in one currency and select **Fabrication cost**. The estimate adds
   setup divided by batch size, copper bounding area in cm² times the base
   and additional layer rates above two layers, and via charges. Zero rates
   contribute nothing. Confirm panel costs with the board house.
3. Open **Verify → Requirements**. Replace the initial estimate with your
   specified inductance. Set tolerance, Q, self-resonance ratio, span, rise,
   winding loss and yield. Zero disables the last three limits. Choose
   **Save requirements** and save the project to keep them.
4. Reopen **Verify**. Choose a requirement to focus its control in **Expert**.
   **Find alternative** runs a new search and lets you compare before applying.
   A row marked **Review** needs interpretation. Saved simulations with
   different inputs appear as stale.

Search and verification use the physical winding stack for mutual inductance,
copper length, via geometry and interlayer capacitance. DC resistance accounts
for individual foil thickness. AC loss still uses an effective thickness.
Results depend on the assumed dielectric and return path.

## Check variation and compare changes

Set process ranges in **Design tools → Tolerances**. Choose **Use saved
requirements** if the study has different limits. Use
**Run yield study** in Verify. A sample must satisfy all active design checks.
A single sample can miss more than one requirement. The minimum yield applies
to the aggregate pass rate. The Wilson interval describes finite sampling
only. Search uses a shorter screen, so repeat the larger study on the final
candidate. The sensitivity control switches between L, Q, resonance margin,
temperature rise and loss for the same endpoint perturbations.

Use **Revisions → Parameter history** to reapply an earlier value to the
current design or restore an entire step. History lasts for this session.
Save named revisions to keep them. Compare copper at the same origin,
responses over their common frequency range and, where available, thermal
maps on one temperature scale. Verify cooling assumptions before using any
temperature estimate.

Press **Shift F** for canvas focus. Select copper with a click or use the
arrow keys on the layout canvas. **⌘K** or **Ctrl K** finds actions.
**Projects → Recover drafts** opens an independent copy of an autosave.
Drafts are local to the plugin or browser and may miss the last change if
the window closes during a write. Save important revisions explicitly.

## Compare with a prototype

- In **Measurements**, import a complex impedance sweep or Touchstone file.
  With Web Serial available, calibrate and pause a compatible NanoVNA-H,
  choose **Read NanoVNA-H sweep** and select the port. This reads the existing
  sweep and assumes 50 Ω. See the [firmware commands](https://github.com/hugen79/NanoVNA-H/blob/master/main.c).
- To compensate a simple fixture, load open and short standards before the
  device under test. All three need the same reference impedance and
  frequency grid. The model removes a series impedance followed by a shunt
  admittance. Keep all raw files and the calibration-plane details.
- For a matching inductor record, **Prototype calibration** requires eight
  or more positive complex impedance samples below one fifth of modeled
  self-resonance. It estimates inductance and loss multipliers with fixed
  capacitance and withholds every fourth eligible frequency for scoring.
  Compare the original and corrected relative RMS errors. This trace leaves
  geometry, optimization and pass criteria unchanged. Test on another board
  before generalizing.
- The separate parameter fitter can change selected model inputs when
  applied. Review bounds and withheld residuals first. Save a revision.

## Return to KiCad

Select generated copper in PCB Editor and choose **Edit KiCad selection**.
If track segments match, **Import track settings** can recover a translation
and a uniform inductor width change while preserving pitch. Check the preview.
Changes to nets, text, pads, vias and manual reroutes need independent review.
Use **Open separate copy** to keep the existing board placement intact.
Review the destination, refill zones and run KiCad DRC after placement.

## Reproduce the checks

With [development dependencies](development.md) and Node 24, run

```sh
npm run test:types
node tests/confidence.mjs
node examples/validation/matrix.mjs
npm run test:studio
```

The [validation ledger](../examples/validation/README.md) explains published
data, assumptions and errors. The [openEMS job](../.github/workflows/tests.yml)
generates a nominal 2.45 GHz patch with the application engine, runs the
Python solver template, and parses the 401-point S11 sweep. Inspect
`patch-fdtd` for settings, solver version, sweep and minimum. A representative
run put the minimum near 2.176 GHz at −4.82 dB. The sanity check detects
missing conductors and implausible output. It does not establish a good
match at the target frequency. Confirm mesh convergence, port design and
materials independently. FastHenry and FEMM tests use recorded or synthetic
fixtures. The serial test uses a simulated instrument.
