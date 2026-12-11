# Design tools

Open **Design tools** in the top bar. Each tool explains its model and units.
Studies run locally in a module Worker. Cancel, switch tools, or close the dialog
to terminate a calculation. Changing settings also cancels an in-flight study.
Nothing is written to the board until you use the main **Place** action.

Settings, measurement points, geometry tuning, fitted baseline curves, and the
placement origin are included in the normal **Save** and design JSON round trip.
Study results can be exported separately as JSON. Board snapshots are transient;
they are not included in saved designs. Exported board-study reports include the
preview geometry, so treat those as board design files when sharing them.

## Fabrication profiles

Open **Designs → Fabrication profiles…** to save a nominal stackup, minimum
track width, gap and drill, and the expected fabrication variations. **Capture
KiCad copper stack** can copy physical layer positions and foil thicknesses
from an open board. Enter the nominal stack yourself when physical data is
unavailable.

**Apply to design** copies the profile into the active design. Minimum
dimensions constrain geometry inputs and the inductor search. The tolerance
study starts with the saved variation ranges, which can be changed for an
individual study. Placement checks the generated track widths, drills and
copper-layer availability, as well as clearance to existing board features.

Profile edits in the library take effect on a design when reapplied. Clearing
an active profile releases its limits and keeps the entered dimensions. Use the
fabricator's specific rules and final KiCad DRC to verify the complete board.

The [preview](experimental.md) also provides editable two-, four- and
six-layer examples under **Example stacks**. Verify the dimensions and
limits against the intended process before applying them.

## Optimizer

In **Inductor → Design tools → Optimize**, enter a target inductance and maximum
copper width/height, operating frequency, trace-width and gap ranges, and a
comma-separated list of layer counts. The search uses three evenly spaced values
for each continuous process range (or one if both bounds are equal), sweeps whole
turn counts, then adjusts diameter using the existing inverse solver. The open
board's layer count limits the requested layer choices.

Every accepted candidate is re-evaluated at the main inductor solver's 3,600
segment cap. Copper bounds include terminals. Candidates must satisfy the target
tolerance, geometry's turn/clearance checks, positive Q, and specified SRF margin.
The results offer highest Q, smallest area, and lowest resistance, plus a list of
nondominated tradeoffs. Preview a candidate, then Apply design. Save afterward.

This is a bounded design-space search, not a proof of global optimality. It does
not vary shape, connection topology, copper weight, pad/via dimensions, or board
thickness; those are taken from the active design. Its geometry checks are the
existing winding checks, not a replacement for final KiCad DRC.

## Measurements

Import or drop a local file in **Measurements**:

- Touchstone **1.x S1P or S2P**, S-parameters in RI, MA, or DB; Hz, kHz, MHz,
  or GHz; arbitrary positive real reference impedance. Wrapped records and
  `!` comments are supported. Touchstone 2.x keywords, noise blocks, and other
  network parameter types are rejected explicitly.
- CSV/TSV/semicolon-separated data with a header. Frequency units can be included
  in the heading. Supported quantities include `Z (ohm)`, `R (ohm)` and
  `X (ohm)`, `S21 (dB)`, and `S11 (dB)`.

Example:

```csv
Frequency (MHz),R (ohm),X (ohm)
0.1,0.9,0.63
1,1.1,6.2
10,3.5,61.4
```

The importer sorts frequencies, rejects duplicates and malformed values, and
limits file size to 8 MB. Overlays interpolate in log frequency only within the
measured range. S1P impedance uses Z = Z0(1+S11)/(1-S11); an exact open circuit
has no finite impedance value. A two-port's S11-derived impedance assumes port 2
is terminated in the reference impedance. Measurements should be de-embedded to
the modeled terminals; the app does not remove fixtures or renormalize ports.

For each inductor or filter sweep, expand **Measurement details** to record the
prototype, fixture, reference plane and date. Each import saves its own input
configuration and predicted curve with the sweep. Use **Saved measurement** to
switch records and **Restore tested design** to return to the saved inputs.
The fit is marked out of date after its measurement or design inputs change.
To import an [impedance test board](../examples/inductor-coupons/README.md)
measurement, select the completed coupon JSON and its sweep together. The
importer uses the geometry for the specified coupon and board revision.

