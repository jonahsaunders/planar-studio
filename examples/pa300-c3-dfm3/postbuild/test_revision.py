"""Independent negative fixtures for the C3 DFM3 review."""
import csv
from pathlib import Path
import runpy
import unittest

ROOT=Path(__file__).resolve().parents[1]
assembly=runpy.run_path(str(ROOT/"scripts/assembly_review.py"))
verify=runpy.run_path(str(ROOT/"scripts/verify.py"))
evidence=runpy.run_path(str(ROOT/"scripts/evidence.py"))
cam=runpy.run_path(str(ROOT/"scripts/dfm.py"))


class RevisionTests(unittest.TestCase):
    def test_lists(self):
        assembly["check"]()
        rows = assembly["rows"]("smt-cpl-review.csv")
        self.assertEqual(len(rows),82)
        self.assertEqual({r["Status"] for r in rows},{"HOLD"})
        self.assertFalse(any(r["Designator"] in cam["DNP"] for r in rows))

    def test_missing_mpn(self):
        data = assembly["rows"]("population-review.csv")
        lookup = {r["MPN"]:r for r in assembly["rows"]("catalog.csv")}
        lookup["RP2350A"]["ID"]=""
        with self.assertRaises(ValueError):
            assembly["placements"](data,lookup)

    def test_pilot_must_latch(self):
        data=verify["rows"]("supervisor")
        self.assertEqual(evidence["supervisor"](data),8)
        next(r for r in data if r["mode"]==9)["reenable"]=1
        with self.assertRaises(ValueError):
            evidence["supervisor"](data)

    def test_no_omitted_phase(self):
        data=verify["rows"]("supervisor")
        data.pop(next(i for i,r in enumerate(data) if r["phase_deg"]==315))
        with self.assertRaises(ValueError):
            evidence["supervisor"](data)

    def test_detection_is_not_removal(self):
        data=verify["rows"]("supervisor")
        next(r for r in data if r["mode"]==7)["residual_V"]=0
        with self.assertRaises(ValueError):
            evidence["supervisor"](data)

    def test_load_step_limits(self):
        data=verify["rows"]("averaged")
        self.assertEqual(evidence["averaged"](data),320)
        next(r for r in data if r["planned_pause"])["peak_W"]=301
        with self.assertRaises(ValueError):
            evidence["averaged"](data)

    def test_artwork_changes_survive_normalization(self):
        raw=(ROOT/"manufacturing/cam-review/PA300-F_Cu.gtl").read_text()
        line=next(l for l in raw.splitlines() if l.startswith("X") and "D01*" in l)
        compare=cam["cam_content"]
        self.assertNotEqual(compare(raw),compare(raw.replace(line,"",1)))
        self.assertEqual(compare(raw),compare(raw.replace("2026-12-12","2026-12-13")))

    def test_model_clearances(self):
        with (ROOT/"checks/assembly-gaps.csv").open() as f:
            a={(r["ref_a"],r["ref_b"]):float(r["box_gap_mm"]) for r in csv.DictReader(f)}
        self.assertGreaterEqual(a["C16","U4"],1)
        for cap,fets in [("C4",("Q1","Q2")),("C8",("Q3","Q4"))]:
            for fet in fets:
                self.assertGreater(a[cap,fet],2)
