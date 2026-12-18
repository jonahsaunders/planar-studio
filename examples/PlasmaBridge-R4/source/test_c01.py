"""Check separation of quote packs, physical evidence and cost scope."""
from datetime import date
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import csv
import io
import json
import unittest
from zipfile import ZipFile

from c01 import MFG, DEST, Q, BASE, audit, package
from parts import rows
from quote_check import evaluate
from r4q_estimate import request


class Coupon(unittest.TestCase):
    def test_packages(self):
        import shutil
        with TemporaryDirectory() as temp:
            work=Path(temp)
            folder=work/'manufacturing'/'C01'
            folder.mkdir(parents=True)
            for src in [DEST/(BASE+'.kicad_pcb'),DEST/(BASE+'.kicad_pro'),DEST/'fp-lib-table']:
                shutil.copyfile(src,folder/src.name)
            for lib in ('PA.pretty','DFM4.pretty','CTRL.pretty','R4Q'):
                (work/lib).symlink_to(Q.parent/lib,target_is_directory=True)
            audit(folder,work)
            package(work/'proof.zip',folder,work/'CAM')
            request(work/'estimate.zip')
            for fn in ('proof.zip','estimate.zip'):
                with ZipFile(work/fn) as z:
                    files=set(z.namelist())
                    hashed=set()
                    for line in z.read('SHA256SUMS.txt').decode().splitlines():
                        h,n=line.split('  ',1)
                        self.assertEqual(sha256(z.read(n)).hexdigest(),h)
                        hashed.add(n)
                    self.assertEqual(hashed|{'SHA256SUMS.txt'},files)
                    self.assertTrue(all(not n.endswith(('.kicad_pcb','.bin','.uf2','.hex')) for n in files))
                    if fn=='estimate.zip':
                        self.assertTrue(all(n.endswith(('.txt','.csv')) for n in files))
                        self.assertEqual(len(list(csv.DictReader(io.StringIO(z.read('vendor-response.csv').decode())))),113)
                    else:
                        self.assertNotIn(b'%%ART%%',z.read('drawing.html'))
                        self.assertEqual(sum(n.endswith('.gbr') for n in files),11)
                        self.assertTrue(all(n.startswith('C01/CAM/'+BASE+'-') for n in files if '/CAM/' in n))
                        self.assertEqual(z.read('C01/checks.json'),(DEST/'checks.json').read_bytes())
                        self.assertEqual(z.read('C01/CPL.csv'),(DEST/'CPL.csv').read_bytes())
                        self.assertEqual(z.read('C01/BOM.csv'),(DEST/'BOM.csv').read_bytes())
                        self.assertNotIn('vendor-response.csv',files)

    def test_quotation(self):
        for form,n in ((MFG/'supplier/pricing.csv',7),(Q/'review/vendor-response.csv',113)):
            data=rows(form)
            when=date(2026,12,17)
            self.assertEqual(evaluate(data,when,form)[0],0)
            for line in data:
                line.update(Supplier='TEST',Quote_ID='X',Quoted_quantity=line['Need'],Unit_USD='2.00',
                            One_time_USD='1',Lead_days='10',Valid_until='2026-12-31')
            self.assertEqual(evaluate(data,when,form),(n,Decimal(sum(2*int(r['Need'])+1 for r in data)),{}))
            data[1]['Quoted_quantity']='0'
            data[2]['Valid_until']='2026-12-01'
            self.assertEqual(evaluate(data,when,form)[0],n-2)
            data[0]['Description']='swapped'
            self.assertRaises(ValueError,evaluate,data,when,form)

    def test_distinct_profiles(self):
        ctrl=json.loads((Q/'review/summary.json').read_text())
        fit=json.loads((Q/'fit/summary.json').read_text())
        sample=json.loads((DEST/'checks.json').read_text())
        self.assertEqual((ctrl['fit_paste']['native'],fit['matching_apertures'],sample['front_paste']),(919,126,80))
        self.assertEqual(sample['tracks']+sample['zones']+sample['back_paste'],0)
        self.assertEqual(sample['holes']['U4_fill_review'],9)
        self.assertEqual(sample['mask']['at_020'],dict(J3=11,U4=56))


if __name__=='__main__':
    unittest.main()
