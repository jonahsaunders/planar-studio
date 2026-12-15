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
        self.assertLess(max(c[5] for c in cases), .11)
        self.assertAlmostEqual(max(c[-1] for c in cases), 1.5525854, places=5)
        self.assertLess(max(c[-1] for c in cases if c[0] == "none"), .52)
        # Preserve DFM3A as a negative control for separated driver branches.
        old = list(permit["releases"]({"R17":1000, "R47":4700, "R48":4700}))
        self.assertAlmostEqual(max(c[-1] for c in old), 8.6923374, places=5)
        self.assertTrue(all(b[-1] <= a[-1] for a,b in zip(old,cases)))

    def test_invalid_return_path(self):
        data = rows("return-paths")
        validation["return_paths"](data)
        for key, mode in (("fault_A",2),("late_feed_A",3)):
            with self.subTest(key=key), self.assertRaises(ValueError):
                damaged = [dict(r) for r in data]
                next(r for r in damaged if r["mode"]==mode)[key] = 0
                validation["return_paths"](damaged)
        with self.assertRaises(ValueError):
            validation["return_paths"](data[:-1])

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

    def test_discharge_cannot_hide_a_late_violation(self):
        data = rows("stored-energy")
        steps = rows("head-step")
        validation["stored_energy"](data,steps)
        r = next(r for r in data if r["final_ohm"] == 34)
        self.assertLess(r["first_W"], 300)
        self.assertGreater(r["peak_cycle_W"], 300)
        for key in ("peak_cycle_W","bank_mJ","delivered_mJ","peak_A","balance_nJ"):
            with self.subTest(key=key), self.assertRaises(ValueError):
                bad = [dict(a) for a in data]
                bad[data.index(r)][key] = 2 if key == "balance_nJ" else 0
                validation["stored_energy"](bad,steps)

    def test_cable_replay_inputs_and_failures(self):
        data = rows("open-steps")
        baseline = rows("no-trip")
        validation["cable_replay"](data, baseline)
        for key in ("maxstep_ns", "target_W", "peak_V", "above_340_us"):
            with self.subTest(key=key), self.assertRaises(ValueError):
                damaged = [dict(r) for r in data]
                next(r for r in damaged if r["ohm"]==375)[key] = 0
                validation["cable_replay"](damaged, baseline)
