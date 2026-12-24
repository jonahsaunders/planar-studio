# Engineering models

[Documentation](README.md) · [Verify an inductor](verification.md) · [Measured comparisons](../examples/validation/README.md)

Planar Studio combines numerical winding calculations with analytical models for
motors, transmission lines and filters. These estimates support design and
comparison; physical performance depends on the model assumptions and must be
verified for the intended application.

For ferrite assemblies, loaded windings, loss estimates and calibration, see the
[transformer design guide](transformer-design.md). Antenna assumptions are
documented in the [family guide](creator-families.md) and
[directional antenna guide](directional-antennas.md).

## Interpreting the 2.0 preview

| Study | What to verify beyond the displayed estimate |
| --- | --- |
| [Distributed impedance](studio.md#simulation-and-evidence) | Compare mesh sensitivity and measured self-resonance separately. A converged inductance can still overstate the usable frequency range. |
| [Wireless power](studio.md#additional-workspaces) | Check coil alignment, drive, compensation losses and real load behavior. Field and thermal views describe the transmitter. |
| [Current and position pickups](studio.md#additional-workspaces) | Verify the actual conductor position or calibrate the target and electronics. The position response is normalized. |
| [Transmission lines](studio.md#additional-workspaces) | Confirm the stack, return path and launch geometry before using the quasi-static estimate. |
| [Heater and thermal views](studio.md#interpreting-views) | Confirm terminal losses, thermal contact, conductivity and cooling with measurements. |

## Inductance solver

Inductance is a partial-inductance sum over the discretised 3-D filament path —
the Neumann double integral with a geometric-mean-distance kernel, self terms
from Grover's straight-bar expression, plus a discretisation correction that is
recalibrated for the segment length and cross-section on every solve.

Because the whole multi-layer path (including via barrels) is one filament
chain, inter-layer mutual inductance falls out of the same sum rather than
being bolted on as a coupling coefficient.

The [numerical checks](../tests/verify.mjs) compare the solver with
reference cases. The documented comparisons are:

| Case | Reference | Result |
|---|---|---|
| Single circular loop | `µ₀R(ln(8R/GMD) − 2)` | **0.04 %** |
| Two coaxial loops, 1 mm apart | Maxwell's elliptic-integral mutual | **0.29 %** |
| Square planar spirals | Mohan current-sheet expression | **3.1 – 7.3 %** |
| Circular planar spirals | Mohan current-sheet expression | **1.4 – 2.3 %** |
| 50 Ω on 1.6 mm FR-4 | Published width | **1.3 %** |
| Coupled Z0e/Z0o, w 1.5 s 0.3 | Published tables | **0.4 / 3.0 %** |
| Chebyshev g-values | Matthaei tables | **< 0.01 %** |
| Interdigital insertion loss | `4.343·Σg/(FBW·Q_u)` | **1.1 – 4.5 %** |

The Mohan expression carries roughly ±3–8 % of its own error, so those two rows
are agreement, not deviation. The tool shows the numerical and closed-form
values side by side wherever a closed form exists.

## Model reference

| Quantity | Model |
|---|---|
| Inductance | Partial inductance, Neumann + GMD kernel; Grover self terms |
| Closed-form cross-check | Mohan current-sheet and modified Wheeler, where the shape has coefficients |
| AC resistance | Dowell, with porosity correction `η = w/(w+s)` |
| Interlayer capacitance | Plate capacitance with the 1/3 energy factor for a series stack |
| Turn-to-turn capacitance | Single-layer square spirals use finite-substrate coplanar strips. Other windings use the fringing estimate scaled by `(n−1)/n²`. |
| Current rating | IPC-2221, `I = k·ΔT^0.44·A^0.725`, `k` = 0.048 external / 0.024 internal |
| Motor | Sinusoidal PMSM: `Kt = 1.5·p·λ`, `λ = N·kw·Φ`, `Φ = (2/π)·B·A_pole` |
| Microstrip | Hammerstad–Jensen with thickness correction; Getsinger dispersion |
| Coupled microstrip | Modal capacitance decomposition (Garg & Bahl) |
| Filter prototypes | Matthaei/Pozar g-values; standard LP/HP/BP/BS transforms |
| Filter response | ABCD cascade → S-parameters, with realised parasitics |
| Interdigital capacitor | Coplanar-strip conformal mapping, `(N−1)` gaps in parallel |

Airgap flux density is an input, not a magnetostatic solve — feed it from your
magnet grade and gap. IPC-2221 assumes still air and an isolated conductor; a
coil packed against its neighbours runs hotter than the single-trace figure, and
a stator has no still air around it at all.

### Square-spiral self-resonance

For single square spirals with at least three generated turns, the model uses
a copper-thickness correction and two elliptic-integral ratios for air above
a finite dielectric. It multiplies capacitance per metre by the generated
winding length divided by the turn count. The ordinary fringing estimate
applies when the corrected gap closes, and for arrays, motors and obstacle
windings. Added terminal capacitance is included before calculating resonance.
The model assumes bare copper on a uniform substrate. Nearby planes, solder
mask and the measurement fixture can change the result. [Olivo et al., equations 2–8](https://si2.epfl.ch/demichel/publications/archive/2011/ISMICT_2011_Jacopo_%28Antenna_Design%29.pdf)

Predicted self-resonance exceeded measurement by 70.6%, 21.4% and 2.2% on
three published reconstructions. These observed errors include inductance and
geometry differences. [Reproducible benchmark](../examples/measured-inductor/README.md)

## Geometry and circuit conventions

- **Series layers:** alternate spiral layers are mirrored about the X axis so
  their fields add. Above two layers, separate through-vias in the winding
  opening and beyond the outer edge join adjacent sections. The generator
  checks the full barrel against the copper on every layer and preserves the
  checked paths in KiCad placement and export. If the breakout cannot fit,
  the analysis remains available and KiCad output reports the clearance
  problem. Resistance uses the barrel span carrying current between layers.
- **Superformula and custom contours:** successive inward offsets form a spiral.
  The generator checks clearances between turns and around the terminal breakouts.
  The generated turn count can be lower when the inward offsets no longer fit.
  KiCad placement and export preserve the checked centreline.
- **Inverse coil sizing:** fractional turns change terminal and via placement,
  which can make inductance nonmonotonic. The solver searches whole turns, then
  adjusts diameter.
- **Resonator loss:** unloaded Q is represented as a parallel conductance.
  Distributed-filter loss includes the substrate's dielectric limit.
- **Bandwidth:** crossings must bracket the intended passband. Higher-order
  passbands and multiple equal-ripple peaks are not interchangeable with the
  desired band edges.

## Filter families

Six families, synthesised from a prototype and laid out as copper:

| Family | What it is | Where it belongs |
|---|---|---|
| Lumped LC | Spiral inductors and planar capacitors in a ladder | DC to a few hundred MHz |
| Stepped impedance | Alternating wide and narrow line sections | Microstrip low-pass |
| Edge-coupled | Parallel half-wave resonators | The default microstrip band-pass |
| Hairpin | Coupled resonators folded into a U | Folded band-pass layouts |
| Interdigital | Quarter-wave resonators grounded at alternating ends | Compact band-pass layouts |
| EMI / power | Pi, T and common-mode networks | Conducted-noise filtering |

Butterworth, Chebyshev and Bessel prototypes; low-pass, high-pass, band-pass
and band-stop transforms; S-parameters, VSWR and group delay from an ABCD
cascade.

![A hairpin band-pass filter with its response](screenshot-filter.png)

## Filter synthesis and response

For distributed microstrip filters, choose an outer signal layer and the
copper layer carrying its reference plane. In **KiCad physical stack** mode,
the app subtracts half of each foil thickness from the distance between their
centers to obtain the dielectric height. It uses the signal layer's copper
thickness and the design's entered permittivity and loss tangent. On an
incomplete or unavailable stack, the controls show the entered height and
copper thickness as the fallback. Older saved filters retain their entered
values until the stack source changes.

The same layer pair drives synthesis, the response studies, and the
placement check for reference-plane coverage. In a four-layer board with
0.18 mm between `F.Cu` and `In1.Cu`, select `In1.Cu` for a hairpin routed
over that plane. The layer choice is also represented in an exported PCB's
layer table. Create and fill the reference plane in KiCad.

The filter workspace synthesizes a network, generates copper, then calculates
a response from that geometry. The geometry calculation includes estimated
inductance, Q and capacitor parasitics. It is plotted alongside the ideal
prototype so the effects of realizing the network in copper are visible.
Lumped-filter nets follow DC continuity through etched inductors and remain
separate across capacitors. The round-ended tracks used as parallel plates
are sized by their copper area. The common-mode layout has two isolated
surface terminals per winding and uses the realized coil inductance with
the entered coupling estimate. Any Y capacitance represents a separate
external component.
Both curves are model predictions, not hardware measurements.

![A lumped LC low-pass in the light theme](screenshot-filter-light.png)

Initial layouts use textbook synthesis, so the geometry's calculated center
frequency and bandwidth can differ from the requested values. The Design Tools
panel can tune geometry against a response mask. Validate a final RF design with
an appropriate electromagnetic model and measurements.

### Hairpin model

Hairpins use alternating half-wave U resonators and independently tapped input
and output feeds. The centerline includes the semicircular bend:
`length = 2 × armLen + π × (armGap + traceWidth) / 2`.
The same dimensions drive synthesis, the response model and exported copper.
The resonator impedance control sets the width; gaps are solved within the
minimum-gap constraint. Unreachable gaps and taps produce warnings rather than
an assumed match to the requested bandwidth.

**Slot inside each U** sets `armGap`. At 0 the app uses one line width, or the
widest slot that still leaves room for both feeds on the straight arms. A narrow
slot is compact, but the far arm of each U then cancels more of the coupling and
the gaps between resonators have to close up.

The two arms of a U carry opposite voltages, so they form an odd-mode coupled
pair. Each arm is a quarter wave of that mode, from zero volts in the middle of
the bend to the open end:

`armLen + openEnd + bend = λodd / 4`

- `openEnd` is the copper in the round track end, `π w / 8`, plus Hammerstad's
  fringing length.
- `bend = 0.75 slot + w (0.2 + 0.2 √(slot / h))`. Current cuts the inside of the
  bend, so it acts much shorter than its centerline. This is a fit to a
  magnetostatic solution of a U over ground, within 7 % for `w/h` from 0.25 to 4
  and `slot/h` from 0.1 to 4.

Tap distance is measured along the centerline from the resonator midpoint and
converted to a distance from the open end. External Q is
`Qe = ω C Z0 / V²`, where `V` is the mode voltage at the tap relative to the open
end and `C` is the resonator's total capacitance weighted by the mode. The feed's
center is kept on the straight arm. The response uses the Q of that actual
placement, including any restriction. Input and output tap handles can be
dragged independently, including for even-order and asymmetric prototypes.

The narrowband equivalent uses shunt tanks and admittance inverters. Coupling is
the energy two neighboring modes share, from the capacitance and inductance
matrices of **all four arms**. The magnetic part adds for opposite U
orientations and subtracts for identical ones. The same matrices give the small
detuning each neighbor causes, which synthesis takes out of the arm length.

The strip matrices come from a static integral-equation solution
(`coupled-strips.js`), checked against a separate spectral-domain code to 0.1 %.
Edge-coupled and interdigital filters use it too.

Default 2.3–2.5 GHz designs were compared with an independent finite-difference
time-domain (FDTD) simulation of their drawn copper, without conductor or
dielectric loss. The grid was 0.15 mm, or 0.1 mm where noted. No hardware has
been measured.

| Design | −3 dB band in the app, lossless | FDTD |
|---|---|---|
| Hairpin, 5 resonators | 2287–2514 MHz | 2295–2525 MHz |
| Hairpin, 3 resonators, 0.1 mm grid | 2263–2541 MHz | 2260–2550 MHz |
| Edge-coupled, 3 resonators | 2247–2519 MHz | 2250–2500 MHz |
| Interdigital, 3 resonators | 2263–2541 MHz | 2190–2475 MHz |

Passband match was worse in FDTD than in the app: 6 to 8 dB of return loss at
the worst point of the hairpin passbands. The interdigital still runs about 3 %
low and falls off toward its upper edge. Tune the taps and lengths of a final
design against EM or a test board.

Versions up to 2.0.1 counted only the two facing arms and left out the open ends
and the bend. The same FDTD code puts their default hairpin at 2550–2605 MHz,
with its feed short removed, and their interdigital at 1930–2120 MHz.
**Resynthesize hairpins saved from those versions before ordering boards.**
Loading one keeps its dimensions and shows the corrected response.

Coupling between resonators that are not neighbors, the feed junction and
radiation are omitted, and harmonics are not predicted. For fabrication,
extract single-resonator frequency and external Q and paired-resonator coupling
from a full-wave model, then validate the assembled filter with measurements.

### Other distributed families

- **Edge-coupled.** Open ends are drawn short by `openEnd` at each end. Section
  lengths in the readout are electrical.
- **Interdigital.** Lines grounded at opposite ends couple by `2/π (kc + kl)`.
  Resonators are shortened for the open end and for the ground via, taken in
  parallel with the stub to the stitched rail.
- **Stepped impedance.** Wide sections are drawn as filled rectangles, because a
  single wide track ends in half circles that cover the narrow sections. Step
  discontinuities are not modeled, so the corner and ripple remain approximate.

References: [NTU microwave filter notes, hairpin example and external-Q
derivation, pp. 9–12](https://www.ntuemc.tw/upload/file/2011062010032057680.pdf);
[Hong and Lancaster, “Cross-Coupled Microstrip Hairpin-Resonator Filters,”
IEEE T-MTT 46(1), 1998](https://home.eps.hw.ac.uk/~ceejh3/Journals/Cross-coupled%20microstrip%20hairpin-resonator%20filters.pdf).
The latter distinguishes same/opposite-orientation coupling and describes EM
extraction; it does not validate the approximate overlap model implemented here.

## References

- Mohan, Hershenson, Boyd & Lee. *Simple accurate expressions for planar spiral
  inductances.* IEEE J. Solid-State Circuits 34(10), 1999.
- Greenhouse. *Design of planar rectangular microelectronic inductors.* IEEE
  Trans. Parts, Hybrids and Packaging 10(2), 1974.
- Grover. *Inductance Calculations: Working Formulas and Tables.* Dover, 1946.
- Dowell. *Effects of eddy currents in transformer windings.* Proc. IEE 113(8),
  1966.
- IPC-2221B, *Generic Standard on Printed Board Design*, §6.2.
- Hammerstad & Jensen. *Accurate models for microstrip computer-aided design.*
  IEEE MTT-S, 1980.
- Getsinger. *Microstrip dispersion model.* IEEE Trans. MTT-21, 1973.
- Gupta, Garg, Bahl & Bhartia. *Microstrip Lines and Slotlines*, 2nd ed.
- Bahl. *Lumped Elements for RF and Microwave Circuits*, 2003.
- Matthaei, Young & Jones. *Microwave Filters, Impedance-Matching Networks and
  Coupling Structures*, 1980.
- Pozar. *Microwave Engineering*, 4th ed., ch. 8.
- Hong. *Microstrip Filters for RF/Microwave Applications*, 2nd ed., 2011.
- Gielis. *A generic geometric transformation that unifies a wide range of
  natural and abstract shapes.* American Journal of Botany 90(3), 2003.
