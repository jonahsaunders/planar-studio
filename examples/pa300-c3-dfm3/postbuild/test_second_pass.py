"""Offline DFM3 checks. Regression evidence must retain failed controls."""
import csv
from pathlib import Path
import runpy
import unittest

ROOT=Path(__file__).resolve().parents[1]
rows=runpy.run_path(str(ROOT/"scripts/verify.py"))["rows"]
validation=runpy.run_path(str(ROOT/"scripts/second_pass.py"))
permit=runpy.run_path(str(ROOT/"scripts/permit.py"))


class SecondPassTests(unittest.TestCase):
    def test_legend(self):
        validation["legend"]()
        with (ROOT/"checks/legend.csv").open() as f:
            items = list(csv.DictReader(f))
        self.assertEqual(sum(r["text"]=="K" and float(r["left_mm"])>450 for r in items),1)
        self.assertTrue(all(float(r["body_gap_mm"])>=.2 for r in items))

    def test_pulls_and_late_decay(self):
        permit["validate"]()
        cases=list(permit["releases"]())
        self.assertEqual(len(cases),40)
        self.assertEqual(sum(c[0]=="R17" for c in cases),4)
        self.assertLess(max(c[5] for c in cases),.5)
        self.assertGreater(max(c[-1] for c in cases),8)

    def test_backup(self):
        validation["backup"](rows("backup"))

    def test_false_claim_of_removal(self):
        a=rows("backup")
        next(r for r in a if r["mode"]==3)["residual_V"]=0
        with self.assertRaises(ValueError):
            validation["backup"](a)

    def test_missed_open(self):
        a=rows("backup")
        next(r for r in a if r["mode"]==1)["stop_us"]=-1
        with self.assertRaises(ValueError):
            validation["backup"](a)

    def test_delay_corner(self):
        a=rows("backup")
        for r in a:
            if r["mode"]==2 and r["delay_us"]==5:
                r["choke_A"]=3.5
        with self.assertRaises(ValueError):
            validation["backup"](a)

    def test_head_current_storage(self):
        data=rows("head-step")
        validation["step"](data)
        self.assertGreater(max(r["first_cycle_floor_W"] for r in data),1000)
        self.assertTrue(all(r["stored_head_mJ"]>0 for r in data))

    def test_outlet_boundaries(self):
        validation["outlet"](rows("outlet"))
        a=rows("outlet")
        next(r for r in a if r["mode"]==2)["fault_A"]=0
        with self.assertRaises(ValueError):
            validation["outlet"](a)

    def test_duplicate_external_fault(self):
        a=rows("outlet")
        a[0]=a[1]
        with self.assertRaises(ValueError):
            validation["outlet"](a)

    def test_wrong_load_pair(self):
        a=rows("head-step")
        a[0]["final_ohm"]=a[0]["initial_ohm"]
        with self.assertRaises(ValueError):
            validation["step"](a)
