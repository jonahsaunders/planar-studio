# Rebuild in a disposable checkout

The scripts overwrite R3 output files in place. Run from examples/PlasmaBridge-R3 in a full checkout with sibling PlasmaBridge-R2, PA300ONE-S4 and plasmabridge-study folders. The engine is the repository's [Planar Studio source](https://github.com/jonahsaunders/planar-studio/tree/061f9702609be0f560750dc9caf98eb1c8011e76/web/js/engine). The checks used Node 24, Python 3 with NumPy, KiCad CLI 10.0.6 and KiCad's matching pcbnew Python bindings.

```sh
node source/coil.mjs ../../web/js/engine L1
python source/project.py
python source/separators.py
kicad-cli sch export bom --fields "Reference,Value,MPN,Core qty,Magnetic assembly,Ordering status" -o review/schematic.csv PlasmaBridge_R3.kicad_sch
kicad-cli pcb drc PlasmaBridge_R3.kicad_pcb -o review/drc.txt --severity-all --schematic-parity
kicad-cli sch erc PlasmaBridge_R3.kicad_sch -o review/erc.txt --severity-all
kicad-cli pcb drc L1/PB3_L1.kicad_pcb -o review/L1-drc.txt --severity-all
python source/cost.py
```

Run the following with the Python interpreter that can import KiCad 10's pcbnew module.

```sh
python source/verify.py
```

Then use the NumPy environment for the transfer replay. Its R2 reference must reproduce the prior trip flags, peak filter current, peak cycle power and final average within the saved precision.

```sh
python source/envelope.py
```

The price generator is offline. It checks the six core references against the exported schematic and the conventional part groups against the placement list. It does not refresh stock or contact suppliers. The R2 assembly records retained for conventional parts are estimates and remain on hold.

## Regenerate views

The views use the standard KiCad 3D libraries and the project-local models. A renderer or graphics driver change may affect pixel values.

```sh
kicad-cli pcb render --rotate '-36,0,-21' --quality high --use-board-stackup-colors --width 1750 --height 1520 --zoom .76 -o review/assembly.png PlasmaBridge_R3.kicad_pcb
kicad-cli pcb render --rotate '-53,0,-26' --pivot '14.3,1.8,2.8' --zoom 3.6 --quality high --use-board-stackup-colors --width 1100 --height 1000 -o review/L1-stack.png PlasmaBridge_R3.kicad_pcb
kicad-cli pcb render --side top --quality high --use-board-stackup-colors --width 1800 --height 1740 --zoom .97 -o review/top.png PlasmaBridge_R3.kicad_pcb
kicad-cli pcb render --side bottom --quality basic --use-board-stackup-colors --width 1232 --height 1180 --zoom .97 -o review/bottom.png PlasmaBridge_R3.kicad_pcb
kicad-cli pcb render --side top --quality high --use-board-stackup-colors --width 810 --height 1000 --zoom .92 -o review/L1-face.png L1/PB3_L1.kicad_pcb
```

The SHA256SUMS.txt manifest covers the original review package. Rerunning the tools can change file hashes, including report timestamps.

[Main review](../README.md) · [KiStack notice](KiStack-MIT.txt)
