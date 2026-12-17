"""Offline controls for CAM comparison and the five-board purchasing review."""
from datetime import date
from decimal import Decimal
import json
import unittest

import cam_review as cam
from parts import ROOT, DNP, rows
from purchase import DEST, observation
from quote_check import FORM,evaluate


class PurchaseTests(unittest.TestCase):
    def setUp(self):
        self.today=date(2026,12,17)
        self.forms=rows(FORM)

    def fill(self):
        for r in self.forms:
            r.update(Supplier='Test',Quote_ID='Mock',Quoted_quantity=r['Need'],
                     Unit_USD='1.00',One_time_USD='0',Lead_days='20',Valid_until='2027-01-01')

    def test_empty_and_full(self):
        self.assertEqual(evaluate(self.forms,self.today)[:2],(0,Decimal(0)))
        self.fill()
        count,total,incomplete=evaluate(self.forms,self.today)
        self.assertEqual((count,total,incomplete),(106,Decimal(1610+56+21),{}))

    def test_partial_expired_and_pack(self):
        self.fill()
        self.forms[0]['Quoted_quantity']='1'
        self.forms[1]['Valid_until']='2026-12-16'
        self.forms[2]['One_time_USD']=''
        self.assertEqual(evaluate(self.forms,self.today)[0],103)
        self.fill()
        self.forms[0].update(Quoted_quantity='40',One_time_USD='0.75')
        self.assertEqual(evaluate(self.forms,self.today)[1],Decimal('1697.75'))

    def test_modified_scope(self):
        self.fill()
        self.forms[1]['Need']='0'
        with self.assertRaises(ValueError):
            evaluate(self.forms,self.today)

    def test_bad_money(self):
        self.fill()
        self.forms[3]['Unit_USD']='NaN'
        with self.assertRaises(ValueError):
            evaluate(self.forms,self.today)

    def test_inhibited_quote(self):
        r=rows(DEST/'quote-bom-HOLD.csv')
        self.assertEqual((len(r),sum(int(x['Five_board_need']) for x in r)),(95,1610))
        refs=[ref for x in r for ref in x['Reference'].split(',')]
        self.assertEqual(len(set(refs)),317)
        self.assertFalse(DNP.intersection(refs))
        self.assertTrue(all(x['Status']=='RFQ ONLY - HOLD' for x in r))
        self.assertNotIn('C19190519',[x['LCSC Part #'] for x in r])
        self.assertEqual(len(rows(DEST/'R367-corners.csv')),512)

    def test_coverage_does_not_count_reel_or_maker_changes(self):
        raw=rows(ROOT/'source/quote-sources.csv')
        for key in ('U105 U112 U114','Q201','D1 D2'):
            r=next(x for x in raw if x['References']==key)
            got=observation(r,r['MPN'],r['JLCPCB'])
            self.assertNotEqual(got[3],r['Shown_stock'])
        data=json.loads((DEST/'coverage.json').read_text())
        self.assertEqual((data['covered'],data['listed_short'],data['no_match']),(84,3,8))

    def test_mask_and_holes(self):
        data=json.loads((DEST/'summary.json').read_text())
        self.assertEqual(data['cam']['front_mask']['at_020'],{'J3':11,'U4':56})
        self.assertEqual(data['cam']['holes']['ordinary_030_vias'],176)
        self.assertEqual(len(rows(DEST/'selective-fill.csv')),9)
        self.assertEqual(sum(data['cam']['windings'].values()),668)
        self.assertEqual(data['cam']['cutouts'],15)

    def test_unsupported_excellon(self):
        with self.assertRaises(ValueError):
            cam.drills('METRIC\n; absolute / metric / decimal\nX1.00Y-2.00G85X1.0Y3.0\nM30')

    def test_artwork_change_survives_normalization(self):
        a='%TF.CreationDate,2026*%\nX1Y1D03*'
        self.assertEqual(cam.normalized(a),cam.normalized(a.replace('2026','2027')))
        self.assertNotEqual(cam.normalized(a),cam.normalized(a.replace('X1','X2')))


if __name__=='__main__':
    unittest.main()
