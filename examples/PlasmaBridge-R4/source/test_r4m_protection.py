"""Offline evidence checks and deliberately negative examples for #39 through #41."""
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import numpy as np
from damped_study import Solver,INPUT,DESIGN
from parts import rows,index
from r4m_energy import OUT,LIMITS,port,FAULT,FULL,STRESS
from r4m_protocol import template,review,HEADER,SECTIONS
from r4m_interlocks import Reading,Lockout,GOOD


class Energy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.summary=index(rows(OUT/'study.csv'),'scenario')
        with TemporaryDirectory() as d:
            cls.solver=Solver(Path(d))

    def test_numerical_resolution(self):
        changed=rows(OUT/'resolution.csv')
        self.assertEqual([int(r['source_row']) for r in changed],[75,78,81,237,240,243])
        self.assertTrue(all(float(r['zero_drive_max_cycle_W'])<300<float(r['exact_W']) and
                         float(r['zero_drive_128_W'])>300 for r in changed))

    def test_coverage(self):
        matched=rows(OUT/'paired.csv')
        self.assertEqual([int(r['case']) for r in matched],list(range(1,649)))
        for name in ('normal','zero','stuck','preloaded','full','lost feedback with independent witness',
                     'auxiliary loss with independent fault','one failed dump, delayed survivor',
                     'welded first break, delayed second','one source cutoff late'):
            r=self.summary[name]
            self.assertEqual((r['rows'],r['flags']),('648','0'),name)
        self.assertEqual(self.summary['full']['crest_over_300'],'234')
        corners=rows(OUT/'corners.csv')
        self.assertEqual(sum(int(x['rows']) for x in corners),6912)
        self.assertTrue(all(x['flags']=='0' and float(x['rolling_W'])<300 for x in corners))

    def test_negative_controls_stay_visible(self):
        for key in ('lost feedback undiagnosed','all dumps failed','all breaks failed',
                    'source removal late','all damping open','140V / 300W / 1.5us'):
            self.assertGreater(int(self.summary[key]['flags']),0)
        self.assertEqual(int(self.summary['lost feedback undiagnosed']['incomplete']),432)
        self.assertEqual(int(self.summary['all dumps failed']['overvoltage']),18)
        self.assertEqual(int(self.summary['140V / 300W / 4us']['sliding']),24)

    def test_energy_and_time(self):
        for name in ['stuck','preloaded','full']:
            cases=rows(OUT/(name+'.csv'))
            self.assertEqual(len(cases),648)
            for r in cases:
                total=lambda fields:sum(float(r[k+'_mJ']) for k in fields.split())
                balance=total('capacitors filter series source')-total('load dump flyback damping D8 D206 other remaining')
                self.assertLessEqual(abs(balance),float(r['residual_uJ'])*.001+.000001)
                self.assertLessEqual(float(r['after_break_mJ']),float(r['after_detect_mJ']))
                self.assertAlmostEqual(float(r['break_us'])-float(r['detect_us']),.78125,places=5)
            worst=rows(OUT/(name+'-worst.csv'))
            self.assertEqual(len(worst),520)
            self.assertEqual(max(cases,key=lambda x:float(x['rolling_W']))['case'],worst[0]['case'])
            self.assertAlmostEqual(float(worst[-1]['time_us']),4000)

    def test_actual_detector(self):
        a=self.solver.run(FAULT,128,STRESS[:6],port=port(),detector=LIMITS)
        self.assertGreater(min(a['detect_us']),0)
        self.assertGreater(np.ptp(a['detect_us']),1)
        b=self.solver.run(FULL,128,STRESS[:6],port=port(),detector=LIMITS)
        self.assertTrue(np.all(b['detect_us']==0))
        off=self.solver.run(DESIGN,128,INPUT[:4],port=port(),detector=LIMITS)
        self.assertTrue(np.all(off['break_us']==-1))
        self.assertTrue(np.array_equal(off['peak_W'],self.solver.run(DESIGN,128,INPUT[:4])['peak_W']))

    def test_detector_validation(self):
        for d in [(),(1,)*5,(1,1,1,1,3,1),(float('nan'),)*6]:
            self.assertRaises(ValueError,self.solver.run,DESIGN,64,INPUT[:1],port=port(),detector=d)
        self.assertRaises(ValueError,self.solver.run,DESIGN,64,INPUT[:1],detector=LIMITS)

    def test_spice(self):
        a=rows(OUT/'spice.csv')
        self.assertEqual(len(a),324)
        self.assertEqual(sum(int(x['changed']) for x in a),0)
        self.assertEqual(sum(int(x['over_300']) for x in a),24)
        self.assertLess(max(abs(float(x['delta_rolling_W'])) for x in a),1)

    def test_sensing_tradeoff(self):
        a=index(rows(OUT/'injection-summary.csv'),'case')
        self.assertEqual(a['R4M matched']['rail'],'0')
        self.assertEqual(a['R4M direct']['rail'],'2')
        self.assertEqual(a['split RC']['rail'],'0')
        d=index(rows(OUT/'input-delay.csv'),'case')
        self.assertEqual(d['R4M']['above_4us'],'74')
        self.assertEqual(d['split RC']['above_4us'],'512')


