"""Independent controls and mutation tests for R4S. Run in the KiCad Python environment."""
from collections import Counter
from datetime import date
from hashlib import sha256
import json
import math
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import numpy as np
import pcbnew as k

from parts import DNP,rows,index
from quote_check import evaluate
import sense_check as c
import sense_energy as e
import sense_study as s
import sense_faults as f
from inspect_r4 import check_report

OUT=c.OUT


class SenseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with TemporaryDirectory() as d:
            cls.old=c.getnet(Path(d),c.g.SCH)
            cls.current=c.getnet(Path(d),c.SCH)
        cls.summary=json.loads((OUT/'summary.json').read_text())

    def test_cad(self):
        for name,digest in self.summary['input_sha256'].items():
            self.assertEqual(sha256((OUT.parent/name).read_bytes()).hexdigest(),digest)
        for mode in c.g.CHECKS:
            check_report(json.loads((OUT/(mode+'.json')).read_text()),(c.SCH if mode=='erc' else c.PCB).name)
        self.assertEqual(self.summary['ipc'],dict(matched_records=1810,named_nets=201,single_site=0))
        self.assertEqual(self.summary['fit_paste'],dict(native=913,selected=126,unwanted=787))

    def test_chain_mutations(self):
        self.assertEqual(c.contract(self.old,self.current),156)
        f.contract(self.current)
        for ref,pin in [('U101',4),('C212',1),('R152',1),('R155',1),('D204',2),('U109',13),('R201',1)]:
            trial={**self.current,(ref,str(pin)):'/VHOT_WRONG'}
            with self.assertRaises(ValueError):
                c.contract(self.old,trial)
        for ref,pin in [('J118',6),('J120',2),('J121',1),('J122',8),('U115',3),('U116',4),('Q104',1)]:
            with self.assertRaises(ValueError):
                f.contract({**self.current,(ref,str(pin)):'/FAULT'})

    def test_routing_and_hold(self):
        board=k.LoadBoard(str(c.PCB))
        for option in ('','RFQ-HOLD'):
            self.assertEqual({p.GetReference() for p in board.GetFootprints() if p.GetDNPForVariant(option)},DNP)
        trace=next(t for t in board.GetTracks() if t.GetNetname()=='/OV_A')
        trace.SetWidth(k.FromMM(.19))
        with TemporaryDirectory() as d,self.assertRaisesRegex(ValueError,'copper'):
            c.layout(board,self.current,Path(d))

    def test_parts(self):
        parts=rows(OUT/'R4S-partfinder-HOLD.csv')
        self.assertEqual(len(parts),98)
        self.assertEqual(sum(int(r['Need_five']) for r in parts),1685)
        refs={r:line['MPN'] for line in parts for r in line['Reference'].split(',')}
        self.assertEqual(len(refs),332)
        for name,value in [('R152','RC0603FR-072K2L'),('R155','RC0603FR-07150KL'),('C212','GRM1885C1H102JA01D')]:
            self.assertEqual(refs[name],value)
        self.assertFalse(set(refs)&DNP)
        self.assertEqual(len(rows(OUT/'R4S-placement-review.csv')),305)

    def test_quote_scope(self):
        form=OUT/'vendor-response.csv'
        data=rows(form)
        today=date(2026,12,17)
        self.assertEqual(len(evaluate(data,today,form)[2]),109)
        data[0]['Status']='READY'
        with self.assertRaisesRegex(ValueError,'Scope'):
            evaluate(data,today,form)
        with self.assertRaisesRegex(ValueError,'IDs'):
            evaluate(rows(c.g.OUT/'vendor-response.csv'),today,form)

    def test_dc_vs_nodal(self):
        # Solve KCL directly with the pin fixed at the comparison voltage.
        observed=s.dc(258000,2000,2200,150000,5,2.5,0,0,0)
        current=(5-2.5)/150000
        raw=2.5-current*2200
        self.assertAlmostEqual((observed-raw)/258000+current,raw/2000,12)
        self.assertAlmostEqual(observed,315.93333333,6)
        self.assertAlmostEqual(s.dc(258000,2000,0,math.inf,5,2.5,0,0,0),325)
        self.assertTrue(2<s.delay(258000,2000,2200,150000,5,2.5,22,1000,0,0)<2.2)
        data=rows(OUT/'thresholds.csv')
        self.assertEqual(len(data),1024)
        self.assertEqual(Counter(r['model'] for r in data if float(r['trip_V'])>325),{'R4G':256})

    def test_transient_cases(self):
        base=rows(OUT/'legacy-replay.csv')
        self.assertEqual(len(base),84)
        self.assertEqual(sum(int(r['outside_rails']) for r in base if r['extra_pF']=='220'),12)
        self.assertLess(max(float(r['max_difference_mV']) for r in base),.01)
        grid=rows(OUT/'sense-grid.csv')
        self.assertEqual(len(grid),250)
        selected=[r for r in grid if r['scenario']=='R4S']
        self.assertEqual({(float(r['raw_coupling_pF']),int(r['bank_V']),int(r['polarity'])) for r in selected},set(s.TESTS))
        self.assertEqual(sum(int(r['rail_violation']) for r in selected),0)
        self.assertEqual(sum(int(r['threshold_crossing']) for r in selected),25)
        cases=index(rows(OUT/'sense-summary.csv'),'scenario')
        for name,count in [('first draft 0.1 pF',3),('direct 0.1 pF',0),('direct 0.2 pF',2),
                           ('series short',11),('clean capacitor open',15)]:
            self.assertEqual(int(cases[name]['rail_violations']),count)

    def test_series_open_and_contact_residuals(self):
        faults=rows(OUT/'monitor-faults.csv')
        test=next(r for r in faults if r['initial_bank_V']=='230' and r['challenge'].startswith('series open'))
        self.assertAlmostEqual(float(test['open_to_trip_us']),34.3371,3)
        self.assertEqual(f.window(3)['classification'],'inside')
        self.assertEqual(f.window(2)['classification'],'outside')
        self.assertEqual(f.window(4)['classification'],'ambiguous')
        self.assertEqual(Counter(r['classification'] for r in rows(OUT/'contact-demands.csv')),
                         {'UNOBSERVED':5,'RESIDUAL':13,'LOW IN MODEL':23})

    def test_zero_latency_closed_form(self):
        x=e.sweep(4.4e-6,0,0,0,steps=13)[0]
        alpha=(e.R+.8)/(e.L*.001*3.18/3.2)
        want=e.PRE*230*(1-np.exp(-2*alpha/e.HZ))*e.HZ/(2*alpha)
        np.testing.assert_allclose(x['W'],want,rtol=1e-12)
        np.testing.assert_allclose(x['U'],np.hypot(e.V,e.I*math.sqrt(e.LF/4.4e-6)),rtol=1e-12)

    def test_preserve_power_failures(self):
        groups=rows(OUT/'isolation-summary.csv')
        self.assertEqual(sum(int(r['cases']) for r in groups),31104)
        self.assertEqual(len(rows(OUT/'isolation-grid.csv')),2592)
        self.assertEqual(sum(int(r['cases']) for r in rows(OUT/'isolation-corners.csv')),124416)
        for mode,count in [('off',4),('persistent',5)]:
            record=next(r for r in groups if (r['layout'],r['source'],r['wait_us'])==('R4S',mode,'12'))
            self.assertEqual(int(record['above_300']),count)
            self.assertGreater(float(record['peak_W']),300)


if __name__=='__main__':
    unittest.main()
