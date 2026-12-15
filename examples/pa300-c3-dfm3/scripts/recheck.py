"""Regenerate the held DFM3 review in a disposable full checkout. No release."""
import argparse
import csv
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
BOARD = "hardware/PA300.kicad_pcb"
SCHEMATIC = "hardware/PA300.kicad_sch"
GLB = "checks/assembly.glb"


def run(*cmd, status=0):
    print("+", *cmd, flush=True)
    result = subprocess.run(cmd, cwd=ROOT)
    if result.returncode != status:
        raise RuntimeError(f"{cmd} returned {result.returncode}, expected {status}")


def py(script, *args, **kwargs):
    run(sys.executable, f"scripts/{script}.py", *args, **kwargs)


def cad():
    run("kicad-cli", "version")
    run("kicad-cli", "pcb", "drc", "--all-track-errors", "--refill-zones",
        "--save-board", "--schematic-parity", "--exit-code-violations",
        "-o", "checks/drc.rpt", BOARD)
    run("kicad-cli", "sch", "export", "pdf", "-o", "checks/PA300-C3.pdf", SCHEMATIC)
    py("audit")
    py("negative")
    py("geometry")
    # A regeneration cannot silently repair mismatched assembly inputs.
    files = ["checks/models.csv", "checks/pads.csv", "manufacturing/population-review.csv",
             "manufacturing/bom-review.csv"]
    def table(name):
        with (ROOT/name).open(newline="", encoding="utf8") as f:
            return sorted(csv.reader(f))
    before = {name: table(name) for name in files}
    py("parts")
    py("dfm", "--write")
    for name in files:
        if before[name] != table(name):
            raise ValueError(f"Source table differs from regenerated CAD at {name}")
    py("dfm")
    py("assembly_review")
    py("fab_drawing")
    run("kicad-cli", "pcb", "export", "glb", "--force", "--drill-origin",
        "--cut-vias-in-body", "-o", GLB, BOARD)
    py("bodies", GLB)
    py("legend", GLB, "--write", "--negative")
    py("legend", GLB)


def simulations():
    for study in ("permit", "permit_spice", "averaged", "head_step", "supervisor",
                  "backup", "outlet", "returns", "stored_energy", "open_steps"):
        py(study)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("source", "cad", "simulation", "results", "all"),
                        default="source", nargs="?")
    args = parser.parse_args()
    if not __debug__:
        raise RuntimeError("Assertions are required")
    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    if args.stage in ("source", "all"):
        py("verify")
        py("verify", "--check-order", status=2)
        run(sys.executable, "-m", "unittest", "discover", "-s", "tests")
    if args.stage in ("cad", "all"):
        cad()
    if args.stage in ("simulation", "all"):
        simulations()
    if args.stage in ("results", "all"):
        run(sys.executable, "-m", "unittest", "discover", "-s", "postbuild")
        py("verify", "--results", "--check-order", status=2)
    print("HOLD. Review only. Keep J7 and R31 through R34 open.")