Overlays work for standalone inductors and all filter families. Bounded fitting
supports coil dielectric constant/added capacitance and distributed-filter
dielectric constant/loss tangent, with either parameter independently selectable.
There must be at least five overlapping points. A filter fit requires matching
Touchstone and design reference impedances. Coil fits minimize log-magnitude
impedance residuals; filter fits minimize S21 dB residuals. The original curve
is retained, and a fitted filter keeps its copper dimensions fixed. Changing a
synthesis target or resetting geometry tuning releases that frozen layout.
Fitted values can absorb fixture and model errors and are not unique material
measurements. The fit is a local bounded search, not an uncertainty estimate.

For inductor sweeps containing complex impedance, the preview adds R, X and
phase plots evaluated at the measured frequencies, RMS residuals and a JSON
table. Phase differences wrap into the interval [−180°, 180°). See the
[benchmark records](../examples/validation/README.md) for a worked example.

## Copper loss and temperature rise

The inductor view distributes the modeled copper loss by trace length
divided by width, with a separate modeled share split among vias. It bins
all layers into a single 56 × 56 grid, assuming uniform foil and equal
parallel currents. The square is centered on the copper bounds. The loss
map uses a square-root color scale.

**Estimate rise** uses this fixed power distribution on a homogeneous plate
of the design thickness with insulated edges and uniform cooling. Enter
effective in-plane conductivity and the sum of the heat transfer coefficients
at the two faces. Use measured or independently established values for your
assembly. Each cell loses heat to ambient through its area and exchanges
heat with its neighbors. The steady solution uses a discrete cosine transform
and checks total heat removal against the input power. The rise map uses a
linear color scale. The trace-rise estimate above it is a separate calculation.

The plate model excludes detailed copper spreading, supports, variable
airflow, nearby heat sources and changes in resistance with temperature.
Validate the boundary conditions and operating temperature on hardware.

## Coupled coils

The active inductor is the transmitter. Set receiver diameter, turns, layer
count, trace width, gap, and board thickness independently. Receiver shape,
connection topology, material, and pad/via parameters initially follow the
transmitter. Its center-plane separation, X/Y offsets, and tilt are independent.
Drag the receiver center handle to adjust lateral position; release to solve.
**Open receiver as inductor** makes its winding available to the normal placement
and export paths.

The mutual inductance is a 3D Neumann sum with series layer connections. The
result includes signed M and k, both self-inductances, an X-offset sweep, and
open-circuit induced RMS voltage for a sinusoidal transmitter RMS current.
Equal sharing is assumed in parallel layers. The collision guard conservatively
requires the receiver board, including its tilt, to clear the transmitter board.
The model excludes ferrite, conducting shields/ground planes, external return
wiring, resonant compensation, loading, and power-transfer efficiency. Do not
interpret the open-circuit voltage as delivered power.

## Manufacturing tolerances

Available for standalone inductors and distributed filters. Specify uniform ± bounds for total etched width (mm), dielectric thickness (%), copper
thickness (%), and dielectric constant (%), with 2–500 samples and a seed.
Width changes are paired with opposite gap changes to preserve centerlines.
Distributed filter geometry is synthesized once and then held fixed across the
study; altered materials are not allowed to resynthesize away the variation.

Coil yield checks winding geometry, inductance, Q, resonance margin and any
active limits on span, loss, rise, trace width and gap. See
[Verify](verification.md) to set goals and inspect the causes of failures.
Filter yield uses editable S21 mask bands. The chart shows nominal and pointwise
5th–95th percentiles from valid samples. Invalid geometries count as yield
failures and are reported separately. Sensitivity ranks the response change
between each negative/positive tolerance endpoint while other parameters stay
nominal. Coil impact is inductance percent change; filter impact is RMS S21
change in dB across the sweep. Coil studies use a 1,400-segment cap to make batches
practical; check promising designs in the main solver.

Yield is a finite Monte Carlo estimate conditional on the input distributions
and model. Set **Etch / copper correlation** from −1 to 1. A Gaussian copula
couples those two uniform variations. Zero leaves them independent. Each
trial uses a fresh draw. A 95% Wilson interval reports sampling uncertainty
for the pass rate. It cannot bound model bias, process drift or uncertainty
in the user-supplied tolerances. Percentiles describe each frequency separately.

## Filter tuning

