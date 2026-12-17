"""Acceptance checks for design evidence only. Intentionally retain hazardous outcomes."""
from datetime import date
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import unittest

import pcbnew as k
import numpy as np

import damped_check as audit
import damped_board as board
from damped_board import OUT,DEST
from damped_study import Solver,DESIGN,INPUT,replace
from damped_stress import isolated
from parts import rows,index,DNP
from quote_check import evaluate
from inspect_r4 import check_report


def records(name):
    return rows(OUT/(name+'.csv'))


class BankTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with TemporaryDirectory() as path:
            cls.old=audit.parent.getnet(Path(path),audit.parent.SCH)
            cls.new=audit.parent.getnet(Path(path),board.SCH)
        cls.summary=json.loads((OUT/'summary.json').read_text())
        cls.results=index(records('transfer-summary'),'scenario')

    def test_inputs(self):
        for filename,h in self.summary['sha256'].items():
            self.assertEqual(sha256((DEST/filename).read_bytes()).hexdigest(),h)
        for check in audit.g.CHECKS:
            check_report(json.loads((OUT/(check+'.json')).read_text()),
                    (board.SCH if check=='erc' else board.PCB).name)
        self.assertEqual(len(self.new),1060)
        self.assertEqual(self.summary['layout']['footprints'],400)

    def test_diode_and_bleed_faults(self):
        audit.contract(self.old,self.new)
        for ref,pin in [('D206',1),('R44',1),('R157',2),('C35',1),('C36',2),('J5',1),('R201',1)]:
            trial=dict(self.new)
            trial[ref,str(pin)]='/FAULT'
            with self.assertRaises(ValueError):
                audit.contract(self.old,trial)
        reverse=dict(self.new)
        reverse['D206','1'],reverse['D206','2']='/OUT_P','/BANK_D'
        with self.assertRaises(ValueError):
            audit.contract(self.old,reverse)

    def test_copper_mutation(self):
        b=k.LoadBoard(str(board.PCB))
        with TemporaryDirectory() as d:
            audit.layout(b,self.new,Path(d))
            line=next(t for t in b.GetTracks() if t.GetNetname()=='/BANK_D')
            line.SetWidth(k.FromMM(.23))
            with self.assertRaisesRegex(ValueError,'copper'):
                audit.layout(b,self.new,Path(d))

    def test_inhibits_and_stencil(self):
        self.assertEqual(self.summary['fit_paste'],dict(native=913,selected=126,unwanted=787))
        self.assertEqual({r['Ref'] for r in records('inhibit-inspection')},DNP)
        self.assertEqual(self.summary['ipc'],dict(matched_records=1818,named_nets=202,single_site=0))
        self.assertEqual(self.summary['cam']['holes']['PTH'],868)
        self.assertEqual(len(records('mask-limit')),67)

    def test_electrical_grouping_and_holes(self):
        grouped=index(records('R4D-partfinder-HOLD'),'MPN')
        self.assertEqual(len(grouped),101)
        self.assertEqual(sum(int(r['Need_five']) for r in grouped.values()),1705)
        self.assertNotIn('B32774P6225J000',grouped)
        self.assertEqual(grouped['PR01000102200FA100']['Need_five'],'15')
        self.assertEqual(grouped['B32672P6105J000']['Reference'],'C35')
        self.assertEqual(grouped['B32672P6224J000']['Reference'],'C36')
        self.assertEqual(len(records('lead-fit')),12)
        self.assertGreaterEqual(min(float(r['gap_mm']) for r in records('body-gaps')),1)
        self.assertEqual(len(records('R4D-placement-review')),305)

    def test_quotation(self):
        f=OUT/'vendor-response.csv'
        day=date(2026,12,17)
        self.assertEqual(len(evaluate(rows(f),day,f)[2]),112)
        with self.assertRaisesRegex(ValueError,'IDs'):
            evaluate(rows(audit.parent.OUT/'vendor-response.csv'),day,f)
        changed=rows(f)
        next(r for r in changed if r['ID']=='D-C35')['Need']='0'
        with self.assertRaisesRegex(ValueError,'Scope'):
            evaluate(changed,day,f)

    def test_power_and_controls(self):
        for name,count in [('R4S',112),('R4S off',108),('R4D',0),('off',0),
                           ('both preloaded off',96),('D206 or R short',40),('stuck source',648)]:
            self.assertEqual(int(self.results[name]['over_300']),count)
        self.assertEqual(int(self.results['R4D']['settled']),648)
        self.assertEqual(int(self.results['off']['negative']),252)
        self.assertEqual(len(records('normal-cases')),648)
        self.assertEqual(len(records('preloaded-cases')),648)
        self.assertEqual(int(index(records('misloads'),'scenario')['transposed']['over_300']),36)
        for r in records('transfer-summary'):
            self.assertEqual(int(r['rows']),648)
            self.assertLess(float(r['residual_uJ']),1)

    def test_conservation_and_windows(self):
        for name in ('normal','off','preloaded'):
            for r in records(name+'-cases'):
                total=sum(float(r[k+'_mJ']) for k in ('load','damping','D8','D206','other','remaining'))
                self.assertLess(abs(total-float(r['initial_mJ'])-float(r['source_mJ'])),.001)
                self.assertGreaterEqual(float(r['rolling_W'])+1e-5,float(r['peak_W']))
        for case,expected in [('R4S',198),('R4D',54.9)]:
            self.assertEqual(float(self.results[case]['initial_mJ']),expected)

    def test_solver(self):
        with TemporaryDirectory() as work:
            solver=Solver(Path(work))
            with self.assertRaises(ValueError):
                solver.run(replace(DESIGN,direct=0),32,INPUT[:1])
            a=solver.run(DESIGN,128,INPUT[:40])
            np.testing.assert_allclose(a['peak_W'],[float(r['peak_W']) for r in records('normal-cases')[:40]],
                                       atol=1e-6,rtol=0)
            self.assertLess(a['residual_uJ'].max(),.001)

    def test_independent_replay(self):
        data=records('passive-spice')
        self.assertEqual(len(data),216)
        self.assertEqual(sum(int(r['classification_change']) for r in data),0)
        self.assertLess(max(float(r['difference_W']) for r in data),.02)
        self.assertEqual(sum(int(r['over_300']) for r in data),16)
        for feed,count,fail in [(0,42,0),(.1,18,0),(.2,18,2)]:
            selected=[r for r in records('sense-replay') if float(r['feedthrough_pF'])==feed]
            self.assertEqual(len(selected),count)
            self.assertEqual(sum(int(r['rail_violation']) for r in selected),fail)

    def test_corners(self):
        corners=records('corners')
        self.assertEqual(len(corners),64)
        self.assertEqual(sum(int(r['settled']) for r in corners),41472)
        for r in corners+records('refined'):
            self.assertLess(float(r['rolling_W']),300)
            self.assertLess(float(r['bus_max_V']),310.854678)
            self.assertGreater(float(r['bus_min_V']),0)
        self.assertLess(max(float(r['peak_W']) for r in records('resolution')),.005)

    def test_bleed_and_resistor_load(self):
        self.assertEqual(len(records('bleeder-faults')),32)
        self.assertGreater(isolated(1,0,0,1,1)[1],324.99)
        self.assertLess(isolated(1,1,0,1,1)[1],125)
        self.assertAlmostEqual(isolated(1,1,3,1,0)[2],64.43125,6)
        self.assertGreater(float(records('part-stress')[0]['mean_over_4ms_each_W']),1)


if __name__=='__main__':
    unittest.main()
