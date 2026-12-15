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
        job = {"GeneralSpecs":{"ProjectId":{"Revision":"C3 DFM3B"}, "LayerNumber":4,
                               "BoardThickness":2, "Finish":"ENIG", "EdgePlating":True},
               "MaterialStackup":layers}
        check(job)
        layers[3]["Thickness"] = .035
        layers[4]["Thickness"] = 1.275
        with self.assertRaises(ValueError):
            check(job)

    def test_enable_source_sensitivity(self):
        permit = runpy.run_path(str(ROOT/"scripts/permit.py"))
        cases = list(permit["drive"]())
        self.assertEqual(len(cases), 63)
        self.assertEqual(len({c[:3] for c in cases}), 63)
        for src, rail, z, volts, threshold, margin, ma in cases:
            self.assertAlmostEqual(volts + z*ma/1000, src, places=5)
            self.assertAlmostEqual(volts - threshold, margin, places=5)
            self.assertGreaterEqual(threshold, .7*rail - 1e-6)
        self.assertAlmostEqual(max(c[-1] for c in cases), 15.939091, places=5)
        self.assertTrue(all(c[-2] > 0 for c in cases if c[2] <= 75))
        self.assertLess(next(c[-2] for c in cases if c[:3] == (4.75,5.25,100)), 0)

    def test_qfn_library_and_board(self):
        for path in ("hardware/PA300.kicad_pcb",
                     "hardware/CTRL.pretty/RP2350-QFN-60-1EP_7x7_P0.4mm_EP3.4x3.4mm_ThermalVias.kicad_mod"):
            text = (ROOT/path).read_text(encoding="utf8")
            v["qfn_windows"](text)
            for old, new in (("1.3 1.3)", "1.14 1.14)"), ("0.775 0.775", "0.65 0.65")):
                with self.subTest(file=path, field=old), self.assertRaises(ValueError):
                    v["qfn_windows"](text.replace(old,new))
