"""Offline follow-up gates. A correct build can still be on engineering hold."""
from pathlib import Path
from collections import Counter
import csv,json,hashlib,zipfile
root=Path(__file__).resolve().parents[1]
rv=root/'review'
def js(path):return json.loads(path.read_text())
def rows(path):
    with path.open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def main():
    reg=js(rv/'regression.json')
    p=root/'PA300ONE_S4.kicad_pcb'
    assert reg['sha256'][p.name]==js(rv/'routing.json')['S4']['pcb_sha256']==hashlib.sha256(p.read_bytes()).hexdigest()
    assert js(rv/'checks.json')['pin_changes']=={'unchanged':829,'removed module':18,'new flyback':149}
    assert reg['injected_faults_rejected']==15
    assert 'Errors 0  Warnings 0' in (rv/'erc.rpt').read_text()
    drc=(rv/'drc.rpt').read_text()
    assert all('Found 0 '+w in drc for w in ['DRC violations','unconnected pads','Footprint errors'])
    assert all('Ignored checks' in (rv/r).read_text() and '- None' in (rv/r).read_text() for r in ['erc.rpt','drc.rpt'])
    assert 'PA300ONE_S2' not in p.with_suffix('.kicad_pro').read_text()
    assert all('WIRH' not in f.read_text(encoding='utf8') for f in [p,p.with_suffix('.kicad_sch'),root/'additions.json'])
    assert js(root/'control'/'controller.json')['fault_cases']==108
    assert Counter(r['Board'] for r in rows(rv/'cost-ledger.csv'))=={'S2':309,'S4':363}
    assert all(len(rows(root/'simulation'/(f+'.csv')))==n for f,n in [('coupled',576),('ramp',480),('ramp-full-start',480),('ramp-zero-start',480),('vi-map',104),('thermal',108),('aux-corners',384)])
    for item in ['top.jpg','bottom.jpg','angle.jpg','schematic.pdf','results.png','returns.png','layers/stack.png']:
        assert (rv/item).stat().st_size>10000
    assert len(list((rv/'layers').glob('L*.png')))==4
    with zipfile.ZipFile(rv/'CAM-HOLD.zip') as z:assert z.testzip() is None
    assert js(rv/'cost.json')['quote']==False
    winding=js(rv/'winding-cam.json')
    assert winding['matched']==630 and winding['archive_sha256']==reg['sha256']['CAM-HOLD.zip']
    for artifact in ['CAM-HOLD.zip','BOM-HOLD.csv','CPL-HOLD.csv']:
        assert reg['sha256'][artifact]==hashlib.sha256((rv/artifact).read_bytes()).hexdigest()
    assert reg['sha256']['PA300ONE_S4.kicad_sch']==hashlib.sha256(p.with_suffix('.kicad_sch').read_bytes()).hexdigest()
    planes=js(rv/'planecheck.json')['S4']
    assert planes['sha256']==reg['sha256'][p.name] and not planes['intersecting_segments'] and not planes['within_local_clearance_pairs']
    coils=js(root/'magnetics/planars.json')
    for name,turns in {'T321':(16,1,4),'T341':(16,3,4),'T361':(18,3,4)}.items():
        assert tuple(-coils[name][a]['signed_turns'] for a in 'PSA')==turns
        assert coils[name]['S']['parallel_paths']==(2 if name=='T321' else 1)
    assert (rv/'layers/planars.png').stat().st_size>10000
    print('CAD and evidence reconciled. HOLD. Coverage target met:',reg['coverage_target_met'])
if __name__=='__main__':main()
