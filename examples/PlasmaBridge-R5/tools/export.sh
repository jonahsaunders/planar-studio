#!/bin/bash
# JLCPCB files: gerbers, drills, BOM, placement
set -e
cd "$(dirname "$0")/.."; N=PlasmaBridge_R5; O=production; rm -rf $O; mkdir -p $O/gerber
kicad-cli pcb export gerbers --no-protel-ext=false -l F.Cu,In1.Cu,In2.Cu,In3.Cu,In4.Cu,B.Cu,F.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts --subtract-soldermask --no-x2 -o $O/gerber/ $N.kicad_pcb >/dev/null 2>&1 || \
kicad-cli pcb export gerbers -l F.Cu,In1.Cu,In2.Cu,In3.Cu,In4.Cu,B.Cu,F.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts --subtract-soldermask -o $O/gerber/ $N.kicad_pcb >/dev/null
kicad-cli pcb export drill --format excellon --excellon-separate-th --excellon-units mm -o $O/gerber/ $N.kicad_pcb >/dev/null
kicad-cli pcb export pos --format csv --units mm --side both --exclude-dnp -o /tmp/pos.csv $N.kicad_pcb >/dev/null
python3 tools/bom.py /tmp/pos.csv $O
(cd $O/gerber && python3 -c "import zipfile,glob;z=zipfile.ZipFile('../PlasmaBridge_R5-gerbers.zip','w',zipfile.ZIP_DEFLATED);[z.write(f) for f in sorted(glob.glob('*')) if not f.endswith('.gbrjob')]")
ls $O $O/gerber
