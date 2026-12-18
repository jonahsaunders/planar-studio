"""No production or hardware controls. Check R4R evidence and both failing controls."""
from collections import Counter
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from parts import rows
from r4r_budget import bound, MIN_H
from r4r_check import topology, tolerance, network
from r4r_spice import OUT, INPUT, CASES, Engine, run
from r4r_lock import SCENARIOS


class TransferReview(unittest.TestCase):
    def get(self,name):
        return rows(OUT/(name+'.csv'))

    def test_power_grid(self):
        links=self.get('identities')
        self.assertEqual([int(r['case']) for r in links],list(range(1,649)))
        self.assertEqual(set(Counter(x['point'] for x in links).values()),{3})
        for link,key in zip(links,INPUT):
            self.assertEqual(tuple(float(link[k]) for k in ('input_V','ohms','mH','delay_cycles','start_V')),tuple(key))
        samples=self.get('transient')
        self.assertEqual(len(samples),216*len(CASES))
        key=lambda r:(r['state'],r['mode'],int(r['delay_us']))
        data={(key(x),x['point']):x for x in samples}
        self.assertEqual(len(data),len(samples))
        for row,profile in zip(self.get('summary'),CASES,strict=True):
            self.assertEqual(key(row),profile)
            a=[data[profile,x['point']] for x in links]
            for label in ['history_over','crest_over','post_over','bus_flag','current_flag']:
                self.assertEqual(int(row[label]),sum(int(x[label]) for x in a))
            expected=(234 if 'both' in profile[1] else 216) if profile[0]=='cold' else 0
            self.assertEqual(int(row['history_over']),expected)
            self.assertEqual(row['newly_over'],'0')
            self.assertEqual(row['prior_over'],'234')
            self.assertEqual(row['bus_flag'],row['current_flag'])
            self.assertEqual(row['bus_flag'],'0')
            if profile[0]=='guarded':
                self.assertLess(float(row['peak_W']),bound())
                self.assertLess(float(row['action_us']),4.5)

    def test_independent_budget(self):
        p=json.loads((OUT/'budget.json').read_text())
        self.assertAlmostEqual(p['peak_bound_W'],bound())
        self.assertAlmostEqual(MIN_H,min(INPUT[:,2])*.001*3.18/3.2)
        self.assertLess(bound(),300)
        for args in (dict(delay=5),dict(henries=.005),dict(trip=283),dict(volts=340)):
            self.assertGreater(bound(**args),300)
        op=self.get('operating')
        self.assertEqual(len(op),18)
        self.assertTrue(all(x['rows']=='648' and x['flags']==x['history_over']==x['crest_over_300']=='0'
                            for x in op[:-2]))
        self.assertTrue(all(x['settled']=='648' for x in op[:3]))
        self.assertEqual(op[-2]['history_over'],'234')
        self.assertEqual(op[-1]['settled'],'0')
        corners=self.get('stress')
        self.assertEqual(sum(int(x['rows']) for x in corners),3456)
        self.assertTrue(all(x['flags']==x['history_over']==x['crest_over_300']=='0' for x in corners))

    def test_energy(self):
        ledger=self.get('ledger')
        self.assertEqual(len(ledger),648)
        for r in ledger:
            initial=sum(float(r[n]) for n in ('cap_mJ','filter_mJ','load_L_mJ'))
            self.assertAlmostEqual(initial,float(r['initial_mJ']),places=6)
            terms='load path land_bleed flyback damping D206 D8 other dump store_dump remaining'.split()
            self.assertLess(abs(initial+float(r['source_mJ'])-sum(float(r[n+'_mJ']) for n in terms)),.00001)
            self.assertLessEqual(float(r['after_break_mJ']),float(r['load_mJ']))

    def test_admission(self):
        tests=self.get('admission')
        self.assertEqual(tuple(r['scenario'] for r in tests),SCENARIOS)
        self.assertEqual(sum(int(r['control']) for r in tests),3)
        self.assertEqual(sum(int(r['blocked_before_start']) for r in tests),6)
        self.assertEqual(tests[0]['permitted_at_end'],'1')
        self.assertTrue(all(r['permitted_at_end']=='0' for r in tests[1:-3]))
        self.assertGreater(float(tests[-1]['time_to_block_us']),4.5)

    def test_netlist(self):
        with TemporaryDirectory() as tmp:
            parts=network(Path(tmp))
        topology(parts)
        self.assertEqual(len(tolerance(parts)),19)
        for name in ('Q301','R308','TP306'):
            broken=dict(parts)
            part,fp,pins=broken[name]
            broken[name]=part,fp,('ENTRY',)*len(pins)
            self.assertRaises(ValueError,topology,broken)

    def test_live_device_sensitivity(self):
        engine=Engine()
        key=tuple(INPUT[191,[0,1,2,4]])
        for state in ('established','cold','blocked','guarded'):
            r=run(engine,key,(state,'A bypass stuck',4),step=5)
            self.assertEqual(r['history_over'],int(state=='cold'))
        cases=self.get('refinement')
        self.assertEqual(len(cases),30)
        for a,b in zip(cases[::2],cases[1::2]):
            self.assertEqual(a['history_over'],b['history_over'])
            self.assertLess(abs(float(a['history_W'])-float(b['history_W'])),.05)


if __name__=='__main__':
    unittest.main()
