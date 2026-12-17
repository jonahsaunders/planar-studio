"""Build or check the portable KiCad 10 viewer copy of the inhibited R4M board."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

import pcbnew
from parts import ROOT, DNP, require, rows

PROJECT = ROOT / 'R4M'
REVIEW = PROJECT / 'review'
NAME = 'PlasmaBridge-R4M-3D-HOLD'
ARCHIVE = REVIEW / (NAME + '.zip')
BOARD = NAME + '.kicad_pcb'
LOCAL = '${KIPRJMOD}/'
STOCK = '${KICAD10_3DMODEL_DIR}/'

GUIDE = """PlasmaBridge R4M | Engineering hold | 3D inspection only

Extract this entire ZIP. Open PlasmaBridge-R4M-3D-HOLD.kicad_pcb in KiCad 10
PCB Editor and press Alt+3. Keep the models and kicad folders beside the PCB.
Use the default variant and leave do-not-populate components hidden.

Do not order, fabricate, assemble, connect, program or energize this board.
These models show nominal envelopes. They do not establish mechanical fit.
The original project and review records are in examples/PlasmaBridge-R4/R4M
at https://github.com/jonahsaunders/planar-studio

Project models are copied from PlasmaBridge-R4 and R4M. The kicad folder
contains unmodified KiCad library models, credits and license (CC BY-SA 4.0
with the KiCad exception). Source for the published copy:
https://gitlab.com/kicad/libraries/kicad-packages3D/-/tree/10.0.6
"""


def viewer_copy(work):
    board = pcbnew.LoadBoard(str(PROJECT / 'PlasmaBridge_R4M.kicad_pcb'))
    files = {}
    for fp in board.GetFootprints():
        models = fp.Models()
        # The stock wire-pad footprints point to nonexistent wire bodies.
        # Keep the bare lands, including their copper, drills and silkscreen.
        if len(models) == 1 and models[0].m_Filename.startswith(STOCK + 'Connector_Wire.3dshapes/SolderWire-'):
            models.clear()
        # Iteration yields copies in pcbnew 10. Indexing edits the actual board.
        for index in range(len(models)):
            model = models[index]
            path = model.m_Filename
            if path.startswith(LOCAL):
                src = (PROJECT / path[len(LOCAL):]).resolve()
                require(src.is_relative_to(ROOT), path)
                target = 'models/' + src.name
            else:
                require(path.startswith(STOCK), path)
                src = Path(path[len(STOCK):])
                require(not src.is_absolute() and '..' not in src.parts, path)
                target = 'kicad/' + src.as_posix()
            require(target not in files or files[target] == src, 'Model name collision: ' + target)
            files[target] = src
            model.m_Filename = LOCAL + target

    require(pcbnew.SaveBoard(str(work / BOARD), board, True), 'Cannot save viewer copy')
    saved = pcbnew.LoadBoard(str(work / BOARD))
    paths = {m.m_Filename for fp in saved.GetFootprints() for m in fp.Models()}
    require(paths == {LOCAL + name for name in files}, 'Viewer still needs external models')
    visible = {fp.GetReference() for fp in saved.GetFootprints()
               if not fp.IsDNP() and any(m.m_Show for m in fp.Models())}
    active = {ref for row in rows(REVIEW / 'R4M-partfinder-HOLD.csv')
              for ref in row['Reference'].split(',')}
    require(len(active) == 338 and active <= visible, f'Missing models: {sorted(active - visible)}')
    require({f.GetReference() for f in saved.GetFootprints() if f.IsDNP()} == DNP, 'Inhibits changed')
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', type=Path, metavar='KICAD_PACKAGES3D',
                        help='rebuild from a KiCad 10 library checkout including credits')
    library = parser.parse_args().write
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        models = viewer_copy(work)
        files = {BOARD: (work / BOARD).read_bytes(), 'README.txt': GUIDE.encode()}
        for target, src in models.items():
            if src.is_absolute():
                files[target] = src.read_bytes()
            elif library:
                files[target] = (library / src).read_bytes()
                credits = src.parent / 'CREDITS.md'
                if (library / credits).is_file():
                    files['kicad/' + credits.as_posix()] = (library / credits).read_bytes()
        if library:
            files['LICENSE'] = (ROOT.parents[1] / 'LICENSE').read_bytes()
            for name in ('LICENSE.md', 'CREDITS.md'):
                files['kicad/' + name] = (library / name).read_bytes()
            with ZipFile(work / ARCHIVE.name, 'w') as z:
                for path, data in sorted(files.items()):
                    info = ZipInfo(NAME + '/' + path, date_time=(2026, 12, 17, 0, 0, 0))
                    info.external_attr = 0o100644 << 16
                    z.writestr(info, data, compress_type=ZIP_DEFLATED, compresslevel=9)

        with ZipFile(work / ARCHIVE.name if library else ARCHIVE) as z:
            require(z.testzip() is None, 'Corrupt viewer archive')
            for path, data in files.items():
                require(z.read(NAME + '/' + path) == data, 'Stale viewer file: ' + path)
            for path in models:
                data = z.read(NAME + '/' + path)
                header = b'#VRML' if path.endswith('.wrl') else b'ISO-10303-21;'
                require(data.startswith(header), 'Invalid model: ' + path)
        if library:
            ARCHIVE.write_bytes((work / ARCHIVE.name).read_bytes())
    print(f'{len(models)} local model files cover all 338 active R4M positions. Engineering hold.')


if __name__ == '__main__':
    main()
