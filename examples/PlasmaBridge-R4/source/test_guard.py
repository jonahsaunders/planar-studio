"""Regression and mutation tests for the full R4G project, using local files only."""
from datetime import date
from itertools import product
import json
from pathlib import Path
import unittest
from tempfile import TemporaryDirectory

import pcbnew as k
from guard_check import PCB, OUT, contract, ipcrecords, layout
from guard_logic import pin_contract, step, INPUTS
from guard_energy import residual
from guard_host import Frame,Observer,PINS
from quote_check import evaluate
from parts import rows,index,DNP


class GuardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with TemporaryDirectory() as temp:
            cls.nets=contract(Path(temp))
        cls.summary=json.loads((OUT/'summary.json').read_text())

    def test_pins(self):
        self.assertEqual(pin_contract(self.nets),156)
        for name,(pin,gpio) in PINS.items():
            self.assertEqual(self.nets['U4',str(pin)],'/'+name)
        for node,alias in [(('U109','13'),'/READY'),(('U118','6'),'/SENSE_OK'),
                           (('U110','1'),'/EN_LATCH'),(('U4','43'),'/ADC_V'),
                           (('U120','1'),'/EN_LATCH'),(('R205','2'),'/PRI_GND')]:
            trial=dict(self.nets)
            trial[node]=alias
            with self.assertRaises(ValueError):
                pin_contract(trial)

    def test_all_local_stuck_conditions(self):
        for n in ('READY','READY_B','SENSE_OK','SENSE_B_OK','QUAL_A','QUAL_B','EN_LATCH','SRC_LATCH'):
            for demand,bit in product(INPUTS,(0,1)):
                q,y=step([k!=demand for k in INPUTS],(True,True),False,{n:bit})
                self.assertFalse(any(y))
                for released in ({n:bit},{}):
                    self.assertFalse(any(step([True]*7,q,False,released)[1]))

    def test_preserve_common_faults(self):
        for name in INPUTS:
            low=[i!=name for i in INPUTS]
            self.assertTrue(all(step(low,(1,1),False,{name:True})[1]))
            self.assertEqual(step(low,(1,1),False,{'BUF0':1})[1],(True,False))
            self.assertTrue(all(step(low,(1,1),False,{'READY':1,'READY_B':1})[1]))

    def test_held_arm(self):
        q,y=step([False]*7,(1,1),True)
        self.assertFalse(any(y))
        self.assertFalse(any(step([True]*7,q,False)[1]))
        self.assertTrue(all(step([True]*7,q,True)[1]))

    def test_unreviewed_copper(self):
        b=k.LoadBoard(str(PCB))
        t=next(t for t in b.GetTracks() if t.GetNetname()=='/QUAL_B' and not isinstance(t,k.PCB_VIA))
        t.SetWidth(k.FromMM(.18))
        with TemporaryDirectory() as d,self.assertRaisesRegex(ValueError,'track'):
            layout(b,self.nets,Path(d))

    def test_unchanged_inhibits(self):
        b=k.LoadBoard(str(PCB))
        for variant in ('','RFQ-HOLD'):
            self.assertEqual({f.GetReference() for f in b.GetFootprints() if f.GetDNPForVariant(variant)},DNP)
        self.assertEqual(len(rows(OUT/'inhibit-inspection.csv')),14)
        self.assertEqual(self.summary['fit_paste'],dict(native=905,selected=126,unwanted=779))

    def test_ipc(self):
        header='P  UNITS CUST 0\nP  NNAMEM0000 /TEST\n'
        sample='327M0000            U118  -12         A01X+080128Y+076469X0768Y0236R180 S2\n'
        self.assertEqual(ipcrecords(header+sample*2+'999\n')[('U118','12','/TEST',80128,76469,'327')],2)
        for bad in [sample.replace('A01','A50'),sample.replace('327','101')]:
            with self.assertRaises(ValueError):
                ipcrecords(header+bad+'999\n')

    def test_no_unapproved_quote(self):
        form=OUT/'vendor-response.csv'
        scope=rows(form)
        count,price,missing=evaluate(scope,date(2026,12,17),form)
        self.assertEqual((count,price,len(missing)),(0,0,107))
        with self.assertRaises(ValueError):
            evaluate(scope,date(2026,12,17))
        scope[0]['Need']='0'
        with self.assertRaises(ValueError):
            evaluate(scope,date(2026,12,17),form)

    def test_supply(self):
        parts=index(rows(OUT/'R4G-partfinder-HOLD.csv'),'MPN')
        self.assertEqual(sum(int(x['Need_five']) for x in parts.values()),1665)
        self.assertEqual(len(parts),96)
        self.assertEqual(parts['ES2J']['LCSC Part #'],'')
        self.assertEqual(parts['RT0805BRD0714K7L']['Reference'],'R327')
        self.assertIn('R205',parts['0805W8F1001T5E']['Reference'].split(','))
        self.assertEqual(len(rows(OUT/'R4G-placement-review.csv')),301)

    def test_rail_limits(self):
        r=self.summary['rail']
        self.assertLess(r['R4']['min_V'],4.65)
        self.assertLess(r['tight only']['min_V'],4.71)
        self.assertGreater(r['R4G thermal']['min_V'],4.71)
        self.assertLess(r['R4G thermal']['max_V'],5.5)
        self.assertGreater(r['R4G thermal']['min_start_proxy_uA'],265)

    def test_host_gaps_and_acknowledgement(self):
        m=Observer()
        self.assertEqual(m.record(Frame(0)), 'OBSERVING')
        self.assertEqual(m.record(Frame(2)), 'LATCHED')
        self.assertEqual(m.record(Frame(3,acknowledge=True,config_verified=False)),'LATCHED')
        self.assertEqual(m.record(Frame(4)), 'LATCHED')
        self.assertEqual(m.record(Frame(5,acknowledge=True)), 'WAIT')
        self.assertEqual(m.record(Frame(6,acknowledge=True)), 'WAIT')
        self.assertEqual(m.record(Frame(7)), 'OBSERVING')
        self.assertEqual(m.record(Frame(8,commands=(False,0,0,0,0))), 'LATCHED')

    def test_magnetic_residual(self):
        data=rows(OUT/'interruption.csv')
        self.assertEqual(len(data),1296)
        self.assertTrue(any(r['filter_zero_us']=='' and int(r['reversal']) for r in data))
        for r in data:
            ledger=sum(float(r[k]) for k in ('load_mJ','other_loss_mJ','residual_mJ'))
            self.assertAlmostEqual(float(r['stored_mJ']),ledger,delta=3e-6)
        self.assertGreater(max(float(r['peak_W']) for r in data if r['model']=='paired model'),400)
        self.assertEqual(residual('R4G',300,34,6.14656,0,0)['over_300'],1)


if __name__=='__main__':
    unittest.main()
