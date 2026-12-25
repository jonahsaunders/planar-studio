"""Build the Haptic Dial download, retaining the relative STEP paths and manifests."""
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED

root=Path(__file__).resolve().parents[1]
def package(target):
    base=root.name+'/'
    omit={'build','__pycache__','org.kicad.kicad','.git'}
    with ZipFile(target,'w',ZIP_DEFLATED,compresslevel=9) as z:
        for file in sorted(root.rglob('*')):
            if not file.is_file():continue
            rel=file.relative_to(root)
            if omit.intersection(rel.parts) or any(x.endswith('-backups') for x in rel.parts):continue
            if file.suffix in {'.lck','.kicad_prl','.kicad_pcb-bak','.kicad_sch-bak','.pyc'} or file.name.startswith('~'):continue
            z.write(file,base+rel.as_posix())
    with ZipFile(target) as z:
        assert z.testzip() is None
        for f in ['.backplane.json','stator/.backplane.json',
                  'mechanical/HapticDial.step','mechanical/HapticDial.glb','order/Stator-Gerbers.zip',
                  'order/JLC-BOM.csv','order/JLC-LDC5071-BOM.csv','order/JLC-CPL.csv','order/Stator-BOM.csv','order/Stator-CPL.csv','stator/Stator.kicad_pcb','Encoder.planar.json','review/Encoder.png']:
            assert z.read(base+f)==(root/f).read_bytes()
        print(target.name,len(z.namelist()),'files',target.stat().st_size,'bytes')
if __name__=='__main__':package(root.parent/'Haptic-Dial-Planar-C.zip')
