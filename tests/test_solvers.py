import unittest
import tempfile
import time
from pathlib import Path
from unittest.mock import patch
from planar_studio.solvers import prepare, SolverJobs


class SolverTests(unittest.TestCase):
    def test_templates(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            payload={"turns":5,"radius":10,"half":.017,"width":.3,"gap":.25,"mesh":.02}
            prepare("FEMM","femm",payload,root)
            self.assertIn('mo_getcircuitproperties', (root/"rings.lua").read_text())
            with self.assertRaises(ValueError):
                prepare("FEMM","femm",{**payload,"mesh":"invalid"},root)
            prepare("openEMS","python",{"dimensions":[2.4e9]+[1.5]*14,"steps":5000},root)
            self.assertEqual((root/"steps.txt").read_text(),"5000")
            example = """* Coil
.units mm
.default sigma=57800 nhinc=3 nwinc=3
N1 x=0 y=0 z=0
N2 x=10 y=0 z=0
E1 N1 N2 w=0.5 h=0.035
.external N1 N2
.freq fmin=1000000 fmax=1000000 ndec=1
.end
"""
            params={"frequency":1000,"filaments":5,"conductivity":57000,"geometry":example}
            prepare("FastHenry","fasthenry",params,root)
            self.assertIn("nhinc=5",(root/"winding.inp").read_text())
            with self.assertRaises(ValueError):
                prepare("FastHenry","fasthenry",{**params,"geometry":example.replace("N1 x","other x")},root)

    def test_async_result(self):
        jobs=SolverJobs()
        with patch("planar_studio.solvers.tools",return_value={"FEMM":"fixture"}), \
             patch("planar_studio.solvers.subprocess.Popen") as proc:
            def run(args,**kw):
                (Path(kw["cwd"])/"result.txt").write_text("1e-6")
                return proc.return_value
            proc.side_effect=run
            child=proc.return_value.__enter__.return_value
            child.poll.return_value=child.returncode=0
            job=jobs.start({"solver":"FEMM","turns":4,"radius":9,"half":.017,"width":.25,"gap":.25,"mesh":.015})
            for _ in range(80):
                if jobs.poll(job)["state"]!="running":
                    break
                time.sleep(.025)
            self.assertEqual(jobs.poll(job).get("output"),"1e-6")
