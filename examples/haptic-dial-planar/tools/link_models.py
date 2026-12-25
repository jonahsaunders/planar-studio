"""Associate the local models without adding anything to order files."""
import re
from pathlib import Path
from parts import uid

MODULES=('Mount','Knob','UpperRotor','LowerRotor','Spindle')

def link_models(project,src):
    if '"Dial:Assembly"' in src:return src
    # Datum is the middle of the 1.60 mm stator. KiCad uses the top face.
    body='  (attr board_only exclude_from_pos_files exclude_from_bom)\n'
    for module in MODULES:
        body+='  (model "${KIPRJMOD}/../mechanical/modules/'+module+'.step"\n    (offset (xyz 0 0 -0.8)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))\n'
    Path('stator/Dial.pretty/Assembly.kicad_mod').write_text(
        '(footprint "Assembly" (version 20240108) (generator "pcbnew") (layer "F.Cu")\n'+body+')\n')
    instance='\t(footprint "Dial:Assembly" (layer "F.Cu") (uuid "'+uid('dial-assembly')+'") (at 100 100)\n'
    for prop,value in [('Reference','MECH1'),('Value','Haptic Dial C')]:
        instance+=f'  (property "{prop}" "{value}" (at 0 0) (layer "F.Fab") (hide yes) (uuid "{uid(prop)}") (effects (font (size 1 1) (thickness 0.15))))\n'
    i=src.index('\t(footprint ')
    return src[:i]+instance+body+'\t)\n'+src[i:]

if __name__=='__main__':
    for project in ('Stator',):
        pcb=Path(project.lower())/(project+'.kicad_pcb')
        pcb.write_text(link_models(project,pcb.read_text()))
