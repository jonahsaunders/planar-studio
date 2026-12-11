"""Run inside the openEMS environment from the repository root."""
import json
from pathlib import Path
import subprocess
import sys
from planar_studio.solvers import prepare

directory = Path("dist/fdtd").resolve()
payload = json.loads((directory / "model.json").read_text())
args, result = prepare("openEMS", sys.executable, payload, directory)
run = subprocess.run(args, cwd=directory, check=True, timeout=660,
                     stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
print(run.stdout)
assert "Unused primitive" not in run.stdout, "A conductor or port was omitted by the solver"
assert result.is_file()
