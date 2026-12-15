"""Regression checks on model outputs and release behavior."""
from pathlib import Path
import runpy
import subprocess
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
v=runpy.run_path(str(ROOT/"scripts"/"verify.py"))

class EvidenceTests(unittest.TestCase):
    def test_grid(self):
        data=v["rows"]("limited")
        v["switching"](data)
        data[-1]=data[0]
        with self.assertRaises(AssertionError):
            v["switching"](data)

    def test_peak_not_only_final_cycle(self):
        data=v["rows"]("extended")
        v["limited"](data)
        data[0]["worst_cycle_W"]=300.01
        with self.assertRaises(AssertionError):
            v["limited"](data)

    def test_disconnect(self):
        data=v["rows"]("edge")
        v["edges"](data)
        next(x for x in data if x["load_ohm"]==375 and x["drive_us"]==2)["bound_V"]=341
        with self.assertRaises(AssertionError):
            v["edges"](data)

    def test_no_release(self):
        proc=subprocess.run([sys.executable,"scripts/verify.py","--check-order"],
                            cwd=ROOT,capture_output=True,text=True)
        self.assertEqual(proc.returncode,2,proc.stderr)
        self.assertIn("HOLD",proc.stdout)

    def test_all_population_lines(self):
        asm = runpy.run_path(str(ROOT/"scripts/assembly_review.py"))
        parts = asm["rows"]("population-review.csv")
        bom = asm["rows"]("bom-review.csv")
        asm["reconcile"](parts, bom)
        row = next(r for r in bom if r["References"] == "C35 C36")
        for key, bad in (("Status", "ORDER"), ("Qty", "1"), ("Candidate MPN", "other"),
                         ("References", "C35 C35"), ("Footprint", "wrong")):
            with self.subTest(key=key), self.assertRaises(ValueError):
                asm["reconcile"](parts, [dict(r, **{key: bad}) if r is row else r for r in bom])

    def test_stack_drift(self):
        check = runpy.run_path(str(ROOT/"scripts/dfm.py"))["stackup"]
        layers = [{"Type":"SolderMask", "Color":"Black"}]
        for i, t in enumerate((.07,.24,.07,1.24,.07,.24,.07)):
            if i % 2:
                layers.append({"Type":"Dielectric", "Thickness":t, "Material":"FR4"})
            else:
                layers.append({"Type":"Copper", "Thickness":t})
        layers.append(dict(layers[0]))
        job = {"GeneralSpecs":{"ProjectId":{"Revision":"C3 DFM3A"}, "LayerNumber":4,
                               "BoardThickness":2, "Finish":"ENIG", "EdgePlating":True},
               "MaterialStackup":layers}
        check(job)
        layers[3]["Thickness"] = .035
        layers[4]["Thickness"] = 1.275
        with self.assertRaises(ValueError):
            check(job)
