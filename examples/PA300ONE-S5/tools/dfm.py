import os, pathlib, re
import pcbnew as k

def silk(fp):
    for g in fp.GraphicalItems():
        if g.GetLayer()==k.F_SilkS and isinstance(g,k.PCB_SHAPE) and g.GetWidth()<150000:g.SetWidth(150000)

def fabrication(b,fs,root):
    lib=pathlib.Path(os.environ.get('KICAD10_FOOTPRINT_DIR','C:/Program Files/KiCad/10.0/share/kicad/footprints'))
    table=root/'fp-lib-table';config=table.read_text()
    names=set()
    for f in fs.values():
        name=f.GetFPIDAsString()
        if not name or ':' not in name:continue
        key,part=name.split(':')
        if key in ('PA','CTRL','DFM4','Shot','Service','Aux'):continue
        names.add(name);silk(f)
    for name in sorted(names):
        key,part=name.split(':')
        folder=root/(key+'.pretty');folder.mkdir(exist_ok=True)
        infile=(folder if key=='Guard' else lib/folder.name)/(part+'.kicad_mod')
        text=infile.read_text(encoding='utf8')
        def adjust(m):
            s=m.group()
            return s.replace('(width 0.12)','(width 0.15)') if '(layer "F.SilkS")' in s else s
        text=re.sub(r'(?ms)^\s*\(fp_(?:line|poly|rect|arc|circle)\b.*?\(layer "[^"]+"\)',adjust,text)
        (folder/infile.name).write_text(text,encoding='utf8')
        config=config.replace('${KICAD10_FOOTPRINT_DIR}/'+folder.name,'${KIPRJMOD}/'+folder.name)
    table.write_text(config)
