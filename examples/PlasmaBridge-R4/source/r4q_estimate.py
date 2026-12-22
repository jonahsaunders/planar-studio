"""Export only the provisional five-converter request. No artwork or placement program."""
import argparse
from pathlib import Path
import json
from c01 import archive_request, digest, PCB, MFG, Q
from parts import require, rows, ROOT

DATA=Q/'review'
ALLOWED=('vendor-response','R4Q-partfinder-HOLD','priority-queries','factory-review',
         'profile','drills','selective-fill','fine-pitch','mask-limit')


def request(output):
    summary=json.loads((DATA/'summary.json').read_text())
    require(digest(PCB)==summary['sha256'][PCB.name],'Changed R4Q revision')
    materials=rows(DATA/'R4Q-partfinder-HOLD.csv')
    inquiry=rows(DATA/'vendor-response.csv')
    require(len(inquiry)==113 and len(materials)==102 and sum(int(r['Need_five']) for r in materials)==1735,
            'Refresh estimate scope')
    for part,line in zip(materials,inquiry):
        require(line['ID']=='Q-'+part['Reference'].split(',')[0] and part['MPN'] in line['Description']
                and line['Need']==part['Need_five'] and line['Status']=='HOLD','Scope drift '+line['ID'])
    require(not any(r['Quote_ID'] or r['Supplier'] or r['Unit_USD'] for r in inquiry),'Internal pricing in template')
    files={name+'.csv':(DATA/(name+'.csv')).read_bytes() for name in ALLOWED}
    files['REQUEST.txt']=(MFG/'BUDGET-REQUEST.txt').read_bytes()
    files['LICENSE.txt']=(ROOT/'LICENSE').read_bytes()
    files['REVISION.txt']=('Unreleased R4Q baseline\nPCB SHA256 '+digest(PCB)+'\n').encode()
    archive_request(files,output)
    print('Five-converter cost inquiry only',len(files),'files',output.name)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('output',type=Path)
    request(cli.parse_args().output.resolve())
