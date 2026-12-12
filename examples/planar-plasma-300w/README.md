# PA300 B2 • four-layer planar plasma supply

**Unbuilt high-voltage example. Engineering hold. Do not fabricate or energize.** The 300 W continuous rating is a design target. Source-fed ringing exceeded the proposed diode rating in simulation. A separate model also found possible gate-driver dropout and electrode overvoltage.

[Validation and open faults](VALIDATION.md) · [11-page review](documents/PA300-B2-review.pdf) · [Schematic](documents/PA300-schematic.pdf) · [KiCad 10 project](design/PA300/PA300.kicad_pro) · [Assembly STEP](mechanical/PA300-B2.step)

![PA300 B2 with split plated edges, EELP 102 core and custom output choke](documents/PA300-assembly.jpg)

## What the example demonstrates

An isolated full bridge drives a 4:14 printed transformer at 130 kHz. Both primary sections and both secondary sections are etched directly onto the 484 × 160 mm board. A SiC bridge, freewheel diode, series choke and output transient suppressor follow the transformer. The protected 115–125 V DC supply, supervised controller, independent protection, cooling, housing and insulated two-electrode ignition head remain external.

The example calls the [Planar Studio magnetic model](analysis/transformer.mjs) on the [routed centerlines](analysis/winding.json). The PCB is a custom KiCad layout. The engine uses a common trace-spacing parameter for an approximation of this unequal-pitch design. A separate calculation checks the actual interlayer overlap. Treat the model estimates as comparisons until a measured transformer is available.

![Four etched sections in board coordinates](documents/windings.png)

The two intentional copper links in T1 are winding transitions. Replacing them with jumpers or letting an autorouter shorten the printed paths would change the circuit. Keep J7 empty. The 6 kV ignition pulse belongs at the remote head and must be contained there. Both output leads can carry hazardous impulses.

## Inspect and reproduce

1. Read [engineering assumptions](documents/engineering.md), [sources](documents/sources.md) and the [supplier review](manufacturing/README.md). The files have no spaceflight or electrical safety qualification.
2. Open the KiCad project with its local libraries and models together. The [model map](checks/models.csv) accounts for all 62 footprints. The STEP model omits copper detail, solder, mounting restraints, complete cabling and cooling equipment. It uses approximate envelopes and simplified leads.
3. Run the commands below from a copy of this directory. Use Python 3 with NumPy, SciPy, Matplotlib, Pillow and CadQuery, Node 24, KiCad CLI 10.0.8 and a Python interpreter with the matching pcbnew bindings. The supplied scripts overwrite outputs. Check the manifest before regenerating anything. On Windows extract with LF preserved for byte comparisons.

```sh
sha256sum --quiet -c MANIFEST.sha256
sh scripts/simulate-all.sh
python scripts/export.py
/usr/bin/python3 scripts/inventory.py
/usr/bin/python3 scripts/geometry.py
python scripts/artwork.py
python scripts/fab.py
kicad-cli pcb export step --force --drill-origin --cut-vias-in-body -o mechanical/PA300-B2.step design/PA300/PA300.kicad_pcb
python scripts/assembly.py
python scripts/regress.py
```

To regenerate the 17 component STEP files first, run `python scripts/models.py`. To render the assembled board, run `python scripts/flat.py`, `python scripts/assembly.py --stl` and `blender -b -P scripts/illustrate.py` after the STEP export. PA_FONT may point to a bold TrueType font. The renderer creates a PNG with cosmetic markings and illustrative edge finish. The supplied JPEG is a compressed preview. The report describes this revision only.

The [KiStack converter](scripts/convert_position.py) and the extracted Planar Studio modules retain their included licenses. See [source and library credits](documents/sources.md).
