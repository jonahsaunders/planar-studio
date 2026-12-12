# PA300 B3 engineering review

**HOLD · 12 December 2026 · Do not order, build or energize.** The bias network and wire terminations have changed on the board. The controller, cooling system, damping and fault protection described below exist only as models or requirements. The board cannot operate safely on its own. There is no continuous 300 W demonstration.

[KiCad project](design/PA300/PA300.kicad_pro) · [Schematic PDF](documents/PA300-schematic.pdf) · [Assembly STEP](mechanical/PA300-B3.step) · [Manufacturing review](manufacturing/README.md) · [Remaining hardware](manufacturing/post-assembly.csv) · [B2 audit](../pa300-b2-review/README.md)

## Latest order decision

The [empty-J7 and cable-disconnect review](RECHECK.md) found two additional faults. With J7 unpopulated as specified, 18 of 162 simulated cases exceeded 340 V and 76 exceeded 300 W in the final cycle. The earlier feedback result depended on an external damping assembly and exact current sensing. Treat those as conditional results.

A new independent current measurement model with a **280 W command** improved margin in the sampled cases. It does not establish a 280 W rating. A disconnected cable can still leave hazardous voltage on this board. The proposed local capacitor, discharge paths and active energy dump are absent from the CAD and BOM. There is no release for any variant.

## What changed on the board

