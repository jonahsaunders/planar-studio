"""Regression checks for the inhibited R4Q study and synchronized evidence rejection."""
from hashlib import sha256
import json
import unittest
import numpy as np
from collections import Counter
from r4q_board import OUT,DEST,SCH,PCB,BLEEDS
from parts import rows,ROOT
from inspect_r4 import check_report
from r4m_protocol import template,review,SECTIONS,HEADER
from r4q_shutdown import HEADER as STOP
from r4q_window import measure,PERIOD
from r4q_load import MODES
from r4q_control import SOURCE,vectors


class Project(unittest.TestCase):
    def test_identity(self):
        s=json.loads((OUT/'summary.json').read_text())
        for file,digest in s['sha256'].items():
            self.assertEqual(sha256((DEST/file).read_bytes()).hexdigest(),digest)
        self.assertEqual(s['converter_sha256'],sha256((ROOT/'source/kistack/convert_position.py').read_bytes()).hexdigest())
        self.assertEqual(s['status'],'ENGINEERING HOLD')
        self.assertEqual(s['population']['nodes'],1074)
        self.assertEqual(s['ipc']['matched_records'],1834)
        self.assertEqual(s['layout']['footprints'],410)
        for name,target in [('erc',SCH),('drc',PCB),('drc-refill',PCB)]:
            check_report(json.loads((OUT/(name+'.json')).read_text()),target.name)

    def test_assembly(self):
        f=json.loads((DEST/'fit/summary.json').read_text())
        s=json.loads((OUT/'summary.json').read_text())['fit_paste']
        self.assertEqual(s['native'],919)
        self.assertEqual(s['retained'],126)
        self.assertEqual(s['fit_hash'],f['fit_hash'])
        self.assertEqual((f['tracks'],f['zones'],f['placement_count']),(0,0,10))
        self.assertEqual(rows(OUT/'inhibit-inspection.csv'),rows(ROOT/'R4N/review/inhibit-inspection.csv'))
        self.assertEqual(len(rows(OUT/'selective-fill.csv')),9)
        pos=rows(OUT/'R4Q-placement-review.csv')
        self.assertEqual(len(pos),308)
        self.assertEqual({r['Ref'] for r in pos}-{r['Ref'] for r in rows(ROOT/'R4N/review/R4N-placement-review.csv')},set(BLEEDS))
        parts=rows(OUT/'R4Q-partfinder-HOLD.csv')
        self.assertEqual(sum(int(r['Need_five']) for r in parts),1735)
        self.assertEqual(len(rows(OUT/'tier-inquiry.csv')),452)
        self.assertTrue(all(r['status']=='HOLD' and int(r['open'])==113 for r in rows(OUT/'quote-status.csv')))

    def test_component_control(self):
        c=json.loads((OUT/'control.json').read_text())
        self.assertEqual(sha256(SOURCE.read_bytes()).hexdigest(),c['source_sha256'])
        self.assertFalse(c['actuation'])
        table=rows(OUT/'controller-vectors.csv')
        self.assertEqual(len(table),len(list(vectors())))
        self.assertEqual(len(table),577)
        for r in table:
            self.assertEqual(r['expected'],r['observed'])
            self.assertEqual(r['history'],'000000000' if r['status']=='LATCHED' else '000000112')
        self.assertEqual(len(rows(OUT/'wiring.csv')),73)
        self.assertEqual(len(rows(OUT/'interfaces.csv')),44)
        self.assertEqual(len(rows(OUT/'fault-replay.csv')),144)

    def test_rails(self):
        rows_v=rows(OUT/'aux-summary.csv')
        self.assertEqual([int(r['outside']) for r in rows_v],[512,0,0])
        self.assertGreater(float(rows_v[0]['ideal_ratio_lower']),float(rows_v[0]['ideal_ratio_upper']))
        self.assertEqual(len(rows(OUT/'aux-corners.csv')),3072)
        for row in rows(OUT/'gap-bounds.csv'):
            self.assertEqual(int(row['outside']),int(row['spread_pct']=='10'))

    def test_open(self):
        data=rows(OUT/'isolated.csv')
        self.assertEqual(len(data),32)
        for row in data:
            self.assertLess(abs(float(row['exact_V'])-float(row['spice_V'])),.001)
            if int(row['branches'])>=2:
                self.assertEqual(int(row['above_point_one']),int(int(row['cap_pF'])>2500))

    def test_stops(self):
        table=rows(OUT/'stop.csv')
        self.assertEqual(Counter(r['mode'] for r in table),Counter({n:36 for n in MODES}))
        self.assertEqual(len({(r['scenario'],r['initial_V'],r['cap_pF'],r['mode']) for r in table}),252)
        for row in table:
            if row['mode'] in ('three branches','one open'):
                self.assertEqual(int(row['tail_fail']),int(row['scenario']=='short'))
            if row['mode']=='external damping':
                self.assertEqual(row['tail_fail'],'0')
        self.assertEqual([int(r['tail_fail']) for r in rows(OUT/'stop-summary.csv')],[36,6,6,21,0,0,0])

    def test_power(self):
        table=rows(OUT/'power-window.csv')
        self.assertEqual(len(table),3240)
        summary=rows(OUT/'power-summary.csv')
        self.assertEqual(len(summary),5)
        for line in summary:
            items=[r for r in table if r['preload_W']==line['preload_W'] and r['delay_us']==line['delay_us']]
            self.assertEqual(sorted(int(r['case']) for r in items),list(range(1,649)))
            for k in ('post_over','history_over','crest_over'):
                self.assertEqual(sum(int(r[k]) for r in items),int(line[k]))
        self.assertEqual([int(r['post_over']) for r in summary],[0,144,0,6,0])
        self.assertEqual([int(r['history_over']) for r in summary],[234,234,0,6,0])

    def test_rolling_boundary(self):
        t=PERIOD*np.arange(1,4097)/512
        post,mixed,peak=measure(t,np.where(t<PERIOD/2,310.,0.),300.)
        self.assertLess(post,160)
        self.assertGreater(mixed,304)
        self.assertEqual(peak,310.)
        self.assertEqual(measure(t,np.full(len(t),300.),300.),(300.,300.,300.))


