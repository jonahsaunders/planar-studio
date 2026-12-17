# Motor families

The **PCB motor → Motor family** selector adds four choices alongside the
existing three-phase rotary motor. Saved older motors open in the original
rotary family. Switching families preserves entered settings; fields appear
only where they apply. Each family has geometry, readouts, response plots and
a drive or rotor preview. These are design and static-model tools, not a
validated motor simulator or a controller firmware generator.

| Two-phase stepper | Linear motor |
| --- | --- |
| [![Stepper workspace](screenshot-motor-stepper.png)](screenshot-motor-stepper.png) | [![Linear workspace](screenshot-motor-linear.png)](screenshot-motor-linear.png) |
| **Dual-rotor axial flux** | **Two-axis planar motor** |
| [![Dual-rotor workspace](screenshot-motor-dual-rotor.png)](screenshot-motor-dual-rotor.png) | [![Planar workspace](screenshot-motor-planar.png)](screenshot-motor-planar.png) |

[Open the full feature gallery](gallery.md#pcb-motors) for current application
views of all five motor families, including the original rotary motor.

| Family | Layout and controls | Connections | Readouts |
| --- | --- | --- | --- |
| Two-phase PCB stepper | Ring with four coils per rotor pole pair; coil shape, slot fill, full/microstep command and animation | Two isolated series phases, A+/A− and B+/B− | Step increment, estimated energized holding torque, equilibrium, phase currents and static torque-angle curve |
| Linear PCB motor | Straight three-phase coil array; coil profile, pole pitch, travel, position and electrical drive angle | Series/parallel star; A/B/C/N, A/B/C or no grouped terminals | Mover force, force constant, phase currents/resistance and fixed-drive force-position curve |
| Dual-rotor axial flux | Rotary stator between two magnet discs; separate air gaps, magnet dimensions/remanence and relative alignment | Same options as the rotary stator | Combined field estimate, stack dimensions, alignment curve and rotary motor estimates |
| Two-axis planar motor | Rectangular independent-coil grid; row/column count, grid spacing, X/Y magnet pitches, position and current commands | Two pads per cell; separate bipolar current driver for every coil | Fx/Fy, coil current distribution, peak current, winding loss and fixed-current position sweeps |

## Stepper

The layout repeats A+, B+, A−, B− around the ring. Negative-polarity coils are
physically mirrored. Automatic routing makes two isolated series circuits on
two, four or six copper layers. Each coil uses every selected layer in series.
each connection uses its own lane outside the winding ring to avoid bypassing
coils when mirrored terminals change angular order. There is no neutral.
The collar grows with coil count, so winding diameter is smaller than the
finished board diameter.

Choose 1–6 **Stepper pole pairs**. The rotor has `2p` alternating magnetic poles
and the stator has `4p` coils. This simple air-core design has a full-step
increment of `90/p` mechanical degrees. It does not reproduce a toothed hybrid
stepper's typical 1.8° full step. **Microsteps per full step** accepts 1, 2, 4,
8, 16 or 32. Full steps energize both phases at the entered current; microsteps
use sine/cosine currents with that peak, so their loss and torque amplitude
differ from the two-phase-on full-step mode. Command resolution is not a
guarantee of positioning accuracy.

**Animate steps** advances the electrical command. The pointer shows the
predicted static equilibrium within one rotor pole-pair period, not simulated
rotor dynamics. Switching workspace or family stops stepping. For transient
tracking and settling, use [Loaded move](design-tools.md#loaded-move).
Use [Microstep calibration](design-tools.md#microstep-calibration) to account
for measured phase imbalance and detent torque.

With **No grouped terminals**, connect A+ to C1.1 and A− to the last A coil's
second pad; B+ to C2.1 and B− to the last B coil's second pad. Exact pad names
are reported in the notes. Turning automatic interconnection off removes all
phase links and leaves the individual coil pads.

## Rotary radial wave

Choose **Stator ring → Rotary winding → Radial wave**. Each phase runs
alternating inward and outward radial legs with inner and outer end turns. The
two passes for each phase are connected in series across a symmetric pair of
copper layers. The six terminals expose three isolated windings for external
wiring. KiCad placement requires the six copper layers and three distinct
destination nets.

Set the active outer diameter, bore, pole pairs, track dimensions, and
terminal position. The collar needed for pads and layer transitions is
included in the **Finished board diameter** readout. The electric model uses
sinusoidal axial flux on the radial legs and the resistance of the full copper
paths. For torque ripple with a measured or simulated flux distribution, use
[Field map](design-tools.md#motor-field-map). Switch back to **Spiral coils**
to use the coil winding designer and motor sizing.

## Linear

Choose a multiple of three coils, from 3 to 36. Coil-center spacing is
`2 × pole pitch / 3`, giving 120 electrical degrees between adjacent coils.
Pole pitch means distance between neighboring opposite magnetic poles; one
full magnetic period is twice that distance. Circular, oval and polygon cells
are supported. Too-small pitch or oversized pads produce a layout error.

The magnet-pattern reaction force is evaluated at **Mover X**. At the default
center position, a drive angle of 0° gives positive thrust, 90° gives zero and
180° reverses it. Matching drive angle to `180° × X / pole pitch` maintains
positive thrust in this ideal field model. The response plot holds drive
currents fixed while sweeping position. It is not a velocity or acceleration
plot. Entered current is the peak phase current; parallel-connected coils
share it equally in the model.

Star links run on separate lanes below the array, with grouped pads along the
left edge of that routing strip. Three-terminal mode keeps the star point
internal. No-grouped-terminal mode preserves the internal circuit and exposes
its phase inputs at C1.1, C2.1 and C3.1. Automatic interconnection can also be
disabled for custom wiring. See [the coil/wiring guide](motor-coils.md) for the
distinction between three phase leads and an exposed fourth neutral lead.

The magnetic pattern must cover the entire array over the full requested
stroke. The minimum coverage length is reported. A short moving magnet block
would have edge effects that this model does not calculate; the preview block
is a schematic marker, not a mechanical design.

## Dual rotor

The existing rotary PCB winding is placed between two magnet discs. Gap
values are measured from each PCB surface to the corresponding magnet face.
The field at the copper midplane is estimated from one isolated cylindrical
magnet on each side:

`B(g) = Br/2 × [(z+t)/sqrt((z+t)²+r²) − z/sqrt(z²+r²)]`,
where `z = g + PCB thickness/2`, `t` is magnet thickness and `r` magnet radius.

The two amplitudes are combined as spatial harmonics:
`Bcombined = |Bupper + Blower exp(j p δ)|`. Zero relative offset means
reinforcing axial fields. With equal gaps, a half electrical revolution
(`180/p` mechanical degrees) cancels them in this model. Gap and alignment
changes feed the existing torque/back-EMF estimates.

This construction uses cylinder centerline amplitudes as harmonic amplitudes;
it does not extract the fundamental from a real magnet array. It excludes
neighboring magnets, back iron, leakage, field variation through the PCB and
rotor attraction. The side view is schematic, and the reported total stack
excludes rotor back plates. PCB exports contain the stator; rotor discs,
bearings, fixtures and other mechanical parts are not generated as CAD solids.

## Two-axis planar

Choose **Planar construction** to switch between the original PCB grid and
five mechanical arrangements. Saved designs without this setting open as a
**PCB coil grid**. The original grid uses the controls and model below.

Choose a 2–8 by 2–8 grid. Every cell has its own copper net and two terminal
pads. A 3×3 grid therefore needs nine independently controlled bipolar coil
drivers, not two or three shared phase outputs. The X and Y current commands
produce a position-dependent signed current in every coil. Combined commands
can exceed either individual command in a coil; use the reported peak current
when sizing drivers. Cell pads remain available and there is no shared bus.

The magnetic field is the sum of two independent sinusoidal normal-field
harmonics, one varying in X and one in Y. The entered field is the peak of
**each** harmonic, so their sum can be larger. The field is assumed to cover
the complete grid throughout travel; minimum X/Y coverage is reported.
Truncated grids and arbitrary pole pitches can cross-couple the axes. The
model predicts in-plane force only: it does not design a Halbach magnet array,
compute levitation, stabilize height or predict yaw/pitch/roll.

### Construction options

| Setting | Geometry and controls | Construction package |
| --- | --- | --- |
| **Wire-wound stator tile** | Stationary square air-core coils under a guided moving magnet plate. Set the tile pitch, square coil width, bare and insulated wire diameters, and turns. The results include wire length and estimated winding resistance and loss. | Coil carrier and magnet carriage DXFs. |
| **Moving-coil carriage** | A PCB coil array moves over a stationary checkerboard magnet bed. Set the pole counts and pitches, magnet size and the air gap. | PCB board and footprint, plus a magnet bed DXF. |
| **Double-sided magnet carriage** | A stationary PCB sits between upper and lower moving magnet plates. Set each air gap and face field separately. A lower-plate offset lets you study misalignment. | PCB board and footprint, plus separately labeled upper and lower magnet plate DXFs. |
| **Crossed linear motors** | Two guided axes at different heights, with independent X and Y coil counts and magnet pitches. The **Voice coils with flexure** option uses measured force constants and optional axis spring rates. | Separate X and Y winding boards, magnet tracks and assembly drawing for the PCB option. The voice-coil option exports actuator and travel envelopes. |
| **Sawyer planar stepper** | A moving electromagnetic head runs over a two-axis toothed steel platen. Set pitch, tooth land fraction, groove depth, working gap and nominal microstep subdivision. Enter measured thrust per amp to estimate drive force. | Platen groove and phased forcer pole layout DXFs. |

**Export → Motor construction package** includes the individual DXFs and a
JSON manifest with dimensions, settings and model assumptions. The PCB modes
with a single board also support direct placement. Open the crossed-stage
boards individually in KiCad. DXF coordinates are in millimetres. Machining
and assembly details such as tool radius, fasteners, material, magnet retention,
and dimensional tolerances depend on the build.

The three checkerboard constructions apply the first spatial harmonic of a
finite alternating N/S array, with exponential gap decay and tapered edges.
The face-field amplitude is an input. Use measurement or a field solution
for the selected magnets, as magnet pocket dimensions alone do not determine
that amplitude. The model reports planar force and winding loss.

**Design tools → Motion maps** uses each construction’s drive and field.
In a crossed stage with PCB windings, the current limit applies per phase,
and the result lists the three phase currents for each axis. The flexure
option subtracts spring force from voice-coil force. Sawyer force curves use
ideal quadrature and measured force per amp. The nominal Sawyer increment
is tooth pitch divided by four and by the microstep subdivision.

Sources for the construction approaches include the
[wire-wound modular stator prototype](https://dspacemainprd01.lib.uwaterloo.ca/server/api/core/bitstreams/156961a1-9495-4e85-94dd-7208c95fdebb/content),
[moving-coil planar motor](https://pure.tue.nl/ws/files/1665231/604580.pdf),
[double-sided guide-supported prototype](https://www.mdpi.com/1424-8220/18/10/3526),
[voice-coil XY stage](https://researchportal.hw.ac.uk/en/publications/design-fabrication-and-testing-of-a-dual-range-xy-micro-motion-st/),
and [Sawyer platen and forcer](https://patents.google.com/patent/US7135827B1/en).

## Geometry, models and exports

Stepper spirals use **two, four or six copper layers**. Linear and PCB planar
windings use **two copper layers**. These families use **Layer connection:
Series**, including manual-interconnection layouts.
Unsupported layer setups produce an error instead of exporting an ambiguous
multilayer winding. Coil turns must be whole numbers; turns that cannot fit
are capped and reported. **Max turns** uses the selected family's geometry.
Automatic routing uses front-layer escapes and back-layer links, with through
vias only at each escape's destination lane. Run KiCad DRC after placement.

The stepper/linear/planar force model integrates `I dl × B` and its torque
moment over the actual winding-layer paths. Each layer spiral is closed with
an ideal straight return for this integral. This is a closed-loop winding
approximation; it omits the physical leads/interconnect forces. It uses a
prescribed sinusoidal Bz field, not a field solved from magnet dimensions.
Coil resistance and inductance use the existing numerical winding engine.
Stepper copper loss includes generated routing resistance. Phase inductance
omits mutual coupling between different coils. The static estimates omit
eddy-current, mechanical and iron losses. Magnetic FEA and measurements are
needed to assess real performance.

KiCad board/footprint, SVG and DXF exports use the selected family's copper
and board outline. JSON and saved designs preserve family settings and the
terminal-breakout choice; specifications use family-specific outputs. Each
connected winding circuit uses one KiCad net. Stepper phases use separate
`<net>_A` and `<net>_B` nets; planar cells use `<net>_C1`, `<net>_C2`, etc.
Create the required nets before direct placement. The old field-slice and
single-rotor tools are disabled where their rotary assumptions do not apply.

For operating limits across speed or position, use
[Design tools → Motion maps](design-tools.md#motion-maps). Rotary and dual-rotor
stators also support [Motor sizing](design-tools.md#motor-sizing) and imported
[field maps](design-tools.md#motor-field-map).

## Validation and references

Run `npm run test:motor` for layouts, families, motion studies and planar constructions. Use `npm run test:motor:dom` for controls. The [gallery guide](publishing-motor-update.md) covers motor captures and the synthetic calibration example.

`node tests/motor-families.mjs` checks 54 layout combinations and independent
physics invariants: isolated routing without coil bypass, export finiteness,
board containment, configuration round trips, uniform-field cancellation,
gradient force sign, phase quadrature, current/field scaling, movement phase,
X/Y force response, dual-field reinforcement/cancellation and invalid inputs.
`node tests/motor-studies.mjs` also checks multilayer stepper phase isolation,
loaded-move dynamics, calibration and the radial-wave numerical model.
Browser tests exercise the new controls and import flow. Native KiCad fixtures
check the exported four- and six-layer steppers and the radial wave stator for
design-rule errors and unrouted connections. The motor performance estimates
still need validation on physical hardware.

Primary references informing the family choices and model boundary:

- [MIT: Magnetic field and force, chapter 8](https://ocw.mit.edu/courses/8-02t-electricity-and-magnetism-spring-2005/90510e513af27a2dde30b890a61bbcd1_ch8magneti_field.pdf).
- [Design and Performance Enhancement of a PCB Axial-Flux Stepper Motor](https://www.mdpi.com/2079-9292/15/4/777).
- [Optimal coil design for coreless linear motors](https://research.tue.nl/en/publications/optimal-coil-design-for-coreless-linear-motors-based-on-the-exten/).
- [Double-rotor axial-flux winding topology study](https://ietresearch.onlinelibrary.wiley.com/doi/full/10.1049/iet-epa.2020.0622).
- [Force and torque model with a 2D Halbach array and PCB coils](https://pmc.ncbi.nlm.nih.gov/articles/PMC10648773/).

These references motivate the architectures. The approximations implemented
here do not reproduce or validate the complete machines in those papers.