- J4 pin 4 now calls for **regulated 15 V ±3% at the drivers** on the live primary domain. J4 pins 1–3 remain VHOT (5 V), PRI_GND and PERMIT. J3 carries the separate 3.3 V logic interface. The B2 harness is incompatible.
- R18 and R19 add a separate 2.2 Ω series path to each bootstrap diode. C2 and C6 increase to 10 µF each, giving 20 µF nominal local bypass per driver. The bootstrap capacitors remain 1 µF nominal. Check effective capacitance under DC bias, temperature and aging. [TI's UCC27714 data sheet](https://www.ti.com/lit/ds/symlink/ucc27714.pdf), sections 6 and 8, gives a 10–17 V operating range for both supplies and calls for at least ten times the bootstrap capacitance on VDD. A separate controlled supply ramp is still required.
- The [2.2 Ω resistor](https://www.lcsc.com/product-detail/C25480.html) and [JSCJ ES2J](https://jlcpcb.com/partdetail/3237993-ES2J/C2924102) are candidate catalog entries. Verify the exact diode package against the SMB lands and model, forward drop, recovery, voltage margin and both parts' repetitive pulse limits. No live stock or substitution approval is implied.
- J3 and J4 now use fixed insulated wire tails with a maximum tinned diameter of 0.65 mm. Nominal radial room in the 1 mm bores is 0.175 mm. The old XH headers are omitted. The models show short straight tails only. Specify insulated remote connectors, independent strain relief and inspection before release.
- The T1 footprint has courtyards on both sides. Footprint filters include the project-specific parts. The two printed winding transitions remain intentional. **Leave J7 empty. Never jumper it.** The proposed external damping assembly has no qualified implementation.

## What the simulations show

### Original regulation study with an assumed external damping branch

The requested 340 V across the load conflicted with the 340 V peak head-input ceiling in [all 384 B2 endpoint combinations](../pa300-b2-review/limits.csv). For this study the provisional upper load target is 300 V RMS. The 375 Ω load, approximately 335 V at 300 W, is an extra stress test. Neither value is an operating authorization.

| Study | Cases | Highest head input | Highest load current | Final-cycle load power |
| --- | ---: | ---: | ---: | ---: |
| [Fixed duty](switching.csv) | 162 | 349.59 V | 2.994 A | 284.01–321.50 W |
| [Sampled feedback](regulation.csv) | 162 | 336.70 V | 2.971 A | 288.34–299.53 W |
| [Component tolerances](tolerance.csv) | 144 | 336.76 V | 2.971 A | 289.20–299.97 W |
| [Longer feedback runs](duration.csv) | 9 | 336.54 V | 2.971 A | 291.15–299.12 W |

At the shared 375 Ω load, 46 of 54 fixed-duty runs crossed 340 V. None of the 54 feedback runs did. Both six-cycle grids cover 115 and 125 V input, one to three times the leakage estimate, 20/80/200 ns edges and 0.75/1/1.25 times fitted junction charge. The middle loads differ (270 Ω fixed, 300 Ω feedback). Both include 34 Ω. Counts exclude six fixed and four feedback time-step refinements at 0.5 and 0.25 ns. The normal maximum step is 1 ns. The tolerance runs independently vary the head and damping capacitances by ±10%, damping resistance by ±5% and branch inductance between 20 and 100 nH at selected drive conditions. Calibration remains nominal.

The [fixed](bridge.cir) and [feedback](regulated.cir) ngspice decks use the [B2 nonlinear charge approximation](../pa300-b2-review/README.md#switching-transients). Both assume a secondary-side voltage source, a warm periodic load state, zero initial leakage current, a fixed resistor and the external damping branch. The [feedback study](regulation.py) knows the load and input, estimates choke current from ideal series resistance, samples before drive, and holds equal commanded widths for both polarities. The gains and offsets were tuned on these grids. The 60-cycle runs cover only 0.462 ms. Output values describe the electrode load, not the higher ripple current in L1. Startup, noise, saturation, primary switching, cable coupling and ignition are absent. No integrated plasma simulation or controller firmware is supplied.

### Bias and stability

- The [bias sweep](bias.csv) spans 1,152 combinations of pin voltage, effective bootstrap capacitance, 180–400 nC charge, resistance, diode drop and refresh interval. The lowest steady result is 10.65 V. An assumed 1.5 V negative switch-node excursion gives an upper estimate of 16.25 V. Ideal startup from zero with 20 µs available gives at least 12.74 V, up to 6.44 A initial branch current and up to 110.1 µJ in one resistor. Rail sag, repeated starts and pulse life need verification.
- A separate [finite bypass study](reservoir.csv) starts with charged local supplies and empty bootstrap capacitors. For 480 simultaneous symmetric starts, including 160 deficient bypass ratios, the minimum bootstrap voltage after 20 µs was 10.68 V. In the 320 cases meeting the 10× ratio it was 11.80 V. The two branches can initially draw 12.88 A combined from local storage. The driver state machine, supply ramp, wiring inductance and gate loading during recharge are absent.
- [Small-signal analysis](control.csv) reproduced 446 unstable B2 cases in 60,750. With revised gains and 80% backward-difference compensation of both sensor poles, none was unstable. None of 243,000 additional trials with independent ±20% errors in the assumed time constants was unstable. Worst spectral radii were 0.99587 and 0.99667 rounded upward. The nominal inverse filter can amplify Nyquist-frequency sensor noise by 21.8×. This linearized analysis is separate from the resistor feedback deck. Verify measured plant dynamics, latency, noise, saturation, flux balance and independent inhibition.

### Faults and heat prevent release

| Missing evidence | Result and consequence |
| --- | --- |
| Rectifier and damping qualification | [576 source-fed ringing cases](damping.csv) peaked at 1,183 V with a hypothetical 150 pF, 150 Ω series branch and tolerances. B2 reached 2,053 V without it. The switched bridge reached 1,047 V across a diode, 1,022 V on the damping capacitor, 2.30 A in the branch and 21.25 W final-cycle resistor loss, rounded upward across studies. These models start with different leakage currents. Resolve the actual layout, losses and repetitive pulse ratings. |
| Loss of arc | In [87 of 144 cases](diversion.csv) an assumed electrode diversion still let the inlet exceed 340 V, reaching 432.62 V. Adding a [second hypothetical inlet path](paired.csv) gave 336.02 V maximum. Electrode peaks still approached 915 V. The model assumes immediate drive removal, an idealized 450 or 600 V electrode knee and a 325 V inlet shunt after 0.25 µs. It stops at the first head-current zero. The measured head, ignition isolation, trip delays, stored energy after that point and failed protection require separate review. |
| Output short | [288 L1 cases](interruption.csv) gave as little as 16.23 µs to 4 A from the start of a normal drive interval with duty frozen. A second scenario starts at ripple peak with continuous lossless drive. It reached 4 A in 3.67 µs and 24 cases reached that point within 4 µs. The 4 A choke specification is provisional. Neither calculation covers saturation, discharge of local capacitance or fault current in the harness. No safe delay has been demonstrated. |
| Thermal design | [432 scenarios](cooling.csv) assume 40 °C inlet, 0.08 K/W plate-to-ambient, 1 K/W junction-to-plate per MOSFET and 12 W of other plate load. The hottest prediction is 138.14 °C with equal sharing and 152.86 °C with 20% local imbalance. The damping unit needs separate heat removal. Verify switching losses, tab insulation, cooling failure and all other heat sources in the enclosure. |
| Fabrication and insulation | Obtain drawings for the loaded L1 choke, T1 restraint, cables, terminals and cooling hardware. Confirm copper, laminate, edge plating, through-hole tolerances, actual parts, assembly and electrical testing with the supplier. Require independent high-voltage review of insulation, enclosure, bonding, discharge, hardware shutdown and single faults before authorizing a prototype. |

## Physical cross-checks

KiCad CLI 10.0.6 reports [zero ERC messages](checks/erc.rpt), [zero DRC violations](checks/drc.rpt), no unconnected pads and no schematic parity discrepancy. Tuning profile geometry remains ignored. The net schedule matches all 160 pins on 61 references. [Artwork](checks/artwork.txt) and [fabrication checks](checks/fab.txt) covered 179 plated holes, 156 winding segments, 102 paste apertures, six edge-plated sections, both winding ties, 11 CAM members and 44 placements across 14 BOM rows.

The [geometry study](checks/geometry.txt) found a minimum of 8.775 mm between the selected same-layer primary and secondary features and 3.20 mm from secondary copper to the core window. Opposite-face windings overlap. These dimensions do not establish insulation performance. The [STEP review](checks/assembly.txt) matched 271 component solids across 60 linked placements and 17 models. It checked 1,770 pairs, 86 close pairs and 52 fitted holes with no nominal collision. Component models are simplified. Solder, full harnesses, tolerances, mounts and cooling equipment are not covered.

## Reproduce

Use this directory in a full repository checkout with the B2 example and review beside it. First run `python verify.py` on the unchanged files. This checks SHA-256 digests and published results with the standard library. Exit 0 means the evidence agrees. `python verify.py --check-order` returns 2 on hold. Invalid evidence returns 1. The thresholds are regression checks on this study only. Run `python -m unittest test_verify` to exercise the hold and test altered parts, overvoltage and duplicate cases on temporary copies.

On a disposable copy, use Python 3.13 with NumPy 2.4.4, SciPy 1.18.1 and the ngspice 46 shared library. Set `NGSPICE_LIB` to its absolute path. Run `python verify.py --replay` to compare all five saved circuits with their sweep rows, covering 76 quantities. It checks the published files first. The final-cycle integrations include a 1 fs tolerance at the left boundary to retain the first sample despite floating-point rounding. The following scripts overwrite results.

```sh
python control.py
python protection.py
python reservoir.py
python interruption.py
python switching.py
python regulation.py
python tolerance.py
python duration.py
python as_drawn.py
python sensing.py
python disconnect.py
```

The KiCad project and local models are included. Optional source reconstruction with `python adapt.py` and `python scripts/tails.py` overwrites the project from B2. The tails and assembly checks need cadquery-ocp. Use KiCad 10.0.6 on PATH and the corresponding pcbnew interpreter for the two commands marked below. Keep Python assertions enabled.

```sh
python scripts/export.py
python scripts/inventory.py  # pcbnew
python scripts/geometry.py   # pcbnew
python scripts/artwork.py
python scripts/fab.py
kicad-cli pcb export step --force --drill-origin --cut-vias-in-body -o mechanical/PA300-B3.step design/PA300/PA300.kicad_pcb
python scripts/assembly.py
python verify.py --regenerated
```

Regeneration can change timestamps, absolute paths, numerical roundoff and CAD metadata. The regenerated mode skips byte comparison. Review the regenerated reports directly before drawing conclusions. No script grants an order release.