Stepped, edge-coupled, hairpin, and interdigital filters expose physical
length/gap handles in the main canvas. Edits are stored as scale factors relative
to synthesis and propagate into both artwork and simulation. Changing synthesis
inputs clears old tuning. **Reset geometry tuning** restores synthesis.

Automatic tuning searches global length and gap scales from 0.5 to 1.5, keeping
individual handle adjustments. It minimizes squared response-mask violations
while rejecting coupling gaps below the configured minimum. Mask checks include
band endpoints and the simulated frequency grid. An unmet mask is reported as
unmet, and can still be inspected and applied. Narrow features between frequency
samples are not certified; increase sweep resolution before final evaluation.

Stepped and edge-coupled sections use the existing transmission-line models.
Hairpin and interdigital workspaces use a narrowband coupled-resonator equivalent
whose tank frequencies follow physical resonator lengths and whose internal
inverters follow the modeled gap coupling. The external Q remains the synthesized
value. This changes the hairpin workspace response from its previous unfolded
edge-coupled approximation. Bend/tap discontinuities, nonadjacent coupling, and
out-of-band spurious behavior require full-wave verification. The original
prototype remains available for comparison.

### Hairpin simulation fixtures

In **Filter tuning → Full-wave simulation fixtures**, export a ZIP of the
current hairpin geometry. It includes an isolated fixture for every resonator,
a fixture for every adjacent pair, and both tapped-feed fixtures. The manifest
supplies copper paths, pads, reference-plane geometry, launch clearances,
port locations and the modeled signal-to-reference dielectric and copper
thicknesses. Refill the reference zones to view the planes in KiCad.

Solve the isolated resonators and pairs with an external eigenmode solver.
Use the tapped fixtures with the specified ports to extract external Q. Fill
in the resonant frequencies, adjacent coupling magnitudes and external Q in
the provided JSON template. Optional unloaded Q values override the model's
estimated resonator loss. Import the completed JSON to see a second response
curve with the extracted values. A geometry or stack change invalidates the
report. The comparison remains a narrowband network assembled from fixture
results.

## Magnetic field

Compute an XY slice at a chosen height above the upper copper plane. Select
signed Bz or field magnitude and inspect individual points with the pointer.
The map evaluates the free-space Biot–Savart sum; the visible winding overlay
is a geometric projection. In PCB motor mode, cached phase basis fields combine
with sinusoidal phase currents for an adjustable electrical angle or a slowed
animation. Parallel layer and parallel coil currents are divided equally.

The field uses the main winding current. Motor phase current is peak amplitude.
Rotor magnets, phase buses, external leads returning through the rest of the
board, magnetic materials, eddy currents, and finite-width current crowding are
excluded. Probe height must exceed half the trace width to avoid the filament
near-field singularity. It is a magnetic-field map, not a thermal or full-wave
field solve.

## Board checks

**Place** opens a review in every workspace. Choose the origin, inspect the
clearance findings, and confirm the reviewed placement. Gray copper shows
previously generated items that will be replaced. The plugin rechecks the
live snapshot and replacement IDs before editing the board.

Use **Map destination nets** to match the generated conductor groups to live
KiCad nets. Missing named nets must be mapped or explicitly left unassigned
before placing. The edge-coupled and multi-resonator hairpin feeds have
separate assignments, with floating resonators between them. Interdigital
taps are DC-connected to the ground rails. Use an external DC block where
the circuit requires isolation. The reference plane needs a board net.

**Check KiCad rules** compares the open board and the proposed replacement with
the installed KiCad checker. The tool uses temporary board copies and any
adjacent saved project settings and custom rules. The review lists introduced
findings with their locations and blocks placement for new rule errors other
than unrouted connections. Save the board and its rule files before checking.
KiCad 10 refills zones in the copies. KiCad 9 uses the current fills.
Refill zones and run the final DRC in KiCad after placement and routing.

The winding check flags an existing same-net copper shape that touches two
separated sections of a generated winding path. For series inductors it also
follows connected tracks, arcs, circular pads and plated vias across their
actual layer spans. This catches routes that contact the winding at two points
through several board items. A saved placement made with this version records
its terminal positions so the review can highlight a break in its generated
copper before replacement. This continuity check uses the recorded copper.
Parallel branches, filled-zone connectivity and complex pad shapes still
require inspection in KiCad.

