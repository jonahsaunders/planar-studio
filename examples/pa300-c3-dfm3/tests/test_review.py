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
