"""Regression for the 234 preloaded transfers, retaining both blocked and successful controls."""
from collections import Counter

import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from parts import rows
from r4q_transfer import OUT, PRIOR, PROFILES, Engine, replay, DWELL
from r4q_transfer_check import Solver, check, FULL, SURVIVOR, INPUT


class Transfers(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.table=rows(OUT/'matrix.csv')
        cls.baseline={(int(r['case']),int(r['delay_us'])):r
                      for r in rows(PRIOR/'power-window.csv') if r['preload_W']=='300'}

    def test_row_identities(self):
        self.assertEqual(len(self.baseline),1296)
        self.assertEqual(Counter((int(r['case']),r['mode'],int(r['delay_us'])) for r in self.table),
                         Counter((n,m,d) for n in range(1,649) for m,d in PROFILES))
        for r in self.table:
            old=self.baseline[int(r['case']),int(r['delay_us'])]
            for k in ['input_V','ohms','mH','start_V','delay_cycles','bank','source_row','preload_W']:
                self.assertEqual(old[k],r[k])
            self.assertEqual(old['history_over'],r['prior_over'])
            self.assertEqual(old['including_history_W'],r['prior_W'])

    def test_original_failures_covered(self):
        for mode,d in PROFILES:
            group=[r for r in self.table if r['mode']==mode and int(r['delay_us'])==d]
            before={int(r['case']) for r in group if int(r['prior_over'])}
            after={int(r['case']) for r in group if int(r['history_over'])}
            self.assertEqual(len(before),234)
            self.assertEqual(after,before if mode=='both bypasses stuck' else set())
            for r in group:
                self.assertTrue(r['break_us'] and float(r['break_us'])>=d)
                self.assertEqual(int(r['bank_over'])+int(r['current_over']),0)
                if mode!='both bypasses stuck':
                    self.assertEqual(float(r['including_history_W']),300.)
                    self.assertEqual(float(r['instantaneous_W']),300.)
                    self.assertLess(float(r['post_W']),300)
                    self.assertLessEqual(float(r['stored_peak_V']),325)
        self.assertEqual(sum(int(r['post_over']) for r in self.table
             if r['mode']=='both bypasses stuck' and r['delay_us']=='4'),144)

    def test_boundary(self):
        a=rows(OUT/'onset.csv')
        self.assertEqual(len(a),648)
        self.assertEqual(sum(int(r['baseline_rising']) for r in a),216)
        self.assertEqual(sum(bool(r['delayed_excess_mW']) for r in a),18)
        self.assertTrue(all(float(r['upper_slope_A_per_s'])<0 for r in a))
        self.assertTrue(all(int(r['prior_over'])==int(r['baseline_rising'])+
                            int(bool(r['delayed_excess_mW'])) for r in a))
        v=json.loads((OUT/'bound.json').read_text())
        self.assertEqual(v['one_section_min_ohm'],90)
        self.assertAlmostEqual(v['max_feed_to_series_W'],325**2/(4*90),places=6)

    def test_cross_solver_energy(self):
        ledger=rows(OUT/'energy.csv')
        other=[r for r in self.table if r['mode']=='A bypass stuck' and r['delay_us']=='4']
        self.assertEqual(len(ledger),648)
        for a,b in zip(ledger,other):
            self.assertEqual(a['case'],b['case'])
            self.assertLess(abs(float(a['rolling_W'])-float(b['post_W'])),.5)
            self.assertLess(abs(float(a['bus_max_V'])-float(b['stored_peak_V'])),.1)
            self.assertEqual(float(a['history_W']),300.)
            self.assertLess(abs(float(a['nominal_settled_W'])-230),11.5)
            def total(names):
                return sum(float(a[k+'_mJ']) for k in names.split())
            balance=total('initial_cap initial_L1 initial_series source')-total(
                'load path land_bleed flyback damping D206 D8 other dump store_dump remaining')
            self.assertLessEqual(abs(balance)*1000,float(a['residual_uJ'])+.00002)
            self.assertLess(float(a['residual_uJ']),2.)

    def test_delivery_and_late_faults(self):
        data={r['scenario']:r for r in rows(OUT/'dynamic.csv')}
        for label in ('nominal','nominal with one bypass stuck'):
            r=data[label]
            self.assertEqual([r[k] for k in ('settled','bypassed','detected')],['648','648','0'])
            self.assertAlmostEqual(float(r['bypass_first_us']),DWELL*1e6,places=5)
        for r in data.values():
            if not r['scenario'].startswith('control'):
                self.assertEqual((r['history_over'],r['flags']),('0','0'))
        self.assertEqual(data['control both forced on']['history_over'],'234')
        self.assertEqual(data['control short dwell and old UV']['reverse'],'36')
        self.assertEqual(data['control never bypass']['settled'],'0')
        self.assertEqual(data['stuck after cycle 10']['crest_over_300'],'17')
        warm=rows(OUT/'warm.csv')
        self.assertEqual([r['stuck_cycle'] for r in warm],['none','10','240'])
        self.assertTrue(all(r['over_300']=='0' and r['detector_W']=='275' for r in warm))

    def test_corners_and_refinement(self):
        data=rows(OUT/'corners.csv')
        self.assertEqual(len({tuple(r[k] for k in list(r)[:5]) for r in data}),32)
        self.assertEqual(sum(int(r['rows']) for r in data),3456)
        self.assertTrue(all(r['flags']==r['history_over']=='0' for r in data))
        mesh=rows(OUT/'refinement.csv')
        self.assertEqual(len(mesh),32)
        for r in mesh:
            self.assertLess(abs(float(r['change'])),.1)

    def test_permission(self):
        tests=rows(OUT/'qualification.csv')
        self.assertEqual(len(tests),36)
        self.assertEqual(sum(int(r['valid']) for r in tests),18)
        for r in tests:
            if r['valid']=='1':
                self.assertAlmostEqual(float(r['permit_us']),DWELL*1e6,delta=.2)
                self.assertLess(abs(float(r['at_4ms_W'])-230),11.5)
                self.assertEqual(r['tripped'],'0')
            else:
                self.assertEqual(r['permit_us'],'')
                self.assertEqual(r['tripped'],'1')

    def test_live_comparison(self):
        engine=Engine()
        for key in ((115,34,6.14656,300),(125,300,6.14656,300)):
            for mode in ('A bypass stuck','both bypasses stuck'):
                r=replay(engine,key,1,mode)
                self.assertEqual(r['history_over'],int(mode=='both bypasses stuck'))
        with TemporaryDirectory() as folder:
            solver=Solver(Path(folder))
            a=check(solver,FULL,INPUT[:3],tx=SURVIVOR)
            self.assertTrue((a['history_W']==300).all())
            self.assertTrue((a['bypass_us']<0).all())
            self.assertRaises(ValueError,solver.run,FULL,128,INPUT[:1],transfer=SURVIVOR)
            self.assertRaises(ValueError,check,solver,FULL,INPUT[:1],tx=(0,-10,50))


if __name__=='__main__':
    unittest.main()