Read a live KiCad board via `board.snapshot` or import a `.kicad_pcb` file. The
live snapshot includes unsaved board state and never saves the board. If that
API is unavailable on the installed KiCad/kicad-python version, use a saved file.
Previously placed items belonging to the active design are excluded from a live
snapshot check because Place will replace them.

Renaming a saved design preserves its link to placed copper. **Save a copy…**
and JSON import create separate designs. Board placement history is scoped to
the saved PCB path. If a board is moved or copied, the plugin can recover
ownership when the live KiCad item IDs uniquely match an existing placement.
Replacing the winding on a copy keeps a separate history for the copy.

Enter origin coordinates in **KiCad coordinates (+Y down)** and a uniform
clearance. The preview checks other-net copper, drills within the proposed
copper's layer span, applicable track/via/pad keepouts, board edges, outline
cutouts, and ground copper overlapping winding traces. Distributed
filters additionally check for a continuous filled polygon on the selected
reference layer beneath signal traces. The filter's Substrate settings
select the same reference layer for synthesis and placement.
**Use this placement origin** connects
the preview to the main Place action.

The parser handles straight/arc tracks, vias, footprint transforms, pads,
filled zones, common graphic primitives, and closed board outlines. Board-edge
checks use the actual outline of generated rectangular surface pads. Other pad
and oval drill checks use conservative enclosing circles. Copper arcs are
approximated with a 0.025 mm sagitta target. Unsupported shapes and unfilled zones
produce warnings. Checks use conservative margins and do not claim a KiCad DRC pass.
Custom pad shapes, per-netclass rules, complex multilayer padstacks, footprint
courtyards, and electrical effects of nearby metal are not fully modeled. Ground
coverage requires one continuous filled polygon for each trace segment; joined
polygons can produce conservative warnings. Importing a file checks that file,
not subsequent unsaved editor changes. At most 200 findings are displayed.

## Rotor

For a balanced three-phase rotary motor, **Continuous speed and torque** plots
the envelope for a DC bus voltage, modulation strategy, driver peak line
current, ambient and winding temperature limits, and winding-to-ambient thermal
resistance. Enter a requested speed and torque to see which limit applies.
The phase-voltage model includes winding resistance, synchronous reactance
and back-EMF. Copper loss uses resistance at the winding temperature limit.
Wye, delta and isolated six-terminal connections use the voltage and current
available to each winding.
Use measured thermal resistance for the assembled and cooled motor.
Field weakening, inverter drop and speed-dependent losses are outside this
estimate.

The PCB motor's pole-pair count determines the alternating N/S magnet count.
Set cylindrical magnet diameter/thickness, pitch radius, remanence Br, air gap,
and angular position. The preview overlays poles on the stator and warns about
magnet overlap or extension beyond the active annulus. Export study JSON for the
magnet centers, dimensions, polarity, and stator dimensions.

The field curve is the on-axis free-space field of one uniformly magnetized
cylinder:

Bz = Br/2 × [(g+t)/sqrt((g+t)²+r²) − g/sqrt(g²+r²)].

It is not the rotor air-gap fundamental. The tool does not automatically feed
this isolated-pole estimate into the PMSM model. Enter a measured or externally
solved peak Bgap and use **Apply external field to motor** to update performance.
There is no automated FEA solver integration, back-iron model, rotor structural
analysis, or magnet-temperature/demagnetization model in this version.

## Motor sizing

In **PCB motor → Design tools → Motor sizing**, enter the continuous torque
at a target RPM, bus voltage, driver current limit, temperature limits, and
winding-to-ambient thermal resistance. Set the maximum finished diameter
including phase routing, and bounds for coils, pole pairs, turns, track width
and spacing.

The search keeps the selected coil shape, bore, field, copper stack and phase
topology. It samples diameters, turns, widths, slot and pole combinations, and
series and parallel branches. A shortlist is rechecked with the routed circuit's
resistive losses. Compare copper loss, voltage and temperature headroom, and
available torque. **Use this winding** applies the chosen geometry and operating
point. The search is bounded by its sampling and the assumptions of the
continuous drive model. Run KiCad DRC on the final placed design.

## Motor field map

