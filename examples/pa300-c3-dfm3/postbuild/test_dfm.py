"""Dependency-free checks on the C3 JLCPCB review files and negative fixtures."""
from collections import Counter
import csv
from pathlib import Path
import runpy
import unittest

ROOT = Path(__file__).resolve().parents[1]
DFM = runpy.run_path(str(ROOT/"scripts/dfm.py"))
REVIEW = ROOT/"manufacturing"


def rows(file):
    with (REVIEW/file).open(encoding="utf8", newline="") as f:
        return list(csv.DictReader(f))


class ManufacturingTests(unittest.TestCase):
    def test_assembly_partition(self):
        all_parts = rows("population-review.csv")
        parts = {r["Reference"]:r for r in all_parts}
        self.assertEqual(len(parts), 133)
        self.assertEqual(len(all_parts), 133)
        self.assertTrue(all(r["Status"] == "HOLD" for r in all_parts))
        self.assertEqual({r for r, p in parts.items() if p["Process"] == "DNP"}, DFM["DNP"])
        self.assertEqual(sum(int(p["Paste flashes"]) for p in all_parts), 298)
        for ref in DFM["DNP"]:
            self.assertEqual(parts[ref]["Paste flashes"], "0")
        expected = {r for r, p in parts.items() if p["Process"] in ("SMT", "Mixed", "Through-hole")}
        self.assertEqual(len(expected), 102)
        actual = []
        for row in rows("bom-review.csv"):
            self.assertEqual(row["Status"], "HOLD")
            refs = row["References"].split()
            self.assertEqual(len(refs), int(row["Qty"]))
            actual.extend(refs)
            for ref in refs:
                for key in ("Manufacturer", "Candidate MPN", "Footprint", "Value", "Process"):
                    self.assertTrue(row[key])
                    self.assertEqual(parts[ref][key], row[key])
        self.assertCountEqual(actual, expected)

    def test_stencil(self):
        text = (REVIEW/"stencil-review.gtp").read_text()
        self.assertIn("X23200000Y112562500D03*", text)  # U4 DVDD pin 6
        self.assertEqual(text.split("%TO.C,U4*%")[1].split("%TD*%")[0].count("D03*"), 64)
        for ref in DFM["DNP"]:
            self.assertNotIn(f"%TO.C,{ref}*%", text)

    def test_bad_paste(self):
        check = DFM["check_paste"]
        prefix = "%FSLAX46Y46*%\n%MOMM*%\n%TF.FileFunction,Paste,Top*%\n"
        flash = "%TO.C,U4*%\nX23200000Y112562500D03*\n"
        expected = Counter({("U4", 23200000, 112562500):1})
        self.assertEqual(check(prefix+flash, expected), 1)
        for bad in ("", flash+flash, flash.replace("U4", "R31"), flash.replace("2320", "2310")):
            with self.assertRaises(ValueError):
                check(prefix+bad, expected)

    def test_drills(self):
        hits = DFM["drill_hits"]((REVIEW/"cam-review/PA300-PTH.drl").read_text())
        self.assertEqual(hits.total(), 340)
        self.assertEqual(Counter((w, h) for x, y, w, h in hits.elements() if w != h),
                         Counter({(1300,650):2, (1400,700):2}))
        self.assertEqual(hits[24000,116000,250,250], 1)
        moved = hits.copy()
        del moved[24000,116000,250,250]
        moved[24001,116000,250,250] += 1
        with self.assertRaises(ValueError):
            DFM["compare_drills"](moved, hits)
        with (ROOT/"checks/fit.csv").open() as f:
            fit = list(csv.DictReader(f))
        self.assertEqual(len(fit), 62)
        with (ROOT/"checks/pads.csv").open() as f:
            sizes = {(p["ref"],p["pin"]):float(p["drill"]) for p in csv.DictReader(f)}
        for row in fit:
            d = sizes[row["ref"],row["pin"]]
            self.assertEqual(d, float(row["bore_mm"]))
            self.assertAlmostEqual(float(row["radial_room_mm"]),
                                   (d-float(row["nominal_lead_envelope_mm"]))/2, places=5)

    def test_qfn_area(self):
        paste = (REVIEW/"stencil-review.gtp").read_text()
        mask = (REVIEW/"cam-review/PA300-F_Mask.gts").read_text()
        self.assertAlmostEqual(DFM["qfn_area"](paste, mask), 0.573891597)
        # Flash count and centres survive a bad stencil aperture edit.
        with self.assertRaises(ValueError):
            DFM["qfn_area"](paste.replace("0.200000X", "0.225000X"), mask)

    def test_special_tools(self):
        raw = (REVIEW/"cam-review/PA300-PTH.drl").read_text()
        DFM["special_drills"](raw)
        # Same dimensions and XYs, wrong hole purpose.
        swapped = raw.replace("ViaDrill", "Unknown", 1).replace(
            "ComponentDrill", "ViaDrill", 1).replace("Unknown", "ComponentDrill", 1)
        self.assertEqual(DFM["drill_hits"](raw), DFM["drill_hits"](swapped))
        for bad in (swapped, raw.replace("C3.400", "C3.200"),
                    raw.replace("Y118.42", "Y118.44")):
            with self.assertRaises(ValueError):
                DFM["special_drills"](bad)

    def test_cutouts(self):
        text = (REVIEW/"cam-review/PA300-Edge_Cuts.gm1").read_text()
        DFM["profile"](text)
        with self.assertRaises(ValueError):
            DFM["profile"](text.replace("X0Y154000000D02*", "X1Y154000000D02*", 1))
