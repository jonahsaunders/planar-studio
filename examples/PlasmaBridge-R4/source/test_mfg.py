"""Challenge draft manufacturing checks with modified records and fresh scratch CAM."""
from datetime import date
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from parts import require,rows
from mfg_board import PCB,OUT,DEST
from mfg_fit import BASE
from mfg_gate import trace,lot_template,quote_tiers,audit_paste
from fit_review import command


class TestFactory(unittest.TestCase):
    def setUp(self):
        self.batch=[dict(r,serial='TEST-'+str(r['slot']),assembly_lot='TEST',reel_lot='TEST',
                   observed_mpn=r['mpn'],inspection_report='TEST',disposition='REVIEWED',reviewer='TEST') for r in lot_template()]

    def test_complete_hold(self):
        self.assertEqual(trace(self.batch)['status'],'HOLD')

    def test_blank(self):
        self.assertRaises(ValueError,trace,lot_template())

    def test_mix(self):
        self.assertRaises(ValueError,trace,self.batch[:-1])
        self.assertRaises(ValueError,trace,self.batch[:49]+[self.batch[1]])
        for k,v in [('pcb_sha256','stale'),('serial','TEST-5'),('observed_mpn','other'),('status','ok'),
                    ('reel_lot',''),('assembly_lot','new'),('disposition','open'),('paste_sha256','mismatch')]:
            self.assertRaises(ValueError,trace,[{**self.batch[0],k:v}]+self.batch[1:])

    def test_serial(self):
        self.assertRaises(ValueError,trace,[{**r,'serial':'duplicate'} for r in self.batch])

    def test_tiers(self):
        q=rows(OUT/'tier-inquiry.csv')
        d=date(2026,12,17)
        self.assertEqual([r['open'] for r in quote_tiers(q,d)],[113]*4)
        for row in q:
            row.update(Supplier='TEST',Quote_ID='TEST',Quoted_quantity=row['Need'],Unit_USD='1',
                       One_time_USD='0',Lead_days='10',Valid_until='2026-12-20')
        self.assertTrue(all(r['open']==0 and r['status']=='HOLD' for r in quote_tiers(q,d)))
        q[0]['Quoted_quantity']='0'
        q[-1]['Valid_until']='2026-01-01'
        self.assertEqual([r['open'] for r in quote_tiers(q,d)],[1,0,0,1])
        q[0]['Need']='12345678'
        self.assertRaises(ValueError,quote_tiers,q,d)

    def test_footprint_exceptions(self):
        self.assertEqual({int(r['pad']) for r in rows(OUT/'fine-pitch.csv')},set(range(1,61)))
        self.assertEqual(len(rows(OUT/'registration.csv')),5)
        self.assertEqual(len(rows(OUT/'factory-review.csv')),12)

    def test_cam(self):
        with TemporaryDirectory() as temp:
            def get(p,tag):
                d=Path(temp)/tag
                d.mkdir()
                command('pcb','export','gerbers','--no-protel-ext','--layers','F.Paste,B.Paste','-o',str(d)+'/',p)
                return [next(d.glob('*-'+side+'_Paste.gbr')).read_text() for side in ('F','B')]
            a,b=get(DEST/'fit'/(BASE+'.kicad_pcb'),'fit')
            c,d=get(PCB,'full')
            self.assertEqual(audit_paste(a,b,'fit')['count'],126)
            self.assertEqual(audit_paste(c,d,'comparison')['count'],913)
            self.assertRaises(ValueError,audit_paste,c,d,'fit')
            self.assertRaises(ValueError,audit_paste,a,b,'comparison')
            self.assertRaises(ValueError,audit_paste,b,a,'fit')
            self.assertRaises(ValueError,audit_paste,a.replace('TO.C,U4','TO.C,R31'),b,'fit')
            self.assertRaises(ValueError,audit_paste,a.replace('M02*',''),b,'fit')


if __name__=='__main__':
    unittest.main()
