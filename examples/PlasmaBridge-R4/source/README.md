# R4 reproduction

The review project includes the KiCad schematics, symbols, board and footprints with project-local models. Use KiCad 10 with its standard model libraries. The Renco model is the only output choke.

To regenerate the CAD and checks, use a disposable copy of this repository with examples/PlasmaBridge-R3 and examples/PA300ONE-S4 alongside this directory. The cost reports also read the adjacent PlasmaBridge-R2 and plasmabridge-study folders. The scripts overwrite R4 outputs. Run these commands from examples/PlasmaBridge-R4 using Python 3 and KiCad CLI 10.0.6.

```sh
python source/project.py
python source/models.py
kicad-cli sch export bom --fields "Reference,Value,MPN,Core qty,Magnetic assembly,Ordering status" -o review/schematic.csv PlasmaBridge_R4.kicad_sch
kicad-cli pcb drc PlasmaBridge_R4.kicad_pcb -o review/drc-saved.txt --severity-all --schematic-parity
kicad-cli pcb drc PlasmaBridge_R4.kicad_pcb -o review/drc.txt --severity-all --schematic-parity --refill-zones
kicad-cli sch erc PlasmaBridge_R4.kicad_sch -o review/erc.txt --severity-all
python source/cost.py
python source/budget.py
```

Run `python source/verify.py` using the KiCad Python interpreter with pcbnew after the native export and before the cost checks above. The budget check compares the price ledger, BOM quantities, supplier minimums and fee subtotals with both READMEs. Use `python source/budget.py --write` in a full checkout to refresh the marked sections, then run the check again. The ZIP contains the review outputs. Regeneration needs the full repository.

Run `python source/envelope.py` followed by `python source/bank_check.py` with NumPy installed. The transfer replay checks R2 against all 648 inherited reference cases before changing L1 and using the R3 nominal T2 factor. It does not operate hardware. Prices and availability are offline snapshots.

The nominal magnetic envelopes use millimetres with the KiCad VRML scale. The Renco model represents the maximum body dimensions and approximate leads. Its axial opening is illustrative.

```sh
kicad-cli pcb render --rotate '-36,0,-21' --zoom .76 --width 1580 --height 1420 --quality high --use-board-stackup-colors -o review/assembly.png PlasmaBridge_R4.kicad_pcb
kicad-cli pcb render --rotate '-50,0,-28' --pivot '14.3,1.8,2.4' --zoom 3.7 --width 950 --height 860 --quality high --use-board-stackup-colors -o review/Renco.png PlasmaBridge_R4.kicad_pcb
```

For this branch, follow the [saved Backplane review](../BACKPLANE.md) after regenerating the baseline. The new checks run directly against the R4 folder. The distribution hashes in [SHA256SUMS.txt](../SHA256SUMS.txt) cover the review package except the manifest itself.

[Main review](../README.md) · [KiStack notice](KiStack-MIT.txt)

To package a verified branch, stage the intended example files and run `python3 -B source/package_review.py ../PlasmaBridge-R4-Backplane-HOLD.zip` from this folder with a new ZIP path. The packager reads the working contents of tracked files, updates the local SHA256 manifest and leaves the original sibling ZIP alone. Verify the extracted tree with `sha256sum -c SHA256SUMS.txt` from the extracted project folder.
