"""Mutations of the assembly list must fail even when both lists agree."""
import runpy
import unittest
from pathlib import Path

v=runpy.run_path(str(Path(__file__).resolve().parents[1]/"scripts"/"verify.py"))
check=v["check_population"]
rows=v["rows"]

class PopulationTests(unittest.TestCase):
    def setUp(self):
        self.bom=rows("prototype/BOM.csv")
        self.cpl=rows("prototype/CPL.csv")
        self.omit=[p["Reference"] for p in rows("prototype/omit.csv")]

    def test_only_usb_inventory(self):
        check(self.bom,self.cpl,self.omit)

    def test_reject_even_matched_substitutions(self):
        for bad in ("Q1","J4","R31","U3"):
            bom=[dict(r,Designator=bad) if r["Designator"]=="R40" else r for r in self.bom]
            cpl=[dict(r,Designator=bad) if r["Designator"]=="R40" else r for r in self.cpl]
            with self.assertRaises(AssertionError):
                check(bom,cpl,[r for r in self.omit if r!=bad])

    def test_duplicate_and_wrong_led(self):
        with self.assertRaises(AssertionError):
            check(self.bom,self.cpl+[self.cpl[0]],self.omit)
        next(r for r in self.bom if r["Designator"]=="D9")["Candidate MPN"]="wrong"
        with self.assertRaises(AssertionError):
            check(self.bom,self.cpl,self.omit)
