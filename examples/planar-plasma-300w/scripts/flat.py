"""Texture for the assembly illustration. Render flat PCB surfaces with KiCad."""
from pathlib import Path
import re,tempfile,subprocess,os
from PIL import Image
os.chdir(Path(__file__).resolve().parents[1])
s=Path('design/PA300/PA300.kicad_pcb').read_text()
s,count=re.subn(r'\(model "[^"]+"\s*\(offset.*?\(rotate\s*\(xyz 0 0 0\)\s*\)\s*\)','',s,flags=re.S)
assert count==58
with tempfile.TemporaryDirectory(dir='mechanical') as d:
 p=Path(d)/'flat.kicad_pcb';p.write_text(s);out=p.with_suffix('.png')
 subprocess.run(['kicad-cli','pcb','render','--width','4200','--height','1500','--background','transparent','--quality','basic','--zoom','2.68','-o',str(out),str(p)],check=True)
 im=Image.open(out).convert('RGBA')
 im=im.crop(im.getbbox())
 assert abs(im.width/im.height-484/160)<.01
 im.save('documents/PA300-top.png')