Open **Field map** with a rotary or dual-rotor stator. Import a CSV of axial
field values in the rotor frame with columns `x_mm`, `y_mm`, `bz_t`, and optional
`gap_mm`. Each gap needs a complete rectangular grid of unique (X, Y) samples.
Use the combined field for a dual rotor. Center the coordinates on the rotor
axis and cover the disk traced by the coil copper on both axes. The input is
saved with the design.

The study interpolates Bz along the winding copper, including the leads and
layer transitions for spirals and the active legs and end turns for radial
wave. It evaluates a full mechanical revolution and reports open-circuit back-EMF
by winding, mean energized torque, peak-to-peak torque ripple and how they
change across supplied gap planes. Electrical advance shifts the drive from
alignment with the stronger fundamental sequence. A single Bz plane applies to
all layers. The model excludes phase routing collars, external returns, induced
circulating currents and mechanical losses.

## Motion maps

- **Stepper** plots available synchronized sinusoidal torque and phase current
  against speed using bridge voltage drop, phase resistance and inductance, and
  reciprocal back-EMF. The model assumes current regulation and excludes inertia,
  resonance and pull-out behavior.
- **Linear** plots current-limited thrust and where it meets the target across
  the configured stroke. A finite magnet length truncates the sinusoidal field
  at its edges. The model excludes fringing and speed-dependent drive limits.
- **Two-axis planar** solves for coil currents within a bipolar per-coil limit
  across an XY grid. Inspect a cell to see achieved force, error, winding loss
  and coil currents. For an unreachable target the study reports the closest
  force vector the drivers can produce in the prescribed field.

Each study exports input settings and results as JSON.

## Loaded move

Select a two-phase stepper and open **Design tools → Loaded move**. Enter a
signed mechanical angle, peak speed, acceleration, rotor and load inertia,
damping, and load torque. Set the DC bus voltage, bridge drop, and current
command and response time. The move rounds to a whole number of command
increments and follows a triangular or trapezoidal speed profile.

The study solves rotor motion and phase current over time, starting from a
loaded equilibrium. It reports position error, settling, voltage saturation
and sustained tracking error as an indicator of synchronism risk. The post-move
load remains applied. A selected current-loop response and an averaged voltage
model approximate the bridge. Results depend on the entered inertia and
damping and the estimated phase inductance.

## Microstep calibration

With the rotor held at each measured mechanical angle, record signed torque at
a known positive current through A alone and then through B alone. Use the
stator's angle zero and terminal polarities. Remove the unpowered detent torque
from both driven readings. Include it separately if measured. Import a CSV
with these column names:

```csv
angle_deg,torque_a_nm,torque_b_nm,detent_nm
```

`detent_nm` is optional. Include at least eight distinct samples over one
electrical cycle (360 mechanical degrees divided by the rotor pole pairs), with
no gap above one quarter cycle. Enter the phase current used for the measurement
before importing. Set the calibration current limit and static load, then run
**Calculate corrected currents**. Each CSV row identifies the command index,
target angle, nominal equilibrium error, and corrected A/B currents when the
position is reachable with restoring torque. The imported data saves with the
design. Reimport if the winding or field changes. In **Loaded move**, select
measured phase torque with nominal or corrected currents to compare tracking.

## Layout correction

The 1.0.1 development build corrects lumped-filter spacing and terminal routing.
See [layout-fix.md](layout-fix.md) for the changes, tests, and remaining limits.

## Validation and development

```sh
npm install
npm test                 # existing numerics + new studies + RPC + snapshot contract
npm run test:dom         # actual DOM events + real workers; stubbed canvas
npx playwright install chromium
npm run test:ui          # existing browser workspace smoke test
npm run test:browser     # Design tools under the browser content security policy
./build.sh              # installable PCM archive in dist/
```

The DOM integration suite uses Happy DOM and a small node:worker_threads adapter
for the production worker entry point. It checks results, imports, cancellation,
applying candidates, geometry changes, and fit state. It is not a rendering test.
The browser suite uses disposable local fixtures and writes a screenshot to
dist/design-tools-browser.png. Runtime dependencies are unchanged; Happy DOM and
Playwright are development-only dependencies.

In the implementation environment, the original 104 numerical checks, 22 new
study checks, 27 RPC checks, 3 snapshot-contract checks, and 16 DOM/worker checks
passed. A graphical browser could not reach the local server, so rendered
browser verification and operation inside live KiCad remain outstanding.
