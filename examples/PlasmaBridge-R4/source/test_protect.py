"""Negative and positive regression tests. All synthetic input records are local to this file."""
import json
from datetime import date
from hashlib import sha256
import unittest
from parts import rows
from protect_board import OUT,PCB
from protect_records import HEADER,assess,unique,IDENTITY
from protect_host import sample,Observer
from quote_check import evaluate


class Records(unittest.TestCase):
    def setUp(self):
        self.meta=json.loads((OUT/'record-template.json').read_text())
        for key in IDENTITY:
            if not self.meta[key]:
                self.meta[key]='synthetic only'
        self.meta.update(period_samples=2,max_dt_ns=1,post_flash_ns=2,sustain_ns=3,optical_min=1,
                         current_min_A=1,peak_max_W=6,window_max_W=5,energy_max_J=.1,reverse_max_J=.01,temp_max_C=10)
        self.data=[[t,2,2 if t>=2 else 0,2 if t>=2 else 0,3,1,1,int(t==2)] for t in range(10)]

    def read(self,**opts):
        blob=(HEADER+'\n'+'\n'.join(','.join(map(str,r)) for r in self.data)).encode()
        cfg=dict(self.meta,raw_sha256=sha256(blob).hexdigest())
        return assess({**cfg,**opts},blob)

    def test_hold_even_when_complete(self):
        self.assertEqual(self.read()['status'],'HOLD')

    def test_blank(self):
        for key in self.meta:
            with self.subTest(key=key),self.assertRaises(ValueError):
                self.read(**{key:None})

    def test_identity(self):
        for key in ('pcb_sha256','bom_sha256','raw_sha256'):
            with self.assertRaises(ValueError):
                self.read(**{key:'wrong'})

    def test_duplicate(self):
        self.assertRaises(ValueError,unique,[('id',1),('id',2)])

    def test_corrupt(self):
        for n,k,v in [(1,0,0),(2,0,200),(4,1,'nan'),(6,2,'inf'),(7,4,20),(8,5,0),(5,6,0),
                      (3,7,1),(2,7,0),(5,3,0),(7,1,-1),(6,2,0),(0,3,3),(8,2,4)]:
            old=self.data[n][k]
            self.data[n][k]=v
            with self.subTest(n=n,k=k,v=v),self.assertRaises(ValueError):
                self.read()
            self.data[n][k]=old

    def test_flash_only(self):
        for r in self.data[3:]:
            r[2:4]=[0,0]
        self.assertRaises(ValueError,self.read)

    def test_windows(self):
        for key,value in [('sustain_ns',9),('sustain_ns',1),('period_samples',1),('peak_max_W',3),
                          ('window_max_W',3),('energy_max_J',1.e-10),('temp_max_C',float('nan'))]:
            self.assertRaises(ValueError,self.read,**{key:value})
        self.data[8][1]=-1
        self.assertRaises(ValueError,self.read,reverse_max_J=1.e-12)


class Board(unittest.TestCase):
    def test_native(self):
        cfg=json.loads((OUT/'summary.json').read_text())
        self.assertEqual(cfg['sha256'][PCB.name],sha256(PCB.read_bytes()).hexdigest())
        self.assertEqual(cfg['population']['nodes'],1066)
        self.assertEqual(cfg['ipc']['matched_records'],1824)
        self.assertEqual(cfg['fit_paste'],dict(native=913,selected=126,unwanted=787))
        self.assertEqual(len(rows(OUT/'inspection.csv')),130)

    def test_timing(self):
        base,opening,full=rows(OUT/'shutdown.csv')[15:18]
        self.assertEqual([int(r['over_300']) for r in (base,opening,full)],[16,0,0])
        self.assertGreater(float(opening['final_V']),300)
        self.assertLess(float(full['bus_max_V']),310)
        a=rows(OUT/'redundancy.csv')
        self.assertEqual([int(a[i]['above_4A']) for i in (1,3,5,7)],[0,0,18,378])
        self.assertGreater(int(a[-1]['rolling_over_300']),0)
        self.assertEqual(len(rows(OUT/'port-spice.csv')),216)
        self.assertEqual(len(rows(OUT/'shutdown-corners.csv')),32)

    def test_sensing(self):
        a=rows(OUT/'injection-summary.csv')
        self.assertEqual([r['rail_violations'] for r in a[:2]],['2','0'])
        self.assertEqual(a[1]['below_310V_crossings'],'11')
        self.assertEqual(json.loads((OUT/'sense-delay.json').read_text())['above_4us'],74)
        self.assertEqual([int(r['outside_target_5pct']) for r in rows(OUT/'rails.csv')],[128,0,16,0])

    def test_held_reset(self):
        obs=Observer()
        obs.record(sample(0,port_open=False))
        for j in range(1,100):
            self.assertEqual(obs.record(sample(j,reset=True)),'LATCHED')
        for j in (100,101):
            self.assertEqual(obs.record(sample(j)),'LATCHED')
        self.assertEqual(obs.record(sample(102,reset=True)),'WAIT')
        self.assertEqual(obs.record(sample(103,reset=True)),'WAIT')
        self.assertEqual(obs.record(sample(104)),'OBSERVING')

    def test_supply(self):
        q=OUT/'vendor-response.csv'
        items=rows(q)
        self.assertEqual(len(evaluate(items,date(2026,12,17),q)[2]),113)
        items[0]['Need']='1'
        self.assertRaises(ValueError,evaluate,items,date(2026,12,17),q)
        self.assertEqual({r['status'] for r in rows(OUT/'evidence.csv')},{'OPEN'})
        self.assertEqual(len(rows(OUT/'supplier-leads.csv')),20)


if __name__=='__main__':
    unittest.main()