class PairedRecords(unittest.TestCase):
    """Arbitrary unit-test data only. Never emitted as measurements."""
    def setUp(self):
        d=template(revision='R4Q')
        for key in SECTIONS:
            d[key]=dict.fromkeys(d[key],'synthetic')
        m=d['record']
        for k in m:
            if m[k]=='':
                m[k]='synthetic'
        m.update(period_samples=8,max_dt_ns=962,post_flash_ns=1924,sustain_ns=9000,
                 optical_min=1,current_min_A=1,peak_max_W=10,window_max_W=8,
                 energy_max_J=.01,reverse_max_J=.01,temp_max_C=50)
        d['criteria'].update(trials=2,negative_controls=1,min_persistent=2,power_uncertainty_W=1,
                 voltage_uncertainty_V=1,bank_max_V=320,shutdown_report_count=3,quiet_tail_ns=1924,
                 max_break_ns=2500,max_source_ns=2500,timing_uncertainty_ns=50,
                 residual_V=.1,residual_A=.01,residual_voltage_error_V=.01,
                 residual_current_error_A=.001,terminal_peak_V=324,pretrigger_ns=7700)
        self.d=d
        self.traces=[]
        self.stops=[]
        for i,kind in enumerate(('persistent','persistent','control')):
            trace=[]
            stop=[]
            for n in range(32):
                active=2 if kind=='persistent' and 3<=n<21 else 0
                trace.append([n*962,active,active,active,20+i,1,1,int(n==3 and kind=='persistent')])
                done=int(n>=22)
                stop.append([n*962,(10+i)*(1-done),0,0,active,0,active,int(n>=21),done,done,done,1])
            self.traces.append(trace)
            self.stops.append(stop)
            d['attempts'].append(dict(id=str(i),outcome=kind,shutdown_id='fixture-'+str(i),
                                      bank_peak_V=20,disposition='synthetic'))

    def assess(self,omit=False):
        def encode(header,rows):
            return (header+'\n'+'\n'.join(','.join(map(str,r)) for r in rows)).encode()
        data=[encode(HEADER,x) for x in self.traces]
        stops=[encode(STOP,x) for x in self.stops]
        for i,row in enumerate(self.d['attempts']):
            row.update(raw_sha256=sha256(data[i]).hexdigest(),shutdown_sha256=sha256(stops[i]).hexdigest())
        return review(self.d,data,revision='R4Q',stops=stops[:-1] if omit else stops)

    def test_complete_still_held(self):
        self.assertEqual(self.assess()['status'],'HOLD')
        self.assertEqual(json.loads((OUT/'protocol-template.json').read_text()),template(revision='R4Q'))

    def test_missing_or_unaligned(self):
        self.assertRaises(ValueError,self.assess,True)
        self.stops[0][8][0]+=1
        self.assertRaises(ValueError,self.assess)

    def test_no_history(self):
        self.d['criteria']['pretrigger_ns']=22000
        self.assertRaisesRegex(ValueError,'pre-trip',self.assess)

    def test_trip_late(self):
        self.stops[0][22][9]=0
        self.assertRaisesRegex(ValueError,'latency',self.assess)

    def test_stuck_open_feedback(self):
        for r in self.stops[1]:
            r[8]=1
        self.assertRaisesRegex(ValueError,'pre-trip contact',self.assess)

    def test_retry(self):
        self.stops[0][24][10]=0
        self.assertRaisesRegex(ValueError,'retry',self.assess)

    def test_residual(self):
        for idx in (1,2,3,4,5,6):
            self.stops[1][-1][idx]=.095
            self.assertRaises(ValueError,self.assess)
            self.stops[1][-1][idx]=0

    def test_duplicate(self):
        self.stops[1]=self.stops[0]
        self.assertRaisesRegex(ValueError,'Repeated shutdown',self.assess)

    def test_mixed_power(self):
        for n in range(16,22):
            self.stops[0][n][4]=self.traces[0][n][1]=210
            self.traces[0][n][2]=2
        self.assertRaisesRegex(ValueError,'Forward cycle',self.assess)


if __name__=='__main__':
    unittest.main()
