"""Regression and negative controls, without a hardware or network interface."""
import json
from pathlib import Path
import tempfile
import unittest

import numpy as np
import energy
import guard
import inspect_r4
from parts import ROOT, demand, index, population, rows, save

OUT = ROOT/'review/backplane'


class ReviewTests(unittest.TestCase):
    def test_demand(self):
        parts, held = demand(population())
        self.assertEqual({r['Reference'] for r in held},{'D1,D2','D202','R367'})
        self.assertEqual(sum(r['Qty'] for r in parts),318)
        self.assertEqual({p['MPN']:p['Qty'] for p in parts if p['Reference'].startswith('T')},
                         {'B66297G0000X187':4,'B66291G0000X187':6})
        self.assertEqual(next(p['Qty'] for p in parts if p['Reference']=='L1'),1)

    def test_bad_half_count_and_bad_code(self):
        for ref,field,bad in [('T1','Core_halves','1'), ('U4','Candidate code','C1')]:
            pop = population()
            pop[ref][field] = bad
            with self.assertRaises(ValueError):
                demand(pop)

    def test_duplicate_placement(self):
        with self.assertRaises(ValueError):
            index([{'Reference':'U4'}]*2)

    def test_missing_u4_or_wrong_rotation(self):
        with tempfile.TemporaryDirectory() as d:
            work = Path(d)
            p = rows(ROOT/'BOM/SMT-CPL-HOLD.csv')
            save(work/'smd.csv',[dict(Ref=a['Designator']) for a in p if a['Designator']!='U4'])
            save(work/'converted.csv',p)
            self.assertEqual(inspect_r4.placements(population(),work)['checked'],290)
            save(work/'converted.csv',[r for r in p if r['Designator']!='U4'])
            with self.assertRaises(ValueError):
                inspect_r4.placements(population(),work)
            p[0]['Rotation']='45'
            save(work/'converted.csv',p)
            with self.assertRaises(ValueError):
                inspect_r4.placements(population(),work)

    def test_parity_violation_not_hidden(self):
        data = json.loads((OUT/'drc.json').read_text())
        data['schematic_parity'] = [{'severity':'error'}]
        with self.assertRaises(ValueError):
            inspect_r4.check_report(data,data['source'])

    def test_repeated_row(self):
        cases = rows(ROOT/'review/bank-comparison.csv')
        cases[-1] = cases[-2]
        with self.assertRaises(ValueError):
            energy.grid(cases)

    def test_zero_and_quadratic_scaling(self):
        v = np.array([0.,100.,200.])
        power, ledger, _ = energy.solve(np.full(3,100.),np.full(3,.009),v,4.4e-6,495000)
        self.assertEqual(power[:,0].max(),0)
        np.testing.assert_allclose(power[:,2],4*power[:,1])
        np.testing.assert_allclose(sum(ledger.values())[-1],v**2*4.4e-6/2,atol=1e-10)

    def test_shared_ready_and_held_arm(self):
        high = (True,True)
        bad = [True]*6+[False]
        state, buf = guard.step(bad,high,False)
        self.assertFalse(any(buf))
        self.assertFalse(any(guard.step([True]*7,state,False)[1]))
        self.assertEqual(guard.step(bad,high,False,'READY')[1],high)
        self.assertEqual(guard.step(bad,high,False,'BUF0')[1],(True,False))

    def test_saved_classifications(self):
        data = json.loads((OUT/'summary.json').read_text())
        self.assertEqual(data['status'],'ENGINEERING HOLD')
        self.assertEqual(data['bank']['changed_rows'],[75,78,81,237,240,243])
        self.assertEqual(data['bank']['driven_only'],[2,5,164,167])
        self.assertEqual(data['logic']['residual_high'],32)
        self.assertEqual(data['board']['already_common'],5)
        self.assertEqual(len(rows(OUT/'energy.csv')),648)
        self.assertEqual(len(rows(OUT/'resistor-faults.csv')),40)
        self.assertEqual(len(rows(OUT/'contact-faults.csv')),85)


if __name__ == '__main__':
    unittest.main()