class Faults(unittest.TestCase):
    def test_matrix(self):
        self.assertEqual(len(rows(OUT/'interfaces.csv')),44)
        wires=rows(OUT/'wiring.csv')
        self.assertEqual(len(wires),73)
        self.assertEqual(sum(x['fault']=='open' for x in wires),21)
        cases=rows(OUT/'lockout.csv')
        self.assertEqual(len(cases),139)
        self.assertTrue(all(x['held']==x['premature']=='LATCHED' and
                            x['release']=='INHIBITED' for x in cases))

    def test_reset_while_charged(self):
        lock=Lockout()
        for i in range(10):
            self.assertEqual(lock.observe(i,Reading(),Reading(store=301),GOOD,reset=i%3==2),'LATCHED')
        for i in range(10,17):
            self.assertEqual(lock.observe(i,Reading(),Reading(),GOOD,reset=True),'LATCHED')

    def test_spurious_ticks(self):
        for tick in [True,None,-1,3]:
            self.assertEqual(Lockout().observe(tick,Reading(),Reading(),GOOD),'LATCHED')


class Protocol(unittest.TestCase):
    def setUp(self):
        # Arbitrary, unit-test-only samples and limits. No lab approval.
        d=template()
        for k in SECTIONS:
            d[k]=dict.fromkeys(d[k],'synthetic')
        m=d['record']
        for k in m:
            if m[k]=='':
                m[k]='synthetic'
        m.update(period_samples=8,max_dt_ns=962,post_flash_ns=1924,sustain_ns=9000,
                 optical_min=1,current_min_A=1,peak_max_W=10,window_max_W=8,
                 energy_max_J=.01,reverse_max_J=.01,temp_max_C=50)
        d['criteria'].update(trials=3,negative_controls=1,min_persistent=2,power_uncertainty_W=1,
                             voltage_uncertainty_V=1,bank_max_V=320,shutdown_report_count=4)
        self.d=d
        self.traces=[]
        for i,outcome in enumerate(['persistent','miss','persistent','control']):
            data=[]
            for n in range(20):
                on=2 if n>=2 and outcome=='persistent' else 0
                data.append([n*962,2,on,on,20+i,1,1,int(n==2 and outcome!='control')])
            self.traces.append(data)
            d['attempts'].append(dict(id=str(i),outcome=outcome,shutdown_id='sample-'+str(i),
                                      bank_peak_V=200,disposition='synthetic'))

    def assess(self):
        blobs=[(HEADER+'\n'+'\n'.join(','.join(map(str,row)) for row in data)).encode()
               for data in self.traces]
        for row,blob in zip(self.d['attempts'],blobs):
            row['raw_sha256']=sha256(blob).hexdigest()
        return review(self.d,blobs)

    def test_template(self):
        self.assertEqual(json.loads((OUT/'protocol-template.json').read_text()),template())
        self.assertRaises(ValueError,review,template(),[])
        self.assertEqual(self.assess(),dict(status='HOLD',sampled_only=True,persistent=2,miss=1,control=1))

    def test_reject_unapproved(self):
        self.d['reviews']['reactor_owner']=''
        self.assertRaises(ValueError,self.assess)

    def test_timebase(self):
        self.d['record']['period_samples']=2
        self.assertRaises(ValueError,self.assess)

    def test_power_ceiling(self):
        self.d['record']['window_max_W']=300
        self.assertRaises(ValueError,self.assess)

    def test_bank_ceiling(self):
        self.d['criteria']['voltage_uncertainty_V']=6
        self.assertRaises(ValueError,self.assess)

    def test_flash(self):
        self.traces[0][6][3]=0
        self.assertRaises(ValueError,self.assess)

    def test_false_control(self):
        self.traces[3][6][2]=5
        self.assertRaises(ValueError,self.assess)

    def test_wrong_article(self):
        self.d['record']['pcb_sha256']='old'
        self.assertRaises(ValueError,self.assess)

    def test_missing_trial(self):
        self.traces.pop(1)
        self.assertRaises(ValueError,self.assess)

    def test_duplicate(self):
        self.traces[2]=self.traces[0]
        self.assertRaises(ValueError,self.assess)

    def test_missing_shutdown(self):
        self.d['attempts'][1]['shutdown_id']=''
        self.assertRaises(ValueError,self.assess)


if __name__=='__main__':
    unittest.main()
