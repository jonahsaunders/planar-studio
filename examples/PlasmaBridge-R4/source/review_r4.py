"""Refresh or verify the saved, inhibited Backplane review. Never writes to KiCad files."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

import energy
import guard
import inspect_r4
import parts
from parts import ROOT, require, rows

DEST = ROOT / 'review/backplane'
SOURCE = ROOT / 'source'
REPORTS = {'erc.json','drc.json','drc-refill.json'}


def render(out, summary):
    data = dict(summary=summary, stock=json.loads((out/'stock.json').read_text()))
    for name in ['cycles','corners','convergence','contacts','guard','unresolved']:
        data[name] = rows(out/(name+'.csv'))
    data['placement'] = [[r['Reference'],r['Value'],r['Process'],float(r['X mm']),round(370-float(r['Y mm']),5)]
                         for r in rows(ROOT/'BOM/Renco-population.csv') if r['Process'] in
                         ('SMT','DNP','Magnetic subassembly','Finished choke')]
    # Keep narrative and example rows in sync with the fixed R4 design.
    bank, logic = summary['bank'], summary['logic']
    require(bank['groups'] == [
        dict(bank='high', rows=324, driven=112, stored=108, driven_only=4, peak_W=700.39653),
        dict(bank='low', rows=324, driven=0, stored=0, driven_only=0, peak_W=152.5308)] and
        bank['worst_row']==4 and bank['changed_rows']==[75,78,81,237,240,243] and
        bank['marginal_W']==300.256989 and bank['driven_only']==[2,5,164,167],
        'Bank results changed. Review the R4 narrative and tests before refreshing it.')
    require(logic == dict(ideal_transitions=2048, fault_pairs=77, residual_high=32,
                          both_high=18, single_high=14), 'Logic matrix changed')
    require(summary['assembly']['smd_only_omissions']==['U4'] and
            [summary['board'][k] for k in ('opens','shorts','already_common')]==[30,55,5],
            'Placement filter or connector matrix changed. Check the report text.')
    text = (SOURCE/'review.html.in').read_text(encoding='utf-8')
    require(text.count('/*DATA*/') == 1, 'Template data slot')
    payload = json.dumps(data,ensure_ascii=False,separators=(',',':'),allow_nan=False)
    (out/'index.html').write_bytes(text.replace('/*DATA*/',payload.replace('<',r'\u003c')).encode())


def digest(paths):
    return {str(p.relative_to(ROOT)):sha256(p.read_bytes()).hexdigest() for p in sorted(paths)}


def review(work, out):
    cfg = inspect_r4.project()
    inputs = [ROOT/cfg[key] for key in ('project','pcb','schematic')]
    inputs.extend([ROOT/'.backplane.json', (ROOT/cfg['pcb']).with_suffix('.kicad_dru'),
                   ROOT/'review/bank-comparison.csv', ROOT/'review/passive-check.csv',
                   ROOT/'review/checks.json', SOURCE/'stock-2026-12-17.csv'])
    inputs.extend((ROOT/'BOM').glob('*.csv'))
    before = digest(inputs)
    pop = parts.population()
    parts.export(out,pop)
    subprocess.run(['node',str(SOURCE/'stock.mjs'),str(out)],check=True)
    inspect_r4.native(cfg,work,out)
    assembly = inspect_r4.placements(pop,work)
    board, nets = inspect_r4.check_cad(cfg,pop,work,out)
    logic = guard.screen(nets,pop,out)
    bank = energy.analyze(nets,pop,out)
    stock = json.loads((out/'stock.json').read_text())
    summary = dict(status='ENGINEERING HOLD',inputs=before,board=board,assembly=assembly,
                   logic=logic,bank=bank,stock={k:v for k,v in stock.items() if k!='lines'})
    require(before==digest(inputs), 'Inputs changed during review')
    (out/'summary.json').write_bytes((json.dumps(summary,indent=2,allow_nan=False)+'\n').encode())
    render(out,summary)
    print(f"Checked {assembly['checked']} top placements, {board['port_pins']} contacts, "
          f"{logic['ideal_transitions']} logic transitions and {bank['corners']} × 648 passive cases.")
    print('ENGINEERING HOLD. No order, fabrication, assembly, programming or energization.')


def compare(out, dest):
    for path in out.iterdir():
        saved = dest/path.name
        require(saved.is_file(), f'Missing {saved}')
        if path.name in REPORTS:
            # KiCad adds a wall-clock date and patch version on every invocation.
            def stable(p):
                r = json.loads(p.read_text())
                return {k:v for k,v in r.items() if k not in ('date','kicad_version','$schema')}
            require(stable(path)==stable(saved), f'Changed KiCad results in {saved}')
        else:
            require(path.read_bytes()==saved.read_bytes(),f'Stale report {saved}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write',action='store_true',help='refresh review/backplane after all checks')
    args = parser.parse_args()
    with TemporaryDirectory() as folder:
        work = Path(folder)
        out = work/'review'
        out.mkdir()
        review(work,out)
        if args.write:
            DEST.mkdir(parents=True,exist_ok=True)
            for path in out.iterdir():
                shutil.copyfile(path,DEST/path.name)
        else:
            compare(out,DEST)


if __name__ == '__main__':
    main()
