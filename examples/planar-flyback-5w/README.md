# PS-FLYBACK-5W • A11

**18–36 V DC in, isolated 5 V at 1 A out. Engineering prototype for review.** The operating range is unchanged. Isolation is functional for low-voltage DC. No mains or safety-insulation rating applies.

Open this directory in Backplane or open [the KiCad 10 project](kicad/PS-FLYBACK-5W.kicad_pro) with its local libraries. The root configuration points to the A11 schematic, board and STEP assembly. Boards in `tests/` are frozen inputs to regression tests only.

[Review with schematic](PS-FLYBACK-5W-A11-review.pdf) · [Native board](kicad/PS-FLYBACK-5W.kicad_pcb) · [Native schematic](kicad/PS-FLYBACK-5W.kicad_sch) · [3D assembly](mech/PS-FLYBACK-5W.step) · [Bench plan](manufacturing/PROTOTYPE-TEST-PLAN.md)

[Download the complete A11 review package](../PS-FLYBACK-5W-A11-review-package.zip?raw=true) · [Browse the A10 snapshot](https://github.com/jonahsaunders/planar-studio/tree/552deade704d1364dca35fcd46548e169af528c3/examples/planar-flyback-5w)

Use the A11 package and [current manufacturing notes](manufacturing/START-HERE.md) together. Older HTML reports, sourcing records and comparison plots remain in this folder for historical reference. The repository checksum list also covers these retained files.

## Changes from A10

| Change | Purpose | Verification still needed |
|---|---|---|
| R1, 649 kΩ to 620 kΩ, same 0603 lands | More startup margin at the 18 V low line | Check the lower shutdown threshold against the source and test brownout recovery |
| D5 yellow and R9 33 kΩ | Shows protected VIN after F1 and D1 | Confirm visibility at 18 V and on the actual board in its enclosure |
| D6 green and R10 2.2 kΩ | Shows voltage at J2 with an independent isolated return | Confirm visibility and regulation at zero and 1 A external load |
| Updated documentation and checks | Correct probe positions, leakage estimate, turn spacing, load accounting and component counts | Confirm D5/D6 polarity, catalog rotation and sourcing in the assembly preview |

Both LED cathodes sit on pad 1 at the left when viewed from above with J1 at the top. Each ballast may be omitted separately for debugging. Keep R7 fitted. D5 may be lit with U1 disabled. D6 can stay lit during discharge or if the output is externally powered. Neither provides a power-good threshold.

![Top assembly](evidence/audit/board-3d-top.png)

## Purchased magnetics

Reuse **two TDK B66285G0050X187 N87 ELP22 halves** and two B66286A2000X000 clips. The fixture comparison preserves the exact core model, all four winding polygons, five T1 interlayer lands, three slots, six-layer stack, 44 × 94 mm outline and 35 × 85 mm mounting pattern. The 4:2 winding still has two primary layers in series and two secondary layers in parallel. Estimated Lm is 13.12 µH. Measure the assembled pair against the 11.0–14.6 µH acceptance window. [Core installation and inspection](manufacturing/CORE-ASSEMBLY.md)

## Electrical review

The [LT8302 datasheet](https://www.analog.com/media/en/technical-documentation/data-sheets/lt8302-8302-3.pdf) gives the divider behavior and minimum-load estimate. This build uses the I-grade threshold limits. The sizing worksheet and charge-balanced cycle calculation both include D6 at 1 mA. D5 is a separate input load. R7 must provide the minimum load by itself.

| Estimated voltage | A10 | A11 |
|---|---:|---:|
| Nominal turn-on at U1 VIN | 15.73 V | 15.08 V |
| Nominal shutdown at U1 VIN | 13.94 V | 13.37 V |
| High turn-on at J1, initial tolerances | 17.55 V | 16.87 V |
| Same J1 calculation with opposing 100 K resistor drift | 17.84 V | 17.15 V |

Rising voltage at U1 is estimated by (Vfall + Vhys) × (1 + R1/R2) + Ihys × R1. The J1 screen adds a 1 V series-drop allowance, uses 1.250 V falling, **typical** 14 mV hysteresis, 2.7 µA and opposing 1% tolerances. The extra sensitivity uses 100 ppm/K on each resistor. These are scenarios. Measure startup, shutdown and restart over temperature, load and realistic source impedance.

[Indicator and UVLO data](evidence/audit/indicators-uvlo.json) · [Electrical worksheet](evidence/electrical-sizing.json) · [54 cycle-model scenarios](evidence/cycle-model.json) · [Clamp and snubber review](SNUBBER-REVIEW.md)

## Verification and release

[Validation scope](VALIDATION.md) · [Assembly review](manufacturing/PLACEMENT-REVIEW.md) · [Fabrication constraints](manufacturing/FABRICATION.md) · [KiStack workflow](KISTACK-AUDIT.md) · [Source A10](https://github.com/jonahsaunders/planar-studio/tree/552deade704d1364dca35fcd46548e169af528c3/examples/planar-flyback-5w)

Use the matching **A11** files together. The LED assembly angles are provisional. Stock, supplier acceptance, switching stress, ripple, temperature, actual magnetics and clip retention are open. No order or supplier submission has been made.

## Rebuild

With KiCad 10.0.6 on PATH, run the following from this folder in PowerShell using KiCad’s Python. The first command checks the saved native files and refreshes exports. The second regenerates the native files from the source tables and scripts, overwriting manual edits. Run it only in a separate working copy.

```powershell
$env:PATH = "C:\Program Files\KiCad\10.0\bin;" + $env:PATH
& 'C:\Program Files\KiCad\10.0\bin\python.exe' scripts/rebuild.py --render
& 'C:\Program Files\KiCad\10.0\bin\python.exe' scripts/rebuild.py --generate --render
```

The standalone build uses the saved winding artwork and offline A8–A10 test cases. The review PDF, written notes and package checksum list are snapshots of the delivered revision. Refresh those separately if the board changes.
