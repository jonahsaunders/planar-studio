# R4 reproduction

The review project includes the KiCad schematics, symbols, board and footprints with project-local models. Use KiCad 10 with its standard model libraries. The board opens with the hand winding visible. The Renco model is present but hidden. Select only one model at a time.

To regenerate the CAD and checks, use a disposable copy of this repository with examples/PlasmaBridge-R3 and examples/PA300ONE-S4 alongside this directory. The scripts overwrite R4 outputs. Run these commands from examples/PlasmaBridge-R4 using Python 3 and KiCad CLI 10.0.6.

```sh
python source/project.py
python source/models.py
kicad-cli sch export bom --fields "Reference,Value,MPN,Core qty,Magnetic assembly,Ordering status" -o review/schematic.csv PlasmaBridge_R4.kicad_sch
kicad-cli pcb drc PlasmaBridge_R4.kicad_pcb -o review/drc-saved.txt --severity-all --schematic-parity
kicad-cli pcb drc PlasmaBridge_R4.kicad_pcb -o review/drc.txt --severity-all --schematic-parity --refill-zones
kicad-cli sch erc PlasmaBridge_R4.kicad_sch -o review/erc.txt --severity-all
python source/cost.py
```

Run `python source/verify.py` using the KiCad Python interpreter with pcbnew. Next run `python source/envelope.py` with NumPy available. The transfer replay checks R2 against all 648 inherited reference cases before changing L1 and using the R3 nominal T2 factor. It does not operate hardware. Prices and availability are offline snapshots.

The nominal magnetic envelopes use millimetres with the KiCad VRML scale. The wire rings illustrate layer count and direction of the winding axis. Use the winding record for the continuous wire path. The Renco model represents the maximum body dimensions and approximate leads. Its axial opening is illustrative.

```sh
kicad-cli pcb render --rotate '-36,0,-21' --zoom .76 --width 1580 --height 1420 --quality high --use-board-stackup-colors -o review/assembly.png PlasmaBridge_R4.kicad_pcb
kicad-cli pcb render --rotate '-50,0,-28' --pivot '14.3,1.8,2.4' --zoom 3.7 --width 950 --height 860 --quality high --use-board-stackup-colors -o review/hand.png PlasmaBridge_R4.kicad_pcb
```

For the alternate view, switch L1 model visibility in a temporary board copy in the same folder and use the second render command with that copy and review/Renco.png as the output. The original distribution hashes are in SHA256SUMS.txt.

[Main review](../README.md) · [KiStack notice](KiStack-MIT.txt)
