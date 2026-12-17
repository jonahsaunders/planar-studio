"""Create a reproducible HOLD archive of the tracked R4 example in a checkout."""
from hashlib import sha256
from pathlib import Path
import argparse
import subprocess
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

from parts import ROOT, require


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path,help='new ZIP path outside the R4 folder')
    args = parser.parse_args()
    out = args.output.resolve()
    require(not out.is_relative_to(ROOT) and not out.exists() and out.suffix=='.zip',
            'Choose a new .zip path outside the project')
    tracked = subprocess.check_output(['git','ls-files','-z','--','.'],cwd=ROOT)
    names = sorted(n.decode() for n in tracked.split(b'\0') if n and n!=b'SHA256SUMS.txt')
    require({'review/backplane/index.html','.backplane.json','PlasmaBridge_R4.kicad_pcb',
             'PlasmaBridge_R4.kicad_sch','BACKPLANE.md'}<=set(names), 'Stage the R4 files first')
    files = {}
    for name in names:
        path = ROOT/name
        require(path.resolve().is_relative_to(ROOT) and not path.is_symlink(),name)
        files[name] = path.read_bytes()
    manifest = ''.join(f'{sha256(value).hexdigest()}  {name}\n' for name,value in files.items())
    files['SHA256SUMS.txt'] = manifest.encode()
    with ZipFile(out,'x') as archive:
        for name,value in files.items():
            info = ZipInfo(f'{ROOT.name}/{name}',date_time=(2026,12,17,0,0,0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info,value,compress_type=ZIP_DEFLATED,compresslevel=9)
    (ROOT/'SHA256SUMS.txt').write_bytes(manifest.encode())
    print(f'{len(files)} files in {out.name}')


if __name__=='__main__':
    main()
