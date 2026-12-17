"""Regression and rejection tests for the two unpowered designs and the stored-energy study."""
from collections import Counter
from dataclasses import replace
import json
import unittest

import pcbnew as k
import bank_candidate as bank
import fit_mechanics as mech
import fit_review as fit
import fit_report
import witness
from parts import DNP, ROOT, index, population, rows
from fit_variant import KEEP, PROTECTED


class TestFit(unittest.TestCase):
    def test_exclusions(self):
        omitted=index(rows(fit.DEST/'omit.csv'))
        require_dnp={r for r,p in omitted.items() if p['Reason']=='Original inhibit'}
        self.assertEqual(DNP,require_dnp)
        self.assertTrue(PROTECTED<=omitted.keys())
        self.assertEqual(len(omitted),314)
        self.assertEqual(index(rows(fit.DEST/'positions-HOLD.csv')).keys(),KEEP)
        self.assertTrue(KEEP.isdisjoint(omitted))

    def test_listing_and_position(self):
        pop=population()['J122']
        quote=index(rows(ROOT/'review/purchase/quote-bom-HOLD.csv'))['J122']
        item=dict(Value=pop['Value'],MPN=pop['MPN'],LCSC='C495548',Footprint=pop['Footprint'],DNP='')
        pos={'Mid X':'129','Mid Y':'208','Layer':'T','Rotation':'360'}
        fit.check_fields('J122',item,pop,pos,quote)
        for error in [{'Layer':'B'},{'Mid Y':'162'},{'Rotation':'180'}]:
            with self.assertRaises(ValueError):
                fit.check_fields('J122',item,pop,{**pos,**error},quote)
        with self.assertRaises(ValueError):
            fit.check_fields('J122',dict(item,LCSC=pop['Candidate code']),pop,pos,quote)

    def test_stencil(self):
        counts=json.loads((fit.DEST/'summary.json').read_text())['stencil']
        self.assertEqual((counts['retained'],counts['removed'],counts['back']),(126,739,0))
        valid=Counter((r,(i,0),'A') for r,n in counts['by_ref'].items() for i in range(n))
        extra=valid+Counter({('Q1',(0,1),'B'):1})
        expected=Counter((r,p) for r,p,a in valid)
        fit.check_paste(extra,valid,expected)
        one=Counter({('U4',(0,0),'A'):1})
        for altered in [extra,valid-one,valid-one+Counter({('U4',(0,0),'B'):1}),valid+one]:
            with self.assertRaises(ValueError):
                fit.check_paste(extra,altered,expected)

    def test_aperture_geometry(self):
        gbr=('%TF.FileFunction,Paste,Top*%\n%FSLAX46Y46*%\n%MOMM*%\n%ADD10R,1X1*%\n'
             'D10*\n%TO.C,U4*%\nX100Y-200D03*\nM02*\n')
        self.assertNotEqual(fit.flashes(gbr),fit.flashes(gbr.replace('1X1','1X2')))
        self.assertEqual(fit.flashes(gbr),fit.flashes(gbr.replace('10','11').replace('X110','X100')))
        with self.assertRaises(ValueError):
            fit.flashes(gbr.replace('D03','D01'))

    def test_witness_isolation(self):
        b=k.LoadBoard(str(witness.DEST/(witness.BASE+'.kicad_pcb')))
        witness.check_isolation(b)
        t=k.PCB_TRACK(b)
        b.Add(t)
        with self.assertRaisesRegex(ValueError,'routing'):
            witness.check_isolation(b)

    def test_changed_pattern(self):
        b=k.LoadBoard(str(witness.DEST/(witness.BASE+'.kicad_pcb')))
        f,=[f for f in b.GetFootprints() if f.GetReference()=='U4']
        self.assertEqual(fit_report.exposed(b)[2],[
            {**r,**{k:float(r[k]) for k in ['x_from_U4_mm','y_down_from_U4_mm','nominal_gap_mm']}}
            for r in rows(fit.DEST/'U4-overlap.csv')])
        sig=witness.pad_signature(f)
        p=next(p for p in f.Pads() if p.GetDrillSize().x)
        p.SetDrillSize(k.VECTOR2I(350000,350000))
        self.assertNotEqual(witness.pad_signature(f),sig)
        with self.assertRaisesRegex(ValueError,'EP drill'):
            fit_report.exposed(b)

    def test_diagonal(self):
        pts=[(0,1),(1,0),(5,0),(6,1),(6,5),(5,6),(1,6),(0,5)]
        self.assertAlmostEqual(mech.margin(pts,(1,1,5,5),0),2**-.5)
        self.assertLess(mech.margin(pts,(1,1,5,5),.6),0)
        self.assertAlmostEqual(mech.margin(pts[::-1],(1,1,5,5),0),2**-.5)

    def test_clash(self):
        a=mech.cylinder(0,0,1,0,1)
        mech.check_clash(a,mech.cylinder(0,0,1,1,1),'touch')
        with self.assertRaisesRegex(ValueError,'overlap'):
            mech.check_clash(a,mech.cylinder(0,0,1,.99,1),'penetration')

    def test_screen(self):
        data=rows(bank.DEST/'paired.csv')
        misses=rows(bank.DEST/'settling.csv')
        self.assertEqual(len(data),648)
        self.assertEqual(sum(int(r['corner_misses']) for r in misses),504)
        self.assertEqual({int(r['ohm']) for r in misses},{34})
        self.assertEqual(sum(float(r['original_W'])>300 for r in data),112)
        self.assertLess(max(float(r['worst_corner_W']) for r in data),300)
        self.assertLess(max(float(r['worst_corner_V']) for r in data),325)
        c=bank.Case('test')
        self.assertLess(bank.passive(c).max(),300)
        self.assertGreater(bank.passive(replace(c,added_mH=0,added_ohm=0)).max(),300)

    def test_keep_counterexamples(self):
        result=index(rows(bank.DEST/'faults.csv'),'name')
        for name in ['late removal','persistent command','command removed with L1 energy']:
            self.assertGreater(int(result[name]['above_300W']),0)
            self.assertGreater(int(result[name]['above_325V']),0)
        self.assertEqual(int(result['zero command']['negative_V']),324)
        self.assertEqual(int(result['paired study']['settled']),618)


if __name__=='__main__':
    unittest.main()
