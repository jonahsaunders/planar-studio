"""Run python -m unittest test_verify on the original study. Mutations use temporary copies."""
import csv
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

BASE = Path(__file__).resolve().parent


class ReviewTests(unittest.TestCase):
    def check(self, path, args, code, message):
        proc = subprocess.run([sys.executable,"verify.py",*args], cwd=path,
                              capture_output=True, text=True, timeout=30)
        log = proc.stdout + proc.stderr
        self.assertEqual(proc.returncode, code, log)
        self.assertIn(message, log)

    def test_status(self):
        self.check(BASE, [], 0, "file digests agree")
        self.check(BASE, ["--check-order"], 2, "HOLD")

    def copy(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        return shutil.copytree(BASE, Path(temporary.name)/"review")

    def test_part_change(self):
        root = self.copy()
        bom = root/"manufacturing/PA300-BOM.csv"
        bom.write_bytes(bom.read_bytes().replace(b"C25480", b"INVALID"))
        self.check(root, [], 1, "changed file")
        self.check(root, ["--regenerated"], 1, "R18")

    def test_overvoltage_and_duplicate(self):
        root = self.copy()
        path = root/"tolerance.csv"
        with path.open(newline="") as f:
            rows = list(csv.reader(f))
        col = rows[0].index("head_V")
        rows[1][col] = "341"
        with path.open("w",newline="") as f:
            csv.writer(f).writerows(rows)
        self.check(root, ["--regenerated","--check-order"], 1, "overvoltage")
        rows[1] = rows[2]
        with path.open("w",newline="") as f:
            csv.writer(f).writerows(rows)
        self.check(root, ["--regenerated"], 1, "duplicated cases")


    def test_sensor_and_fault_evidence(self):
        root = self.copy()
        for name,key,value,message in [
            ("sense_reserve","offset_A","0.005","sensor assumptions"),
            ("coupled","remaining_mJ","25","disconnect energy"),
            ("disconnect",None,None,"expected 288"),
        ]:
            with self.subTest(table=name):
                path = root/(name+".csv")
                original = path.read_bytes()
                with path.open(newline="") as f:
                    rows = list(csv.reader(f))
                if key is None:
                    rows.pop()
                else:
                    rows[1][rows[0].index(key)] = value
                with path.open("w",newline="") as f:
                    csv.writer(f).writerows(rows)
                self.check(root, ["--regenerated","--check-order"], 1, message)
                path.write_bytes(original)


if __name__ == "__main__":
    unittest.main()
