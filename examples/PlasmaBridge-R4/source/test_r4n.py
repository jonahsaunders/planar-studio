"""Regression checks for the R4N branch. No test can authorize release."""
from collections import Counter
from hashlib import sha256
from html.parser import HTMLParser
from itertools import product
import json
import unittest
from parts import rows,ROOT
from inspect_r4 import check_report
from r4n_board import OUT,DEST,PCB,SCH
from r4m_protocol import template,review,HEADER,FILES
from r4n_report import build,LABELS
from r4n_spice import CASES
import test_r4m_protection as legacy


def read(name):
    return json.loads((OUT/name).read_text())


class Design(unittest.TestCase):
    def test_source_identity(self):
        summary=read('summary.json')
        self.assertEqual(summary['status'],'ENGINEERING HOLD')
        for name,digest in summary['sha256'].items():
            self.assertEqual(sha256((DEST/name).read_bytes()).hexdigest(),digest)
        self.assertEqual(summary['converter_sha256'],sha256((ROOT/'source/kistack/convert_position.py').read_bytes()).hexdigest())
        self.assertEqual(summary['population']['nodes'],1068)
        self.assertEqual(summary['ipc']['matched_records'],1828)
        self.assertEqual(summary['layout']['changed_previous_nets'],0)
        self.assertEqual(summary['layout']['added'],'D209')

    def test_backplane(self):
        cfg=json.loads((DEST/'.backplane.json').read_text())
        self.assertEqual(cfg['pcb'],PCB.name)
        self.assertEqual(cfg['schematic'],SCH.name)
        self.assertEqual(cfg['project'],PCB.stem+'.kicad_pro')
        for k,src in [('erc',SCH),('drc',PCB)]:
            check_report(json.loads((DEST/cfg[k]).read_text()),src.name)
        check_report(read('drc-refill.json'),PCB.name)

    def test_population(self):
        self.assertEqual(len(rows(OUT/'R4N-placement-review.csv')),305)
        self.assertEqual(rows(OUT/'inhibit-inspection.csv'),rows(ROOT/'R4M/review/inhibit-inspection.csv'))
        group,=[r for r in rows(OUT/'R4N-partfinder-HOLD.csv') if 'D209' in r['Reference'].split(',')]
        self.assertEqual(group['Reference'],'D206,D207,D208,D209')
        self.assertEqual(group['MPN'],'UF5408-E3/54')

    def test_revision_bound_records(self):
        self.assertEqual(template(revision='R4N'),read('protocol-template.json'))
        self.assertRaises(ValueError,review,template(revision='R4N'),[],revision='R4N')
        self.assertRaises(ValueError,template,revision='../R4N')
        case=legacy.Protocol('test_template')
        case.setUp()
        case.assess()
        blobs=[(HEADER+'\n'+'\n'.join(','.join(map(str,row)) for row in data)).encode()
               for data in case.traces]
        self.assertRaises(ValueError,review,case.d,blobs,revision='R4N')
        for key in FILES:
            case.d['record'][key]=template(revision='R4N')['record'][key]
        self.assertEqual(review(case.d,blobs,revision='R4N')['status'],'HOLD')
        self.assertRaises(ValueError,review,case.d,blobs)


class Shutdown(unittest.TestCase):
    def test_all_rows(self):
        table=rows(OUT/'timing.csv')
        data={r['scenario']:r for r in table}
        self.assertEqual(len(table),23)
        for name in ['nominal','zero','preloaded zero','stuck','full','lost with witness','auxiliary loss','full preload split']:
            self.assertEqual((data[name]['rows'],data[name]['flags']),('648','0'))
        self.assertEqual(data['full preload delayed']['sliding'],'144')
        self.assertEqual(data['full preload split']['crest_over_300'],'234')
        self.assertEqual(data['no external protection in load model']['incomplete'],'108')
        self.assertEqual(data['full preload / 4-1']['flags'],'18')
        self.assertEqual(data['both open / 1-4']['overvoltage'],'18')
        self.assertEqual(data['both open / 4-4']['overvoltage'],'12')
        self.assertEqual(data['one survivor / 4-4']['overvoltage'],'0')

    def test_timing_corners(self):
        corners=rows(OUT/'timing-corners.csv')
        self.assertEqual(len({tuple(r[k] for k in list(r)[:5]) for r in corners}),32)
        self.assertEqual(sum(int(r['rows']) for r in corners),3456)
        self.assertTrue(all(r['flags']=='0' and float(r['rolling_W'])<=300 for r in corners))

    def test_independent_branches(self):
        data=rows(OUT/'fault-spice.csv')
        self.assertEqual(Counter((r['scenario'],int(r['case'])) for r in data),
                         Counter(product(CASES,range(1,109))))
        for name in CASES:
            tests=[r for r in data if r['scenario']==name]
            self.assertEqual(sum(int(r['over_325']) for r in tests),12 if name in ('R4M open','both open') else 0)
            self.assertEqual(sum(int(r['over_300']) for r in tests),24 if name=='full late' else 0)
            if name!='short':
                self.assertLess(max(abs(float(r[k])) for r in tests for k in ('delta_rolling_W','delta_bus_max_V','delta_C35_max_V')),1.)

    def test_terminal(self):
        data=rows(OUT/'fixture.csv')
        self.assertEqual(len(data),216)
        self.assertEqual(Counter((r['scenario'],int(r['initial_V']),int(r['cap_pF']),int(r['terminal_monitor'])+int(r['absorber']),int(r['stuck'])) for r in data),
                         Counter(product(LABELS,(180,230,300),(500,2000),range(3),range(2))))
        for mode,expected in enumerate((15,15,0)):
            a=[r for r in data if int(r['terminal_monitor'])+int(r['absorber'])==mode]
            self.assertEqual(sum(int(r['terminal_outside']) for r in a),expected)
            self.assertLess(max(float(r['max_bank_V']) for r in a),325)
            self.assertGreater(max(float(r['residual_terminal_V']) for r in a),300)

    def test_tail(self):
        data=rows(OUT/'tail.csv')
        self.assertEqual(len(data),108)
        for mode,expected in enumerate((34,4,0)):
            a=[r for r in data if int(r['load_discharge'])+int(r['brake'])==mode]
            self.assertEqual(len(a),36)
            self.assertEqual(sum(float(r['tail_terminal_V'])>.1 for r in a),expected)
            self.assertEqual(sum(float(r['tail_load_A'])>.01 for r in a),6 if mode!=2 else 0)
            self.assertTrue(all(float(r[k])<=.1 for r in a for k in ('tail_out_V','tail_store_V')))
            if mode==2:
                self.assertGreater(max(float(r['brake_mJ']) for r in a),1.)

    def test_replay(self):
        class Viewer(HTMLParser):
            def __init__(self):
                super().__init__()
                self.tags=Counter()
                self.controls=[]
                self.labels=[]
            def handle_starttag(self,tag,attrs):
                self.tags[tag]+=1
                if tag=='input':
                    self.controls.append(dict(attrs)['id'])
                if tag=='label':
                    self.labels.append(dict(attrs)['for'])
        html=(OUT/'index.html').read_text()
        self.assertEqual(html,build())
        deck=Viewer()
        deck.feed(html)
        self.assertEqual(deck.tags['script'],0)
        self.assertEqual(deck.tags['polyline'],18)
        self.assertEqual(len(set(deck.controls)),9)
        self.assertEqual(sorted(deck.controls),sorted(deck.labels))
        self.assertEqual(len(read('fixture-traces.json')),18)


if __name__=='__main__':
    unittest.main()
